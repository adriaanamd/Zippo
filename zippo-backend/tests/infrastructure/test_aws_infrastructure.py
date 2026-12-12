from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from yaml.nodes import MappingNode, ScalarNode, SequenceNode

DEPLOY_DIR = Path(__file__).parents[2] / "deploy"


class CloudFormationLoader(yaml.SafeLoader):
    pass


def _construct_intrinsic(loader: CloudFormationLoader, node, intrinsic: str) -> dict:
    if isinstance(node, ScalarNode):
        value = loader.construct_scalar(node)
        if intrinsic == "Fn::GetAtt":
            value = value.split(".", maxsplit=1)
    elif isinstance(node, SequenceNode):
        value = loader.construct_sequence(node, deep=True)
    elif isinstance(node, MappingNode):
        value = loader.construct_mapping(node, deep=True)
    else:
        raise TypeError(f"Unsupported CloudFormation node: {type(node).__name__}")
    return {intrinsic: value}


def _register_intrinsic(tag: str, intrinsic: str) -> None:
    def constructor(loader: CloudFormationLoader, node):
        return _construct_intrinsic(loader, node, intrinsic)

    CloudFormationLoader.add_constructor(f"!{tag}", constructor)


for _tag, _intrinsic in {
    "Ref": "Ref",
    "GetAtt": "Fn::GetAtt",
    "If": "Fn::If",
    "Equals": "Fn::Equals",
    "And": "Fn::And",
    "Not": "Fn::Not",
    "Condition": "Condition",
}.items():
    _register_intrinsic(_tag, _intrinsic)


@pytest.fixture(scope="module")
def bucket_template() -> dict:
    path = DEPLOY_DIR / "s3-bucket.yml"
    return yaml.load(path.read_text(encoding="utf-8"), Loader=CloudFormationLoader)


@pytest.fixture(scope="module")
def upload_policy() -> dict:
    path = DEPLOY_DIR / "s3-upload-policy.example.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_s3_bucket_parameters_bound_name_and_upload_retention(bucket_template: dict) -> None:
    parameters = bucket_template["Parameters"]

    bucket_name = parameters["BucketName"]
    assert bucket_name["Type"] == "String"
    assert bucket_name["MinLength"] == 3
    assert bucket_name["MaxLength"] == 63
    assert bucket_name["AllowedPattern"] == "^[a-z0-9][a-z0-9-]*[a-z0-9]$"

    enabled = parameters["EnableS3Bucket"]
    assert enabled["Default"] == "true"
    assert enabled["AllowedValues"] == ["true", "false"]

    expiry = parameters["UploadExpiryDays"]
    assert expiry["Default"] == 180
    assert expiry["MinValue"] == 0
    assert expiry["MaxValue"] == 3650


def test_s3_bucket_is_private_owner_enforced_and_encrypted(bucket_template: dict) -> None:
    bucket = bucket_template["Resources"]["UploadsBucket"]
    properties = bucket["Properties"]

    assert bucket["Type"] == "AWS::S3::Bucket"
    assert bucket["Condition"] == "CreateS3Bucket"
    assert properties["BucketName"] == {"Ref": "BucketName"}
    assert properties["OwnershipControls"]["Rules"] == [
        {"ObjectOwnership": "BucketOwnerEnforced"}
    ]
    assert properties["PublicAccessBlockConfiguration"] == {
        "BlockPublicAcls": True,
        "IgnorePublicAcls": True,
        "BlockPublicPolicy": True,
        "RestrictPublicBuckets": True,
    }
    assert properties["BucketEncryption"]["ServerSideEncryptionConfiguration"] == [
        {"ServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}
    ]


def test_s3_lifecycle_only_expires_upload_prefix_when_retention_is_enabled(
    bucket_template: dict,
) -> None:
    assert bucket_template["Conditions"]["CreateS3Bucket"] == {
        "Fn::Equals": [{"Ref": "EnableS3Bucket"}, "true"]
    }
    assert bucket_template["Conditions"]["ExpireUploads"] == {
        "Fn::And": [
            {"Condition": "CreateS3Bucket"},
            {"Fn::Not": [{"Fn::Equals": [{"Ref": "UploadExpiryDays"}, 0]}]},
        ]
    }

    lifecycle = bucket_template["Resources"]["UploadsBucket"]["Properties"][
        "LifecycleConfiguration"
    ]["Fn::If"]
    assert lifecycle[0] == "ExpireUploads"
    assert lifecycle[1]["Rules"] == [
        {
            "Id": "ExpirePortfolioUploads",
            "Status": "Enabled",
            "Filter": {"Prefix": "zippo/"},
            "ExpirationInDays": {"Ref": "UploadExpiryDays"},
        }
    ]
    assert lifecycle[2] == {"Ref": "AWS::NoValue"}


def test_s3_outputs_are_present_only_when_bucket_is_enabled(bucket_template: dict) -> None:
    outputs = bucket_template["Outputs"]
    assert outputs["UploadsBucketName"]["Condition"] == "CreateS3Bucket"
    assert outputs["UploadsBucketName"]["Value"] == {"Ref": "UploadsBucket"}
    assert outputs["UploadsBucketArn"]["Condition"] == "CreateS3Bucket"
    assert outputs["UploadsBucketArn"]["Value"] == {
        "Fn::GetAtt": ["UploadsBucket", "Arn"]
    }


def test_upload_policy_is_limited_to_zippo_objects_and_prefix_listing(
    upload_policy: dict,
) -> None:
    statements = {statement["Sid"]: statement for statement in upload_policy["Statement"]}
    assert upload_policy["Version"] == "2012-10-17"
    assert set(statements) == {
        "ZippoUploadObjectsOnly",
        "ListZippoUploadPrefixForMigration",
    }

    object_access = statements["ZippoUploadObjectsOnly"]
    assert object_access["Effect"] == "Allow"
    assert set(object_access["Action"]) == {"s3:GetObject", "s3:PutObject"}
    assert object_access["Resource"] == (
        "arn:aws:s3:::REPLACE_WITH_BUCKET_NAME/zippo/*"
    )

    list_access = statements["ListZippoUploadPrefixForMigration"]
    assert list_access["Effect"] == "Allow"
    assert list_access["Action"] == "s3:ListBucket"
    assert list_access["Resource"] == "arn:aws:s3:::REPLACE_WITH_BUCKET_NAME"
    assert list_access["Condition"] == {
        "StringLike": {"s3:prefix": ["zippo", "zippo/*"]}
    }

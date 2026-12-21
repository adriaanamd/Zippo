"""Local and private S3 upload storage helpers."""

from __future__ import annotations

import asyncio
from functools import lru_cache
from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import ClientError
from fastapi import UploadFile

from zippo_shared.config import Settings
from zippo_shared.domain.exceptions import NotFoundError, ValidationError
from zippo_shared.domain.value_objects import uuid7

EXT_BY_CONTENT_TYPE: dict[str, str] = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}

CONTENT_TYPE_BY_EXT: dict[str, str] = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}

PROOF_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
DOCUMENT_TYPES = PROOF_IMAGE_TYPES | {"application/pdf"}


@lru_cache(maxsize=4)
def _s3_client(region: str, access_key_id: str, secret_access_key: str) -> Any:
    """Reuse a regional S3 client for the configured, bucket-scoped credentials."""
    return boto3.client(
        "s3",
        region_name=region,
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
    )


def _s3_key(bucket: str, filename: str) -> str:
    if "/" in filename or "\\" in filename or ".." in filename:
        raise NotFoundError("File not found")
    return f"zippo/{bucket}/{filename}"


async def save_uploaded_file(
    *,
    settings: Settings,
    bucket: str,
    prefix: str,
    file: UploadFile,
    allowed_types: set[str],
    max_bytes: int = 5 * 1024 * 1024,
) -> str:
    """Validate and store a file locally or in private S3; return its API path."""
    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type not in allowed_types:
        raise ValidationError(
            f"Unsupported file type '{content_type or 'unknown'}'",
            details={"allowed_types": sorted(allowed_types)},
        )

    data = await file.read()
    if not data:
        raise ValidationError("Uploaded file is empty")
    if len(data) > max_bytes:
        raise ValidationError(
            f"Uploaded file exceeds maximum size of {max_bytes // (1024 * 1024)} MB"
        )

    ext = EXT_BY_CONTENT_TYPE[content_type]
    safe_prefix = "".join(ch for ch in prefix if ch.isalnum() or ch in ("-", "_"))[:40] or "file"
    filename = f"{safe_prefix}_{uuid7().hex[:12]}{ext}"

    if settings.s3_enabled:
        client = _s3_client(
            settings.s3_region,
            settings.s3_access_key_id or "",
            settings.s3_secret_access_key or "",
        )
        await asyncio.to_thread(
            client.put_object,
            Bucket=settings.s3_bucket,
            Key=_s3_key(bucket, filename),
            Body=data,
            ContentType=content_type,
        )
    else:
        target_dir = Path(settings.uploads_dir).resolve() / bucket
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / filename
        await asyncio.to_thread(target_path.write_bytes, data)
    return f"/v1/uploads/{bucket}/{filename}"


def resolve_uploaded_file(*, uploads_dir: str, bucket: str, filename: str) -> tuple[Path, str]:
    """Resolve an uploaded file path safely without directory traversal."""
    if "/" in filename or "\\" in filename or ".." in filename:
        raise NotFoundError("File not found")
    base_dir = (Path(uploads_dir).resolve() / bucket).resolve()
    target = (base_dir / filename).resolve()
    if target.parent != base_dir or not target.is_file():
        raise NotFoundError("File not found")
    media_type = CONTENT_TYPE_BY_EXT.get(target.suffix.lower(), "application/octet-stream")
    return target, media_type


async def read_uploaded_file(
    *,
    settings: Settings,
    bucket: str,
    filename: str,
) -> tuple[bytes, str]:
    """Read a validated upload from the active storage backend."""
    if not settings.s3_enabled:
        path, media_type = resolve_uploaded_file(
            uploads_dir=settings.uploads_dir,
            bucket=bucket,
            filename=filename,
        )
        return await asyncio.to_thread(path.read_bytes), media_type

    media_type = CONTENT_TYPE_BY_EXT.get(Path(filename).suffix.lower(), "application/octet-stream")
    client = _s3_client(
        settings.s3_region,
        settings.s3_access_key_id or "",
        settings.s3_secret_access_key or "",
    )
    try:
        result = await asyncio.to_thread(
            client.get_object,
            Bucket=settings.s3_bucket,
            Key=_s3_key(bucket, filename),
        )
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")
        if error_code in {"NoSuchKey", "404", "NotFound"}:
            raise NotFoundError("File not found") from exc
        raise

    body = result["Body"]
    try:
        content = await asyncio.to_thread(body.read)
    finally:
        await asyncio.to_thread(body.close)
    return content, media_type

#!/usr/bin/env bash
set -Eeuo pipefail

deploy_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
backend_dir="$(cd -- "$deploy_dir/.." && pwd)"
env_file="$backend_dir/.env.production"
compose_file="$deploy_dir/compose.production.yml"

if ! command -v aws >/dev/null 2>&1; then
  echo "AWS CLI is required to copy S3 uploads to the local volume." >&2
  exit 1
fi

if [[ ! -f "$env_file" ]]; then
  echo "Missing $env_file." >&2
  exit 1
fi

read_env_value() {
  local wanted="$1" line value
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%$'\r'}"
    if [[ "$line" == "$wanted="* ]]; then
      value="${line#*=}"
      printf '%s' "$value"
      return 0
    fi
  done < "$env_file"
  return 1
}

s3_enabled="$(read_env_value ZIPPO_S3_ENABLED || true)"
if [[ "$s3_enabled" != "true" ]]; then
  echo "Set ZIPPO_S3_ENABLED=true before migrating files from S3." >&2
  exit 1
fi

bucket="$(read_env_value ZIPPO_S3_BUCKET)"
access_key="$(read_env_value ZIPPO_S3_ACCESS_KEY_ID)"
secret_key="$(read_env_value ZIPPO_S3_SECRET_ACCESS_KEY)"
region="$(read_env_value ZIPPO_S3_REGION)"
if [[ -z "$bucket" || -z "$access_key" || -z "$secret_key" || -z "$region" ]]; then
  echo "S3 bucket, region, and access key values must be set in .env.production." >&2
  exit 1
fi

export AWS_ACCESS_KEY_ID="$access_key"
export AWS_SECRET_ACCESS_KEY="$secret_key"
export AWS_DEFAULT_REGION="$region"
unset access_key secret_key

temp_dir="$(mktemp -d)"
trap 'rm -rf -- "$temp_dir"' EXIT

aws s3 sync "s3://$bucket/zippo/" "$temp_dir/"
docker compose --env-file "$env_file" -f "$compose_file" cp "$temp_dir/." core-api:/app/uploads/
docker compose --env-file "$env_file" -f "$compose_file" exec -T -u 0 core-api \
  chown -R 10001:10001 /app/uploads

echo "S3 upload objects copied into the persistent local uploads volume. Set ZIPPO_S3_ENABLED=false and redeploy when ready."

#!/usr/bin/env bash
set -Eeuo pipefail

deploy_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
backend_dir="$(cd -- "$deploy_dir/.." && pwd)"
env_file="$backend_dir/.env.production"

if ! command -v curl >/dev/null 2>&1; then
  echo "curl is required to check the public HTTPS endpoint." >&2
  exit 1
fi

if [[ ! -f "$env_file" ]]; then
  echo "Missing $env_file." >&2
  exit 1
fi

domain="$(awk -F= '$1 == "ZIPPO_API_DOMAIN" { print $2; exit }' "$env_file" | tr -d '\r')"
if [[ ! "$domain" =~ ^[[:alnum:].-]+$ ]]; then
  echo "ZIPPO_API_DOMAIN must be an unquoted DNS hostname in $env_file." >&2
  exit 1
fi

health_url="https://$domain/health"
for attempt in {1..12}; do
  if curl --fail --silent --show-error --connect-timeout 5 --max-time 10 "$health_url"; then
    printf '\nHTTPS health check passed: %s\n' "$health_url"
    exit 0
  fi
  if (( attempt < 12 )); then
    sleep 5
  fi
done

echo "Health check failed after 12 attempts: $health_url" >&2
exit 1

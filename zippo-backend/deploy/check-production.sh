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

api_host="$(awk -F= '$1 == "ZIPPO_API_DOMAIN" { print $2; exit }' "$env_file" | tr -d '\r')"
if [[ ! "$api_host" =~ ^[[:alnum:].-]+$ ]]; then
  echo "ZIPPO_API_DOMAIN must be an unquoted DNS hostname or IPv4 address in $env_file." >&2
  exit 1
fi

check_url() {
  local label="$1"
  local url="$2"
  for attempt in {1..12}; do
    if curl --fail --silent --show-error --connect-timeout 5 --max-time 10 "$url"; then
      printf '\nHTTPS %s health check passed: %s\n' "$label" "$url"
      return 0
    fi
    if (( attempt < 12 )); then
      sleep 5
    fi
  done
  echo "Health check failed after 12 attempts ($label): $url" >&2
  return 1
}

check_url "core-api" "https://$api_host/health"
check_url "mobility-api" "https://$api_host/health/mobility"

internal_status="$(curl --silent --output /dev/null --write-out '%{http_code}' --connect-timeout 5 --max-time 10 "https://$api_host/internal/v1/config/active")"
if [[ "$internal_status" != "403" ]]; then
  echo "Expected /internal/v1/config/active to be blocked with 403, got: $internal_status" >&2
  exit 1
fi
echo "Internal endpoint protection verified (HTTP 403)."

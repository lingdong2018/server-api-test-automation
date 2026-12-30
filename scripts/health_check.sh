#!/usr/bin/env bash
# Linux server + HTTP health check.
#
# Examples:
#   bash scripts/health_check.sh --json
#   bash scripts/health_check.sh --url http://127.0.0.1:18080/health --json
#
# Exit code: 0 = healthy, 1 = HTTP failure or resource threshold exceeded.

set -u

URL=""
TIMEOUT="5"
JSON_OUTPUT="false"
DISK_PATH="/"
DISK_LIMIT="90"
MEMORY_LIMIT="95"

usage() {
  cat <<'EOF'
Usage: health_check.sh [--url URL] [--timeout SECONDS] [--disk-path PATH]
                       [--disk-limit PERCENT] [--memory-limit PERCENT] [--json]
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --url)
      URL="${2:-}"
      shift 2
      ;;
    --timeout)
      TIMEOUT="${2:-5}"
      shift 2
      ;;
    --disk-path)
      DISK_PATH="${2:-/}"
      shift 2
      ;;
    --disk-limit)
      DISK_LIMIT="${2:-90}"
      shift 2
      ;;
    --memory-limit)
      MEMORY_LIMIT="${2:-95}"
      shift 2
      ;;
    --json)
      JSON_OUTPUT="true"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

http_status="skipped"
http_code="0"
http_time_ms="0"

if [ -n "$URL" ]; then
  if command -v curl >/dev/null 2>&1; then
    result="$(curl -sS -o /dev/null \
      -w '%{http_code} %{time_total}' \
      --max-time "$TIMEOUT" "$URL" 2>/dev/null || echo '000 0')"
    http_code="${result%% *}"
    # Normalize values such as 000 so JSON output stays valid.
    http_code="$((10#$http_code))"
    time_total="${result##* }"
    http_time_ms="$(awk -v t="$time_total" 'BEGIN { printf "%.0f", t * 1000 }')"
    if [ "$http_code" -ge 200 ] && [ "$http_code" -lt 400 ]; then
      http_status="ok"
    else
      http_status="fail"
    fi
  else
    http_status="curl_not_found"
  fi
fi

disk_usage_percent="$(df -P "$DISK_PATH" 2>/dev/null | awk 'NR == 2 { gsub(/%/, "", $5); print $5 }')"
disk_usage_percent="${disk_usage_percent:-0}"

memory_usage_percent="0"
if [ -r /proc/meminfo ]; then
  memory_usage_percent="$(awk '
    /MemTotal:/ { total = $2 }
    /MemAvailable:/ { available = $2 }
    END {
      if (total > 0) printf "%.0f", (total - available) * 100 / total;
      else print 0
    }' /proc/meminfo)"
fi

load_average="0"
if [ -r /proc/loadavg ]; then
  load_average="$(awk '{ print $1 }' /proc/loadavg)"
fi

status="ok"
exit_code="0"
if [ "$http_status" = "fail" ] || [ "$http_status" = "curl_not_found" ]; then
  status="fail"
  exit_code="1"
fi
if [ "$disk_usage_percent" -ge "$DISK_LIMIT" ] || [ "$memory_usage_percent" -ge "$MEMORY_LIMIT" ]; then
  status="fail"
  exit_code="1"
fi

if [ "$JSON_OUTPUT" = "true" ]; then
  printf '{"status":"%s","http_status":"%s","http_code":%s,"http_time_ms":%s,"disk_usage_percent":%s,"memory_usage_percent":%s,"load_average":%s}\n' \
    "$status" "$http_status" "$http_code" "$http_time_ms" \
    "$disk_usage_percent" "$memory_usage_percent" "$load_average"
else
  echo "status: $status"
  echo "http_status: $http_status"
  echo "http_code: $http_code"
  echo "http_time_ms: $http_time_ms"
  echo "disk_usage_percent: $disk_usage_percent"
  echo "memory_usage_percent: $memory_usage_percent"
  echo "load_average: $load_average"
fi

exit "$exit_code"

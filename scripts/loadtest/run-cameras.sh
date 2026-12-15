#!/usr/bin/env bash
set -euo pipefail

script_directory=$(dirname -- "${BASH_SOURCE[0]}")
test_id=${TEST_ID:-camera-list-$(date +%Y%m%d-%H%M%S)}

exec docker run --rm --network host -i \
  -e API_BASE_URL="${API_BASE_URL:-http://127.0.0.1:2500}" \
  -e API_RPS="${API_RPS:-10}" \
  -e TEST_DURATION="${TEST_DURATION:-60s}" \
  -e K6_PROMETHEUS_RW_SERVER_URL="${PROMETHEUS_WRITE_URL:-http://127.0.0.1:9090/api/v1/write}" \
  -e 'K6_PROMETHEUS_RW_TREND_STATS=p(95)' \
  -e K6_PROMETHEUS_RW_PUSH_INTERVAL=1s \
  "${K6_IMAGE:-grafana/k6:2.4.0}" run -o experimental-prometheus-rw \
  --tag "testid=$test_id" - < "$script_directory/cameras.js"

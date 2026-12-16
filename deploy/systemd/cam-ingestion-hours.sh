#!/usr/bin/env bash
set -euo pipefail

# Use the device timezone even if the user session overrides TZ.
unset TZ
hour=$(date +%H)
if (( 10#$hour >= 8 && 10#$hour < 17 )); then
    systemctl --user start cam-ingestion.service
else
    systemctl --user stop cam-ingestion.service
fi

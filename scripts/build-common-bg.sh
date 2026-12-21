#!/bin/bash
# Run the common OS build up to a stage, logging to $WORK/logs/pipeline.log,
# and record the real exit status in $WORK/logs/pipeline.status.
# Usage: build-common-bg.sh [STAGE]   (default: boot)
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
mkdir -p "$WORK/logs"
target="${1:-boot}"
echo "running" > "$WORK/logs/pipeline.status"
bash "$PROJECT/scripts/connectos-build.sh" upto "$target" > "$WORK/logs/pipeline.log" 2>&1
rc=$?
echo "exit=$rc target=$target finished=$(date -u +%FT%TZ)" > "$WORK/logs/pipeline.status"
tail -n 40 "$WORK/logs/pipeline.log"
echo "PIPELINE_EXIT=$rc"
exit "$rc"

#!/bin/bash
# Static checks of the ConnectOS source tree (no build required):
# bash syntax of every script and recipe, Python byte-compilation, JSON and
# XML well-formedness, and shellcheck when it is installed.
set -o nounset -o pipefail
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
fail=0
# Six files at a time; every file is checked and every failure is reported.
each() { xargs -r -d '\n' -n1 -P6 bash -c "$1"' 2>&1 || { echo "FAIL $0"; exit 1; }' || fail=1; }
{ find scripts tests branding build packages config -name '*.sh'
  echo config/common/initramfs/init; echo config/common/initramfs/connectos-mkinitramfs
  echo config/common/updater/11_connectos; } | sort | each 'bash -n "$0"'
# Compiled in memory only: nothing is written.
{ find scripts tests branding -name '*.py'
  grep -rlE '^#!/usr/bin/(env )?python3' config; } | sort -u |
  each 'python3 -I -c "import sys; compile(open(sys.argv[1]).read(), sys.argv[1], \"exec\")" "$0"'
find branding config -name '*.json' | each 'python3 -I -c "import json,sys; json.load(open(sys.argv[1]))" "$0"'
find branding config -name '*.svg' -o -name '*.xml' -o -name '*.policy' |
  each 'python3 -I -c "import sys,xml.dom.minidom as m; m.parse(sys.argv[1])" "$0"'
if command -v shellcheck >/dev/null; then
  shellcheck -S error scripts/*.sh scripts/lib/*.sh tests/*.sh branding/build-branding.sh || fail=1
fi
[ "$fail" = 0 ] && echo "lint: OK" || echo "lint: FAILED"
exit "$fail"

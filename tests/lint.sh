#!/bin/bash
# Static checks of the ConnectOS source tree (no build required):
# bash syntax of every script and recipe, Python byte-compilation, JSON and
# XML well-formedness, and shellcheck when it is installed.
set -o nounset -o pipefail
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
fail=0
while IFS= read -r f; do
  bash -n "$f" 2>&1 || { echo "FAIL bash -n $f"; fail=1; }
done < <( { find scripts tests branding build packages -name '*.sh'; \
            echo config/common/initramfs/init; \
            echo config/common/initramfs/connectos-mkinitramfs; } | sort )
while IFS= read -r f; do
  python3 -I -m py_compile "$f" 2>&1 || { echo "FAIL python $f"; fail=1; }
done < <( { find scripts tests branding -name '*.py'; \
            echo config/common/software/connectos-software; echo config/common/software/connectos-software-helper; \
            echo config/common/cpkg/cpkg; echo config/common/tools/connectos-appearance; echo config/common/tools/connectos-accentd; \
            echo config/common/initramfs/connectos-cpio; } | sort )
find . -name '__pycache__' -prune -exec rm -rf {} + 2>/dev/null
while IFS= read -r f; do
  python3 -I -c 'import json,sys; json.load(open(sys.argv[1]))' "$f" 2>&1 || { echo "FAIL json $f"; fail=1; }
done < <(find branding config -name '*.json')
while IFS= read -r f; do
  python3 -I -c 'import sys,xml.dom.minidom as m; m.parse(sys.argv[1])' "$f" 2>&1 || { echo "FAIL xml $f"; fail=1; }
done < <(find branding config -name '*.svg' -o -name '*.xml' -o -name '*.policy')
if command -v shellcheck >/dev/null; then
  shellcheck -S error scripts/*.sh scripts/lib/*.sh tests/*.sh branding/build-branding.sh || fail=1
fi
[ "$fail" = 0 ] && echo "lint: OK" || echo "lint: FAILED"
exit "$fail"

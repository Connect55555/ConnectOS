#!/bin/bash
# Run the ConnectOS test suite for one ISO in BIOS and UEFI mode and store the
# reports in out/build-reports/.
#   tests/run-tests.sh base|kde|gnome
set -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
ED="${1:?usage: run-tests.sh base|kde|gnome}"
case "$ED" in base) N=ConnectOS-Base;; kde) N=ConnectOS-KDE;; gnome) N=ConnectOS-GNOME;; esac
ISO="$WORK/iso/$N.iso"
[ -f "$ISO" ] || { echo "no ISO at $ISO (run make-iso.sh $ED)" >&2; exit 1; }
R="$OUT_WIN/build-reports"; mkdir -p "$R"
rc=0
for fw in bios uefi; do
  python3 -I "$PROJECT/tests/qemu-test.py" "$ISO" --firmware "$fw" --edition "$ED" \
    --report "$R/test-$ED-$fw.txt" --screenshot "$R/test-$ED-$fw.png" || rc=1
done
[ "$rc" = 0 ] && echo "tests: $N passed in BIOS and UEFI mode" || echo "tests: $N FAILED (see $R)"
exit "$rc"

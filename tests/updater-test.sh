#!/bin/bash
# Test connectos-update's rules inside a ConnectOS system (its own Python, OpenSSL
# and GRUB), without a virtual machine.
#
#   tests/updater-test.sh [ROOTFS] [REPORT]        (as root, inside WSL)
#
# The root file system is only the lower layer of a temporary overlay, in a
# private mount and network namespace: nothing in it is changed.
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
ROOTFS="${1:-$WORK/editions/gnome/rootfs}"; REPORT="${2:-/dev/null}"
[ "$(id -u)" = 0 ] || { echo "run as root" >&2; exit 1; }
[ -x "$ROOTFS/usr/bin/python3" ] || { echo "no ConnectOS system in $ROOTFS" >&2; exit 1; }
T="$(mktemp -d /var/tmp/updater-test.XXXXXX)"; trap 'rm -rf "$T"' EXIT
export PROJECT ROOTFS T
mkdir -p "$T"/{upper,work,root}
unshare --mount --net --pid --fork bash -c '
  set -e
  mount --make-rprivate /
  mount -t overlay overlay -o "lowerdir=$ROOTFS,upperdir=$T/upper,workdir=$T/work" "$T/root"
  mount -t proc proc "$T/root/proc"
  mount --rbind /dev "$T/root/dev"
  mount -t tmpfs tmpfs "$T/root/tmp"
  install -m755 "$PROJECT/config/common/cpkg/cpkg" "$PROJECT/config/common/updater/connectos-update" "$T/root/usr/bin/"
  install -m644 "$PROJECT/tests/updater-test.py" "$T/root/tmp/"
  exec env -i PATH=/usr/bin:/usr/sbin LC_ALL=C.UTF-8 HOME=/root chroot "$T/root" /usr/bin/python3 -I /tmp/updater-test.py
' | tee "$REPORT"

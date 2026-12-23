#!/bin/bash
# Test cpkg on the real ConnectOS base system (its own Python and OpenSSL).
#
#   tests/cpkg-test.sh [ROOTFS] [REPORT]        (as root, inside WSL)
#
# The root file system is only the lower layer of a temporary overlay, in a
# private mount and network namespace: nothing in it is changed.
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
ROOTFS="${1:-$LFS}"; REPORT="${2:-/dev/null}"
[ "$(id -u)" = 0 ] || { echo "run as root" >&2; exit 1; }
[ -x "$ROOTFS/usr/bin/python3" ] || { echo "no ConnectOS system in $ROOTFS" >&2; exit 1; }
ALL="$(mktemp -d /var/tmp/cpkg-test.XXXXXX)"; trap 'rm -rf "$ALL"' EXIT
export PROJECT ROOTFS

part() {    # part ID ARGS: one part of the tests, in its own copy of the system
export T="$ALL/$1" ARGS="${*:2}"
mkdir -p "$T"/{upper,work,root}
unshare --mount --net --pid --fork bash -c '
  set -e
  mount --make-rprivate /
  mount -t overlay overlay -o "lowerdir=$ROOTFS,upperdir=$T/upper,workdir=$T/work" "$T/root"
  mount -t proc proc "$T/root/proc"
  mount --rbind /dev "$T/root/dev"
  mount -t tmpfs tmpfs "$T/root/tmp"
  install -m755 "$PROJECT/config/common/cpkg/cpkg" "$T/root/usr/bin/cpkg"
  install -m644 "$PROJECT/tests/cpkg-test.py" "$T/root/tmp/cpkg-test.py"
  exec env -i PATH=/usr/bin:/usr/sbin LC_ALL=C.UTF-8 HOME=/root \
    chroot "$T/root" /bin/bash -c "ip link set lo up && exec python3 -I /tmp/cpkg-test.py $ARGS"
' >"$ALL/$1.log" 2>&1
}

pids=()
for i in 1 2; do part "rest$i" rest "$i/2" & pids+=($!); done
for i in 1 2 3 4; do part "crash$i" crash "$i/4" & pids+=($!); done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
cat "$ALL"/{rest?,crash?}.log | tee "$REPORT"
[ "$rc" = 0 ] && echo "cpkg: all parts passed" || echo "cpkg: FAILED"
exit "$rc"

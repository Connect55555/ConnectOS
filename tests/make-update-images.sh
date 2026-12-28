#!/bin/bash
# Make versions of an edition for tests/update-vm-test.py: two good ones and two
# that cannot start. They are signed with a key made here, never with the real one.
#
#   tests/make-update-images.sh kde|gnome OUT-DIR [VERSION...]      (as root)
#
# They are made from the files of the last release ISO (stripped, as users get
# them) and what has changed in the edition since.
#
# next     the edition as it is now
# later    the same with other settings and a program of its own
# noinit   nothing to start after the kernel
# nologin  everything starts, except the login screen
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
ED="$1" OUT="$2"; shift 2
[ $# -gt 0 ] || set -- next later noinit nologin
ROOT="$WORK/editions/$ED/rootfs"; BASE="$WORK/iso/$ED/base"
[ -f "$WORK/iso/$ED/release-system" ] || { echo "make a release ISO of $ED first" >&2; exit 1; }
mkdir -p "$OUT/stable/packages" "$OUT/sfs"
[ -f "$OUT/key" ] || { openssl genpkey -algorithm ed25519 -out "$OUT/key"; openssl pkey -in "$OUT/key" -pubout -out "$OUT/stable/test.pem"; }

for v in "$@"; do
  export v ED ROOT BASE NEWER="$WORK/iso/$ED/release-system" PROJECT OUT T="$OUT/work-$ED-$v"
  mkdir -p "$T"/{upper,ovl,root}
  unshare --mount bash -ec '
    mount --make-rprivate /
    mount -t overlay overlay -o "lowerdir=$BASE,upperdir=$T/upper,workdir=$T/ovl" "$T/root"
    R="$T/root"; n=1
    (cd "$ROOT"; find usr etc boot opt \( -type f -o -type l \) -cnewer "$NEWER" -print0) >"$T/changed"
    rsync -aHAX --numeric-ids --from0 --files-from="$T/changed" "$ROOT/" "$R/"
    case $v in
      later) n=2; echo "ConnectOS, a later version" >"$R/etc/issue"; echo new >"$R/etc/connectos-test-new"
             rm "$R/etc/lsb-release"; echo "# later" >>"$R/etc/vimrc"
             printf "#!/bin/sh\necho part of the system\n" >"$R/usr/bin/connectos-test-later"; chmod 755 "$R/usr/bin/connectos-test-later" ;;
      noinit) n=3; rm "$R/usr/lib/systemd/systemd" ;;
      nologin) n=4; for f in sddm gdm; do [ ! -e "$R/usr/lib/systemd/system/$f.service" ] ||
               sed -i "s|^ExecStart=.*|ExecStart=/usr/bin/sleep infinity|" "$R/usr/lib/systemd/system/$f.service"; done ;;
    esac
    python3 -I "$PROJECT/scripts/write-release-info.py" "$R" "$ED" "0.1.0 Test $v" "209901010$n"
    rm -f "$OUT/sfs/$ED-$v.sfs"
    mksquashfs "$R" "$OUT/sfs/$ED-$v.sfs" -comp zstd -Xcompression-level 1 -b 1M -noappend -no-progress -wildcards \
      -e "tmp/*" "proc/*" "sys/*" "dev/*" "run/*" >/dev/null'
  rm -rf "$T"
  python3 -I "$PROJECT/scripts/make-system-manifest.py" "$OUT/system-$ED-$v.json" --key "$OUT/key" \
    --url "http://127.0.0.1:8099/sfs" --note "Test version $v" "$OUT/sfs/$ED-$v.sfs"
done

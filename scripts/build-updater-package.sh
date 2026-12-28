#!/bin/bash
# Build the package that brings connectos-update and the Updates window to
# ConnectOS 0.1.0 Beta 4, which was published without them. Newer images have both.
#
#   scripts/build-updater-package.sh [OUT-DIR]     (as root; default: $WORK/packages/out)
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
OUT="${1:-$WORK/packages/out}"; ROOT="$WORK/editions/gnome/rootfs"; U="$PROJECT/config/common/updater"
mkdir -p "$OUT"
export T OUT ROOT PROJECT; T="$(mktemp -d /var/tmp/updater-package.XXXXXX)"; trap 'rm -rf "$T"' EXIT
umask 022
python3 -I "$PROJECT/scripts/install-cpkg.py" --updater "$T/tree"
# What Beta 4's settings were, to tell which ones the user has changed.
install -Dm644 -t "$T/tree/usr/lib/connectos/etc-defaults" "$U"/etc-defaults/*.json
find "$T/tree" -type d -exec chmod 755 {} +
cat >"$T/package.toml" <<EOF
name = "connectos-updater"
version = "$(cat "$U/version")"
release = ${RELEASE:-1}
arch = "any"
title = "Updates"
description = "Keep ConnectOS itself up to date"
details = "Brings system updates to ConnectOS 0.1.0 Beta 4. A new version is installed beside the one you use and started once; if it does not reach the login screen, the old one comes back by itself."
homepage = "https://github.com/Connect55555/ConnectOS"
license = "GPL-3.0-or-later"
category = "System"
launch = "org.connectos.Updater.desktop"
depends = ["connectos>=0.1.0"]
EOF
# The system's own Python: packages are compressed with its zstd module.
unshare --mount bash -ec '
  mount --make-rprivate /
  chroot "$ROOT" /usr/bin/rsvg-convert -w 128 -h 128 <"$T/tree/usr/share/icons/hicolor/scalable/apps/org.connectos.Updater.svg" >"$T/icon.png"
  install -m755 "$PROJECT/config/common/cpkg/cpkg" "$T/cpkg-tool"; mkdir "$T/out"
  mount --bind "$T" "$ROOT/mnt"
  chroot "$ROOT" /usr/bin/python3 -I /mnt/cpkg-tool build /mnt/package.toml /mnt/tree -o /mnt/out --icon /mnt/icon.png >/dev/null'
rm -f "$OUT"/connectos-updater-*.cpkg.tar.zst
cp "$T"/out/*.cpkg.tar.zst "$OUT/"
ls -l "$OUT"/connectos-updater-*.cpkg.tar.zst

#!/bin/bash
# ConnectOS: settings that every desktop edition has, for the finished edition root.
#
#   config/common/configure-desktop.sh ROOT EDITION-CONFIG-DIR
#
# Called at the end of config/<edition>/configure.sh. Safe to run again.
set -o errexit -o nounset -o pipefail
ROOT="${1:?usage: configure-desktop.sh ROOT EDITION-CONFIG-DIR}"
EDITION="${2:?usage: configure-desktop.sh ROOT EDITION-CONFIG-DIR}"
COMMON="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"

# Which program opens what. Every program named must be installed.
install -Dm644 "$EDITION/mimeapps.list" "$ROOT/etc/xdg/mimeapps.list"
sed -n 's/^[^#=]*=//p' "$EDITION/mimeapps.list" | sort -u | while read -r app; do
  [ -f "$ROOT/usr/share/applications/$app" ] || { echo "configure: default program $app is not installed" >&2; exit 1; }
done
install -Dm644 "$COMMON/browser/policies.json" "$ROOT/usr/lib/connectos-browser/distribution/policies.json"
install -Dm644 "$COMMON/browser/connectos.js" "$ROOT/usr/lib/connectos-browser/browser/defaults/preferences/connectos.js"

# NetworkManager runs the network; the common OS used systemd-networkd.
chroot "$ROOT" systemctl disable systemd-networkd.service systemd-networkd.socket \
  systemd-networkd-varlink.socket systemd-networkd-varlink-metrics.socket \
  systemd-networkd-resolve-hook.socket systemd-networkd-wait-online.service
rm -f "$ROOT/etc/systemd/network/80-connectos-wired.network"
chroot "$ROOT" systemctl enable NetworkManager.service
# Documents, Pictures, Music and the other folders in every home.
chroot "$ROOT" systemctl --global enable xdg-user-dirs.service

# Caches for files that the branding step added.
chroot "$ROOT" gtk-update-icon-cache -qtf /usr/share/icons/hicolor
chroot "$ROOT" update-desktop-database -q /usr/share/applications
chroot "$ROOT" update-mime-database /usr/share/mime
chroot "$ROOT" fc-cache -f
for want in "Inter=Inter Variable" "sans-serif=Inter Variable" "monospace=JetBrains Mono"; do
  got="$(chroot "$ROOT" fc-match -f '%{family[0]}' "${want%%=*}")"
  [ "$got" = "${want#*=}" ] || { echo "configure: font ${want%%=*} is $got, not ${want#*=}" >&2; exit 1; }
done

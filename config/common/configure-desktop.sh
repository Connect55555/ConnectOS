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

# The disk installer. Its menu entry is added in the live system only.
[ -x "$ROOT/usr/bin/calamares" ] || { echo "configure: Calamares is not installed" >&2; exit 1; }
C="$ROOT/usr/share/calamares"
rm -rf "$C/modules"
install -Dm644 "$COMMON/installer/settings.conf" "$C/settings.conf"
install -Dm644 -t "$C/modules" "$COMMON/installer/modules/"*.conf
install -Dm755 -t "$ROOT/usr/lib/connectos/installer" "$COMMON/installer/"{finish-installation,start-installer}
install -Dm644 -t "$ROOT/usr/lib/connectos/installer" "$COMMON/installer/org.connectos.Installer.desktop"
install -Dm644 -t "$ROOT/usr/share/icons/hicolor/scalable/apps" "$COMMON/installer/org.connectos.Installer.svg"
chroot "$ROOT" gtk-update-icon-cache -qtf /usr/share/icons/hicolor
install -Dm644 "$COMMON/grub-default" "$ROOT/etc/default/grub"
grub-mkfont -s 16 -o "$ROOT/usr/share/grub/themes/connectos/jetbrains-mono-16.pf2" \
  "$ROOT/usr/share/fonts/jetbrains-mono/JetBrainsMono[wght].ttf" 2>/dev/null
# GRUB reads its theme from /boot: updated versions keep their /usr elsewhere.
rm -rf "$ROOT/boot/grub/themes"
install -d "$ROOT/boot/grub/themes"
cp -r "$ROOT/usr/share/grub/themes/connectos" "$ROOT/boot/grub/themes/connectos"
# Every language glibc knows can be chosen; locale-gen builds the chosen ones.
install -Dm755 "$COMMON/installer/locale-gen" "$ROOT/usr/bin/locale-gen"
{ echo "# Languages for locale-gen. Remove the # of a line to have it built."
  find "$ROOT/usr/share/i18n/locales" -type f -printf '%f\n' | grep -E '^[a-z]{2,3}_[A-Z]{2}(@[a-z]+)?$' | LC_ALL=C sort |
    sed -E 's/^([^@]*)(@.*)?$/#\1.UTF-8\2 UTF-8/'
} > "$ROOT/etc/locale.gen"

# Start code that is newer than the common OS this edition was made from.
I="$ROOT/usr/lib/connectos/initramfs/init"
if ! cmp -s "$COMMON/initramfs/init" "$I"; then
  install -m755 "$COMMON/initramfs/init" "$I.new"
  install -m755 "$COMMON/initramfs/connectos-mkinitramfs" "$ROOT/usr/sbin/connectos-mkinitramfs"
  mv "$I" "$I.old"; mv "$I.new" "$I"
  bash "$COMMON/initramfs/connectos-mkinitramfs" --root "$ROOT" || { mv "$I.old" "$I"; exit 1; }
  rm -f "$I.old"
fi

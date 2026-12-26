#!/bin/bash
# ConnectOS KDE edition: system defaults, applied to the finished edition root.
#
#   config/kde/configure.sh ROOT      (called by scripts/build-edition.sh)
#
# Safe to run again.
set -o errexit -o nounset -o pipefail
ROOT="${1:?usage: configure.sh ROOT}"
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
[ -x "$ROOT/usr/bin/plasmashell" ] || { echo "configure: no Plasma in $ROOT" >&2; exit 1; }
missing() { echo "configure: $*" >&2; exit 1; }

# Defaults for every user, and the login screen.
install -d "$ROOT/etc/xdg" "$ROOT/etc/sddm.conf.d"
install -m644 "$HERE/xdg/"* "$ROOT/etc/xdg/"

# Now and then plasmashell does not end when the computer is switched off from a
# terminal just after signing in. It has nothing left to save by then: do not wait
# the 40 seconds that Plasma allows it.
install -d "$ROOT/usr/lib/systemd/user/plasma-plasmashell.service.d"
printf '[Service]\nTimeoutStopSec=10s\n' > "$ROOT/usr/lib/systemd/user/plasma-plasmashell.service.d/connectos.conf"
install -m644 "$HERE/sddm.conf" "$ROOT/etc/sddm.conf.d/10-connectos.conf"
install -Dm644 -t "$ROOT/usr/share/konsole" "$HERE/konsole/"*
chroot "$ROOT" systemctl enable sddm.service
chroot "$ROOT" systemctl set-default graphical.target

# Everything these settings name must be there: Plasma falls back to its own
# look without a word.
S="$ROOT/usr/share"
for f in "$S/sddm/themes/connectos/Main.qml" "$S/wayland-sessions/plasma.desktop" "$S/icons/breeze-dark/index.theme" \
  "$S/icons/breeze_cursors/index.theme" "$S/wallpapers/ConnectOS-Aurora/metadata.json" \
  "$S/plasma/desktoptheme/ConnectOS-Glass-Frosted/metadata.json" "$ROOT/usr/bin/kwin_wayland" \
  "$S/color-schemes/ConnectOSGlassDark.colors" "$S/color-schemes/ConnectOSGlassLight.colors" \
  "$S/aurorae/themes/ConnectOS-Glass-Dark/metadata.desktop" "$S/aurorae/themes/ConnectOS-Glass-Light/metadata.desktop"; do
  [ -e "$f" ] || missing "${f#"$ROOT"} is not installed"
done
[ -n "$(find "$ROOT/usr/lib" -name 'org.kde.kwin.aurorae.v2.so')" ] || missing "Aurorae is not installed"
grep -oE 'applications:[A-Za-z0-9.-]+' "$HERE/look-and-feel/org.connectos.glass.desktop/contents/layouts/"*.js |
  sed 's/.*applications://' | while read -r app; do
  [ -f "$S/applications/$app" ] || missing "panel program $app is not installed"
done

# Test programs of the libraries stay installed, but out of the menu.
for app in avahi-discover bssh bvnc org.gnome.Adwaita1.Demo; do
  [ ! -f "$S/applications/$app.desktop" ] ||
    chroot "$ROOT" desktop-file-edit --set-key=NoDisplay --set-value=true "/usr/share/applications/$app.desktop"
done

bash "$HERE/../common/configure-desktop.sh" "$ROOT" "$HERE"

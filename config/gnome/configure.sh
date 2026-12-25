#!/bin/bash
# ConnectOS GNOME edition: system defaults, applied to the finished edition root.
#
#   config/gnome/configure.sh ROOT      (called by scripts/build-edition.sh)
#
# Safe to run again.
set -o errexit -o nounset -o pipefail
ROOT="${1:?usage: configure.sh ROOT}"
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
[ -x "$ROOT/usr/bin/gnome-shell" ] || { echo "configure: no GNOME Shell in $ROOT" >&2; exit 1; }

# Defaults, and the Glass extension's settings. The extension reads its schema
# from its own "schemas" folder if it has one; ConnectOS installs it as part of
# the system, so the schema lives with all the others instead.
SCHEMAS="$ROOT/usr/share/glib-2.0/schemas"
EXT="$ROOT/usr/share/gnome-shell/extensions/connectos-glass@connectos.org"
install -m644 "$HERE/glib-2.0/schemas/"*.override "$SCHEMAS/"
install -m644 "$HERE/extensions/connectos-glass@connectos.org/schemas/"*.xml "$SCHEMAS/"
rm -rf "$EXT/schemas"
# --strict: a misspelt key or a bad value stops the build.
chroot "$ROOT" glib-compile-schemas --strict /usr/share/glib-2.0/schemas

# Every favourite in the dock must be an installed program.
sed -n "s/^favorite-apps=//p" "$HERE/glib-2.0/schemas/90_connectos.gschema.override" \
  | grep -oE "[A-Za-z0-9.-]+\.desktop" | while read -r app; do
  [ -f "$ROOT/usr/share/applications/$app" ] || { echo "configure: favourite $app is not installed" >&2; exit 1; }
done

chroot "$ROOT" systemctl enable gdm.service

# Demos and test programs of the libraries stay installed, but out of the menu.
for app in org.gnome.Adwaita1.Demo org.gtk.Demo4 org.gtk.gtk4.NodeEditor org.gtk.PrintEditor4 \
  org.gtk.Shaper org.gtk.WidgetFactory4 gtk3-demo gtk3-icon-browser gtk3-widget-factory \
  org.gnome.Vte.App.Gtk3 org.gnome.Vte.App.Gtk4 org.gnome.Mutter.Mdk; do
  [ -f "$ROOT/usr/share/applications/$app.desktop" ] || { echo "configure: no menu entry $app" >&2; exit 1; }
  chroot "$ROOT" desktop-file-edit --set-key=NoDisplay --set-value=true "/usr/share/applications/$app.desktop"
done

bash "$HERE/../common/configure-desktop.sh" "$ROOT" "$HERE"

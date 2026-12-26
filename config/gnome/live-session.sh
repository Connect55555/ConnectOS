#!/bin/bash
# ConnectOS GNOME edition: extra set-up of the live system. make-iso.sh runs
# this inside a chroot of the ISO's copy, so installed systems do not get it.
set -o errexit -o nounset -o pipefail

# Go straight to the desktop of the "live" user (who has no password).
install -d /etc/gdm
cat > /etc/gdm/custom.conf << "EOF"
[daemon]
AutomaticLoginEnable=True
AutomaticLogin=live
EOF

# No screen lock and no blanking while trying or installing ConnectOS.
cat > /usr/share/glib-2.0/schemas/95_connectos-live.gschema.override << "EOF"
[org.gnome.desktop.screensaver]
lock-enabled=false

[org.gnome.desktop.session]
idle-delay=uint32 0
EOF
# The disk installer first in the dash.
favorites="$(sed -n 's/^favorite-apps=\[//p' /usr/share/glib-2.0/schemas/90_connectos.gschema.override)"
[ -n "$favorites" ]
printf "\n[org.gnome.shell]\nfavorite-apps=['org.connectos.Installer.desktop', %s\n" "$favorites" \
  >> /usr/share/glib-2.0/schemas/95_connectos-live.gschema.override
glib-compile-schemas --strict /usr/share/glib-2.0/schemas

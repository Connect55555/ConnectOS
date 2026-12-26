#!/bin/bash
# ConnectOS KDE edition: extra set-up of the live system. make-iso.sh runs
# this inside a chroot of the ISO's copy, so installed systems do not get it.
set -o errexit -o nounset -o pipefail

# Go straight to the desktop of the "live" user (who has no password).
cat > /etc/sddm.conf.d/20-connectos-live.conf << "EOF"
[Autologin]
User=live
Session=plasma
EOF

# No screen lock, no blanking and no standby while trying or installing ConnectOS.
cat >> /etc/xdg/kscreenlockerrc << "EOF"

[Daemon]
Autolock=false
LockOnResume=false
Timeout=0
EOF
for source in AC Battery LowBattery; do
  printf '[%s][Display]\nDimDisplayWhenIdle=false\nTurnOffDisplayWhenIdle=false\n\n[%s][SuspendAndShutdown]\nAutoSuspendAction=0\n\n' \
    "$source" "$source"
done > /etc/xdg/powerdevilrc

# "live" has no password to unlock the screen with, so any answer will do.
sed -i '/pam_succeed_if/,/^auth.*include/s/^auth.*include.*/auth     required       pam_permit.so/' /etc/pam.d/kde
grep -q '^auth.*pam_permit.so' /etc/pam.d/kde

# The disk installer first in the dock. The panel is made from this layout at the
# first login, and falls back to the widget's own defaults.
for f in /usr/share/plasma/look-and-feel/org.connectos.glass.desktop/contents/layouts/*.js; do
  sed -i 's|^tasks.writeConfig("launchers", \[|&\n    "applications:org.connectos.Installer.desktop",|' "$f"
  grep -q 'org.connectos.Installer' "$f"
done

# The keyboard chosen in the installer has to count at once, or its password would
# be typed on another layout than the one at the next login. The installer tells
# the system (locale1); have KWin listen to that instead of to the user's settings.
unit=/usr/lib/systemd/user/plasma-kwin_wayland.service
start="$(sed -n 's/^ExecStart=//p' "$unit")"
[ -n "$start" ]
install -d "/etc/systemd/user/${unit##*/}.d"
printf '[Service]\nExecStart=\nExecStart=%s --locale1\n' "$start" > "/etc/systemd/user/${unit##*/}.d/connectos-live.conf"

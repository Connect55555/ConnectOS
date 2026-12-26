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

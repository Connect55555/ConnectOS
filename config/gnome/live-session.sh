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

# "live" has no password that sudo could ask for.
echo "live ALL=(ALL) NOPASSWD: ALL" > /etc/sudoers.d/90-connectos-live
chmod 0440 /etc/sudoers.d/90-connectos-live
visudo -cq

# The same for windows that ask for an administrator (Software, GParted, Disks):
# they would insist on a password that "live" does not have. Installed systems
# do not get this file.
cat > /etc/polkit-1/rules.d/45-connectos-live.rules << "EOF"
polkit.addRule(function(action, subject) {
    if (subject.user == "live" && subject.local && subject.active)
        return polkit.Result.YES;
});
EOF
chmod 0644 /etc/polkit-1/rules.d/45-connectos-live.rules

# No screen lock and no blanking while trying or installing ConnectOS.
cat > /usr/share/glib-2.0/schemas/95_connectos-live.gschema.override << "EOF"
[org.gnome.desktop.screensaver]
lock-enabled=false

[org.gnome.desktop.session]
idle-delay=uint32 0
EOF
glib-compile-schemas --strict /usr/share/glib-2.0/schemas

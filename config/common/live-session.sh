#!/bin/bash
# ConnectOS: set-up of the live system that every edition has. make-iso.sh runs
# this inside a chroot of the ISO's copy, so installed systems do not get it.
set -o errexit -o nounset -o pipefail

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

# The way into the disk installer. Installed systems do not get it.
install -Dm644 -t /usr/share/applications /usr/lib/connectos/installer/org.connectos.Installer.desktop
update-desktop-database -q /usr/share/applications

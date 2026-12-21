# ConnectOS: account defaults and file systems (LFS ch. 8.30 "passwd root" and
# ch. 10.2 fstab, adapted). Root is locked; the installer creates the first
# administrator account and the live image creates the 'live' user.
# TARBALL=

passwd -l root

# Administrators are members of 'wheel'
getent group wheel >/dev/null || groupadd -g 10 wheel 2>/dev/null || groupadd wheel

# New users get the same groups a desktop session needs
sed -i 's/^#\?\s*GROUP=.*/GROUP=100/' /etc/default/useradd 2>/dev/null || true
mkdir -p /etc/skel

cat > /etc/fstab << "EOF"
# Begin /etc/fstab (ConnectOS)
# The installer writes the real entries. The live system mounts its root from
# the initramfs, so no root entry is needed here.
#
# <file system>  <mount point>  <type>  <options>  <dump>  <fsck>
# End /etc/fstab
EOF

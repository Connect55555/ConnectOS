# ConnectOS installer: grub-mount, the one GRUB program that the base system cannot
# have, because it needs FUSE, which is built later. os-prober reads other systems'
# partitions only through it (without writing to them); without it os-prober finds
# nothing and says nothing.
# TARBALL=grub-2.14.tar.xz
# SOURCE=https://ftp.gnu.org/gnu/grub/grub-2.14.tar.xz
# MD5=383f9effad01c235d2535357ff717543 grub-2.14.tar.xz

source /connectos-build/config/common/blfs/blfs-env.sh

unset CFLAGS CPPFLAGS CXXFLAGS LDFLAGS
./configure --prefix=/usr --sysconfdir=/etc --with-platform=none \
            --enable-grub-mount --disable-grub-mkfont --disable-efiemu --disable-werror
make
install -vm755 grub-mount /usr/bin/grub-mount
grub-mount --version

# ConnectOS: initramfs tooling and the initial initramfs image.
# TARBALL=

install -d -m 755 /usr/lib/connectos/initramfs
install -m 755 /connectos-build/config/common/initramfs/init            /usr/lib/connectos/initramfs/init
install -m 755 /connectos-build/config/common/initramfs/connectos-cpio  /usr/lib/connectos/initramfs/connectos-cpio
install -m 755 /connectos-build/config/common/initramfs/connectos-mkinitramfs /usr/sbin/connectos-mkinitramfs

KVER="$(cat /boot/connectos-kernel-release)"
connectos-mkinitramfs --kver "$KVER" -o "/boot/initramfs-$KVER.img"
ln -sfn "initramfs-$KVER.img" /boot/initramfs-connectos.img

# Sanity check: the archive must contain /init and udevd
zstd -dc "/boot/initramfs-$KVER.img" | python3 -I -c '
import sys
d = sys.stdin.buffer.read()
need = [b"init\0", b"usr/lib/systemd/systemd-udevd\0", b"/switch_root\0", b"/bash\0", b"/blkid\0"]
miss = [n.decode().rstrip("\0") for n in need if n not in d]
sys.exit("initramfs check failed, missing: " + ", ".join(miss) if miss else 0)'

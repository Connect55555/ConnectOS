#!/bin/bash
# Build a ConnectOS live ISO (hybrid: BIOS + UEFI, CD/DVD + USB).
#
#   scripts/make-iso.sh base|kde|gnome
#
#   base   the common OS only (console). For testing the boot chain; written
#          as out/ConnectOS-Base.iso.
#   kde    out/ConnectOS-KDE.iso    (requires: connectos-build.sh edition kde)
#   gnome  out/ConnectOS-GNOME.iso  (requires: connectos-build.sh edition gnome)
#
# CONNECTOS_ISO_TEST=1 makes $WORK/iso/<name>-test.iso instead, in a fraction of
# the time: nothing is copied or stripped, and it is only lightly compressed. For
# trying changes; the release image has to pass the tests itself.
#
# CONNECTOS_ISO_LIVE_ONLY=1 keeps the compressed system of the last release image
# and renews only the live session, the boot menu and the ISO. It refuses if the
# edition was built again since.
#
# Boot loaders come from the ConnectOS root itself (GRUB 2.14 built in LFS
# ch. 8 for i386-pc, x86_64-efi and i386-efi): this script runs that root's
# grub-mkimage in a chroot. The host only provides xorriso, mtools and mksquashfs.
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
source "$PROJECT/scripts/lib/common.sh"
need_root

ED="${1:?usage: make-iso.sh base|kde|gnome}"
case "$ED" in
  base)  ROOT="$LFS";                         NAME="ConnectOS-Base";  LABEL="CONNECTOS_BASE"
         [ -f "$STATEDIR/boot.done" ] || die "common OS not complete (run: connectos-build.sh upto boot)" ;;
  kde)   ROOT="$WORK/editions/kde/rootfs";    NAME="ConnectOS-KDE";   LABEL="CONNECTOS_KDE" ;;
  gnome) ROOT="$WORK/editions/gnome/rootfs";  NAME="ConnectOS-GNOME"; LABEL="CONNECTOS_GNOME" ;;
  *) die "unknown edition: $ED" ;;
esac
if [ "$ED" != base ]; then
  [ -f "$WORK/state/edition-$ED/complete" ] \
    || die "edition $ED has not been built completely (run: connectos-build.sh edition $ED). Refusing to label an incomplete system as $NAME."
fi

ISOWORK="$WORK/iso/$ED"
BASE="$ISOWORK/base"         # the system without build files; what the installer copies
STAGE="$ISOWORK/stage"       # the same with the live session on top (overlay on $BASE)
TREE="$ISOWORK/tree"         # ISO 9660 content
TEST="${CONNECTOS_ISO_TEST:-}"
if [ -n "$TEST" ]; then ISO="$WORK/iso/$NAME-test.iso"; else ISO="$WORK/iso/$NAME.iso"; fi
LOG="$LOGDIR/iso-$ED.log"
LIVE_ONLY="${CONNECTOS_ISO_LIVE_ONLY:-}"
SYSTEM="$ISOWORK/release-system"   # exists while $BASE and rootfs.sfs belong to a release image
if [ -n "$LIVE_ONLY" ]; then
  [ -z "$TEST" ] || die "CONNECTOS_ISO_LIVE_ONLY is for release images"
  [ -f "$SYSTEM" ] && [ -f "$TREE/LiveOS/rootfs.sfs" ] || die "no compressed system of a release image to keep"
  [ "$SYSTEM" -nt "$WORK/state/edition-$ED/complete" ] || die "edition $ED was built again: make the whole image"
else
  rm -f "$SYSTEM"
fi
mkdir -p "$LOGDIR" "$ISOWORK"
exec > >(tee "$LOG") 2>&1

if [ "$ED" != base ] && [ -z "$LIVE_ONLY" ]; then
  info "[$NAME] release name and list of settings"
  python3 -I "$PROJECT/scripts/write-release-info.py" "$ROOT" "$ED" "$CONNECTOS_RELEASE" "$CONNECTOS_BUILD"
fi
KVER="$(cat "$ROOT/boot/connectos-kernel-release")"
[ -f "$ROOT/boot/vmlinuz-$KVER" ] || die "kernel image missing in $ROOT/boot"

info "[$NAME] staging live root from $ROOT"
# Static libraries (680 MB) and Python's own tests (160 MB) stay out of the image:
# programs use the shared libraries, and compilers need only gcc's own ones.
# So do the caches of the build in root's home (Rust alone keeps 700 MB there).
# The image has two layers: rootfs.sfs is the system as it was built, live.sfs what
# the live session changes in it. The installer copies the first one only.
drop_overlay() { ! mountpoint -q "$STAGE" || umount "$STAGE"; rm -rf "$ISOWORK/upper" "$ISOWORK/ovl"; }
trap drop_overlay EXIT
drop_overlay
if [ -n "$LIVE_ONLY" ]; then
  mv "$TREE/LiveOS/rootfs.sfs" "$ISOWORK/rootfs.sfs"
  rm -rf --one-file-system "$STAGE" "$TREE"
else
  rm -rf --one-file-system "$STAGE" "$BASE" "$TREE"
fi
mkdir -p "$STAGE" "$BASE" "$ISOWORK"/{upper,ovl} "$TREE"/{LiveOS,boot/grub,EFI/BOOT}
SKIP=('boot/initramfs-*.img.tmp')
if [ -n "$LIVE_ONLY" ]; then
  mv "$ISOWORK/rootfs.sfs" "$TREE/LiveOS/rootfs.sfs"
elif [ -n "$TEST" ]; then
  BASE="$ROOT"
  SKIP+=(sources connectos-build tools 'tmp/*' root/.cargo root/.cache root/.local root/.viminfo)
else
  rsync -aHAX --numeric-ids \
    --exclude=/sources --exclude=/connectos-build --exclude=/tools \
    --include=/usr/lib/libc_nonshared.a --exclude='/usr/lib/*.a' --exclude='/usr/lib/valgrind/*.a' \
    --exclude='/usr/lib/python3*/test' \
    --exclude=/root/.cargo --exclude=/root/.cache --exclude=/root/.local --exclude=/root/.viminfo \
    --exclude='/proc/*' --exclude='/sys/*' --exclude='/dev/*' --exclude='/run/*' --exclude='/tmp/*' \
    "$ROOT/" "$BASE/"
  info "[$NAME] removing debugging data"
  bash "$PROJECT/scripts/lib/strip-root.sh" "$BASE"
fi
mount -t overlay overlay -o "lowerdir=$BASE,upperdir=$ISOWORK/upper,workdir=$ISOWORK/ovl" "$STAGE"

info "[$NAME] live-session configuration"
# 'live' user: no password, member of wheel; root stays locked.
chroot "$STAGE" /bin/bash -e -c '
  id live >/dev/null 2>&1 || useradd -m -G wheel -c "Live session" -s /bin/bash live
  passwd -d live >/dev/null
  echo "connectos-live" > /etc/hostname
  sed -i "s/127.0.1.1.*/127.0.1.1  connectos-live/" /etc/hosts
  install -d /etc/systemd/system/getty@tty1.service.d
  printf "[Service]\nExecStart=\nExecStart=-/sbin/agetty --autologin live --noclear %%I \$TERM\n" \
    > /etc/systemd/system/getty@tty1.service.d/autologin.conf
  install -d /etc/systemd/system/serial-getty@ttyS0.service.d
  printf "[Service]\nExecStart=\nExecStart=-/sbin/agetty --autologin live --keep-baud 115200,57600,38400,9600 %%I \$TERM\n" \
    > /etc/systemd/system/serial-getty@ttyS0.service.d/autologin.conf
  : > /etc/machine-id
'
if [ -f "$PROJECT/config/$ED/live-session.sh" ]; then
  info "[$NAME] edition live-session hook"
  for hook in common "$ED"; do
    install -m 0755 "$PROJECT/config/$hook/live-session.sh" "$STAGE/tmp/live-session.sh"
    chroot "$STAGE" /bin/bash -e /tmp/live-session.sh
    rm -f "$STAGE/tmp/live-session.sh"
  done
fi

info "[$NAME] squashfs (zstd)"
umount "$STAGE"
LEVEL="$([ -n "$TEST" ] && echo 1 || echo "${CONNECTOS_ISO_LEVEL:-22}")"
if [ -z "$LIVE_ONLY" ]; then
  mksquashfs "$BASE" "$TREE/LiveOS/rootfs.sfs" -comp zstd -Xcompression-level "$LEVEL" -b 1M \
    -noappend -no-progress -wildcards -e "${SKIP[@]}" >/dev/null
  [ -n "$TEST" ] || touch "$SYSTEM"
fi
mksquashfs "$ISOWORK/upper" "$TREE/LiveOS/live.sfs" -comp zstd -Xcompression-level "$LEVEL" \
  -noappend -no-progress >/dev/null
drop_overlay
cp "$ROOT/boot/vmlinuz-$KVER" "$TREE/boot/vmlinuz"
cp "$ROOT/boot/initramfs-$KVER.img" "$TREE/boot/initrd.img"

info "[$NAME] GRUB configuration and theme"
GLIB="$ROOT/usr/lib/grub"
for plat in i386-pc x86_64-efi i386-efi; do
  [ -d "$GLIB/$plat" ] || die "GRUB platform $plat missing in the ConnectOS root"
  mkdir -p "$TREE/boot/grub/$plat"
  cp "$GLIB/$plat/"*.mod "$GLIB/$plat/"*.lst "$TREE/boot/grub/$plat/"
done
THEME_SRC="$ROOT/usr/share/grub/themes/connectos"
[ -d "$THEME_SRC" ] || THEME_SRC="$WORK/branding-root/usr/share/grub/themes/connectos"
if [ -d "$THEME_SRC" ]; then
  mkdir -p "$TREE/boot/grub/themes"
  cp -r "$THEME_SRC" "$TREE/boot/grub/themes/connectos"
else
  warn "GRUB theme not found; the menu will use the plain GRUB look (run branding/build-branding.sh)"
fi
KARGS="connectos.live=$LABEL quiet splash"
cat > "$TREE/boot/grub/grub.cfg" << EOF
# ConnectOS live medium
set default=0
set timeout=8
insmod all_video
insmod gfxterm
insmod png
if loadfont /boot/grub/themes/connectos/inter-regular-16.pf2 ; then
  loadfont /boot/grub/themes/connectos/inter-regular-14.pf2
  loadfont /boot/grub/themes/connectos/inter-regular-18.pf2
  loadfont /boot/grub/themes/connectos/inter-semibold-18.pf2
  loadfont /boot/grub/themes/connectos/inter-semibold-24.pf2
  loadfont /boot/grub/themes/connectos/jetbrains-mono-16.pf2
  set gfxmode=1280x800x32,1024x768x32,auto
  # The kernel keeps this picture: with BIOS, "safe graphics" has no other.
  set gfxpayload=keep
  terminal_output gfxterm
  set theme=/boot/grub/themes/connectos/theme.txt
fi
# Serial console too, so headless test runs can follow the boot.
serial --unit=0 --speed=115200
terminal_input console serial
terminal_output --append serial

menuentry "Start ConnectOS" --class connectos {
  linux /boot/vmlinuz $KARGS console=tty0 console=ttyS0,115200
  initrd /boot/initrd.img
}
menuentry "Start ConnectOS (safe graphics)" --class connectos {
  linux /boot/vmlinuz $KARGS nomodeset console=tty0 console=ttyS0,115200
  initrd /boot/initrd.img
}
menuentry "Start ConnectOS (copy to RAM)" --class connectos {
  linux /boot/vmlinuz $KARGS connectos.toram console=tty0 console=ttyS0,115200
  initrd /boot/initrd.img
}
menuentry "Start ConnectOS (show details)" --class connectos {
  linux /boot/vmlinuz ${KARGS% quiet splash} console=ttyS0,115200 console=tty0
  initrd /boot/initrd.img
}
if [ "\$grub_platform" = "efi" ]; then
  menuentry "UEFI Firmware Settings" { fwsetup }
fi
EOF

# Small embedded config: find the medium by its label, then load the real one.
cat > "$ISOWORK/embed.cfg" << EOF
search --no-floppy --set=root --label $LABEL
set prefix=(\$root)/boot/grub
configfile \$prefix/grub.cfg
EOF
MODS="iso9660 part_gpt part_msdos fat ext2 normal linux configfile search search_label
      search_fs_file echo test ls cat all_video gfxterm gfxmenu png font loadenv serial terminal"
install -d "$ROOT/tmp/connectos-iso"
cp "$ISOWORK/embed.cfg" "$ROOT/tmp/connectos-iso/embed.cfg"
chroot "$ROOT" grub-mkimage -O x86_64-efi -p /boot/grub -c /tmp/connectos-iso/embed.cfg \
  -o /tmp/connectos-iso/BOOTX64.EFI $MODS efi_gop efi_uga
chroot "$ROOT" grub-mkimage -O i386-efi -p /boot/grub -c /tmp/connectos-iso/embed.cfg \
  -o /tmp/connectos-iso/BOOTIA32.EFI $MODS efi_gop efi_uga
chroot "$ROOT" grub-mkimage -O i386-pc-eltorito -p /boot/grub -c /tmp/connectos-iso/embed.cfg \
  -o /tmp/connectos-iso/bios.img $MODS biosdisk
cp "$ROOT/tmp/connectos-iso/"{BOOTX64.EFI,BOOTIA32.EFI} "$TREE/EFI/BOOT/"
cp "$ROOT/tmp/connectos-iso/bios.img" "$TREE/boot/grub/bios.img"
rm -rf "$ROOT/tmp/connectos-iso"

info "[$NAME] EFI system partition image"
EFIIMG="$ISOWORK/efiboot.img"
rm -f "$EFIIMG"
mkfs.fat -C -n CONNECTOS "$EFIIMG" 8192 >/dev/null
mmd -i "$EFIIMG" ::/EFI ::/EFI/BOOT
mcopy -i "$EFIIMG" "$TREE/EFI/BOOT/BOOTX64.EFI" "$TREE/EFI/BOOT/BOOTIA32.EFI" ::/EFI/BOOT/

info "[$NAME] assembling $ISO"
rm -f "$ISO"
xorriso -as mkisofs \
  -iso-level 3 -full-iso9660-filenames -joliet -joliet-long -rational-rock \
  -volid "$LABEL" -appid "ConnectOS $CONNECTOS_VERSION" -publisher "ConnectOS Project" \
  -preparer "connectos make-iso.sh" \
  -eltorito-boot boot/grub/bios.img -no-emul-boot -boot-load-size 4 -boot-info-table \
  --grub2-boot-info --grub2-mbr "$GLIB/i386-pc/boot_hybrid.img" \
  -append_partition 2 0xef "$EFIIMG" \
  -eltorito-alt-boot -e --interval:appended_partition_2:all:: -no-emul-boot \
  -isohybrid-gpt-basdat \
  -o "$ISO" "$TREE"

info "[$NAME] verifying"
bash "$PROJECT/tests/verify-iso.sh" "$ISO" "$LABEL"

if [ -n "$TEST" ]; then ok "test image: $ISO ($(du -h "$ISO" | cut -f1))"; exit 0; fi

# GitHub Releases takes files below 2 GiB.
if [ "$(stat -c %s "$ISO")" -ge 2147483648 ]; then
  warn "$NAME.iso is $(du -h "$ISO" | cut -f1): too large for a GitHub release (limit 2 GiB)"
fi

mkdir -p "$OUT_WIN"
cp "$ISO" "$OUT_WIN/$NAME.iso"
(cd "$OUT_WIN" && sha256sum ConnectOS-*.iso > checksums.txt)
ok "$NAME.iso -> $OUT_WIN ($(du -h "$ISO" | cut -f1)); checksums.txt updated"

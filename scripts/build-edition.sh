#!/bin/bash
# Build an edition root file system on top of the finished common OS.
#
#   scripts/build-edition.sh kde|gnome      (normally via: connectos-build.sh edition <ed>)
#
# Steps (each resumable, markers in $WORK/state/edition-<ed>/):
#   1. rootfs     copy the common OS root ($LFS) to $WORK/editions/<ed>/rootfs
#   2. foundation BLFS desktop foundation recipes   build/common/blfs/foundation/*.sh
#   3. extras     ConnectOS packages not in BLFS    build/common/extras/*.sh
#   4. desktop    edition recipes                   build/<ed>/*.sh
#      apps       applications                      build/<ed>-apps/*.sh
#      installer  the disk installer, Calamares     build/common/installer/*.sh
#   5. branding   ConnectOS Glass + branding assets (branding/build-branding.sh)
#   6. config     edition defaults from config/<ed>
# Only when all steps succeed is the edition marked complete; make-iso.sh
# refuses to produce ConnectOS-<ED>.iso otherwise.
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
source "$PROJECT/scripts/lib/common.sh"
need_root

ED="${1:?usage: build-edition.sh kde|gnome}"
case "$ED" in kde|gnome) ;; *) die "unknown edition $ED";; esac
[ -f "$STATEDIR/boot.done" ] || die "the common OS is not complete (run: connectos-build.sh upto boot)"

EROOT="$WORK/editions/$ED/rootfs"
EST="$WORK/state/edition-$ED"
mkdir -p "$EST" "$LOGDIR"
done_step() { [ -f "$EST/$1.done" ]; }
mark()      { touch "$EST/$1.done"; ok "[$ED] $1 done"; }

if ! done_step rootfs; then
  info "[$ED] creating edition root from the common OS"
  rm -rf "$EROOT"; mkdir -p "$EROOT"
  # reflink where the file system supports it, plain copy otherwise
  cp -a --reflink=auto "$LFS/." "$EROOT/"
  mark rootfs
fi

run_layer() {   # run_layer STEP RECIPE-DIR(relative to build/)
  local step="$1" dir="$2"
  done_step "$step" && return 0
  if ! compgen -G "$PROJECT/build/$dir/*.sh" >/dev/null; then
    die "[$ED] step '$step': no recipes in build/$dir yet. The BLFS desktop layer is the next development stage (see documentation/ROADMAP.md); the build order is in build/common/blfs/plan/."
  fi
  # Reuse the orchestrator's recipe runner against the edition root.
  LFS="$EROOT" STATEDIR="$EST" LOGDIR="$LOGDIR/edition-$ED" \
    bash "$PROJECT/scripts/connectos-build.sh" run-dir "$step" "$dir"
  mark "$step"
}

build_initramfs() {
  local kver; kver="$(cat "$EROOT/boot/connectos-kernel-release")"
  mount_vkfs "$EROOT"; trap 'umount_vkfs "$EROOT"' EXIT
  install -m 755 "$PROJECT/config/common/initramfs/connectos-mkinitramfs" "$EROOT/usr/sbin/connectos-mkinitramfs"
  install -m 755 "$PROJECT/config/common/initramfs/init" "$PROJECT/config/common/initramfs/connectos-cpio" "$EROOT/usr/lib/connectos/initramfs/"
  rm -f "$EST/initramfs.sum"
  chroot "$EROOT" /usr/sbin/connectos-mkinitramfs --kver "$kver" -o "/boot/initramfs-$kver.img"
  umount_vkfs "$EROOT"; trap - EXIT
  ln -sfn "initramfs-$kver.img" "$EROOT/boot/initramfs-connectos.img"
  initramfs_sum > "$EST/initramfs.sum"
}
initramfs_sum() { cat "$PROJECT"/config/common/initramfs/* | sha256sum; }

# The kernel belongs to the common OS. When that got a new one, the edition takes it.
if ! cmp -s "$LFS/boot/System.map-$(cat "$LFS/boot/connectos-kernel-release")" "$EROOT/boot/System.map-$(cat "$EROOT/boot/connectos-kernel-release")"; then
  info "[$ED] taking the new kernel of the common OS"
  rm -f "$EST/complete" "$EST/extras/0040-linux-firmware.done" "$EST/extras.done"   # firmware goes by the drivers
  rm -rf "$EROOT"/usr/lib/modules "$EROOT"/boot/{vmlinuz,initramfs,System.map,config}-*
  cp -a "$LFS/usr/lib/modules" "$EROOT/usr/lib/modules"
  cp -a "$LFS"/boot/{vmlinuz,config}-* "$LFS/boot/connectos-kernel-release" "$EROOT/boot/"
  KVER="$(cat "$EROOT/boot/connectos-kernel-release")"
  build_initramfs
  cp -a "$LFS/boot/System.map-$KVER" "$EROOT/boot/"      # last: it marks the kernel as taken
fi

if [ "$(cat "$EST/initramfs.sum" 2>/dev/null)" != "$(initramfs_sum)" ]; then
  info "[$ED] building the initramfs again"
  rm -f "$EST/complete"
  build_initramfs
fi

run_layer foundation common/blfs/foundation
run_layer extras     common/extras
run_layer desktop    "$ED"
if [ -d "$PROJECT/build/$ED-apps" ]; then run_layer apps "$ED-apps"; fi
run_layer installer  common/installer

if ! done_step branding; then
  info "[$ED] installing ConnectOS branding"
  bash "$PROJECT/branding/build-branding.sh" "$WORK/branding-root"
  rsync -a "$WORK/branding-root/" "$EROOT/"
  mark branding
fi

if ! done_step config; then
  info "[$ED] applying edition configuration"
  python3 -I "$PROJECT/scripts/install-cpkg.py" "$EROOT" "$ED" "$STATEDIR" "$EST"
  install -Dm644 "$PROJECT/config/common/fonts/50-connectos.conf" "$EROOT/etc/fonts/conf.d/50-connectos.conf"
  install -Dm644 "$PROJECT/config/common/pam/polkit-1" "$EROOT/etc/pam.d/polkit-1"
  install -Dm644 "$PROJECT/config/common/skel/.bashrc" "$EROOT/etc/skel/.bashrc"
  install -Dm644 "$PROJECT/config/common/skel/.config/vlc/vlcrc" "$EROOT/etc/skel/.config/vlc/vlcrc"
  install -Dm644 "$PROJECT/config/common/modprobe/connectos-sound.conf" "$EROOT/usr/lib/modprobe.d/connectos-sound.conf"
  chmod 0440 "$EROOT"/etc/sudoers.d/*       # the book leaves them readable by everyone
  chroot "$EROOT" /usr/sbin/visudo -cq || die "sudo rejects its settings"
  mount_vkfs "$EROOT"; trap 'umount_vkfs "$EROOT"' EXIT
  bash "$PROJECT/config/$ED/configure.sh" "$EROOT"
  umount_vkfs "$EROOT"; trap - EXIT
  mark config
fi

touch "$EST/complete"
ok "[$ED] edition root complete: $EROOT"

#!/bin/bash
# Shared helpers for ConnectOS build scripts.

if [ -t 1 ]; then
  _c_red=$'\e[31m'; _c_grn=$'\e[32m'; _c_yel=$'\e[33m'; _c_blu=$'\e[36m'; _c_off=$'\e[0m'
else
  _c_red=; _c_grn=; _c_yel=; _c_blu=; _c_off=
fi

info() { echo "${_c_blu}==>${_c_off} $*"; }
ok()   { echo "${_c_grn} ok${_c_off} $*"; }
warn() { echo "${_c_yel}warn${_c_off} $*" >&2; }
err()  { echo "${_c_red}ERROR${_c_off} $*" >&2; }
die()  { err "$*"; exit 1; }

need_root() { [ "$(id -u)" = 0 ] || die "this step must run as root (inside WSL: wsl -u root)"; }

# LFS ch. 7.3 - virtual kernel file systems for the chroot
mount_vkfs() {
  local r="${1:-$LFS}"
  mkdir -p "$r"/{dev,proc,sys,run}
  mountpoint -q "$r/dev"     || mount --bind /dev "$r/dev"
  mountpoint -q "$r/dev/pts" || mount -t devpts devpts -o gid=5,mode=0620 "$r/dev/pts"
  mountpoint -q "$r/proc"    || mount -t proc proc "$r/proc"
  mountpoint -q "$r/sys"     || mount -t sysfs sysfs "$r/sys"
  mountpoint -q "$r/run"     || mount -t tmpfs tmpfs "$r/run"
  # /var/lock points here; a running system always has it (Samba's install).
  install -d "$r/run/lock"
  # /etc/resolv.conf in ConnectOS points at systemd-resolved's stub in /run.
  # During the build /run is this tmpfs, so give it the host's resolver
  # settings (needed by cargo and other build-time downloads). Nothing here
  # reaches the image.
  install -d "$r/run/systemd/resolve"
  [ -s "$r/run/systemd/resolve/stub-resolv.conf" ] || \
    cat /etc/resolv.conf >"$r/run/systemd/resolve/stub-resolv.conf"
  if [ -h "$r/dev/shm" ]; then
    install -d -m 1777 "$r$(realpath /dev/shm)"
  else
    mountpoint -q "$r/dev/shm" || mount -t tmpfs -o nosuid,nodev tmpfs "$r/dev/shm"
  fi
}

umount_vkfs() {
  local r="${1:-$LFS}" m
  for m in dev/shm dev/pts run sys proc dev; do
    for _ in 1 2 3 4 5; do          # something may still be using it for a moment
      mountpoint -q "$r/$m" || break
      umount "$r/$m" 2>/dev/null || sleep 1
    done
  done
}

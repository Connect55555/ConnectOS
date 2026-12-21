#!/bin/bash
# Prepare an Ubuntu 24.04 (WSL or native) host for building ConnectOS.
# Idempotent; run as root:   wsl -d Ubuntu-24.04 -u root -- bash scripts/setup-host.sh
set -o errexit -o nounset -o pipefail
[ "$(id -u)" = 0 ] || { echo "run as root" >&2; exit 1; }
export DEBIAN_FRONTEND=noninteractive

apt-get update -qq
apt-get install -y -qq \
  build-essential bison gawk m4 texinfo python3 perl patch xz-utils \
  wget curl rsync git gh meson ninja-build cmake bc flex libelf-dev libssl-dev \
  qemu-system-x86 qemu-utils ovmf xorriso mtools dosfstools squashfs-tools \
  grub-efi-amd64-bin grub-pc-bin grub-common zstd cpio \
  librsvg2-bin imagemagick sox libsox-fmt-all fonts-inter

# LFS ch. 2.2 requires /bin/sh -> bash (Ubuntu defaults to dash).
# Ubuntu 24.04's dash no longer offers the debconf switch, so set the link
# directly. A dash package upgrade can restore it: re-run this script then
# (connectos-build.sh host-check detects it).
ln -sfn bash /usr/bin/sh
readlink -f /bin/sh | grep -q bash || { echo "failed to point /bin/sh at bash" >&2; exit 1; }

echo "host ready: $(. /etc/os-release; echo "$PRETTY_NAME"), $(nproc) cpus"

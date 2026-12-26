#!/bin/bash
# Open a ConnectOS ISO in a QEMU window to try it by hand (WSLg or Linux desktop).
#
#   tests/qemu-window.sh [ISO]
#
# The window uses the graphics card if it can: without it GNOME turns its
# animations off. CONNECTOS_GL=0 draws everything with the processor instead.
# CONNECTOS_FULLSCREEN=1 starts on the whole screen (Ctrl+Alt+F switches).
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
ISO="${1:-$WORK/iso/ConnectOS-GNOME.iso}"
[ -f "$ISO" ] || { echo "no such file: $ISO" >&2; exit 1; }
kvm=(); [ -w /dev/kvm ] && kvm=(-enable-kvm -cpu host)
gpu=(-device virtio-vga,xres=1280,yres=800 -display gtk,zoom-to-fit=on)
# zoom-to-fit has to be on: otherwise the window grows to the size of the guest's
# screen plus its menu bar, KDE follows, and both grow until the picture goes off.
if [ "${CONNECTOS_GL:-1}" = 1 ] && qemu-system-x86_64 -device help 2>/dev/null | grep -q '"virtio-vga-gl"'; then
  gpu=(-device virtio-vga-gl,xres=1280,yres=800 -display gtk,gl=on,zoom-to-fit=on)
  if [ -e /dev/dxg ]; then      # WSL reaches the Windows graphics card through Direct3D
    export GALLIUM_DRIVER=d3d12 LD_LIBRARY_PATH="/usr/lib/wsl/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
  fi
fi
if [ -n "${CONNECTOS_FULLSCREEN:-}" ]; then gpu[-1]+=,full-screen=on; fi
exec qemu-system-x86_64 -name "ConnectOS" "${kvm[@]}" -machine q35 -m 4096 -smp 4 \
  -cdrom "$ISO" -boot d "${gpu[@]}" \
  -device qemu-xhci -device usb-tablet -device usb-kbd \
  -netdev user,id=n0 -device virtio-net-pci,netdev=n0 \
  -serial file:/tmp/connectos-window-serial.log \
  -qmp unix:/tmp/connectos-window.qmp,server=on,wait=off

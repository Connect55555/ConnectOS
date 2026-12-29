# ConnectOS extra (BLFS "About Firmware"): firmware for graphics, Wi-Fi, Bluetooth
# and network cards. Only the files that drivers of the ConnectOS kernel can load,
# see config/common/firmware/select-firmware.py. Not free software for the most
# part: each file may be passed on under its maker's licence, installed with them.
# SHA256 as published by kernel.org in sha256sums.asc (2026-12-24).
# TARBALL=linux-firmware-20261224.tar.xz
# SOURCE=https://cdn.kernel.org/pub/linux/kernel/firmware/linux-firmware-20261224.tar.xz
# SHA256=c87e3991a53c78308c1eaa96d2ccf546980593eb09831fdba0a100acde37500c linux-firmware-20261224.tar.xz

source /connectos-build/config/common/blfs/blfs-env.sh

./copy-firmware.sh "$PWD/all"

# Start from nothing, so that a newer release does not leave old files behind.
rm -rf /usr/lib/firmware
install -dm755 /usr/lib/firmware
KVER="$(cat /boot/connectos-kernel-release)"
python3 -I /connectos-build/config/common/firmware/select-firmware.py \
        "$PWD/all" /usr/lib/firmware "/usr/lib/modules/$KVER"

# The licences, and WHENCE, which says which one belongs to which file.
install -dm755 /usr/share/licenses/linux-firmware
find . -path ./all -prune -o -type f \( -iname 'LICEN[CS]E*' -o -name WHENCE -o -name 'GPL-*' -o -iname '*notice*' \) -print |
while read -r f; do
  install -Dm644 "$f" "/usr/share/licenses/linux-firmware/$f"
done

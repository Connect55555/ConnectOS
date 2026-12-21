#!/bin/bash
# Static checks of a ConnectOS ISO: structure, boot records, payload.
#   tests/verify-iso.sh FILE.iso LABEL
# Exit status is non-zero if any check fails.
set -o nounset -o pipefail
ISO="${1:?iso}"; LABEL="${2:?label}"
fail=0
pass() { echo "  PASS $*"; }
bad()  { echo "  FAIL $*"; fail=1; }

echo "verify-iso: $ISO"
[ -s "$ISO" ] && pass "file exists ($(du -h "$ISO" | cut -f1))" || { bad "file missing or empty"; exit 1; }

vol="$(xorriso -indev "$ISO" -pvd_info 2>/dev/null | sed -n 's/^Volume Id *: *//p')"
[ "$vol" = "$LABEL" ] && pass "volume id $vol" || bad "volume id '$vol' != '$LABEL'"

et="$(xorriso -indev "$ISO" -report_el_torito plain 2>/dev/null)"
grep -q 'El Torito boot img : *1 *BIOS' <<<"$et" && pass "El Torito BIOS boot image" || bad "no BIOS El Torito entry"
grep -q 'El Torito boot img : *2 *UEFI' <<<"$et" && pass "El Torito UEFI boot image" || bad "no UEFI El Torito entry"

files="$(xorriso -indev "$ISO" -find / -type f 2>/dev/null)"
for f in /boot/vmlinuz /boot/initrd.img /LiveOS/rootfs.sfs /boot/grub/grub.cfg \
         /EFI/BOOT/BOOTX64.EFI /boot/grub/bios.img; do
  grep -qx "'$f'" <<<"$files" && pass "contains $f" || bad "missing $f"
done

# GPT with an EFI system partition (USB boot on UEFI machines)
if command -v fdisk >/dev/null; then
  fdisk -l "$ISO" 2>/dev/null | grep -qi 'EFI System' && pass "GPT/MBR has an EFI System partition" \
    || bad "no EFI System partition in the partition table"
fi

# squashfs payload is readable and holds an OS root
tmp="$(mktemp -d)"
xorriso -osirrox on -indev "$ISO" -extract /LiveOS/rootfs.sfs "$tmp/rootfs.sfs" >/dev/null 2>&1
if unsquashfs -l "$tmp/rootfs.sfs" 2>/dev/null | grep -q 'squashfs-root/usr/lib/systemd/systemd$'; then
  pass "squashfs contains systemd"
else
  bad "squashfs unreadable or missing /usr/lib/systemd/systemd"
fi
unsquashfs -cat "$tmp/rootfs.sfs" usr/lib/os-release 2>/dev/null | grep -q '^ID=connectos$' \
  && pass "os-release identifies ConnectOS" || bad "os-release missing or not ConnectOS"
rm -rf "$tmp"

[ "$fail" = 0 ] && echo "verify-iso: OK" || echo "verify-iso: FAILED"
exit "$fail"

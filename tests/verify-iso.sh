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
for f in /boot/vmlinuz /boot/initrd.img /LiveOS/rootfs.sfs /LiveOS/live.sfs /boot/grub/grub.cfg \
         /EFI/BOOT/BOOTX64.EFI /boot/grub/bios.img; do
  grep -qx "'$f'" <<<"$files" && pass "contains $f" || bad "missing $f"
done

# EFI system partition (USB boot on UEFI machines). fdisk calls it
# "EFI System" in a GPT and "EFI (FAT-12/16/32)" (type ef) in an MBR.
# Outputs are captured before grepping: under pipefail, `cmd | grep -q`
# fails when grep exits early and cmd gets SIGPIPE.
if command -v fdisk >/dev/null; then
  parts="$(fdisk -l "$ISO" 2>/dev/null || true)"
  if grep -qiE 'EFI System| ef +EFI' <<<"$parts"; then
    pass "partition table has an EFI system partition"
  else
    bad "no EFI system partition in the partition table"
  fi
fi

# squashfs payload is readable and holds an OS root
tmp="$(mktemp -d)"
xorriso -osirrox on -indev "$ISO" -extract /LiveOS/rootfs.sfs "$tmp/rootfs.sfs" >/dev/null 2>&1
if unsquashfs -l "$tmp/rootfs.sfs" > "$tmp/list" 2>/dev/null \
   && grep -q 'squashfs-root/usr/lib/systemd/systemd$' "$tmp/list"; then
  pass "squashfs contains systemd"
else
  bad "squashfs unreadable or missing /usr/lib/systemd/systemd"
fi
# Nothing of the live session may reach an installed computer.
if unsquashfs -cat "$tmp/rootfs.sfs" etc/passwd > "$tmp/passwd" 2>/dev/null && [ -s "$tmp/passwd" ] \
   && ! grep -q '^live:' "$tmp/passwd" && ! grep -qE 'connectos-live|autologin\.conf|home/live' "$tmp/list"; then
  pass "the layer for installed systems has nothing of the live session"
else
  bad "the layer for installed systems has parts of the live session"
fi
if unsquashfs -cat "$tmp/rootfs.sfs" usr/lib/os-release > "$tmp/os-release" 2>/dev/null \
   && grep -q '^ID=connectos$' "$tmp/os-release"; then
  pass "os-release identifies ConnectOS"
else
  bad "os-release missing or not ConnectOS"
fi
rm -rf "$tmp"

[ "$fail" = 0 ] && echo "verify-iso: OK" || echo "verify-iso: FAILED"
exit "$fail"

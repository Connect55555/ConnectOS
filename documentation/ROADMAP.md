# ConnectOS roadmap and status

Status is recorded honestly. "Done" means built and checked as described.
"Written" means the code or assets exist but have not run in their final
environment yet.

_Last updated: 2026-12-28._

## Stage overview

| # | stage | status |
|---|---|---|
| 1 | Inspect development environment | **done**: WSL2 Ubuntu 24.04.5, kernel 6.18 (WSL), 12 CPUs, 15 GB RAM, /dev/kvm present, 922 GB ext4 |
| 2 | Project structure | **done** |
| 3 | System architecture | **done**: `ARCHITECTURE.md` (D1–D11) |
| 4 | LFS-based build foundation | **done**: book extractor and generator (117 recipes from LFS 13.1), resumable orchestrator, host check, parallel verified downloads, snapshots, reports |
| 5 | Common OS build | **done**: all stages through `boot` pass; see "Common OS build log" |
| 6 | KDE and GNOME editions | **both built** on 260 shared foundation steps, and both boot to their desktop in QEMU |
| 7 | ConnectOS Glass | **in use in both editions**: GNOME Shell extension and dock; Plasma themes, colour schemes, window decorations and login screen; wallpapers and fonts |
| 8 | Branding and utilities | **generated**: logo, 3 wallpapers (4K), 19 sounds, GRUB theme + fonts, Plymouth theme, SDDM theme, KSplash, Calamares branding, `cpkg`, `connectos-appearance`, `connectos-accentd` |
| 8b | Disk installer | **done**, tested in QEMU: Calamares with ConnectOS settings, both editions, BIOS and UEFI. See `INSTALLING.md` |
| 8c | System updates | **done**, tested in QEMU: `connectos-update` and the Updates window, a second version beside the running one, and a way back. See `OTA_UPDATES.md` |
| 9 | ISO generation | **done for the base image**: `ConnectOS-Base.iso` (391 MB, console only) passes all 13 `verify-iso` checks. The GNOME and KDE images: see `TEST_RESULTS.md` |
| 10 | Testing | **done for the base image**: lint passes; `ConnectOS-Base.iso` passes **16/16 checks under BIOS and 17/17 under UEFI** in QEMU/KVM (boot, systemd, 0 failed units, overlay root, network, DNS, time sync, journal, DRM display 1280x800, graphical console, EFI vars). Harness fixes on the way: command markers no longer depend on the console echo, OSC 3008 shell markers are stripped, and the display check uses DRM instead of the legacy `fb0` sysfs node |
| 11 | Reports and checksums | **done for the base image**: build reports and `out/checksums.txt` |
| 12 | GitHub | **done**: public repository Connect55555/ConnectOS; website live at https://connect55555.github.io/ConnectOS/ (GitHub Pages via Actions). ISOs are not in git; they will go to GitHub Releases once tested |

## Common OS build log

| stage | result |
|---|---|
| host-check | passed (after pointing `/bin/sh` at bash, as LFS requires) |
| sources | 98/98 downloaded and MD5-verified. `lfs-bootscripts` is excluded: SysV only, and its URL returns 404. Savannah needed one retry |
| prep | passed |
| cross-toolchain | passed. GCC pass 1 `make install` raced under -j12: install steps now run with -j1. glibc linked helpers before `libc.so` existed under -j12 (reproduced twice): glibc now builds with -j1 |
| temp-tools | passed |
| chroot-tools | passed. Perl failed once ("Makefile rebuilt, rerun make"), then passed unchanged on the retry: a one-off parallel-make race |
| base-system | passed. Generator fixes: test-summary greps (`grep '^FAIL:'`, `grep -c ^PASS`) now run only with tests; the book's illustrative `ABI=32 ./configure ...` and the interactive `vim -c ':options'` are dropped; the final strip loop tolerates non-ELF files, as the book says to expect |
| system-config | passed (first run of the ConnectOS stages) |
| kernel | passed: Linux 7.1.8-connectos. 9 requested options were not applied (`FB_EFI`, `VBOXGUEST`, `HYPERV`, `HYPERV_NET`, `HYPERV_STORAGE`, `DRM_HYPERV`, `THUNDERBOLT`, `SND_HDA_CODEC_GENERIC`, `NFT_NAT`), likely unmet dependencies or renamed in 7.1; partly resolved for Beta 6 (`USB4` is the new name of `THUNDERBOLT`) |
| boot | passed: `cpkg` installed, 12 MB initramfs |
| base ISO | 391 MB, sha256 `31bf4152…0308dd`, all 13 checks pass (after fixing two false failures in the verifier) |

## Next

The current list is in [PROJECT_STATUS.md](../PROJECT_STATUS.md). Results are
in [TEST_RESULTS.md](../TEST_RESULTS.md), and the desktop build log is in
[BUILD_LOG.md](../BUILD_LOG.md).

## Known limitations

* Secure Boot: images are unsigned. Disable Secure Boot to boot ConnectOS.
* libadwaita apps get no translucent window backgrounds (no supported API).
  GNOME Glass covers the shell surfaces.
* Real hardware: only one computer was tried so far (Beta 7, KDE). All other results are from QEMU/KVM (see
  `TESTING.md`).

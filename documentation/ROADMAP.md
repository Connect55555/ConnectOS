# ConnectOS roadmap and status

Status is recorded honestly. "Done" means built and checked as described.
"Written" means the code or assets exist but have not run in their final
environment yet.

_Last updated: 2026-12-22._

## Stage overview

| # | stage | status |
|---|---|---|
| 1 | Inspect development environment | **done**: WSL2 Ubuntu 24.04.5, kernel 6.18 (WSL), 12 CPUs, 15 GB RAM, /dev/kvm present, 922 GB ext4 |
| 2 | Project structure | **done** |
| 3 | System architecture | **done**: `ARCHITECTURE.md` (D1–D11) |
| 4 | LFS-based build foundation | **done**: book extractor and generator (117 recipes from LFS 13.1), resumable orchestrator, host check, parallel verified downloads, snapshots, reports |
| 5 | Common OS build | **done**: all stages through `boot` pass; see "Common OS build log" |
| 6 | KDE and GNOME editions | **planned**: BLFS dependency plan generated (foundation 300, KDE +84, GNOME +56 packages). Recipes not generated yet. Edition configs, look-and-feel, Shell extension written |
| 7 | ConnectOS Glass | **written and generated**: tokens, generator with contrast enforcement, Plasma themes ×3, colour schemes ×2, Aurorae, KWin mode files, GNOME extension + CSS, mode switcher, accent daemon. Not yet run on a desktop |
| 8 | Branding and utilities | **generated**: logo, 3 wallpapers (4K), 19 sounds, GRUB theme + fonts, Plymouth theme, SDDM theme, KSplash, Calamares branding, `cpkg`, `connectos-appearance`, `connectos-accentd` |
| 9 | ISO generation | **done for the base image**: `ConnectOS-Base.iso` (391 MB, console only) passes all 13 `verify-iso` checks. KDE/GNOME images need stage 6 |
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
| kernel | passed: Linux 7.1.8-connectos. 9 requested options were not applied (`FB_EFI`, `VBOXGUEST`, `HYPERV`, `HYPERV_NET`, `HYPERV_STORAGE`, `DRM_HYPERV`, `THUNDERBOLT`, `SND_HDA_CODEC_GENERIC`, `NFT_NAT`), likely unmet dependencies or renamed in 7.1; to be resolved before real-hardware testing |
| boot | passed: `cpkg` installed, 12 MB initramfs |
| base ISO | 391 MB, sha256 `31bf4152…0308dd`, all 13 checks pass (after fixing two false failures in the verifier) |

## Next: stage 6 (desktop layers)

1. `scripts/blfs-generate.py`: turn `blfs-sections.json` into recipes in the
   plan's order (`foundation`, then `kde`/`gnome`). User and root blocks both
   run in the chroot. Test blocks are gated as in LFS. `# SOURCE=`/MD5 come
   from the book.
2. Resolve the dependency cycles listed in `build/common/blfs/plan/PLAN.md`
   the way the book does (first pass without the optional feature, rebuild
   later).
3. ConnectOS extras (not in BLFS): Inter, JetBrains Mono, Noto fonts,
   linux-firmware, Plymouth, Flatpak, Calamares (+ its config modules), and
   per edition Spectacle and xdg-desktop-portal-kde (KDE), or Ptyxis and
   GNOME Text Editor (GNOME).
4. Build KDE and GNOME, then `make-iso.sh kde|gnome` and
   `tests/run-tests.sh kde|gnome`.
5. GUI for `connectos-appearance` (a System Settings page on KDE, a
   Settings-style panel on GNOME).
6. Package repository: publish `cpkg` archives with signed indexes so
   installed systems can update.

## Known limitations

* Secure Boot: images are unsigned. Disable Secure Boot to boot ConnectOS.
* libadwaita apps get no translucent window backgrounds (no supported API).
  GNOME Glass covers the shell surfaces.
* Real hardware is untested: only QEMU/KVM results are reported (see
  `TESTING.md`).

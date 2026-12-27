<p align="center">
  <img src="branding/logo/connectos-logo.svg" width="128" alt="ConnectOS logo">
</p>

<h1 align="center">ConnectOS</h1>

<p align="center">
  An independent x86_64 Linux distribution built from source with
  Linux From Scratch and Beyond Linux From Scratch.<br>
  Two desktop editions, KDE Plasma and GNOME, share one operating system
  and one design language: <b>ConnectOS Glass</b>.
</p>

---

ConnectOS is not a respin of another distribution. Every package in the
image is compiled from upstream source by this repository's build system,
following the pinned LFS 13.1 and BLFS 13.1 (systemd) books. The build host
(Ubuntu 24.04 under WSL2 in the reference setup) only runs the build, as in
the LFS book.

| | |
|---|---|
| Base | LFS 13.1-systemd: glibc 2.44, GCC 16.2, binutils 2.47, systemd 261 |
| Kernel | Linux 7.1.8, reproducible config (`defconfig` + ConnectOS fragment) |
| Boot | GRUB 2.14 (BIOS + UEFI, built by ConnectOS), own initramfs with squashfs + overlayfs live boot |
| Desktop | KDE Plasma 6.7 or GNOME 50, Wayland, PipeWire, NetworkManager (BLFS 13.1) |
| Installer | Calamares with ConnectOS branding and settings ([documentation](documentation/INSTALLING.md)) |
| Packages | `cpkg`: signed package lists, dependencies, all-or-nothing changes ([documentation](documentation/CPKG.md)) |
| Design | ConnectOS Glass: Clear, Frosted and Solid modes, adaptive light/dark, wallpaper-aware accents |

## Status

Public betas: [Aurora Beta 3](https://github.com/Connect55555/ConnectOS/releases/tag/v0.1.0-beta.3) with KDE Plasma and
[Aurora Beta 2](https://github.com/Connect55555/ConnectOS/releases/tag/v0.1.0-beta.2) with GNOME. Both
boot to their desktop in QEMU, with a browser, VLC and the everyday programs. Beta 3 also has the Software app, with
13 programs to install. The disk installer and system updates do not exist yet.
**[PROJECT_STATUS.md](PROJECT_STATUS.md) says exactly what works and what does
not.**

## Quick start

```powershell
# one-time: host tools (WSL Ubuntu 24.04)
wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/ConnectOS/scripts/setup-host.sh
# common OS: LFS toolchain, base system, kernel, boot (several hours)
wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/ConnectOS/scripts/connectos-build.sh upto boot
# bootable console image of the common OS, then QEMU tests (BIOS + UEFI)
wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/ConnectOS/scripts/make-iso.sh base
wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/ConnectOS/tests/run-tests.sh base
```

See [`documentation/BUILDING.md`](documentation/BUILDING.md) for stages,
resuming after failures, snapshots and options.

## Repository layout

```
build/
  common/lfs/         recipes generated from the LFS 13.1 book (scripts/lfs-generate.py)
  common/60-system-config, 70-kernel, 80-boot   ConnectOS stages of the common OS
  common/blfs/plan/   BLFS desktop build order (foundation, kde, gnome)
  kde/, gnome/        edition layers
config/
  common/             build.conf, kernel fragment, initramfs, cpkg, tools
  kde/, gnome/        edition defaults, look-and-feel package, Shell extension
branding/             logo, wallpapers, sounds, GRUB/Plymouth, SDDM, Calamares,
                      glass/ (design tokens + theme generator)
scripts/              build orchestrator, book extractors, ISO builder, host setup
tests/                lint, ISO verification, QEMU functional tests
sources/              pinned source lists (tarballs are downloaded, not committed)
documentation/        architecture, building, build system, design, testing, roadmap
out/                  ISOs, checksums.txt, build-reports/ (ISOs are not committed)
```

## Documentation

* [Architecture and decisions](documentation/ARCHITECTURE.md)
* [Building](documentation/BUILDING.md)
* [Build system internals](documentation/BUILD-SYSTEM.md)
* [ConnectOS Glass design system](documentation/DESIGN.md)
* [Testing](documentation/TESTING.md)
* [Project status](PROJECT_STATUS.md), [test results](TEST_RESULTS.md) and [build log](BUILD_LOG.md)
* [Packages](documentation/CPKG.md), [repositories](documentation/REPOSITORIES.md), [security](documentation/SECURITY.md) and [updates](documentation/OTA_UPDATES.md)
* [Roadmap](documentation/ROADMAP.md)

## License

Code: GPL-3.0-or-later (`LICENSE`). Artwork: CC BY-SA 4.0
(`branding/LICENSE-ARTWORK.md`). Upstream packages keep their own licenses.
The LFS/BLFS books are used as references and are not redistributed.

ConnectOS Glass is an original design and contains no Apple (or other
vendor) assets, icons or branding.

# Building ConnectOS

## Requirements

* An x86_64 Linux host. The reference host is **Ubuntu 24.04 under WSL2**
  (distribution `Ubuntu-24.04`); any recent distribution works.
* Root access on the host. The LFS chroot and ISO steps need it.
* About 150 GB free on a native Linux file system (ext4/xfs/btrfs) for
  `/srv/connectos`. The desktop editions add about 60 GB each.
* 16 GB RAM recommended, and as many cores as possible. `JOBS` defaults to
  `nproc`.
* `/dev/kvm` for fast QEMU tests (WSL2 provides it on Windows 11).

## One-time host setup

From Windows PowerShell:

```powershell
wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/ConnectOS/scripts/setup-host.sh
```

This installs the host tools (compilers, QEMU, OVMF, xorriso, squashfs-tools,
librsvg, sox, Inter). It also points `/bin/sh` at bash, which LFS requires.

## Build the common OS

```powershell
wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/ConnectOS/scripts/connectos-build.sh upto boot
```

Stages, in order:

| stage | what happens | runs as |
|---|---|---|
| `host-check` | LFS host requirements, tools, free space, file system type | root (host) |
| `sources` | downloads the LFS 13.1 packages (8 in parallel) and verifies MD5 sums | root (host) |
| `prep` | LFS ch. 4 directory layout | root (host) |
| `cross-toolchain` | LFS ch. 5: cross binutils, GCC, glibc, libstdc++ | `lfs` user, clean env |
| `temp-tools` | LFS ch. 6: cross-compiled temporary tools | `lfs` user, clean env |
| `chroot-tools` | LFS ch. 7, then snapshot `temp-system` | chroot |
| `base-system` | LFS ch. 8 (≈80 packages), then snapshot `base-system` | chroot |
| `system-config` | ConnectOS identity, locale, network, accounts | chroot |
| `kernel` | Linux 7.1.8 with `config/common/kernel/connectos.config` | chroot |
| `boot` | cpkg, ConnectOS initramfs | chroot |

To build in the background with a status file:

```powershell
wsl -d Ubuntu-24.04 -u root --exec bash /mnt/d/ConnectOS/scripts/build-common-bg.sh boot
```

Progress: `/srv/connectos/logs/pipeline.log`. Final status:
`/srv/connectos/logs/pipeline.status`.

### When a stage fails

The build stops at the failing recipe. It prints the last 30 lines of that
recipe's log (`/srv/connectos/logs/<stage>/<recipe>.log`) and exits non-zero.
Fix the cause, then run the same command again. Finished recipes are
skipped, and the failed one runs again from a fresh source tree.

```
connectos-build.sh list            # stage status
connectos-build.sh report          # build report (also copied to out/build-reports/)
connectos-build.sh reset <stage>   # forget markers from <stage> on
connectos-build.sh umount          # release chroot mounts after a crash
```

`reset` clears markers only. If a stage half-modified the root, restore the
nearest snapshot first:

```
tar -C /srv/connectos/rootfs --zstd -xpf /srv/connectos/snapshots/base-system.tar.zst
```

## Build an ISO

```
scripts/make-iso.sh base     # console-only common OS -> out/ConnectOS-Base.iso
scripts/connectos-build.sh edition kde    && scripts/make-iso.sh kde
scripts/connectos-build.sh edition gnome  && scripts/make-iso.sh gnome
```

`make-iso.sh` verifies each image (`tests/verify-iso.sh`), copies it to
`D:\ConnectOS\out\` and rewrites `out\checksums.txt` (SHA-256). It refuses
to write `ConnectOS-KDE.iso` or `ConnectOS-GNOME.iso` unless the edition
build completed. With `CONNECTOS_ISO_TEST=1` it quickly makes a large image for
testing, `/srv/connectos/iso/ConnectOS-<edition>-test.iso`, and copies nothing.

## Test

```
tests/lint.sh                # static checks, no build needed
tests/run-tests.sh base      # QEMU, BIOS and UEFI, reports in out/build-reports/
```

## Options

Set these in the environment or in `config/common/build.conf`:

| variable | default | meaning |
|---|---|---|
| `WORK` | `/srv/connectos` | Linux-side working area |
| `JOBS` | `nproc` | parallel make jobs (installs always use `-j1`) |
| `CONNECTOS_RUN_TESTS` | `0` | `1` runs the LFS test suites |
| `CONNECTOS_VERSION` | `0.1.0` | release version written to os-release |
| `CONNECTOS_HOME_URL` | empty | project URL for os-release and the installer |
| `OUT_WIN` | `/mnt/d/ConnectOS/out` | where finished artifacts are copied |

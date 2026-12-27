# System updates (OTA)

**Status: designed, not implemented.** Nothing here can be used yet.

## Two kinds of update

* **Packages** (applications and their libraries) are updated by `cpkg`.
* **The system** (kernel, initramfs, boot files, base system, desktop) is
  updated as a whole. cpkg refuses to touch these files, so the two cannot get
  in each other's way.

## Why the system is updated as a whole

ConnectOS is built from source as one tested set (260 foundation packages and a
desktop). Replacing single parts, such as glibc, on a running system is where
updates break. A whole image that was tested as a whole is safer.

ConnectOS currently uses one ext4 root partition and has no snapshots, so it
**cannot** roll back a system update today. The planned design adds that:

1. The installer creates two system partitions, A and B. (The installer of 0.1.0
   creates one. Systems installed with it cannot be updated this way without
   being set up again.) `/home`, `/etc`
   changes and cpkg's packages need a separate, shared place; how is still open
   and has to be solved before 0.1.0.
2. An update writes the new image to the unused partition and verifies it
   against the signed manifest. The running system is not touched.
3. The boot menu starts the new system once. If it does not report a successful
   start, the next boot returns to the old one.

## Manifest

One signed file per channel in ConnectOS-Update, in the same signed envelope as
the package lists (`REPOSITORIES.md`): type, edition, architecture, version, the
oldest version that can be updated, image URL, size, SHA-256, release notes, and
the same serial number and expiry date against replayed manifests.

## Still to do

Installer support for two partitions, the update program, the boot counter, the
graphical updater, and tests of failed and interrupted updates in QEMU.

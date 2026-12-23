# ConnectOS project status

Version 0.1.0 "Aurora", in development. Last updated 2026-12-23.

What was tested, and how, is in [TEST_RESULTS.md](TEST_RESULTS.md). What went
wrong while building, and how it was fixed, is in [BUILD_LOG.md](BUILD_LOG.md).

| part | state |
|---|---|
| Core system (LFS 13.1, systemd) | built and tested in QEMU |
| GNOME edition | built, boots to the desktop in QEMU, published as [0.1.0 Aurora Beta](https://github.com/Connect55555/ConnectOS/releases/tag/v0.1.0-beta) |
| KDE Plasma edition | recipes generated, **not built** |
| ConnectOS Glass and branding | in use on GNOME, written for KDE but not yet run there |
| `cpkg` package manager | rewritten and tested ([CPKG.md](documentation/CPKG.md)) |
| Package repository | signed, format and tools done, **contains no packages yet** |
| Graphical software installer | not started |
| System updates (OTA) | designed ([OTA_UPDATES.md](documentation/OTA_UPDATES.md)), **not implemented** |
| Software updater window | not started |
| Installing ConnectOS on a disk | not possible yet: live image only |

## Default applications

| wanted | GNOME edition | KDE edition |
|---|---|---|
| Firefox, as the default browser | missing. GNOME Web is there for now | not built |
| VLC | missing | not built |
| nano | missing. vim is there | not built |
| File manager | Files (Nautilus) | not built |
| Text editor | missing. GNOME Text Editor has no recipe in the BLFS book | not built |
| Terminal | GNOME Terminal | not built |
| Screenshot tool | part of GNOME Shell (Print key), not tested yet | not built |
| Archive manager | File Roller | not built |
| System monitor | missing | not built |
| ConnectOS Software Installer and Updater | not written | not written |

Recipes for nano, GNOME Text Editor, System Monitor, VLC and about ten more
GNOME applications are written (`build/gnome-apps`) and being built. They are
not in the published beta.

Firefox waits for a decision: a copy built by ConnectOS may not be distributed
with Mozilla's name and logo without its permission.

## Known limits

* Only tested in QEMU/KVM. Real hardware is untested.
* Images are not signed, so Secure Boot has to be off.
* These kernel options were asked for but not applied: Hyper-V and VirtualBox
  guest drivers, Thunderbolt, one HDA codec, nftables NAT.
* No firewall is set up.
* The package list expires on purpose and has to be signed again regularly
  ([SECURITY.md](documentation/SECURITY.md)).
* RealtimeKit is not included, so PipeWire runs at normal priority.

## Next

1. Fill the package repository, starting with nano.
2. Firefox, VLC, a text editor and a system monitor in the GNOME edition.
3. The graphical software installer on top of `cpkg --json`.
4. System updates and the updater window.
5. The KDE Plasma edition.
6. The disk installer (Calamares).

# ConnectOS project status

Version 0.1.0 "Aurora", in development. Last updated 2026-12-26.

What was tested, and how, is in [TEST_RESULTS.md](TEST_RESULTS.md). What went
wrong while building, and how it was fixed, is in [BUILD_LOG.md](BUILD_LOG.md).

| part | state |
|---|---|
| Core system (LFS 13.1, systemd) | built and tested in QEMU |
| GNOME edition | built, boots to the desktop in QEMU, published as [0.1.0 Aurora Beta 2](https://github.com/Connect55555/ConnectOS/releases/tag/v0.1.0-beta.2) |
| KDE Plasma edition | built, boots to the desktop in QEMU, published as [0.1.0 Aurora Beta 3](https://github.com/Connect55555/ConnectOS/releases/tag/v0.1.0-beta.3) |
| ConnectOS Glass and branding | in use in both editions |
| `cpkg` package manager | rewritten and tested ([CPKG.md](documentation/CPKG.md)) |
| Package repository | signed and published: 13 programs and 17 libraries they need ([ConnectOS-Update](https://github.com/Connect55555/ConnectOS-Update)) |
| Graphical software installer | **Software** works in both editions ([CPKG.md](documentation/CPKG.md)). It is in Beta 3 (KDE), not in Beta 2 (GNOME) |
| System updates (OTA) | designed ([OTA_UPDATES.md](documentation/OTA_UPDATES.md)), **not implemented** |
| Software updater window | not started |
| Installing ConnectOS on a disk | not possible yet: live image only |

## Default applications

| wanted | GNOME edition | KDE edition |
|---|---|---|
| Firefox, as the default browser | **ConnectOS Browser**: Firefox 153.2 ESR built here without Mozilla's name and logo. GNOME Web is there too | ConnectOS Browser |
| VLC | VLC 3.0.23. It opens; playing files is not tested yet | VLC 3.0.23, plays MP4, WebM and MP3 |
| nano | nano 9.2 | nano 9.2 |
| File manager | Files (Nautilus) | Dolphin |
| Text editor | GNOME Text Editor | Kate |
| Terminal | GNOME Terminal | Konsole |
| Screenshot tool | part of GNOME Shell (Print key) | Spectacle |
| Archive manager | File Roller | Ark |
| System monitor | System Monitor | System Monitor (Plasma) |
| ConnectOS Software Installer | Software, after Beta 2 | Software |
| ConnectOS Software Updater | not written | not written |

Also in the GNOME edition: Calculator, Clocks, Weather, Maps, Video Player,
Camera, Document Scanner, Disks, Disk Usage, Logs, Passwords and Keys, and
Character Map.

Also in the KDE edition: Gwenview (pictures), Okular (documents), System Settings
and Info Center.

A copy of Firefox built by ConnectOS may not be distributed with Mozilla's name
and logo without its permission, so the browser has its own.

## Known limits

* Only tested in QEMU/KVM. Real hardware is untested.
* Images are not signed, so Secure Boot has to be off.
* These kernel options were asked for but not applied: Hyper-V and VirtualBox
  guest drivers, Thunderbolt, one HDA codec, nftables NAT.
* No firewall is set up.
* The package list expires on purpose and has to be signed again regularly
  ([SECURITY.md](documentation/SECURITY.md)).
* RealtimeKit is not included, so PipeWire runs at normal priority.
* The browser has no Google keys: no Safe Browsing warnings and no location.
  `connectos-browser --version` still prints the upstream name.
* In Beta 2, windows that ask for an administrator's password reject the right
  one. Fixed after Beta 2.
* The clock shows UTC until a time zone is set.
* The images are close to GitHub's 2 GiB limit for one file. They still contain
  Node.js, which only the browser build needed.

## Next

1. The next beta of the GNOME edition, with the Software app and the VLC fix.
2. System updates and the updater window.
3. The disk installer (Calamares).

# ConnectOS project status

Version 0.1.0 "Aurora", in development. Last updated 2026-12-28.

What was tested, and how, is in [TEST_RESULTS.md](TEST_RESULTS.md). What went
wrong while building, and how it was fixed, is in [BUILD_LOG.md](BUILD_LOG.md).

| part | state |
|---|---|
| Core system (LFS 13.1, systemd) | built and tested in QEMU |
| GNOME edition | built, boots to the desktop in QEMU, published as [0.1.0 Aurora Beta 5](https://github.com/Connect55555/ConnectOS/releases/tag/v0.1.0-beta.5) |
| KDE Plasma edition | built, boots to the desktop in QEMU, published as [0.1.0 Aurora Beta 5](https://github.com/Connect55555/ConnectOS/releases/tag/v0.1.0-beta.5) |
| ConnectOS Glass and branding | in use in both editions |
| `cpkg` package manager | rewritten and tested ([CPKG.md](documentation/CPKG.md)) |
| Package repository | signed and published: 13 programs and 17 libraries they need ([ConnectOS-Update](https://github.com/Connect55555/ConnectOS-Update)) |
| Graphical software installer | **Software** works in both editions ([CPKG.md](documentation/CPKG.md)). |
| System updates (OTA) | work and are published: an installed Beta 4 becomes Beta 5 over the internet, and can go back. Tested in QEMU ([OTA_UPDATES.md](documentation/OTA_UPDATES.md)) |
| Software updater window | **Updates** works in both editions in QEMU. Part of Beta 5; Beta 4 gets it from the Software app |
| Installing ConnectOS on a disk | works in both editions in QEMU, with BIOS and UEFI, alone or next to another system ([INSTALLING.md](documentation/INSTALLING.md)). Not tried on real computers |

## Default applications

| wanted | GNOME edition | KDE edition |
|---|---|---|
| Firefox, as the default browser | **ConnectOS Browser**: Firefox 153.2 ESR built here without Mozilla's name and logo. GNOME Web is there too | ConnectOS Browser |
| VLC | VLC 3.0.23, plays MP4, WebM and MP3 | VLC 3.0.23, plays MP4, WebM and MP3 |
| nano | nano 9.2 | nano 9.2 |
| File manager | Files (Nautilus) | Dolphin |
| Text editor | GNOME Text Editor | Kate |
| Terminal | GNOME Terminal | Konsole |
| Screenshot tool | part of GNOME Shell (Print key) | Spectacle |
| Archive manager | File Roller | Ark |
| System monitor | System Monitor | System Monitor (Plasma) |
| ConnectOS Software Installer | Software | Software |
| ConnectOS Software Updater | Updates | Updates |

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
* In Beta 5 the Software app also lists "Updates", which only Beta 4 needs. Installing it
  is refused, because it is there already. Fixed after Beta 5.
* The package list and the update information expire on purpose and have to be signed again regularly
  ([SECURITY.md](documentation/SECURITY.md)).
* RealtimeKit is not included, so PipeWire runs at normal priority.
* The browser has no Google keys: no Safe Browsing warnings and no location.
  `connectos-browser --version` still prints the upstream name.
* In Beta 2, windows that ask for an administrator's password reject the right
  one. Fixed after Beta 2.
* The live session shows UTC. The installer asks for the time zone.
* Disks cannot be encrypted, and there is no hibernation.
* The images are close to GitHub's 2 GiB limit for one file. They still contain
  Node.js, which only the browser build needed.

## Next

1. Tests on real computers.
2. Disk encryption in the installer.

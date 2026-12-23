# ConnectOS test results

2026-12-23. Everything here ran in QEMU/KVM (q35, 4 CPUs, 4 GB of memory).
Nothing has been tested on real hardware.

## ConnectOS-GNOME.iso (1.8 GB)

SHA-256 `ec7dc3d716d776832e092aa67b54a4799c03a1c5478de39e2741f1fd0edb621b`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start and system, BIOS (`tests/qemu-test.py`) | 24 of 24 |
| start and system, UEFI | 25 of 25 |
| applications and dock (`tests/desktop-apps.py`) | 13 of 13 |

Checks under UEFI:

* boots to a shell (UEFI, kvm=True)
* os-release identifies ConnectOS
* kernel is the ConnectOS kernel
* systemd is PID 1
* boot reached a running system
* no failed units
* live root is an overlay
* network: interface has an IPv4 address
* network: default route
* network: DNS resolves
* time sync service active
* journal has no emergency/alert messages
* memory: free reports RAM
* display: DRM connector has a mode
* display: graphical console active
* booted via UEFI
* efivarfs available
* display manager active
* GNOME Shell running for the live user
* live user has a Wayland session
* Glass extension enabled
* GNOME Shell logged no script errors
* no program crashed
* audio: PipeWire running
* NetworkManager active

Applications. One passes only if a window really appears and nothing crashes.
It does not mean that every function of the program was tried.

| started | result |
|---|---|
| org.gnome.Nautilus | window after 3 s |
| org.gnome.Epiphany | window after 5 s |
| org.gnome.Terminal | window after 1 s |
| org.gnome.Settings | window after 2 s |
| org.gnome.Loupe | window after 2 s |
| org.gnome.Evince | window after 1 s |
| dock icon, clicked with the mouse: Files | window after 4 s |
| dock icon, clicked with the mouse: Web | window after 5 s |
| dock icon, clicked with the mouse: Terminal | window after 2 s |
| dock icon, clicked with the mouse: Settings | window after 2 s |
| dock icon, clicked with the mouse: Apps | window after 2 s |
| org.gnome.FileRoller | window after 1 s |
| org.gnome.tweaks | window after 2 s |

## cpkg

`tests/cpkg-test.sh` in the GNOME system: 26 of 26 passed, including damaged and
forged packages, wrong signatures, replayed old lists, interrupted downloads,
conflicts and dependencies. An upgrade was also killed at each of its 44 steps:
afterwards the system had either the old or the new version, never a mix.

## Failed before, fixed since

* First GNOME image: black screen (GDM login rules missing). Four checks failed.
* Second image: the dock ignored clicks until something redrew it.

## Not tested

* Real computers, Wi-Fi, Bluetooth, printing, sleep, audible sound
* Screenshots with the Print key, opening files of each type; the light theme was only looked at
* Boot splash and system sounds
* KDE Plasma edition, disk installer, system updates: they do not exist yet

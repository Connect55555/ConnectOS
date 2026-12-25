# ConnectOS test results

2026-12-24. Everything here ran in QEMU/KVM (q35, 4 CPUs, 4 GB of memory).
Nothing has been tested on real hardware.

## ConnectOS-GNOME.iso, Aurora Beta 2 (2.0 GB)

SHA-256 `bad75162191d18d91339fcb806c56c07e64b9de27e1c13d09aa82a0a8e59a55d`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start and system, BIOS (`tests/qemu-test.py`) | 24 of 24 |
| start and system, UEFI | 25 of 25 |
| applications and dock (`tests/desktop-apps.py`) | 29 of 29 (24 programs, 5 dock icons) |
| browser with QEMU's accelerated graphics: window resized many times, pictures compared by eye | no leftover or blank pieces |
| screenshot key (Shift+Print) | picture saved |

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
| dock icon, clicked with the mouse: Files | window after 4 s |
| dock icon, clicked with the mouse: Web | window after 5 s |
| dock icon, clicked with the mouse: Terminal | window at once |
| dock icon, clicked with the mouse: Settings | window after 4 s |
| dock icon, clicked with the mouse: Apps | window after 2 s |
| connectos-browser | window after 3 s |
| org.gnome.Evince | window after 2 s |
| org.gnome.FileRoller | window after 2 s |
| org.gnome.tweaks | window after 2 s |
| org.gnome.Maps | window after 4 s |
| org.gnome.Showtime | window after 2 s |
| org.gnome.baobab | window after 2 s |
| org.gnome.DiskUtility | window after 2 s |
| org.gnome.Logs | window after 2 s |
| org.gnome.seahorse.Application | window after 2 s |
| org.gnome.Snapshot | window after 2 s |
| org.gnome.SimpleScan | window after 3 s |
| gucharmap | window after 1 s |
| org.gnome.Nautilus | window after 2 s |
| org.gnome.Terminal | window after 1 s |
| org.gnome.Settings | window after 0 s |
| org.gnome.Loupe | window after 2 s |
| org.gnome.Epiphany | window after 3 s |
| org.gnome.TextEditor | window after 3 s |
| org.gnome.SystemMonitor | window after 2 s |
| org.gnome.Calculator | window after 3 s |
| org.gnome.clocks | window after 2 s |
| org.gnome.Weather | window at once |
| vlc | window after 3 s |

## cpkg

`tests/cpkg-test.sh` in the GNOME system: all 32 results passed on 2026-12-25, including damaged and
forged packages, wrong signatures, replayed old lists, interrupted downloads,
conflicts and dependencies. An upgrade was also killed at each of its 44 steps:
afterwards the system had either the old or the new version, never a mix.

## Software app and packages (after Beta 2)

2026-12-25, in a test image of the GNOME edition that is not published.

| test | result |
|---|---|
| Software app with GIMP and Inkscape, local repository (`tests/software-test.py`) | 19 of 19 each |
| Software app with GParted, published repository, over the internet | 17 of 17 |
| every package installed, checked, started where possible, removed (`tests/packages-test.sh`) | 30 of 30 |
| administrator's password in a polkit prompt: right one accepted, wrong one refused | passed |

The app test presses the real buttons: search, install, cancel a download, open,
remove, install again. "Open" passes when the button works; the pictures showed
Audacious, GIMP and Inkscape starting. mpv, feh and Transmission were installed
but not opened on a desktop.

## Failed before, fixed since

* Password prompts for administrators refused the right password (up to Beta 2).
* GParted could not start in the live session, which has no password to enter.

* First GNOME image: black screen (GDM login rules missing). Four checks failed.
* Second image: the dock ignored clicks until something redrew it.
* Beta 2 test image: blank and leftover pieces in the browser window with
  QEMU's accelerated graphics, and square corners behind the rounded dock.

## Not tested

* Real computers, Wi-Fi, Bluetooth, printing, sleep, audible sound
* Playing videos and music, opening files of each type; the light theme was only looked at
* Boot splash and system sounds
* Updating an installed program through the Software app (cpkg's own upgrade is tested)
* KDE Plasma edition, disk installer, system updates: they do not exist yet

# Testing ConnectOS

## Levels

| level | tool | needs |
|---|---|---|
| Source lint | `tests/lint.sh`: bash syntax of all scripts and generated recipes, Python compile, JSON/XML/SVG well-formedness, shellcheck (errors) | nothing built |
| Design tokens | `branding/glass/generate.py`: WCAG contrast of text on every surface/mode/scheme against white, grey and black backdrops | nothing built |
| ISO structure | `tests/verify-iso.sh`: volume label, BIOS + UEFI El Torito entries, EFI System partition, kernel/initrd/squashfs present, squashfs readable, os-release is ConnectOS | an ISO |
| Boot and system | `tests/qemu-test.py` via `tests/run-tests.sh <ed>`: boots in QEMU (KVM when available) with SeaBIOS **and** OVMF (UEFI), logs in on the serial console, runs functional checks, takes a screenshot | an ISO, QEMU, OVMF |

## Functional checks (qemu-test.py)

Base system (every edition):
* boots to a shell, with the boot time recorded
* `/etc/os-release` is ConnectOS; the kernel is the ConnectOS kernel; systemd is PID 1
* `systemctl is-system-running` is `running` or `degraded`, and there are no failed units
* the live root is an overlayfs (squashfs + tmpfs)
* networking: a global IPv4 address, a default route, DNS resolution (QEMU user networking)
* `systemd-timesyncd` active; no emergency/alert journal entries
* framebuffer resolution reported
* firmware: UEFI runs check `/sys/firmware/efi` and efivarfs; BIOS runs check their absence

Desktop editions add: display manager active, Plasma shell or GNOME Shell
running, KWin blur effect loaded or the Glass extension ACTIVE, PipeWire
running, NetworkManager active.

Applications: `tests/desktop-apps.py ISO OUTDIR` starts each application the way
the desktop does, and clicks the dock icons with a mouse. One passes only if a
window really appears on the screen. `tests/qemu-window.sh` opens an image in a
window, to try it by hand.

## Installation (install-test.py)

`tests/install-test.py` uses the installer with mouse and keyboard, on an empty
virtual disk or next to another system. Then it starts the machine without the
ISO, signs in at the login screen, and checks the installed system: file systems,
users and rights, language, time zone, boot menu, network, package manager, and
that nothing of the live session is left. See [INSTALLING.md](INSTALLING.md).

## System updates (updater-test.sh, update-vm-test.py)

`tests/updater-test.sh` tests the updater's own decisions on a small made-up system.
`tests/update-vm-test.py` updates an installed ConnectOS in a virtual machine, with real
restarts: updating and going back, the Updates window, forged and damaged files, power cuts,
and versions that cannot start. `tests/make-update-images.sh` makes the test versions. The
scenario `online` uses what is really published. See [OTA_UPDATES.md](OTA_UPDATES.md).

## What QEMU cannot prove

These need real hardware or manual testing, and must not be claimed from a
QEMU run:
* GPU drivers other than virtio-gpu/virgl: Intel, AMD and NVIDIA (nouveau)
  modules are built but not tested
* Wi-Fi, Bluetooth, webcams and touchpads: drivers and firmware are in the image. The boot
  test looks for the files of common hardware, but cannot try them
* Audio output quality: QEMU's `intel-hda` with a `none` backend proves the
  driver and PipeWire start, not that sound is audible
* Suspend/resume, battery, backlight, touchpads, HiDPI panels and Secure Boot
  (ConnectOS images are **not** signed, so Secure Boot must be disabled)

Test results are written to `out/build-reports/test-<edition>-<firmware>.txt`,
with the full serial log alongside. `documentation/ROADMAP.md` records which
results exist for which build.

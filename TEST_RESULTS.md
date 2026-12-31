# ConnectOS test results

2026-12-31. Unless it says otherwise, everything here ran in QEMU/KVM (q35, 4 CPUs, 4 GB of memory).
The first test on a real computer is under Beta 7.

## Aurora Beta 7: starts from a USB stick

### On a real computer

The KDE edition was written to a USB stick and tried on one desktop computer with UEFI, on
2026-12-31. **It starts from the stick, and the installer works.** Beta 6 showed only a black screen
on the same computer. The person who tried it reports:

| what | result |
|---|---|
| starts from the USB stick, and the installer works | yes |
| the installed system starts from its own disk, without the stick | yes |
| sharp and smooth picture at the full resolution of the screen | yes |
| restarting and switching off | works |
| anything that looks wrong, or crashes | nothing seen |
| internet and sound | not checked yet |

Wi-Fi, Bluetooth and sleep were not asked about. The GNOME edition was not tried.

### Beta 7: ConnectOS-KDE.iso (2.1 GB)

SHA-256 `fcba2f250ba334f505f45a7a6465d49997cbbc7b0352aaecde9d439d45d33e59`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start from a **USB stick**, BIOS / UEFI (`tests/qemu-test.py --usb`) | 28 of 28 / 29 of 29 |
| the same with safe graphics | 29 of 29 / 30 of 30 |
| start from a DVD, BIOS / UEFI | 28 of 28 / 29 of 29 |
| programs open a window, videos play (`tests/desktop-apps.py`) | 17 of 17 |
| Software app: GParted, over the internet (`tests/software-test.py`) | 17 of 17 |
| Software app: Inkscape, over the internet | 19 of 19 |
| installation from a USB stick on a SATA disk, BIOS / UEFI (`tests/install-test.py --usb --sata`) | 27 of 27 / 31 of 31 |
| installation from a DVD on an empty disk, BIOS / UEFI | 27 of 27 / 31 of 31 |
| installation next to another ConnectOS, BIOS / UEFI | 28 of 28 / 32 of 32 |

<details><summary>Programs</summary>

| program | result |
|---|---|
| org.kde.dolphin | window after 4 s |
| org.kde.konsole | window after 2 s |
| systemsettings | window after 4 s |
| org.kde.kate | window after 2 s |
| org.kde.gwenview | window after 2 s |
| org.kde.okular | window after 2 s |
| org.kde.ark | window after 2 s |
| org.kde.spectacle | window after 5 s |
| org.kde.plasma-systemmonitor | window after 4 s |
| org.kde.kinfocenter | window after 4 s |
| connectos-browser | window after 6 s |
| vlc | window after 2 s |
| file:mp4 | window after 7 s |
| file:webm | window after 5 s |
| org.connectos.Software | window after 4 s |
| org.connectos.Installer | window after 4 s |
| org.connectos.Updater | window after 2 s |

</details>

### Beta 7: ConnectOS-GNOME.iso (1.9 GB)

SHA-256 `1e2fc4cd0369e19ccae168eb396fb59d1f85e30c027f3ce46c6055271b2dcdbb`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start from a **USB stick**, BIOS / UEFI (`tests/qemu-test.py --usb`) | 27 of 27 / 28 of 28 |
| the same with safe graphics | 28 of 28 / 29 of 29 |
| start from a DVD, BIOS / UEFI | 27 of 27 / 28 of 28 |
| programs open a window, videos play (`tests/desktop-apps.py`) | 36 of 36 |
| Software app: GParted, over the internet (`tests/software-test.py`) | 17 of 17 |
| Software app: Inkscape, over the internet | 19 of 19 |
| installation from a USB stick on a SATA disk, BIOS / UEFI (`tests/install-test.py --usb --sata`) | 27 of 27 / 31 of 31 |
| installation from a DVD on an empty disk, BIOS / UEFI | 27 of 27 / 31 of 31 |
| installation next to another ConnectOS, BIOS / UEFI | 28 of 28 / 32 of 32 |

<details><summary>Programs</summary>

| program | result |
|---|---|
| org.gnome.Nautilus | window after 2 s |
| org.gnome.Epiphany | window after 5 s |
| org.gnome.Terminal | window after 2 s |
| org.gnome.Settings | window after 2 s |
| org.gnome.Loupe | window after 2 s |
| org.gnome.Evince | window after 2 s |
| org.gnome.FileRoller | window after 2 s |
| org.gnome.tweaks | window after 3 s |
| connectos-browser | window after 6 s |
| vlc | window after 4 s |
| org.gnome.TextEditor | window after 2 s |
| org.gnome.SystemMonitor | window after 2 s |
| org.gnome.Calculator | window after 2 s |
| org.gnome.clocks | window after 2 s |
| org.gnome.Weather | window after 2 s |
| org.gnome.Maps | window after 2 s |
| org.gnome.Showtime | window after 2 s |
| org.gnome.baobab | window after 2 s |
| org.gnome.DiskUtility | window after 2 s |
| org.gnome.Logs | window after 2 s |
| org.gnome.seahorse.Application | window after 2 s |
| org.gnome.SimpleScan | window after 4 s |
| gucharmap | window after 2 s |
| file:mp4 | window after 10 s |
| file:webm | window after 7 s |
| org.gnome.Snapshot | window after 2 s |
| dock:Files | window after 2 s |
| dock:Web | window after 7 s |
| dock:Terminal | window after 3 s |
| dock:Settings | window after 5 s |
| dock:Apps | window after 3 s |
| org.connectos.Software | window after 2 s |
| org.connectos.Installer | window after 4 s |
| org.connectos.Updater | window after 2 s |
| dock:Installer | window after 2 s |
| dock:Software | window after 2 s |

</details>

### Updating from Beta 6

| what is tried | GNOME, BIOS | KDE, UEFI |
|---|---|---|
| **with what is published, over the internet**: Beta 6 to Beta 7 with the Updates window (`online`) | 25 of 25 | 25 of 25 |
| Beta 6 to the image of the Beta 7 ISO, and back (`release`) | 30 of 30 | 30 of 30 |

The first GNOME run of `release` passed 29 of 30: the updated system started and showed its login
screen, but three automatic sign-ins in a row did not get through. The cause was not found, because
that run kept no log of it. It did not happen again: three complete runs passed, and
the updated system was started 30 more times and signed in at the first try each time.
The table shows the last run.

### Crash in GTK 4

GNOME Settings crashed once in the first round. The cause is in GTK 4 and was reproduced with a test
that looks icons up while another thread gives them back: the old library crashed in 4 of 4 runs, the
patched one in none of more than 11 million rounds in each edition. Everything above was
tested again with the patched library.

## Aurora Beta 6: firmware and drivers for real computers

**This version does not start from a USB stick** (black screen). The tests below started it from a DVD,
so they did not show it.

### Beta 6: ConnectOS-KDE.iso (2.1 GB)

SHA-256 `88bdf631816e48b8c4d0e32b0fe2fd62182d8e5e431510447d667b2dac1b09f4`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start and system, BIOS (`tests/qemu-test.py`) | 28 of 28 |
| start and system, UEFI | 29 of 29 |
| programs open a window, videos play (`tests/desktop-apps.py`) | 17 of 17 |
| Software app: GParted, over the internet (`tests/software-test.py`) | 17 of 17 |
| Software app: Inkscape, over the internet | 19 of 19 |
| installation on an empty disk, BIOS (`tests/install-test.py`) | 26 of 26 |
| installation on an empty disk, UEFI | 30 of 30 |
| installation next to another ConnectOS, BIOS | 27 of 27 |
| installation next to another ConnectOS, UEFI | 31 of 31 |

<details><summary>Programs</summary>

| program | result |
|---|---|
| org.kde.dolphin | window after 2 s |
| org.kde.konsole | window after 2 s |
| systemsettings | window after 4 s |
| org.kde.kate | window after 2 s |
| org.kde.gwenview | window after 2 s |
| org.kde.okular | window after 2 s |
| org.kde.ark | window after 2 s |
| org.kde.spectacle | window after 5 s |
| org.kde.plasma-systemmonitor | window after 4 s |
| org.kde.kinfocenter | window after 4 s |
| connectos-browser | window after 6 s |
| vlc | window after 2 s |
| file:mp4 | window after 6 s |
| file:webm | window after 4 s |
| org.connectos.Software | window after 4 s |
| org.connectos.Installer | window after 4 s |
| org.connectos.Updater | window after 2 s |

</details>

### Beta 6: ConnectOS-GNOME.iso (1.8 GB)

SHA-256 `1b26755f23f3cfe60528c25d010857e854ee8af8f93894a368360f08d3d79baa`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start and system, BIOS (`tests/qemu-test.py`) | 27 of 27 |
| start and system, UEFI | 28 of 28 |
| programs open a window, videos play (`tests/desktop-apps.py`) | 36 of 36 |
| Software app: GParted, over the internet (`tests/software-test.py`) | 17 of 17 |
| Software app: Inkscape, over the internet | 19 of 19 |
| installation on an empty disk, BIOS (`tests/install-test.py`) | 26 of 26 |
| installation on an empty disk, UEFI | 30 of 30 |
| installation next to another ConnectOS, BIOS | 27 of 27 |
| installation next to another ConnectOS, UEFI | 31 of 31 |

<details><summary>Programs</summary>

| program | result |
|---|---|
| org.gnome.Nautilus | window after 2 s |
| org.gnome.Epiphany | window after 4 s |
| org.gnome.Terminal | window after 2 s |
| org.gnome.Settings | window after 2 s |
| org.gnome.Loupe | window after 2 s |
| org.gnome.Evince | window after 2 s |
| org.gnome.FileRoller | window after 2 s |
| org.gnome.tweaks | window after 3 s |
| connectos-browser | window after 5 s |
| vlc | window after 3 s |
| org.gnome.TextEditor | window after 2 s |
| org.gnome.SystemMonitor | window after 2 s |
| org.gnome.Calculator | window after 2 s |
| org.gnome.clocks | window after 2 s |
| org.gnome.Weather | window after 2 s |
| org.gnome.Maps | window after 2 s |
| org.gnome.Showtime | window after 2 s |
| org.gnome.baobab | window after 2 s |
| org.gnome.DiskUtility | window after 2 s |
| org.gnome.Logs | window after 4 s |
| org.gnome.seahorse.Application | window after 2 s |
| org.gnome.SimpleScan | window after 2 s |
| gucharmap | window after 2 s |
| file:mp4 | window after 10 s |
| file:webm | window after 7 s |
| org.gnome.Snapshot | window after 2 s |
| dock:Files | window after 2 s |
| dock:Web | window after 5 s |
| dock:Terminal | window after 3 s |
| dock:Settings | window after 4 s |
| dock:Apps | window after 2 s |
| org.connectos.Software | window after 2 s |
| org.connectos.Installer | window after 4 s |
| org.connectos.Updater | window after 2 s |
| dock:Installer | window after 2 s |
| dock:Software | window after 2 s |

</details>

### Updating from Beta 5

| what is tried | GNOME, UEFI | KDE, BIOS |
|---|---|---|
| **with what is published, over the internet**: Beta 5 to Beta 6 with the Updates window (`online`) | 25 of 25 | 25 of 25 |
| Beta 5 to the image of the Beta 6 ISO, and back (`release`) | 30 of 30 | 30 of 30 |

These are the two combinations that were not tried with Beta 5.

### What this does not show

Virtual machines need no firmware. The tests check that the files for common hardware are
in the image, that no link is broken, and that the kernel accepts the signed radio rules
for Wi-Fi. Whether a graphics card, Wi-Fi card, webcam or touchpad **works** can only be
seen on a real computer.

## Aurora Beta 5: KDE Plasma and GNOME, with system updates

### Beta 5: ConnectOS-KDE.iso (2.0 GB)

SHA-256 `b9aa12c36b04b0c47dbf35d93258f470e826ebdc95ef9d6a34f5ae71b7584d39`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start and system, BIOS (`tests/qemu-test.py`) | 25 of 25 |
| start and system, UEFI | 26 of 26 |
| programs open a window, videos play (`tests/desktop-apps.py`) | 17 of 17 |
| Software app: GParted, over the internet (`tests/software-test.py`) | 17 of 17 |
| Software app: Inkscape, over the internet | 19 of 19 |
| installation on an empty disk, BIOS (`tests/install-test.py`) | 26 of 26 |
| installation on an empty disk, UEFI | 30 of 30 |
| installation next to another ConnectOS, BIOS | 27 of 27 |
| installation next to another ConnectOS, UEFI | 31 of 31 |

<details><summary>Programs</summary>

| program | result |
|---|---|
| org.kde.dolphin | window after 2 s |
| org.kde.konsole | window after 2 s |
| systemsettings | window after 4 s |
| org.kde.kate | window after 2 s |
| org.kde.gwenview | window after 2 s |
| org.kde.okular | window after 2 s |
| org.kde.ark | window after 2 s |
| org.kde.spectacle | window after 5 s |
| org.kde.plasma-systemmonitor | window after 4 s |
| org.kde.kinfocenter | window after 4 s |
| connectos-browser | window after 6 s |
| vlc | window after 2 s |
| file:mp4 | window after 6 s |
| file:webm | window after 5 s |
| org.connectos.Software | window after 4 s |
| org.connectos.Installer | window after 4 s |
| org.connectos.Updater | window after 2 s |

</details>

### Beta 5: ConnectOS-GNOME.iso (1.7 GB)

SHA-256 `86d489fb8b5e25d4f2e10416e55242233840485bf69768e32867a731b4dc7056`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start and system, BIOS (`tests/qemu-test.py`) | 24 of 24 |
| start and system, UEFI | 25 of 25 |
| programs open a window, videos play (`tests/desktop-apps.py`) | 36 of 36 |
| Software app: GParted, over the internet (`tests/software-test.py`) | 17 of 17 |
| Software app: Inkscape, over the internet | 19 of 19 |
| installation on an empty disk, BIOS (`tests/install-test.py`) | 26 of 26 |
| installation on an empty disk, UEFI | 30 of 30 |
| installation next to another ConnectOS, BIOS | 27 of 27 |
| installation next to another ConnectOS, UEFI | 31 of 31 |

<details><summary>Programs</summary>

| program | result |
|---|---|
| org.gnome.Nautilus | window after 2 s |
| org.gnome.Epiphany | window after 4 s |
| org.gnome.Terminal | window after 2 s |
| org.gnome.Settings | window after 2 s |
| org.gnome.Loupe | window after 2 s |
| org.gnome.Evince | window after 2 s |
| org.gnome.FileRoller | window after 2 s |
| org.gnome.tweaks | window after 3 s |
| connectos-browser | window after 10 s |
| vlc | window after 4 s |
| org.gnome.TextEditor | window after 4 s |
| org.gnome.SystemMonitor | window after 2 s |
| org.gnome.Calculator | window after 2 s |
| org.gnome.clocks | window after 2 s |
| org.gnome.Weather | window after 2 s |
| org.gnome.Maps | window after 2 s |
| org.gnome.Showtime | window after 2 s |
| org.gnome.baobab | window after 2 s |
| org.gnome.DiskUtility | window after 2 s |
| org.gnome.Logs | window after 2 s |
| org.gnome.seahorse.Application | window after 2 s |
| org.gnome.SimpleScan | window after 4 s |
| gucharmap | window after 2 s |
| file:mp4 | window after 10 s |
| file:webm | window after 7 s |
| org.gnome.Snapshot | window after 2 s |
| dock:Files | window after 3 s |
| dock:Web | window after 9 s |
| dock:Terminal | window after 3 s |
| dock:Settings | window after 5 s |
| dock:Apps | window after 2 s |
| org.connectos.Software | window after 2 s |
| org.connectos.Installer | window after 4 s |
| org.connectos.Updater | window after 2 s |
| dock:Installer | window after 3 s |
| dock:Software | window after 3 s |

</details>

### System updates

`tests/update-vm-test.py`, starting from an installed Beta 4 each time: GNOME with BIOS,
KDE with UEFI. The other two combinations were not tried.

| what is tried | GNOME, BIOS | KDE, UEFI |
|---|---|---|
| **with what is published, over the internet**: Beta 4 to Beta 5 with the Updates window (`online`) | 25 of 25 | 25 of 25 |
| Beta 4 to the image of the Beta 5 ISO, and back (`release`) | 30 of 30 | 30 of 30 |
| update, go back, update again, a second update, `grub-mkconfig` (`life`) | 73 of 73 | 73 of 73 |
| the Updates window with mouse, keyboard and password (`window`) | 16 of 16 | 16 of 16 |
| forged, old and damaged files, too little space, stopping, cancelling (`refuse`) | 17 of 17 | 17 of 17 |
| power cuts while downloading, while unpacking and at the first start (`power`) | 31 of 31 | 31 of 31 |
| a version that cannot start: the old one comes back by itself (`noinit`) | 18 of 18 | not tried |
| a version without a login screen: the same, after 10 minutes (`nologin`) | not tried | 18 of 18 |

All rows except the first two use test versions, made from Beta 5 before its last changes.
The user's files, settings, own programs, languages, other users and programs from the
repository are checked after every update and every way back.
Getting Updates from Beta 4's Software app, with its buttons, was tried in both editions. It
is found after pressing the refresh button, because Beta 4 reads the list once a day.
`tests/updater-test.sh` checks the updater without a virtual machine: 51 of 51.

The login screen of KDE vanished in one of these tests and stayed away. It was made to end
in four ways on purpose: the old SDDM never brought it back, the one in Beta 5 did each time.

## Aurora Beta 4: KDE Plasma and GNOME, with the disk installer

### ConnectOS-KDE.iso (2.0 GB)

SHA-256 `38cdce4cfd3715bf06441c6c24ee124f1ab013a134ff1e65bd846f436d3e7c6a`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start and system, BIOS (`tests/qemu-test.py`) | 25 of 25 |
| start and system, UEFI | 26 of 26 |
| programs open a window, videos play (`tests/desktop-apps.py`) | 16 of 16 |
| Software app: GParted, over the internet (`tests/software-test.py`) | 17 of 17 |
| Software app: Inkscape, over the internet | 19 of 19 |
| installation on an empty disk, BIOS (`tests/install-test.py`) | 26 of 26 |
| installation on an empty disk, UEFI | 30 of 30 |
| installation next to another ConnectOS, BIOS | 27 of 27 |
| installation next to another ConnectOS, UEFI | 31 of 31 |

<details><summary>Programs</summary>

| program | result |
|---|---|
| org.kde.dolphin | window after 2 s |
| org.kde.konsole | window after 2 s |
| systemsettings | window after 4 s |
| org.kde.kate | window after 2 s |
| org.kde.gwenview | window after 2 s |
| org.kde.okular | window after 2 s |
| org.kde.ark | window after 2 s |
| org.kde.spectacle | window after 4 s |
| org.kde.plasma-systemmonitor | window after 2 s |
| org.kde.kinfocenter | window after 4 s |
| connectos-browser | window after 4 s |
| vlc | window after 2 s |
| org.connectos.Software | window after 4 s |
| org.connectos.Installer | window after 4 s |
| file:mp4 | window after 4 s |
| file:webm | window after 4 s |

</details>

### ConnectOS-GNOME.iso (1.7 GB)

SHA-256 `e8b13f32b3d7010dccd9ce5e85689ea843dbcd0d56d6a04d66c542449c34bf7f`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start and system, BIOS (`tests/qemu-test.py`) | 24 of 24 |
| start and system, UEFI | 25 of 25 |
| programs open a window, videos play (`tests/desktop-apps.py`) | 35 of 35 |
| Software app: GParted, over the internet (`tests/software-test.py`) | 17 of 17 |
| Software app: Inkscape, over the internet | 19 of 19 |
| installation on an empty disk, BIOS (`tests/install-test.py`) | 26 of 26 |
| installation on an empty disk, UEFI | 30 of 30 |
| installation next to another ConnectOS, BIOS | 27 of 27 |
| installation next to another ConnectOS, UEFI | 31 of 31 |

<details><summary>Programs</summary>

| program | result |
|---|---|
| org.gnome.Nautilus | window after 4 s |
| org.gnome.Epiphany | window after 6 s |
| org.gnome.Terminal | window after 2 s |
| org.gnome.Settings | window after 2 s |
| org.gnome.Loupe | window after -0 s |
| org.gnome.Evince | window after 2 s |
| org.gnome.FileRoller | window after 2 s |
| org.gnome.tweaks | window after 3 s |
| connectos-browser | window after 8 s |
| vlc | window after 1 s |
| org.gnome.TextEditor | window after 2 s |
| org.gnome.SystemMonitor | window after 3 s |
| org.gnome.Calculator | window after 2 s |
| org.gnome.clocks | window after 2 s |
| org.gnome.Weather | window after 2 s |
| org.gnome.Maps | window after 3 s |
| org.gnome.Showtime | window after 3 s |
| org.gnome.baobab | window after 2 s |
| org.gnome.DiskUtility | window after 3 s |
| org.gnome.Logs | window after 2 s |
| org.gnome.seahorse.Application | window after 2 s |
| org.gnome.SimpleScan | window after 2 s |
| gucharmap | window after 2 s |
| file:mp4 | window after 8 s |
| file:webm | window after 7 s |
| org.gnome.Snapshot | window after -0 s |
| dock:Files | window after 3 s |
| dock:Web | window after 7 s |
| dock:Terminal | window after 3 s |
| dock:Settings | window after 5 s |
| dock:Apps | window after 3 s |
| org.connectos.Software | window after 2 s |
| org.connectos.Installer | window after 4 s |
| dock:Installer | window after 5 s |
| dock:Software | window after 0 s |

</details>

### What an installation test does

It uses the installer with mouse and keyboard, starts the machine again without
the ISO, logs in and checks the system: file system, swap file, users and rights,
language, time zone, boot menu, network, `cpkg`, no failed services, no crashes, and
nothing left of the live session. It also signs in at the login screen and switches
the computer off. "Next to another ConnectOS" shrinks the first system to half of
the disk and starts both from the boot menu.

Tried by hand on test images of the same version:

* German, with a German keyboard and automatic login: all pages, the installed
  desktop and the keys Y and Z are right. In the installer the chosen keyboard
  counts at once, in both editions.
* A disk of 10 GB is refused with the reason, and cancelling changes nothing.
* A password that is too short is refused.
* All 347 languages that the installer can offer were built once.
* "Copy to RAM" still works after the disc is taken out.
* GNOME: an MP4 and a WebM play in the Video Player (which opens them) and in VLC, an
  MP3 in VLC; text, picture, archive and web page files open in the right program.

Seen and not explained:

* The installer was missing in the panel of KDE's live session in 2 of 16 starts, because
  Plasma sometimes loses its first settings. The live session now checks for that and
  puts it back; tried by removing the settings on purpose.
* KDE took up to a minute to switch off, right after the first sign-in, when the
  test computer was very busy (3 times). Plasma now gets 10 seconds instead of 40.

Found with these tests and fixed before the release: a GNOME program for the volume keys
crashed on a few starts, and GNOME Shell and Settings had the same fault. With a sound card
forced into the state that causes it, all three crashed before the fix and none after it.
GNOME's Video Player showed no window in 5 of 6 starts with a video, because it waited for
itself; after the fix 12 of 12 starts played. The program test now opens an MP4 and a WebM
in both editions and checks that the picture moves.

## ConnectOS-KDE.iso, Aurora Beta 3 (2.0 GB)

SHA-256 `ae271357c2a7e661f7f34f38419e9eec6319278f61132f4f4e1805809a447ea6`

| test | result |
|---|---|
| structure of the image (`tests/verify-iso.sh`) | passed |
| start and system, BIOS (`tests/qemu-test.py`) | 25 of 25 |
| start and system, UEFI | 26 of 26 |
| programs open a window (`tests/desktop-apps.py`) | 13 of 13 |
| Software app: GParted, over the internet (`tests/software-test.py`) | 17 of 17 |
| Software app: Inkscape, over the internet | 19 of 19 |

| program | result |
|---|---|
| org.kde.dolphin | window after 2 s |
| org.kde.konsole | window after 2 s |
| systemsettings | window after 4 s |
| org.kde.kate | window after 2 s |
| org.kde.gwenview | window after 2 s |
| org.kde.okular | window after 2 s |
| org.kde.ark | window after 2 s |
| org.kde.spectacle | window after 4 s |
| org.kde.plasma-systemmonitor | window after 4 s |
| org.kde.kinfocenter | window after 4 s |
| connectos-browser | window after 7 s |
| vlc | window after 2 s |
| org.connectos.Software | window after 4 s |

Tried by script and checked in pictures. The file types, the lock screen and the
glass modes were tried on test images from the same day, the rest on this one:

* VLC plays an MP4 (H.264, AAC) and a WebM (VP9, Opus) with a picture, and an
  MP3. The sound reaches PipeWire; nobody listened to it.
* Text, PDF, picture, archive, web page and video files open in the right program.
* The menu, the pinned programs and the calendar react to the mouse.
* ConnectOS login screen: a wrong password is refused, the right one signs in.
  Lock screen: the same, and in the live session it opens without a password.
* Light and dark theme; Clear, Frosted and Solid.
* The panel's settings were deleted on purpose: the menu and the pinned programs
  are still the ones of ConnectOS. Six more starts showed the right panel.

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

* KDE: one of about 13 starts lost the settings of the panel and showed the
  programs KDE has by default. The trigger was not found, and restarting Plasma
  21 times did not bring it back. The defaults are now the ones of ConnectOS.
* KDE: VLC played sound without a picture. Beta 2 (GNOME) has the same VLC and
  the same fault. In Beta 4 it works in both.
* KDE: the lock screen of the live session could not be opened.

* Password prompts for administrators refused the right password (up to Beta 2).
* GParted could not start in the live session, which has no password to enter.

* First GNOME image: black screen (GDM login rules missing). Four checks failed.
* Second image: the dock ignored clicks until something redrew it.
* Beta 2 test image: blank and leftover pieces in the browser window with
  QEMU's accelerated graphics, and square corners behind the rounded dock.

## Not tested

* Real computers, Wi-Fi, Bluetooth, printing, sleep, audible sound
* Installing next to Windows or another Linux, and "Replace a partition". Manual
  partitioning was only opened
* Boot splash and system sounds
* Updating an installed program through the Software app (cpkg's own upgrade is tested)
* System updates of KDE with BIOS and GNOME with UEFI, on other file systems, or on
  a computer whose boot menu belongs to another Linux

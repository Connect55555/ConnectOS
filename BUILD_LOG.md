# ConnectOS build log

Build computer: Ubuntu 24.04 in WSL2, 12 CPUs, 16 GB of memory. It only runs
the build. Nothing from it ends up in ConnectOS. The log of the core system is
in [ROADMAP.md](documentation/ROADMAP.md).

## GNOME edition, finished 2026-12-23

| step | result |
|---|---|
| shared desktop foundation | 260 of 260 steps built |
| GNOME | 70 of 70 packages built |
| branding, edition settings, `cpkg` | done |
| size | 7.4 GB unpacked |

What failed on the way, and the fix:

| problem | cause | fix |
|---|---|---|
| WebKitGTK ran out of memory twice | too many compilers at once | one compiler per 4 GB, and a stopped build continues where it was |
| Samba would not install | no `/run/lock` in the build environment | created when the environment is set up |
| GNOME Session would not install | the book moves a manual that is not built | that line is left out |
| the first image booted to a black screen | GDM picks its login (PAM) rules by looking for a known distribution, found none and installed none | the LFS rules are chosen explicitly (`default-pam-config=lfs`) |
| text was drawn in Luxi Sans | the font calls itself "Inter Variable", the settings ask for "Inter" | a fontconfig alias, checked on every build |
| the dock was half off the screen and ignored clicks after start-up | it was placed while hidden, when it has no size | placed again when it is shown |

Wallpapers no longer have glass panels, only the ribbons.

## Applications for Beta 2, finished 2026-12-24

45 more packages, from nano to Qt 6, VLC and the browser (`build/gnome-apps`).

| problem | cause | fix |
|---|---|---|
| gtkmm and git would not install | the book moves manuals that are not built | those lines are left out |
| VLC had no window | its build did not find Qt's `qmake6` and left the interface out silently | a link to it, and the recipe now fails if the plugin is missing |
| image too large for GitHub | debugging data | removed from the image (`scripts/lib/strip-root.sh`) |
| blank and leftover pieces in the browser | with QEMU's accelerated graphics, the browser's partial clears wiped neighbouring areas | `gfx.webrender.scissored-cache-clears.enabled` is off |
| square corners behind the dock | GNOME Shell only blurs rectangles | a patch that rounds the blurred area |
| no Documents or Pictures folder | the service that creates them was not enabled | enabled for every user |

## Software app and first packages, finished 2026-12-25

30 packages built with `scripts/build-packages.py`.

| problem | cause | fix |
|---|---|---|
| administrators' passwords refused in every password window | polkit's PAM file includes only `system-auth`, which covers just the password here | own file, `config/common/pam/polkit-1` |
| GParted asked for a password in the live session | the live user has none | administrator actions are allowed there, as `sudo` already was |
| imlib2 and gtkmm3 stopped at the end | the book copies manuals that are not there | those lines are left out |
| glad failed | its tests open OpenGL windows, and there is no screen while building | tests left out |
| screen would replace files of ncurses | both ship the same terminal descriptions | left out of the package |

The image leaves out static libraries (680 MB) and Python's own tests (160 MB).

## KDE edition, finished 2026-12-26

Qt 6.11, KDE Frameworks 6.29, Plasma 6.7 and the KDE programs, on the same 260
foundation steps as GNOME (`build/kde`, `build/kde-apps`).

| problem | cause | fix |
|---|---|---|
| kdsoap-ws-discovery-client would not install | the book moves a manual that is not built | that line is left out |
| parts of Plasma stopped, looking for Qt 5 | they build for both versions by default | Qt 5 support is switched off |
| the edition settings stopped | a file of `sudo` was not taken over from the finished GNOME edition | `scripts/seed-edition.py` finds it now |
| the browser had no window | its `omni.ja` was not taken over either | the same |
| stripes and dashed edges in the Glass theme | Plasma tiles the edges of a frame, and outlines do not survive that | edges are stretched, and drawn as filled shapes |
| square shadows behind round corners | the shadow ignored the corner | it follows the corner |
| Favorites was empty | the layout marked them as already moved | the layout lists them |
| the lock screen of the live session could not be opened | the live user has no password, and that was refused | allowed for the live session only |
| VLC played sound without a picture | VLC 3 cannot show video in a Wayland window, but opens one with Qt 6 | it asks for X11 first (Xwayland); the recipe of the GNOME edition is changed too |
| a start in about 13 showed KDE's default programs in the panel | not found; Plasma lost what the layout had set | the defaults of the menu and task bar are the same as the layout now |
| VLC asked a question before the first video | its privacy window | answered in the default settings: no information is fetched from the internet |

The image also leaves out the caches of the build in root's home (700 MB).

## Disk installer, 2026-12-26

Calamares 3.4.3, kpmcore 26.04.3 and what they need, for both editions
(`build/common/installer`, `config/common/installer`).

| problem | cause | fix |
|---|---|---|
| installed systems would have had the live user and its rights | the live session's changes were part of the image | they are in a second file now, which is not copied |
| the installer did not open | `pkexec` refuses when the program that called it has ended | it runs as a child of the start script |
| GRUB showed plain text on the installed system | GRUB's text needs 40 columns, and the letters of Inter are too wide for that at 640x480 | JetBrains Mono for text, Inter only in the design; larger screen modes first |
| other systems on the disk were not found, without a message | os-prober 1.85 reads disks only through `grub-mount`, which GRUB leaves out if FUSE is not there yet | `grub-mount` is built after FUSE |
| the password was typed on another keyboard than the chosen one (KDE) | KWin did not follow the change | the live session's KWin takes its layout from the system setting |
| no picture of the keyboard | `ckbcomp` was missing | built from console-setup |
| black names on dark ground, list of steps stayed English | fixed colour and missing translation in Calamares | patched |
| GNOME: libraries in `/usr/lib64` | a change that the book makes to KDE's build modules was missing | made here too |
| GNOME: bright window on a dark desktop, wrong icon | the installer runs as root and does not see the user's settings; it had another name than its menu entry | colours handed over, name corrected |
| GNOME: windows went behind the dock | GNOME reserves space only for things at the very edge of the screen | an empty strip at the edge reserves it |
| KDE: the installer was missing in the panel on some live starts | Plasma sometimes loses the widgets' first settings; why was not found (0 of 116 provoked first starts) | the live session looks for it during the first half minute and puts them back |
| GNOME: VLC showed no video in the image that was to be Beta 4 | the fix for KDE was in the shared recipe, but GNOME's VLC was older than the fix | built again. All other recipes were compared with the time they were built: none was out of date |
| GNOME: `gsd-media-keys` crashed on a few starts | libgnome-volume-control uses the active profile of a sound card without checking that there is one; PipeWire can announce the card before it has chosen a profile. GNOME Shell and Settings have copies of the same code | patched in all three (`config/gnome/patches/gvc-card-without-profile.patch`). With a sound card forced into that state all three crashed before, and none does now |
| GNOME: Video Player often showed no window for a video | while GStreamer set up its outputs, the desktop's media controls asked the player for its volume; both waited for each other. 1 of 6 starts worked | the player reads the volume once the video is loaded (`config/gnome/patches/showtime-volume-deadlock.patch`); 12 of 12 starts work. The program test now opens videos too |
| KDE: switching off took up to a minute, sometimes, right after the first sign-in | not found; seen only while the build computer was very busy | Plasma gets 10 seconds to end instead of 40 |

## System updates, 2026-12-28

`connectos-update`, the Updates window and what the tests with an installed Beta 4 found
(`config/common/updater`).

| problem | cause | fix |
|---|---|---|
| a good new version was never confirmed, so the old one came back | `loginctl --output=json` prints a table in this version of systemd | `--json=short` |
| Enter in "Restart now?" cancelled | the window had no default answer | Restart is the default; for going back it stays Cancel |
| after a power cut the download started from the beginning | the data had not reached the disk | it is saved every five seconds |
| KDE: empty places instead of icons in Updates and Software | Breeze does not have some icons that GNOME programs use | both take them from Adwaita |
| KDE: a black screen instead of the login screen, until the next start | SDDM does nothing when its login screen ends without a login. Seen once, on a busy computer, when the console was switched while it was starting; what ended it is not known | SDDM is patched to start it again (`build/kde/0530-sddm.sh`) |
| the Software app offers "Updates" in Beta 5, where it is built in | cpkg listed packages that are part of the system | it leaves them out; found after the images were tested, so it is not in Beta 5 |

## Firmware and drivers for real computers, 2026-12-29

Found while preparing the first test on a real computer. Virtual machines need none of this, so
no test had shown it (`config/common/firmware`, `config/common/kernel/connectos.config`).

| problem | cause | fix |
|---|---|---|
| no firmware at all in Beta 1 to 5 | linux-firmware was planned, but never became a recipe | `build/common/extras/0040-linux-firmware.sh`; the build stops if a file for common hardware is missing, and the boot test looks for them |
| all of linux-firmware would make the KDE image too large for GitHub | 2 GiB limit | only the files that our drivers name, without those for servers, access points and small boards: 161 MB compressed |
| no driver for Realtek and other Wi-Fi chips | `RTW88` and `RTW89` are only the shared part, each chip has its own option | the options of the chips |
| no driver for webcams, touchpads on I2C, Bluetooth mice, game controllers, Intel VMD | never asked for | asked for |
| the newest Intel Wi-Fi chips were left out | Linux 7.1 names their files with the text of a macro (`cIWL_BZ_UCODE_CORE_MAX`) | the selection knows that |
| some newer Intel laptops would have had no sound | with a built-in microphone, the kernel prefers a way that needs more firmware | it uses the other way (`config/common/modprobe/connectos-sound.conf`) |

## First try on a real computer, 2026-12-30

Beta 6 showed a black screen on it, in all three entries of the boot menu. Until then the tests
had started the image only as a DVD.

| problem | cause | fix |
|---|---|---|
| no start from a USB stick (Beta 1 to 6) | systemd 261 loads some libraries only when it needs them. The initramfs lacked libkmod, so udev loaded no drivers and the stick was never found | the libraries are in the initramfs; the tests start the image as a USB stick too (`--usb`) |
| nothing on the screen said so | messages went only where the boot screen hides them | errors of the initramfs are shown on the screen |
| safe graphics stayed in text mode with BIOS | the menu entry did not pass the graphics mode on | it does |
| GNOME Settings crashed once in the tests | GTK 4 looks up an icon in its cache while another thread destroys it. GTK's main branch had the same code | `config/common/patches/gtk4-icon-cache-race.patch` |

Beta 7, with these changes, starts and installs on the same computer.

## Rebuilding

```sh
sudo scripts/connectos-build.sh edition kde      # or gnome
sudo scripts/make-iso.sh kde
```

`CONNECTOS_ISO_TEST=1` before `make-iso.sh` makes a large image for testing in
about three minutes. It is not copied to `out/`.

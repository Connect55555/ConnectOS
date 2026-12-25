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

## Rebuilding

```sh
sudo scripts/connectos-build.sh edition gnome
sudo scripts/make-iso.sh gnome      # CONNECTOS_ISO_LEVEL=3 makes a larger test image faster
```

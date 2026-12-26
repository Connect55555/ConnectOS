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

## Rebuilding

```sh
sudo scripts/connectos-build.sh edition kde      # or gnome
sudo scripts/make-iso.sh kde
```

`CONNECTOS_ISO_TEST=1` before `make-iso.sh` makes a large image for testing in
about three minutes. It is not copied to `out/`.

# ConnectOS Glass

ConnectOS Glass is the ConnectOS design language: translucent, layered
surfaces that pick up the colour of what is behind them, soft depth, rounded
geometry and calm motion. It is an original design. It contains no Apple
assets, icons or branding.

## One source of truth

`branding/glass/tokens.json` defines everything: accent colours, light and
dark palettes, the three appearance modes, radii, spacing, shadows, motion
and typography. `branding/glass/generate.py` turns the tokens into native
theme files for both desktops. Nothing is styled by hand in two places, so
the editions cannot drift apart.

| token group | used for |
|---|---|
| `accent` | selection, focus rings, toggles, progress, links. Default `#3D8BFF`, secondary `#38D6C4` |
| `palette.light/dark` | glass tint, text, secondary text, window/view/button backgrounds |
| `modes.*` | surface opacity, blur radius (GNOME) and KWin blur strength (KDE), highlight, border |
| `radius` | window 14, panel 20, popup 18, card 14, button 10 |
| `motion` | 140/220/360 ms, `cubic-bezier(0.22, 0.8, 0.24, 1)`, KDE animation factor 0.7 |
| `typography` | Inter 10 pt UI, 10.5 pt semibold titles, JetBrains Mono 10 pt |

## Appearance modes

| mode | character | KDE | GNOME |
|---|---|---|---|
| **Clear Glass** | most transparent, strongest reflections | Plasma theme `ConnectOS-Glass-Clear`, KWin blur 9 | extension mode `clear`, blur radius 28 |
| **Frosted Glass** (default) | heavier blur, softer surfaces | `ConnectOS-Glass-Frosted`, KWin blur 13 + noise 2 | `frosted`, blur radius 56 |
| **Solid** | near-opaque; for accessibility and slow GPUs | `ConnectOS-Glass-Solid`, blur effect off | `solid`, blur effects removed |

Switch with `connectos-appearance clear|frosted|solid`. On KDE it calls
`plasma-apply-desktoptheme` and reconfigures KWin. On GNOME it sets the
GSettings key the Glass extension watches. Both change live, without
logging out.

## Readability is enforced, not hoped for

Glass over a busy wallpaper can make text unreadable. `generate.py` composites
each surface over worst-case backdrops (pure white, mid-grey, pure black) and
computes the WCAG contrast ratio of body text. If a mode's token opacity
falls below `contrast.min_text_ratio` (4.5:1), the generator raises that
surface's opacity until it passes, and reports it. The build fails if any
combination still misses the target. With the current tokens:

| scheme | Clear | Frosted | Solid |
|---|---|---|---|
| light | 0.42 → **0.50** | 0.66 | 0.97 |
| dark | 0.38 → **0.64** | 0.62 → **0.64** | 0.97 |

Blur makes real backgrounds even flatter than these extremes, so on screen
the contrast is at least this good.

## Per-desktop implementation

**KDE Plasma** (supported Plasma mechanisms only):
* Plasma desktop themes. SVG 9-slice frames for the panel, dialogs, tooltips
  and widgets. Fills use the `ColorScheme-Background` class, so one theme
  follows light/dark. `mask-*` elements tell KWin where to blur, and
  `shadow-*` elements give soft depth. This covers the panel, application
  launcher, task manager, notifications, the system tray / quick settings
  popups and widgets.
* Colour schemes `ConnectOSGlassLight/Dark` with
  `AccentColorFromWallpaper=true` (Plasma's built-in wallpaper-aware accent).
* Aurorae window decoration `ConnectOS-Glass`: translucent title bar, round
  glyph buttons, accent/negative hover.
* Look-and-feel package `org.connectos.glass.desktop`: a floating, centred
  bottom panel (launcher, pinned and running apps, tray, clock), the splash
  screen and defaults. Selected in System Settings like any global theme.
* SDDM login theme `connectos` (Qt 6): glass card over the blurred wallpaper.

**GNOME** (supported GNOME mechanisms only):
* Shell extension `connectos-glass@connectos.org`. It applies
  `Shell.BlurEffect` (background mode) to the top bar, quick settings,
  calendar/notifications and the overview, and provides the floating glass
  dock (favourites, running apps, app grid). Stylesheets are generated per
  scheme (`stylesheet-light.css`, `stylesheet-dark.css`) and per mode.
* GSettings overrides: Inter/JetBrains Mono, wallpapers, sound theme,
  window buttons, the enabled extension.
* `connectos-accentd`: maps the wallpaper's dominant saturated hue to the
  nearest libadwaita accent colour (wallpaper-aware accent on GNOME).
* Limitation: libadwaita applications cannot get translucent window
  backgrounds through supported APIs. On GNOME, Glass covers the shell. Apps
  follow the accent colour and light/dark scheme.

## Brand

* **Logo**: a glass tile holding an open ring whose ends are two linked nodes,
  the "C" of ConnectOS and a connection between two points
  (`branding/logo/`). It also has a symbolic version for panels.
* **Wallpapers**: "Aurora" day, night and dusk. Generated vector art (soft
  light ribbons behind frosted panes), rendered at 3840×2160.
* **Sounds**: a freedesktop sound theme synthesised by `generate-sounds.sh`.
  A rising major-sixth motif for login, falling for logout, soft tones for
  notifications.
* **Boot**: a GRUB theme (glass menu over Aurora Night, Inter fonts) and a
  Plymouth script theme (logo, gradient progress pill, glass password card).
* **Installer**: Calamares branding with a glass-card slideshow.

All artwork is CC BY-SA 4.0 (see `branding/LICENSE-ARTWORK.md`).

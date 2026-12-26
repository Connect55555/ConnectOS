#!/usr/bin/env python3
"""ConnectOS Glass theme generator.

Reads tokens.json and writes native theme files for both editions:

  kde/plasma/desktoptheme/ConnectOS-Glass-{Clear,Frosted,Solid}/   Plasma Svg themes
  kde/color-schemes/ConnectOSGlass{Light,Dark}.colors               KDE color schemes
  kde/aurorae/themes/ConnectOS-Glass-{Light,Dark}/                  window decoration
  kde/kwin/connectos-glass-{mode}.kwinrc                            blur settings per mode
  gnome/connectos-glass@connectos.org/stylesheet-{light,dark}.css   Shell styles per mode
  shared/glass-modes.json                                           mode table for connectos-appearance

It also verifies that body text keeps the contrast ratio required by
tokens.contrast.min_text_ratio on every surface/mode/backdrop combination,
and fails if it does not (Requirement: "text and controls remain readable").

usage: generate.py OUTDIR
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(HERE, "tokens.json")))
MODES = ["clear", "frosted", "solid"]
MODE_DIR = {"clear": "Clear", "frosted": "Frosted", "solid": "Solid"}


# ------------------------------------------------------------------ colour math
def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb2hex(c):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(v))) for v in c)


def mix(a, b, t):
    """Composite colour a with opacity t over b."""
    a, b = hex2rgb(a), hex2rgb(b)
    return rgb2hex(tuple(a[i] * t + b[i] * (1 - t) for i in range(3)))


def lum(h):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = hex2rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def rgba(h, a):
    r, g, b = hex2rgb(h)
    return f"rgba({r}, {g}, {b}, {a:.2f})"


def kde_rgb(h):
    return ",".join(str(v) for v in hex2rgb(h))


# ------------------------------------------------------------------ checks
def check_contrast():
    need = T["contrast"]["min_text_ratio"]
    failures = []
    # Blur averages the backdrop, so worst cases are pure white/black behind glass.
    for scheme in ("light", "dark"):
        p = T["palette"][scheme]
        for m in MODES:
            op = T["modes"][m]["surface_opacity"][scheme]
            for backdrop in ("#FFFFFF", "#000000", "#808080"):
                surf = mix(p["glass_tint"], backdrop, op)
                r = contrast(p["text"], surf)
                if r < need:
                    failures.append(f"{scheme}/{m} over {backdrop}: text {p['text']} on {surf} = {r:.2f}")
    return failures


def effective_opacity(scheme, mode):
    """Opacity actually used for text-bearing surfaces: raise it until text
    reaches the contrast target over the worst-case backdrop."""
    p = T["palette"][scheme]
    need = T["contrast"]["min_text_ratio"]
    op = T["modes"][mode]["surface_opacity"][scheme]
    while op < 1.0:
        worst = min(contrast(p["text"], mix(p["glass_tint"], bd, op))
                    for bd in ("#FFFFFF", "#000000", "#808080"))
        if worst >= need:
            break
        op = round(op + 0.01, 2)
    return op


# ------------------------------------------------------------------ Plasma SVG frames
def frame_svg(r, fill_op, border_op, hi_op, prefix="", with_mask=True, with_shadow=False):
    """9-slice Plasma frame. Colours come from the active KDE colour scheme via
    the ColorScheme-* classes, so one theme adapts to light and dark."""
    c = 4                       # centre size
    S = 2 * r + c
    out = []
    p = (prefix + "-") if prefix else ""

    # Corners (quarter discs) and the 1 pixel border as filled shapes. Not as
    # strokes: those reach half a pixel out of their piece, which then no longer
    # fits its neighbours.
    q, i = r, r - 1
    corners = {
        "topleft":     (f"M{q},0 V{q} H0 A{q},{q} 0 0 1 {q},0 Z",
                        f"M0,{q} A{q},{q} 0 0 1 {q},0 V1 A{i},{i} 0 0 0 1,{q} Z"),
        "topright":    (f"M{q+c},0 V{q} H{S} A{q},{q} 0 0 0 {q+c},0 Z",
                        f"M{q+c},0 A{q},{q} 0 0 1 {S},{q} H{S-1} A{i},{i} 0 0 0 {q+c},1 Z"),
        "bottomleft":  (f"M0,{q+c} H{q} V{S} A{q},{q} 0 0 1 0,{q+c} Z",
                        f"M0,{q+c} A{q},{q} 0 0 0 {q},{S} V{S-1} A{i},{i} 0 0 1 1,{q+c} Z"),
        "bottomright": (f"M{q+c},{q+c} H{S} A{q},{q} 0 0 1 {q+c},{S} Z",
                        f"M{S},{q+c} A{q},{q} 0 0 1 {q+c},{S} V{S-1} A{i},{i} 0 0 0 {S-1},{q+c} Z"),
    }
    for name, (d, arc) in corners.items():
        top = name.startswith("top")
        o = hi_op if top else border_op
        out.append(f'<g id="{p}{name}"><path class="ColorScheme-Background" '
                   f'style="fill:currentColor;fill-opacity:{fill_op:.2f}" d="{d}"/>'
                   f'<path style="fill:#ffffff;fill-opacity:{o:.2f}" d="{arc}"/></g>')
    edges = {
        "top":    (q, 0, c, q, (q, 0, c, 1), hi_op),
        "bottom": (q, q + c, c, q, (q, S - 1, c, 1), border_op),
        "left":   (0, q, q, c, (0, q, 1, c), border_op),
        "right":  (q + c, q, q, c, (S - 1, q, 1, c), border_op),
    }
    for name, (x, y, w, h, line, o) in edges.items():
        out.append(f'<g id="{p}{name}"><rect class="ColorScheme-Background" '
                   f'style="fill:currentColor;fill-opacity:{fill_op:.2f}" x="{x}" y="{y}" width="{w}" height="{h}"/>'
                   f'<rect style="fill:#ffffff;fill-opacity:{o:.2f}" x="{line[0]}" y="{line[1]}" '
                   f'width="{line[2]}" height="{line[3]}"/></g>')
    out.append(f'<rect id="{p}center" class="ColorScheme-Background" '
               f'style="fill:currentColor;fill-opacity:{fill_op:.2f}" x="{q}" y="{q}" width="{c}" height="{c}"/>')
    # content margins
    m = max(6, r // 2)
    for side in ("top", "bottom", "left", "right"):
        out.append(f'<rect id="{p}hint-{side}-margin" style="fill:none" width="{m}" height="{m}" x="0" y="0"/>')
    # Without this, Plasma repeats the 4 pixel edges instead of stretching them,
    # which shows as stripes.
    out.append(f'<rect id="{p}hint-stretch-borders" style="fill:none" width="1" height="1" x="0" y="0"/>')
    if with_mask:   # opaque copy: tells KWin where to blur
        mp = "mask-" + p
        for name, (d, _) in corners.items():
            out.append(f'<path id="{mp}{name}" style="fill:#000000" d="{d}"/>')
        for name, (x, y, w, h, _, _) in edges.items():
            out.append(f'<rect id="{mp}{name}" style="fill:#000000" x="{x}" y="{y}" width="{w}" height="{h}"/>')
        out.append(f'<rect id="{mp}hint-stretch-borders" style="fill:none" width="1" height="1" x="0" y="0"/>')
        out.append(f'<rect id="{mp}center" style="fill:#000000" x="{q}" y="{q}" width="{c}" height="{c}"/>')
    if with_shadow:
        out.append(shadow_elements(r))
    body = "\n".join(out)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}" viewBox="0 0 {S} {S}">\n'
            '<style type="text/css" id="current-color-scheme">'
            '.ColorScheme-Background{color:#eff0f1;}.ColorScheme-Text{color:#232629;}</style>\n'
            f"{body}\n</svg>\n")


def shadow_elements(r):
    """Soft drop shadow slices (shadow-*) for dialogs and tooltips, following
    the frame's round corners. The corner slices reach r under the frame."""
    s = T["shadow"]["popup"]
    b = s["blur"]
    op = s["opacity"]["dark"] * 0.5
    # Strongest at the frame, gone at the outer edge.
    fade = ((0, 1), (0.25, 0.56), (0.5, 0.25), (0.75, 0.06), (1, 0))
    def stops(first):
        return "".join(f'<stop offset="{first + t * (1 - first):.4f}" stop-color="#000" stop-opacity="{op * f:.3f}"/>'
                       for t, f in fade)
    n = b + r                   # side of a corner slice
    parts = ["<defs>"]
    for name, x, y in (("topleft", 1, 1), ("topright", 0, 1), ("bottomleft", 1, 0), ("bottomright", 0, 0)):
        edge = (r - 0.5) / n    # nothing below the frame itself, which is translucent
        parts.append(f'<radialGradient id="sh-{name}" cx="{x}" cy="{y}" fx="{x}" fy="{y}" r="1">'
                     f'<stop offset="{edge:.4f}" stop-color="#000" stop-opacity="0"/>{stops((r + 0.5) / n)}</radialGradient>')
    for name, x1, y1, x2, y2 in (("top", 0, 1, 0, 0), ("bottom", 0, 0, 0, 1), ("left", 1, 0, 0, 0), ("right", 0, 0, 1, 0)):
        parts.append(f'<linearGradient id="sh-{name}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{stops(0)}</linearGradient>')
    parts.append("</defs>")
    for name in ("topleft", "topright", "bottomleft", "bottomright", "top", "bottom", "left", "right"):
        size = b if name in ("top", "bottom", "left", "right") else n
        parts.append(f'<rect id="shadow-{name}" x="0" y="0" width="{size}" height="{size}" style="fill:url(#sh-{name})"/>')
    parts.append(f'<rect id="shadow-center" x="0" y="0" width="{b}" height="{b}" style="fill:none"/>')
    parts.append('<rect id="shadow-hint-stretch-borders" style="fill:none" width="1" height="1" x="0" y="0"/>')
    for side in ("top", "bottom", "left", "right"):
        parts.append(f'<rect id="shadow-hint-{side}-margin" width="{b}" height="{b}" style="fill:none"/>')
    return "\n".join(parts)


def plasma_theme(outdir, mode):
    md = T["modes"][mode]
    name = f"ConnectOS-Glass-{MODE_DIR[mode]}"
    root = os.path.join(outdir, "kde", "plasma", "desktoptheme", name)
    # The Plasma frame uses the colour scheme's background; use the more
    # opaque of the light/dark effective opacities so both stay legible.
    fill = max(effective_opacity("light", mode), effective_opacity("dark", mode))
    hi, border = md["highlight_opacity"], md["border_opacity"]["light"]
    R = T["radius"]
    files = {
        "widgets/panel-background.svg": frame_svg(R["panel"], fill, border, hi),
        "dialogs/background.svg": frame_svg(R["popup"], fill, border, hi, with_shadow=True),
        "widgets/tooltip.svg": frame_svg(R["small"] + 4, max(fill, 0.85), border, hi, with_shadow=True),
        "widgets/background.svg": frame_svg(R["card"], fill, border, hi),
        "solid/widgets/panel-background.svg": frame_svg(R["panel"], 0.97, border, hi, with_mask=False),
        "solid/dialogs/background.svg": frame_svg(R["popup"], 0.97, border, hi, with_mask=False, with_shadow=True),
        "opaque/dialogs/background.svg": frame_svg(R["popup"], 0.97, border, hi, with_mask=False, with_shadow=True),
        "opaque/widgets/panel-background.svg": frame_svg(R["panel"], 0.97, border, hi, with_mask=False),
    }
    for rel, svg in files.items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", newline="\n") as f:
            f.write(svg)
    meta = {
        "KPlugin": {
            "Id": name,
            "Name": f"ConnectOS Glass — {md['label']}",
            "Description": md["description"],
            "Authors": [{"Name": "ConnectOS Project"}],
            "License": "CC-BY-SA-4.0",
            "Version": "1.0",
            "Category": "",
        },
        "X-Plasma-API-Minimum-Version": "6.0",
        "X-Plasma-Theme-Inherits": "default",
    }
    with open(os.path.join(root, "metadata.json"), "w", newline="\n") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    with open(os.path.join(root, "plasmarc"), "w", newline="\n") as f:
        f.write("[ContrastEffect]\nenabled=true\ncontrast=0.9\nintensity=1.0\nsaturation=1.6\n"
                "[AdaptiveTransparency]\nenabled=false\n"
                f"[Units]\nlongDuration={T['motion']['normal_ms']}\n")


# ------------------------------------------------------------------ KDE colour schemes
def kde_colors(outdir, scheme):
    p, a = T["palette"][scheme], T["accent"]
    name = f"ConnectOSGlass{scheme.capitalize()}"
    sel_text = "#FFFFFF"

    def group(bg, alt, fg):
        return (f"BackgroundAlternate={kde_rgb(alt)}\nBackgroundNormal={kde_rgb(bg)}\n"
                f"DecorationFocus={kde_rgb(a['default'])}\nDecorationHover={kde_rgb(a['default'])}\n"
                f"ForegroundActive={kde_rgb(a['default'])}\nForegroundInactive={kde_rgb(p['text_secondary'])}\n"
                f"ForegroundLink={kde_rgb(a['link'])}\nForegroundNegative={kde_rgb(a['negative'])}\n"
                f"ForegroundNeutral={kde_rgb(a['neutral'])}\nForegroundNormal={kde_rgb(fg)}\n"
                f"ForegroundPositive={kde_rgb(a['positive'])}\nForegroundVisited={kde_rgb(a['visited'])}\n")
    s = [f"[General]\nColorScheme={name}\nName=ConnectOS Glass {scheme.capitalize()}\n"
         "shadeSortColumn=true\naccentColorFromWallpaper=true\n",
         "[KDE]\ncontrast=4\n",
         "[ColorEffects:Disabled]\nColor=56,56,56\nColorAmount=0\nColorEffect=0\nContrastAmount=0.65\n"
         "ContrastEffect=1\nIntensityAmount=0.1\nIntensityEffect=2\n",
         "[ColorEffects:Inactive]\nChangeSelectionColor=true\nColor=112,111,110\nColorAmount=0.025\n"
         "ColorEffect=2\nContrastAmount=0.1\nContrastEffect=2\nEnable=false\nIntensityAmount=0\nIntensityEffect=0\n",
         "[Colors:Window]\n" + group(p["window"], p["alternate"], p["text"]),
         "[Colors:View]\n" + group(p["view"], p["alternate"], p["text"]),
         "[Colors:Button]\n" + group(p["button"], p["alternate"], p["text"]),
         "[Colors:Header]\n" + group(p["header"], p["alternate"], p["text"]),
         "[Colors:Header][Inactive]\n" + group(p["header"], p["alternate"], p["text_secondary"]),
         "[Colors:Selection]\n" + group(a["default"], mix(a["default"], p["view"], 0.8), sel_text),
         "[Colors:Tooltip]\n" + group(p["tooltip"], p["tooltip"], p["tooltip_text"]),
         "[Colors:Complementary]\n" + group(T["palette"]["dark"]["window"], T["palette"]["dark"]["alternate"],
                                            T["palette"]["dark"]["text"]),
         f"[WM]\nactiveBackground={kde_rgb(p['header'])}\nactiveForeground={kde_rgb(p['text'])}\n"
         f"activeBlend={kde_rgb(p['header'])}\ninactiveBackground={kde_rgb(p['window'])}\n"
         f"inactiveForeground={kde_rgb(p['text_secondary'])}\ninactiveBlend={kde_rgb(p['window'])}\n"]
    d = os.path.join(outdir, "kde", "color-schemes")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name + ".colors"), "w", newline="\n") as f:
        f.write("\n".join(s))


# ------------------------------------------------------------------ Aurorae decoration
def aurorae(outdir, scheme):
    """Window frame for one colour scheme: title and button colours are fixed in
    an Aurorae theme, so light and dark each have their own."""
    name = f"ConnectOS-Glass-{scheme.capitalize()}"
    p = T["palette"][scheme]
    glyph = p["text"]
    root = os.path.join(outdir, "kde", "aurorae", "themes", name)
    os.makedirs(root, exist_ok=True)
    R = T["radius"]["window"]
    md = T["modes"][T["default_mode"]]
    title_h = 34
    # decoration.svg: 9-slice frame, active/inactive, translucent titlebar area
    # that KWin blurs (Aurorae exposes the same mask convention as Plasma).
    act = frame_svg(R, effective_opacity(scheme, T["default_mode"]), md["border_opacity"][scheme],
                    md["highlight_opacity"] * (1 if scheme == "light" else 0.35), prefix="decoration")
    # Aurorae looks for the blur mask under "mask-...", without the frame's prefix.
    act = act.replace('id="mask-decoration-', 'id="mask-')
    inact = frame_svg(R, 0.90, md["border_opacity"][scheme], 0.1, prefix="decoration-inactive",
                      with_mask=False)
    # merge the two frames into one document
    inner_inact = inact.split("\n", 2)[2].rsplit("</svg>", 1)[0]
    svg = act.rsplit("</svg>", 1)[0] + inner_inact + "</svg>\n"
    with open(os.path.join(root, "decoration.svg"), "w", newline="\n") as f:
        f.write(svg)
    # buttons: original round glyph buttons
    glyphs = {
        "close": "M8,8 L16,16 M16,8 L8,16",
        "maximize": "M8,14 L12,10 L16,14",
        "restore": "M8,10 L12,14 L16,10",
        "minimize": "M8,12 L16,12",
        "alldesktops": "M10,10 h4 v4 h-4 z",
        "keepabove": "M8,15 L12,9 L16,15",
        "keepbelow": "M8,9 L12,15 L16,9",
        "shade": "M8,10 h8",
        "help": "M10,9.5 a2,2 0 1 1 2.5,2 v1.5 M12,15.5 v0.5",
    }
    a = T["accent"]
    for btn, g in glyphs.items():
        hover = a["negative"] if btn == "close" else a["default"]
        states = []
        for st, circ, circ_op, glyph_col, glyph_op in (
                ("active", "#FFFFFF", 0.0, glyph, 0.85),
                ("hover", hover, 0.95, "#FFFFFF", 1.0),
                ("pressed", hover, 0.75, "#FFFFFF", 1.0),
                ("inactive", "#FFFFFF", 0.0, glyph, 0.40),
                ("deactivated", "#FFFFFF", 0.0, glyph, 0.25)):
            states.append(f'<g id="{st}-center"><rect width="24" height="24" style="fill:none"/>'
                          f'<circle cx="12" cy="12" r="10" style="fill:{circ};fill-opacity:{circ_op}"/>'
                          f'<path d="{g}" style="fill:none;stroke:{glyph_col};stroke-opacity:{glyph_op};'
                          'stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round"/></g>')
        with open(os.path.join(root, f"{btn}.svg"), "w", newline="\n") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24">'
                    + "".join(states) + "</svg>\n")
    with open(os.path.join(root, f"{name}rc"), "w", newline="\n") as f:
        f.write(f"""[General]
ActiveTextColor={kde_rgb(p['text'])}
InactiveTextColor={kde_rgb(p['text_secondary'])}
TitleAlignment=Center
TitleVerticalAlignment=Center
Animation={T['motion']['fast_ms']}
UseTextShadow=false
ActiveHighlightColor={kde_rgb(T['accent']['default'])}
Shadow=true
DecorationPosition=0

[Layout]
BorderLeft=1
BorderRight=1
BorderBottom=1
TitleEdgeTop=6
TitleEdgeBottom=6
TitleEdgeLeft=10
TitleEdgeRight=10
TitleBorderLeft=8
TitleBorderRight=8
TitleHeight={title_h - 12}
ButtonWidth=24
ButtonHeight=24
ButtonSpacing=6
ButtonMarginTop=0
ExplicitButtonSpacer=10
PaddingTop=0
PaddingBottom=0
PaddingRight=0
PaddingLeft=0
""")
    with open(os.path.join(root, "metadata.desktop"), "w", newline="\n") as f:
        f.write(f"[Desktop Entry]\nName=ConnectOS Glass {scheme.capitalize()}\nX-KDE-PluginInfo-Name={name}\n"
                "X-KDE-PluginInfo-Author=ConnectOS Project\nX-KDE-PluginInfo-License=CC-BY-SA-4.0\n"
                "X-KDE-PluginInfo-Version=1.0\nX-KDE-ServiceTypes=KWin/AuroraeTheme\n")


def kwin_modes(outdir):
    d = os.path.join(outdir, "kde", "kwin")
    os.makedirs(d, exist_ok=True)
    for m in MODES:
        md = T["modes"][m]
        on = "true" if md["kwin_blur_strength"] > 0 else "false"
        with open(os.path.join(d, f"connectos-glass-{m}.kwinrc"), "w", newline="\n") as f:
            f.write(f"[Plugins]\nblurEnabled={on}\n\n"
                    f"[Effect-blur]\nBlurStrength={max(1, md['kwin_blur_strength'])}\n"
                    f"NoiseStrength={md['kwin_noise_strength']}\n")


# ------------------------------------------------------------------ GNOME Shell CSS
def gnome_css(outdir):
    d = os.path.join(outdir, "gnome", "connectos-glass@connectos.org")
    os.makedirs(d, exist_ok=True)
    R, a, mo = T["radius"], T["accent"], T["motion"]
    for scheme in ("light", "dark"):
        p = T["palette"][scheme]
        css = [f"/* ConnectOS Glass for GNOME Shell — {scheme}. Generated from tokens.json. */\n"]
        for m in MODES:
            md = T["modes"][m]
            op = effective_opacity(scheme, m)
            bop = md["border_opacity"][scheme]
            sh = T["shadow"]["popup"]
            surf = rgba(p["glass_tint"], op)
            border = rgba(p["border"], bop)
            hi = rgba("#FFFFFF", md["highlight_opacity"] * (1 if scheme == "light" else 0.35))
            shadow = f"0 {sh['y']}px {sh['blur']}px 0 {rgba('#000000', sh['opacity'][scheme])}"
            sel = f".connectos-glass-{m}"
            css.append(f"""
/* ---- {md['label']} ---- */
{sel} #panel,
{sel} #panel.unlock-screen, {sel} #panel.login-screen {{
  background-color: {rgba(p['glass_tint'], op * 0.85)};
  border-radius: 0 0 {R['small']}px {R['small']}px;
  box-shadow: inset 0 -1px 0 0 {border};
  transition-duration: {mo['normal_ms']}ms;
}}
{sel} #panel .panel-button {{ color: {p['text']}; border-radius: {R['pill']}px; }}
{sel} #panel .panel-button:hover {{ background-color: {rgba(p['text'], 0.10)}; }}
{sel} #panel .panel-button:active, {sel} #panel .panel-button:checked {{ background-color: {rgba(p['text'], 0.16)}; }}

{sel} .popup-menu-content,
{sel} .quick-settings,
{sel} .datemenu-popover,
{sel} .notification-banner,
{sel} .switcher-popup,
{sel} .osd-window,
{sel} .modal-dialog {{
  background-color: {surf};
  color: {p['text']};
  border: 1px solid {border};
  border-radius: {R['popup']}px;
  box-shadow: inset 0 1px 0 0 {hi}, {shadow};
}}
{sel} .quick-toggle {{ border-radius: {R['pill']}px; background-color: {rgba(p['text'], 0.08)}; color: {p['text']}; }}
{sel} .quick-toggle:hover {{ background-color: {rgba(p['text'], 0.14)}; }}
{sel} .quick-toggle:checked {{ background-color: {a['default']}; color: #FFFFFF; }}
{sel} .quick-toggle:checked:hover {{ background-color: {mix('#FFFFFF', a['default'], 0.12)}; }}
/* the clock draws its own highlight inside its button */
{sel} #panel .panel-button.clock-display:hover, {sel} #panel .panel-button.clock-display:active,
{sel} #panel .panel-button.clock-display:checked {{ background-color: transparent; }}
/* the calendar and message list sit on the menu's own glass */
{sel} .message-list, {sel} .calendar {{ background-color: transparent; border: none; box-shadow: none; color: {p['text']}; }}
{sel} .calendar .calendar-day, {sel} .calendar .calendar-day-heading {{ background-color: transparent; }}
{sel} .calendar .calendar-day:hover, {sel} .calendar .calendar-day:focus {{ background-color: {rgba(p['text'], 0.10)}; }}
{sel} .calendar .calendar-day:selected {{ background-color: {rgba(p['text'], 0.16)}; }}
{sel} .calendar .calendar-today, {sel} .calendar .calendar-today:selected {{ background-color: {a['default']}; color: #FFFFFF; }}
/* a toggle with a menu is one pill made of two halves */
{sel} .quick-toggle-has-menu .quick-toggle:ltr {{ border-radius: {R['pill']}px 0 0 {R['pill']}px; }}
{sel} .quick-toggle-has-menu .quick-toggle:rtl {{ border-radius: 0 {R['pill']}px {R['pill']}px 0; }}
{sel} .quick-toggle-has-menu .quick-toggle:last-child {{ border-radius: {R['pill']}px; }}
{sel} .quick-toggle-has-menu .quick-toggle-menu-button {{ background-color: {rgba(p['text'], 0.08)}; color: {p['text']}; }}
{sel} .quick-toggle-has-menu .quick-toggle-menu-button:ltr {{ border-radius: 0 {R['pill']}px {R['pill']}px 0; }}
{sel} .quick-toggle-has-menu .quick-toggle-menu-button:rtl {{ border-radius: {R['pill']}px 0 0 {R['pill']}px; }}
{sel} .quick-toggle-has-menu .quick-toggle-menu-button:hover {{ background-color: {rgba(p['text'], 0.14)}; }}
{sel} .quick-toggle-has-menu .quick-toggle-menu-button:checked {{ background-color: {a['default']}; color: #FFFFFF; }}
{sel} .quick-toggle-has-menu .quick-toggle-menu-button:checked:hover {{ background-color: {mix('#FFFFFF', a['default'], 0.12)}; }}
{sel} .message {{ background-color: {rgba(p['glass_tint'], min(1, op + 0.08))}; border-radius: {R['card']}px; color: {p['text']}; }}
{sel} .search-entry {{ background-color: {rgba(p['glass_tint'], op)}; border: 1px solid {border};
  border-radius: {R['pill']}px; color: {p['text']}; box-shadow: inset 0 1px 0 0 {hi}; }}
{sel} .search-entry:focus {{ border-color: {a['default']}; }}
{sel} .app-well-app .overview-icon, {sel} .grid-search-result .overview-icon {{ border-radius: {R['card']}px; }}
{sel} .app-well-app:hover .overview-icon {{ background-color: {rgba(p['glass_tint'], op * 0.6)}; }}
{sel} .workspace-background {{ border-radius: {R['window'] + 4}px; box-shadow: {shadow}; }}

{sel} .connectos-dock {{
  background-color: {surf};
  border: 1px solid {border};
  border-radius: {R['panel'] + 4}px;
  padding: 6px;
  box-shadow: inset 0 1px 0 0 {hi}, {shadow};
}}
{sel} .connectos-dock .dash-item-container .app-well-app,
{sel} .connectos-dock .show-apps {{ padding: 4px; border-radius: {R['card']}px; }}
{sel} .connectos-dock .app-well-app:hover .overview-icon {{ background-color: {rgba(p['text'], 0.10)}; }}
{sel} .connectos-dock .app-running-dot {{ background-color: {a['default']}; width: 5px; height: 5px; }}
""")
        css.append(f"""
/* shared */
.connectos-glass .slider {{ -barlevel-active-background-color: {a['default']}; }}
.connectos-glass .toggle-switch:checked {{ background-color: {a['default']}; }}
.connectos-glass StEntry:focus, .connectos-glass .button:focus {{ box-shadow: inset 0 0 0 2px {rgba(a['default'], 0.8)}; }}
""")
        with open(os.path.join(d, f"stylesheet-{scheme}.css"), "w", newline="\n") as f:
            f.write("".join(css))
    with open(os.path.join(d, "stylesheet.css"), "w", newline="\n") as f:
        f.write("@import url('stylesheet-dark.css');\n")


def modes_table(outdir):
    d = os.path.join(outdir, "shared")
    os.makedirs(d, exist_ok=True)
    tbl = {m: {"label": T["modes"][m]["label"], "description": T["modes"][m]["description"],
               "plasma_theme": f"ConnectOS-Glass-{MODE_DIR[m]}",
               "kwin_blur_strength": T["modes"][m]["kwin_blur_strength"],
               "kwin_noise_strength": T["modes"][m]["kwin_noise_strength"],
               "gnome_blur_radius": T["modes"][m]["blur_radius_px"],
               "effective_opacity": {s: effective_opacity(s, m) for s in ("light", "dark")}}
           for m in MODES}
    tbl["_default"] = T["default_mode"]
    with open(os.path.join(d, "glass-modes.json"), "w", newline="\n") as f:
        json.dump(tbl, f, indent=2)


def main():
    out = sys.argv[1]
    raw = check_contrast()
    if raw:
        print("contrast: raw token opacities fail the target in these cases; "
              "effective opacities are raised automatically:")
        for r in raw:
            print("  " + r)
    for s in ("light", "dark"):
        for m in MODES:
            print(f"opacity {s:5s} {m:8s} token={T['modes'][m]['surface_opacity'][s]:.2f} "
                  f"effective={effective_opacity(s, m):.2f}")
    for m in MODES:
        plasma_theme(out, m)
    for s in ("light", "dark"):
        kde_colors(out, s)
    for scheme in ("light", "dark"):
        aurorae(out, scheme)
    kwin_modes(out)
    gnome_css(out)
    modes_table(out)
    # final guarantee: effective opacities meet the target
    need = T["contrast"]["min_text_ratio"]
    for s in ("light", "dark"):
        p = T["palette"][s]
        for m in MODES:
            op = effective_opacity(s, m)
            worst = min(contrast(p["text"], mix(p["glass_tint"], bd, op)) for bd in ("#FFFFFF", "#000000", "#808080"))
            if worst < need:
                sys.exit(f"contrast FAILED for {s}/{m}: {worst:.2f} < {need}")
    print(f"glass: generated themes in {out}")


if __name__ == "__main__":
    main()

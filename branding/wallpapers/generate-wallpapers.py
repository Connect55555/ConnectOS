#!/usr/bin/env python3
"""Generate the ConnectOS wallpapers as SVG (rendered to PNG by build-branding.sh).

"Aurora" — soft, layered light ribbons behind frosted glass panes. Deterministic
(seeded), so every build produces the same artwork. Original, CC BY-SA 4.0.

  generate-wallpapers.py OUTDIR
writes aurora-day.svg, aurora-night.svg, aurora-dusk.svg
"""
import math
import os
import random
import sys

W, H = 3840, 2160

VARIANTS = {
    "aurora-day": {
        "bg": ("#EAF2FF", "#D6E6FF", "#F4FBFF"),
        "ribbons": ["#4F7BFF", "#38D6C4", "#9B7BFF", "#7FB6FF"],
        "ribbon_op": 0.55, "pane": "#FFFFFF", "pane_op": 0.22, "seed": 7,
    },
    "aurora-night": {
        "bg": ("#070B16", "#0D1428", "#0A1020"),
        "ribbons": ["#3D8BFF", "#38D6C4", "#6E4BFF", "#1F5BD8"],
        "ribbon_op": 0.70, "pane": "#FFFFFF", "pane_op": 0.06, "seed": 11,
    },
    "aurora-dusk": {
        "bg": ("#1A1033", "#2B1A4A", "#3A1F45"),
        "ribbons": ["#FF7A9C", "#9B7BFF", "#3D8BFF", "#FFB547"],
        "ribbon_op": 0.60, "pane": "#FFFFFF", "pane_op": 0.08, "seed": 23,
    },
}


def ribbon(rng, color, op, idx):
    """A wide flowing band made of a closed bezier shape."""
    y0 = H * (0.25 + 0.5 * rng.random())
    amp = H * (0.12 + 0.18 * rng.random())
    thick = H * (0.10 + 0.16 * rng.random())
    ph = rng.random() * math.tau
    pts_top, pts_bot = [], []
    n = 6
    for i in range(n + 1):
        x = -W * 0.35 + i * (W * 1.7 / n)
        y = y0 + amp * math.sin(ph + i * 0.9)
        t = thick * (0.6 + 0.4 * math.sin(ph * 1.7 + i * 1.3))
        pts_top.append((x, y - t / 2))
        pts_bot.append((x, y + t / 2))

    def smooth(pts):
        d = f"{pts[0][0]:.0f},{pts[0][1]:.0f}"
        for a, b in zip(pts, pts[1:]):
            mx = (a[0] + b[0]) / 2
            d += f" C{mx:.0f},{a[1]:.0f} {mx:.0f},{b[1]:.0f} {b[0]:.0f},{b[1]:.0f}"
        return d
    top = smooth(pts_top)
    bot = smooth(list(reversed(pts_bot)))
    return (f'<path d="M{top} L{bot} Z" fill="url(#rg{idx})" opacity="{op:.2f}" '
            f'filter="url(#blur{idx % 2})"/>')


def pane(rng, color, op):
    w = W * (0.18 + 0.16 * rng.random())
    h = H * (0.22 + 0.25 * rng.random())
    x = W * rng.random() - w / 3
    y = H * rng.random() - h / 3
    r = 90
    return (f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{r}" '
            f'fill="{color}" fill-opacity="{op:.2f}" stroke="#FFFFFF" stroke-opacity="{min(1, op*2.2):.2f}" '
            f'stroke-width="3"/>')


def make(name, v):
    rng = random.Random(v["seed"])
    b0, b1, b2 = v["bg"]
    defs = [f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{b0}"/>'
            f'<stop offset="0.55" stop-color="{b1}"/><stop offset="1" stop-color="{b2}"/></linearGradient>',
            '<filter id="blur0" filterUnits="userSpaceOnUse" x="-800" y="-800" width="5440" height="3760">'
            '<feGaussianBlur stdDeviation="90"/></filter>',
            '<filter id="blur1" filterUnits="userSpaceOnUse" x="-800" y="-800" width="5440" height="3760">'
            '<feGaussianBlur stdDeviation="55"/></filter>',
            '<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3"/>'
            '<feColorMatrix values="0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0.035 0"/></filter>']
    shapes = []
    cols = v["ribbons"]
    for i, c in enumerate(cols):
        c2 = cols[(i + 1) % len(cols)]
        defs.append(f'<linearGradient id="rg{i}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c}"/>'
                    f'<stop offset="1" stop-color="{c2}"/></linearGradient>')
        shapes.append(ribbon(rng, c, v["ribbon_op"], i))
    panes = [pane(rng, v["pane"], v["pane_op"]) for _ in range(3)]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs>{"".join(defs)}</defs>'
            f'<rect width="{W}" height="{H}" fill="url(#bg)"/>'
            + "".join(shapes) + "".join(panes)
            + f'<rect width="{W}" height="{H}" filter="url(#grain)"/></svg>\n')


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, v in VARIANTS.items():
        with open(os.path.join(out, name + ".svg"), "w", newline="\n") as f:
            f.write(make(name, v))
        print(f"wallpaper: {name}.svg")


if __name__ == "__main__":
    main()

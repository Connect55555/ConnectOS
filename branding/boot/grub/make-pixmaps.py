#!/usr/bin/env python3
"""Write the GRUB theme's 9-slice glass pixmaps as SVG (rendered by build-branding.sh).
menu_* = frosted pane behind the menu, select_* = highlighted entry,
terminal_box_* = console frame.   usage: make-pixmaps.py OUTDIR"""
import os
import sys

PARTS = {  # name: (x, y, w, h) in a 3x3 grid of 12px cells on a 36px canvas
    "nw": (0, 0), "n": (1, 0), "ne": (2, 0), "w": (0, 1), "c": (1, 1),
    "e": (2, 1), "sw": (0, 2), "s": (1, 2), "se": (2, 2)}
STYLES = {
    "menu": ("#FFFFFF", 0.10, "#FFFFFF", 0.22),
    "select": ("#3D8BFF", 0.85, "#9CC4FF", 0.55),
    "terminal_box": ("#0A1020", 0.85, "#FFFFFF", 0.15),
}


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    cell = 12
    for style, (fill, fop, stroke, sop) in STYLES.items():
        for part, (cx, cy) in PARTS.items():
            # draw the full rounded rect, then crop one cell with viewBox
            vb = f"{cx*cell} {cy*cell} {cell} {cell}"
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{cell}" height="{cell}" viewBox="{vb}">'
                   f'<rect x="0.5" y="0.5" width="35" height="35" rx="11" fill="{fill}" fill-opacity="{fop}" '
                   f'stroke="{stroke}" stroke-opacity="{sop}"/></svg>')
            with open(os.path.join(out, f"{style}_{part}.svg"), "w", newline="\n") as f:
                f.write(svg)


if __name__ == "__main__":
    main()

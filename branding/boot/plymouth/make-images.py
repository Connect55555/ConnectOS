#!/usr/bin/env python3
"""SVG sources for the Plymouth splash images (rendered by build-branding.sh)."""
import os
import sys

IMAGES = {
    "progress-track": '<svg xmlns="http://www.w3.org/2000/svg" width="220" height="6">'
                      '<rect width="220" height="6" rx="3" fill="#FFFFFF" fill-opacity="0.16"/></svg>',
    "progress-fill": '<svg xmlns="http://www.w3.org/2000/svg" width="220" height="6"><defs>'
                     '<linearGradient id="g"><stop offset="0" stop-color="#4F7BFF"/>'
                     '<stop offset="1" stop-color="#38D6C4"/></linearGradient></defs>'
                     '<rect width="220" height="6" rx="3" fill="url(#g)"/></svg>',
    "prompt-card": '<svg xmlns="http://www.w3.org/2000/svg" width="360" height="90">'
                   '<rect x="0.5" y="0.5" width="359" height="89" rx="18" fill="#161B24" fill-opacity="0.78" '
                   'stroke="#FFFFFF" stroke-opacity="0.16"/></svg>',
    "bullet": '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
              '<circle cx="5" cy="5" r="4" fill="#EEF2F8"/></svg>',
}


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for n, svg in IMAGES.items():
        with open(os.path.join(out, n + ".svg"), "w", newline="\n") as f:
            f.write(svg + "\n")


if __name__ == "__main__":
    main()

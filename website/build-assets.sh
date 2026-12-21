#!/bin/bash
# Copy the ConnectOS logo from branding/ into the website and render the
# PNG icons and social preview image. Run after changing the logo.
# Needs rsvg-convert (librsvg2-bin), installed by scripts/setup-host.sh.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
a="$here/assets"
cp "$here/../branding/logo/connectos-logo.svg" "$a/connectos-logo.svg"
cp "$here/../branding/logo/connectos-logo.svg" "$a/favicon.svg"
rsvg-convert -w 32  -h 32  "$a/connectos-logo.svg" -o "$a/favicon-32.png"
rsvg-convert -w 180 -h 180 "$a/connectos-logo.svg" -o "$a/apple-touch-icon.png"
(cd "$a" && rsvg-convert -w 1200 -h 630 og-image.svg -o og-image.png)
ls -l "$a"

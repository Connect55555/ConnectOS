#!/bin/bash
# Render every ConnectOS branding asset from its sources into an install tree.
#
#   branding/build-branding.sh OUTROOT
#
# OUTROOT receives a /usr-style tree that edition builds copy into the root
# file system (OUTROOT/usr/share/...). Runs on the build host (needs python3,
# rsvg-convert, sox, grub-mkfont and the Inter font - see scripts/setup-host.sh).
set -o errexit -o nounset -o pipefail
B="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
PROJECT="$(dirname "$B")"
OUT="${1:?usage: build-branding.sh OUTROOT}"
S="$OUT/usr/share"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
VERSION="${CONNECTOS_VERSION:-0.1.0}"
HOME_URL="${CONNECTOS_HOME_URL:-}"

for t in python3 rsvg-convert sox grub-mkfont; do
  command -v "$t" >/dev/null || { echo "build-branding: missing $t" >&2; exit 1; }
done
INTER_DIR="$(dirname "$(fc-match -f '%{file}' 'Inter:style=Regular')")"
[ -f "$INTER_DIR/Inter-Regular.otf" ] || [ -f "$INTER_DIR/Inter-Regular.ttf" ] \
  || { echo "build-branding: Inter font not found (apt install fonts-inter)" >&2; exit 1; }

png() { rsvg-convert "$@"; }

echo "==> logo and icons"
for sz in 16 22 24 32 48 64 128 256 512; do
  d="$S/icons/hicolor/${sz}x${sz}/apps"; mkdir -p "$d"
  png -w "$sz" -h "$sz" "$B/logo/connectos-logo.svg" -o "$d/connectos-logo.png"
done
install -Dm644 "$B/logo/connectos-logo.svg" "$S/icons/hicolor/scalable/apps/connectos-logo.svg"
install -Dm644 "$B/logo/connectos-logo-symbolic.svg" "$S/icons/hicolor/symbolic/apps/connectos-logo-symbolic.svg"
install -Dm644 "$B/logo/connectos-logo.svg" "$S/pixmaps/connectos-logo.svg"

echo "==> wallpapers"
python3 -I "$B/wallpapers/generate-wallpapers.py" "$TMP/wp" >/dev/null
mkdir -p "$S/backgrounds/connectos"
for n in aurora-day aurora-night aurora-dusk; do
  png -w 3840 -h 2160 "$TMP/wp/$n.svg" -o "$S/backgrounds/connectos/$n.png"
done
# KDE wallpaper package (light/dark aware)
K="$S/wallpapers/ConnectOS-Aurora"
mkdir -p "$K/contents/images" "$K/contents/images_dark"
cp "$S/backgrounds/connectos/aurora-day.png" "$K/contents/images/3840x2160.png"
cp "$S/backgrounds/connectos/aurora-night.png" "$K/contents/images_dark/3840x2160.png"
cat > "$K/metadata.json" << 'EOF'
{"KPlugin": {"Id": "ConnectOS-Aurora", "Name": "Aurora", "License": "CC-BY-SA-4.0",
 "Authors": [{"Name": "ConnectOS Project"}]}}
EOF
# GNOME background list
mkdir -p "$S/gnome-background-properties"
cat > "$S/gnome-background-properties/connectos.xml" << 'EOF'
<?xml version="1.0"?>
<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">
<wallpapers>
  <wallpaper deleted="false">
    <name>ConnectOS Aurora</name>
    <filename>/usr/share/backgrounds/connectos/aurora-day.png</filename>
    <filename-dark>/usr/share/backgrounds/connectos/aurora-night.png</filename-dark>
    <options>zoom</options>
  </wallpaper>
  <wallpaper deleted="false">
    <name>ConnectOS Dusk</name>
    <filename>/usr/share/backgrounds/connectos/aurora-dusk.png</filename>
    <options>zoom</options>
  </wallpaper>
</wallpapers>
EOF

echo "==> Glass themes"
python3 -I "$B/glass/generate.py" "$TMP/glass" | tail -n 1
mkdir -p "$S/plasma/desktoptheme" "$S/color-schemes" "$S/aurorae/themes" "$S/connectos/kwin"
cp -r "$TMP/glass/kde/plasma/desktoptheme/." "$S/plasma/desktoptheme/"
cp "$TMP/glass/kde/color-schemes/"*.colors "$S/color-schemes/"
cp -r "$TMP/glass/kde/aurorae/themes/." "$S/aurorae/themes/"
cp "$TMP/glass/kde/kwin/"*.kwinrc "$S/connectos/kwin/"
install -Dm644 "$TMP/glass/shared/glass-modes.json" "$S/connectos/glass-modes.json"
install -Dm644 "$B/glass/tokens.json" "$S/connectos/glass-tokens.json"
EXT="$S/gnome-shell/extensions/connectos-glass@connectos.org"
mkdir -p "$EXT"
cp -r "$PROJECT/config/gnome/extensions/connectos-glass@connectos.org/." "$EXT/"
cp "$TMP/glass/gnome/connectos-glass@connectos.org/"*.css "$EXT/"

echo "==> sounds"
bash "$B/sounds/generate-sounds.sh" "$S/sounds" >/dev/null

echo "==> boot splash (GRUB + Plymouth)"
G="$S/grub/themes/connectos"
mkdir -p "$G"
cp "$B/boot/grub/theme.txt" "$G/"
png -w 1920 -h 1080 "$TMP/wp/aurora-night.svg" -o "$G/background.png"
png -w 96 -h 96 "$B/logo/connectos-logo.svg" -o "$G/logo.png"
python3 -I "$B/boot/grub/make-pixmaps.py" "$TMP/gpx"
for f in "$TMP/gpx/"*.svg; do png "$f" -o "$G/$(basename "${f%.svg}").png"; done
for spec in "Regular:14" "Regular:16" "Regular:18" "SemiBold:18" "SemiBold:24"; do
  style="${spec%%:*}"; size="${spec##*:}"
  font=""
  for ext in otf ttf; do [ -f "$INTER_DIR/Inter-$style.$ext" ] && { font="$INTER_DIR/Inter-$style.$ext"; break; }; done
  [ -n "$font" ] || { echo "build-branding: Inter $style not found in $INTER_DIR" >&2; exit 1; }
  # grub-mkfont warns about OpenType feature tables GRUB does not use; keep
  # that noise in a log but still fail loudly on a real error.
  # Named here, or GRUB would know both weights as "Inter Regular".
  grub-mkfont -s "$size" -n "Inter$([ "$style" = Regular ] || echo " $style")" -o "$G/inter-$(echo "$style" | tr 'A-Z' 'a-z')-$size.pf2" "$font" \
    2>"$TMP/mkfont.log" || { cat "$TMP/mkfont.log" >&2; exit 1; }
done
P="$S/plymouth/themes/connectos"
mkdir -p "$P"
cp "$B/boot/plymouth/connectos/"* "$P/"
png -w 1920 -h 1080 "$TMP/wp/aurora-night.svg" -o "$P/background.png"
png -w 128 -h 128 "$B/logo/connectos-logo.svg" -o "$P/logo.png"
python3 -I "$B/boot/plymouth/make-images.py" "$TMP/ply"
for f in "$TMP/ply/"*.svg; do png "$f" -o "$P/$(basename "${f%.svg}").png"; done

echo "==> login screen (SDDM)"
L="$S/sddm/themes/connectos"
mkdir -p "$L"
cp "$B/login/sddm/connectos/"* "$L/"
cp "$S/backgrounds/connectos/aurora-night.png" "$L/background.png"
png -w 144 -h 144 "$B/logo/connectos-logo.svg" -o "$L/logo.png"

echo "==> KDE look-and-feel + splash"
LF="$S/plasma/look-and-feel/org.connectos.glass.desktop"
mkdir -p "$S/plasma/look-and-feel"
cp -r "$PROJECT/config/kde/look-and-feel/." "$S/plasma/look-and-feel/"
# The light one has the same panel layout.
cp -r "$LF/contents/layouts" "$S/plasma/look-and-feel/org.connectos.glass.light.desktop/contents/"
mkdir -p "$LF/contents/splash/images"
png -w 1920 -h 1080 "$TMP/wp/aurora-night.svg" -o "$LF/contents/splash/images/background.png"
png -w 256 -h 256 "$B/logo/connectos-logo.svg" -o "$LF/contents/splash/images/logo.png"

echo "==> installer branding (Calamares)"
C="$S/calamares/branding/connectos"
mkdir -p "$C"
sed -e "s|@VERSION@|$VERSION|g" -e "s|@HOME_URL@|$HOME_URL|g" \
  "$B/installer/calamares/connectos/branding.desc" > "$C/branding.desc"
cp "$B/installer/calamares/connectos/"{show.qml,check.svg} "$C/"
png -w 256 -h 256 "$B/logo/connectos-logo.svg" -o "$C/logo.png"
png -w 960 -h 540 "$TMP/wp/aurora-night.svg" -o "$C/wallpaper.png"
png -w 960 -h 540 "$TMP/wp/aurora-day.svg" -o "$C/welcome.png"

echo "==> tools"
install -Dm755 "$PROJECT/config/common/tools/connectos-appearance" "$OUT/usr/bin/connectos-appearance"
install -Dm755 "$PROJECT/config/common/tools/connectos-accentd" "$OUT/usr/bin/connectos-accentd"

echo "branding: done -> $OUT ($(du -sh "$OUT" | cut -f1))"

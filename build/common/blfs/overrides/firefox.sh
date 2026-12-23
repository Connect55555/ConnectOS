# ConnectOS Browser: Mozilla's Firefox ESR source, built without Mozilla's name
# and logo, which may not be put on a copy that ConnectOS builds and gives away.
# Differences from the book: ConnectOS branding instead of the official one, the
# program is called connectos-browser, and the Google key that belongs to the
# Linux From Scratch project is not used. Without a key of its own, the browser
# has no Google Safe Browsing downloads and no Google location service.
connectos_limit_jobs 3
APP=connectos-browser
ART=/connectos-build/branding/browser

# --- branding: start from the unbranded files, replace every name and picture
B=browser/branding/connectos
cp -r browser/branding/unofficial $B
sed -i -e 's/^MOZ_APP_DISPLAYNAME=.*/MOZ_APP_DISPLAYNAME="ConnectOS Browser"/' \
       -e 's/^MOZ_MACBUNDLE_ID=.*/MOZ_MACBUNDLE_ID=connectos-browser/' $B/configure.sh
sed -i -e 's/Nightly/ConnectOS Browser/' \
       -e 's/^-brand-product-name = .*/-brand-product-name = ConnectOS Browser/' \
       -e 's/^-vendor-short-name = .*/-vendor-short-name = ConnectOS/' $B/locales/en-US/brand.ftl
sed -i -e 's/Nightly/ConnectOS Browser/' $B/locales/en-US/brand.properties
sed -i -e 's|https://nightly.mozilla.org|https://github.com/Connect55555/ConnectOS|' $B/pref/firefox-branding.js
if grep -rnE 'Nightly|nightly\.mozilla' $B/configure.sh $B/locales $B/pref; then
  echo "browser branding: a Mozilla name is left (above)" >&2; exit 1
fi
for s in 16 22 24 32 48 64 128 256; do
  rsvg-convert -w $s -h $s $ART/connectos-browser.svg -o $B/default$s.png
done
C=$B/content
cp $ART/connectos-browser.svg $C/about-logo.svg
cp $ART/wordmark.svg          $C/about-wordmark.svg
cp $ART/wordmark.svg          $C/firefox-wordmark.svg
rsvg-convert -w 192 -h 192 $ART/connectos-browser.svg -o $C/about-logo.png
rsvg-convert -w 384 -h 384 $ART/connectos-browser.svg -o $C/about-logo@2x.png
rsvg-convert -w 192 -h 192 $ART/connectos-browser.svg -o $C/about-logo-private.png
rsvg-convert -w 384 -h 384 $ART/connectos-browser.svg -o $C/about-logo-private@2x.png
rsvg-convert -w 300 -h 236 --keep-aspect-ratio $ART/connectos-browser.svg -o $C/about.png

cat > mozconfig << EOF
ac_add_options --prefix=/usr
ac_add_options --enable-application=browser
ac_add_options --with-app-name=$APP
ac_add_options --with-branding=$B
ac_add_options --with-distribution-id=org.connectos
ac_add_options --disable-necko-wifi
ac_add_options --with-system-av1
ac_add_options --with-system-icu
ac_add_options --with-system-libevent
ac_add_options --with-system-libvpx
ac_add_options --with-system-nspr
ac_add_options --with-system-nss
ac_add_options --with-system-webp
ac_add_options --with-system-jpeg
ac_add_options --with-system-png
ac_add_options --with-system-zlib
ac_add_options --enable-system-ffi
ac_add_options --enable-system-pixman
ac_add_options --disable-debug-symbols
ac_add_options --disable-crashreporter
ac_add_options --disable-updater
ac_add_options --disable-tests
ac_add_options --enable-rust-simd
ac_add_options --without-wasm-sandboxed-libraries
unset MOZ_TELEMETRY_REPORTING
mk_add_options MOZ_OBJDIR=@TOPSRCDIR@/browser-build-dir
mk_add_options MOZ_PARALLEL_BUILD=$CONNECTOS_NINJA_JOBS
MOZ_APP_REMOTINGNAME=$APP
EOF

mountpoint -q /dev/shm || mount -t tmpfs devshm /dev/shm
export MACH_BUILD_PYTHON_NATIVE_PACKAGE_SOURCE=none
export MOZBUILD_STATE_PATH=${PWD}/mozbuild
export CARGO_BUILD_JOBS=$CONNECTOS_NINJA_JOBS
./mach build
./mach install

# --- menu entry and icons
test -x /usr/lib/$APP/$APP
for s in 16 22 24 32 48 64 128 256; do
  install -vDm644 $B/default$s.png /usr/share/icons/hicolor/${s}x$s/apps/$APP.png
done
install -vDm644 $ART/connectos-browser.svg /usr/share/icons/hicolor/scalable/apps/$APP.svg
cat > /usr/share/applications/$APP.desktop << EOF
[Desktop Entry]
Type=Application
Name=ConnectOS Browser
GenericName=Web Browser
Comment=Browse the web (built from Mozilla's Firefox source)
Keywords=Internet;WWW;Browser;Web;Firefox;
Exec=$APP %u
Icon=$APP
Terminal=false
Categories=Network;WebBrowser;
MimeType=text/html;text/xml;application/xhtml+xml;x-scheme-handler/http;x-scheme-handler/https;
StartupNotify=true
StartupWMClass=$APP
Actions=new-window;new-private-window;

[Desktop Action new-window]
Name=New Window
Exec=$APP --new-window %u

[Desktop Action new-private-window]
Name=New Private Window
Exec=$APP --private-window %u
EOF
desktop-file-validate /usr/share/applications/$APP.desktop
install -vDm644 LICENSE /usr/share/licenses/$APP/LICENSE

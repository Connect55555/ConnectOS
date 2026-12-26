# As in the book, but stop when a part ConnectOS needs is missing: VLC's configure
# only warns when it cannot find Qt, and then builds a player without a window.
sed -i 's/gstvideopool.h/video.h/' modules/codec/gstreamer/gstvlcvideopool.h

# VLC 3 cannot show video in a Wayland window (configure calls that support
# "incomplete"), but with Qt 6 it opens one all the same: sound and no picture.
# So it asks Qt for X11 first, which every desktop here offers through Xwayland.
awk '/^int main *\(/ { inmain = 1 } { print }
     inmain && /^{/ { print "    if (getenv(\"DISPLAY\") != NULL)\n        setenv(\"QT_QPA_PLATFORM\", \"xcb;wayland\", 0);"; inmain = 0; n++ }
     END { exit n != 1 }' bin/vlc.c > bin/vlc.c.new
mv bin/vlc.c.new bin/vlc.c

BUILDCC=gcc ./configure --prefix=/usr
make
make docdir=/usr/share/doc/vlc-3.0.23 install

for p in gui/libqt codec/libavcodec demux/libavformat audio_output/libpulse; do
  test -f /usr/lib/vlc/plugins/${p}_plugin.so || { echo "vlc: ${p}_plugin.so was not built" >&2; exit 1; }
done
if ldd /usr/lib/vlc/plugins/gui/libqt_plugin.so | grep 'not found'; then exit 1; fi

gtk-update-icon-cache -qtf /usr/share/icons/hicolor
update-desktop-database -q

# As in the book, but stop when a part ConnectOS needs is missing: VLC's configure
# only warns when it cannot find Qt, and then builds a player without a window.
sed -i 's/gstvideopool.h/video.h/' modules/codec/gstreamer/gstvlcvideopool.h

BUILDCC=gcc ./configure --prefix=/usr
make
make docdir=/usr/share/doc/vlc-3.0.23 install

for p in gui/libqt codec/libavcodec demux/libavformat audio_output/libpulse; do
  test -f /usr/lib/vlc/plugins/${p}_plugin.so || { echo "vlc: ${p}_plugin.so was not built" >&2; exit 1; }
done
if ldd /usr/lib/vlc/plugins/gui/libqt_plugin.so | grep 'not found'; then exit 1; fi

gtk-update-icon-cache -qtf /usr/share/icons/hicolor
update-desktop-database -q

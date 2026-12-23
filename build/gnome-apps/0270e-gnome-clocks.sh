# ConnectOS extra (not in BLFS 13.1): GNOME Clocks.
# SHA256 as published by GNOME.
# TARBALL=gnome-clocks-50.0.tar.xz
# SOURCE=https://download.gnome.org/sources/gnome-clocks/50/gnome-clocks-50.0.tar.xz
# SHA256=bf167f7f44f4f2fb424d4716652c9ba1f29e16e49071e26a1bb833f8dce794c6 gnome-clocks-50.0.tar.xz

source /connectos-build/config/common/blfs/blfs-env.sh

mkdir build
cd    build
meson setup --prefix=/usr --buildtype=release  ..
ninja
ninja install

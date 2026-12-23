# ConnectOS extra (not in BLFS 13.1): GNOME Text Editor.
# SHA256 as published by GNOME.
# TARBALL=gnome-text-editor-50.1.tar.xz
# SOURCE=https://download.gnome.org/sources/gnome-text-editor/50/gnome-text-editor-50.1.tar.xz
# SHA256=f68036b09d378faa883bfe936e479c6ff37027c2ffed101daf912df70c51d0e6 gnome-text-editor-50.1.tar.xz

source /connectos-build/config/common/blfs/blfs-env.sh

mkdir build
cd    build
meson setup --prefix=/usr --buildtype=release  ..
ninja
ninja install

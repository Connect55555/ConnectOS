# ConnectOS extra (not in BLFS 13.1): libspelling, spell checking for GNOME Text Editor.
# SHA256 as published by GNOME.
# TARBALL=libspelling-0.4.11.tar.xz
# SOURCE=https://download.gnome.org/sources/libspelling/0.4/libspelling-0.4.11.tar.xz
# SHA256=52e53ec3fba0f604cfd0931e26af7f7241a0d4f0208dd5574f43b3589f6d28b2 libspelling-0.4.11.tar.xz

source /connectos-build/config/common/blfs/blfs-env.sh

mkdir build
cd    build
meson setup --prefix=/usr --buildtype=release -D docs=false -D sysprof=false ..
ninja
ninja install

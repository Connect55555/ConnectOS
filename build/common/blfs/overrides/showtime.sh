# As in the book, plus a fix for a player that often hung before it showed a video.
patch -Np1 -i /connectos-build/config/gnome/patches/showtime-volume-deadlock.patch

mkdir build
cd    build

meson setup --prefix=/usr       \
            --buildtype=release \
            ..
ninja

ninja install

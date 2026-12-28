# As in the book, plus a fix for a crash when a sound card has no profile yet.
patch -Np1 -d subprojects/gvc -i /connectos-build/config/gnome/patches/gvc-card-without-profile.patch

mkdir build
cd    build

meson setup --prefix=/usr --buildtype=release ..
ninja

ninja install

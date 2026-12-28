# As in the book, plus rounded corners for the blur behind the glass surfaces.
patch -Np1 -i /connectos-build/config/gnome/patches/gnome-shell-rounded-blur.patch
# And a fix for a crash when a sound card has no profile yet.
patch -Np1 -d subprojects/gvc -i /connectos-build/config/gnome/patches/gvc-card-without-profile.patch

sed -e '/(ICalProperty/s/ICalProperty/const &/' \
    -i src/calendar-server/gnome-shell-calendar-server.c

mkdir build
cd    build

meson setup --prefix=/usr       \
            --buildtype=release \
            -D tests=false      \
            ..
ninja

if connectos_run_tests; then
( set +e
meson configure -D tests=true &&
ninja test
) || connectos_warn "test step reported failures (see log)"
fi

ninja install

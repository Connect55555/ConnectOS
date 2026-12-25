# As in the book, without the documentation for programmers.
mkdir build
cd    build
meson setup ..            \
      --prefix=/usr       \
      --buildtype=release \
      -D docs=false       \
      -D release=true
ninja
ninja install

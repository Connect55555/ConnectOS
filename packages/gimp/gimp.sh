# As in the book, without the separate manual (it needs DocBook files from the
# network and is larger than GIMP itself). The first block of the book removes an
# older GIMP; there is none.
patch -Np1 -i build/macos/patches/0001-build-macos-Do-not-require-gexiv2-0.14-on-homebrew.patch
mkdir gimp-build
cd    gimp-build
meson setup ..            \
      --prefix=/usr       \
      --buildtype=release \
      -D headless-tests=disabled
ninja
ninja install

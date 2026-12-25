# As in the book, without moving documentation that is not built here.
mkdir gtkmm3-build
cd    gtkmm3-build
meson setup --prefix=/usr --buildtype=release ..
ninja
ninja install

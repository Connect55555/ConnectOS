# As in the book, without its optional patch: that paints the scroll bar light
# grey, whatever the colours of the desktop are.
mkdir build
cd    build

cmake -D CMAKE_INSTALL_PREFIX=$KF6_PREFIX \
      -D CMAKE_BUILD_TYPE=Release         \
      -D BUILD_TESTING=OFF                \
      -W no-author ..
make

make install

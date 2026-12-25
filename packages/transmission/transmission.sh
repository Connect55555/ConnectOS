# As in the book, with the GTK window only.
mkdir build
cd    build
cmake -D CMAKE_INSTALL_PREFIX=/usr \
      -D CMAKE_BUILD_TYPE=Release  \
      -D ENABLE_GTK=ON -D ENABLE_QT=OFF \
      -D CMAKE_INSTALL_DOCDIR=/usr/share/doc/transmission-4.1.3 \
      ..
make
make install

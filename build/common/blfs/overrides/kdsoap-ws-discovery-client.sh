# As in the book, without moving the documentation for programmers: it is only
# made with Doxygen, which ConnectOS does not have.
mkdir build
cd    build
cmake -D CMAKE_INSTALL_PREFIX=/usr    \
      -D CMAKE_BUILD_TYPE=Release     \
      -D CMAKE_SKIP_INSTALL_RPATH=ON  \
      -D QT_MAJOR_VERSION=6           \
      -W no-author ..
make
make install

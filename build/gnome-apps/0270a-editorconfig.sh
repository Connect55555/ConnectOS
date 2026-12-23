# ConnectOS extra (not in BLFS 13.1): EditorConfig, which GNOME Text Editor reads.
# SHA256 recorded by ConnectOS when the release was first fetched (2026-12-23).
# TARBALL=editorconfig-core-c-0.12.11.tar.gz
# SOURCE=https://github.com/editorconfig/editorconfig-core-c/archive/refs/tags/v0.12.11/editorconfig-core-c-0.12.11.tar.gz
# SHA256=9d8b420b56a969ea3cf784861c72d26fa0e158fa1494d732df2c8a1480d36a5c editorconfig-core-c-0.12.11.tar.gz

source /connectos-build/config/common/blfs/blfs-env.sh

cmake -B build -G Ninja -D CMAKE_INSTALL_PREFIX=/usr -D CMAKE_INSTALL_LIBDIR=lib \
      -D CMAKE_BUILD_TYPE=Release -D BUILD_DOCUMENTATION=OFF -D BUILD_STATICALLY_LINKED_EXE=OFF
ninja -C build
ninja -C build install

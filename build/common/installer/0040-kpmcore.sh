# ConnectOS installer (not in BLFS 13.1): KDE's partitioning library, which
# Calamares uses. SHA256 published by KDE next to the file.
# TARBALL=kpmcore-26.04.3.tar.xz
# SOURCE=https://download.kde.org/stable/release-service/26.04.3/src/kpmcore-26.04.3.tar.xz
# SHA256=08018d9465fccaf9f56ee8178f2aa3419d6bcfef667308bb558e387516216e6d kpmcore-26.04.3.tar.xz

source /connectos-build/config/common/blfs/blfs-env.sh

cmake -B build -G Ninja -D CMAKE_INSTALL_PREFIX=/usr -D CMAKE_BUILD_TYPE=Release \
      -D CMAKE_INSTALL_LIBEXECDIR=libexec -D KDE_INSTALL_USE_QT_SYS_PATHS=ON \
      -D CMAKE_SKIP_INSTALL_RPATH=ON -D BUILD_TESTING=OFF -D BUILD_QCH=OFF -W no-author
ninja -C build
ninja -C build install
/sbin/ldconfig

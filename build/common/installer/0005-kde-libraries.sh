# ConnectOS installer: the few KDE libraries that kpmcore and Calamares need. The
# KDE edition has them; the GNOME edition gets them here, and nothing else of KDE.
# Built as BLFS 13.1 does (sections extra-cmake-modules, polkit-qt, kf6-frameworks).
# TARBALL=
# SOURCE=https://download.kde.org/stable/frameworks/6.29/extra-cmake-modules-6.29.0.tar.xz
# MD5=b3795f9b843a58746ca5461713c088d8 extra-cmake-modules-6.29.0.tar.xz
# SOURCE=https://download.kde.org/stable/polkit-qt-1/polkit-qt-1-0.201.1.tar.xz
# MD5=0b255fb033de543c3010ebec33f4d233 polkit-qt-1-0.201.1.tar.xz
# SOURCE=https://download.kde.org/stable/frameworks/6.29/kcoreaddons-6.29.0.tar.xz
# MD5=9513021c1335227ec38b7cc7b92152f2 kcoreaddons-6.29.0.tar.xz
# SOURCE=https://download.kde.org/stable/frameworks/6.29/kwidgetsaddons-6.29.0.tar.xz
# MD5=ced1d43c0ca814defbca2a91ed700fcc kwidgetsaddons-6.29.0.tar.xz
# SOURCE=https://download.kde.org/stable/frameworks/6.29/ki18n-6.29.0.tar.xz
# MD5=e15d397fe3e5d6a17f16c04d0a013e04 ki18n-6.29.0.tar.xz
# SOURCE=https://download.qt.io/archive/qt/6.11/6.11.2/single/qt-everywhere-src-6.11.2.tar.xz
# MD5=669c1f3a41c37fdda389094882044d7a qt-everywhere-src-6.11.2.tar.xz

source /connectos-build/config/common/blfs/blfs-env.sh

W=/tmp/connectos-kde-libraries
rm -rf $W; mkdir -p $W
build() {   # build TARBALL TEST-FILE [CMAKE-OPTION...]
  local tarball="$1" have="$2" dir; shift 2
  [ ! -e "$have" ] || return 0
  dir="$W/${tarball%.tar.xz}"
  tar -xf "/sources/$tarball" -C $W
  # As the book does: without this, everything built with it goes to /usr/lib64.
  case $tarball in
    extra-cmake-modules*) sed -i '/"lib64"/s/64//' "$dir/kde-modules/KDEInstallDirsCommon.cmake" ;;
  esac
  cmake -S "$dir" -B "$dir/build" -G Ninja -D CMAKE_INSTALL_PREFIX=/usr -D CMAKE_BUILD_TYPE=Release \
    -D CMAKE_INSTALL_LIBEXECDIR=libexec -D KDE_INSTALL_USE_QT_SYS_PATHS=ON \
    -D CMAKE_SKIP_INSTALL_RPATH=ON -D BUILD_TESTING=OFF -W no-author "$@"
  ninja -C "$dir/build"
  ninja -C "$dir/build" install
  [ -e "$have" ]
}
C=/usr/lib/cmake
# Qt's translation tools, from the same release as the rest of Qt.
if [ ! -d $C/Qt6LinguistTools ]; then
  tar -xf /sources/qt-everywhere-src-6.11.2.tar.xz -C $W --wildcards '*/qttools/*'
  cmake -S $W/qt-everywhere-src-6.11.2/qttools -B $W/qttools -G Ninja -D CMAKE_BUILD_TYPE=Release \
    -D QT_BUILD_TESTS=OFF -D QT_BUILD_EXAMPLES=OFF -D CMAKE_SKIP_INSTALL_RPATH=ON -W no-author
  ninja -C $W/qttools
  ninja -C $W/qttools install
  [ -d $C/Qt6LinguistTools ]
fi
build extra-cmake-modules-6.29.0.tar.xz /usr/share/ECM/cmake/ECMConfig.cmake
build polkit-qt-1-0.201.1.tar.xz $C/PolkitQt6-1/PolkitQt6-1Config.cmake -D QT_MAJOR_VERSION=6
build kcoreaddons-6.29.0.tar.xz $C/KF6CoreAddons/KF6CoreAddonsConfig.cmake -D BUILD_PYTHON_BINDINGS=OFF
build kwidgetsaddons-6.29.0.tar.xz $C/KF6WidgetsAddons/KF6WidgetsAddonsConfig.cmake -D BUILD_PYTHON_BINDINGS=OFF
build ki18n-6.29.0.tar.xz $C/KF6I18n/KF6I18nConfig.cmake
/sbin/ldconfig
[ ! -e /usr/lib64 ]
rm -rf $W
# Qt's own tools are for programmers: not in the menu.
for app in assistant designer linguist qdbusviewer; do
  rm -f /usr/share/applications/$app*.desktop
done

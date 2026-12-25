# The book's loop, for KDE in /usr. Without kapidox, a tool that writes
# documentation for programmers.
connectos_limit_jobs 1
files=(
  attica-6.29.0.tar.xz karchive-6.29.0.tar.xz kcodecs-6.29.0.tar.xz kconfig-6.29.0.tar.xz
  kcoreaddons-6.29.0.tar.xz kdbusaddons-6.29.0.tar.xz kdnssd-6.29.0.tar.xz
  kguiaddons-6.29.0.tar.xz ki18n-6.29.0.tar.xz kidletime-6.29.0.tar.xz
  kimageformats-6.29.0.tar.xz kitemmodels-6.29.0.tar.xz kitemviews-6.29.0.tar.xz
  kplotting-6.29.0.tar.xz kwidgetsaddons-6.29.0.tar.xz kwindowsystem-6.29.0.tar.xz
  networkmanager-qt-6.29.0.tar.xz solid-6.29.0.tar.xz sonnet-6.29.0.tar.xz
  threadweaver-6.29.0.tar.xz kauth-6.29.0.tar.xz kcompletion-6.29.0.tar.xz kcrash-6.29.0.tar.xz
  kdoctools-6.29.0.tar.xz kpty-6.29.0.tar.xz kunitconversion-6.29.0.tar.xz
  kcolorscheme-6.29.0.tar.xz kconfigwidgets-6.29.0.tar.xz kservice-6.29.0.tar.xz
  kglobalaccel-6.29.0.tar.xz kpackage-6.29.0.tar.xz kdesu-6.29.0.tar.xz kiconthemes-6.29.0.tar.xz
  knotifications-6.29.0.tar.xz kjobwidgets-6.29.0.tar.xz ktextwidgets-6.29.0.tar.xz
  kxmlgui-6.29.0.tar.xz kbookmarks-6.29.0.tar.xz kwallet-6.29.0.tar.xz kded-6.29.0.tar.xz
  kio-6.29.0.tar.xz kdeclarative-6.29.0.tar.xz kirigami-6.29.0.tar.xz kcmutils-6.29.0.tar.xz
  syndication-6.29.0.tar.xz knewstuff-6.29.0.tar.xz frameworkintegration-6.29.0.tar.xz
  kparts-6.29.0.tar.xz syntax-highlighting-6.29.0.tar.xz ktexteditor-6.29.0.tar.xz
  modemmanager-qt-6.29.0.tar.xz kcontacts-6.29.0.tar.xz kpeople-6.29.0.tar.xz
  bluez-qt-6.29.0.tar.xz kfilemetadata-6.29.0.tar.xz baloo-6.29.0.tar.xz krunner-6.29.0.tar.xz
  prison-6.29.0.tar.xz qqc2-desktop-style-6.29.0.tar.xz kholidays-6.29.0.tar.xz
  purpose-6.29.0.tar.xz kcalendarcore-6.29.0.tar.xz kquickcharts-6.29.0.tar.xz
  knotifyconfig-6.29.0.tar.xz kdav-6.29.0.tar.xz kstatusnotifieritem-6.29.0.tar.xz
  ksvg-6.29.0.tar.xz ktexttemplate-6.29.0.tar.xz kuserfeedback-6.29.0.tar.xz kmime-6.29.0.tar.xz
)
# "kf6-frameworks" takes long: packages already installed by a stopped build are not built again.
done_dir=/sources/.connectos-kf6-frameworks
mkdir -p "$done_dir"
for f in "${files[@]}"; do
  pkg=${f%.tar.xz}
  if [ -e "$done_dir/$pkg" ]; then continue; fi
  echo "connectos: === $pkg"
  rm -rf "$pkg"
  tar -xf "/sources/$f"
  cmake -S "$pkg" -B "$pkg/build" -G Ninja        \
        -D CMAKE_INSTALL_PREFIX=/usr            \
        -D CMAKE_INSTALL_LIBEXECDIR=libexec     \
        -D KDE_INSTALL_USE_QT_SYS_PATHS=ON      \
        -D CMAKE_SKIP_INSTALL_RPATH=ON          \
        -D CMAKE_BUILD_TYPE=Release             \
        -D BUILD_TESTING=OFF                    \
        -D BUILD_QCH=OFF                        \
        -D BUILD_PYTHON_BINDINGS=OFF            \
        -W no-author 
  ninja -C "$pkg/build"
  ninja -C "$pkg/build" install
  /sbin/ldconfig
  rm -rf "$pkg"
  touch "$done_dir/$pkg"
done
rm -rf "$done_dir"

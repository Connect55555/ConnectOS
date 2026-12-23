# Qt in /usr, as the book describes for that choice. GNOME only needs what VLC's
# window uses; KDE needs everything but the parts the book removes.
rm -rf qtwebengine qt3d qtquick3dphysics qtopcua
parts=()
if [ -x /usr/bin/gnome-shell ]; then parts=(-submodules qtbase,qtsvg,qtdeclarative,qtwayland); fi

./configure -prefix /usr                              \
            -headerdir /usr/include/qt6               \
            -plugindir /usr/lib/qt6/plugins           \
            -archdatadir /usr/lib/qt6                 \
            -bindir /usr/lib/qt6/bin                  \
            -libexecdir /usr/lib/qt6/libexec          \
            -datadir /usr/share/qt6                   \
            -docdir /usr/share/doc/qt6                \
            -translationdir /usr/share/qt6/translations \
            -examplesdir /usr/share/doc/qt6/examples  \
            -sysconfdir /etc/xdg                      \
            -release -dbus-linked -openssl-linked -system-sqlite \
            -nomake examples -nomake tests -no-rpath -no-sbom -journald \
            "${parts[@]}"
ninja
ninja install

find /usr/lib -maxdepth 1 -name 'libQt6*.prl' -exec sed -i -e '/^QMAKE_PRL_BUILD_DIR/d' {} \;
ln -sfv /usr/lib/qt6/bin/qmake6 /usr/bin/qmake6     # VLC looks for this name
for t in moc uic rcc qmake lupdate lrelease; do
  for d in /usr/lib/qt6/bin /usr/lib/qt6/libexec; do
    if [ -x $d/$t ]; then ln -sfv $d/$t /usr/bin/$t-qt6; fi
  done
done

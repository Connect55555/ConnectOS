# Qt in /usr, as the book describes for that choice. GNOME only needs what VLC's
# window uses; KDE needs the parts that Plasma and its programs use.
# A stopped build goes on in its folder (RESUME): what is set up there stays as it is.
if [ ! -f build.ninja ]; then
rm -rf qtwebengine qt3d qtquick3dphysics qtopcua
parts=()
if [ -x /usr/bin/gnome-shell ]; then parts=(-submodules qtbase,qtsvg,qtdeclarative,qtwayland)
else parts=(-submodules "qtbase,qtsvg,qtdeclarative,qtwayland,qttools,qttranslations,qtshadertools,qtmultimedia,\
qtimageformats,qt5compat,qtsensors,qtspeech,qtvirtualkeyboard,qtpositioning,qtlocation,qtconnectivity,\
qtnetworkauth,qtwebsockets,qtwebchannel,qtserialport")
fi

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
fi
ninja
ninja install

find /usr/lib -maxdepth 1 -name 'libQt6*.prl' -exec sed -i -e '/^QMAKE_PRL_BUILD_DIR/d' {} \;
ln -sfv /usr/lib/qt6/bin/qmake6 /usr/bin/qmake6     # VLC looks for this name
for t in qdbus qtpaths; do
  if [ -x /usr/lib/qt6/bin/$t ]; then ln -sfv /usr/lib/qt6/bin/$t /usr/bin/${t}6; fi
done
for t in moc uic rcc qmake lupdate lrelease; do
  for d in /usr/lib/qt6/bin /usr/lib/qt6/libexec; do
    if [ -x $d/$t ]; then ln -sfv $d/$t /usr/bin/$t-qt6; fi
  done
done

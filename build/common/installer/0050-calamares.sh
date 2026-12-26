# ConnectOS installer (not in BLFS 13.1): Calamares, the disk installer.
# SHA256 recorded by ConnectOS when the release was first fetched (2026-12-26).
# Its settings are in config/common/installer, its look in branding/installer.
# TARBALL=calamares-3.4.3.tar.gz
# SOURCE=https://codeberg.org/Calamares/calamares/releases/download/v3.4.3/calamares-3.4.3.tar.gz
# SHA256=144cbbf6bdcebfb21685950db4f0777218519df095f62f4aa392f28348110d18 calamares-3.4.3.tar.gz

source /connectos-build/config/common/blfs/blfs-env.sh

# ConnectOS cannot start from an encrypted disk yet, so do not offer to make one.
f=src/modules/partition/gui/CreatePartitionDialog.cpp
sed -i 's/if ( FileSystemFactory::map()\[ FileSystem::Type::Luks2\? \]->supportCreate()/if ( false \&\& FileSystemFactory::map()[ FileSystem::Type::Luks ]->supportCreate()/' $f
[ "$(grep -c 'if ( false && FileSystemFactory' $f)" = 2 ]
# A swap file of 2 GiB instead of 512 MiB.
sed -i 's/desired_size = 512 \* 1024 \* 1024 .*/desired_size = 2048 * 1024 * 1024  # 2 GiB/' src/modules/fstab/main.py
grep -q 'desired_size = 2048' src/modules/fstab/main.py
# The names of the partitions in the window's text colour instead of black.
f=src/modules/partition/gui/PartitionLabelsView.cpp
sed -i 's/painter->setPen( Qt::black );/painter->setPen( palette().windowText().color() );/' $f
[ "$(grep -c 'palette().windowText()' $f)" = 2 ]
# Translate the list of steps too when another language is chosen.
f=src/libcalamaresui/ViewManager.cpp
sed -i 's/CALAMARES_RETRANSLATE_SLOT( &ViewManager::updateButtonLabels );/&\n    CALAMARES_RETRANSLATE( if ( rowCount() > 0 ) { emit dataChanged( index( 0 ), index( rowCount() - 1 ) ); } );/' $f
grep -q 'emit dataChanged( index( 0 )' $f
# The window belongs to our menu entry (name and icon in the dock). Outside of Plasma,
# which has the ConnectOS colours itself, use the dark ones when the desktop is dark:
# the installer runs as root and does not see that setting (start-installer tells it).
f=src/calamares/main.cpp
cat > connectos-main.txt << "EOF"
    a.setDesktopFileName( QStringLiteral( "org.connectos.Installer" ) );
    if ( qEnvironmentVariableIsSet( "CONNECTOS_INSTALLER_DARK" ) )
    {
        QPalette p;
        p.setColor( QPalette::Window, QColor( "#14181F" ) );
        p.setColor( QPalette::WindowText, QColor( "#EEF2F8" ) );
        p.setColor( QPalette::Base, QColor( "#1A1F28" ) );
        p.setColor( QPalette::AlternateBase, QColor( "#20262F" ) );
        p.setColor( QPalette::Text, QColor( "#EEF2F8" ) );
        p.setColor( QPalette::Button, QColor( "#252C37" ) );
        p.setColor( QPalette::ButtonText, QColor( "#EEF2F8" ) );
        p.setColor( QPalette::BrightText, QColor( "#FF5C6C" ) );
        p.setColor( QPalette::ToolTipBase, QColor( "#F2F5FA" ) );
        p.setColor( QPalette::ToolTipText, QColor( "#121722" ) );
        p.setColor( QPalette::PlaceholderText, QColor( "#A3ADBD" ) );
        p.setColor( QPalette::Highlight, QColor( "#3D8BFF" ) );
        p.setColor( QPalette::HighlightedText, QColor( "#FFFFFF" ) );
        p.setColor( QPalette::Link, QColor( "#3D8BFF" ) );
        for ( auto role : { QPalette::WindowText, QPalette::Text, QPalette::ButtonText } )
        {
            p.setColor( QPalette::Disabled, role, QColor( "#5F6878" ) );
        }
        a.setPalette( p );
        // Buttons to choose with: their outline is nearly black without this.
        a.setStyleSheet( QStringLiteral(
            "QRadioButton::indicator, QCheckBox::indicator { width: 14px; height: 14px; background: #1A1F28; border: 1px solid #A3ADBD; }"
            "QRadioButton::indicator { border-radius: 8px; }"
            "QCheckBox::indicator { border-radius: 4px; }"
            "QRadioButton::indicator:checked { width: 6px; height: 6px; background: #FFFFFF; border: 5px solid #3D8BFF; }"
            "QCheckBox::indicator:checked { background: #3D8BFF; border-color: #3D8BFF; image: url(/usr/share/calamares/branding/connectos/check.svg); }"
            "QRadioButton::indicator:disabled, QCheckBox::indicator:disabled { border-color: #5F6878; }" ) );
    }
EOF
sed -i -e '/KAboutData::setApplicationData( aboutData );/r connectos-main.txt' \
       -e '0,/^#include </s//#include <QPalette>\n#include </' $f
grep -q 'org.connectos.Installer' $f
grep -q '#include <QPalette>' $f
# Leave room for the title bar, so that the window is not hidden behind the dock.
f=src/calamares/CalamaresWindow.cpp
sed -i 's/return w->screen()->availableGeometry().size();/return w->screen()->availableGeometry().size() - QSize( 0, 40 );/' $f
grep -q 'size() - QSize( 0, 40 )' $f

skip="dracut dracutlukscfg dummycpp dummyprocess dummypython dummypythonqt finishedq fsresizer hostinfo
  initcpio initcpiocfg initramfs initramfscfg interactiveterminal keyboardq license localeq luksbootkeyfile
  luksopenswaphookcfg mkinitfs netinstall notesqml oemid openrcdmcryptcfg packagechooser packagechooserq
  packages plasmalnf plymouthcfg rawfs services-openrc summaryq tracking unpackfsc usersq welcomeq zfs zfshostid"
cmake -B build -G Ninja -D CMAKE_INSTALL_PREFIX=/usr -D CMAKE_BUILD_TYPE=Release \
      -D CMAKE_INSTALL_LIBDIR=lib -D WITH_QT6=ON -D WITH_PYBIND11=ON -D WITH_QML=ON \
      -D BUILD_TESTING=OFF -D BUILD_SCHEMA_TESTING=OFF -D BUILD_CRASH_REPORTING=OFF \
      -D SKIP_MODULES="$(echo $skip)" -W no-author
ninja -C build
ninja -C build install
/sbin/ldconfig
# Modules without their libraries are left out silently: insist on ours.
for m in welcome locale keyboard partition users summary finished mount unpackfs localecfg \
         fstab displaymanager grubcfg bootloader shellprocess umount; do
  [ -f "/usr/lib/calamares/modules/$m/module.desc" ] || { echo "Calamares module $m was not built" >&2; exit 1; }
done
# The menu entry belongs to the live system only (config/common/live-session.sh).
rm -f /usr/share/applications/calamares.desktop

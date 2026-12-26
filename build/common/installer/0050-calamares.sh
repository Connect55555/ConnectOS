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

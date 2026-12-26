# The book's loop, for KDE in /usr. Left out:
#   kwin-x11, kgamma, wacomtablet        for the X11 session; ConnectOS uses Wayland
#   drkonqi                              would send ConnectOS's crash reports to KDE
#   plasma-firewall, plasma-vault        windows for programs ConnectOS does not have
#   plasma-setup, plasma-welcome         first start; the disk installer will do this
#   oxygen, oxygen-sounds                a second style; Breeze and Ocean are used
connectos_limit_jobs 1
files=(
  kdecoration-6.7.4.tar.xz libkscreen-6.7.4.tar.xz libksysguard-6.7.4.tar.xz breeze-6.7.4.tar.xz
  breeze-gtk-6.7.4.tar.xz layer-shell-qt-6.7.4.tar.xz plasma-activities-6.7.4.tar.xz
  libplasma-6.7.4.tar.xz kscreenlocker-6.7.4.tar.xz kglobalacceld-6.7.4.tar.xz
  kwayland-6.7.4.tar.xz aurorae-6.7.4.tar.xz knighttime-6.7.4.tar.xz plasma-keyboard-6.7.4.tar.xz
  kwin-6.7.4.tar.xz plasma5support-6.7.4.tar.xz plasma-activities-stats-6.7.4.tar.xz
  kpipewire-6.7.4.tar.xz plasma-workspace-6.7.4.tar.xz plasma-disks-6.7.4.tar.xz
  bluedevil-6.7.4.tar.xz kde-gtk-config-6.7.4.tar.xz kmenuedit-6.7.4.tar.xz kscreen-6.7.4.tar.xz
  kwallet-pam-6.7.4.tar.xz kwrited-6.7.4.tar.xz milou-6.7.4.tar.xz plasma-nm-6.7.4.tar.xz
  plasma-pa-6.7.4.tar.xz plasma-workspace-wallpapers-6.7.4.tar.xz polkit-kde-agent-1-6.7.4.tar.xz
  powerdevil-6.7.4.tar.xz plasma-desktop-6.7.4.tar.xz ksshaskpass-6.7.4.tar.xz
  sddm-kcm-6.7.4.tar.xz kactivitymanagerd-6.7.4.tar.xz plasma-integration-6.7.4.tar.xz
  xdg-desktop-portal-kde-6.7.4.tar.xz kde-cli-tools-6.7.4.tar.xz systemsettings-6.7.4.tar.xz
  plasma-systemmonitor-6.7.4.tar.xz qqc2-breeze-style-6.7.4.tar.xz ksystemstats-6.7.4.tar.xz
  kdeplasma-addons-6.7.4.tar.xz ocean-sound-theme-6.7.4.tar.xz print-manager-6.7.4.tar.xz
  spectacle-6.7.4.tar.xz kinfocenter-6.7.4.tar.xz plasma-thunderbolt-6.7.4.tar.xz
)
# The layout (config/kde/look-and-feel) sets the menu and the pinned programs. On a
# few first starts Plasma lost these settings and fell back to KDE's own, which
# name programs ConnectOS does not have. So the fallback is the same as the layout.
connectos_widget_defaults() {
  python3 - "$1" << "EOF"
import pathlib, re, sys
favorites = ("org.kde.dolphin.desktop,connectos-browser.desktop,org.connectos.Software.desktop,"
             "vlc.desktop,org.kde.kate.desktop,org.kde.konsole.desktop,org.kde.gwenview.desktop,"
             "org.kde.okular.desktop,systemsettings.desktop")
launchers = ",".join("applications:" + d for d in (
    "org.kde.dolphin.desktop", "connectos-browser.desktop", "org.connectos.Software.desktop",
    "org.kde.konsole.desktop", "systemsettings.desktop"))
for applet, name, value in (("kickoff", "icon", "connectos-logo"),
                            ("kickoff", "favorites", favorites),
                            ("taskmanager", "launchers", launchers),
                            ("taskmanager", "iconSpacing", "2")):
    path = pathlib.Path(sys.argv[1], applet, "main.xml")
    text, n = re.subn(r'(<entry name="%s"(?:(?!</entry>).)*?<default>)[^<]*' % name,
                      lambda m: m[1] + value, path.read_text(), flags=re.S)
    if n != 1:
        sys.exit(f"{path}: entry {name} found {n} times")
    path.write_text(text)
EOF
  # Plasma rounds the menu's icon down to a standard size (22 in this panel), but
  # not the programs next to it, so the ConnectOS logo looked too small.
  sed -i 's/roundToIconSize: implicitHeight === implicitWidth/roundToIconSize: false/' "$1/kickoff/main.qml"
  grep -q 'roundToIconSize: false' "$1/kickoff/main.qml"
  # And it may use the panel's full height as they do, less a tenth on each side.
  sed -i -e 's/^    preferredRepresentation: compactRepresentation/&\n    Plasmoid.constraintHints: Plasmoid.CanFillArea/' \
    -e '/id: buttonIcon$/a\                Layout.topMargin: kickoff.vertical ? 0 : Math.round(compactRoot.height / 10)\n                Layout.bottomMargin: Layout.topMargin' \
    "$1/kickoff/main.qml"
  [ "$(grep -cE 'CanFillArea|Layout.bottomMargin: Layout.topMargin' "$1/kickoff/main.qml")" = 2 ]
}
# "plasma-build" takes long: packages already installed by a stopped build are not built again.
done_dir=/sources/.connectos-plasma-build
mkdir -p "$done_dir"
for f in "${files[@]}"; do
  pkg=${f%.tar.xz}
  if [ -e "$done_dir/$pkg" ]; then continue; fi
  echo "connectos: === $pkg"
  rm -rf "$pkg"
  tar -xf "/sources/$f"
  if [ "$pkg" = plasma-desktop-6.7.4 ]; then connectos_widget_defaults "$pkg/applets"; fi
  cmake -S "$pkg" -B "$pkg/build" -G Ninja        \
        -D CMAKE_INSTALL_PREFIX=/usr            \
        -D CMAKE_INSTALL_LIBEXECDIR=libexec     \
        -D KDE_INSTALL_USE_QT_SYS_PATHS=ON      \
        -D CMAKE_SKIP_INSTALL_RPATH=ON          \
        -D CMAKE_BUILD_TYPE=Release             \
        -D BUILD_TESTING=OFF                    \
        -D BUILD_QCH=OFF                        \
        -D BUILD_PYTHON_BINDINGS=OFF            \
        -W no-author \
        -D QT_MAJOR_VERSION=6                   \
        -D BUILD_QT5=OFF                        \
        -D BUILD_KCM_MOUSE_X11=OFF              \
        -D BUILD_KCM_TOUCHPAD_X11=OFF
  ninja -C "$pkg/build"
  ninja -C "$pkg/build" install
  /sbin/ldconfig
  rm -rf "$pkg"
  touch "$done_dir/$pkg"
done
rm -rf "$done_dir"

# Only the Wayland session is offered.
rm -f /usr/share/xsessions/plasma*.desktop
test -f /usr/share/wayland-sessions/plasma.desktop
test -f /usr/share/xdg-desktop-portal/portals/kde.portal

cat > /etc/pam.d/kde << "EOF"
# Begin /etc/pam.d/kde

auth     requisite      pam_nologin.so
auth     required       pam_env.so

auth     required       pam_succeed_if.so uid >= 1000 quiet
auth     include        system-auth

account  include        system-account
password include        system-password
session  include        system-session

# End /etc/pam.d/kde
EOF

cat > /etc/pam.d/kde-np << "EOF"
# Begin /etc/pam.d/kde-np

auth     requisite      pam_nologin.so
auth     required       pam_env.so

auth     required       pam_succeed_if.so uid >= 1000 quiet
auth     required       pam_permit.so

account  include        system-account
password include        system-password
session  include        system-session

# End /etc/pam.d/kde-np
EOF

cat > /etc/pam.d/kscreensaver << "EOF"
# Begin /etc/pam.d/kscreensaver

auth    include system-auth
account include system-account

# End /etc/pam.d/kscreensaver
EOF

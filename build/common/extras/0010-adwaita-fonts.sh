# ConnectOS extra (not in BLFS 13.1): Adwaita Sans and Adwaita Mono, the
# default interface and monospace fonts of GNOME 50. SIL Open Font License.
# SHA256 recorded by ConnectOS when the release was first fetched (2026-12-22).
# TARBALL=adwaita-fonts-50.0.tar.xz
# SOURCE=https://download.gnome.org/sources/adwaita-fonts/50/adwaita-fonts-50.0.tar.xz
# SHA256=4c927fbfeec1c503801ba510c2c94e0054c82c522cf7ba0d3be5d4d41fcf5c86 adwaita-fonts-50.0.tar.xz

source /connectos-build/config/common/blfs/blfs-env.sh

mkdir build &&
cd    build &&
meson setup --prefix=/usr --buildtype=release .. &&
ninja &&
ninja install

install -vDm644 ../LICENSE -t /usr/share/licenses/adwaita-fonts

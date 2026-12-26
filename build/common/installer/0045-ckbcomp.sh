# ConnectOS installer (not in BLFS 13.1): ckbcomp, one Perl script from Debian's
# console-setup. Calamares needs it to draw the chosen keyboard.
# SHA256 from Debian's signed source description (2026-12-26).
# TARBALL=console-setup_1.250.tar.xz
# SOURCE=https://deb.debian.org/debian/pool/main/c/console-setup/console-setup_1.250.tar.xz
# SHA256=fecf825efc2968edba6a39c76f95c3f133bb8b79b1f30b5ffc52eb109258ea7e console-setup_1.250.tar.xz

source /connectos-build/config/common/blfs/blfs-env.sh

install -Dm755 Keyboard/ckbcomp /usr/bin/ckbcomp
install -Dm644 man/ckbcomp.1 /usr/share/man/man1/ckbcomp.1
[ "$(ckbcomp -layout de | grep -c keycode)" -gt 100 ]

# Scanner access goes to the user at the screen (udev's uaccess tag), and the
# network scanner example has no address to put in, so both are left out.
getent group scanner >/dev/null || groupadd -g 70 scanner

PYTHON=python3 ./configure --prefix=/usr        \
                           --sysconfdir=/etc    \
                           --localstatedir=/var \
                           --with-lockdir=/run/lock \
                           --docdir=/usr/share/doc/sane-backends-1.4.0
make
make install
install -m 644 -v tools/udev/libsane.rules /etc/udev/rules.d/65-scanner.rules

# DEVIATION: only the client libraries and tools (the book's first set of
# commands). The LDAP server, its user and its unit are not part of a desktop.

patch -Np1 -i ../openldap-2.7.0-consolidated-1.patch &&
autoconf &&

./configure --prefix=/usr     \
            --sysconfdir=/etc \
            --disable-static  \
            --enable-dynamic  \
            --disable-debug   \
            --disable-slapd   &&

make depend &&
make

make install

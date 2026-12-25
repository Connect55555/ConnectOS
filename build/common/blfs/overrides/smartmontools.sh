# As in the book, without starting smartd: Plasma's disk page reads the disks itself.
./configure --prefix=/usr     \
            --sysconfdir=/etc \
            --docdir=/usr/share/doc/smartmontools-7.5
make
make install

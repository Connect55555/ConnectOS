# As in the book, plus the folder for its connections at every start.
./configure --prefix=/usr                   \
            --infodir=/usr/share/info       \
            --mandir=/usr/share/man         \
            --disable-pam                   \
            --enable-socket-dir=/run/screen \
            --with-pty-group=5              \
            --with-system_screenrc=/etc/screenrc
sed -i -e "s%/usr/local/etc/screenrc%/etc/screenrc%" {etc,doc}/*
make
make install
install -m 644 etc/etcscreenrc /etc/screenrc
echo "d /run/screen 1777 root root" > /usr/lib/tmpfiles.d/screen.conf

# The ready-made manual pages instead of building them, and no HTML manual.
./configure --prefix=/usr                   \
            --with-gitconfig=/etc/gitconfig \
            --with-python=python3           \
            --with-libpcre2
make
make perllibdir=/usr/lib/perl5/5.44/site_perl install
tar -xf ../git-manpages-2.55.0.tar.xz \
    -C /usr/share/man --no-same-owner --no-overwrite-dir

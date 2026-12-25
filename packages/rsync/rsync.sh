# As in the book, without the server's own user and settings: ConnectOS does not
# offer files to others by itself.
./configure --prefix=/usr    \
            --disable-xxhash \
            --without-included-zlib
make
make install

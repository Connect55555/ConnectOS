# ConnectOS installer: rsync copies the system to the disk. As in BLFS 13.1, but
# without its server: no rsyncd user, settings or service.
# TARBALL=rsync-3.5.0.tar.gz
# SOURCE=https://www.samba.org/ftp/rsync/src/rsync-3.5.0.tar.gz
# MD5=418db7651d1acf55364b0834234dbbfb rsync-3.5.0.tar.gz

source /connectos-build/config/common/blfs/blfs-env.sh

./configure --prefix=/usr --disable-xxhash --without-included-zlib
make
make install

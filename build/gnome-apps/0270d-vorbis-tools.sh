# vorbis-tools (BLFS 13.1, section vorbistools): oggenc makes the alarm sounds
# of GNOME Clocks.
# TARBALL=vorbis-tools-1.4.3.tar.gz
# SOURCE=https://downloads.xiph.org/releases/vorbis/vorbis-tools-1.4.3.tar.gz
# MD5=2057a2f8778d4913ceb169268abf23d4 vorbis-tools-1.4.3.tar.gz

source /connectos-build/config/common/blfs/blfs-env.sh

./configure --prefix=/usr --enable-vcut
make
make install

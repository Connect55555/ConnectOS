# Without Zenmap and Ndiff, which need Python packaging tools.
./configure --prefix=/usr --without-zenmap --without-ndiff
make
make install

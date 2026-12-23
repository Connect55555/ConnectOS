# DEVIATION: --disable-valadoc. Valadoc needs graphviz, which itself depends on
# librsvg and so on vala; the book gives this switch for a build without graphviz.

./configure --prefix=/usr --disable-valadoc &&
make

make install

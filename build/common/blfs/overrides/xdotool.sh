# As in the book, without its test suite: that needs Ruby and complete X11 desktops,
# and starts screen after screen for ever when they are missing.
make WITHOUT_RPATH_FIX=1
make PREFIX=/usr INSTALLMAN=/usr/share/man install

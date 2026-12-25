# The book starts GParted with "sudo -A". ConnectOS uses GParted's own way, which
# asks for the password in a window (polkit).
./configure --prefix=/usr --disable-static --enable-libparted-dmraid --enable-xhost-root
make
make install

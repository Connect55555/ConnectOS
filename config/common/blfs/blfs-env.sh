# Environment for BLFS recipes, sourced at the top of every generated recipe
# (build/common/blfs, build/gnome, build/kde). It stands in for the book's
# "Setting up the Xorg Build Environment" and the Qt/KF6 profile snippets.
# ConnectOS installs Xorg, Qt and KF6 into /usr, as BLFS permits.

export XORG_PREFIX=/usr
export XORG_CONFIG="--prefix=$XORG_PREFIX --sysconfdir=/etc --localstatedir=/var --disable-static"

# Qt 6 and KDE Frameworks 6 in /usr (BLFS "qt6" and "kf6-frameworks" sections)
export QT6PREFIX=/usr
export QT6DIR=/usr
export KF6_PREFIX=/usr

# The book is written for an interactive login shell.
export LANG=${LANG:-en_US.UTF-8}
export SHELL=/bin/bash
# Rust (installed by the "rust" recipe into /opt/rustc, linked to /usr)
# (an 'if', not '&&': this file is sourced under errexit and must return 0)
if [ -d /opt/rustc/bin ] && [[ ":$PATH:" != *:/opt/rustc/bin:* ]]; then
  export PATH="$PATH:/opt/rustc/bin"
fi
true

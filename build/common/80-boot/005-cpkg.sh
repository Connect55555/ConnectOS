# ConnectOS: install the cpkg package tool (documentation/ARCHITECTURE.md, D7)
# TARBALL=

install -m 755 /connectos-build/config/common/cpkg/cpkg /usr/bin/cpkg
install -d -m 755 /var/lib/cpkg
cpkg list >/dev/null

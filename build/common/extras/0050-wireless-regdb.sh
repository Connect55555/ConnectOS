# ConnectOS extra (not in BLFS 13.1): the radio rules of each country. Without them
# the kernel allows only the few Wi-Fi channels that are legal everywhere. The kernel
# checks the signature itself (CFG80211_REQUIRE_SIGNED_REGDB).
# SHA256 as published by kernel.org in sha256sums.asc.
# After linux-firmware, which empties /usr/lib/firmware.
# TARBALL=wireless-regdb-2026.09.03.tar.xz
# SOURCE=https://mirrors.edge.kernel.org/pub/software/network/wireless-regdb/wireless-regdb-2026.09.03.tar.xz
# SHA256=b22e0901227b820cd1c280abe681a15b773a5103a5e10dc442e94ebb34cbf58d wireless-regdb-2026.09.03.tar.xz

install -vm644 regulatory.db regulatory.db.p7s /usr/lib/firmware/
install -vDm644 LICENSE /usr/share/licenses/wireless-regdb/LICENSE

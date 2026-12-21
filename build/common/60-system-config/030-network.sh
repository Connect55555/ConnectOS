# ConnectOS: base networking (LFS ch. 9.2, systemd-networkd + resolved).
# The desktop foundation replaces networkd with NetworkManager; until then
# every wired interface gets DHCP so the base OS is usable on its own.
# TARBALL=

cat > /etc/systemd/network/80-connectos-wired.network << "EOF"
[Match]
Type=ether
Name=en* eth*

[Network]
DHCP=yes
IPv6AcceptRA=yes

[DHCPv4]
UseDomains=yes
EOF

ln -sfv /run/systemd/resolve/stub-resolv.conf /etc/resolv.conf

systemctl enable systemd-networkd.service
systemctl enable systemd-resolved.service
systemctl enable systemd-timesyncd.service

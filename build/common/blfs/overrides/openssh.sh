# DEVIATION: installed without host keys. Keys made here would be the same on
# every ConnectOS computer; the unit below creates them on first start.
# DEVIATION: the server's unit is ConnectOS's own and is not enabled. Turn it on
# with: systemctl enable --now sshd
# DEVIATION: left out creating a personal key and copying it to another host, and
# switching off password logins (nobody has a key on a new system).

install -v -g sys -m700 -d /var/lib/sshd &&

{ getent group sshd >/dev/null || groupadd -g 50 sshd; } &&
{ getent passwd sshd >/dev/null || useradd -c 'sshd PrivSep' -d /var/lib/sshd \
    -g sshd -s /bin/false -u 50 sshd; }

./configure --prefix=/usr                            \
            --sysconfdir=/etc/ssh                    \
            --with-privsep-path=/var/lib/sshd        \
            --with-default-path=/usr/bin             \
            --with-superuser-path=/usr/sbin:/usr/bin \
            --with-pam                               \
            --with-pid-dir=/run                      &&
make

make install-nokeys &&
install -v -m755 contrib/ssh-copy-id /usr/bin &&
install -v -m644 contrib/ssh-copy-id.1 /usr/share/man/man1

cat >> /etc/ssh/sshd_config << "EOF"
PermitRootLogin no
UsePAM yes
EOF
sed 's@d/login@d/sshd@g' /etc/pam.d/login > /etc/pam.d/sshd
chmod 644 /etc/pam.d/sshd

cat > /usr/lib/systemd/system/sshd.service << "EOF"
[Unit]
Description=OpenSSH Daemon
After=network.target

[Service]
ExecStartPre=/usr/bin/ssh-keygen -A
ExecStart=/usr/sbin/sshd -D
ExecReload=/bin/kill -HUP $MAINPID
KillMode=process
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

# Nothing secret may end up in the image.
if ls /etc/ssh/ssh_host_* >/dev/null 2>&1; then
  echo "connectos: ERROR: SSH host keys in the image" >&2
  false
fi

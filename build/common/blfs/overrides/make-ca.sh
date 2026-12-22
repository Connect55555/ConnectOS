# ConnectOS override of the BLFS make-ca instructions.
# DEVIATION: make-ca runs with --force. Without it, a rerun that finds an
# up-to-date certdata.txt skips generating the store, so an earlier failed
# run (p11-kit missing) left no CA bundle and every HTTPS download failed.
# DEVIATION: the recipe fails unless the CA bundle and certs directory exist.

source /connectos-build/config/common/blfs/blfs-env.sh

sed '/mktemp/s/-t //' -i make-ca

make install &&
install -vdm755 /etc/ssl/local

/usr/sbin/make-ca -g --force

test -s /etc/pki/tls/certs/ca-bundle.crt
test -n "$(ls /etc/ssl/certs/*.pem 2>/dev/null | head -n1)"
echo "connectos: CA bundle has $(grep -c 'BEGIN CERTIFICATE' /etc/pki/tls/certs/ca-bundle.crt) certificates"

systemctl enable update-pki.timer

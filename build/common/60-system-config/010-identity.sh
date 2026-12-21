# ConnectOS: operating system identity (os-release, issue, hostname).
# Replaces LFS ch. 11.1 "The End" identity files.
# TARBALL=

cat > /usr/lib/os-release << EOF
NAME="ConnectOS"
PRETTY_NAME="ConnectOS ${CONNECTOS_VERSION} (${CONNECTOS_CODENAME})"
ID=connectos
VERSION="${CONNECTOS_VERSION} (${CONNECTOS_CODENAME})"
VERSION_ID="${CONNECTOS_VERSION}"
VERSION_CODENAME="$(echo "${CONNECTOS_CODENAME}" | tr '[:upper:]' '[:lower:]')"
BUILD_ID="$(date -u +%Y%m%d)"
ANSI_COLOR="38;2;77;163;255"
LOGO=connectos-logo
EOF
if [ -n "${CONNECTOS_HOME_URL:-}" ]; then
  cat >> /usr/lib/os-release << EOF
HOME_URL="${CONNECTOS_HOME_URL}"
DOCUMENTATION_URL="${CONNECTOS_HOME_URL}/tree/main/documentation"
BUG_REPORT_URL="${CONNECTOS_HOME_URL}/issues"
EOF
fi
ln -sfn ../usr/lib/os-release /etc/os-release

cat > /etc/lsb-release << EOF
DISTRIB_ID="ConnectOS"
DISTRIB_RELEASE="${CONNECTOS_VERSION}"
DISTRIB_CODENAME="${CONNECTOS_CODENAME}"
DISTRIB_DESCRIPTION="ConnectOS ${CONNECTOS_VERSION}"
EOF

cat > /etc/issue << "EOF"

  ConnectOS \r (\l)

EOF

echo connectos > /etc/hostname

cat > /etc/hosts << "EOF"
# Begin /etc/hosts
127.0.0.1  localhost.localdomain localhost
127.0.1.1  connectos
::1        localhost ip6-localhost ip6-loopback
ff02::1    ip6-allnodes
ff02::2    ip6-allrouters
# End /etc/hosts
EOF

# The machine id is generated on first boot (live session or installed system).
rm -f /etc/machine-id
touch /etc/machine-id

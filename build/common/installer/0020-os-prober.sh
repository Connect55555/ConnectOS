# ConnectOS installer (not in BLFS 13.1): os-prober finds other systems, so that
# GRUB's menu still offers them after an installation next to Windows or Linux.
# SHA256 from Debian's signed source description (2026-12-26).
# TARBALL=os-prober_1.85.tar.xz
# SOURCE=https://deb.debian.org/debian/pool/main/o/os-prober/os-prober_1.85.tar.xz
# SHA256=f06094db841a214f975e79d66e2a79ea8c2b39b0f762e9d384b2feffd4ae7447 os-prober_1.85.tar.xz

source /connectos-build/config/common/blfs/blfs-env.sh

make newns
install -Dm755 -t /usr/bin os-prober linux-boot-prober
install -Dm755 -t /usr/lib/os-prober newns
install -Dm644 -t /usr/share/os-prober common.sh
for dir in os-probes os-probes/mounted os-probes/init linux-boot-probes linux-boot-probes/mounted; do
  for part in common x86; do
    [ ! -d "$dir/$part" ] || cp -v --recursive --no-target-directory "$dir/$part" "/usr/lib/$dir"
  done
  chmod -R a+rX "/usr/lib/$dir"
done
install -d /var/lib/os-prober
bash -n /usr/bin/os-prober

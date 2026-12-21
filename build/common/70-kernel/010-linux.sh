# ConnectOS: Linux kernel (replaces LFS 13.1 ch. 10.3 menuconfig step with a
# reproducible configuration: x86_64_defconfig + config/common/kernel/connectos.config)
# TARBALL=linux-7.1.8.tar.xz

make mrproper
make x86_64_defconfig
scripts/kconfig/merge_config.sh -m .config /connectos-build/config/common/kernel/connectos.config
make olddefconfig

# Verify that every option the fragment requests survived olddefconfig.
# Options whose dependencies are not met are dropped silently by Kconfig;
# report them so the fragment can be fixed rather than drifting unnoticed.
missing=0
while IFS= read -r line; do
  case "$line" in
    CONFIG_*=*)
      grep -qxF "$line" .config || { echo "kconfig: requested '$line' not set"; missing=$((missing+1)); } ;;
  esac
done < /connectos-build/config/common/kernel/connectos.config
echo "kconfig: $missing requested option(s) not applied (see lines above)"
cp .config /connectos-build/kernel.config.resolved

make
make modules_install INSTALL_MOD_STRIP=1

KVER="$(make -s kernelrelease)"
install -d /boot
cp -v arch/x86/boot/bzImage "/boot/vmlinuz-$KVER"
cp -v System.map "/boot/System.map-$KVER"
cp -v .config "/boot/config-$KVER"
ln -sfn "vmlinuz-$KVER" /boot/vmlinuz-connectos
echo "$KVER" > /boot/connectos-kernel-release

install -v -m755 -d /etc/modprobe.d
cat > /etc/modprobe.d/usb.conf << "EOF"
# Begin /etc/modprobe.d/usb.conf (LFS ch. 10.3)
install ohci_hcd /sbin/modprobe ehci_hcd ; /sbin/modprobe -i ohci_hcd ; true
install uhci_hcd /sbin/modprobe ehci_hcd ; /sbin/modprobe -i uhci_hcd ; true
# End /etc/modprobe.d/usb.conf
EOF

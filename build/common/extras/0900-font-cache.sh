# ConnectOS: rebuild the fontconfig cache after the extra fonts are installed,
# and check that each family is visible to fontconfig (fails the build if not).
# TARBALL=

source /connectos-build/config/common/blfs/blfs-env.sh

fc-cache -f
for fam in "Adwaita Sans" "Adwaita Mono" "Inter Variable" "JetBrains Mono"; do
  if fc-list : family | grep -qiF "$fam"; then
    echo "font ok: $fam"
  else
    echo "font missing from fontconfig: $fam" >&2
    exit 1
  fi
done

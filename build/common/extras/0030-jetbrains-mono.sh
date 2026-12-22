# ConnectOS extra (not in BLFS 13.1): JetBrains Mono, an additional
# monospace font for terminals and editors. SIL Open Font License.
# SHA256 recorded by ConnectOS when the release was first fetched (2026-12-22).
# TARBALL=
# WORKDIR=/sources/build-jetbrains-mono
# SOURCE=https://github.com/JetBrains/JetBrainsMono/releases/download/v2.304/JetBrainsMono-2.304.zip
# SHA256=6f6376c6ed2960ea8a963cd7387ec9d76e3f629125bc33d1fdcd7eb7012f7bbf JetBrainsMono-2.304.zip

source /connectos-build/config/common/blfs/blfs-env.sh

python3 -I -m zipfile -e /sources/JetBrainsMono-2.304.zip .
install -vdm755 /usr/share/fonts/jetbrains-mono
install -vm644 'fonts/variable/JetBrainsMono[wght].ttf' \
               'fonts/variable/JetBrainsMono-Italic[wght].ttf' /usr/share/fonts/jetbrains-mono/
install -vDm644 OFL.txt /usr/share/licenses/jetbrains-mono/OFL.txt

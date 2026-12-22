# ConnectOS extra (not in BLFS 13.1): Inter, the ConnectOS brand typeface
# (used by the website, boot splash and installer). SIL Open Font License.
# SHA256 recorded by ConnectOS when the release was first fetched (2026-12-22).
# TARBALL=
# WORKDIR=/sources/build-inter-font
# SOURCE=https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip
# SHA256=9883fdd4a49d4fb66bd8177ba6625ef9a64aa45899767dde3d36aa425756b11e Inter-4.1.zip

source /connectos-build/config/common/blfs/blfs-env.sh

# LFS has no unzip; Python's zipfile module does the same job.
python3 -I -m zipfile -e /sources/Inter-4.1.zip .
install -vdm755 /usr/share/fonts/inter
install -vm644 InterVariable.ttf InterVariable-Italic.ttf /usr/share/fonts/inter/
install -vDm644 LICENSE.txt /usr/share/licenses/inter/LICENSE.txt

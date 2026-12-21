#!/bin/bash
# Re-extract the pinned BLFS book and regenerate the desktop build plan in
# build/common/blfs/plan/ (foundation.order, kde.order, gnome.order, PLAN.md).
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
source "$PROJECT/scripts/lib/common.sh"
BLFS_URL="https://www.linuxfromscratch.org/blfs/downloads/stable-systemd"
cache="$WORK/book"; mkdir -p "$cache" "$PROJECT/sources/blfs-13.1"
info "Downloading BLFS 13.1-systemd book data"
curl -sfL -o "$cache/blfs.html" "$BLFS_URL/BLFS-BOOK-13.1-systemd-nochunks.html"
curl -sfL -o "$PROJECT/sources/blfs-13.1/wget-list" "$BLFS_URL/wget-list"
python3 -I "$PROJECT/scripts/blfs-extract.py" "$cache/blfs.html" > "$cache/blfs-sections.json"
python3 -I "$PROJECT/scripts/blfs-plan.py" "$cache/blfs-sections.json" "$PROJECT/build/common/blfs/plan" >/dev/null
ok "plan written to build/common/blfs/plan/"
sed -n '/| layer/,/GNOME edition total/p' "$PROJECT/build/common/blfs/plan/PLAN.md"

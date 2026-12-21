#!/bin/bash
# Re-generate build/common/lfs/** from the pinned LFS book.
# Downloads the book, wget-list and md5sums, then runs the extractor and the
# generator. Review the resulting `git diff` before committing.
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
source "$PROJECT/scripts/lib/common.sh"

ver="${LFS_BOOK_VERSION%%-*}"           # 13.1
dst="$PROJECT/sources/lfs-$ver"
cache="$WORK/book"
mkdir -p "$dst" "$cache"

info "Downloading LFS $LFS_BOOK_VERSION book data"
curl -sfL -o "$cache/book.html" "$LFS_BOOK_URL/LFS-BOOK-$ver-NOCHUNKS.html"
curl -sfL -o "$dst/wget-list"   "$LFS_BOOK_URL/wget-list"
curl -sfL -o "$dst/md5sums"     "$LFS_BOOK_URL/md5sums"

info "Extracting commands"
python3 -I "$PROJECT/scripts/lfs-extract.py" "$cache/book.html" "$dst/wget-list" >"$cache/sections.json"

info "Generating recipes"
find "$PROJECT/build/common/lfs" -mindepth 1 -delete
python3 -I "$PROJECT/scripts/lfs-generate.py" "$cache/sections.json" "$PROJECT/build/common/lfs" "$dst/wget-list"

bad=0
while IFS= read -r f; do bash -n "$f" || { err "syntax error in $f"; bad=1; }; done \
  < <(find "$PROJECT/build/common/lfs" -name '*.sh')
[ "$bad" = 0 ] || die "generated recipes contain syntax errors"
ok "recipes regenerated: $(find "$PROJECT/build/common/lfs" -name '*.sh' | wc -l) files"
grep -rh '^# DEVIATION' "$PROJECT/build/common/lfs" | sort | uniq -c || true

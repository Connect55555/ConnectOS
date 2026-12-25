#!/bin/bash
# Download every source declared by BLFS recipes ('# SOURCE=<url>') into the
# source cache and verify the book's MD5 sums ('# MD5=<sum> <file>').
#
#   scripts/fetch-blfs-sources.sh [RECIPE-DIR ...]
#       default: build/common/blfs/foundation build/gnome build/kde
#       A single recipe file (absolute path) can be given instead of a directory.
#
# Downloads run 8 at a time and resume; files already present are skipped.
# Any failed download or checksum mismatch makes the script fail, naming the
# file and the recipe, so nothing is silently missing at build time.
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
source "$PROJECT/scripts/lib/common.sh"

dirs=("$@")
[ ${#dirs[@]} -gt 0 ] || dirs=(build/common/blfs/foundation build/common/extras build/gnome build/kde)
mkdir -p "$SOURCES_CACHE"

list="$(mktemp)"; sums="$(mktemp)"; sha="$(mktemp)"
trap 'rm -f "$list" "$sums" "$sha"' EXIT
for d in "${dirs[@]}"; do
  if [ -f "$d" ]; then recipes=("$d")
  else
    compgen -G "$PROJECT/$d/*.sh" >/dev/null || continue
    recipes=("$PROJECT/$d"/*.sh)
  fi
  grep -hoP '^# SOURCE=\K\S+' "${recipes[@]}" >>"$list" || true
  grep -hoP '^# MD5=\K\S+ \S+' "${recipes[@]}" | awk '{print $1"  "$2}' >>"$sums" || true
  grep -hoP '^# SHA256=\K\S+ \S+' "${recipes[@]}" | awk '{print $1"  "$2}' >>"$sha" || true
done
sort -u -o "$list" "$list"
sort -u -o "$sums" "$sums"
sort -u -o "$sha" "$sha"
info "sources: $(wc -l <"$list") files, $(wc -l <"$sums") with MD5, $(wc -l <"$sha") with SHA256"

fetch_one() {
  local u="$1" f
  f="${u%%\?*}"; f="${f##*/}"
  [ -s "$SOURCES_CACHE/$f" ] && return 0
  # The book's URL first, then the BLFS project's source mirrors (the MD5
  # check below makes sure a mirrored file is the same file).
  local pkg m ok=0
  pkg="$(sed -E 's/[-_][0-9].*//' <<<"$f")"
  for m in "$u" \
           "https://ftp.osuosl.org/pub/blfs/conglomeration/$pkg/$f" \
           "https://anduin.linuxfromscratch.org/BLFS/$pkg/$f"; do
    rm -f "$SOURCES_CACHE/$f.part"
    if wget -q --tries=2 --timeout=60 -O "$SOURCES_CACHE/$f.part" "$m"; then
      [ "$m" = "$u" ] || echo "note: $f fetched from mirror $m"
      ok=1; break
    fi
  done
  if [ "$ok" = 1 ]; then
    mv "$SOURCES_CACHE/$f.part" "$SOURCES_CACHE/$f"
  else
    echo "ERROR download failed: $u" >&2
    grep -l -F "# SOURCE=$u" "$PROJECT"/build/common/blfs/foundation/*.sh "$PROJECT"/build/{gnome,kde}/*.sh 2>/dev/null \
      | sed 's/^/        needed by /' >&2 || true
    rm -f "$SOURCES_CACHE/$f.part"
    return 1
  fi
}
export -f fetch_one; export SOURCES_CACHE PROJECT

failed=0
xargs -r -P "${FETCH_JOBS:-4}" -n 1 bash -c 'fetch_one "$1"' _ <"$list" || failed=1
[ "$failed" = 0 ] || die "some BLFS downloads failed (listed above); re-run to retry"

info "Verifying checksums"
(cd "$SOURCES_CACHE" && md5sum -c --quiet "$sums") || die "MD5 mismatch in BLFS sources (listed above)"
if [ -s "$sha" ]; then
  (cd "$SOURCES_CACHE" && sha256sum -c --quiet "$sha") || die "SHA256 mismatch in ConnectOS extra sources (listed above)"
fi
ok "all sources present; $(wc -l <"$sums") match the book's MD5 sums, $(wc -l <"$sha") match recorded SHA256 sums"

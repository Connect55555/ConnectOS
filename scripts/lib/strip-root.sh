#!/bin/bash
# Remove debugging data from the programs and libraries of a staged live root.
# Programs run the same without it (LFS ch. 8, "Stripping"); images get smaller.
#
#   scripts/lib/strip-root.sh STAGE
#
# Uses the staged system's own strip. Left alone: GRUB and kernel modules (their
# loaders need the symbols), valgrind (needs its own debugging data), and files
# with extra privileges (rewriting a file drops its capabilities).
set -o errexit -o nounset -o pipefail
STAGE="${1:?usage: strip-root.sh STAGE}"
[ -x "$STAGE/usr/bin/strip" ] && [ "$(readlink -f "$STAGE")" != / ] || { echo "strip-root: no system in $STAGE" >&2; exit 1; }
before=$(du -xsm "$STAGE" | cut -f1)
caps="$(getcap -r "$STAGE/usr" 2>/dev/null | cut -d' ' -f1 | sed "s|^$STAGE||")"

list="$STAGE/tmp/strip.list"
(cd "$STAGE" && find usr opt -xdev \
    \( -path usr/lib/grub -o -path usr/lib/modules -o -path usr/libexec/valgrind -o -path usr/lib/valgrind \) -prune -o \
    -type f ! -perm /6000 -size +8k \( -perm /111 -o -name '*.so*' -o -name '*.a' -o -name '*.node' \) -printf '/%p\0') |
  { if [ -n "$caps" ]; then grep -zvxF -- "$caps" || true; else cat; fi; } >"$list"

# Only ELF files and archives; strip works on a copy, so the strip program and
# the libraries it uses can be processed too.
chroot "$STAGE" /bin/bash -c '
  one() {
    local f magic
    for f; do
      IFS= read -r -d "" -n 7 magic <"$f" || true
      case "$magic" in
        $'"'\\x7fELF'"'*|"!<arch>"*)
          strip --strip-debug --preserve-dates -o "$f.connectos-strip" "$f" 2>/dev/null || { rm -f "$f.connectos-strip"; continue; }
          if [ "$(stat -c %s "$f.connectos-strip")" -lt "$(stat -c %s "$f")" ]; then
            if [ "$(stat -c %h "$f")" -gt 1 ]; then cat "$f.connectos-strip" >"$f"; rm "$f.connectos-strip"
            else chmod --reference="$f" "$f.connectos-strip"; chown --reference="$f" "$f.connectos-strip"; mv -f "$f.connectos-strip" "$f"; fi
          else rm -f "$f.connectos-strip"; fi ;;
      esac
    done
  }
  export -f one
  xargs -0 -r -n 40 -P "${1:-4}" bash -c '"'one \"\$@\"'"' _ </tmp/strip.list
' _ "${CONNECTOS_STRIP_JOBS:-$(nproc)}"
rm -f "$list"
if find "$STAGE/usr" "$STAGE/opt" -name '*.connectos-strip' | grep .; then echo "strip-root: unfinished files (above)" >&2; exit 1; fi
echo "strip-root: $before MB -> $(du -xsm "$STAGE" | cut -f1) MB"

#!/bin/bash
# Executes ONE ConnectOS recipe in the current environment (host as the lfs
# user, or inside the chroot). Used by connectos-build.sh; never sourced by it.
#
#   run-recipe.sh RECIPE SOURCES_DIR
#
# Follows the LFS "general compilation instructions": unpack the package's
# tarball in the sources directory, cd into it, run the commands, and remove
# the extracted tree afterwards. Any failing command aborts with non-zero exit.

set -o errexit -o nounset -o pipefail
shopt -s extglob

recipe="$1"
srcdir="$2"

connectos_run_tests() { [ "${CONNECTOS_RUN_TESTS:-0}" = 1 ]; }
connectos_warn()      { echo "connectos: WARNING: $*" >&2; }

tarball="$(sed -n 's/^# TARBALL=//p' "$recipe" | head -n1)"
workdir="$(sed -n 's/^# WORKDIR=//p' "$recipe" | head -n1)"
# "# RESUME=FILE": if a stopped build left FILE in the source tree, go on in that
# tree. Only for recipes whose commands can be repeated there (see webkitgtk).
resume="$(sed -n 's/^# RESUME=//p' "$recipe" | head -n1)"
cd "$srcdir"

# Recipes without one tarball (BLFS Xorg groups) get a fresh directory.
if [ -n "$workdir" ]; then
    rm -rf -- "$workdir"
    mkdir -p -- "$workdir"
    cd "$workdir"
fi

pkgdir=""
if [ -n "$tarball" ]; then
    if [ ! -f "$tarball" ]; then
        echo "connectos: ERROR: source tarball $tarball not found in $srcdir" >&2
        exit 2
    fi
    case "$tarball" in
    *.zip)
        # BLFS: unpack zip files into a new directory (they may have no top one).
        pkgdir="${tarball%.zip}.unpacked"
        rm -rf -- "$pkgdir"
        mkdir -- "$pkgdir"
        python3 -m zipfile -e "$tarball" "$pkgdir"
        ;;
    *)
        # Some archives list their files as "./name/...".
        # ("|| true": tar and sed get SIGPIPE when head has its line.)
        pkgdir="$( (tar -tf "$tarball" | sed -n 's|^\(\./\)*||; /./p' || true) | head -n1 | cut -d/ -f1)"
        case "$pkgdir" in
        ''|.|..) echo "connectos: ERROR: no top directory found in $tarball" >&2; exit 2 ;;
        esac
        if [ -n "$resume" ] && [ -f "$pkgdir/$resume" ]; then
            echo "connectos: continuing the stopped build in $pkgdir"
        else
            rm -rf -- "$pkgdir"
            tar -xf "$tarball"
        fi
        ;;
    esac
    cd "$pkgdir"
fi

echo "connectos: recipe $(basename "$recipe") start $(date -u +%FT%TZ) in $PWD"
# shellcheck disable=SC1090
# The book is written for an interactive shell: no nounset, no pipefail.
# errexit stays on so that any failing command stops the build.
set +o nounset +o pipefail
source "$recipe"
set -o nounset -o pipefail
echo "connectos: recipe $(basename "$recipe") done  $(date -u +%FT%TZ)"

if [ -n "$pkgdir" ]; then
    cd "$srcdir"
    rm -rf -- "$pkgdir"
fi
if [ -n "$workdir" ]; then
    cd "$srcdir"
    rm -rf -- "$workdir"
fi

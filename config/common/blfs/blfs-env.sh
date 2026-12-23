# Environment for BLFS recipes, sourced at the top of every generated recipe
# (build/common/blfs, build/gnome, build/kde). It stands in for the book's
# "Setting up the Xorg Build Environment" and the Qt/KF6 profile snippets.
# ConnectOS installs Xorg, Qt and KF6 into /usr, as BLFS permits.

export XORG_PREFIX=/usr
export XORG_CONFIG="--prefix=$XORG_PREFIX --sysconfdir=/etc --localstatedir=/var --disable-static"

# Qt 6 and KDE Frameworks 6 in /usr (BLFS "qt6" and "kf6-frameworks" sections)
export QT6PREFIX=/usr
export QT6DIR=/usr
export KF6_PREFIX=/usr

# MAKEFLAGS asks for parallel jobs. The book's install commands expect one job
# at a time, and some packages (slang) break when their install runs parallel.
make() {
  case " $*" in
    *" install"*) command make -j1 "$@" ;;
    *)            command make "$@" ;;
  esac
}

# connectos_limit_jobs GB: allow one compiler per GB gigabytes of memory, for
# packages whose C++ would otherwise use up the build computer's memory
# (ninja starts two more jobs than there are processors).
connectos_limit_jobs() {
  local mem cpus n
  mem=$(awk '/^MemTotal:/ { print int($2 / 1048576 + 0.5) }' /proc/meminfo)
  cpus=$(nproc)
  n=$((mem / $1))
  if [ "$n" -lt 1 ]; then n=1; fi
  if [ "$n" -gt "$cpus" ]; then n=$cpus; fi
  export MAKEFLAGS="-j$n" CONNECTOS_NINJA_JOBS=$n
  echo "connectos: $n parallel jobs (${mem} GB of memory, $1 GB each)"
}
ninja() { command ninja ${CONNECTOS_NINJA_JOBS:+-j$CONNECTOS_NINJA_JOBS} "$@"; }

# The book is written for an interactive login shell.
export LANG=${LANG:-en_US.UTF-8}
export SHELL=/bin/bash
# Rust (installed by the "rust" recipe into /opt/rustc, linked to /usr)
# (an 'if', not '&&': this file is sourced under errexit and must return 0)
if [ -d /opt/rustc/bin ] && [[ ":$PATH:" != *:/opt/rustc/bin:* ]]; then
  export PATH="$PATH:/opt/rustc/bin"
fi
# Path helpers used by /etc/profile.d scripts: NAME DIR [VARIABLE], default PATH
pathremove() {
  _pv=${2:-PATH}; _pn=; eval "_po=\${$_pv-}:"
  while [ -n "$_po" ]; do
    _pd=${_po%%:*}; _po=${_po#*:}
    if [ -n "$_pd" ] && [ "$_pd" != "$1" ]; then _pn=${_pn:+$_pn:}$_pd; fi
  done
  eval "export $_pv=\$_pn"
  unset _pv _pn _po _pd
}
pathprepend() { pathremove "$1" "${2:-PATH}"; eval "export ${2:-PATH}=\$1\${${2:-PATH}:+:\$${2:-PATH}}"; }
pathappend()  { pathremove "$1" "${2:-PATH}"; eval "export ${2:-PATH}=\${${2:-PATH}:+\$${2:-PATH}:}\$1"; }
true

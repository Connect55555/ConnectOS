#!/bin/bash
# Install and remove every package of a signed repository in a throw-away copy
# of an edition (an overlay; the edition itself is not touched).
#
#   sudo tests/packages-test.sh REPO-DIR [EDITION-ROOT]
#
# REPO-DIR holds stable/index.json and the packages. For each package: install
# with its dependencies, verify, check that every library is found, start its
# commands with --version where that is safe, remove, and compare the files of
# the system with those before.
set -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
REPO="$(readlink -f "$1")"; ROOT="${2:-/srv/connectos/editions/gnome/rootfs}"
export PROJECT REPO ROOT
one() {
  local p="$1" t; t="$(mktemp -d /tmp/pkgtest.XXXXXX)"
  mkdir "$t/up" "$t/work" "$t/root"
  T="$t" P="$p" timeout 300 unshare --mount --pid --net --fork bash -c '
    set -e; mount --make-rprivate /
    mount -t tmpfs tmpfs "$T"; mkdir "$T/up" "$T/work" "$T/root"
    mount -t overlay overlay -o "lowerdir=$ROOT,upperdir=$T/up,workdir=$T/work" "$T/root"
    R="$T/root"; mount -t proc proc "$R/proc"; mount --rbind /dev "$R/dev"
    mount -t tmpfs tmpfs "$R/tmp"; mount -t tmpfs tmpfs "$R/run"; mkdir "$R/tmp/repo"; mount --bind -o ro "$REPO" "$R/tmp/repo"
    install -m755 "$PROJECT/config/common/cpkg/cpkg" "$R/usr/bin/cpkg"
    sed -i "s|^url = .*|url = \"file:///tmp/repo/{channel}\"|" "$R/etc/cpkg/repos.d/connectos.toml"
    exec chroot "$R" /usr/bin/env -i P="$P" HOME=/root PATH=/usr/bin:/usr/sbin LC_ALL=C.UTF-8 bash -c "
      list() { find /etc /usr /var /opt -xdev \( -path /var/cache -o -path /var/lib/cpkg -o -name __pycache__ \) -prune -o -printf \"%p %y %s %l\n\" | grep -vE \"^/etc/mtab |ld.so.cache|mimeinfo.cache|icon-theme.cache|gschemas.compiled|/share/mime/|/share/info/dir|loaders.cache|immodules.cache|giomodule.cache|/var/log/| d [0-9]+\" | sort; }
      cpkg -q update >/dev/null 2>&1 || cpkg update || exit 1
      list >/tmp/before
      cpkg --yes install \$P >/tmp/log 2>&1 || { tail -5 /tmp/log; exit 1; }
      cpkg verify >/tmp/log 2>&1 || { tail -5 /tmp/log; exit 1; }
      for q in \$(cpkg --json list | python3 -c \"import sys,json; [print(e[\\\"name\\\"]) for e in map(json.loads,sys.stdin) if e[\\\"event\\\"]==\\\"package\\\"]\"); do cpkg files \$q; done | grep ^/ | sort -u >/tmp/files
      while read -r f; do [ -f \"\$f\" ] && [ ! -L \"\$f\" ] && head -c4 \"\$f\" | grep -q ELF && ldd \"\$f\" 2>/dev/null | grep \"not found\" | sed \"s|^|\$f:|\"; done </tmp/files >/tmp/missing
      # a program may load its own private libraries by a path of its own
      if [ -s /tmp/missing ]; then head -5 /tmp/missing; exit 1; fi
      for f in \$(cpkg files \$P | grep \"^/usr/bin/\"); do
        out=\$(timeout 20 \$f --version </dev/null 2>&1); rc=\$?
        case \$rc in 126|127|132|134|135|136|139) echo \"\$f --version: exit \$rc: \${out:0:200}\"; exit 1;; esac
        [ \$f = \"\${first:=\$f}\" ] && ver=\"\$(grep -m1 -oE \"[0-9]+\.[0-9.]+\" <<<\"\$out\")\"
      done
      cpkg --yes remove \$P >/tmp/log 2>&1 && cpkg --yes autoremove >>/tmp/log 2>&1 || { tail -5 /tmp/log; exit 1; }
      list >/tmp/after
      diff /tmp/before /tmp/after >/tmp/diff || { echo \"left behind or changed:\"; head -8 /tmp/diff; exit 1; }
      echo \"\$(wc -l </tmp/files) files, says version \${ver:-(none)}\"
    "' >"$t.out" 2>&1
  local rc=$?
  echo "[$([ $rc = 0 ] && echo PASS || echo FAIL)] $p: $(tr '\n' ' ' <"$t.out" | cut -c1-900)"
  rm -f "$t.out"; rmdir "$t"/{up,work,root} "$t"
  return $rc
}
export -f one
mapfile -t names < <(python3 -c 'import base64,json,sys; p=json.loads(base64.b64decode(json.load(open(sys.argv[1]+"/stable/index.json"))["payload"]))["packages"]; print("\n".join(sorted({x["name"] for x in p})))' "$REPO")
[ ${#names[@]} -gt 0 ] || { echo "no packages in $REPO"; exit 1; }
printf '%s\n' "${names[@]}" | xargs -P 6 -I{} bash -c 'one {}'
rc=$?
[ $rc = 0 ] && echo "packages: all ${#names[@]} passed" || echo "packages: FAILED"
exit $((rc != 0))

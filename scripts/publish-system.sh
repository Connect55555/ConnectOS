#!/bin/bash
# Publish the system images of the last release ISOs as an update.
#
#   scripts/publish-system.sh stable|testing "what is new" ["..."]
#   scripts/publish-system.sh stable|testing --sign-only
#
# 1. uploads rootfs.sfs of both ISOs to a release of ConnectOS-Update, 2. signs the
# update information, 3. compares what GitHub has with the signed checksums, 4. only
# then pushes CHANNEL/system.json. --sign-only signs the published information again
# (needed before it expires). The private key stays in $WORK/keys.
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
GH=Connect55555/ConnectOS-Update; CLONE="$WORK/ConnectOS-Update"; KEY="$WORK/keys/connectos-private.pem"
CHANNEL="${1:?usage: publish-system.sh stable|testing NOTE...|--sign-only}"; shift
case "$CHANNEL" in stable|testing) ;; *) echo "unknown channel $CHANNEL" >&2; exit 2 ;; esac
[ $# -gt 0 ] || { echo "say what is new, or --sign-only" >&2; exit 2; }
git -C "$CLONE" diff --quiet HEAD || { echo "$CLONE has uncommitted changes" >&2; exit 1; }
git -C "$CLONE" pull -q --ff-only
OUT="$CLONE/$CHANNEL/system.json"; D="$WORK/system-publish"; mkdir -p "$D"

if [ "$1" = --sign-only ]; then
  python3 -I - "$PROJECT/config/common/cpkg/cpkg" "$OUT" "$KEY" "$D/system.json" <<'EOF'
import base64, importlib.machinery as m, importlib.util as u, json, sys, time
sys.dont_write_bytecode = True
l = m.SourceFileLoader("cpkg", sys.argv[1]); c = u.module_from_spec(u.spec_from_loader("cpkg", l)); l.exec_module(c)
p = json.loads(base64.b64decode(json.load(open(sys.argv[2]))["payload"]))
now = int(time.time())
p.update(serial=now, created=now, expires=now + 90 * 86400)
open(sys.argv[4], "wb").write(c.sign_envelope(json.dumps(p, sort_keys=True).encode(), sys.argv[3]))
EOF
  what="Update information for $CHANNEL signed again"
else
  images=(); build=
  for ed in kde gnome; do
    sfs="$WORK/iso/$ed/tree/LiveOS/rootfs.sfs"
    [ -f "$WORK/iso/$ed/release-system" ] || { echo "$ed: the last ISO is not a release image" >&2; exit 1; }
    b="$(unsquashfs -cat "$sfs" usr/lib/connectos/release.json | python3 -c 'import json,sys; print(json.load(sys.stdin)["build"])')"
    [ "$(stat -c %s "$sfs")" -lt 2147483648 ] || { echo "$ed: too large for a GitHub release" >&2; exit 1; }
    ln -f "$sfs" "$D/ConnectOS-${ed^^}-$b.sfs"; images+=("$D/ConnectOS-${ed^^}-$b.sfs"); build="$b"
  done
  tag="system-$build"; url="https://github.com/$GH/releases/download/$tag"; notes=()
  for n in "$@"; do notes+=(--note "$n"); done
  python3 -I "$PROJECT/scripts/make-system-manifest.py" "$D/system.json" --key "$KEY" --channel "$CHANNEL" --url "$url" "${notes[@]}" "${images[@]}"
  gh release view "$tag" -R "$GH" >/dev/null 2>&1 || gh release create "$tag" -R "$GH" --prerelease --title "System images, build $build" \
    --notes "System images for \`connectos-update\` and the Updates window. They are not for downloading by hand: to install ConnectOS, use an ISO from https://github.com/Connect55555/ConnectOS/releases"
  gh release upload "$tag" -R "$GH" --clobber "${images[@]}"
  gh api "repos/$GH/releases/tags/$tag" --jq '.assets[] | .digest + " " + .name' | sort >"$D/remote"
  python3 -I - "$D/system.json" <<'EOF' | sort | diff - "$D/remote" || { echo "uploaded files differ from the signed ones" >&2; exit 1; }
import base64, json, sys
for r in json.loads(base64.b64decode(json.load(open(sys.argv[1]))["payload"]))["releases"]:
    print(f"sha256:{r['sha256']} {r['file']}")
EOF
  what="System update for $CHANNEL: build $build"
fi
cp "$D/system.json" "$OUT"
git -C "$CLONE" add "$CHANNEL/system.json"
git -C "$CLONE" commit -q -m "$what

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
git -C "$CLONE" push -q
rm -rf "$D"
echo "$what"

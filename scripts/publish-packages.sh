#!/bin/bash
# Publish the packages in $WORK/packages/out to the ConnectOS-Update repository.
#
#   scripts/publish-packages.sh [--sign-only]
#
# 1. signs a new list, 2. uploads the package files to a GitHub release of
# ConnectOS-Update, 3. checks the uploaded files against the signed checksums,
# 4. only then pushes stable/index.json, so a client never sees a list whose
# files are missing. --sign-only signs the published packages again (needed
# before the list expires). The private key stays in $WORK/keys.
set -o errexit -o nounset -o pipefail
PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
source "$PROJECT/config/common/build.conf"
GH=Connect55555/ConnectOS-Update
P="$WORK/packages"; CLONE="$WORK/ConnectOS-Update"; ROOT="${ROOT:-$WORK/editions/gnome/rootfs}"
KEY="$WORK/keys/connectos-private.pem"; DAYS="${DAYS:-90}"
git -C "$CLONE" diff --quiet HEAD || { echo "$CLONE has uncommitted changes" >&2; exit 1; }
git -C "$CLONE" pull -q --ff-only
if [ "${1:-}" = --sign-only ]; then
  tag="$(cat "$CLONE/stable/release")"
else
  tag="packages-$(date -u +%Y%m%d)"; n=2
  while gh release view "$tag" -R "$GH" >/dev/null 2>&1; do tag="packages-$(date -u +%Y%m%d).$n"; n=$((n + 1)); done
fi
url="https://github.com/$GH/releases/download/$tag"
d="$P/publish"; rm -rf "$d"; mkdir -p "$d/stable/packages" "$P/key"
if [ "${1:-}" = --sign-only ]; then gh release download "$tag" -R "$GH" -D "$d/stable/packages"
else ln "$P"/out/*.cpkg.tar.zst "$d/stable/packages/"; fi

# The system's own Python and OpenSSL sign; the key is only visible to that process.
unshare --mount bash -ec '
  mount --make-rprivate /; mount -t tmpfs tmpfs "$1/key"; cp "$2" "$1/key/k.pem"
  mount --rbind "$1" "$3/mnt"; install -m755 "$4" "$1/cpkg-tool"
  chroot "$3" /usr/bin/python3 -I /mnt/cpkg-tool repo index /mnt/publish/stable --name connectos --channel stable \
    --key /mnt/key/k.pem --days "$5" --base-url "$6"' x "$P" "$KEY" "$ROOT" "$PROJECT/config/common/cpkg/cpkg" "$DAYS" "$url"

if [ "${1:-}" != --sign-only ]; then
  gh release create "$tag" -R "$GH" --title "Packages, $(date -u +%Y-%m-%d)" \
    --notes "Package files for cpkg and the Software app. Install them from there: their checksums are in the signed list, \`stable/index.json\`. Where each source comes from and how it was built: https://github.com/Connect55555/ConnectOS/tree/main/packages" \
    "$d"/stable/packages/*.cpkg.tar.zst
fi
# What GitHub now serves must be what was signed.
gh api "repos/$GH/releases/tags/$tag" --jq '.assets[] | .digest + " " + .name' | sort >"$P/remote"
python3 -I - "$d/stable/index.json" <<'EOF' | sort | diff - "$P/remote" || { echo "uploaded files differ from the signed list" >&2; exit 1; }
import base64, json, sys
for p in json.loads(base64.b64decode(json.load(open(sys.argv[1]))["payload"]))["packages"]:
    print(f"sha256:{p['sha256']} {p['file']}")
EOF
cp "$d/stable/index.json" "$CLONE/stable/index.json"; echo "$tag" >"$CLONE/stable/release"
git -C "$CLONE" add stable
git -C "$CLONE" commit -q -m "Package list for stable: $tag

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
git -C "$CLONE" push -q
rm -rf "$d"
echo "published: $url"

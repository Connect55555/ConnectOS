#!/usr/bin/env python3
"""Write and sign the update information that connectos-update reads.

    scripts/make-system-manifest.py OUT.json --key PRIVATE.pem --url URL [options] IMAGE.sfs...

    --channel stable|testing   default: stable
    --days N                   valid for N days (default 90)
    --min-build N              oldest version that can be updated directly
    --note TEXT                one line about what is new (repeat it)

Name, edition and number come from the images themselves (release.json). URL is
where the files are; documentation/OTA_UPDATES.md describes the format."""
import argparse
import hashlib
import importlib.machinery
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import time

PROJECT = pathlib.Path(__file__).resolve().parent.parent
BETA_4 = 2026122200


def load_cpkg():
    sys.dont_write_bytecode = True
    loader = importlib.machinery.SourceFileLoader("cpkg", str(PROJECT / "config/common/cpkg/cpkg"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("cpkg", loader))
    loader.exec_module(mod)
    return mod


def describe(path, a):
    def unsquashfs(*args):
        return subprocess.run(["unsquashfs", *args], check=True, capture_output=True, text=True).stdout
    r = json.loads(unsquashfs("-cat", str(path), "usr/lib/connectos/release.json"))
    size = 0
    for line in unsquashfs("-lln", str(path), "usr", "opt", "etc").splitlines():
        m = re.match(r"([-dl])\S+ \S+\s+(\d+) ", line)
        if m and m[1] != "l":       # on the disk, files take whole blocks
            size += 4096 if m[1] == "d" else -(-int(m[2]) // 4096) * 4096
    with open(path, "rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    ident = re.sub("[^a-z0-9]+", "-", f"{r['name']} {r['build']}".lower())
    return {"id": ident, "edition": r["edition"], "name": r["name"], "build": r["build"], "min_build": a.min_build, "url": a.url,
            "file": path.name, "size": path.stat().st_size, "sha256": digest, "installed_size": size,
            "date": time.strftime("%Y-%m-%d", time.gmtime()), "notes": a.note}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("images", nargs="+", type=pathlib.Path)
    ap.add_argument("--key", required=True)
    ap.add_argument("--url", required=True)
    ap.add_argument("--channel", default="stable", choices=["stable", "testing"])
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--serial", type=int)
    ap.add_argument("--min-build", type=int, default=BETA_4)
    ap.add_argument("--note", action="append", default=[])
    a = ap.parse_args()
    now = int(time.time())
    m = {"type": "connectos-system", "format": 1, "channel": a.channel, "arch": "x86_64", "serial": a.serial or now, "created": now,
         "expires": now + a.days * 86400, "releases": [describe(p, a) for p in a.images]}
    a.out.write_bytes(load_cpkg().sign_envelope(json.dumps(m, sort_keys=True).encode(), a.key))
    for r in m["releases"]:
        print(f"{r['edition']}: {r['name']}, build {r['build']}, {r['size']} bytes, {r['installed_size']} installed, sha256 {r['sha256']}")


main()

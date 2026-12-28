#!/usr/bin/env python3
"""Give a finished edition root its name and build number, and list its settings.

    scripts/write-release-info.py ROOT EDITION NAME BUILD

make-iso.sh calls this for every image. connectos-update compares the numbers
(documentation/OTA_UPDATES.md), and with the list (/etc and /opt as they are
delivered) it later knows which settings the user has changed.

    scripts/write-release-info.py --defaults ROOT > FILE

prints that list for a system that was published without it."""
import importlib.machinery
import importlib.util
import json
import os
import pathlib
import re
import sys

PROJECT = pathlib.Path(__file__).resolve().parent.parent


def updater():
    os.environ["CONNECTOS_TEST_CPKG"] = str(PROJECT / "config/common/cpkg/cpkg")
    sys.dont_write_bytecode = True
    loader = importlib.machinery.SourceFileLoader("updater", str(PROJECT / "config/common/updater/connectos-update"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("updater", loader))
    loader.exec_module(mod)
    return mod


def defaults(up, root):
    r = up.release_of(root)
    return {"edition": r["edition"], "build": r["build"], "opt": sorted(os.listdir(f"{root}/opt")),
            "etc": {p: e for p, e in sorted(up.scan(f"{root}/etc").items()) if p not in up.GENERATED}}


def main():
    up = updater()
    if sys.argv[1] == "--defaults":
        json.dump(defaults(up, sys.argv[2]), sys.stdout, separators=(",", ":"))
        return
    root, edition, name, build = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    d = pathlib.Path(root, "usr/lib/connectos")
    rel = pathlib.Path(root, "usr/lib/os-release")
    text = re.sub(r"^(BUILD_ID|VARIANT|VARIANT_ID)=.*\n", "", rel.read_text(), flags=re.M)
    version = re.search(r'^VERSION_ID="?([^"\n]+)', text, re.M)[1]
    rel.write_text(text + f'BUILD_ID="{build}"\nVARIANT="{ {"kde": "KDE", "gnome": "GNOME"}[edition]} Edition"\nVARIANT_ID={edition}\n')
    (d / "release.json").write_text(json.dumps({"edition": edition, "name": name, "version": version, "build": build}) + "\n")
    up.release_of(root)
    (d / "etc-defaults.json").write_text(json.dumps(defaults(up, root), separators=(",", ":")) + "\n")
    print(f"ConnectOS {name}, {edition}, build {build}")


main()

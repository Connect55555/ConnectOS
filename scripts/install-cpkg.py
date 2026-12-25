#!/usr/bin/env python3
"""Put cpkg, its configuration, the Software app and the list of built-in
components in a root.

    scripts/install-cpkg.py ROOT EDITION STATE-DIR...

The list (/usr/lib/cpkg/system.json) names what the system image contains, so
that packages can depend on it. It comes from the recipes that really ran:
those with a ".done" marker in one of the state directories."""
import json
import pathlib
import re
import shutil
import sys

PROJECT = pathlib.Path(__file__).resolve().parent.parent
VERSION = re.compile(r"[-_]v?(\d[A-Za-z0-9.+_]*?)(?:[.-](?:source|src|stable))?\.(?:tar|tgz|zip)\b")


def install_software_app(root):
    """The graphical installer, the same in both editions."""
    if not (root / "usr/lib/girepository-1.0/Adw-1.typelib").exists():
        sys.exit("install-cpkg: the Software app needs libadwaita, which this edition does not have")
    src = PROJECT / "config/common/software"
    for a, b, mode in [("connectos-software", "usr/bin", 0o755),
                       ("connectos-software-helper", "usr/libexec", 0o755),
                       ("style.css", "usr/share/connectos-software", 0o644),
                       ("org.connectos.software.policy", "usr/share/polkit-1/actions", 0o644),
                       ("org.connectos.Software.desktop", "usr/share/applications", 0o644),
                       ("org.connectos.Software.svg", "usr/share/icons/hicolor/scalable/apps", 0o644)]:
        dest = root / b / a
        dest.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
        shutil.copyfile(src / a, dest)
        dest.chmod(mode)


def main():
    root, edition = pathlib.Path(sys.argv[1]), sys.argv[2]
    done = {m.name.removesuffix(".done") for d in sys.argv[3:] for m in pathlib.Path(d).rglob("*.done")}
    components, unknown = {}, []
    build = PROJECT / "build"
    for d in (build / "common", build / edition, build / f"{edition}-apps"):
        for recipe in sorted(d.rglob("*.sh")):
            if recipe.stem not in done or "overrides" in recipe.parts:
                continue
            m = re.search(r"^# TARBALL=(\S+)", recipe.read_text(), re.M)
            if not m:
                continue
            name = re.sub(r"^\d+-(ch-(system|tools)-)?", "", recipe.stem).lower()
            v = VERSION.search(m[1])
            if not v:       # names like tcl8.7.1-src or icu4c-78.3-sources
                rest = re.sub("^" + re.escape(name), "", m[1], flags=re.I)
                v = re.search(r"(\d+(?:[._]\d+)+)", rest) or re.search(r"(\d+)", rest)
            if v and "20-cross" not in str(recipe) and "30-temp" not in str(recipe) and "40-chroot" not in str(recipe):
                components[name] = v[1]
            elif not v:
                unknown.append(name)
    if len(components) < 50:
        sys.exit(f"install-cpkg: only {len(components)} components found; wrong state directories?")
    src = PROJECT / "config/common/cpkg"
    for a, b, mode in [("cpkg", "usr/bin/cpkg", 0o755), ("cpkg.toml", "etc/cpkg/cpkg.toml", 0o644),
                       ("repos.d/connectos.toml", "etc/cpkg/repos.d/connectos.toml", 0o644),
                       ("keys/connectos.pem", "etc/cpkg/keys/connectos.pem", 0o644)]:
        dest = root / b
        dest.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
        shutil.copyfile(src / a, dest)
        dest.chmod(mode)
    install_software_app(root)
    lib = root / "usr/lib/cpkg"
    lib.mkdir(exist_ok=True)
    (lib / "system.json").write_text(json.dumps({"edition": edition, "components": dict(sorted(components.items()))},
                                                indent=1) + "\n")
    print(f"cpkg installed; {len(components)} built-in components" +
          (f"; no version found for: {', '.join(unknown)}" if unknown else ""))


main()

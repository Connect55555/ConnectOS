#!/usr/bin/env python3
"""Build the native packages in packages/ for the cpkg repository.

    scripts/build-packages.py [NAME...]          (as root, inside WSL)
        --root DIR      system to build against (default: the GNOME edition)
        --jobs N        packages built at the same time (default 2)

packages/NAME/package.toml describes a package (documentation/PACKAGE_FORMAT.md)
and says in [build] how to make it:

    section = "gparted"     BLFS section whose commands build it
    needs = ["gtkmm3"]      packages that must be there while building it
    icon = "usr/share/..."  picture for the software list, turned into a PNG
    drop = ["usr/bin/x"]    installed files (shell patterns) to leave out
    publish = false         only needed to build others; no package is made

packages/NAME/SECTION.sh, if present, replaces the book's commands.

Each package is built in an overlay on top of the finished system, so the
system itself is never touched. What the commands added is the package. A
package that changes or deletes a file of the system is refused, and so is one
whose programs need a library that neither the system nor its dependencies have.

Results: $WORK/packages/out/*.cpkg.tar.zst, logs in $WORK/logs/packages."""
import argparse
import concurrent.futures
import fnmatch
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tomllib

PROJECT = pathlib.Path(__file__).resolve().parent.parent
WORK = pathlib.Path(os.environ.get("WORK", "/srv/connectos"))
SOURCES = WORK / "sources"
OUT = WORK / "packages/out"
TREES = WORK / "packages/tree"
STATE = WORK / "packages/state"
LOGS = WORK / "logs/packages"
RECIPES = WORK / "packages/recipes"

# Caches and leftovers that cpkg refreshes itself or nobody needs.
IGNORE = ["etc/ld.so.cache", "etc/.pwd.lock", "etc/passwd-", "etc/group-", "etc/shadow-", "etc/gshadow-",
          "usr/share/info/dir", "usr/share/icons/*/icon-theme.cache", "usr/share/applications/mimeinfo.cache",
          "usr/share/glib-2.0/schemas/gschemas.compiled", "usr/share/mime/*", "usr/lib/gio/modules/giomodule.cache",
          "usr/lib/gdk-pixbuf-2.0/*/loaders.cache", "usr/lib/gtk-*/*/immodules.cache",
          "usr/share/gtk-doc/*", "*.la", "var/cache/*", "var/log/*", "var/lib/systemd/*", "root/*", "tmp/*", "run/*",
          "sources/*", "connectos-build/*", "dev/*", "proc/*", "sys/*", "usr/lib/python3*/__pycache__/*"]
KEEP_MIME = "usr/share/mime/packages/*"

INSIDE = r"""
set -e
mount --make-rprivate /
mount -t overlay overlay -o "lowerdir=$LOWER,upperdir=$T/upper,workdir=$T/work" "$T/root"
mount -t proc proc "$T/root/proc"
mount --rbind /dev "$T/root/dev"
mount -t tmpfs tmpfs "$T/root/tmp"
mount -t tmpfs tmpfs "$T/root/run"
mkdir -p "$T/root/sources" "$T/root/connectos-build/config" "$T/root/run/lock"
mount --bind "$T/src" "$T/root/sources"
mount -t tmpfs tmpfs "$T/root/connectos-build"
mkdir "$T/root/connectos-build/config"
mount --bind -o ro "$PROJECT/config" "$T/root/connectos-build/config"
install -m755 "$PROJECT/scripts/lib/run-recipe.sh" "$T/root/connectos-build/"
install -m644 "$RECIPE" "$T/root/connectos-build/recipe.sh"
chroot "$T/root" /usr/sbin/ldconfig
exec chroot "$T/root" /usr/bin/env -i HOME=/root TERM=dumb PATH=/usr/bin:/usr/sbin MAKEFLAGS="-j$JOBS" \
  CONNECTOS_NINJA_JOBS="$JOBS" /bin/bash --noprofile --norc /connectos-build/run-recipe.sh /connectos-build/recipe.sh /sources
"""


class Fail(Exception):
    pass


def generator():
    spec = importlib.util.spec_from_file_location("blfs_generate", PROJECT / "scripts/blfs-generate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    secs = {s["id"]: s for s in json.loads((WORK / "book/blfs-sections.json").read_text())}
    return mod, secs


def ignored(p):
    return not fnmatch.fnmatch(p, KEEP_MIME) and any(fnmatch.fnmatch(p, g) for g in IGNORE)


class Package:
    def __init__(self, d, gen, secs):
        self.dir, self.name = d, d.name
        meta = tomllib.loads((d / "package.toml").read_text())
        self.build = meta.pop("build")
        self.meta = meta
        if meta["name"] != self.name:
            raise Fail(f"{self.name}: package.toml says name = {meta['name']!r}")
        sid = self.build["section"]
        if sid not in secs:
            raise Fail(f"{self.name}: the book has no section {sid!r}")
        self.recipe = RECIPES / f"{self.name}.sh"
        over = d if (d / f"{sid}.sh").exists() else PROJECT / "build/common/blfs/overrides"
        gen.write_recipe(str(self.recipe), secs[sid], str(over))
        text = self.recipe.read_text()
        self.sources = [u.split("?")[0].rsplit("/", 1)[-1] for u in re.findall(r"^# SOURCE=(\S+)", text, re.M)]
        self.needs = self.build.get("needs", [])
        self.tree = TREES / self.name

    def closure(self, pkgs, seen=None):
        """Packages to have around while building, nearest first."""
        seen = {} if seen is None else seen
        for n in self.needs:
            if n not in pkgs:
                raise Fail(f"{self.name} needs {n}, which packages/ does not have")
            if n not in seen:
                seen[n] = pkgs[n]
                pkgs[n].closure(pkgs, seen)
        return seen

    def runtime(self, pkgs, seen=None):
        """Packages cpkg would install with this one."""
        seen = set() if seen is None else seen
        for d in self.meta.get("depends", []):
            n = re.match(r"[a-z0-9+._-]+", d)[0]
            if n in pkgs and n not in seen:
                seen.add(n)
                pkgs[n].runtime(pkgs, seen)
        return seen

    def stamp(self, pkgs):
        h = hashlib.sha256()
        for f in [self.recipe, *sorted(self.dir.iterdir()), pathlib.Path(__file__), PROJECT / "config/common/cpkg/cpkg"]:
            h.update(f.read_bytes())
        for n, p in sorted(self.closure(pkgs).items()):
            h.update(n.encode() + p.recipe.read_bytes())
        return h.hexdigest()


def collect(pkg, upper, root, log):
    """Copy what the build added from the overlay to the package's own tree."""
    shutil.rmtree(pkg.tree, ignore_errors=True)
    pkg.tree.mkdir(parents=True)
    drop, unused = pkg.build.get("drop", []), set(pkg.build.get("drop", []))
    problems = []
    for d, subs, files in os.walk(upper):
        rel_d = os.path.relpath(d, upper)
        for n in sorted(files + [s for s in subs if os.path.islink(os.path.join(d, s))]):
            src = os.path.join(d, n)
            rel = os.path.normpath(os.path.join(rel_d, n))
            st = os.lstat(src)
            hit = [g for g in drop if fnmatch.fnmatch(rel, g)]
            unused -= set(hit)
            if hit or ignored(rel):
                continue
            if stat.S_ISCHR(st.st_mode) and st.st_rdev == 0:
                problems.append(f"deletes /{rel}")
                continue
            if os.path.lexists(os.path.join(root, rel)):
                problems.append(f"changes /{rel}")
                continue
            dest = pkg.tree / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest, follow_symlinks=False)
    if unused:
        problems.append(f"'drop' patterns that match nothing: {', '.join(sorted(unused))}")
    if problems:
        raise Fail(f"{pkg.name}: the build " + "; ".join(problems[:15]))
    for d, _, _ in os.walk(pkg.tree):
        os.chmod(d, 0o755)


def elf_files(tree):
    for d, _, files in os.walk(tree):
        for n in files:
            p = os.path.join(d, n)
            if not os.path.islink(p):
                with open(p, "rb") as f:
                    if f.read(4) == b"\x7fELF":
                        yield p


def strip_and_check(pkg, pkgs, root):
    have = {n for n in pkg.runtime(pkgs)}
    where = {}
    for name, tree in [("", root), *((n, pkgs[n].tree) for n in have), ("", pkg.tree)]:
        for d, _, files in os.walk(os.path.join(tree, "usr/lib")):
            for f in files:
                if ".so" in f:
                    where[f] = name
    missing = {}
    for p in elf_files(pkg.tree):
        os.chmod(p, stat.S_IMODE(os.stat(p).st_mode) | 0o200)
        subprocess.run(["strip", "--strip-unneeded", p], check=False, stderr=subprocess.DEVNULL)
        r = subprocess.run(["readelf", "-dW", p], capture_output=True, text=True).stdout
        for so in re.findall(r"\(NEEDED\).*\[(.+?)\]", r):
            if so not in where:
                missing.setdefault(so, os.path.relpath(p, pkg.tree))
    if missing:
        raise Fail(f"{pkg.name}: libraries that neither the system nor 'depends' provides: "
                   + ", ".join(f"{s} (for /{f})" for s, f in sorted(missing.items())))
    # Static libraries are of no use to anyone here.
    for a in list(pkg.tree.rglob("*.a")):
        a.unlink()


def make_icon(pkg, t, root):
    want = pkg.build.get("icon")
    if not want:
        return []
    src = pkg.tree / want
    if not src.is_file():
        raise Fail(f"{pkg.name}: no icon /{want}")
    png = t / "icon.png"
    if src.suffix == ".svg":
        with open(src, "rb") as i, open(png, "wb") as o:
            subprocess.run(["chroot", root, "/usr/bin/rsvg-convert", "-w", "128", "-h", "128", "--keep-aspect-ratio"],
                           stdin=i, stdout=o, check=True)
    else:
        shutil.copyfile(src, png)
    return ["--icon", str(png)]


def build(pkg, pkgs, root, jobs):
    stamp = STATE / pkg.name
    key = pkg.stamp(pkgs)
    if stamp.exists() and stamp.read_text() == key and pkg.tree.is_dir():
        return "unchanged"
    stamp.unlink(missing_ok=True)
    t = WORK / "packages/work" / pkg.name
    shutil.rmtree(t, ignore_errors=True)
    for d in ("upper", "work", "root", "src"):
        (t / d).mkdir(parents=True)
    for s in pkg.sources:
        shutil.copy2(SOURCES / s, t / "src" / s)
    log = LOGS / f"{pkg.name}.log"
    lower = ":".join([*(str(p.tree) for p in pkg.closure(pkgs).values()), root])
    with open(log, "w") as f:
        rc = subprocess.run(["unshare", "--mount", "--pid", "--fork", "bash", "-c", INSIDE], stdout=f, stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL,
                            env={**os.environ, "T": str(t), "LOWER": lower, "PROJECT": str(PROJECT),
                                 "RECIPE": str(pkg.recipe), "JOBS": str(jobs)}).returncode
    if rc:
        tail = "\n    ".join(log.read_text(errors="replace").splitlines()[-25:])
        raise Fail(f"{pkg.name}: build failed (exit {rc}), {log}:\n    {tail}")
    collect(pkg, str(t / "upper"), root, log)
    strip_and_check(pkg, pkgs, root)
    if not pkg.build.get("publish", True):
        shutil.rmtree(t)
        stamp.write_text(key)
        return "built (not published)"
    meta = t / "package.toml"
    meta.write_text("".join(f"{k} = {json.dumps(v)}\n" for k, v in pkg.meta.items()))
    for old in OUT.glob(f"{pkg.name}-*.cpkg.tar.zst"):
        if re.match(re.escape(pkg.name) + r"-[^-]+-\d+-[^-]+\.cpkg\.tar\.zst\Z", old.name):
            old.unlink()
    # The system's own Python: packages are compressed with its zstd module.
    subprocess.run(["unshare", "--mount", "bash", "-ec",
                    'mount --make-rprivate /; mount --bind "$1" "$2/mnt"; '
                    'install -m755 "$3" "$1/cpkg-tool"; shift 3; exec chroot "$1" /usr/bin/python3 -I /mnt/cpkg-tool "${@:2}"',
                    "x", str(WORK / "packages"), root, str(PROJECT / "config/common/cpkg/cpkg"), root,
                    "build", f"/mnt/work/{pkg.name}/package.toml", f"/mnt/tree/{pkg.name}", "-o", "/mnt/out",
                    *(x.replace(str(WORK / "packages"), "/mnt") for x in make_icon(pkg, t, root))], check=True,
                   stdout=subprocess.DEVNULL)
    shutil.rmtree(t)
    stamp.write_text(key)
    return "built"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--root", default=str(WORK / "editions/gnome/rootfs"))
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    if os.geteuid():
        sys.exit("run as root")
    for d in (OUT, TREES, STATE, LOGS, RECIPES):
        d.mkdir(parents=True, exist_ok=True)
    gen, secs = generator()
    pkgs = {d.name: Package(d, gen, secs) for d in sorted((PROJECT / "packages").iterdir()) if (d / "package.toml").exists()}
    want = {}
    for n in a.names or pkgs:
        if n not in pkgs:
            sys.exit(f"no package {n} in packages/")
        want |= {n: pkgs[n], **pkgs[n].closure(pkgs), **{m: pkgs[m] for m in pkgs[n].runtime(pkgs)}}
    for p in list(want.values()):
        want |= p.closure(pkgs)
    # Sources, checked against the book's checksums.
    r = subprocess.run(["bash", PROJECT / "scripts/fetch-blfs-sources.sh", *(str(p.recipe) for p in want.values())])
    if r.returncode:
        sys.exit("some sources are missing")
    each = max(1, (os.cpu_count() or 2) // a.jobs)
    done, failed, running = set(), {}, {}
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        while len(done) + len(failed) < len(want):
            for n, p in want.items():
                if n in done or n in failed or n in running.values():
                    continue
                before = {*p.closure(pkgs), *p.runtime(pkgs)}
                if before & set(failed):
                    failed[n] = "not built, because it needs " + ", ".join(before & set(failed))
                    print(f"[skip] {n}", flush=True)
                elif before <= done and len(running) < a.jobs:
                    running[ex.submit(build, p, pkgs, a.root, each)] = n
            if not running:
                continue
            for f in concurrent.futures.wait(running, return_when=concurrent.futures.FIRST_COMPLETED).done:
                n = running.pop(f)
                try:
                    print(f"[ ok ] {n}: {f.result()}", flush=True)
                    done.add(n)
                except (Fail, OSError, subprocess.CalledProcessError) as e:
                    failed[n] = str(e)
                    print(f"[FAIL] {e}", flush=True)
    print(f"{len(done)} of {len(want)} packages ready in {OUT}")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()

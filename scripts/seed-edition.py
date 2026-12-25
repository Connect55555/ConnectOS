#!/usr/bin/env python3
"""Start an edition from the shared core of one that is already built.

usage: seed-edition.py FROM TO [--dry-run]        (as root; e.g. gnome kde)

Both editions use the same common OS, foundation and extras. Instead of compiling
those again, this copies the very files from the FROM edition, and also the
programs further up whose recipe is the same, word for word, in both editions.

Which recipe a file came from is read off its change time (ctime), which nothing
can set back: it lies between the ".done" markers of two recipes. Files that
FROM's own recipes changed are not copied, and caches are made anew.

Refuses to touch an edition root that exists. At the end every program and
library in the new root is checked: each library it needs must be there.
"""
import bisect
import concurrent.futures
import os
import re
import shutil
import stat
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
WORK = os.environ.get("CONNECTOS_WORK", "/srv/connectos")
BASE = f"{WORK}/rootfs"
SHARED = ("foundation", "extras")
RECIPES = {"foundation": "build/common/blfs/foundation", "extras": "build/common/extras",
           "desktop": "build/{}", "apps": "build/{}-apps"}
# Not part of the system: the build's own folders and mount points.
OUTSIDE = {"/sources", "/connectos-build", "/proc", "/sys", "/dev", "/run", "/tmp"}
# Made from the files of all installed packages, so each edition makes its own.
CACHES = re.compile(
    r"/etc/ld\.so\.cache|/var/cache/.*|/usr/share/info/dir|.*/perllocal\.pod|.*/icon-theme\.cache|"
    r"/usr/share/glib-2\.0/schemas/gschemas\.compiled|/usr/lib/gio/modules/giomodule\.cache|"
    r"/usr/share/applications/mimeinfo\.cache|/usr/lib/gdk-pixbuf-2\.0/.*/loaders\.cache|"
    r"/usr/lib/gtk-3\.0/.*/immodules\.cache|/usr/share/mime/(?!packages/).*|/etc/udev/hwdb\.bin|"
    r"/usr/lib/udev/hwdb\.bin|/usr/share/fonts/.*/(fonts\.(dir|scale)|\.uuid)|.*/__pycache__/.*")
ACCOUNTS = ("passwd", "group", "shadow", "gshadow")


def die(msg):
    sys.exit(f"seed-edition: ERROR: {msg}")


def recipes(layer, ed):
    d = os.path.join(PROJECT, RECIPES[layer].format(ed))
    return {f[:-3]: open(os.path.join(d, f)).read() for f in sorted(os.listdir(d)) if f.endswith(".sh")}


def plain(name):
    return re.sub(r"^\d+[a-z]?-", "", name)


def chroot(root, *cmd):
    # In a mount name space of its own, so that /proc is gone again afterwards.
    subprocess.run(["unshare", "-m", "sh", "-c", 'mount -t proc proc "$0/proc" && exec chroot "$0" "$@"', root,
                    "/usr/bin/env", "-i", "PATH=/usr/bin:/usr/sbin", "LC_ALL=C.UTF-8", *cmd],
                   check=True, stdout=subprocess.DEVNULL)


def tree(root):
    """(path, lstat, is_dir) of everything in a root."""
    for dp, ds, fs in os.walk(root):
        rel = dp[len(root):]
        ds[:] = [d for d in ds if f"{rel}/{d}" not in OUTSIDE]
        for n in ds + fs:
            s = os.lstat(f"{dp}/{n}")
            yield f"{rel}/{n}", s, stat.S_ISDIR(s.st_mode)


def missing_libraries(root):
    """(file, library) pairs that the dynamic linker would not find."""
    have, need = set(), []
    for p, s, is_dir in tree(root):
        if is_dir or not re.search(r"\.so(\.|$)", p) and not s.st_mode & 0o111:
            continue
        have.add(os.path.basename(p))
        if stat.S_ISREG(s.st_mode):
            with open(root + p, "rb") as f:
                if f.read(4) == b"\x7fELF":
                    need.append(root + p)
    out = []
    for i in range(0, len(need), 400):
        r = subprocess.run(["readelf", "-dW", *need[i:i + 400]], capture_output=True, text=True, errors="replace")
        cur = need[i]
        for line in r.stdout.split("\n"):
            if line.startswith("File: "):
                cur = line[6:]
            elif "(NEEDED)" in line:
                lib = line.split("[")[1].rstrip("]")
                if lib not in have:
                    out.append((cur[len(root):], lib))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    dry = "--dry-run" in sys.argv
    if len(args) != 2 or os.getuid() != 0:
        sys.exit(__doc__)
    old, new = args
    src, dst = f"{WORK}/editions/{old}/rootfs", f"{WORK}/editions/{new}/rootfs"
    ost, nst = f"{WORK}/state/edition-{old}", f"{WORK}/state/edition-{new}"
    if not os.path.exists(f"{ost}/complete"):
        die(f"the {old} edition is not complete")
    if os.path.lexists(dst) or os.path.exists(nst):
        die(f"the {new} edition was already started ({dst} or {nst} exists)")

    marks = [(os.stat(f"{ost}/{s}.done").st_mtime, s, s) for s in ("rootfs", "branding", "config")]
    built = {}
    for layer in RECIPES:
        for name in recipes(layer, old):
            m = f"{ost}/{layer}/{name}.done"
            if not os.path.exists(m):
                die(f"{layer}/{name} was not built in the {old} edition")
            marks.append((os.stat(m).st_mtime, layer, name))
            built[layer, name] = True
    marks.sort()
    times = [m[0] for m in marks]
    last_shared = max(i for i, m in enumerate(marks) if m[1] in SHARED)
    if any(m[1] not in SHARED + ("rootfs",) for m in marks[:last_shared]):
        die(f"the shared layers of the {old} edition were not built in one go; they cannot be told apart")

    # Recipes above the shared layers that both editions have, word for word.
    theirs = {plain(n): (layer, n, t) for layer in ("desktop", "apps") for n, t in recipes(layer, old).items()}
    reuse = {}
    for layer in ("desktop", "apps"):
        for n, t in recipes(layer, new).items():
            o = theirs.get(plain(n))
            if o and o[2] == t and plain(n) != "qt6":       # Qt: KDE needs more parts of it
                reuse[o[0], o[1]] = (layer, n)

    base = {p for p, _, _ in tree(BASE)}
    take, count, seen, files = [], {}, set(), {}
    for p, s, is_dir in tree(src):
        seen.add(p)
        i = bisect.bisect_left(times, s.st_ctime)
        who = marks[i][1:] if i < len(marks) else ("later", "later")
        if CACHES.fullmatch(p) or p[5:].rstrip("-") in ACCOUNTS and p.startswith("/etc/"):
            continue
        # A folder's own time says when something was last put in it. Only empty
        # ones count here; the others come along with their files.
        if is_dir and os.listdir(src + p):
            continue
        if who[0] in SHARED or (who in reuse and p not in base):
            take.append(p)
            count[who] = count.get(who, 0) + 1
            if who in reuse:
                files.setdefault(who, []).append(p)
    # It also sets the permissions of sudo's rule, which looks like a change.
    if "/etc/sudoers.d/00-sudo" not in take:
        take.append("/etc/sudoers.d/00-sudo")
    # The browser's own files were packed again after the recipe had run.
    omni = "/usr/lib/connectos-browser/browser/omni.ja"
    if any(plain(n) == "firefox" for _, n in reuse) and omni not in take:
        take.append(omni)
    # The configuration step hides the toolkits' demo programs from the menu.
    # They belong to the foundation, and every edition wants them hidden.
    for f in sorted(os.listdir(f"{src}/usr/share/applications")):
        p = f"/usr/share/applications/{f}"
        if re.match(r"(org\.gtk\.|gtk3-)", f) and p not in take:
            take.append(p)
    gone = sorted((p for p in base - seen if not CACHES.fullmatch(p)), reverse=True)
    for n in reuse:
        if n not in count:
            print(f"  note: no files found for {n[1]}")

    # What the shared recipes say they installed must be there.
    chosen, lost = set(take), {}
    for name in recipes("foundation", old):
        path = f"{WORK}/logs/edition-{old}/foundation/{name}.log"
        if not os.path.exists(path):
            print(f"  no log of {name}: cannot compare its files")
            continue
        log = open(path, errors="replace").read()
        said = {os.path.normpath(p) for p in re.findall(r"^-- (?:Installing|Up-to-date): (/\S+)$", log, re.M)}
        said |= {os.path.normpath(f"{d}/{os.path.basename(f)}")
                 for f, d in re.findall(r"^Installing (\S+) to (/\S+)$", log, re.M)}
        for p in said:
            if os.path.isdir(src + p) and not os.path.islink(src + p) or CACHES.fullmatch(p):
                continue
            real = os.path.realpath(src + os.path.dirname(p))[len(src):] + "/" + os.path.basename(p)
            if os.path.lexists(src + real) and real not in chosen and real not in base:
                lost.setdefault(name, []).append(real)
    for name, ps in lost.items():
        print(f"  changed after {name}: {len(ps)}: {' '.join(sorted(ps)[:6])}")

    shared = sum(c for w, c in count.items() if w[0] in SHARED)
    print(f"{shared} files of the shared layers, {len(take) - shared} of {len(reuse)} reused recipes: "
          + ", ".join(plain(n) for _, n in reuse))
    print(f"{len(gone)} files of the common OS that the foundation removed: {gone[:8]}")
    # Accounts: all but those that the old edition's own recipes made.
    made = lambda layers: {m for l in layers for t in recipes(l, old).values()
                           for m in re.findall(r"^.*\b(?:groupadd|useradd)\b.*?(\S+)\s*(?:&&)?$",
                                               t.replace("\\\n", " "), re.M)}
    own = made(("desktop", "apps")) - made(("foundation",))
    print("accounts left out:", " ".join(sorted(own)) or "none")
    if dry:
        return

    os.makedirs(dst)
    subprocess.run(["cp", "-a", "--reflink=auto", f"{BASE}/.", dst], check=True)
    for p in gone:
        if os.path.isdir(dst + p) and not os.path.islink(dst + p):
            if not os.listdir(dst + p):
                os.rmdir(dst + p)
        elif os.path.lexists(dst + p):
            os.remove(dst + p)
    subprocess.run(["rsync", "-aHAX", "--from0", "--files-from=-", src + "/", dst + "/"],
                   input="\0".join(p[1:] for p in take).encode("utf-8", "surrogateescape"), check=True)
    for f in ACCOUNTS:
        lines = [l for l in open(f"{src}/etc/{f}") if l.split(":")[0] not in own]
        if f in ("group", "gshadow"):
            lines = [":".join(l.rstrip("\n").split(":")[:3] +
                              [",".join(u for u in l.rstrip("\n").split(":")[3].split(",") if u not in own)]) + "\n"
                     for l in lines]
        shutil.copystat(f"{src}/etc/{f}", f"{dst}/etc/{f}")
        with open(f"{dst}/etc/{f}", "w") as o:
            o.writelines(lines)
        s = os.stat(f"{src}/etc/{f}")
        os.chown(f"{dst}/etc/{f}", s.st_uid, s.st_gid)
        os.chmod(f"{dst}/etc/{f}", stat.S_IMODE(s.st_mode))
    chroot(dst, "/usr/sbin/pwck", "-r", "-q")

    # This folder holds nothing but its cache (glycin loads the pictures).
    os.makedirs(f"{dst}/usr/lib/gdk-pixbuf-2.0/2.10.0", exist_ok=True)
    chroot(dst, "ldconfig")
    chroot(dst, "glib-compile-schemas", "/usr/share/glib-2.0/schemas")
    chroot(dst, "gio-querymodules", "/usr/lib/gio/modules")
    chroot(dst, "gdk-pixbuf-query-loaders", "--update-cache")
    chroot(dst, "gtk-query-immodules-3.0", "--update-cache")
    chroot(dst, "update-mime-database", "/usr/share/mime")
    chroot(dst, "update-desktop-database", "-q", "/usr/share/applications")
    chroot(dst, "gtk-update-icon-cache", "-qtf", "/usr/share/icons/hicolor")
    chroot(dst, "systemd-hwdb", "update")
    chroot(dst, "fc-cache", "-f")
    chroot(dst, "sh", "-c", "cd /usr/share/info && rm -f dir && for f in *.info*; do install-info $f dir 2>/dev/null; done; true")

    # Compare with the old edition: what was unresolved there is not our doing.
    with concurrent.futures.ThreadPoolExecutor() as pool:
        before, after = pool.map(missing_libraries, (src, dst))
    bad = [x for x in after if x not in set(before)]
    for p, lib in bad:
        print(f"  {p} needs {lib}, which is not in the new root")
    broken = {marks[bisect.bisect_left(times, os.lstat(src + p).st_ctime)][1:] for p, _ in bad}
    if any(w[0] in SHARED for w in broken):
        die("the shared core is incomplete")

    for w in SHARED:
        os.makedirs(f"{nst}/{w}")
        for name in recipes(w, new):
            open(f"{nst}/{w}/{name}.done", "w").close()
        open(f"{nst}/{w}.done", "w").close()
    open(f"{nst}/rootfs.done", "w").close()
    with open(f"{nst}/history", "w") as h:
        h.write(f"foundation, extras: files taken from the {old} edition\n")
        for o, (layer, name) in reuse.items():
            if o in broken:
                for p in files[o]:
                    if not os.path.isdir(dst + p) or os.path.islink(dst + p):
                        os.remove(dst + p)
                print(f"  {name}: files taken out again, to be built here (libraries above)")
                continue
            os.makedirs(f"{nst}/{layer}", exist_ok=True)
            open(f"{nst}/{layer}/{name}.done", "w").close()
            h.write(f"{layer} {name} taken from the {old} edition\n")
    print(f"ready: {dst}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""cpkg tests. Run through tests/cpkg-test.sh, never on a normal system."""
import base64
import http.server
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time

W = "/tmp/w"
REPO = f"{W}/repo/stable"
ROOT = f"{W}/root"
results = []


def run(*args, ok=True, root=ROOT, env=None):
    r = subprocess.run(["/usr/bin/cpkg", "--root", root, "-y", *args], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, env={**os.environ, **(env or {})})
    text = r.stdout + r.stderr
    if "Traceback" in text:
        raise AssertionError("cpkg crashed:\n" + text)
    if ok is not None and (r.returncode == 0) != ok:
        raise AssertionError(f"cpkg {' '.join(args)}: exit {r.returncode}\n{text}")
    return text


def expect(cond, why=""):
    if not cond:
        raise AssertionError(why)


def has(text, *words):
    for w in words:
        expect(w in text, f"{w!r} not in:\n{text}")


def build(name, version, files, outdir=None, **meta):
    d = f"{W}/dest"
    shutil.rmtree(d, ignore_errors=True)
    for p, c in files.items():
        os.makedirs(os.path.dirname(f"{d}/{p}"), exist_ok=True)
        if isinstance(c, tuple):
            os.symlink(c[0], f"{d}/{p}")
        else:
            with open(f"{d}/{p}", "wb") as f:
                f.write(c if isinstance(c, bytes) else c.encode())
            os.chmod(f"{d}/{p}", 0o755 if "/bin/" in p else 0o644)
    with open(f"{W}/meta.toml", "w") as f:
        for k, v in {"name": name, "version": version, "description": f"test {name}", **meta}.items():
            f.write(f"{k} = {json.dumps(v)}\n")
    return run("build", f"{W}/meta.toml", d, "-o", outdir or f"{REPO}/packages").strip()


serial = 100


def index(key="key", ser=None, days="30", **kw):
    global serial
    serial += 1
    run("repo", "index", REPO, "--name", "main", "--channel", kw.get("channel", "stable"),
        "--key", f"{W}/{key}.pem", "--serial", str(ser or serial), "--days", days)


def read(p):
    with open(f"{ROOT}/{p}") as f:
        return f.read()


def exists(p):
    return os.path.lexists(f"{ROOT}/{p}")


def tree():
    """Everything in the root with contents, except cpkg's own caches."""
    res = {}
    for d, ds, fs in os.walk(ROOT):
        for n in ds + fs:
            p = os.path.join(d, n)
            rel = os.path.relpath(p, ROOT)
            if rel.startswith("var/cache/cpkg") or rel == "var/lib/cpkg/lock":
                continue
            st = os.lstat(p)
            res[rel] = (st.st_mode, os.readlink(p) if os.path.islink(p) else
                        open(p, "rb").read() if os.path.isfile(p) else None)
    return res


# A small web server that can misbehave on request.
class Handler(http.server.BaseHTTPRequestHandler):
    cut = 0             # close the connection after this many bytes, this many times
    cuts = 0
    ranges = []
    slow = False

    def do_GET(self):
        path = f"{W}/repo" + self.path
        if self.path.startswith("/away/"):
            self.send_response(302)
            self.send_header("Location", "http://example.com/x")
            self.end_headers()
            return
        if not os.path.isfile(path):
            self.send_error(404)
            return
        data = open(path, "rb").read()
        start = 0
        if "Range" in self.headers:
            start = int(self.headers["Range"][6:-1])
            Handler.ranges.append(start)
        self.send_response(206 if start else 200)
        self.send_header("Content-Length", str(len(data) - start))
        self.end_headers()
        body = data[start:]
        if Handler.cuts and path.endswith(".zst"):
            Handler.cuts -= 1
            body = body[:Handler.cut]
        if Handler.slow and path.endswith(".zst"):
            for i in range(0, len(body), 20000):
                self.wfile.write(body[i:i + 20000])
                time.sleep(0.05)
            return
        self.wfile.write(body)

    def handle(self):
        try:
            super().handle()
        except ConnectionError:         # the client was stopped on purpose
            pass

    def log_message(self, *a):
        pass


def fresh_root():
    shutil.rmtree(ROOT, ignore_errors=True)
    for d in ("usr/bin", "usr/lib/cpkg", "etc/cpkg/repos.d", "etc/cpkg/keys", "var/lib"):
        os.makedirs(f"{ROOT}/{d}")
    os.symlink("usr/bin", f"{ROOT}/bin")
    with open(f"{ROOT}/usr/lib/os-release", "w") as f:
        f.write('NAME="ConnectOS"\nVERSION_ID="0.1.0"\n')
    with open(f"{ROOT}/usr/lib/cpkg/system.json", "w") as f:
        json.dump({"components": {"glibc": "2.44", "gtk4": "4.22.1"}}, f)
    with open(f"{ROOT}/usr/bin/bash", "w") as f:
        f.write("system shell")
    shutil.copy(f"{W}/key.pub", f"{ROOT}/etc/cpkg/keys/main.pem")
    repo_conf()


def repo_conf(url=None, name="main", **kw):
    c = {"name": "main", "url": url or f"http://127.0.0.1:{PORT}/{{channel}}", "keys": ["/etc/cpkg/keys/main.pem"], **kw}
    with open(f"{ROOT}/etc/cpkg/repos.d/{name}.toml", "w") as f:
        for k, v in c.items():
            f.write(f"{k} = {json.dumps(v)}\n")


BIG = os.urandom(3_000_000)


def setup():
    """A repository and an empty system; built once, then copied for each test."""
    shutil.rmtree(REPO, ignore_errors=True)
    if os.path.isdir(f"{W}/pristine"):
        shutil.rmtree(ROOT)
        subprocess.run(["cp", "-a", f"{W}/pristine/stable", REPO], check=True)
        subprocess.run(["cp", "-a", f"{W}/pristine/root", ROOT], check=True)
        return
    os.makedirs(f"{REPO}/packages")
    build("libhello", "1.0", {"usr/lib/libhello.so.1": "lib one", "usr/lib/libhello.so": ("libhello.so.1",)}, depends=["glibc>=2.40"])
    build("hello", "1.0", {"usr/bin/hello": "v1", "etc/hello.conf": "color=blue\n", "usr/share/hello/old.txt": "old"},
          depends=["libhello>=1.0", "gtk4>=4.10"], category="Utility")
    build("big", "1.0", {"usr/share/big.bin": BIG})
    build("other", "1.0", {"usr/bin/other": "x"}, conflicts=["hello"])
    build("clash", "1.0", {"usr/bin/hello": "mine"})
    build("overwrites-system", "1.0", {"usr/bin/bash": "evil"})
    build("impossible", "1.0", {"usr/bin/impossible": "x"}, depends=["not-there>=3"])
    build("needs-newer", "1.0", {"usr/bin/nn": "x"}, depends=["connectos>=9.0"])
    index()
    fresh_root()
    run("update")
    os.mkdir(f"{W}/pristine")
    subprocess.run(["cp", "-a", REPO, ROOT, f"{W}/pristine/"], check=True)


def test(fn):
    setup()
    Handler.cuts, Handler.slow, Handler.ranges = 0, False, []
    try:
        fn()
        results.append((True, fn.__doc__, ""))
        print(f"[PASS] {fn.__doc__}", flush=True)
    except Exception as e:
        results.append((False, fn.__doc__, str(e)))
        print(f"[FAIL] {fn.__doc__}\n       {type(e).__name__}: {e}", flush=True)


def t_install():
    """install a package and its dependency; list, info, files, owns, verify"""
    has(run("install", "hello"), "libhello 1.0-1  [dependency]", "Done")
    expect(read("usr/bin/hello") == "v1" and os.stat(f"{ROOT}/usr/bin/hello").st_mode & 0o777 == 0o755)
    expect(os.readlink(f"{ROOT}/usr/lib/libhello.so") == "libhello.so.1")
    has(run("list"), "hello 1.0-1", "libhello 1.0-1")
    has(run("info", "hello"), "libhello>=1.0", "Installed:   1.0-1", "main")
    has(run("files", "hello"), "/usr/bin/hello")
    has(run("owns", "/usr/bin/hello"), "hello")
    has(run("owns", "/bin/hello"), "/usr/bin/hello: hello")
    has(run("verify"), "intact")


def t_verify():
    """verify reports a damaged file"""
    run("install", "hello")
    with open(f"{ROOT}/usr/bin/hello", "w") as f:
        f.write("changed")
    has(run("verify", ok=False), "/usr/bin/hello is changed")


def t_search():
    """search finds names and descriptions; an unknown word finds nothing"""
    has(run("search", "hello"), "libhello", "hello 1.0-1")
    has(run("search", "zzz"), "Nothing found")


def t_builtin():
    """a package that is part of the system is not offered, and not installed"""
    build("gtk4", "99.0", {"usr/share/gtk4-again": "x"})
    index()
    run("update")
    has(run("search", "gtk4-again"), "Nothing found")
    expect("gtk4 99.0" not in run("search", "gtk4") + run("list", "--available"), "it is offered")
    has(run("install", "gtk4", ok=False), "part of the ConnectOS system")


def t_remove():
    """remove and autoremove leave nothing behind; needed packages are kept"""
    before = tree()
    run("install", "hello")
    has(run("remove", "libhello", ok=False), "hello needs libhello")
    run("remove", "hello")
    has(run("autoremove"), "libhello")
    has(run("autoremove"), "Nothing to remove")
    after = tree()
    expect(before == after, f"left over: {set(after) ^ set(before)}")


def t_manual():
    """a dependency later installed by name is no longer autoremoved"""
    run("install", "hello")
    run("install", "libhello")
    run("remove", "hello")
    has(run("autoremove"), "Nothing to remove")


def t_upgrade():
    """upgrade replaces files, removes old ones, and keeps changed configuration"""
    run("install", "hello")
    with open(f"{ROOT}/etc/hello.conf", "w") as f:
        f.write("color=red\n")
    build("hello", "1.1", {"usr/bin/hello": "v2", "etc/hello.conf": "color=blue\nsize=1\n"}, depends=["libhello>=1.2"])
    build("libhello", "1.2", {"usr/lib/libhello.so.1": "lib two"}, depends=["glibc>=2.40"])
    index()
    has(run("update"), "2 upgrades available")
    has(run("upgrade"), "hello 1.1-1  (from 1.0-1)", "/etc/hello.conf was changed by you")
    expect(read("usr/bin/hello") == "v2" and read("usr/lib/libhello.so.1") == "lib two")
    expect(read("etc/hello.conf") == "color=red\n" and "size=1" in read("etc/hello.conf.cpkgnew"))
    expect(not exists("usr/share/hello") and not exists("usr/lib/libhello.so"), "old files remain")
    has(run("upgrade"), "Nothing to do")
    has(run("remove", "hello"), "cpkgsave")
    expect(read("etc/hello.conf.cpkgsave") == "color=red\n" and not exists("etc/hello.conf"))


def t_upgrade_breaks():
    """an upgrade that would break another installed package is refused"""
    build("user", "1.0", {"usr/bin/user": "x"}, depends=["libhello<2"])
    index()
    run("update")
    run("install", "user")
    build("libhello", "2.0", {"usr/lib/libhello.so.2": "lib"})
    index()
    run("update")
    before = tree()
    has(run("upgrade", ok=False), "user 1.0-1 needs libhello<2")
    expect(tree() == before)


def t_unavailable():
    """unknown packages, unmet dependencies and a too old system are explained"""
    before = tree()
    has(run("install", "nonsense", ok=False), "nonsense not found")
    has(run("install", "hello=7", ok=False), "newest is 1.0-1")
    has(run("install", "impossible", ok=False), "needs not-there>=3, which no repository offers")
    has(run("install", "needs-newer", ok=False), "needs connectos>=9.0")
    has(run("install", "glibc", ok=False), "part of the ConnectOS system")
    has(run("remove", "gtk4", ok=False), "part of the ConnectOS system")
    has(run("remove", "hello", ok=False), "not installed")
    expect(tree() == before)


def t_conflicts():
    """conflicting packages, clashing files and system files are refused"""
    run("install", "hello")
    before = tree()
    has(run("install", "other", ok=False), "conflicts with hello")
    has(run("install", "clash", ok=False), "/usr/bin/hello of clash 1.0-1 belongs to hello")
    has(run("install", "overwrites-system", ok=False), "/usr/bin/bash already exists")
    expect(tree() == before)


def pkgfile(name, ver="1.0"):
    return f"{REPO}/packages/{name}-{ver}-1-x86_64.cpkg.tar.zst"


def t_corrupt():
    """a package changed on the server is rejected and not installed"""
    data = bytearray(open(pkgfile("big"), "rb").read())
    data[len(data) // 2] ^= 1
    open(pkgfile("big"), "wb").write(data)
    before = tree()
    has(run("install", "big", ok=False), "CHECKSUM MISMATCH")
    expect(tree() == before and not os.listdir(f"{ROOT}/var/cache/cpkg"), "a damaged file was kept")
    open(pkgfile("big"), "ab").write(b"extra")
    has(run("install", "big", ok=False), "larger than the repository says")


def t_cached_corrupt():
    """a damaged file in the download cache is not used"""
    c = f"{ROOT}/var/cache/cpkg/" + os.path.basename(pkgfile("big"))
    os.makedirs(os.path.dirname(c), exist_ok=True)
    open(c, "wb").write(b"\0" * os.path.getsize(pkgfile("big")))
    run("install", "big")
    expect(open(f"{ROOT}/usr/share/big.bin", "rb").read() == BIG)


def t_signatures():
    """a changed, wrongly signed or unsigned package list is rejected"""
    good = open(f"{REPO}/index.json").read()
    env = json.loads(good)
    p = json.loads(base64.b64decode(env["payload"]))
    p["packages"][0]["sha256"] = "0" * 64
    p["serial"] += 1
    env["payload"] = base64.b64encode(json.dumps(p).encode()).decode()
    open(f"{REPO}/index.json", "w").write(json.dumps(env))
    before = tree()
    has(run("update", ok=False), "BAD SIGNATURE")
    index(key="attacker")
    has(run("update", ok=False), "not signed by a trusted key")
    env = json.loads(open(f"{REPO}/index.json").read())
    env["signatures"][0]["keyid"] = json.loads(good)["signatures"][0]["keyid"]
    open(f"{REPO}/index.json", "w").write(json.dumps(env))
    has(run("update", ok=False), "BAD SIGNATURE")
    open(f"{REPO}/index.json", "w").write(json.dumps({**env, "signatures": []}))
    has(run("update", ok=False), "not signed")
    open(f"{REPO}/index.json", "w").write(json.dumps(p))
    has(run("update", ok=False), "not a signed ConnectOS file")
    expect(tree() == before, "the stored list was changed")


def t_local_index():
    """a package list changed on the computer itself is noticed"""
    f = f"{ROOT}/var/lib/cpkg/repos/main.stable.json"
    env = json.loads(open(f).read())
    env["payload"] = base64.b64encode(base64.b64decode(env["payload"]).replace(b"1.0", b"6.6")).decode()
    open(f, "w").write(json.dumps(env))
    has(run("install", "hello", ok=False), "BAD SIGNATURE")


def t_replay():
    """an older, validly signed package list (replay) is refused"""
    old = open(f"{REPO}/index.json").read()
    index()
    run("update")
    open(f"{REPO}/index.json", "w").write(old)
    has(run("update", ok=False), "older package list")


def t_expired():
    """an expired list is refused on update and not used for installing"""
    index(days="-1")
    has(run("update", ok=False), "expired")
    raw = open(f"{REPO}/index.json").read()
    open(f"{ROOT}/var/lib/cpkg/repos/main.stable.json", "w").write(raw)
    has(run("install", "hello", ok=False), "out of date", "not found")


def t_wrong_channel():
    """a signed list for another channel cannot be passed off as this one"""
    index(channel="testing")
    has(run("update", ok=False), "for channel 'testing', not 'stable'")


def t_https():
    """plain http repositories and redirects to them are refused"""
    repo_conf("http://example.com/{channel}")
    has(run("update", ok=False), "refusing http://example.com/stable", "must use https")
    repo_conf(f"http://127.0.0.1:{PORT}/away/{{channel}}")
    has(run("update", ok=False), "refusing http://example.com/x", "must use https")
    os.unlink(f"{ROOT}/etc/cpkg/repos.d/main.toml")
    has(run("update", ok=False), "no repository is configured")


def t_resume():
    """interrupted downloads continue where they stopped"""
    Handler.cut, Handler.cuts = 1_000_000, 2
    run("install", "big")
    expect(Handler.ranges == [1_000_000, 2_000_000], f"ranges {Handler.ranges}")
    expect(open(f"{ROOT}/usr/share/big.bin", "rb").read() == BIG)


def t_download_fails():
    """a connection that keeps failing installs nothing and can be continued"""
    Handler.cut, Handler.cuts = 1000, 99
    before = tree()
    has(run("install", "big", ok=False), "Run the command again to continue")
    expect(tree() == before)
    Handler.cuts = 0
    run("install", "big")
    expect(Handler.ranges[-1] == 4000, f"{Handler.ranges}")


def t_kill_download():
    """a download stopped by the user can be continued"""
    Handler.slow = True
    p = subprocess.Popen(["/usr/bin/cpkg", "--root", ROOT, "-y", "install", "big"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(1.5)
    p.send_signal(signal.SIGINT)
    err = p.communicate(timeout=20)[1].decode()
    expect(p.returncode == 130 and "stopped" in err, err)
    Handler.slow = False
    run("install", "big")
    expect(Handler.ranges and Handler.ranges[-1] > 0, "started from the beginning")


CRASH = r'''
import os, sys, runpy
at = int(sys.argv.pop(1)); n = 0
def bomb(real):
    def f(*a, **k):
        global n
        n += 1
        if n == at: os._exit(77)
        return real(*a, **k)
    return f
for name in ("replace", "unlink", "link", "mkdir", "symlink", "sync", "fchmod"):
    setattr(os, name, bomb(getattr(os, name)))
sys.argv = ["cpkg", *sys.argv[1:]]
runpy.run_path("/usr/bin/cpkg", run_name="__main__")
'''


def t_crash():
    """killed at any step of an upgrade: the old or the new state, never a mix"""
    run("install", "hello")
    with open(f"{ROOT}/etc/hello.conf", "w") as f:
        f.write("color=red\n")
    build("hello", "1.1", {"usr/bin/hello": "v2", "etc/hello.conf": "new\n", "usr/share/hello2/a/b.txt": "b",
                           "usr/lib/hello-link": ("libhello.so.1",)}, depends=["libhello>=1.2"])
    build("libhello", "1.2", {"usr/lib/libhello.so.1": "lib two"})
    index()
    run("update")
    subprocess.run(["cp", "-a", ROOT, f"{W}/saved"], check=True)
    old = {k: v for k, v in tree().items() if k.startswith(("usr", "etc"))}
    run("upgrade")
    new = {k: v for k, v in tree().items() if k.startswith(("usr", "etc"))}
    seen = {"old": 0, "new": 0}
    # Split over several runs at the same time: PART.N does every Nth step.
    first, step = map(int, PART.split("/"))
    at = first - step
    while True:
        at += step
        shutil.rmtree(ROOT)
        subprocess.run(["cp", "-a", f"{W}/saved", ROOT], check=True)
        r = subprocess.run([sys.executable, "-I", "-c", CRASH, str(at), "--root", ROOT, "-y", "upgrade"],
                           capture_output=True, text=True)
        if r.returncode != 77:
            expect(r.returncode == 0, r.stdout + r.stderr)
            break
        run("clean")            # the next command repairs the system first
        now = {k: v for k, v in tree().items() if k.startswith(("usr", "etc"))}
        ver = run("list")
        if now == old:
            expect("1.1" not in ver, f"step {at}: old files, new database:\n{ver}")
            seen["old"] += 1
        else:
            # after the commit only empty directories may still be there
            extra = {k for k in now if now[k] != new.get(k)}
            expect(all(now.get(k) == v for k, v in new.items()) and all(now[k][1] is None for k in extra),
                   f"step {at}: a mix of old and new: {extra or set(new) - set(now)}")
            expect("hello 1.1" in ver, f"step {at}: new files, old database")
            seen["new"] += 1
        expect(not exists("var/lib/cpkg/transaction"))
        expect(not any(k.endswith(".cpkg-tmp") for k in now), "temporary files remain")
    shutil.rmtree(f"{W}/saved")
    expect(seen["old"] > 5, str(seen))
    t_crash.__doc__ += f" (part {PART}: {seen['old']} old, {seen['new']} new)"


def raw_package(path, members, man):
    import compression.zstd as zstd
    import io
    import tarfile
    with zstd.open(path, "wb") as z, tarfile.open(fileobj=z, mode="w|") as t:
        data = json.dumps(man).encode()
        for name, content, typ in [(".CPKG/manifest.json", data, tarfile.REGTYPE), *members]:
            ti = tarfile.TarInfo(name)
            ti.type = typ
            if typ == tarfile.SYMTYPE:
                ti.linkname = content.decode()
                content = b""
            ti.size = len(content)
            t.addfile(ti, io.BytesIO(content))


def t_hostile():
    """hostile packages: path escapes, links, unlisted files, wrong contents"""
    import hashlib
    import tarfile

    def f(c=b"x"):
        return {"type": "file", "mode": 0o644, "size": len(c), "sha256": hashlib.sha256(c).hexdigest()}
    base = {"format": 1, "name": "evil", "version": "1", "release": 1, "arch": "x86_64"}
    R, L = tarfile.REGTYPE, tarfile.SYMTYPE
    x = f"{W}/evil.cpkg.tar.zst"
    before = tree()
    for why, files, members, msg in [
        ("parent", {"usr/../../x": f()}, [("usr/../../x", b"x", R)], "unsafe path"),
        ("absolute", {"/etc/x": f()}, [("/etc/x", b"x", R)], "unsafe path"),
        ("own database", {"var/lib/cpkg/installed/a.json": f()}, [], "may not install"),
        ("home", {"root/.bashrc": f()}, [], "may not install"),
        ("bin link", {"bin/x": f()}, [], "may not install"),
        ("unlisted", {"usr/a": f()}, [("usr/a", b"x", R), ("usr/b", b"x", R)], "does not list"),
        ("missing", {"usr/a": f(), "usr/b": f()}, [("usr/a", b"x", R)], "missing from the package"),
        ("twice", {"usr/a": f()}, [("usr/a", b"x", R), ("usr/a", b"x", R)], "twice"),
        ("content", {"usr/a": f()}, [("usr/a", b"y", R)], "does not match its checksum"),
        ("size", {"usr/a": f()}, [("usr/a", b"xx", R)], "wrong size"),
        ("type", {"usr/a": f()}, [("usr/a", b"/etc/shadow", L)], "is not the file"),
        ("device", {"usr/a": f()}, [("usr/a", b"", tarfile.CHRTYPE)], "is not the file"),
        ("below link", {"usr/a": {"type": "link", "target": "/etc"}, "usr/a/passwd": f()}, [], "not a directory"),
    ]:
        raw_package(x, members, {**base, "files": files})
        t = run("install", x, ok=False)
        expect(msg in t, f"{why}: {t}")
        expect(tree() == before, f"{why}: the system was changed")
    os.symlink("/etc", f"{ROOT}/usr/trap")
    raw_package(x, [("usr/trap/pwned", b"x", R)], {**base, "files": {"usr/trap/pwned": f()}})
    has(run("install", x, ok=False), "through the symbolic link")
    raw_package(x, [], {**base, "arch": "aarch64", "files": {}})
    has(run("install", x, ok=False), "made for 'aarch64'")
    open(x, "wb").write(b"garbage")
    has(run("install", x, ok=False), "damaged package")


def t_priority():
    """the repository with the higher priority wins; newer versions elsewhere do not"""
    shutil.copytree(REPO, f"{W}/repo/extra", dirs_exist_ok=True)
    build("hello", "9.0", {"usr/bin/hello": "extra"}, outdir=f"{W}/repo/extra/packages")
    run("repo", "index", f"{W}/repo/extra", "--name", "extra", "--channel", "stable", "--key", f"{W}/key.pem")
    with open(f"{ROOT}/etc/cpkg/repos.d/extra.toml", "w") as f:
        f.write(f'name = "extra"\nurl = "http://127.0.0.1:{PORT}/extra"\nkeys = ["/etc/cpkg/keys/main.pem"]\npriority = 100\n')
    run("update")
    has(run("info", "hello"), "1.0-1")
    c = open(f"{ROOT}/etc/cpkg/repos.d/extra.toml").read()
    open(f"{ROOT}/etc/cpkg/repos.d/extra.toml", "w").write(c.replace("100", "900"))
    has(run("info", "hello"), "9.0-1")
    has(run("repos"), "extra (stable, priority 900)")
    shutil.rmtree(f"{W}/repo/extra")


def t_versions():
    """version comparison"""
    import importlib.machinery
    import importlib.util
    loader = importlib.machinery.SourceFileLoader("cpkg", "/usr/bin/cpkg")
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("cpkg", loader))
    sys.dont_write_bytecode = True
    loader.exec_module(m)
    order = ["0.9", "1.0~beta1", "1.0~rc1", "1.0", "1.0a", "1.0.1", "1.2", "1.10", "2.0", "10.0", "153.2.0esr", "2026.1"]
    for i, a in enumerate(order):
        for j, b in enumerate(order):
            expect(m.vercmp(a, b) == (i > j) - (i < j), f"{a} {b} {m.vercmp(a, b)}")
    expect(m.evr_cmp("1.0-2", "1.0-1") == 1 and m.evr_cmp("1.0", "1.0-5") == 0)


def t_lock():
    """two cpkg commands cannot change the system at the same time"""
    import fcntl
    with open(f"{ROOT}/var/lib/cpkg/lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        has(run("install", "hello", ok=False), "another cpkg is running")


def t_json():
    """--json gives graphical programs one valid event per line"""
    ev = [json.loads(x) for x in run("--json", "install", "hello").splitlines()]
    kinds = [e["event"] for e in ev]
    expect(kinds[-1] == "done" and {"plan", "progress", "verified"} <= set(kinds), str(kinds))
    ev = [json.loads(x) for x in run("--json", "search", "hello").splitlines()]
    expect({e["name"]: e["installed"] for e in ev}["hello"] == "1.0-1", str(ev))
    t = subprocess.run(["/usr/bin/cpkg", "--root", ROOT, "--json", "install", "big"], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    expect(t.returncode == 1 and "not confirmed" in t.stdout, t.stdout)


def t_dry_run():
    """--dry-run shows the plan, refuses what cannot work and changes nothing"""
    before = tree()
    has(run("--dry-run", "install", "hello"), "libhello 1.0-1  [dependency]", "nothing was changed")
    has(run("--dry-run", "install", "impossible", ok=False), "needs not-there")
    expect(before == tree(), "a dry run changed something")
    run("install", "hello")
    before = tree()
    has(run("--dry-run", "remove", "hello"), "remove  hello", "nothing was changed")
    has(run("--dry-run", "remove", "libhello", ok=False), "hello needs libhello")
    has(run("--dry-run", "upgrade"), "Nothing to do")
    has(run("--dry-run", "autoremove"), "Nothing to remove")
    has(run("--dry-run", "update", ok=False), "does not work")
    expect(before == tree(), "a dry run changed something")


def t_presentation():
    """title, icon and menu entry reach the package list; bad ones are refused"""
    png = b"\x89PNG\r\n\x1a\n" + b"x" * 50
    with open(f"{W}/i.png", "wb") as f:
        f.write(png)
    os.makedirs(f"{W}/d2/usr/share/applications", exist_ok=True)
    with open(f"{W}/d2/usr/share/applications/p.desktop", "w") as f:
        f.write("[Desktop Entry]\n")

    def pack(icon="i.png", ok=True, **meta):
        with open(f"{W}/p.toml", "w") as f:
            for k, v in {"name": "pretty", "version": "1.0", "title": "Pretty Thing", "launch": "p.desktop", **meta}.items():
                f.write(f"{k} = {json.dumps(v)}\n")
        return run("build", f"{W}/p.toml", f"{W}/d2", "-o", f"{REPO}/packages", "--icon", f"{W}/{icon}", ok=ok)
    has(pack("p.toml", ok=False), "PNG")
    has(pack(ok=False, launch="q.desktop"), "no usr/share/applications/q.desktop")
    has(pack(ok=False, launch="../p.desktop"), "launch must name")
    pack()
    index()
    run("update")
    has(run("search", "pretty thing"), "pretty 1.0-1")
    ev = json.loads(run("--json", "info", "pretty").splitlines()[0])
    expect(base64.b64decode(ev["icon"]) == png and ev["title"] == "Pretty Thing" and ev["installed"] is None, ev)
    run("install", "pretty")
    ev = json.loads(run("--json", "list").splitlines()[0])
    expect(ev["installed"] == "1.0-1" and ev["auto"] is False and ev["upgradable"] is False, ev)


def t_reproducible():
    """building the same package twice gives the same file"""
    a = open(pkgfile("hello"), "rb").read()
    build("hello", "1.0", {"usr/bin/hello": "v1", "etc/hello.conf": "color=blue\n", "usr/share/hello/old.txt": "old"},
          depends=["libhello>=1.0", "gtk4>=4.10"], category="Utility")
    expect(a == open(pkgfile("hello"), "rb").read())


if __name__ == "__main__":
    # Arguments: "all", "rest" (all but the crash test) or "crash I/N".
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    PART = sys.argv[2] if len(sys.argv) > 2 else "1/1"
    os.makedirs(W)
    os.makedirs(ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    PORT = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    for k in ("key", "attacker"):
        run("repo", "keygen", f"{W}/{k}.pem", f"{W}/{k}.pub")
    expect(os.stat(f"{W}/key.pem").st_mode & 0o077 == 0, "the private key is readable by others")
    part, parts = map(int, PART.split("/"))
    tests = [f for n, f in list(globals().items()) if n.startswith("t_")
             and (what == "all" or (what == "crash") == (n == "t_crash"))]
    for f in tests if what == "crash" else tests[part - 1::parts]:
        test(f)
    good = sum(r[0] for r in results)
    print(f"\ncpkg tests: {good}/{len(results)} passed ({time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}, "
          f"Python {sys.version.split()[0]})")
    sys.exit(good != len(results))

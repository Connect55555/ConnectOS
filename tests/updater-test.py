#!/usr/bin/env python3
"""Tests of connectos-update's rules, without a virtual machine: signatures,
choice of the version, settings, users and packages. tests/updater-test.sh starts
it inside a ConnectOS system. What needs real restarts is in tests/update-vm-test.py."""
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("updater", "/usr/bin/connectos-update")
up = importlib.util.module_from_spec(importlib.util.spec_from_loader("updater", loader))
loader.exec_module(up)
cpkg, T = up.cpkg, tempfile.mkdtemp()
passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print(f"[{' ok ' if ok else 'FAIL'}] {name}{'' if ok else ': ' + str(detail)}", flush=True)


def refused(name, words, f, *a, **kw):
    try:
        r = f(*a, **kw)
    except up.Error as e:
        check(name, words in str(e), e)
    else:
        check(name, False, f"accepted: {r!r:.200}")


def tree(where, files):
    """{path: text, or ("link", target), or None for a directory, or (text, mode)}"""
    for p, c in files.items():
        full = os.path.join(where, p)
        os.makedirs(full if c is None else os.path.dirname(full), exist_ok=True)
        if isinstance(c, tuple) and c[0] == "link":
            os.symlink(c[1], full)
        elif c is not None:
            text, mode = c if isinstance(c, tuple) else (c, 0o644)
            with open(full, "w") as f:
                f.write(text)
            os.chmod(full, mode)
    return where


def text(*p):
    try:
        with open(os.path.join(*p)) as f:
            return f.read()
    except FileNotFoundError:
        return None


# ------------------------------------------------------------------- signatures
for k in ("a", "b"):
    subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", f"{T}/{k}.key"], check=True)
    subprocess.run(["openssl", "pkey", "-in", f"{T}/{k}.key", "-pubout", "-out", f"{T}/{k}.pub"], check=True)
now = int(time.time())
REL = {"id": "beta-6", "edition": "gnome", "name": "0.1.0 Aurora Beta 6", "build": 200, "min_build": 100, "file": "x.sfs",
       "url": "https://example.org/r", "sha256": "0" * 64, "size": 1, "installed_size": 2, "notes": ["New things"]}


def manifest(key="a", rel=None, **kw):
    m = {"type": "connectos-system", "format": 1, "channel": "stable", "arch": "x86_64", "serial": 7, "created": now,
         "expires": now + 1000, "releases": [{**REL, **(rel or {})}], **kw}
    return cpkg.sign_envelope(json.dumps(m).encode(), f"{T}/{key}.key")


keys = [f"{T}/a.pub"]
good = manifest()
check("signed update information is accepted", up.check_manifest(good, keys, "stable")["serial"] == 7)
refused("wrong key", "not signed by a trusted key", up.check_manifest, manifest("b"), keys, "stable")
env = json.loads(good)
payload = cpkg.base64.b64decode(env["payload"]).replace(b"example.org", b"evil.example")
refused("changed after signing", "BAD SIGNATURE", up.check_manifest,
        json.dumps({**env, "payload": cpkg.base64.b64encode(payload).decode()}).encode(), keys, "stable")
refused("no signature", "not signed", up.check_manifest, json.dumps({**env, "signatures": []}).encode(), keys, "stable")
refused("not even a document", "not a signed", up.check_manifest, b"<html>404</html>", keys, "stable")
refused("expired", "expired", up.check_manifest, manifest(expires=now - 1), keys, "stable")
refused("other channel", "not for this system", up.check_manifest, manifest(channel="testing"), keys, "stable")
refused("other processor", "not for this system", up.check_manifest, manifest(arch="aarch64"), keys, "stable")
refused("a signed package list is not update information", "not supported", up.check_manifest, manifest(type="cpkg-index"), keys, "stable")
refused("newer format", "not supported", up.check_manifest, manifest(format=2), keys, "stable")
for name, bad in {"path in the file name": {"file": "../../etc/x.sfs"}, "path in the id": {"id": "../x"}, "id of the first version": {"id": "base"},
                  "id that looks unfinished": {"id": "x.part"}, "quote in the name": {"name": "x' {"}, "no checksum": {"sha256": ""},
                  "number as text": {"build": "300"}, "unknown edition": {"edition": "xfce"}}.items():
    refused(name, "invalid entry", up.check_manifest, manifest(rel=bad), keys, "stable")
refused("download without encryption", "must use https", up.check_manifest, manifest(rel={"url": "http://example.org"}), keys, "stable")

m = {"releases": [{**REL, "build": b, "edition": e, "min_build": n} for b, e, n in
                  ((150, "gnome", 0), (300, "gnome", 0), (400, "kde", 0), (500, "gnome", 350), (250, "gnome", 0))]}
check("the newest version that fits is chosen", up.choose(m, {"edition": "gnome", "build": 200})["build"] == 300)
check("never another edition or an older version", up.choose(m, {"edition": "gnome", "build": 300}) is None)
check("a version that needs a newer one first is not offered", up.choose(m, {"edition": "gnome", "build": 349})is None)
check("and later it is", up.choose(m, {"edition": "gnome", "build": 350})["build"] == 500)

# replay: an older list than one already seen
os.makedirs(up.STATE, exist_ok=True)
sent = {}
up.source, cpkg.fetch_small = (lambda: ("https://example.org/system.json", keys, "stable")), (lambda url, limit: sent["raw"])
sent["raw"] = manifest(serial=9)
check("newer update information is stored", up.fetch_manifest()["serial"] == 9 and up.stored_manifest()["serial"] == 9)
sent["raw"] = manifest(serial=8)
refused("older update information is refused", "older update information", up.fetch_manifest)
check("and the newer one stays", up.stored_manifest()["serial"] == 9)

# --------------------------------------------------------------------- settings
old = {"same": "1", "mine": "1", "both": "1", "gone-here": "1", "gone-there": "1", "gone-there-mine": "1", "mode": "1",
       "d/a": "1", "link": ("link", "same"), "mylink": ("link", "same"), "ld.so.cache": "old", "empty": None,
       "rm-dir/x": "1", "ssl/certdata.txt": "old", "pki/x": "old"}
default = tree(f"{T}/default", old)
mine = tree(f"{T}/mine", old)
new = tree(f"{T}/new", {"same": "2", "mine": "1", "both": "2", "gone-here": "2", "mode": "1", "d/a": "2", "d/new": "2", "added": "2",
                        "link": ("link", "mine"), "mylink": ("link", "same"), "ld.so.cache": "new", "ssl/certdata.txt": "new", "pki/x": "new"})
for p, t in {"mine": "me", "both": "me", "gone-there-mine": "me", "user/deep/file": "me", "ssl/certdata.txt": "newer", "pki/x": "newer"}.items():
    tree(mine, {p: t})
os.unlink(f"{mine}/gone-here")
os.chmod(f"{mine}/mode", 0o600)
os.unlink(f"{mine}/mylink")
os.symlink("mine", f"{mine}/mylink")
os.chown(f"{mine}/user/deep/file", 1000, 1000)
os.chmod(f"{mine}/user/deep", 0o700)
both = up.merge_etc(mine, up.scan(default), new)
check("unchanged setting: the new version's", text(new, "same") == "2" and text(new, "d/a") == "2" and text(new, "d/new") == "2")
check("setting changed here: kept", text(new, "mine") == "me" and "mine" not in both)
check("changed here and there: kept, the new one beside it", text(new, "both") == "me" and text(new, "both.connectos-new") == "2" and "both" in both, both)
check("deleted here: stays deleted", text(new, "gone-here") is None)
check("dropped by the new version", text(new, "gone-there") is None and not os.path.exists(f"{new}/rm-dir") and not os.path.exists(f"{new}/empty"))
check("dropped by the new version but changed here: kept", text(new, "gone-there-mine") == "me")
check("own file in own directories, with owner and permissions", text(new, "user/deep/file") == "me" and os.stat(f"{new}/user/deep/file").st_uid == 1000
      and os.stat(f"{new}/user/deep").st_mode & 0o777 == 0o700)
check("changed permissions: kept", os.stat(f"{new}/mode").st_mode & 0o777 == 0o600)
check("links: new version's, or the changed one", os.readlink(f"{new}/link") == "mine" and os.readlink(f"{new}/mylink") == "mine")
check("generated files are the new version's", text(new, "ld.so.cache") == "new")
check("certificates are the new version's", text(new, "ssl/certdata.txt") == "new" and text(new, "pki/x") == "new")
tree(f"{T}/m2", {"x/y": "me"})
refused("a file that is a directory in the new version", "move it away", up.merge_etc, f"{T}/m2", {}, tree(f"{T}/n2", {"x": "file"}))

for a in up.ACCOUNTS:
    n = a in ("passwd", "group")
    tree(f"{T}/acc", {a: ("root:x:0:\nann:x:1000:\n" if n else "root:$1:1:\nann:$2:1:\n", 0o600)})
    tree(f"{T}/accnew", {a: ("root:x:0:\ndaemon9:x:70:\n" if n else "root:*:1:\ndaemon9:!:1:\n")})
up.merge_accounts(f"{T}/acc", f"{T}/accnew")
check("users and passwords stay, new system users are added", text(T, "accnew/passwd") == "root:x:0:\nann:x:1000:\ndaemon9:x:70:\n"
      and text(T, "accnew/shadow") == "root:$1:1:\nann:$2:1:\ndaemon9:!:1:\n" and os.stat(f"{T}/accnew/shadow").st_mode & 0o777 == 0o600)
tree(f"{T}/accnew", {"passwd": "root:x:0:\nother:x:1000:\n"})
refused("a number that is taken", "'ann' has it here", up.merge_accounts, f"{T}/acc", f"{T}/accnew")
tree(f"{T}/accnew", {"passwd": "root:x:0:\nann:x:5:\n"})
refused("the same user with another number", "in the new version", up.merge_accounts, f"{T}/acc", f"{T}/accnew")

# --------------------------------------------------------------------- packages
tree("/", {"usr/share/t-one/f": "one", "usr/bin/t-one": ("one", 0o755), "usr/bin/t-two": "two", "opt/t3/f": "three"})


def pkg(name, *files, **kw):
    return {"name": name, "version": "1", "release": 1, **kw,
            "files": {**{os.path.dirname(f): {"type": "dir", "mode": 0o755} for f in files if f.count("/") > 1}, **{f: {"type": "file"} for f in files}}}


inst = {"one": pkg("one", "usr/share/t-one/f", "usr/bin/t-one", depends=["lib>=2"]), "two": pkg("two", "usr/bin/t-two"),
        "three": pkg("three", "opt/t3/f", depends=["one", "lib"]), "part": pkg("part", "usr/bin/t-part")}
slot = tree(f"{T}/slot", {"usr/bin/t-two": "system", "opt": None})
inc, lost, broken, copied = up.carry_packages(inst, {n: {"name": n, "version": "1", "release": 1} for n in ("part", "lib")}, slot)
check("package files come along", text(slot, "usr/share/t-one/f") == "one" and text(slot, "opt/t3/f") == "three" and os.stat(f"{slot}/usr/bin/t-one").st_mode & 0o777 == 0o755)
check("a package that is part of the system now", inc == ["part"], inc)
check("a file of the new version is never replaced", lost == ["two"] and text(slot, "usr/bin/t-two") == "system", lost)
check("packages whose needs are not met are named", broken == ["one"], broken)
check("copied files are known, to renew them", sorted(copied) == ["opt/t3/f", "usr/bin/t-one", "usr/share/t-one/f"], copied)

# ------------------------------------------------------------------- the boot menu
menu = up.menu_text([("beta-6", {"name": "0.1.0 Aurora Beta 6"})], {"root": "root=UUID=1", "uuid": "1", "path": "/boot"}, "quiet splash")
with open(f"{T}/menu", "w") as f:
    f.write(menu)
sessions = """[{"session":"2","uid":1000,"user":"annat","seat":null,"class":"user","tty":"ttyS0","idle":false,"since":null},
{"session":"c1","uid":64,"user":"sddm","seat":"seat0","leader":371,"class":"greeter","tty":"tty1","idle":false,"since":null}]"""
check("the login screen is found in loginctl's list", up.seat_sessions(sessions) == ["c1"])
check("a list that cannot be read is no login screen", up.seat_sessions("SESSION UID USER") == [] and up.seat_sessions("") == [])
check("GRUB understands the menu", subprocess.run(["grub-script-check", f"{T}/menu"]).returncode == 0)
check("the menu starts the right files", "/boot/connectos/beta-6/vmlinuz root=UUID=1 ro quiet splash" in menu and "connectos.system=beta-6" in menu)

r = up.release_of("/")
check("this system knows its version", r["edition"] in ("kde", "gnome") and r["build"] >= 2026122200, r)

print(f"{passed} passed, {failed} failed")
sys.exit(bool(failed))

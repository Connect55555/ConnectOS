#!/usr/bin/env python3
"""Update an installed ConnectOS in a virtual machine, with real restarts.

    tests/update-vm-test.py DISK IMAGES OUT-DIR bios|uefi SCENARIO --edition kde|gnome

DISK: an installed system from tests/install-test.py --keep (it is not changed).
IMAGES: the directory from tests/make-update-images.sh, with a package list for
cpkg in stable/. Scenarios:

  life      install the updater with cpkg, update, go back, update again, update a
            second time (which removes the first version)
  window    update with the Updates window, as a person would
  refuse    damaged and forged files, too little space, no network, cancelling
  power     power cuts while downloading, unpacking and at the first start
  noinit    a version without an init system: the old one comes back by itself
  nologin   a version without a login screen: the same (takes 12 minutes)
  release   update to the image of a release ISO (offered as "release") and back
  online    "window" with what is really published: updater, information and image
            come from the internet, with the settings and keys the system has

Exit status: 0 only if every check passed."""
import argparse
import base64
import functools
import http.server
import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

here = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("it", here / "install-test.py")
it = importlib.util.module_from_spec(spec)
spec.loader.exec_module(it)
PW, USER = it.PASSWORD, it.USER
SUDO = f"echo {PW} | sudo -S -p ''"
SETUP = r"""
python3 - <<'E'
import re
p = "/etc/cpkg/repos.d/connectos.toml"
s = open(p).read()
s = re.sub(r'(?m)^url = .*', 'url = "http://127.0.0.1:8099/{channel}"', s)
s = re.sub(r'(?m)^keys = .*', 'keys = ["/etc/cpkg/keys/test.pem"]', s)
open(p, "w").write(s)
E
cat > /usr/local/bin/test-forward <<'E'
#!/usr/bin/python3
import socket, threading
s = socket.create_server(("127.0.0.1", 8099))
def pump(a, b):
    try:
        while d := a.recv(1 << 16):
            b.sendall(d)
    except OSError:
        pass
    for x in (a, b):
        try: x.shutdown(2)
        except OSError: pass
while True:
    c, _ = s.accept()
    try: r = socket.create_connection(("10.0.2.2", PORT))
    except OSError: c.close(); continue
    threading.Thread(target=pump, args=(c, r), daemon=True).start()
    threading.Thread(target=pump, args=(r, c), daemon=True).start()
E
chmod 755 /usr/local/bin/test-forward
"""


ICONS = """import importlib.machinery, importlib.util, re
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk
Adw.init()
t = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
loader = importlib.machinery.SourceFileLoader("updater", "/usr/bin/connectos-updater")
up = importlib.util.module_from_spec(importlib.util.spec_from_loader("updater", loader))
loader.exec_module(up)
up.use_icons()
names = {n for f in ("connectos-updater", "connectos-software") for n in re.findall(r"[a-z]+(?:-[a-z]+)*-symbolic", open("/usr/bin/" + f).read())}
print("missing:", sorted(n for n in names if not t.has_icon(n)), "of", len(names))
"""


class Server(http.server.ThreadingHTTPServer):
    """The repository. "damage" changes one byte in the middle of every image."""
    daemon_threads = True
    damage = False
    rate = 0            # bytes per second, 0: no limit


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        p = pathlib.Path(self.translate_path(self.path))
        if not p.is_file():
            self.send_error(404)
            return
        size = p.stat().st_size
        m = re.match(r"bytes=(\d+)-", self.headers.get("Range", ""))
        start = int(m[1]) if m else 0
        self.send_response(206 if m else 200)
        self.send_header("Content-Length", str(size - start))
        self.end_headers()
        try:
            with open(p, "rb") as f:
                f.seek(start)
                while d := f.read(1 << 20):
                    at = f.tell() - len(d)
                    if self.server.damage and p.suffix == ".sfs" and at <= size // 2 < at + len(d):
                        i = size // 2 - at
                        d = d[:i] + bytes([d[i] ^ 1]) + d[i + 1:]
                    self.wfile.write(d)
                    if self.server.rate and p.suffix == ".sfs":
                        time.sleep(len(d) / self.server.rate)
        except OSError:
            pass


class Test:
    def __init__(self, a, tmp):
        self.a, self.tmp, self.disk, self.results, self.m = a, tmp, tmp / "disk.qcow2", [], None
        subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", "-F", "qcow2", "-b", str(a.disk.resolve()), str(self.disk)], check=True)
        if a.firmware == "uefi" and (a.disk.parent / "nvram").exists():
            shutil.copy(a.disk.parent / "nvram", tmp / "nvram")
        # Every test offers its own versions: a private copy of the tree, with links.
        self.web = tmp / "web"
        shutil.copytree(a.images / "stable", self.web / "stable")
        (self.web / "sfs").mkdir()
        for f in (a.images / "sfs").iterdir():
            (self.web / "sfs" / f.name).symlink_to(f)
        self.server = Server(("127.0.0.1", 0), functools.partial(Handler, directory=str(self.web)))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    # ------------------------------------------------------------------ helpers
    def note(self, name, ok, text=""):
        self.results.append(bool(ok))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"\n       {text}" if text and not ok else ""), flush=True)
        return ok

    def shot(self, name):
        self.m.qmp.shot(self.a.out / f"{self.a.scenario}-{name}.png")

    def run(self, cmd, timeout=60):
        return self.m.ser.run(cmd, timeout) or ""

    def put(self, path, text):
        """Write a file through the serial console, in pieces."""
        data = base64.b64encode(text.encode()).decode()
        self.run(f": > {path}.b64")
        for i in range(0, len(data), 700):
            self.run(f"echo {data[i:i + 700]} >> {path}.b64")
        self.run(f"base64 -d {path}.b64 > {path}")

    def root(self, cmd, timeout=60):
        return self.run(f"{SUDO} bash -c '" + cmd.replace("'", "'\\''") + "'", timeout)

    def expect(self, name, cmd, rx, timeout=60):
        got = self.root(cmd, timeout)
        return self.note(name, re.search(rx, got, re.S | re.M), f"{cmd}\n       -> {got[-700:]}")

    def boot(self):
        self.m = it.Machine(self.tmp, self.disk, self.a.firmware)

    def ready(self, what, wait=170):
        """Log in after a start (the menu of GRUB waits for 5 seconds)."""
        end, ok = time.time() + wait, False
        time.sleep(22)
        while not ok and time.time() < end:
            ok = self.m.login()
        if not ok:
            self.shot("no-login")
        self.note(f"{what}: starts, the user can log in", ok)
        if not ok:
            raise SystemExit
        self.run(f"echo {PW} | sudo -S true 2>/dev/null; sudo pkill -f test-forward; "
                 "sudo systemd-run -q --collect /usr/local/bin/test-forward; stty cols 200", 20)

    def restart(self, what):
        self.m.ser.buf = ""
        self.m.ser.send(SUDO + " systemctl reboot\n")
        t, line = time.time(), 0
        while time.time() - t < 240:        # until the machine shows GRUB's menu again
            self.m.ser.read()
            if time.time() - t > 6 and (line := self.m.menu(self.tmp / "menu.png")):
                break
        shutil.copy(self.tmp / "menu.png", self.a.out / f"{self.a.scenario}-menu-{what}.png")
        print(f"       shutdown to menu: {time.time() - t:.0f} s, line {line} is started", flush=True)
        return line

    def cut(self):
        self.m.q.kill()
        self.m.q.wait()

    def offer(self, version):
        (self.web / "stable/system.json").unlink(missing_ok=True)
        if version:
            shutil.copy(self.a.images / f"system-{self.a.edition}-{version}.json", self.web / "stable/system.json")

    def status(self):
        out = self.run("connectos-update --json status", 30)
        try:
            return json.loads(next(ln for ln in out.splitlines() if ln.startswith("{")))
        except (StopIteration, ValueError):
            return {"unreadable": out}

    def first_start(self):
        """The installed version, the test repository and some traces of a user."""
        self.boot()
        self.ready("the installed system")
        if self.a.scenario == "online":
            self.root("printf \"#!/bin/sh\\n\" > /usr/local/bin/test-forward; chmod 755 /usr/local/bin/test-forward")
        else:
            self.own_repository()
        # Beta 4 gets the updater as a package, later versions have it.
        self.expect("the updater is there or installs from the package repository",
                    "cpkg update; p=connectos-updater; [ ! -x /usr/bin/connectos-update ] || p=; cpkg -y install $p tree; echo rc=$?", r"rc=0$", 90)
        self.root("echo mine > /etc/my-setting; echo '# mine' >> /etc/vimrc; rm /etc/lsb-release; mkdir -p /opt/mine; echo x > /opt/mine/f; "
                  "sed -i 's/^#is_IS.UTF-8/is_IS.UTF-8/' /etc/locale.gen; locale-gen; useradd -m second; echo second:other-word | chpasswd")
        self.run("echo hello > ~/my-file; sync")

    def own_repository(self):
        self.put("/tmp/s", SETUP.replace("PORT", str(self.server.server_address[1])))
        self.root("bash /tmp/s; systemd-run -q --collect /usr/local/bin/test-forward; sleep 1; "
                  "curl -sf http://127.0.0.1:8099/stable/test.pem -o /etc/cpkg/keys/test.pem || "
                  "python3 -c 'import urllib.request as u; open(\"/etc/cpkg/keys/test.pem\",\"wb\").write(u.urlopen(\"http://127.0.0.1:8099/stable/test.pem\").read())'")

    def installed(self, version, timeout=1500):
        t = time.time()
        out = self.root("connectos-update -y install; echo rc=$?", timeout)
        ok = self.note(f"version '{version}' is prepared beside the running one", out.strip().endswith("rc=0"), out[-1500:])
        print(f"       {time.time() - t:.0f} s", flush=True)
        if not ok:
            raise SystemExit
        return out

    def name(self, version):
        """What a version calls itself."""
        info = json.loads((self.a.images / f"system-{self.a.edition}-{version}.json").read_text())
        return json.loads(base64.b64decode(info["payload"]))["releases"][0]["name"]

    def is_version(self, version, confirmed=True):
        s = self.status()
        self.note(f"'{version}' is running", s.get("current", {}).get("name") == (version if self.a.scenario == "online" else self.name(version)), s)
        if confirmed:
            self.root("for i in $(seq 100); do [ -e /.connectos/pending ] || break; sleep 1; done", 120)
            s = self.status()
            if not self.note("it has been confirmed by itself", not s.get("trial") and not s.get("failed") and not s.get("pending"), s):
                print(self.root("loginctl list-sessions --json=short; journalctl -b -q --no-pager -o short-monotonic "
                                "-u connectos-update-confirm -u sddm -u gdm | cut -c1-190 | tail -n 30", 30), flush=True)
        self.expect("the whole system is running, nothing failed", "systemctl is-system-running --wait; systemctl --failed --no-legend", r"^running\s*$", 120)
        return s

    def is_old(self, failed=None):
        s = self.status()
        self.note("the first version is running", s.get("id") == "base", s)
        if failed:
            self.note("it says that the new one did not work", (s.get("failed") or {}).get("name") == f"0.1.0 Test {failed}", s)
        self.expect("the whole system is running, nothing failed", "systemctl is-system-running --wait; systemctl --failed --no-legend", r"^running\s*$", 120)
        return s

    def kept(self):
        for name, cmd, rx in (
                ("the user's files are there", f"cat /home/{USER}/my-file", "^hello$"),
                ("own settings are there", "cat /etc/my-setting; tail -n1 /etc/vimrc; ls /etc/lsb-release 2>&1", "^mine.# mine.*No such"),
                ("programs from the repository work", "tree --version; cpkg verify tree", "tree v.*intact"),
                ("own programs in /usr/local and /opt", "ls -1 /opt/mine/f /usr/local/bin/test-forward", "mine/f.*test-forward"),
                ("users and passwords", "id second; grep -c '^second:[$]' /etc/shadow", "uid=.*^1$"),
                ("own languages", "locale -a | grep -c ^is_IS.utf8", "^1$"),
                ("network and package lists", "cpkg update; echo rc=$?", "rc=0$"),
                ("/usr, /etc and /var can be written to", "touch /usr/x /etc/x /var/lib/cpkg/x /opt/x && rm /usr/x /etc/x /var/lib/cpkg/x /opt/x && echo yes", "^yes$"),
                ("no program crashed", "journalctl -b --no-pager -q -o cat | grep -E '[d]umped core|[s]egfault at' || echo none", "^none$")):
            self.expect(name, cmd, rx)

    def desktop(self, name):
        """Sign in at the login screen."""
        shell = f"pgrep -u {USER} -x {it.SHELL[self.a.edition]} | wc -l"
        if self.run(shell) == "1":          # the keys for the text console went to the login screen
            self.m.qmp.key("ctrl", "alt", "f2")
            time.sleep(4)
            self.shot(name)
            self.note("the desktop has started", True)
            return
        self.m.qmp.key("ctrl", "alt", "f1")
        for attempt in range(3):            # a login screen that is still waking up misses keys
            time.sleep(4)
            if self.a.edition == "gnome":
                # Two users: the first in the list is the one that was signed in last.
                self.m.qmp.key("esc")
                time.sleep(2)
                self.m.qmp.key("ret")
                time.sleep(2)
            else:
                self.m.qmp.click(640, 487)
            self.m.type(PW)
            self.m.qmp.key("ret")
            time.sleep(25)
            got = self.run(shell)
            if got == "1":
                break
            print(f"       sign-in {attempt + 1} did not get through", flush=True)
        self.shot(name)
        self.note("signs in at the login screen, the desktop starts", got == "1", got)

    # ---------------------------------------------------------------- scenarios
    def life(self):
        self.first_start()
        self.offer("next")
        self.expect("the new version is found", "connectos-update check; echo rc=$?", r"Test next is available.*rc=0")
        before = self.root("sha256sum /usr/bin/bash /etc/passwd /boot/vmlinuz-*; ls /usr/bin | wc -l")
        self.installed("next")
        self.note("the running version was not changed", before == self.root("sha256sum /usr/bin/bash /etc/passwd /boot/vmlinuz-*; ls /usr/bin | wc -l"))
        s = self.status()
        self.note("it waits for the restart", (s.get("pending") or {}).get("name") == "0.1.0 Test next", s)
        # Changes after the preparation must not get lost.
        self.root("echo late > /etc/late-setting; hostnamectl set-hostname late-name; cpkg -y remove tree; cpkg -y install tree")
        self.restart("next")
        self.ready("the new version")
        self.is_version("next")
        self.kept()
        self.expect("settings changed after the preparation came along", "cat /etc/late-setting; hostname", "^late.late-name$")
        self.expect("the updater is part of the system now", "cpkg list; ls /etc/lsb-release 2>&1", r"^(?!.*connectos-updater).*tree")
        self.expect("the old settings file with changes here is kept", "ls /etc/*.connectos-new /etc/*/*.connectos-new 2>&1 | head", "")
        self.desktop("next-desktop")
        self.root("echo since > /etc/since-update")

        self.expect("going back is prepared", "connectos-update -y rollback; echo rc=$?", "rc=0")
        self.restart("back")
        self.ready("back")
        s = self.is_old()
        self.note("the version is not offered as new again without a word", s.get("declined") is True, s)
        self.kept()
        self.expect("settings are those from before the update", "ls /etc/since-update 2>&1", "No such")

        self.root("echo again > /etc/again")
        self.installed("next (again, without a download)")
        self.restart("again")
        self.ready("the new version again")
        self.is_version("next")
        self.expect("with the settings made in between", "cat /etc/again", "again")

        self.offer("later")
        out = self.installed("later")
        self.note("the oldest version was removed first", "Removing the version before" in out, out)
        self.restart("later")
        self.ready("the second update")
        self.is_version("later")
        self.kept()
        self.expect("new settings of the system", "cat /etc/issue /etc/connectos-test-new; connectos-test-later", "a later version.*new.*part of the system")
        self.expect("a file changed on both sides", "tail -n1 /etc/vimrc /etc/vimrc.connectos-new | cat", "# mine.*# later")
        self.expect("two versions on the disk, the first one is gone", "ls /.connectos/systems | wc -l; ls /boot | grep -c vmlinuz; "
                    "mount --bind / /mnt; ls -A /mnt/usr /mnt/etc /mnt/opt /mnt/var/lib/cpkg | wc -l; umount /mnt", r"^2\n0\n[0-7]$")
        self.desktop("later-desktop")
        self.expect("going back works from here too", "connectos-update -y rollback; echo rc=$?", "rc=0")
        self.restart("back-to-next")
        self.ready("back to the version before")
        self.is_version("next")
        self.expect("grub-mkconfig keeps the versions", "grub-mkconfig -o /boot/grub/grub.cfg 2>&1; grep -c ^menuentry /boot/grub/connectos.cfg", r"done.*^2$", 90)
        self.restart("mkconfig")
        self.ready("after grub-mkconfig")
        self.is_version("next")

    def release(self):
        """From the published version to the image of a release ISO, and back."""
        self.first_start()
        self.offer("release")
        self.installed("release")
        self.restart("release")
        self.ready("the released version")
        self.is_version("release")
        self.kept()
        self.desktop("desktop")
        self.expect("going back is prepared", "connectos-update -y rollback; echo rc=$?", "rc=0")
        self.restart("back")
        self.ready("back")
        self.is_old()
        self.kept()

    def refuse(self):
        self.first_start()
        self.expect("no update information on the server", "connectos-update check; echo rc=$?", "cannot download.*rc=1")
        self.offer("next")
        raw = json.loads((self.web / "stable/system.json").read_text())
        forged = {**raw, "payload": ("A" if raw["payload"][200] != "A" else "B").join((raw["payload"][:200], raw["payload"][201:]))}
        (self.web / "stable/system.json").write_text(json.dumps(forged))
        self.expect("forged update information", "connectos-update -y install; echo rc=$?", "BAD SIGNATURE.*rc=1")
        self.offer("later")
        self.root("connectos-update check")
        self.offer("next")
        self.expect("older update information than already seen", "connectos-update -y install; echo rc=$?", "older update information.*rc=1")
        self.root("rm /var/lib/connectos-update/*")
        self.server.damage = True
        self.expect("a damaged image", "connectos-update -y install; echo rc=$?", "CHECKSUM MISMATCH.*rc=1", 300)
        self.server.damage = False
        self.expect("nothing of it was used", "ls -A /.connectos/systems /var/lib/connectos-update/download 2>/dev/null | grep -c sfs", "^0$")
        self.expect("without administrator rights", f"sudo -u {USER} connectos-update -y install; echo rc=$?", "administrator rights.*rc=1")
        self.root("fallocate -l $(($(df --output=avail -B1 / | tail -n1) - 5000000000)) /big")
        self.expect("too little space", "connectos-update -y install; echo rc=$?", "not enough disk space.*rc=1", 300)
        self.root("rm /big")
        self.root("systemd-run -q --collect bash -c 'until ls -d /.connectos/systems/*.part; do sleep 0.5; done; sleep 4; pkill -TERM -f ^/usr/bin/python3.*[u]pdate.-y.install'")
        self.expect("stopped while unpacking", "connectos-update -y install; echo rc=$?", "The update was not completed.*stopped.*rc=130", 300)
        self.expect("and nothing is left of it", "ls -A /.connectos/systems /boot/connectos | grep -v :; cat /.connectos/pending 2>&1", "^cat: .*No such")
        self.expect("cpkg still works", "cpkg -y remove tree && cpkg -y install tree; echo rc=$?", "rc=0")
        self.installed("next")
        self.expect("a prepared version can be cancelled", "connectos-update cancel; echo rc=$?", "rc=0")
        self.restart("cancelled")
        self.ready("after cancelling")
        self.is_old()

    def power(self):
        it.Machine.cache = "writeback"      # what the system saved is on the disk, as with a real one
        self.first_start()
        self.offer("next")
        self.server.rate = 60 << 20
        self.m.ser.buf = ""
        self.m.ser.send(SUDO + " connectos-update -y install\n")
        self.note("the first power cut was while downloading", self.m.ser.wait_for(r"ing ConnectOS: [1-9]\d%", 90))
        time.sleep(8)                       # it is saved every five seconds
        self.cut()
        self.server.rate = 0
        self.boot()
        self.ready("after a power cut while downloading")
        self.is_old()
        self.expect("the part that was downloaded is still there", "stat -c %s /var/lib/connectos-update/download/*.part || ls -laR /var/lib/connectos-update", r"^\d{8,}\s*$")
        self.m.ser.send(SUDO + " connectos-update -y install\n")
        self.m.ser.buf = ""
        ok = self.m.ser.wait_for("Unpacking ConnectOS: [1-9]", 200)
        time.sleep(4)
        self.cut()
        self.note("the second power cut was while unpacking", ok)
        self.boot()
        self.ready("after a power cut while unpacking")
        self.is_old()
        self.installed("next")
        self.expect("one version was prepared, nothing unfinished is left", "ls /.connectos/systems | cat", r"^\S*test-next\S*$")
        self.restart("next")
        time.sleep(14)
        self.cut()                          # in the middle of the first start
        self.boot()
        self.ready("after a power cut at the first start")
        self.is_old("next")
        self.installed("next (once more)")
        self.restart("next-again")
        self.ready("the new version")
        self.is_version("next")
        self.kept()

    def broken(self, version, wait):
        self.first_start()
        self.offer(version)
        self.installed(version)
        self.note("GRUB starts the new version, not the first entry", self.restart(version) > 1)
        time.sleep(25)
        self.shot("broken")
        time.sleep(wait)
        self.ready("the first version, without anybody doing something")
        self.is_old(version)
        self.kept()
        self.expect("and it stays", "grub-editenv /boot/grub/grubenv list; ls /.connectos/pending 2>&1", "^(?!.*next_entry).*No such")

    def noinit(self):
        self.broken("noinit", 45)

    def nologin(self):
        self.broken("nologin", 10 * 60 + 25)

    def online(self):
        self.window()
        self.kept()

    def window(self):
        self.first_start()
        if self.a.scenario != "online":      # that one asks the real server
            self.offer("next")
        self.desktop("desktop")
        if self.a.edition == "gnome":
            self.m.qmp.key("esc")
        self.run("export $(systemctl --user show-environment | grep -E '^(WAYLAND_DISPLAY|DISPLAY|XDG_CURRENT_DESKTOP|XAUTHORITY)=')")
        self.run(it.da.start("org.connectos.Updater"))
        time.sleep(12)
        self.shot("1-available")
        s = self.status()
        new = (s.get("available") or {}).get("name")
        self.note("the window has looked for updates by itself, without a password", new and (new == "0.1.0 Test next" or self.a.scenario == "online"), s)
        print(f"       found: {new}", flush=True)
        self.put("/tmp/icons.py", ICONS)
        got = self.run("python3 /tmp/icons.py 2>&1 | tail -n1", 30)
        self.note("this desktop has every icon that Updates and Software use", got.startswith("missing: []"), got)
        self.press("Update")
        time.sleep(6)
        self.shot("2-password")
        self.m.type(PW)
        self.m.qmp.key("ret")
        time.sleep(8)
        self.shot("3-working")
        self.expect("the computer stays awake for it", "systemd-inhibit --list --no-pager", "being updated")
        for _ in range(400):        # a key now and then: an idle desktop switches its screen off
            self.m.qmp.key("shift")
            if "gone" in self.root("for i in $(seq 10); do pgrep -f [j]son.*install >/dev/null || { echo gone; break; }; sleep 1; done", 30):
                break
        time.sleep(4)
        self.shot("4-ready")
        s = self.status()
        self.expect("and may sleep again afterwards", "systemd-inhibit --list --no-pager | grep -c 'being updated'", "^0$")
        self.note("the window has prepared the update", (s.get("pending") or {}).get("name") == new, s)
        self.m.ser.buf = ""
        self.press("Restart…")
        time.sleep(3)
        self.shot("5-ask")
        self.m.qmp.key("ret")
        t = time.time()
        while time.time() - t < 200 and not (time.time() - t > 6 and self.m.menu(self.tmp / "menu.png")):
            self.m.ser.read()
        self.ready("restarted from the window")
        self.is_version(new if self.a.scenario == "online" else "next")
        self.desktop("6-new-desktop")
        if self.a.edition == "gnome":
            self.m.qmp.key("esc")
        self.run("export $(systemctl --user show-environment | grep -E '^(WAYLAND_DISPLAY|DISPLAY|XDG_CURRENT_DESKTOP|XAUTHORITY)=')")
        self.run(it.da.start("org.connectos.Updater"))
        time.sleep(12)
        self.shot("7-up-to-date")
        self.press("Go Back…")
        time.sleep(3)
        self.shot("8-go-back")
        self.m.qmp.key("esc")

    def press(self, label):
        """Press a button through the accessibility bus, as a screen reader does."""
        code = f'''
import gi, time
gi.require_version("Atspi", "2.0")
from gi.repository import Atspi
def walk(o, d=0):
    if o is None or d > 40: return
    yield o
    for i in range(o.get_child_count()):
        yield from walk(o.get_child_at_index(i), d + 1)
for _ in range(20):         # the window may still be loading
    desk = Atspi.get_desktop(0)
    apps = [desk.get_child_at_index(i) for i in range(desk.get_child_count())]
    hits = [o for a in apps if a and "pdate" in (a.get_name() or "") for o in walk(a) if o.get_role_name() in ("button", "push button") and o.get_name() == {label!r}]
    if hits: break
    time.sleep(2)
print("buttons:", len(hits), [a.get_name() for a in apps if a])
if hits: hits[0].do_action(0)
'''
        self.put("/tmp/press.py", code)
        got = self.run("python3 /tmp/press.py 2>&1 | tail -n3", 70)
        self.note(f"button “{label}”", "buttons: 1" in got, got)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("disk", type=pathlib.Path)
    ap.add_argument("images", type=pathlib.Path)
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("firmware", choices=["bios", "uefi"])
    ap.add_argument("scenario", choices=["life", "release", "window", "refuse", "power", "noinit", "nologin", "online"])
    ap.add_argument("--edition", choices=["kde", "gnome"], required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="connectos-update-", dir="/var/tmp"))
    t, start = None, time.time()
    try:
        t = Test(a, tmp)
        getattr(t, a.scenario)()
        if t.m.q.poll() is None:
            t.m.off(SUDO + " systemctl poweroff")
    except SystemExit:
        pass
    finally:
        if t and t.m and t.m.q.poll() is None:
            t.shot("end")
            t.m.q.terminate()
            t.m.q.wait()
        if (tmp / "log").exists():
            shutil.copy(tmp / "log", a.out / f"{a.scenario}-serial.log")
        shutil.rmtree(tmp)
    ok = t and t.results and all(t.results)
    print(f"update-vm-test: {a.scenario}, {a.firmware}, {a.edition}: {sum(t.results)}/{len(t.results)} passed, {(time.time() - start) / 60:.0f} min")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

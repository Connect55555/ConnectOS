#!/usr/bin/env python3
"""Test the ConnectOS Software app in a running live image (QEMU).

    tests/software-test.py ISO OUT-DIR [--repo DIR] [--patch FILE.tar] [--package NAME]

It starts the app, presses its buttons through the accessibility interface (as
a screen reader would), and compares what the window says with what cpkg and the
file system say. --repo uses a local repository instead of the published one.
--patch unpacks files over the running system first, to try changes without a
new image."""
import argparse
import importlib.util
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("desktop_apps", HERE / "desktop-apps.py")
da = importlib.util.module_from_spec(spec)
spec.loader.exec_module(da)
qt = da.qt

# A web server inside ConnectOS for --repo, as slow as an ordinary connection.
SERVER = '''import http.server, os, time
os.chdir("/tmp/repo")
class H(http.server.SimpleHTTPRequestHandler):
    def copyfile(self, src, dst):
        while b := src.read(65536):
            dst.write(b)
            if self.path.endswith(".zst"):
                time.sleep(len(b) / 4e6)      # about 4 MB/s, so that there is time to cancel
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", 8099), H).serve_forever()
'''

# Runs inside ConnectOS. The last line is "UI ok ..." or "UI no ...".
DRIVER = r'''
import sys, time
import gi
gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib
what, want, secs = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 10

def walk(o, depth=0):
    if o is None or depth > 60:
        return
    yield o
    for i in range(o.get_child_count()):
        yield from walk(o.get_child_at_index(i), depth + 1)

def showing(o):
    s = o.get_state_set()
    return s.contains(Atspi.StateType.SHOWING) and s.contains(Atspi.StateType.VISIBLE)

def all_shown():
    d = Atspi.get_desktop(0)
    for i in range(d.get_child_count()):
        a = d.get_child_at_index(i)
        if a and "oftware" in (a.get_name() or ""):
            for o in walk(a):
                try:
                    if showing(o):
                        yield o
                except Exception:
                    pass

end = time.time() + secs
while True:
    seen, found = [], []
    for o in all_shown():
        try:
            name, role = o.get_name() or "", o.get_role_name()
        except GLib.GError:     # the window was just redrawn without it
            continue
        seen.append(f"{role}:{name}")
        if what in ("click", "button") and role in ("button", "push button", "toggle button", "radio button", "page tab", "tab") \
                and (name == want or name.startswith(want + ",")):
            if not o.get_state_set().contains(Atspi.StateType.SENSITIVE):
                continue
            found.append(o)
        if what == "wait" and want in name:
            print("UI ok saw", name[:200]); sys.exit()
    if found:
        if what == "click":
            found[-1].do_action(0)          # the last one: a dialog comes after the page
        print("UI ok", what, want); sys.exit()
    if what == "gone" and not any(want in s for s in seen):
        print("UI ok gone"); sys.exit()
    if time.time() > end:
        break
    time.sleep(0.25)
print("shown:", " | ".join(s for s in seen if not s.endswith(":"))[:1500])
print("UI no", what, want)
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iso")
    ap.add_argument("out")
    ap.add_argument("--repo")
    ap.add_argument("--patch")
    ap.add_argument("--package", default="gparted")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    tmp = tempfile.mkdtemp(prefix="software-test-")
    disks = []
    for name in ("patch", "repo"):
        src = getattr(a, name)
        if src:
            tar = f"{tmp}/{name}.tar"
            if name == "repo":
                subprocess.run(["tar", "cf", tar, "-C", src, "."], check=True)
            else:
                shutil.copyfile(src, tar)
            subprocess.run(["truncate", "-s", "%1M", tar], check=True)
            disks += ["-drive", f"file={tar},format=raw,if=none,id={name},readonly=on",
                      "-device", f"virtio-blk-pci,drive={name},serial={name}"]
    q = subprocess.Popen(
        ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-machine", "q35", "-m", "4096", "-smp", "4",
         "-cdrom", a.iso, "-boot", "d", "-device", "virtio-vga,xres=1280,yres=800", "-display", "none", *disks,
         "-netdev", "user,id=n0", "-device", "virtio-net-pci,netdev=n0",
         "-device", "qemu-xhci", "-device", "usb-kbd", "-device", "usb-tablet",
         "-serial", f"unix:{tmp}/serial,server=on,wait=off", "-qmp", f"unix:{tmp}/qmp,server=on,wait=off"],
        stdout=open(f"{tmp}/qemu", "w"), stderr=subprocess.STDOUT)
    results, shots = [], [0]

    def check(name, ok, detail=""):
        results.append(bool(ok))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f": {detail}" if detail and not ok else ""), flush=True)

    try:
        ser = qt.Serial(f"{tmp}/serial", open(f"{tmp}/log", "w"))
        m = da.Qmp(f"{tmp}/qmp")
        if not ser.wait_for(r"live@connectos-live\S*?:.*?[$#] ?", 100):
            sys.exit("did not boot")
        ser.send(f"export PS1='{qt.PROMPT}' TERM=dumb; stty -echo\n")
        ser.wait_for(re.escape(qt.PROMPT), 10)

        def sh(cmd, secs=60):
            r = ser.run(cmd, secs)
            if r is None:
                sys.exit(f"no answer from ConnectOS to: {cmd[:200]}")
            return r.strip()

        def shot(name):
            shots[0] += 1
            m.shot(out / f"{shots[0]:02d}-{name}.png")

        def ui(what, want, secs=10):
            r = sh(f"python3 /tmp/ui.py {what} '{want}' {secs}", secs + 30)
            ui.last = r[-1600:]
            return "UI ok" in r

        sh("export XDG_RUNTIME_DIR=/run/user/$(id -u) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus")
        if a.patch:
            sh("sudo tar xf /dev/disk/by-id/virtio-patch -C / 2>&1 | tail -n 3")
        if a.repo:
            sh("mkdir -p /tmp/repo; sudo tar xf /dev/disk/by-id/virtio-repo -C /tmp/repo; "
               "sudo sed -i 's|^url = .*|url = \"http://127.0.0.1:8099/{channel}\"|' /etc/cpkg/repos.d/connectos.toml")
        kde = "yes" in sh("test -x /usr/bin/plasmashell && echo yes || echo no")
        target = "plasma-workspace.target" if kde else "gnome-session.target"
        sh(f"for i in $(seq 60); do systemctl --user is-active -q {target} && break; sleep 1; done; sleep {12 if kde else 6}")
        sh("export $(systemctl --user show-environment | grep -E '^(WAYLAND_DISPLAY|DISPLAY|XAUTHORITY|XDG_CURRENT_DESKTOP)=')")
        for f, code in (("ui", DRIVER), ("server", SERVER)):
            for i in range(0, len(code), 700):       # the serial console has a short line limit
                sh(f"printf %s {code[i:i + 700].encode().hex()} >>/tmp/{f}.hex")
            sh(f"python3 -c \"open('/tmp/{f}.py','wb').write(bytes.fromhex(open('/tmp/{f}.hex').read()))\"")
        if a.repo:
            sh("systemd-run --user --quiet python3 /tmp/server.py; sleep 1")
        m.key("esc")
        name = a.package

        # Started by the desktop session, as from the dock: to polkit a program
        # started on this serial console would not belong to the person at the screen.
        start_app = "systemd-run --user --quiet --collect sh -c 'exec connectos-software >/tmp/sw.log 2>&1'"
        sh(start_app)
        check("starts, fetches the signed package list and shows programs", ui("wait", "Get more for ConnectOS", 40), ui_last(ui))
        time.sleep(1)
        shot("discover")
        if not results[0]:
            sys.exit("nothing to install, so the rest cannot be tested")
        title = sh(f"cpkg info {name} | sed -n 's/^Title: *//p'") or name
        ui("click", "Search")
        time.sleep(1)
        shot("search-open")
        for c in title.lower()[:7]:
            m.key({" ": "spc"}.get(c, c))
        time.sleep(1.5)
        shot("search")
        check("search finds the program and hides the rest",
              ui("gone", "Get more for ConnectOS", 5) and ui("button", title, 5), ui_last(ui))
        check("the result opens its page", ui("click", title), ui_last(ui))
        check("the page names what else would be installed", ui("wait", "Also installs", 15) or "dependency" not in
              sh(f"cpkg --dry-run install {name}"), ui_last(ui))
        time.sleep(1)
        shot("page")
        plan = sh(f"cpkg --json --dry-run install {name}")
        if int(re.search(r'"download": *(\d+)', plan)[1]) > 10_000_000:
            check("a download can be cancelled", ui("click", "Install") and ui("wait", "Downloading", 10), ui_last(ui))
            time.sleep(1)
            shot("downloading")
            check("and nothing is changed", ui("click", "Cancel") and ui("wait", "Cancelled. Nothing was changed", 15)
                  and not re.search("^[a-z0-9]", sh("cpkg list 2>/dev/null | grep -v '^Nothing\\|^No '"), re.M), ui_last(ui) + sh("cpkg list"))
            shot("cancelled")
            ui("button", "Install", 20)
        check("Install starts", ui("click", "Install"), ui_last(ui))
        time.sleep(0.6)
        shot("installing")
        check("the window reports the installation", ui("button", "Remove", 120), ui_last(ui))
        check("cpkg has really installed it", re.search(rf"^{re.escape(name)} ", sh("cpkg list"), re.M), sh("cpkg list"))
        check("its files are intact", "intact" in sh("cpkg verify"), sh("cpkg verify"))
        shot("installed")
        check("Open starts the program", ui("click", "Open"), ui_last(ui))
        time.sleep(5)
        shot("opened")
        exe = re.search(r"^/usr/bin/\S+", sh(f"cpkg files {name}"), re.M)[0]
        sh(f"sudo pkill -f {os.path.basename(exe)}; sudo pkill -x {name}bin; sleep 1.5")
        check("asks before removing", ui("click", "Remove") and ui("wait", "Your own files", 5), ui_last(ui))
        shot("question")
        sh("sleep 0.5")
        check("the answer Remove is accepted", ui("click", "Remove"), ui_last(ui))
        check("the window offers to install it again", ui("button", "Install", 60), ui_last(ui))
        gone = sh(f"cpkg list | grep '^{name} '; ls {exe} 2>&1")
        check("cpkg has really removed it", "No such file" in gone and name + " " not in gone.split("ls:")[0], gone)
        check("it can be installed again", ui("click", "Install") and ui("button", "Remove", 120), ui_last(ui))
        check("no Python error in the app", "Traceback" not in sh("cat /tmp/sw.log"), sh("tail -n 15 /tmp/sw.log"))
        print("app messages:", sh("grep -v '^$' /tmp/sw.log | cut -c1-200 | sort | uniq -c | head -n 8"))
        sh("gsettings set org.gnome.desktop.interface color-scheme default; sleep 2")
        shot("light")
        sh("gsettings set org.gnome.desktop.interface color-scheme prefer-dark; pkill -f connectos-software; sleep 1; " + start_app + "; sleep 5")
        check("lists what is installed", ui("click", "Installed") and ui("wait", "Added because", 10), ui_last(ui))
        time.sleep(1)
        shot("installed-list")
        ui("click", "Updates")
        time.sleep(1)
        shot("updates")
        # The helper must refuse everything but its few commands.
        bad = ["sudo /usr/libexec/connectos-software-helper install --root", "sudo /usr/libexec/connectos-software-helper install /tmp/x.cpkg.tar.zst",
               "sudo /usr/libexec/connectos-software-helper repo keygen", "sudo /usr/libexec/connectos-software-helper"]
        check("the helper refuses options, files and other commands",
              all("started by ConnectOS Software" in sh(c + " 2>&1") for c in bad), sh(bad[0] + " 2>&1"))
    finally:
        q.terminate()
        q.wait()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"Software app: {sum(results)}/{len(results)} passed")
    sys.exit(not all(results))


def ui_last(ui):
    return getattr(ui, "last", "")


if __name__ == "__main__":
    main()

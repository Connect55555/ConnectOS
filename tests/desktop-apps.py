#!/usr/bin/env python3
"""Start applications on a booted ConnectOS live desktop and take pictures.

    tests/desktop-apps.py ISO OUTDIR [APP | dock:NAME | file:mp4 | file:webm ...]

APP is a desktop file name without .desktop; dock:NAME clicks that dock icon with
the mouse; file:mp4 opens a video of that type, and its picture must also move.

An application passes if, after it was started from its menu entry, a window
really appears on the screen and nothing crashed. A window counts when at least
4% of the screen changed and stays changed."""
import importlib.util
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import tempfile
import time

here = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("qt", here / "qemu-test.py")
qt = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(qt)

DEFAULT = ["org.gnome.Nautilus", "org.gnome.Epiphany", "org.gnome.Terminal", "org.gnome.Settings",
           "org.gnome.Loupe", "org.gnome.Evince", "org.gnome.FileRoller", "org.gnome.tweaks",
           "connectos-browser", "vlc", "org.gnome.TextEditor", "org.gnome.SystemMonitor", "org.gnome.Calculator",
           "org.gnome.clocks", "org.gnome.Weather", "org.gnome.Maps", "org.gnome.Showtime",
           "org.gnome.baobab", "org.gnome.DiskUtility", "org.gnome.Logs", "org.gnome.seahorse.Application",
           "org.gnome.SimpleScan", "gucharmap", "file:mp4", "file:webm",
           # last of the programs: its permission question stays open and covers the others
           "org.gnome.Snapshot",
           "dock:Files", "dock:Web", "dock:Terminal", "dock:Settings", "dock:Apps"]
DEFAULT_KDE = ["org.kde.dolphin", "org.kde.konsole", "systemsettings", "org.kde.kate", "org.kde.gwenview",
               "org.kde.okular", "org.kde.ark", "org.kde.spectacle", "org.kde.plasma-systemmonitor",
               "org.kde.kinfocenter", "connectos-browser", "vlc", "file:mp4", "file:webm", "org.connectos.Software"]
# Where the icons of the untouched dock are on a 1280x800 screen.
DOCK = {"Installer": 504, "Files": 553, "Web": 600, "Software": 649, "Terminal": 696, "Settings": 744, "Apps": 787}
DOCK_Y = 756


class Qmp:
    def __init__(self, path):
        for _ in range(100):
            try:
                self.s = socket.socket(socket.AF_UNIX)
                self.s.connect(path)
                break
            except OSError:
                time.sleep(0.1)
        self.f = self.s.makefile("rw")
        self.f.readline()
        self.cmd("qmp_capabilities")

    def cmd(self, name, **args):
        self.f.write(json.dumps({"execute": name, "arguments": args}) + "\n")
        self.f.flush()
        while True:
            r = json.loads(self.f.readline())
            if "return" in r or "error" in r:
                return r

    def key(self, *keys):
        self.cmd("send-key", keys=[{"type": "qcode", "data": k} for k in keys])

    def click(self, x, y):
        self.cmd("input-send-event", events=[
            {"type": "abs", "data": {"axis": a, "value": int(v * 32767 / size)}} for a, v, size in (("x", x, 1280), ("y", y, 800))])
        time.sleep(0.5)
        for down in (True, False):
            self.cmd("input-send-event", events=[{"type": "btn", "data": {"down": down, "button": "left"}}])
            time.sleep(0.1)

    def shot(self, png):
        ppm = str(png) + ".ppm"
        for left in (3, 2, 1, 0):       # a busy host sometimes leaves half a picture
            self.cmd("screendump", filename=ppm)
            if subprocess.run(["convert", ppm, str(png)], check=not left).returncode == 0:
                break
            time.sleep(0.5)
        os.unlink(ppm)


def changed(a, b):
    """Share of the screen that differs between two pictures."""
    for _ in range(4):
        r = subprocess.run(["compare", "-metric", "AE", "-fuzz", "6%", str(a), str(b), "null:"], capture_output=True, text=True)
        # 0: same, 1: different, 2: could not compare. A warning after the number counts as "could not" too.
        if r.returncode < 2 and re.fullmatch(r"[\d.e+]+", r.stderr.strip()):
            return float(r.stderr) / (1280 * 800)
        time.sleep(0.5)
    raise RuntimeError(f"compare {a} {b}: {r.stderr.strip()}")


def start(app):
    """Shell command that starts an application the way the desktop does."""
    return (f"f=/usr/share/applications/{app}.desktop; if grep -q ^DBusActivatable=true $f; then "
            # gio launch leaves before its D-Bus message is sent, so send it here
            f"gdbus call --session -d {app} -o /{app.replace('.', '/')} -m org.freedesktop.Application.Activate '{{}}' >/tmp/a.log 2>&1; "
            # in the desktop's session, not that of the serial console, or polkit refuses
            f"else (systemd-run --user --scope -q gio launch $f >/tmp/a.log 2>&1 &); fi; true")


def start_file(kind):
    """Make a video whose colours keep changing, and open it with its default program."""
    codec = {"mp4": "-c:v libx264 -c:a aac", "webm": "-c:v libvpx-vp9 -deadline realtime -cpu-used 8 -c:a libopus"}[kind]
    return (f"[ -s /tmp/test.{kind} ] || ffmpeg -loglevel error -y -f lavfi -i testsrc2=size=640x360:rate=25 -f lavfi -i sine=440 "
            f"-t 40 -vf 'hue=H=t' {codec} /tmp/test.{kind}; (systemd-run --user --scope -q xdg-open /tmp/test.{kind} >/tmp/a.log 2>&1 &); true")


def main():
    iso, out = sys.argv[1], pathlib.Path(sys.argv[2])
    apps = sys.argv[3:]
    out.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="connectos-apps-")
    q = subprocess.Popen(["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-machine", "q35", "-m", "4096", "-smp", "4",
                          "-cdrom", iso, "-boot", "d", "-device", "virtio-vga,xres=1280,yres=800", "-display", "none",
                          "-netdev", "user,id=n0", "-device", "virtio-net-pci,netdev=n0",
                          "-device", "qemu-xhci", "-device", "usb-kbd", "-device", "usb-tablet",
                          "-serial", f"unix:{tmp}/serial,server=on,wait=off", "-qmp", f"unix:{tmp}/qmp,server=on,wait=off"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    bad = 0
    try:
        ser = qt.Serial(f"{tmp}/serial", open(f"{tmp}/log", "w"))
        qmp = Qmp(f"{tmp}/qmp")
        if not ser.wait_for(r"live@connectos-live\S*?:.*?[$#] ?", 100):
            sys.exit("did not boot")
        ser.send(f"export PS1='{qt.PROMPT}' TERM=dumb; stty -echo\n")
        ser.wait_for(re.escape(qt.PROMPT), 10)
        ser.run("export XDG_RUNTIME_DIR=/run/user/$(id -u) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus")
        kde = "yes" in ser.run("test -x /usr/bin/plasmashell && echo yes || echo no")
        apps = apps or (DEFAULT_KDE if kde else DEFAULT)
        target = "plasma-workspace.target" if kde else "gnome-session.target"
        ser.run(f"for i in $(seq 60); do systemctl --user is-active -q {target} && break; sleep 1; done; sleep {12 if kde else 6}")
        ser.run("export $(systemctl --user show-environment | grep -E '^(WAYLAND_DISPLAY|DISPLAY|XAUTHORITY|XDG_CURRENT_DESKTOP|KDE_SESSION_VERSION|KDE_FULL_SESSION)=')")
        qmp.key("esc")
        time.sleep(3)
        qmp.shot(out / "00-desktop.png")
        base = out / "base.png"
        for n, app in enumerate(apps, 1):
            pic = out / f"{n:02}-{app.replace(':', '-')}.png"
            ser.run("date +%s >/tmp/t0")
            qmp.shot(base)
            t0, seen = time.monotonic(), None
            if app.startswith("dock:"):
                qmp.click(DOCK[app[5:]], DOCK_Y)
            elif app.startswith("file:"):
                ser.run(start_file(app[5:]), timeout=60)
            else:
                ser.run(start(app))
            while time.monotonic() - t0 < 30:
                time.sleep(1)
                qmp.shot(pic)
                if changed(base, pic) > 0.04:
                    seen = time.monotonic() - t0
                    time.sleep(3)           # let it finish drawing
                    qmp.shot(pic)
                    break
            errs = ser.run("journalctl -b --no-pager -q --since @$(cat /tmp/t0) | "
                           "grep -E 'dumped core|segfault at|JS ERROR|plasmashell.*Error loading QML|cannot open shared|Traceback|ImportError' | cut -c1-200 | head -n 5")
            ok = seen is not None and changed(base, pic) > 0.04 and not errs
            if ok and app.startswith("file:"):      # does the picture move?
                qmp.shot(out / "now.png")
                if changed(pic, out / "now.png") < 0.04:
                    ok, errs = False, "the picture stands still"
            bad += not ok
            print(f"[{'PASS' if ok else 'FAIL'}] {app}: " + (f"window after {seen:.0f} s" if seen else "no window in 30 s"), flush=True)
            if errs or not ok:
                print("       " + (errs + "\n" + (ser.run("tail -n 6 /tmp/a.log | cut -c1-200") or "")).strip().replace("\n", "\n       "))
            if app == "dock:Apps":
                qmp.key("esc")
                time.sleep(1)
                qmp.key("esc")
            else:
                if app == "org.gnome.Snapshot":     # its question about the camera blocks everything else
                    qmp.key("esc")
                    time.sleep(1)
                qmp.key("alt", "f4")
            if "Installer" in app:       # it asks before it closes
                ser.run("sudo pkill -x calamares")
            for _ in range(10):
                time.sleep(1)
                qmp.shot(out / "now.png")
                if changed(base, out / "now.png") < 0.02:
                    break
        print(ser.run("fc-match Inter; fc-match sans-serif; gsettings get org.gnome.desktop.interface font-name 2>/dev/null; "
                      "ls ~; df -h / | tail -1; free -m | sed -n 2p; systemctl --failed --no-legend --plain"))
    finally:
        q.terminate()
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)

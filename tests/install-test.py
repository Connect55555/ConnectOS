#!/usr/bin/env python3
"""Install ConnectOS on an empty virtual disk, start from it and check the result.

    tests/install-test.py ISO OUT-DIR bios|uefi [--edition kde|gnome] [--keep] [--beside DISK] [--usb] [--sata]

The installer is used as a person would: with the mouse and the keyboard, on a
screen of 1280x800. Then the machine starts again without the ISO, somebody signs
in at the login screen, and the checks run as that user. OUT-DIR gets pictures of
every page and the installer's log. --usb starts the ISO
as a USB stick and not as a DVD, --sata installs on a SATA disk: both as on real computers.
With --beside, DISK (made by --keep, with
the same firmware) already holds a ConnectOS: the new one is installed next to it (DISK
itself is not changed), and both are started from the GRUB menu. Exit status: 0 only if every check passed.
"""
import argparse
import importlib.util
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

here = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("da", here / "desktop-apps.py")
da = importlib.util.module_from_spec(spec)
spec.loader.exec_module(da)
qt = da.qt

NAME, USER, PASSWORD = "Anna Tester", "annat", "glass123"
SHELL = {"kde": "plasmashell", "gnome": "gnome-shell"}
KEYS = {" ": ["spc"], "-": ["minus"], "@": ["shift", "2"], "/": ["slash"]}
# Places in the installer's window (1024x716, in the middle of the screen).
# The first choice on the partitions page: "Erase disk" on an empty disk, "Install
# alongside" next to another system; for that, OLD is its partition in the bar.
PLACES = {"kde": {"FIRST": (334, 149), "OLD": (900, 578), "NAME": (423, 127), "PASS1": (423, 319), "PASS2": (633, 319)},
          "gnome": {"FIRST": (334, 133), "OLD": (900, 543), "NAME": (426, 118), "PASS1": (426, 292), "PASS2": (631, 292)}}

CHECKS = [
    ("root is the new partition", "findmnt -no FSTYPE /", r"^ext4$"),
    ("root can be written to", "findmnt -no OPTIONS /", r"^rw,"),
    ("swap file in use", "swapon --show=NAME --noheadings", r"^/swapfile$"),
    ("nothing of the ISO is mounted", "ls /run/connectos 2>/dev/null | wc -l", r"^0$"),
    ("system is running", "systemctl is-system-running --wait", r"^running$"),
    ("no failed units", "systemctl --failed --no-legend | wc -l", r"^0$"),
    ("no 'live' user", "getent passwd live | wc -l", r"^0$"),
    ("the new user may administer", "id -nG", r"\bwheel\b"),
    ("sudo asks for the password", "sudo -k; sudo -n true 2>/dev/null && echo open || echo asks", r"^asks$"),
    ("sudo takes the password", f"echo {PASSWORD} | sudo -S id -u 2>/dev/null", r"^0$"),
    ("root has no password", "sudo passwd -S root", r"^root L"),
    ("no live-only rules left",
     "sudo find /etc /home /usr/share/applications \\( -name '*connectos-live*' -o -name 'autologin.conf' "
     "-o -name 'org.connectos.Installer.desktop' \\) | wc -l", r"^0$"),
    ("own machine id", "[ $(wc -c < /etc/machine-id) = 33 ] && echo yes || echo no", r"^yes$"),
    ("language set", "cat /etc/locale.conf | head -n1", r"^LANG=en_US.UTF-8$"),
    ("time zone set", "readlink /etc/localtime", r"New_York$"),
    ("host name set", "hostname; grep -c \"$(hostname)\" /etc/hosts", r"^1$"),
    ("GRUB menu has one ConnectOS", "sudo grep -c \"^menuentry 'ConnectOS\" /boot/grub/grub.cfg", r"^1$"),
    ("package manager works", "sudo cpkg update", r"^\d+ upgrades? available"),
    ("network: DNS resolves", "getent hosts linuxfromscratch.org >/dev/null && echo ok || echo fail", r"^ok$"),
    ("no program crashed", "sudo journalctl -b --no-pager -q -o cat | grep -E 'dumped core|segfault at' || echo none", r"^none$"),
]
UEFI_CHECKS = [
    ("started through UEFI", "test -d /sys/firmware/efi && echo uefi", r"^uefi$"),
    ("EFI partition mounted", "findmnt -no FSTYPE /boot/efi", r"^vfat$"),
    ("firmware knows ConnectOS", "sudo efibootmgr | grep -c ConnectOS", r"^[1-9]"),
    ("fallback loader there", "sudo find /boot/efi -iname bootx64.efi | wc -l", r"^1$"),
]


class Machine:
    usb = sata = False
    cache = "unsafe"      # fast; a machine that is killed loses what was saved last

    def __init__(self, tmp, disk, fw, iso=None):
        for s in ("serial", "qmp"):
            (tmp / s).unlink(missing_ok=True)
        cmd = ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-machine", "q35", "-m", "4096", "-smp", "4",
               "-device", "virtio-vga,xres=1280,yres=800", "-display", "none",
               "-netdev", "user,id=n0", "-device", "virtio-net-pci,netdev=n0",
               "-audiodev", "none,id=snd0", "-device", "intel-hda", "-device", "hda-duplex,audiodev=snd0",
               "-device", "qemu-xhci", "-device", "usb-kbd", "-device", "usb-tablet",
               "-drive", f"file={disk},if={'none,id=hd' if self.sata else 'virtio'},format=qcow2,discard=unmap,cache={self.cache}",
               "-serial", f"unix:{tmp}/serial,server=on,wait=off", "-qmp", f"unix:{tmp}/qmp,server=on,wait=off"]
        if self.sata:
            cmd += ["-device", "ide-hd,drive=hd,bus=ide.0,model=TESTDISK"]
        if iso and self.usb:
            cmd += ["-drive", f"if=none,id=stick,format=raw,readonly=on,file={iso}", "-device", "usb-storage,drive=stick,bootindex=0"]
        elif iso:
            cmd += ["-cdrom", iso, "-boot", "d"]
        if fw == "uefi":
            nvram = tmp / "nvram"
            if not nvram.exists():
                shutil.copy(qt.first(qt.OVMF_VARS), nvram)
            cmd += ["-drive", f"if=pflash,format=raw,readonly=on,file={qt.first(qt.OVMF_CODE)}",
                    "-drive", f"if=pflash,format=raw,file={nvram}"]
        self.q = subprocess.Popen(cmd)
        self.ser = qt.Serial(f"{tmp}/serial", open(tmp / "log", "a"))
        self.qmp = da.Qmp(f"{tmp}/qmp")

    def type(self, text):
        for ch in text:
            self.qmp.key(*(KEYS.get(ch) or (["shift", ch.lower()] if ch.isupper() else [ch])))
            time.sleep(0.07)

    def menu(self, out):
        """Wait for the GRUB menu: the blue bar behind the chosen line. Returns that
        line's number, or 0."""
        end = time.time() + 40
        while time.time() < end:
            self.qmp.shot(out)
            rgb = subprocess.run(["convert", str(out), "-crop", "1x230+900+345", "-depth", "8", "rgb:-"],
                                 capture_output=True).stdout
            blue = [y for y in range(len(rgb) // 3) if rgb[3 * y + 2] > 200 and rgb[3 * y] < 110]
            if len(rgb) == 690 and 40 < len(blue) < 80 and blue[-1] - blue[0] < 80:     # one bar of 66 pixels
                return 1 + round((blue[0] - 5) / 55)
            time.sleep(0.3)
        return 0

    def login(self):
        """Log in on a text console and open the serial one for the checks."""
        # Typed without seeing the screen: on a busy computer, try the next console.
        for console in ("f3", "f4", "f5"):
            self.qmp.key("ctrl", "alt", console); time.sleep(4)
            for text, wait in ((USER, 3), (PASSWORD, 4), ("sudo systemctl start serial-getty@ttyS0", 2), (PASSWORD, 3)):
                self.type(text); self.qmp.key("ret"); time.sleep(wait)
            self.ser.send("\n")
            if self.ser.wait_for("login: ", 20):
                self.ser.send(USER + "\n"); self.ser.wait_for("assword: ", 15); self.ser.send(PASSWORD + "\n")
                if self.ser.wait_for(rf"{USER}@\S*?:.*?[$#] ?", 20):
                    self.shell()
                    return True
        return False

    def shell(self):
        self.ser.send(f"export PS1='{qt.PROMPT}' TERM=dumb; stty -echo\n")
        self.ser.wait_for(re.escape(qt.PROMPT), 10)
        self.ser.run("export XDG_RUNTIME_DIR=/run/user/$(id -u) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus")

    def off(self, command):
        self.ser.send(command + "\n")
        t = time.time()
        while time.time() - t < 150:
            # Keep reading: a full serial line would hold up the shutdown.
            self.ser.read()
            if self.q.poll() is not None:
                return time.time() - t
            time.sleep(0.2)
        self.q.kill()
        self.q.wait()
        return None


def install(m, out, edition, beside):
    if not m.ser.wait_for(r"live@connectos-live\S*?:.*?[$#] ?", 240):
        m.qmp.shot(out / "live-failed.png")
        sys.exit("the live system did not start")
    m.shell()
    m.ser.run(f"for i in $(seq 90); do pgrep -u live -x {SHELL[edition]} >/dev/null && break; sleep 1; done; sleep 12")
    m.ser.run("export $(systemctl --user show-environment | grep -E '^(WAYLAND_DISPLAY|DISPLAY|XDG_CURRENT_DESKTOP|XAUTHORITY)=')")
    m.qmp.shot(out / "live-desktop.png")
    if edition == "gnome":      # it starts in the overview
        m.qmp.key("esc"); time.sleep(2)
    m.ser.run(da.start("org.connectos.Installer"))
    m.ser.run("for i in $(seq 40); do pgrep -x calamares >/dev/null && break; sleep 1; done; sleep 9")

    at = PLACES[edition]

    def page(name, wait=5):
        time.sleep(wait)
        m.qmp.shot(out / f"{name}.png")

    page("1-welcome", 1)
    m.qmp.key("alt", "n"); page("2-location")
    m.qmp.key("alt", "n"); page("3-keyboard")
    m.qmp.key("alt", "n"); page("4-partitions", 8)
    m.qmp.click(*at["FIRST"]); page("4-partitions-chosen")
    if beside:
        m.qmp.click(*at["OLD"]); page("4-partitions-old")
    m.qmp.key("alt", "n"); page("5-users")
    m.qmp.click(*at["NAME"]); m.type(NAME)
    m.qmp.click(*at["PASS1"]); m.type(PASSWORD)
    m.qmp.click(*at["PASS2"]); m.type(PASSWORD)
    page("5-users-filled", 2)
    m.qmp.key("alt", "n"); page("6-summary")
    m.qmp.key("alt", "i"); page("6-confirm", 3)
    m.qmp.key("ret"); page("7-installing", 20)
    log = "/root/.cache/calamares/session.log"
    t = time.time()
    done = None
    while time.time() - t < 900 and not done:
        done = m.ser.run(f"sudo grep -aoE 'Starting job.*\\( ([0-9]+) / \\1 \\)|Installation failed.*' {log} | tail -n1")
        time.sleep(3)
    page("8-finished", 8)
    (out / "installer.log").write_text(m.ser.run(f"sudo cat {log}", 60) or "")
    left = m.ser.run("findmnt -rno TARGET | grep -c calamares; pgrep -x rsync | wc -l")
    return bool(done) and "failed" not in done and left == "0\n0", f"{int(time.time() - t)} s copying; {done}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iso")
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("firmware", choices=["bios", "uefi"])
    ap.add_argument("--edition", choices=["kde", "gnome"], default="kde")
    ap.add_argument("--beside", metavar="DISK", help="install next to the ConnectOS on this disk (it is not changed)")
    ap.add_argument("--keep", action="store_true", help="keep the installed disk in OUT-DIR")
    ap.add_argument("--usb", action="store_true", help="the ISO is a USB stick, not a DVD")
    ap.add_argument("--sata", action="store_true", help="the disk is a SATA disk")
    a = ap.parse_args()
    Machine.usb, Machine.sata = a.usb, a.sata
    a.out.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="connectos-install-", dir="/var/tmp"))
    disk = tmp / "disk.qcow2"
    if a.beside:
        # Only the changes go to the new file: the old disk stays as it is.
        subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", "-F", "qcow2",
                        "-b", str(pathlib.Path(a.beside).resolve()), str(disk)], check=True)
    else:
        subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", str(disk), "40G"], check=True)
    results = []
    m = None

    def note(name, ok, text=""):
        results.append(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"\n       {text}" if text else ""), flush=True)

    def off(name, m, command):
        # 20 seconds is long, but tells a slow computer from one that is stuck.
        s = m.off(command)
        note(name, s is not None and s < 20, "still on after 150 s" if s is None else f"{s:.0f} s")

    try:
        m = Machine(tmp, disk, a.firmware, a.iso)
        ok, text = install(m, a.out, a.edition, a.beside)
        note("installation finished", ok, text)
        disk_errors = m.ser.run("sudo dmesg | grep -iE 'I/O error|ata[0-9.]+: .*(exception|failed|timeout|reset|error)|EXT4-fs.*error' | head -n 25", 30)
        note("no disk error while installing", disk_errors == "", disk_errors)
        off("the live system switches off", m, "sudo systemctl poweroff")
        if ok:
            m = Machine(tmp, disk, a.firmware)
            note("GRUB shows its menu in the ConnectOS design", m.menu(a.out / "9-grub.png") == 1)
            time.sleep(38)
            m.qmp.shot(a.out / "10-login.png")
            shell = m.login()
            note("starts from the disk, without the ISO; the user can log in", shell)
            if shell:
                checks = CHECKS + (UEFI_CHECKS if a.firmware == "uefi" else [])
                if a.beside:
                    checks = [c for c in checks if c[0] != "GRUB menu has one ConnectOS"] + [
                        ("GRUB menu has the other system too",
                         "sudo grep -c \"^menuentry 'ConnectOS\" /boot/grub/grub.cfg", r"^2$")]
                    mine = m.ser.run("findmnt -no SOURCE /")
                for name, cmd, rx in checks:
                    got = m.ser.run(cmd)
                    last = got.splitlines()[-1] if got else ""
                    note(name, re.search(rx, last) is not None, got if got is not None else "(timeout)")
                # The login screen: gdm wants the user chosen first.
                m.qmp.key("ctrl", "alt", "f1"); time.sleep(3)
                if a.edition == "gnome":
                    m.qmp.key("ret"); time.sleep(2)
                else:
                    m.qmp.click(640, 487)
                m.type(PASSWORD); m.qmp.key("ret"); time.sleep(25)
                m.qmp.shot(a.out / "11-desktop.png")
                got = m.ser.run(f"pgrep -u {USER} -x {SHELL[a.edition]} | wc -l")
                note("signs in at the login screen, the desktop starts", got == "1", got)
                off("switches off", m, f"echo {PASSWORD} | sudo -S systemctl poweroff")
                if a.beside:
                    m = Machine(tmp, disk, a.firmware)
                    m.menu(a.out / "12-grub.png")
                    for _ in range(2):      # below "Advanced options"
                        m.qmp.key("down"); time.sleep(0.4)
                    m.qmp.shot(a.out / "12-grub-other.png")
                    m.qmp.key("ret"); time.sleep(42)
                    m.qmp.shot(a.out / "13-other-login.png")
                    ok = m.login()
                    got = ok and m.ser.run("findmnt -no SOURCE /; systemctl is-system-running --wait; "
                                           "systemctl --failed --no-legend")
                    ok = ok and got.splitlines()[0] != mine and got.splitlines()[1:] == ["running"]
                    note("the other system starts from the same menu", bool(ok), f"new: {mine}; other: {got}")
                    m.off(f"echo {PASSWORD} | sudo -S systemctl poweroff")
        if a.keep:
            shutil.move(disk, a.out / f"installed-{a.firmware}.qcow2")
    finally:
        if m and m.q.poll() is None:
            m.q.terminate()
            m.q.wait()
        shutil.copy(tmp / "log", a.out / "serial.log")
        shutil.rmtree(tmp)
    print(f"install-test: {a.firmware}, {a.edition}: {sum(results)}/{len(results)} passed")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()

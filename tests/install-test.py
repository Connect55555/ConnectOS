#!/usr/bin/env python3
"""Install ConnectOS on an empty virtual disk, start from it and check the result.

    tests/install-test.py ISO OUT-DIR bios|uefi [--edition kde|gnome] [--keep]

The installer is used as a person would: with the mouse and the keyboard, on a
screen of 1280x800. Then the machine starts again without the ISO, somebody signs
in at the login screen, and the checks run as that user. OUT-DIR gets pictures of
every page and the installer's log. Exit status: 0 only if every check passed.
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
NEXT, ERASE, FULLNAME = (1002, 736), (334, 149), (423, 127)
PASS1, PASS2, CONFIRM = (423, 319), (633, 319), (747, 453)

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
    ("no program crashed", "sudo journalctl -b --no-pager -q | grep -cE 'dumped core|segfault at'", r"^0$"),
]
UEFI_CHECKS = [
    ("started through UEFI", "test -d /sys/firmware/efi && echo uefi", r"^uefi$"),
    ("EFI partition mounted", "findmnt -no FSTYPE /boot/efi", r"^vfat$"),
    ("firmware knows ConnectOS", "sudo efibootmgr | grep -c ConnectOS", r"^[1-9]"),
    ("fallback loader there", "sudo find /boot/efi -iname bootx64.efi | wc -l", r"^1$"),
]


class Machine:
    def __init__(self, tmp, disk, fw, iso=None):
        for s in ("serial", "qmp"):
            (tmp / s).unlink(missing_ok=True)
        cmd = ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-machine", "q35", "-m", "4096", "-smp", "4",
               "-device", "virtio-vga,xres=1280,yres=800", "-display", "none",
               "-netdev", "user,id=n0", "-device", "virtio-net-pci,netdev=n0",
               "-audiodev", "none,id=snd0", "-device", "intel-hda", "-device", "hda-duplex,audiodev=snd0",
               "-device", "qemu-xhci", "-device", "usb-kbd", "-device", "usb-tablet",
               "-drive", f"file={disk},if=virtio,format=qcow2,discard=unmap",
               "-serial", f"unix:{tmp}/serial,server=on,wait=off", "-qmp", f"unix:{tmp}/qmp,server=on,wait=off"]
        if iso:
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

    def shell(self):
        self.ser.send(f"export PS1='{qt.PROMPT}' TERM=dumb; stty -echo\n")
        self.ser.wait_for(re.escape(qt.PROMPT), 10)
        self.ser.run("export XDG_RUNTIME_DIR=/run/user/$(id -u) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus")

    def off(self, command):
        self.ser.send(command + "\n")
        end = time.time() + 60
        while time.time() < end:
            # Keep reading: a full serial line would hold up the shutdown.
            self.ser.read()
            if self.q.poll() is not None:
                return True
            time.sleep(0.2)
        self.q.kill()
        self.q.wait()
        return False


def install(m, out, edition):
    if not m.ser.wait_for(r"live@connectos-live\S*?:.*?[$#] ?", 120):
        sys.exit("the live system did not start")
    m.shell()
    m.ser.run(f"for i in $(seq 90); do pgrep -u live -x {SHELL[edition]} >/dev/null && break; sleep 1; done; sleep 12")
    m.ser.run("export $(systemctl --user show-environment | grep -E '^(WAYLAND_DISPLAY|DISPLAY|XDG_CURRENT_DESKTOP|XAUTHORITY)=')")
    m.qmp.shot(out / "live-desktop.png")
    m.ser.run(da.start("org.connectos.Installer"))
    m.ser.run("for i in $(seq 40); do pgrep -x calamares >/dev/null && break; sleep 1; done; sleep 9")

    def page(name, wait=5):
        time.sleep(wait)
        m.qmp.shot(out / f"{name}.png")

    page("1-welcome", 1)
    m.qmp.click(*NEXT); page("2-location")
    m.qmp.click(*NEXT); page("3-keyboard")
    m.qmp.click(*NEXT); page("4-partitions", 8)
    m.qmp.click(*ERASE); page("4-partitions-erase")
    m.qmp.click(*NEXT); page("5-users")
    m.qmp.click(*FULLNAME); m.type(NAME)
    m.qmp.click(*PASS1); m.type(PASSWORD)
    m.qmp.click(*PASS2); m.type(PASSWORD)
    page("5-users-filled", 2)
    m.qmp.click(*NEXT); page("6-summary")
    m.qmp.click(*NEXT); page("6-confirm", 3)
    m.qmp.click(*CONFIRM); page("7-installing", 20)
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
    ap.add_argument("--keep", action="store_true", help="keep the installed disk in OUT-DIR")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="connectos-install-", dir="/var/tmp"))
    disk = tmp / "disk.qcow2"
    subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", str(disk), "40G"], check=True)
    results = []
    m = None

    def note(name, ok, text=""):
        results.append(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"\n       {text}" if text else ""), flush=True)

    try:
        m = Machine(tmp, disk, a.firmware, a.iso)
        ok, text = install(m, a.out, a.edition)
        note("installation finished", ok, text)
        note("the live system switches off", m.off("sudo systemctl poweroff"))
        if ok:
            m = Machine(tmp, disk, a.firmware)
            for i in range(1, 9):       # the menu is there for five seconds
                time.sleep(1)
                m.qmp.shot(a.out / f"9-boot-{i}.png")
            time.sleep(32)
            m.qmp.shot(a.out / "10-login.png")
            # A text console, to open the serial one for the checks.
            m.qmp.key("ctrl", "alt", "f3"); time.sleep(3)
            m.type(USER); m.qmp.key("ret"); time.sleep(2)
            m.type(PASSWORD); m.qmp.key("ret"); time.sleep(3)
            m.type("sudo systemctl start serial-getty@ttyS0"); m.qmp.key("ret"); time.sleep(2)
            m.type(PASSWORD); m.qmp.key("ret"); time.sleep(3)
            m.ser.send("\n")
            shell = m.ser.wait_for("login: ", 30)
            if shell:
                m.ser.send(USER + "\n"); m.ser.wait_for("assword: ", 15); m.ser.send(PASSWORD + "\n")
                shell = m.ser.wait_for(rf"{USER}@\S*?:.*?[$#] ?", 20)
            note("starts from the disk, without the ISO; the user can log in", bool(shell))
            if shell:
                m.shell()
                for name, cmd, rx in CHECKS + (UEFI_CHECKS if a.firmware == "uefi" else []):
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
                note("switches off cleanly", m.off(f"echo {PASSWORD} | sudo -S systemctl poweroff"))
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

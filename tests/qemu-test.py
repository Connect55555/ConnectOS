#!/usr/bin/env python3
"""Boot a ConnectOS ISO in QEMU and run functional checks over the serial console.

    tests/qemu-test.py ISO --firmware bios|uefi [--report FILE] [--timeout S]
                           [--screenshot FILE] [--edition base|kde|gnome]
                           [--usb] [--safe] [--gpu DEVICE]

--usb starts the ISO as a USB stick, as real computers do; without it, it is a DVD.
--safe chooses "safe graphics" in the boot menu.

The live image autologins user 'live' on ttyS0. The harness waits for the
shell, runs each check command, and records PASS/FAIL with the output.
Exit status: 0 only if every check passed. Nothing is assumed: a check that
cannot run is a FAIL.
"""
import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time

OVMF_CODE = ["/usr/share/OVMF/OVMF_CODE_4M.fd", "/usr/share/OVMF/OVMF_CODE.fd"]
OVMF_VARS = ["/usr/share/OVMF/OVMF_VARS_4M.fd", "/usr/share/OVMF/OVMF_VARS.fd"]
PROMPT = "CONNECTOS-TEST$ "

# Terminal control sequences: OSC (e.g. systemd's "ESC ] 3008 ; ... ESC \"
# shell-integration markers), CSI (cursor movement, colours) and lone ESCs.
_ESC_RE = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b[@-Z\\-_]")


def strip_escapes(s):
    return _ESC_RE.sub("", s)

BASE_CHECKS = [
    ("os-release identifies ConnectOS", "grep -c '^ID=connectos$' /etc/os-release", r"^1$"),
    ("kernel is the ConnectOS kernel", "uname -r", r"connectos"),
    ("systemd is PID 1", "cat /proc/1/comm", r"^systemd$"),
    ("boot reached a running system", "systemctl is-system-running --wait 2>/dev/null || systemctl is-system-running",
     r"^(running|degraded)$"),
    ("no failed units", "systemctl --failed --no-legend --plain | wc -l", r"^0$"),
    ("live root is an overlay", "findmnt -no FSTYPE /", r"^overlay$"),
    ("network: interface has an IPv4 address", "ip -4 -br addr show scope global | wc -l", r"^[1-9]"),
    ("network: default route", "ip route show default | wc -l", r"^[1-9]"),
    ("network: DNS resolves", "getent hosts linuxfromscratch.org >/dev/null && echo ok || echo fail", r"^ok$"),
    ("time sync service active", "systemctl is-active systemd-timesyncd", r"^active$"),
    ("journal has no emergency/alert messages", "journalctl -b -p 0..1 --no-pager -q | wc -l", r"^0$"),
    ("memory: free reports RAM", "free -m | awk '/Mem:/{print $2}'", r"^[0-9]{3,}"),
    # DRM/KMS: a connected display with a mode. (The legacy /sys/class/graphics/fb0
    # only exists with CONFIG_FB_DEVICE, which desktops do not need.)
    ("display: DRM connector has a mode",
     "for c in /sys/class/drm/card*-*; do [ \"$(cat $c/status 2>/dev/null)\" = connected ] && head -n1 $c/modes; done | head -n1; true",
     r"^\d+x\d+"),
    ("display: graphical console active",
     "journalctl -k -b --no-pager | grep -c 'switching to colour frame buffer device'",
     r"^[1-9]"),
]
UEFI_CHECKS = [
    ("booted via UEFI", "test -d /sys/firmware/efi && echo uefi || echo bios", r"^uefi$"),
    ("efivarfs available", "ls /sys/firmware/efi/efivars | wc -l", r"^[1-9]"),
]
BIOS_CHECKS = [
    ("booted via legacy BIOS", "test -d /sys/firmware/efi && echo uefi || echo bios", r"^bios$"),
]
SAFE_CHECKS = [
    ("safe graphics: chosen, and no driver of a graphics card in use",
     "grep -c nomodeset /proc/cmdline; for c in /sys/class/drm/card[0-9]; do basename $(readlink -f $c/device/driver); done | sort -u",
     r"^(simple-framebuffer|simpledrm)$"),
]
# QEMU's own devices need no firmware, so only real computers would show that it is missing.
FIRMWARE_CHECKS = [
    ("firmware for common graphics, Wi-Fi, Bluetooth and network cards is there",
     "m=$(cd /usr/lib/firmware; for f in nvidia/tu106/gsp/gsp-570.144.bin amdgpu/navi10_pfp.bin radeon/verde_pfp.bin "
     "i915/kbl_dmc_ver1_04.bin iwlwifi-cc-a0-*.ucode iwlwifi-so-a0-gf-a0.pnvm ath10k/QCA6174/hw3.0/board-2.bin "
     "rtw88/rtw8822c_fw.bin mediatek/WIFI_RAM_CODE_MT7961_1.bin rtl_nic/rtl8168h-2.fw intel/ibt-20-1-3.sfi "
     "rtl_bt/rtl8761bu_fw.bin; do [ -s $f ] || echo $f; done); echo missing: ${m:-none}", r"^missing: none$"),
    ("firmware: no broken links", "find /usr/lib/firmware -xtype l | wc -l", r"^0$"),
    ("Wi-Fi: the kernel loads the signed radio rules",
     "sudo modprobe cfg80211; sleep 2; if [ ! -d /sys/module/cfg80211 ]; then echo no cfg80211; "
     "elif journalctl -k -b --no-pager | grep -i 'regulatory.db'; then echo problem; else echo loaded; fi", r"^loaded$"),
]
DESKTOP_CHECKS = {
    "kde": [
        ("display manager active", "systemctl is-active sddm", r"^active$"),
        ("Plasma running for the live user",
         "for i in $(seq 90); do pgrep -u live -x plasmashell >/dev/null && break; sleep 1; done; sleep 8; "
         "pgrep -u live -x plasmashell >/dev/null && echo yes || echo no", r"^yes$"),
        ("live user has a Wayland session",
         "for s in $(loginctl list-sessions --no-legend | awk '{print $1}'); do "
         "loginctl show-session $s -p Name -p Type | paste -sd,; done | grep live | grep -c wayland", r"^1$"),
        ("ConnectOS window frame in use",
         "export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus; "
         "qdbus6 org.kde.KWin /KWin supportInformation | grep -c '__aurorae__svg__ConnectOS-Glass-Dark'", r"^[1-9]"),
        ("ConnectOS Plasma theme in use",
         "kreadconfig6 --file plasmarc --group Theme --key name", r"^ConnectOS-Glass-Frosted$"),
        ("no part of Plasma failed", "systemctl --user --failed --no-legend --plain | wc -l", r"^0$"),
        ("no program crashed",
         "journalctl -b --no-pager -q -o cat | grep -E 'dumped core|segfault at' || echo none", r"^none$"),
        ("audio: PipeWire running", "pgrep -x pipewire >/dev/null && echo yes || echo no", r"^yes$"),
        ("NetworkManager active", "systemctl is-active NetworkManager", r"^active$"),
    ],
    "gnome": [
        ("display manager active", "systemctl is-active gdm", r"^active$"),
        # The login screen is a GNOME Shell too: look for the live user's own one.
        ("GNOME Shell running for the live user",
         "for i in $(seq 90); do pgrep -u live -x gnome-shell >/dev/null && break; sleep 1; done; "
         "pgrep -u live -x gnome-shell >/dev/null && echo yes || echo no", r"^yes$"),
        ("live user has a Wayland session",
         "for s in $(loginctl list-sessions --no-legend | awk '{print $1}'); do "
         "loginctl show-session $s -p Name -p Type | paste -sd,; done | grep live | grep -c wayland", r"^1$"),
        ("Glass extension enabled",
         "export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus; "
         "for i in $(seq 60); do gnome-extensions info connectos-glass@connectos.org 2>/dev/null "
         "| grep -q 'State: ACTIVE' && break; sleep 1; done; "
         "gnome-extensions info connectos-glass@connectos.org | grep -c 'State: ACTIVE'", r"^1$"),
        ("GNOME Shell logged no script errors",
         "journalctl -b --no-pager -q _COMM=gnome-shell | grep -c 'JS ERROR'", r"^0$"),
        ("no program crashed",
         "journalctl -b --no-pager -q -o cat | grep -E 'dumped core|segfault at' || echo none", r"^none$"),
        ("audio: PipeWire running", "pgrep -x pipewire >/dev/null && echo yes || echo no", r"^yes$"),
        ("NetworkManager active", "systemctl is-active NetworkManager", r"^active$"),
    ],
}


def first(paths):
    for p in paths:
        if os.path.exists(p):
            return p
    return None


class Serial:
    def __init__(self, path, log):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        for _ in range(100):
            try:
                self.s.connect(path)
                break
            except OSError:
                time.sleep(0.1)
        self.s.settimeout(0.5)
        self.buf = ""
        self.log = log

    def read(self):
        try:
            d = self.s.recv(65536).decode("utf-8", "replace")
        except socket.timeout:
            return ""
        except OSError:
            return ""
        self.log.write(d)
        self.log.flush()
        self.buf += d
        return d

    def wait_for(self, pattern, timeout):
        rx = re.compile(pattern)
        end = time.time() + timeout
        while time.time() < end:
            self.read()
            m = rx.search(self.buf)
            if m:
                self.buf = self.buf[m.end():]
                return True
        return False

    def send(self, text):
        self.s.sendall(text.encode())

    def run(self, cmd, timeout=120):
        # The markers are written with an empty quote pair inside them, so
        # they appear verbatim only in the command's *output*, never in the
        # echoed command line (which the console may also mangle with
        # line-editing escape codes).
        tag = str(int(time.time() * 1000))
        start, end_m = f"__START_{tag}__", f"__END_{tag}__"
        self.buf = ""
        self.send(f'echo "__ST""ART_{tag}__"; {cmd}; echo "__E""ND_{tag}__"\n')
        end = time.time() + timeout
        while time.time() < end:
            self.read()
            clean = strip_escapes(self.buf)
            if end_m in clean and start in clean:
                out = clean.split(start, 1)[1].split(end_m, 1)[0]
                return out.replace("\r", "").strip()
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iso")
    ap.add_argument("--firmware", choices=["bios", "uefi"], required=True)
    ap.add_argument("--edition", choices=["base", "kde", "gnome"], default="base")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--report", default=None)
    ap.add_argument("--screenshot", default=None)
    ap.add_argument("--memory", default="4096")
    ap.add_argument("--usb", action="store_true", help="the ISO is a USB stick, not a DVD")
    ap.add_argument("--safe", action="store_true", help="choose 'safe graphics' in the boot menu")
    ap.add_argument("--gpu", default=None, help="QEMU's graphics card (virtio-vga, with --safe VGA)")
    ap.add_argument("--exec", action="append", default=[], metavar="CMD",
                    help="diagnostic: run CMD in the booted system and print its output "
                         "(repeatable); skips the normal checks")
    a = ap.parse_args()

    if not shutil.which("qemu-system-x86_64"):
        sys.exit("qemu-system-x86_64 not installed")
    tmp = tempfile.mkdtemp(prefix="connectos-qemu-")
    sock, qmp = os.path.join(tmp, "serial.sock"), os.path.join(tmp, "qmp.sock")
    serial_log = open(os.path.join(tmp, "serial.log"), "w")
    gpu = a.gpu or ("VGA" if a.safe else "virtio-vga")
    cmd = ["qemu-system-x86_64", "-m", a.memory, "-smp", "4", "-machine", "q35",
           "-netdev", "user,id=n0", "-device", "virtio-net-pci,netdev=n0",
           "-vga", "none", "-device", gpu, "-display", "egl-headless" if gpu.startswith("virtio-vga-gl") else "none",
           "-audiodev", "none,id=snd0", "-device", "intel-hda", "-device", "hda-duplex,audiodev=snd0",
           "-serial", f"unix:{sock},server=on,wait=off",
           "-qmp", f"unix:{qmp},server=on,wait=off"]
    if a.usb:
        cmd += ["-device", "qemu-xhci", "-drive", f"if=none,id=stick,format=raw,readonly=on,file={a.iso}",
                "-device", "usb-storage,drive=stick,bootindex=0"]
    else:
        cmd += ["-cdrom", a.iso, "-boot", "d"]
    kvm = os.access("/dev/kvm", os.R_OK | os.W_OK)
    if kvm:
        cmd[1:1] = ["-enable-kvm", "-cpu", "host"]
    if a.firmware == "uefi":
        code, vars_ = first(OVMF_CODE), first(OVMF_VARS)
        if not code or not vars_:
            sys.exit("OVMF firmware not found (apt install ovmf)")
        vcopy = os.path.join(tmp, "vars.fd")
        shutil.copy(vars_, vcopy)
        cmd += ["-drive", f"if=pflash,format=raw,readonly=on,file={code}",
                "-drive", f"if=pflash,format=raw,file={vcopy}"]

    results = []
    t0 = time.time()
    q = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        ser = Serial(sock, serial_log)
        if a.safe:
            ser.wait_for("Start ConnectOS", 60)
            time.sleep(1.5)
            ser.send("\x0e")      # Ctrl+N: one entry down
            time.sleep(0.5)
            ser.send("\r")
        # the coloured prompt puts escape codes around user@host, so match loosely
        booted = ser.wait_for(r"live@connectos-live\S*?:.*?[$#] ?", a.timeout) or \
            ser.wait_for(r"\$ $", 5)
        boot_s = round(time.time() - t0, 1)
        results.append({"check": f"boots to a shell ({a.firmware.upper()}, kvm={kvm})",
                        "ok": bool(booted), "output": f"{boot_s}s"})
        if booted:
            ser.send(f"export PS1='{PROMPT}'; export TERM=dumb; stty -echo 2>/dev/null\n")
            ser.wait_for(re.escape(PROMPT), 10)
            if a.exec:
                for c in a.exec:
                    print(f"$ {c}\n{ser.run(c, timeout=60)}\n", flush=True)
                return 0
            checks = list(BASE_CHECKS) + (SAFE_CHECKS if a.safe else []) + (UEFI_CHECKS if a.firmware == "uefi" else BIOS_CHECKS)
            if a.edition in DESKTOP_CHECKS:
                checks += FIRMWARE_CHECKS + DESKTOP_CHECKS[a.edition]
            for name, c, rx in checks:
                out = ser.run(c)
                ok = out is not None and re.search(rx, out.splitlines()[-1] if out else "", re.M) is not None
                results.append({"check": name, "ok": ok, "output": out if out is not None else "(timeout)"})
        if a.screenshot:
            try:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.connect(qmp)
                s.recv(4096)
                s.sendall(b'{"execute":"qmp_capabilities"}\n')
                s.recv(4096)
                ppm = os.path.join(tmp, "screen.ppm")
                s.sendall(json.dumps({"execute": "screendump", "arguments": {"filename": ppm}}).encode() + b"\n")
                time.sleep(2)
                s.recv(4096)
                subprocess.run(["convert", ppm, a.screenshot], check=True)
            except Exception as e:  # report, do not hide
                results.append({"check": "screenshot", "ok": False, "output": str(e)})
    finally:
        q.terminate()
        try:
            q.wait(10)
        except subprocess.TimeoutExpired:
            q.kill()
        serial_log.close()

    passed = sum(r["ok"] for r in results)
    lines = [f"ConnectOS QEMU test: {os.path.basename(a.iso)} firmware={a.firmware} edition={a.edition}"
             + (" from a USB stick" if a.usb else "") + (" safe graphics" if a.safe else "") + (f" gpu={gpu}" if gpu != "virtio-vga" else ""),
             f"date: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}  kvm: {kvm}",
             f"result: {passed}/{len(results)} checks passed", ""]
    for r in results:
        lines.append(f"[{'PASS' if r['ok'] else 'FAIL'}] {r['check']}")
        if r["output"]:
            lines += ["       " + l for l in str(r["output"]).splitlines()[-5:]]
    report = "\n".join(lines) + "\n"
    print(report)
    if a.report:
        with open(a.report, "w") as f:
            f.write(report)
        shutil.copy(os.path.join(tmp, "serial.log"), a.report + ".serial.log")
    sys.exit(0 if results and all(r["ok"] for r in results) else 1)


if __name__ == "__main__":
    main()

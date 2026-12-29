#!/usr/bin/env python3
"""Install the firmware that the drivers of the ConnectOS kernel can load.

    select-firmware.py FROM TO MODULES-DIR...

FROM is a complete linux-firmware tree (made by its copy-firmware.sh), TO the
firmware directory of the system. Each driver names its files; what no driver of
ours names stays out, which keeps the images below GitHub's limit of 2 GiB.
Drivers that build names while running are covered by EXTRA. The build fails if
a file of REQUIRED, common hardware, is not there."""
import fnmatch
import os
import pathlib
import re
import shutil
import subprocess
import sys

# Bluetooth drivers read the model from the chip and make the name from it.
EXTRA = ["intel/ibt-*.sfi", "intel/ibt-*.ddc", "rtl_bt/*", "mediatek/BT_RAM_CODE_*", "mediatek/*/BT_RAM_CODE_*",
         "brcm/BCM*.hcd", "qca/rampatch_usb_*", "qca/nvm_usb_*"]
# Not for PCs: access points, chips soldered to small boards (SDIO), and compute
# accelerators for servers (AMD Instinct, NVIDIA A100).
LEAVE_OUT = ["ath11k/QCN9074/*", "ath12k/QCN9274/*", "brcm/*-sdio*", "mrvl/sd*", "amdgpu/arcturus_*", "amdgpu/aldebaran_*",
             "amdgpu/gc_9_4_[34]_*", "amdgpu/gc_9_5_0_*", "amdgpu/gc_12_1_0_*", "amdgpu/psp_13_0_6_*", "amdgpu/psp_13_0_12_*",
             "amdgpu/psp_13_0_14_*", "amdgpu/sdma_4_4_*", "amdgpu/vcn_4_0_3*", "amdgpu/vcn_5_0_1*", "nvidia/ga100/*"]
REQUIRED = ["nvidia/tu106/gsp/gsp-570.144.bin", "nvidia/ga102/gsp/gsp-570.144.bin", "nvidia/gp104/gr/fecs_bl.bin",
            "amdgpu/navi10_*", "amdgpu/polaris10_*", "amdgpu/dcn_3_*_dmcub.bin", "radeon/*", "i915/kbl_dmc_*",
            "i915/adlp_guc_*", "iwlwifi-8265-*.ucode", "iwlwifi-cc-a0-*.ucode", "iwlwifi-so-a0-gf-a0-*.ucode",
            "iwlwifi-so-a0-gf-a0.pnvm", "ath10k/QCA6174/hw3.0/*", "ath11k/WCN6855/hw2.0/*",
            "iwlwifi-gl-c0-fm-c0-*.ucode", "iwlwifi-gl-c0-fm-c0.pnvm", "ath12k/WCN7850/hw2.0/*", "rtw88/rtw8822c_fw.bin",
            "rtw88/rtw8821c_fw.bin", "rtw89/rtw8852b_fw*", "rtw89/rtw8852c_fw*", "brcm/brcmfmac43602-pcie.bin",
            "mediatek/WIFI_RAM_CODE_MT7961_1.bin", "rtl_nic/rtl8168h-2.fw", "rtl_bt/*", "intel/ibt-*.sfi"]
# Linux 7.1 has some names with the text of a macro where the number should be.
IWL = re.compile(r"(iwlwifi-.+-)(c?)(\d+|IWL_\w+_MAX)\.ucode$")


def driver_names(directory):
    """The file names in the kernel modules and in the drivers built into the kernel."""
    modules = [str(p) for p in directory.rglob("*.ko*")]
    if not modules:
        sys.exit(f"select-firmware: no kernel modules in {directory}")
    names = set()
    for i in range(0, len(modules), 200):
        out = subprocess.run(["modinfo", "-F", "firmware", *modules[i:i + 200]], check=True, capture_output=True, text=True)
        names.update(out.stdout.split())
    for entry in (directory / "modules.builtin.modinfo").read_bytes().split(b"\0"):
        key, _, value = entry.decode(errors="replace").partition("=")
        if key.endswith(".firmware"):
            names.add(value)
    return names


def main():
    src, dest = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    # Some drivers' directories are links in the tree, so follow them for the names.
    have = sorted(os.path.relpath(os.path.join(d, f), src) for d, _, fs in os.walk(src, followlinks=True) for f in fs)
    known = set(have)
    names = set().union(*(driver_names(pathlib.Path(m)) for m in sys.argv[3:]))

    names = {n for n in names if not any(fnmatch.fnmatch(n, p) for p in LEAVE_OUT)}
    newest = max((int(m[3]) for n in names if (m := IWL.match(n)) and m[2] and m[3].isdigit()), default=0)

    wanted, absent = set(), []
    for name in sorted(names):
        m = IWL.match(name)
        if m:       # the driver names its newest version and also takes older ones: the newest there is
            versions = [(int(v[3]), f) for f in have if (v := IWL.match(f)) and v[1] == m[1]]
            fit = [x for x in versions if x[0] <= (int(m[3]) if m[3].isdigit() else newest)]
            found = [max(fit)[1]] if fit else []
            board = m[1][:-1] + ".pnvm"      # data for the radio, not named by every driver
            found += [board] if fit and board in known else []
        elif "-535.113.01" in name and name.replace("-535.113.01", "-570.144") in known:
            continue    # nouveau tries 570 first
        elif any(c in name for c in "*?["):
            found = fnmatch.filter(have, name)
        else:
            found = [name] if name in known else []
        wanted.update(found)
        if not found:
            absent.append(name)
    for pattern in EXTRA:
        wanted.update(fnmatch.filter(have, pattern))
    wanted = {n for n in wanted if not any(fnmatch.fnmatch(n, p) for p in LEAVE_OUT)}

    # A link needs what it points to, at any step on the way.
    root = src.resolve()
    todo, done = list(wanted), set()
    while todo:
        name = todo.pop()
        if name in done:
            continue
        done.add(name)
        path = src
        for part in pathlib.PurePath(name).parts:
            path = path / part
            if path.is_symlink():
                target = pathlib.Path(os.path.normpath(path.parent / os.readlink(path)))
                if not target.resolve().is_relative_to(root):
                    sys.exit(f"select-firmware: {path} points out of the tree")
                rest = pathlib.PurePath(name).relative_to(path.relative_to(src))
                todo.append(str((target / rest).relative_to(src)))
                out = dest / path.relative_to(src)
                out.parent.mkdir(parents=True, exist_ok=True)
                if not out.is_symlink():
                    out.symlink_to(os.readlink(path))
                break
        else:
            out = dest / name
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, out)
            out.chmod(0o644)

    broken = [str(p) for p in dest.rglob("*") if p.is_symlink() and not p.exists()]
    missing = [p for p in REQUIRED if not fnmatch.filter(wanted, p)]
    size = sum(p.stat().st_size for p in dest.rglob("*") if p.is_file() and not p.is_symlink())
    print(f"select-firmware: {len(wanted)} files of {len(have)}, {size / 1e6:.0f} MB; "
          f"{len(absent)} names that drivers know are not in linux-firmware:")
    print("  " + " ".join(absent))
    if broken or missing:
        sys.exit(f"select-firmware: broken links {broken}, missing {missing}")


main()

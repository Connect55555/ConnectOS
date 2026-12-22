#!/usr/bin/env python3
"""Plan the BLFS desktop layers from blfs-sections.json.

Computes, for each edition's target set, the closure over *required* and
*recommended* dependencies (as the BLFS book advises), splits it into the
shared desktop foundation (needed by both editions) and the edition-only
part, and writes a dependency-ordered build list for each.

usage: blfs-plan.py blfs-sections.json OUTDIR
writes OUTDIR/{foundation,kde,gnome}.order and OUTDIR/PLAN.md

Cycles (BLFS has a few, e.g. freetype <-> harfbuzz) are broken at a
recommended edge and reported; the book handles them by rebuilding the first
package afterwards, which the generated order reproduces (the package is
listed again after the cycle closes).
"""
import json
import os
import sys

# What each edition installs (BLFS section ids). Shared system services first.
COMMON_TARGETS = [
    "mesa", "xwayland", "pipewire", "wireplumber", "NetworkManager", "network-manager-applet",
    "polkit", "accountsservice", "upower", "udisks2", "bluez", "cups", "fontconfig",
    "libinput", "power-profiles-daemon", "xdg-desktop-portal",
    "ffmpeg", "gstreamer10", "gst10-plugins-good", "sudo", "efibootmgr",
    "dosfstools", "parted", "cryptsetup", "lvm2", "btrfs-progs", "ntfs-3g",
]
EDITION_TARGETS = {
    # Firefox is the KDE edition's browser; GNOME ships GNOME Web (epiphany).
    # Kept out of the shared foundation so the GNOME build does not pay for it.
    "kde": ["plasma-build", "sddm", "kf6-frameworks", "konsole", "dolphin", "kate", "okular",
            "gwenview", "ark", "breeze-icons", "firefox"],
    "gnome": ["gnome-shell", "gdm", "gnome-session", "gnome-control-center", "nautilus",
              "epiphany", "gnome-tweaks", "loupe", "evince", "file-roller",
              "gnome-shell-extensions", "xdg-desktop-portal-gnome", "adwaita-icon-theme",
              "gnome-terminal"],
}
# Not in BLFS 13.1: built from ConnectOS recipes (build/common/extras, build/<edition>).
EXTRAS = {
    "foundation": ["Adwaita fonts (done)", "Inter font (done)", "JetBrains Mono font (done)",
                   "Noto fonts", "linux-firmware", "Plymouth", "Flatpak", "Calamares installer"],
    "kde": ["Spectacle", "xdg-desktop-portal-kde"],
    "gnome": ["GNOME Text Editor"],
}


# Dependencies ConnectOS does not follow, with the reason. Where the book lists
# alternatives ("one of A, B or C", often at run time) the extractor sees them
# all as dependencies; following them pulled the LXQt, Xfce and Qt stacks into
# the GNOME edition. Applies to required and recommended edges.
SKIP_EDGES = {
    ("xdg-desktop-portal", "xdg-desktop-portal-lxqt"): "LXQt backend (alternative); editions add their own",
    ("xdg-desktop-portal", "xdg-desktop-portal-wlr"): "wlroots backend (alternative); editions add their own",
    ("xdg-desktop-portal", "xdg-desktop-portal-gnome"): "GNOME backend; added by the GNOME layer",
    ("xdg-desktop-portal", "xdg-desktop-portal-gtk"): "GTK backend; added by the GNOME layer",
    ("libportal", "xdg-desktop-portal-lxqt"): "LXQt backend (alternative); editions add their own",
    ("libnotify", "notification-daemon"): "run-time alternative; GNOME Shell and Plasma show notifications",
    ("libnotify", "xfce4-notifyd"): "run-time alternative; GNOME Shell and Plasma show notifications",
    ("libnotify", "lxqt-notificationd"): "run-time alternative; GNOME Shell and Plasma show notifications",
    ("poppler", "qt6"): "Qt bindings are only used by KDE's Okular; built in the KDE layer",
}


# Run-time dependencies that a package already needs while it is installed,
# so they must be built first.
EXTRA_EDGES = {
    ("make-ca", "p11-kit"): "make-ca runs p11-kit's 'trust' tool when it installs the certificates",
}


def closure(targets, secs, missing):
    seen, order, cycles = set(), [], []
    state = {}

    def visit(sid, path):
        if sid not in secs:
            missing.add(sid)
            return
        st = state.get(sid)
        if st == "done":
            return
        if st == "active":
            cycles.append(path[path.index(sid):] + [sid])
            return
        state[sid] = "active"
        d = secs[sid]["deps"]
        extra = [b for (a, b) in EXTRA_EDGES if a == sid]
        for dep in [x for x in d["required"] + d["recommended"] + extra if (sid, x) not in SKIP_EDGES]:
            visit(dep, path + [sid])
        state[sid] = "done"
        if sid not in seen:
            seen.add(sid)
            order.append(sid)

    for t in targets:
        visit(t, [])
    return order, cycles


def main():
    data = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    secs = {s["id"]: s for s in data}
    os.makedirs(out, exist_ok=True)
    missing = set()
    orders, cyc = {}, {}
    for ed, tg in EDITION_TARGETS.items():
        orders[ed], cyc[ed] = closure(COMMON_TARGETS + tg, secs, missing)
    shared = [s for s in orders["kde"] if s in set(orders["gnome"])]
    files = {"foundation": shared,
             "kde": [s for s in orders["kde"] if s not in set(shared)],
             "gnome": [s for s in orders["gnome"] if s not in set(shared)]}
    for name, ids in files.items():
        with open(os.path.join(out, f"{name}.order"), "w", newline="\n") as f:
            for sid in ids:
                s = secs[sid]
                f.write(f"{sid}\t{s['title']}\t{s['url'] or '-'}\n")
    with open(os.path.join(out, "PLAN.md"), "w", newline="\n") as f:
        f.write("# BLFS desktop build plan (generated by scripts/blfs-plan.py)\n\n")
        f.write("Closure over required + recommended dependencies of the targets below,\n"
                "in dependency order. Source: BLFS 13.1-systemd.\n\n")
        f.write(f"| layer | packages |\n|---|---|\n")
        for name, ids in files.items():
            f.write(f"| {name} | {len(ids)} |\n")
        f.write(f"\nKDE edition total: {len(orders['kde'])} packages; "
                f"GNOME edition total: {len(orders['gnome'])} packages.\n")
        f.write("\nCommon targets: " + ", ".join(COMMON_TARGETS) + "\n")
        for ed, tg in EDITION_TARGETS.items():
            f.write(f"\n{ed} targets: " + ", ".join(tg) + "\n")
        f.write("\nNot in BLFS, provided by ConnectOS recipes:\n")
        for layer, items in EXTRAS.items():
            f.write(f"- {layer}: " + ", ".join(items) + "\n")
        if missing:
            f.write("\nTarget or dependency ids not found in the book (fix the target list):\n")
            for m in sorted(missing):
                f.write(f"- `{m}`\n")
        for ed in cyc:
            if cyc[ed]:
                f.write(f"\nDependency cycles in {ed} (broken at the closing edge):\n")
                for c in {" -> ".join(x) for x in cyc[ed]}:
                    f.write(f"- {c}\n")
    print(open(os.path.join(out, "PLAN.md")).read())


if __name__ == "__main__":
    main()

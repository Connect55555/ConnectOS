#!/usr/bin/env python3
"""Plan the BLFS desktop layers from blfs-sections.json.

Computes, for each edition's target set, the closure over *required* and
*recommended* dependencies (as the BLFS book advises), splits it into the
shared desktop foundation (needed by both editions) and the edition-only
part, and writes a dependency-ordered build list for each.

usage: blfs-plan.py blfs-sections.json OUTDIR
writes OUTDIR/{foundation,kde,gnome}.order and OUTDIR/PLAN.md

Cycles are broken at a recommended edge, never at a required one, and reported.
The dependency left out is built right after the package that wanted it.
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
    "wpa_supplicant",       # run-time dependency of NetworkManager: Wi-Fi
]
EDITION_TARGETS = {
    # The browser is in "kde" here and in APP_TARGETS for GNOME (ConnectOS Browser).
    # Kept out of the shared foundation so the GNOME build does not pay for it.
    "kde": ["plasma-build", "sddm", "kf6-frameworks", "konsole", "dolphin", "kate", "okular",
            "gwenview", "ark", "breeze-icons", "firefox"],
    "gnome": ["gnome-shell", "gdm", "gnome-session", "gnome-control-center", "nautilus",
              "epiphany", "gnome-tweaks", "loupe", "evince", "file-roller",
              "gnome-shell-extensions", "xdg-desktop-portal-gnome", "adwaita-icon-theme",
              "gnome-terminal",
              "bolt"],              # run-time dependency of gnome-control-center
}
# Applications on top of a finished edition, in the order they are built. A
# layer of their own, so that adding one never renumbers or rebuilds the desktop.
APP_TARGETS = {
    "kde": ["nano", "xdg-user-dirs", "git",
            "libadwaita1",          # the Software app
            "gtkmm4"],              # Transmission, from the package repository
    "gnome": ["nano", "xdg-user-dirs", "gnome-system-monitor", "gnome-calculator", "baobab",
              "gnome-logs", "gnome-disk-utility", "gucharmap", "gnome-weather", "gnome-maps",
              "snapshot", "gst-plugins-rs", "gst10-libav", "showtime", "seahorse", "simple-scan",
              "vlc",                # its window needs Qt, which takes long to build
              "firefox"],           # as ConnectOS Browser, see overrides/firefox.sh
}
# Not in BLFS 13.1: built from ConnectOS recipes (build/common/extras, build/<edition>).
EXTRAS = {
    "foundation": ["Adwaita fonts (done)", "Inter font (done)", "JetBrains Mono font (done)",
                   "Noto fonts", "linux-firmware", "Plymouth", "Flatpak", "Calamares installer"],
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
    ("kf6-frameworks", "kf6-intro"): "sets up /opt/kf6; ConnectOS installs KDE in /usr",
    ("kf6-frameworks", "oxygen-icons"): "a second, older icon set; Breeze is the one in use",
    ("plasma-build", "oxygen-icons"): "a second, older icon set; Breeze is the one in use",
    ("kf6-frameworks", "wget"): "the recipes get their sources before the build",
    ("kf6-frameworks", "doxygen"): "documentation for programmers is not built",
    ("kf6-frameworks", "doxypypy"): "documentation for programmers is not built",
    ("kf6-frameworks", "doxyqml"): "documentation for programmers is not built",
    ("kf6-frameworks", "requests"): "only for kapidox, which writes documentation",
    ("kdsoap-ws-discovery-client", "doxygen"): "documentation for programmers is not built",
    ("libproxy", "gi-docgen"): "documentation for programmers is not built",
    ("plasma-build", "xorg-evdev-driver"): "for the X11 session; ConnectOS uses Wayland",
    ("plasma-build", "xorg-wacom-driver"): "for the X11 session; ConnectOS uses Wayland",
    ("plasma-build", "libpcap"): "only for per-program network figures; also in the package repository",
    ("plasma-build", "psutil"): "only for DrKonqi",
    ("plasma-build", "pygdbmi"): "only for DrKonqi",
    ("plasma-build", "sentry-sdk"): "only for DrKonqi, which sends crash reports to KDE",
    ("plasma-build", "urllib3"): "only for DrKonqi",
    ("opencv", "xine-lib"): "Spectacle uses OpenCV for pictures, not for video",
    ("ark", "seven-zip"): "Ark uses 7-Zip once it is installed from the package repository",
    ("ark", "unrar"): "not free software; 7-Zip reads RAR files",
    ("ark", "zip"): "Ark handles ZIP files itself (libzip or libarchive)",
}


# Run-time dependencies that a package already needs while it is installed,
# so they must be built first.
EXTRA_EDGES = {
    ("make-ca", "p11-kit"): "make-ca runs p11-kit's 'trust' tool when it installs the certificates",
    # The book states these in a remark ("built after X"), which the extractor
    # does not read as a dependency.
    ("cairo", "harfbuzz"): "the book: cairo is built after harfbuzz",
    ("pango", "harfbuzz"): "required by pango's build",
    ("NetworkManager", "polkit"): "listed as run time, but its build looks for polkit too",
    ("accountsservice", "json-c"): "required by its meson.build; missing from the book's list",
    ("glycin", "gdk-pixbuf"):"its SVG loader links to gdk-pixbuf",
    ("tesseract", "leptonica"): "required by its configure; missing from the book's list",
    ("xdotool", "xkeyboard-config"): "keyboard layouts, for every desktop: keeps them in the shared foundation",
    ("libcanberra", "gtk3"): "gdm needs libcanberra built after gtk3 (its GTK module)",
}


# Dependencies the book lists as required or recommended, but which are only
# needed at run time or are to be built (or rebuilt) after the package. They
# stay in the plan and are built right after it.
AFTER_EDGES = {
    ("linux-pam", "libpwquality"): "a PAM module: it builds against Linux-PAM",
    ("linux-pam", "shadow"): "the book rebuilds shadow after installing Linux-PAM",
    ("linux-pam", "systemd"): "the book rebuilds systemd after installing Linux-PAM",
    ("cups", "cups-filters"): "printing filters used at run time; they build against cups",
    ("gnome-shell", "gdm"): "run time (screen lock); gdm needs gnome-shell itself",
    ("phonon", "phonon-backend-vlc"): "run-time backend; it builds against phonon",
    ("vala", "graphviz"): "only for valadoc, which the vala override turns off",
    ("gdk-pixbuf", "glycin"): "circular: see REBUILDS",
}

# Packages the book builds a second time: after KEY, build each of VALUE again.
REBUILDS = {
    # gdk-pixbuf without glycin -> librsvg -> glycin -> gdk-pixbuf with glycin
    "glycin": ["gdk-pixbuf"],
}


# Foundation packages that one edition builds again, right after the package given:
# with it, they can do more.
EDITION_REBUILDS = {
    "kde": {"qt6": ["poppler"]},    # Qt bindings for Okular
}


def closure(targets, secs, missing):
    """Dependency order of targets. Restarts after each cycle that would leave
    out a required dependency, with a recommended edge of that cycle deferred."""
    deferred = set(AFTER_EDGES)
    cycles = []
    while True:
        order, open_cycles, bad = walk(targets, secs, missing, deferred)
        if bad is None:
            return order, cycles + open_cycles
        cycles.append(bad)
        edges = [(a, b) for a, b in zip(bad, bad[1:])
                 if b in secs[a]["deps"]["recommended"] and b not in secs[a]["deps"]["required"]
                 and (a, b) not in EXTRA_EDGES]
        if not edges:
            sys.exit("blfs-plan: cycle of required dependencies: " + " -> ".join(bad)
                     + " (add an AFTER_EDGES or SKIP_EDGES entry)")
        deferred.add(edges[-1])


def walk(targets, secs, missing, deferred):
    order, cycles, state = [], [], {}
    bad = []

    def visit(sid, path, hard):
        if bad:
            return
        if sid not in secs:
            missing.add(sid)
            return
        if state.get(sid) == "done":
            return
        if state.get(sid) == "active":
            cycle = path[path.index(sid):] + [sid]
            if hard:
                bad.append(cycle)
            else:
                cycles.append(cycle)
            return
        state[sid] = "active"
        d = secs[sid]["deps"]
        extra = [b for (a, b) in EXTRA_EDGES if a == sid]
        deps = [(x, True) for x in d["required"]] + [(x, False) for x in d["recommended"]] \
            + [(x, True) for x in extra]
        deps = [(x, h) for x, h in deps if (sid, x) not in SKIP_EDGES]
        for dep, h in deps:
            if (sid, dep) not in deferred:
                visit(dep, path + [sid], h)
        if bad:
            return
        state[sid] = "done"
        order.append(sid)
        order.extend(REBUILDS.get(sid, []))
        after.extend(x for x, _ in deps if (sid, x) in deferred)
        # Deferred packages wait until nothing is half-resolved, so that they
        # cannot run into the package that is still being resolved.
        while not path and after and not bad:
            visit(after.pop(0), [], True)

    after = []
    for t in targets:
        visit(t, [], True)
    return order, cycles, (bad[0] if bad else None)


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
    for ed, tg in APP_TARGETS.items():
        full, c = closure(COMMON_TARGETS + EDITION_TARGETS[ed] + tg, secs, missing)
        cyc[ed] += [x for x in c if x not in cyc[ed]]
        files[f"{ed}-apps"] = [s for s in full if s not in set(orders[ed])]
    for ed, again in EDITION_REBUILDS.items():
        for sid, extra in again.items():
            i = files[ed].index(sid) + 1
            files[ed][i:i] = extra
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
        for ed, tg in APP_TARGETS.items():
            f.write(f"\n{ed} applications: " + ", ".join(tg) + "\n")
        f.write("\nNot in BLFS, provided by ConnectOS recipes:\n")
        for layer, items in EXTRAS.items():
            f.write(f"- {layer}: " + ", ".join(items) + "\n")
        if missing:
            f.write("\nTarget or dependency ids not found in the book (fix the target list):\n")
            for m in sorted(missing):
                f.write(f"- `{m}`\n")
        for ed in cyc:
            if cyc[ed]:
                f.write(f"\nDependency cycles in {ed} (broken at a recommended edge):\n")
                for c in {" -> ".join(x) for x in cyc[ed]}:
                    f.write(f"- {c}\n")
    print(open(os.path.join(out, "PLAN.md")).read())


if __name__ == "__main__":
    main()

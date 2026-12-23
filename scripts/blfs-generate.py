#!/usr/bin/env python3
"""Turn blfs-sections.json (from blfs-extract.py) and the build plan (from
blfs-plan.py) into ConnectOS desktop build recipes.

    blfs-generate.py blfs-sections.json PLAN-DIR PROJECT-DIR

Output, one directory per plan layer:
    build/common/blfs/foundation/NNNN-<id>.sh
    build/gnome/NNNN-<id>.sh
    build/kde/NNNN-<id>.sh

Rules (documented in documentation/BUILD-SYSTEM.md, "BLFS recipes"):
  * The book's commands, verbatim, in the book's order. 'user' and 'root'
    blocks both run as root in the edition chroot.
  * Sources: the package tarball, plus every additional download (patch,
    data or helper tarball) that the commands reference as ../<file>, are
    declared as '# SOURCE=' lines with '# MD5=' where the book gives one.
    scripts/fetch-blfs-sources.sh downloads and verifies them.
  * Multi-tarball groups (Xorg libraries, apps, fonts, XCB utilities) list
    their tarballs in an md5 here-document; those become SOURCE lines and the
    book's wget pipeline copies them from /sources instead.
  * Test blocks run only with CONNECTOS_RUN_TESTS=1 (failures are logged).
  * Blocks that are examples for the reader (they contain <placeholders>
    outside here-documents) and interactive or network-only steps are left
    out. Every omission is listed in the recipe header as a DEVIATION.
  * build/common/blfs/overrides/<id>.sh, if present, replaces the generated
    command body (the header and sources are kept). Use it only where the
    book's text cannot run unattended; say why at the top of the override.
"""
import json
import os
import re
import sys

BLFS_VERSION = "13.1-systemd"
PATCH_BASE = "https://www.linuxfromscratch.org/patches/blfs/13.1/"

LAYER_DIRS = {
    "foundation": "build/common/blfs/foundation",
    "gnome": "build/gnome",
    "gnome-apps": "build/gnome-apps",
    "kde": "build/kde",
}

# Sections ConnectOS provides itself or that only describe something.
SKIP = {
    "postlfs-config-profile": "ConnectOS sets up /etc/profile in build/common/60-system-config",
    "x-window-system": "index page of the X Window System chapter",
    "xorg-env": "provided by config/common/blfs/blfs-env.sh (XORG_PREFIX=/usr)",
}

TEST_RE = re.compile(
    r"(\b(make|ninja|meson)\b[^\n]*\b(check|test|tests|check-root|test-suite)\b|"
    r"\bctest\b|\bpytest\b|python3? -m pytest|unittest|testsuite|run[-_]tests?\b|"
    r"\bmake -k check\b|test_summary|\bxvfb-run\b|grep -A9 summary|"
    r"\bsu tester\b|chown -R tester|\btester\b|\bcargo test\b|\bLC_ALL=C make check|"
    r"\bmake check_local\b|x\.py test\b|\^test result:)"
)

# Small changes to a section's commands: id -> (old, new, reason).
SUBST = {
    "gdm": [("-D run-dir=/run/gdm", "-D run-dir=/run/gdm \\\n      -D default-pam-config=lfs",
             "GDM chooses its login rules by the distribution's name and does not know ConnectOS"),
            ("groupadd -g 21 gdm", "getent group gdm >/dev/null || groupadd -g 21 gdm", "can be run again"),
            ("ln -s /dev/null", "ln -sf /dev/null", "can be run again")],
    "cracklib": [("$(hostname)", "connectos", "the build computer's name does not belong in the image")],
    # TODO(kde): build poppler again after qt6, for Okular's Qt bindings.
    "poppler": [("-D ENABLE_QT5=OFF             \\",
                 "-D ENABLE_QT5=OFF             \\\n"
                 "      $([ -d /usr/lib/cmake/Qt6Core ] || echo -D ENABLE_QT6=OFF) \\",
                 "Qt bindings only where Qt is installed (KDE edition)")],
    "evolution-data-server": [("-D WITH_LIBDB=OFF            \\",
                               "-D WITH_LIBDB=OFF            \\\n      -D ENABLE_OAUTH2_WEBKITGTK=OFF \\",
                               "sign-in window for GTK 3 programs; needs the GTK 3 WebKitGTK, which is not built")],
    "samba": [("PYTHON=$PWD/pyvenv/bin/python3             \\\n", "",
               "the Python environment is only for the self-tests, which are not run"),
              ("    --enable-selftest                      \\\n", "", "self-tests are not run")],
    "cups": [("#firefox#", "#xdg-open#", "opens the CUPS page in whichever browser the edition ships")],
    "accountsservice": [
        ("admin_group=adm", "admin_group=wheel", "administrators are the wheel group, as for sudo"),
        ("unix-group:adm", "unix-group:wheel", "administrators are the wheel group, as for sudo")],
}

# Lines that never run unattended.
DROP_LINE_RE = re.compile(r"^\s*(bash -e|exit|logout|passwd\b.*)\s*$"
                          # commands that only show the reader their own hardware
                          r"|^\s*(lspci|lsusb|lsmod|glxinfo|eglinfo|vulkaninfo)\b[^&\\]*$"
                          # starting/stopping a live service: there is no running
                          # service manager in the build chroot (enable is kept)
                          r"|^\s*systemctl (start|stop|restart|reload|status)\b[^&\\]*$"
                          # querying a server the previous line would have started
                          r"|^\s*ldapsearch -x\b[^&\\]*$")

# Memory one compiler may need, in GB, for packages with very large C++ files.
HEAVY = {"webkitgtk": 4, "spidermonkey": 2, "qt6": 2, "nodejs": 2}

# Long builds that go on where they stopped, once this file exists. Only for
# recipes that change nothing in the source tree before building.
RESUME = {"webkitgtk": "build/build.ninja"}

# Whole blocks to leave out, by pattern, with the reason.
DROP_BLOCK_RES = [
    (re.compile(r"^gs -q -dBATCH|^powerprofilesctl|\bmutter --wayland|enchant-2 -d|rsync://fate-suite|^make fate\b|^make fate-rsync"
                r"|\bbundle update\b", re.M), "demonstration or test run, not part of the installation"),
    (re.compile(r"^make install-(iptables|saslauthd|slapd|krb5|sshd)\s*$"),
     "server unit from BLFS Systemd Units; a desktop does not run it by default"),
    (re.compile(r"/etc/systemd/scripts/iptables"),
     "example firewall scripts; the second is for a router and blocks outgoing traffic"),
    (re.compile(r"cat > /etc/krb5\.conf|^/usr/sbin/krb5kdc|^klist\s*$|^ktutil|kadm5\.acl"),
     "Kerberos server/realm setup for a site"),
    (re.compile(r"\A\s*\[(global|homes|printers)\]|\A\s*server string =|systemctl enable (smb|winbind)"),
     "Samba file server setup; GNOME only uses the client library"),
    (re.compile(r"^systemctl --user (set-environment|start)", re.M), "starts a session on a running system"),
    (re.compile(r"^mv -v /usr/share/doc/gnome-session\{"),
     "GNOME Session installs no such folder with docbook=false"),
    (re.compile(r"^mv -v /usr/share/doc/gtkmm-4\.0 "), "moves a manual that is not built (needs Doxygen)"),
    (re.compile(r"90-lfs-google\.conf"), "uses the book's own Google API key; GeoClue's default service is kept"),
    (re.compile(r"mount -v -t efivarfs|mount -o remount"), "changes mounts of a running system"),
    (re.compile(r"\A\s*--with-thin-check="), "alternative configure switches, not a command"),
    (re.compile(r"\bmake fssum\b|/fsck-tests\.sh|rm -rf tests/fsck-tests"), "test suite"),
    (re.compile(r"cp -rv Documentation/\*"), "libinput's HTML manual, which is not built (needs Doxygen and Sphinx)"),
    (re.compile(r"\Amake capi\s*\Z"), "Ruby's C API manual (needs Doxygen, which ConnectOS does not ship)"),
    (re.compile(r"^chmod -v 777 /mnt/usb", re.M), "example for a USB drive mounted by hand"),
    (re.compile(r"\Apython3 -m venv --system-site-packages pyvenv"),
     "downloads Python packages that only Samba's self-tests need"),
    (re.compile(r"/sys/devices/system/cpu/cpufreq"), "changes the CPU governor of the build computer"),
    (re.compile(r"no-dns-update\.conf"), "would stop NetworkManager from passing DNS servers to systemd-resolved"),
    (re.compile(r"~/\.config/gtk-"), "example GTK settings for the user who builds the package"),
    (re.compile(r"\bgit clone\b"), "clones a test-suite repository (network; tests only)"),
    (re.compile(r"patch .*xorg_prefix"), "only for Xorg installed in /opt"),
    (re.compile(r"\bwpa_passphrase SSID\b|systemctl enable wpa_supplicant@"),
     "example network for one interface; NetworkManager runs wpa_supplicant"),
    (re.compile(r"^ln -sv \$XORG_PREFIX/(lib|include|share)/X11 /usr/", re.M),
     "XORG_PREFIX is /usr, so the book's /usr/X11 compatibility links would point at themselves"),
    (re.compile(r"wget http://www\.cacert\.org"), "optional CAcert roots (not shipped by ConnectOS)"),
    (re.compile(r"Makebelieve_CA_Root"), "example of distrusting a made-up certificate authority"),
    (re.compile(r"\bkadmin(\.local)?\b|\bkdb5_util\b|\bkinit\b"), "Kerberos server/realm setup for a site"),
    (re.compile(r"^\s*(ldd|readelf -d)\s+<", re.M), "illustration of how to inspect a binary"),
    (re.compile(r"^su gdm -s /bin/bash[\s\S]*sleep-inactive-ac-type", re.M),
     "the book turns off sleep on AC power; ConnectOS sets its own power defaults"),
    (re.compile(r"usermod -a -G \w+ <username>"), "adds the reader's own account to a group; "
                                                    "ConnectOS's installer creates users"),
]

# <word> the reader is meant to replace; '#include <time.h>' and friends are code.
ARCHIVE_RE = re.compile(r"\.(tar\.\w+|tgz|zip|tar)$")

# Explanations the book prints in a code box; not commands.
PROSE_RE = re.compile(r"^\s*The options used here are", re.M)

# The book's optional "if you wish to build the API documentation" steps. They
# need doxygen, gi-docgen, sphinx or TeX, which ConnectOS does not ship; a block
# that also configures the package itself is kept (its doc options are 'off').
DOC_RE = re.compile(
    r"-D ?docs?=(enabled|true)|-D ?(gtk_doc|gtk-doc|man|man-pages|documentation|doc|api_docs|capi_docs)=(true|enabled)"
    r"|\bdoxygen\b|sphinx-build|\bmake (-C \S+ )?(html|pdf|docs?|man|doxygen)\b|\bninja (docs?|man|html)\b"
    r"|\bpdflatex\b|texi2pdf")
MAIN_BUILD_RE = re.compile(r"\./configure|meson setup|cmake -[DB]|cmake \.\.")
# Installing what such a documentation build produced (after the main install).
DOC_OUTPUT_RE = re.compile(r"docs?/(build|_build|html|man|api|reference|doxygen)\b|doc/html|/html/?\s|\bhtml/\*|"
                           r"\.(pdf|ps|dvi)\b|\.\{[^}\s]*\b(?:pdf|ps|dvi)\b[^}\s]*\}|\bdoxygen\b|docs/[\w.-]+\.1\b")
MAIN_INSTALL_RE = re.compile(r"\b(make|ninja|meson) (-C \S+ )?install\b(?!-)|\bpip3 install\b|cmake --install")

PLACEHOLDER_RE = re.compile(r"(?<!include )(?<!include)<[A-Za-z][A-Za-z0-9_ -]*(?<!\.h)>")


def strip_heredocs(text):
    """Text with the bodies of here-documents removed (placeholders inside a
    here-document are file content such as XML, not something to fill in)."""
    out, it = [], iter(text.splitlines())
    for line in it:
        out.append(line)
        m = re.search(r"<<-?\s*['\"]?(\w+)['\"]?", line)
        if m:
            end = m.group(1)
            for body in it:
                if body.strip() == end:
                    out.append(body)
                    break
    return "\n".join(out)


def basename(u):
    return u.split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1]


def group_sources(sec):
    """For multi-tarball sections: (base url, [(md5, file)]) from the md5 here-document."""
    base = sec["url"]
    files = []
    for b in sec["blocks"]:
        m = re.match(r"cat > ([\w.-]+\.md5) << \"?EOF\"?\n(.*?)\nEOF", b["text"], re.S)
        if m:
            for line in m.group(2).splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                md5, f = line.split()
                files.append((md5, f))
    return base, files


def fix_group_fetch(text):
    """Replace the book's group downloads with copies from /sources:
    'wget -i- -c -B URL' (Xorg) and 'wget -r ... -A '*.xz' $url' (KF6, Plasma)."""
    text = re.sub(r"wget -i- -c\s*\\?\n?\s*-B \S+", "xargs -I{} cp -v /sources/{} .", text)
    text = re.sub(r"^\s*url=\S+\s*\n\s*wget -r [^\n]*\$url\s*$",
                  "grep -v '^#' *.md5 | awk 'NF {print $2}' | xargs -I{} cp -v /sources/{} .",
                  text, flags=re.M)
    return text


def main():
    sections = json.load(open(sys.argv[1]))
    plandir, project = sys.argv[2], sys.argv[3]
    secs = {s["id"]: s for s in sections}
    overrides = os.path.join(project, "build/common/blfs/overrides")
    summary = {}
    for layer, rel in LAYER_DIRS.items():
        order_file = os.path.join(plandir, f"{layer}.order")
        if not os.path.exists(order_file):
            continue
        outdir = os.path.join(project, rel)
        os.makedirs(outdir, exist_ok=True)
        for f in os.listdir(outdir):           # regenerate from scratch
            if re.match(r"\d{4}-.*\.sh$", f):
                os.remove(os.path.join(outdir, f))
        n = 0
        made = skipped = 0
        for line in open(order_file):
            if not line.strip():
                continue
            sid = line.split("\t")[0]
            if sid in SKIP:
                skipped += 1
                continue
            s = secs.get(sid)
            if s is None:
                sys.exit(f"blfs-generate: plan names '{sid}', which is not in the book")
            n += 10
            path = os.path.join(outdir, f"{n:04d}-{sid}.sh")
            write_recipe(path, s, overrides)
            made += 1
        summary[layer] = (made, skipped)
    for layer, (made, skipped) in summary.items():
        print(f" ok {layer}: {made} recipes ({skipped} sections skipped)")


def strict_chains(text):
    """Drop the '&&' at line ends outside here-documents. The recipes run under
    'set -e', which stops at any failing command except inside an && chain:
    'meson setup && ninja' would fail and the recipe would carry on."""
    out, end = [], None
    for line in text.split("\n"):
        if end:
            if line.strip() == end:
                end = None
        else:
            m = re.search(r"<<-?\s*[\"']?(\w+)", line)
            if m:
                end = m.group(1)
            line = re.sub(r"\s*&&\s*$", "", line)
        out.append(line)
    return "\n".join(out)


def write_recipe(path, s, overrides):
    sid = s["id"]
    deviations = []
    sources = []            # (url, md5 or None)
    tarball = ""
    all_text = "\n".join(b["text"] for b in s["blocks"])
    # Multi-tarball sections: a directory URL (Xorg) or a bundle such as KF6 or
    # Plasma whose URL has no archive name but whose md5 list is a here-document.
    group = bool(s["url"]) and (s["url"].endswith("/") or (
        not ARCHIVE_RE.search(s["url"]) and re.search(r"cat > [\w.-]+\.md5 <<", all_text)))
    if group and not s["url"].endswith("/"):
        s = dict(s, url=s["url"] + "/")

    if group:
        base, files = group_sources(s)
        for md5, f in files:
            sources.append((base + f, md5))
        deviations.append("group tarballs are fetched beforehand and copied from /sources")
    elif s["url"]:
        tarball = basename(s["url"])
        sources.append((s["url"], s["md5"]))

    # additional downloads the commands reference as ../<file>
    extra = {basename(u): u for u in s["patches"]}
    for ref in sorted(set(re.findall(r"\.\./([\w.+-]+\.(?:patch(?:\.gz|\.xz)?|tar\.\w+|tgz|zip))", all_text))):
        if ref in extra:
            sources.append((extra[ref], None))
        elif ref.endswith((".patch", ".patch.gz", ".patch.xz")):
            sources.append((PATCH_BASE + ref, None))
        # anything else is produced by an earlier command of the same recipe
    # ... or by any other path (speex: 'cd .. && tar -xf speexdsp-...')
    for name, u in extra.items():
        if name in all_text and all(u != src for src, _ in sources):
            sources.append((u, None))

    items = []              # (is_test, text)
    dropped_doc = False
    for b in s["blocks"]:
        text = b["text"]
        for old, new, why in SUBST.get(sid, []):
            if old in text:
                text = text.replace(old, new)
                shown = " ".join(new.replace("\\\n", " ").split())
                deviations.append(f"'{' '.join(old.split())}' -> '{shown}': {why}")
        if PROSE_RE.search(text):
            continue
        reason = next((why for rx, why in DROP_BLOCK_RES if rx.search(text)), None)
        if reason is None and DOC_RE.search(text) and not MAIN_BUILD_RE.search(text):
            reason = "optional documentation build (needs doc tools ConnectOS does not ship)"
            dropped_doc = True
        elif reason is None and dropped_doc and DOC_OUTPUT_RE.search(text) \
                and not MAIN_INSTALL_RE.search(text) and not MAIN_BUILD_RE.search(text):
            reason = "installs the output of the optional documentation build left out above"
        if reason is None and PLACEHOLDER_RE.search(strip_heredocs(text)):
            reason = "example with placeholders for the reader to fill in"
        if reason:
            deviations.append(f"left out block '{text.splitlines()[0][:60]}': {reason}")
            continue
        kept = []
        for line in text.split("\n"):
            if DROP_LINE_RE.match(line):
                deviations.append(f"left out line '{line.strip()}' (interactive, host-specific "
                                  "or needs a running system)")
                continue
            # required single-file downloads (e.g. cargo-c's Cargo.lock)
            m = re.match(r"\s*(?:curl -fLO|wget)\s+(https?://\S+?)(\s*&&)?\s*$", line)
            if m:
                sources.append((m.group(1), None))
                kept.append(f"cp -v /sources/{basename(m.group(1))} .{m.group(2) or ''}")
                deviations.append(f"{basename(m.group(1))} is fetched beforehand and copied from /sources")
                continue
            kept.append(line)
        text = "\n".join(kept).strip("\n")
        if group:
            text = fix_group_fetch(text)
        if not text.strip():
            continue
        # Perl modules: 'perl Makefile.PL && make && make test' in one block.
        # The first part is the build, only the last line is a test.
        m = re.fullmatch(r"(perl Makefile\.PL.*?\bmake)\s*&&\s*(make test)", text.strip(), re.S)
        if m:
            items += [(False, m.group(1)), (True, m.group(2))]
            continue
        # Build options such as '-D tests=disabled' are not test steps, and a
        # group build loop (the Xorg ones define do_test but run do_install)
        # is a build step, never an optional test step.
        probe = re.sub(r"-D\s*\S*tests?\S*|--(en|dis)able-tests?\S*", "", text)
        # An 'install' command is never a test (cargo-c installs 'cargo-ctest').
        is_test = bool(TEST_RE.search(probe)) and not re.match(r"\s*install\s", text) and not (
            re.search(r"^for package in", text, re.M) and MAIN_INSTALL_RE.search(text))
        if is_test and items and items[-1][0]:
            items[-1] = (True, items[-1][1] + "\n\n" + text)
        else:
            items.append((is_test, text))

    body = []
    for is_test, text in items:
        if is_test:
            body.append("if connectos_run_tests; then\n( set +e\n" + text +
                        "\n) || connectos_warn \"test step reported failures (see log)\"\nfi")
        else:
            body.append(strict_chains(text))

    ov = os.path.join(overrides, f"{sid}.sh")
    if os.path.exists(ov):
        body = [strict_chains(open(ov).read().strip("\n"))]
        deviations.append(f"command body replaced by build/common/blfs/overrides/{sid}.sh")

    seen = set()
    with open(path, "w", newline="\n") as f:
        f.write("# Generated by scripts/blfs-generate.py - do not edit by hand.\n")
        f.write(f"# Source: BLFS {BLFS_VERSION}, section {sid}\n")
        f.write(f"# Title:  {s['title']}\n")
        f.write(f"# TARBALL={tarball}\n")
        for url, md5 in sources:
            if url in seen:
                continue
            seen.add(url)
            f.write(f"# SOURCE={url}\n")
            if md5:
                f.write(f"# MD5={md5} {basename(url)}\n")
        if group:
            f.write(f"# WORKDIR=/sources/build-{sid}\n")
        if sid in RESUME:
            f.write(f"# RESUME={RESUME[sid]}\n")
        for d in dict.fromkeys(deviations):
            f.write(f"# DEVIATION: {d}\n")
        f.write("\nsource /connectos-build/config/common/blfs/blfs-env.sh\n\n")
        if sid in HEAVY:
            f.write(f"connectos_limit_jobs {HEAVY[sid]}\n\n")
        f.write("\n\n".join(body) + "\n")


if __name__ == "__main__":
    main()

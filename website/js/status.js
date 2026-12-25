/* ConnectOS development status.
 *
 * This is the only file to edit when the project moves forward: the
 * "Development progress" and "Download" sections are rendered from it.
 * Keep it honest. Allowed states:
 *   "done"        built and checked
 *   "progress"    being built or worked on right now
 *   "written"     code/assets exist but have not run in their final environment
 *   "planned"     not started
 */
window.CONNECTOS_STATUS = {
  updated: "2026-12-25",
  version: "0.1.0",
  codename: "Aurora",
  phase: "Beta: the GNOME edition boots to its desktop in QEMU; the KDE edition is being built",

  stages: [
    { name: "Build foundation", state: "done",
      detail: "Recipe generators for Linux From Scratch 13.1 (117 recipes) and Beyond Linux From Scratch (desktop layers), resumable staged build, checksum-verified downloads, logs and reports." },
    { name: "Cross-toolchain", state: "done",
      detail: "ConnectOS's own binutils, GCC and glibc, built from source." },
    { name: "Temporary tools", state: "done",
      detail: "Utilities needed to enter the ConnectOS build environment." },
    { name: "Core system", state: "done",
      detail: "The full base system (glibc 2.44, GCC 16.2, systemd 261 and about 80 other packages) is compiled from source, 1.5 GB." },
    { name: "Kernel and boot", state: "done",
      detail: "Linux 7.1.8-connectos, the ConnectOS initramfs and GRUB for BIOS and UEFI are built. Nine requested kernel options were not applied yet (Hyper-V, VirtualBox, Thunderbolt drivers)." },
    { name: "Bootable test image", state: "done",
      detail: "A 391 MB console-only test ISO passes all automated tests in QEMU: 16/16 under BIOS and 17/17 under UEFI, including networking and graphics. It's for testing only and isn't published." },
    { name: "ConnectOS Glass", state: "progress",
      detail: "Runs on the GNOME desktop: top bar, dock, overview and menus. The Plasma themes are written but haven't run on a desktop yet." },
    { name: "Branding", state: "progress",
      detail: "Logo, wallpapers and fonts are in use on GNOME. Sounds, boot splash and installer branding are made but not tested yet." },
    { name: "KDE Plasma edition", state: "progress",
      detail: "Being built now, on the same core as the GNOME edition: its 260 foundation steps are shared. Qt 6, KDE Frameworks 6.29, Plasma 6.7 and the KDE programs are next. Nothing to try yet." },
    { name: "GNOME edition", state: "done",
      detail: "All 260 shared foundation steps and all 70 GNOME packages are built from source, and GNOME 50 boots to its desktop in QEMU under BIOS and UEFI. Beta 2 adds ConnectOS Browser (built from Firefox's source), VLC, a text editor, a system monitor and a dozen more programs. All 24 programs tested open a window." },
    { name: "Graphical installer", state: "planned",
      detail: "Calamares with ConnectOS branding (branding written, installer not built yet)." },
    { name: "Package manager (cpkg)", state: "done",
      detail: "Signed package lists, dependencies, resumable downloads and all-or-nothing changes, tested by stopping it at every step of an upgrade. The signed repository has 13 programs, from GIMP to nmap, and the libraries they need." },
    { name: "Software app", state: "done",
      detail: "Find, install, open and remove programs in a window, on top of cpkg. Tested in QEMU with the published packages. Not in Beta 2; it comes with the next beta." },
    { name: "System updates", state: "planned",
      detail: "Signed updates of ConnectOS itself from the ConnectOS-Update repository. The design is written, not the program." },
    { name: "Public release", state: "planned",
      detail: "Aurora Beta 2 of the GNOME edition is on GitHub Releases. A stable release needs a disk installer and tests on real computers." }
  ],

  /* Set "available: true" and fill in url/size/sha256 only when the ISO
     really exists as a GitHub Release asset. */
  downloads: [
    { edition: "ConnectOS KDE", file: "ConnectOS-KDE.iso", available: false, url: "", size: "", sha256: "" },
    { edition: "ConnectOS GNOME", file: "ConnectOS-GNOME.iso", available: false, url: "", size: "", sha256: "" }
  ]
};

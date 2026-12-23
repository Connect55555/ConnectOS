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
  updated: "2026-12-23",
  version: "0.1.0",
  codename: "Aurora",
  phase: "Pre-alpha: the core OS boots in QEMU; the desktop foundation is built and GNOME itself is now compiling",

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
    { name: "ConnectOS Glass", state: "written",
      detail: "Design tokens, Plasma and GNOME Shell themes, window decorations and mode switcher are generated; not yet run on a live desktop." },
    { name: "Branding", state: "written",
      detail: "Logo, wallpapers, sounds, boot splash, login screen and installer branding are generated." },
    { name: "KDE Plasma edition", state: "planned",
      detail: "Recipes generated from Beyond Linux From Scratch (352 packages, sharing the desktop foundation with GNOME). Not built yet; follows the GNOME edition." },
    { name: "GNOME edition", state: "progress",
      detail: "Recipes generated from Beyond Linux From Scratch: 259 shared desktop-foundation packages plus 70 GNOME packages. All 260 build steps of the shared foundation are finished, including the Mesa graphics drivers, GTK 4, PipeWire, NetworkManager, CUPS printing and FFmpeg, and the fonts are installed. The 70 GNOME packages are compiling now. No desktop has booted yet." },
    { name: "Graphical installer", state: "planned",
      detail: "Calamares with ConnectOS branding (branding written, installer not built yet)." },
    { name: "Public release", state: "planned",
      detail: "ISO images will be published through GitHub Releases once they build and pass testing." }
  ],

  /* Set "available: true" and fill in url/size/sha256 only when the ISO
     really exists as a GitHub Release asset. */
  downloads: [
    { edition: "ConnectOS KDE", file: "ConnectOS-KDE.iso", available: false, url: "", size: "", sha256: "" },
    { edition: "ConnectOS GNOME", file: "ConnectOS-GNOME.iso", available: false, url: "", size: "", sha256: "" }
  ]
};

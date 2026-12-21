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
  updated: "2026-12-21",
  version: "0.1.0",
  codename: "Aurora",
  phase: "Pre-alpha: building the core OS from source",

  stages: [
    { name: "Build foundation", state: "done",
      detail: "Recipe generator for Linux From Scratch 13.1 (117 recipes), resumable staged build, verified downloads, logs and reports." },
    { name: "Cross-toolchain", state: "done",
      detail: "ConnectOS's own binutils, GCC and glibc, built from source." },
    { name: "Temporary tools", state: "done",
      detail: "Utilities needed to enter the ConnectOS build environment." },
    { name: "Core system", state: "progress",
      detail: "The base system (glibc, GCC, systemd and about 80 other packages) is being compiled now." },
    { name: "Kernel and boot", state: "written",
      detail: "Linux kernel config, initramfs, live boot and GRUB for BIOS and UEFI are written; they run after the core system." },
    { name: "Bootable test image", state: "planned",
      detail: "A console-only ISO, tested in QEMU under BIOS and UEFI." },
    { name: "ConnectOS Glass", state: "written",
      detail: "Design tokens, Plasma and GNOME Shell themes, window decorations and mode switcher are generated; not yet run on a live desktop." },
    { name: "Branding", state: "written",
      detail: "Logo, wallpapers, sounds, boot splash, login screen and installer branding are generated." },
    { name: "KDE Plasma edition", state: "planned",
      detail: "Dependency plan generated from Beyond Linux From Scratch (384 packages); recipes not built yet." },
    { name: "GNOME edition", state: "planned",
      detail: "Dependency plan generated from Beyond Linux From Scratch (356 packages); recipes not built yet." },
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

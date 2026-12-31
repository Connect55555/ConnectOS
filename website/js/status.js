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
  updated: "2026-12-31",
  version: "0.1.0",
  codename: "Aurora",
  phase: "Beta: both editions run from the ISO or installed on a disk, tested in QEMU. KDE also works on a first real computer",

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
      detail: "Linux 7.1.8-connectos, the ConnectOS initramfs and GRUB for BIOS and UEFI are built. Since Beta 6 with drivers and firmware for common graphics, Wi-Fi, Bluetooth, webcams and touchpads. Starts from a USB drive since Beta 7, tried on one real computer. Drivers for Hyper-V and VirtualBox are missing." },
    { name: "Bootable test image", state: "done",
      detail: "A 391 MB console-only test ISO passes all automated tests in QEMU: 16/16 under BIOS and 17/17 under UEFI, including networking and graphics. It's for testing only and isn't published." },
    { name: "ConnectOS Glass", state: "done",
      detail: "Runs on both desktops: panel, menus, windows and login screen on KDE Plasma; top bar, dock, overview and menus on GNOME. Clear, Frosted and Solid, light and dark." },
    { name: "Branding", state: "progress",
      detail: "Logo, wallpapers and fonts are in use in both editions. The installer and the boot menu use them too. Sounds and boot splash are made but not tested yet." },
    { name: "KDE Plasma edition", state: "done",
      detail: "Plasma 6.7, KDE Frameworks 6.29 and the KDE programs are built from source on the same core as GNOME, and boot to the desktop in QEMU under BIOS and UEFI. The programs tested open a window. Published in Beta 7." },
    { name: "GNOME edition", state: "done",
      detail: "All 260 shared foundation steps and all 70 GNOME packages are built from source, and GNOME 50 boots to its desktop in QEMU under BIOS and UEFI. It has ConnectOS Browser (built from Firefox's source), VLC, a text editor, a system monitor and a dozen more programs. The programs tested open a window. Published in Beta 7." },
    { name: "Graphical installer", state: "done",
      detail: "Puts ConnectOS on a disk, alone or next to another system, with BIOS and UEFI. Installed, started and checked in QEMU with both editions. The KDE installer also works on a first real computer. No disk encryption yet." },
    { name: "Package manager (cpkg)", state: "done",
      detail: "Signed package lists, dependencies, resumable downloads and all-or-nothing changes, tested by stopping it at every step of an upgrade. The signed repository has 13 programs, from GIMP to nmap, and the libraries they need." },
    { name: "Software app", state: "done",
      detail: "Find, install, open and remove programs in a window, on top of cpkg. Tested in QEMU with the published packages. In both editions since Beta 4." },
    { name: "System updates", state: "done",
      detail: "Updates of ConnectOS itself, signed and over the internet. The new version is installed beside the old one, and if it doesn't reach the login screen, the old one comes back. Updating from Beta 4 to 5, 5 to 6 and 6 to 7 was tested in QEMU. Power cuts and damaged files were tested there for Beta 5. Not tried on real computers." },
    { name: "Public release", state: "planned",
      detail: "Aurora Beta 7 is on GitHub Releases, with KDE Plasma or GNOME. It starts from a USB drive, and the KDE edition runs and installs on a first real computer. There is no stable release yet." }
  ],

  /* Set "available: true" and fill in url/size/sha256 only when the ISO
     really exists as a GitHub Release asset. */
  downloads: [
    { edition: "ConnectOS KDE", file: "ConnectOS-KDE.iso", available: false, url: "", size: "", sha256: "" },
    { edition: "ConnectOS GNOME", file: "ConnectOS-GNOME.iso", available: false, url: "", size: "", sha256: "" }
  ]
};

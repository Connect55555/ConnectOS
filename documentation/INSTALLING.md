# Installing ConnectOS on a disk

The live image contains **ConnectOS Installer** (Calamares 3.4.3 with ConnectOS
settings). It is in the dock and in the menu of the live session only, not on an
installed system.

It was tested in virtual machines, and the KDE edition on one real computer
([TEST_RESULTS.md](../TEST_RESULTS.md)). **Back up everything on the disk first.**

## Requirements

* 64-bit x86 computer with UEFI or BIOS. Secure Boot has to be off.
* At least 2 GB of memory and a disk or partition of at least 16 GB. The installer
  does not continue with less.
* No internet connection is needed. The installer sends nothing over the network.

## Putting the ISO on a USB stick

This needs Beta 7 or newer. Beta 1 to 6 show only a black screen when started from a stick.

The stick needs 4 GB or more, and **everything on it is erased**. Write the ISO as a raw image:

* **Windows:** [Rufus](https://rufus.ie). When it asks, choose **DD image mode**.
* **Linux:** `sudo dd if=ConnectOS-KDE.iso of=/dev/sdX bs=4M conv=fsync status=progress`, with
  the name of your stick (see `lsblk`) instead of `sdX`.

Then start the computer from the stick (often F11, F12, F8 or Esc right after switching on).
If the screen stays black, start again with **Start ConnectOS (safe graphics)**.

## What it asks

1. **Language**, and with it the language of the installed system.
2. **Location**, for the time zone and the format of numbers and dates.
3. **Keyboard.** The choice counts at once, so passwords are typed on the right layout.
4. **Partitions:**
   * *Erase disk* uses the whole disk.
   * *Install alongside* shrinks a partition and uses the space next to it. It only
     appears if a partition is large enough to be shared.
   * *Replace a partition* reuses one partition.
   * *Manual partitioning* leaves everything to you. With UEFI you need an EFI
     system partition mounted at `/boot/efi`.
5. **User:** name, computer name and password (at least six characters).

Then it shows a summary, and asks once more before it changes the disk.

## What the installed system looks like

| | |
|---|---|
| File system | ext4, one partition for the whole system |
| Swap | a 2 GiB file, `/swapfile`, when the whole disk is used (can be switched off) |
| Boot | GRUB, for UEFI in the EFI system partition (with a copy at the fallback path) or for BIOS in the disk's boot sector |
| Administrator | the user made during the installation, through `sudo` and password windows; `root` has no password |
| Other systems | listed in the GRUB menu (os-prober) |
| Updates | need ext4 for `/`, and about 9 GB of free space ([OTA_UPDATES.md](OTA_UPDATES.md)). A 16 GB disk is too small for them; 32 GB or more is better |

Nothing of the live session is copied: the live user, its automatic login and its
right to administer without a password exist only in a separate layer of the image
(`LiveOS/live.sfs`). The installer copies the layer below it (`LiveOS/rootfs.sfs`).

## Not possible yet

* Disk encryption, LVM and hibernation. The choices are not shown.
* Installing without the graphical program.

## If something goes wrong

The installer's log is `/root/.cache/calamares/session.log` in the live session. It is
gone after a restart: copy it before that if you want to report a problem.

## For developers

| what | where |
|---|---|
| Calamares and its libraries | `build/common/installer/` |
| settings of each page and step | `config/common/installer/` |
| pictures, colours and slides | `branding/installer/calamares/` |
| test | `tests/install-test.py` |

```sh
sudo tests/install-test.py IMAGE.iso OUT uefi --edition kde --keep
sudo tests/install-test.py IMAGE.iso OUT2 uefi --edition kde --beside OUT/installed-uefi.qcow2
```

The first command installs on an empty virtual disk, starts from it without the ISO
and checks the system. The second installs next to that system and starts both.

# System updates (OTA)

ConnectOS is updated as a whole: kernel, base system and desktop come as one
image that was built and tested together. Programs from the package repository
are updated by `cpkg` ([CPKG.md](CPKG.md)); it never touches files of the system.

Which parts were tested, and how, is in [TEST_RESULTS.md](../TEST_RESULTS.md).

## Using it

Open **Updates**, or in a terminal:

```
connectos-update status           # what is installed, what is new
sudo connectos-update check       # look for a new version
sudo connectos-update install     # download it and prepare the next start
sudo connectos-update rollback    # go back to the version before
sudo connectos-update cancel      # do not start the prepared version after all
```

You can keep working during an update. The new version starts when you restart.
ConnectOS looks for new versions once a day and tells you about them; it never
installs one by itself.

**0.1.0 Beta 4** was published without the updater. Install it once: in
the Software app press the refresh button at the top and search for "Updates" (the tab
with the same name is something else), or use `sudo cpkg update && sudo cpkg install
connectos-updater`. Older betas had no installer, so there is nothing to update.

## What happens

1. `system.json` is fetched and its signature is checked.
2. The image is downloaded (an interrupted download continues later) and its
   SHA-256 is compared with the signed one.
3. The version *before* the running one, if there is one, is removed. The running
   one stays, so there is always a version that is known to work.
4. The new version is unpacked beside the running one, which is not touched:

   ```
   /.connectos/systems/ID/usr, opt      the new version
   /.connectos/systems/ID/pristine      its /etc as it was delivered
   /.connectos/systems/ID/etc           the same with your settings
   /.connectos/systems/ID/cpkg          the list of installed packages
   /boot/connectos/ID/                  its kernel and initramfs
   ```

   Until everything is on the disk, the directory is called `ID.part`, and
   nothing refers to it. After a power cut it is simply deleted.
5. GRUB is told to start the new version **once**. When the computer is shut
   down, settings and programs that changed since step 4 are brought over again.
6. The initramfs of the new version sees `connectos.system=ID` and mounts these
   directories over `/usr`, `/opt`, `/etc` and `/var/lib/cpkg`. `/home`, `/var` and
   everything else are the same for all versions.
7. When the login screen has been there for 15 seconds, the new version becomes the
   one that starts by default. If that does not happen, the **next start is the old version
   again**, because GRUB had only one try. Nobody has to do anything:

   | What goes wrong | What happens |
   |---|---|
   | The kernel panics | It restarts after 20 seconds |
   | The initramfs cannot start the system | It restarts after 30 seconds, unless you press Enter |
   | systemd crashes | It restarts |
   | The login screen does not appear | It restarts after 10 minutes |
   | It hangs completely, or the power fails | The next time you switch it on, the old version starts |

## Your settings

The updater knows how every file in `/etc` was delivered, so it can tell what you
changed:

* a file you did not touch: the new version's;
* a file you changed, added or deleted: as you have it. If the new version has a
  different default too, that one is put beside yours, ending in
  `.connectos-new`;
* users, groups and passwords: yours, plus system users that the new version adds;
* certificates: the new version's, unless you added your own in `/etc/ssl/local`.

Programs installed with cpkg, `/usr/local`, your own directories in `/opt` and
languages chosen in `/etc/locale.gen` come along. A program that has become part of
ConnectOS is taken off cpkg's list. If a package's file collides with one of
the new version, the package is left out and the updater says so.

**Not kept:** files you changed or added in `/usr` by hand, outside `/usr/local`.

**Going back** returns `/usr`, `/opt`, `/etc` and the installed programs to what they were
before the update. Settings made since then are not there in the old version. Your
own files and `/var` are never turned back, so a program may find data that a
newer version of it has written.

## Limits

* `/` must be ext4 (the installer's default), because GRUB has to be able to write
  down there that it has used its one try. `/usr`, `/etc`, `/opt` and `/var` must
  not be partitions of their own. Otherwise the updater refuses and says why.
* Space: about 8 GB for the second version and 2.5 GB for the download. It is checked
  before anything is removed or unpacked.
* GRUB itself is not updated.
* If the menu of *another* Linux system starts ConnectOS on your computer, it does
  not know about the new version and goes on starting the first one.
* Updates cannot be installed in the live session.
* Updates are whole images. There are no small "delta" downloads.

## What makes it safe

* `system.json` is a signed envelope like the package lists
  ([REPOSITORIES.md](REPOSITORIES.md)), checked with the same key each time it is read. An
  update is refused if the signature, channel or architecture is wrong, if the information
  has expired or is older than what this computer has already seen (replay), if it
  is for the other edition, or if its build number is not higher than the running one.
* Images carry no scripts that the updater would run. Files are copied, then
  `ldconfig`, `locale-gen` and cpkg's own cache programs run inside the new version.
* The image is checked before it is mounted, and it is mounted read-only from a
  directory only root can enter.
* The window runs as you. A small helper started through polkit accepts four words
  (`check`, `install`, `rollback`, `cancel`) and nothing else. Everything except
  `check` asks for an administrator's password.

## The manifest

The payload of `stable/system.json`:

```json
{ "type": "connectos-system", "format": 1, "channel": "stable", "arch": "x86_64",
  "serial": 1798430000, "created": 1798430000, "expires": 1806206000,
  "releases": [
    { "id": "0-1-0-aurora-beta-5-2026122812", "edition": "gnome", "name": "0.1.0 Aurora Beta 5",
      "build": 2026122812, "min_build": 2026122200,
      "url": "https://github.com/…/releases/download/…", "file": "….sfs",
      "size": 1700000000, "sha256": "…", "installed_size": 7000000000,
      "date": "2026-12-28", "notes": ["…"] } ] }
```

`build` (YYYYMMDDHH) decides what is newer. It is also in
`/usr/lib/connectos/release.json` of every image. `min_build` is the oldest version that can be
updated directly.

## Publishing an update

The image is `rootfs.sfs` from the ISO, the same file the installer copies.

```
CONNECTOS_RELEASE="0.1.0 Aurora Beta 7" scripts/make-iso.sh gnome     # and kde
tests/make-update-images.sh gnome DIR                                 # test versions
tests/update-vm-test.py DISK DIR OUT bios life --edition gnome        # and the other scenarios
scripts/publish-system.sh stable "What is new" ...
```

`publish-system.sh` uploads the images to a release of ConnectOS-Update, compares
what GitHub serves with the signed checksums, and only then pushes `system.json`.
Like the package list, it must be signed again before it expires (`--sign-only`).

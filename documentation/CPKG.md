# cpkg, the ConnectOS package manager

`cpkg` installs, upgrades and removes native ConnectOS packages. It is written
for ConnectOS: one Python program (`config/common/cpkg/cpkg`) that uses only
Python's standard library and OpenSSL, both part of the base system. It is not
related to APT, dpkg, RPM or Flatpak.

## Commands

| Command | What it does |
|---|---|
| `cpkg update` | Download and verify the package lists |
| `cpkg upgrade [NAME...]` | Upgrade all or the named packages |
| `cpkg install NAME...` | Install packages and their dependencies. `NAME>=1.2` asks for a version, a `.cpkg.tar.zst` file is installed directly |
| `cpkg remove NAME...` | Remove packages; refused while another package needs them |
| `cpkg autoremove` | Remove dependencies nothing needs any more |
| `cpkg search WORD...` | Search names, descriptions and categories |
| `cpkg list` | Installed packages; `--available` or `--system` for others |
| `cpkg info NAME` | Describe a package |
| `cpkg files NAME`, `cpkg owns PATH` | Which files belong to which package |
| `cpkg verify [NAME...]` | Find damaged or missing files |
| `cpkg clean` | Delete downloaded package files |
| `cpkg repos` | Show the configured repositories |
| `cpkg build`, `cpkg repo` | Make packages and repositories (`PACKAGE_FORMAT.md`, `REPOSITORIES.md`) |

`--yes` skips the question, `--dry-run` shows what would happen and changes
nothing (no administrator needed), `--root DIR` works on another system, and
`--json` prints one event per line for graphical programs.

## The Software app

**Software** (`config/common/software/`) is the window for cpkg, the same in
both editions. It shows, searches, installs, updates and removes packages.
Everything it knows comes from `cpkg --json`, and cpkg makes every change.

* The window runs as the normal user. For a change it starts
  `connectos-software-helper` through polkit, which asks for an administrator's
  password. The helper accepts five commands (update, install, upgrade, remove,
  autoremove) and package names, no options and no files. So nothing outside
  the signed repositories can be installed with it.
* Refreshing the package list needs no password: the list is checked against
  its signature and changes no program. The live session has no password at all.
* Downloads can be cancelled; cpkg then restores the previous state.
* It does not update ConnectOS itself. That will be a separate program.

## How an installation works

1. **Resolve.** cpkg takes the newest version from the repository with the
   highest priority for each need, then checks the whole result. If any
   dependency would be missing or two packages conflict, it stops.
2. **Download** into `/var/cache/cpkg`. An interrupted download continues where
   it stopped. Size and SHA-256 must match the signed package list.
3. **Check** every path, and refuse to overwrite files of other packages or of
   the system itself.
4. **Write** the new files beside the old ones, verifying each file's SHA-256,
   and back up everything that will change.
5. **Switch** to the new files and commit in one atomic step.

If anything fails before the commit, the old state is restored at once. After a
crash or power cut, the next `cpkg` command that changes something restores it.

## Good to know

* **No scripts.** Packages cannot run code when they are installed. cpkg itself
  refreshes the caches that a package's files need (libraries, icons, fonts,
  menus, settings schemas, system users).
* **Configuration.** A file in `/etc` that you changed is kept on upgrade; the
  new default is saved as `.cpkgnew`. On removal it is kept as `.cpkgsave`.
* **System components.** The base system and desktop are not cpkg packages.
  They count as present for dependencies (`cpkg list --system`), but cpkg will
  not replace or remove them: that is the job of system updates
  ([OTA_UPDATES.md](OTA_UPDATES.md)). Installed packages come along to a new version. This keeps the two kinds of update from colliding.

## Limits

* The resolver takes the best candidate and does not search for other
  combinations. It reports a problem instead of guessing.
* Upgrades are transactional, but there is no command to go back to an earlier
  version once an upgrade is complete.
* Files always belong to root. File capabilities are not supported yet.

## Later: Flatpak

ConnectOS 0.1.0 has **no Flatpak support**. The plan is an optional
`flatpak-support` package with the official Flatpak tools, installed with
`cpkg install flatpak-support`. Flatpak applications would stay separate from
cpkg packages. Nothing of this exists yet.

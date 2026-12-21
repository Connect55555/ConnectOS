# The ConnectOS build system

## Recipes come from the book, not from memory

LFS and BLFS are precise documents. Retyping their commands by hand is how
from-scratch distributions break, so ConnectOS reads them:

```
LFS-BOOK-13.1-NOCHUNKS.html ──lfs-extract.py──► sections.json ──lfs-generate.py──► build/common/lfs/<stage>/NNN-<section>.sh
BLFS-BOOK-13.1-systemd-nochunks.html ──blfs-extract.py──► blfs-sections.json ──blfs-plan.py──► build/common/blfs/plan/*.order
```

* `scripts/update-lfs-recipes.sh` downloads the pinned book, regenerates
  every LFS recipe and syntax-checks them. Review `git diff` before committing.
* `scripts/update-blfs-plan.sh` regenerates the desktop dependency plan.

### Generation rules (LFS)

`scripts/lfs-generate.py` keeps the book's commands verbatim, except:

| rule | why |
|---|---|
| Sections the runner performs itself are skipped: creating the `lfs` user, its environment, ownership changes, mounting virtual file systems, entering the chroot | done by `connectos-build.sh`, with clean-up on failure |
| Test-suite blocks are wrapped in `if connectos_run_tests` and do not stop the build | the book lists expected failures; tests are opt-in (`CONNECTOS_RUN_TESTS=1`) |
| `exec bash --login`, `passwd root`, `exit`, `tzselect` are removed | interactive commands; the installer sets the root/user password and time zone |
| `<xxx>` → `UTC`, `<paper_size>` → `A4` | placeholders the reader is expected to fill in |
| install steps use `make -j1` | parallel `make install` races: GCC pass 1 failed with `No rule to make target '../libiberty/pic/libiberty.a'` under `-j12` |
| glibc: `make localedata/install-locales` and `systemctl disable --now nscd` dropped | an alternative to the explicit locale list; an upgrade-only step |
| ch. 7 cleanup: unmount and backup blocks dropped | the runner unmounts and writes its own snapshot |

Every rule applied to a recipe appears in its header as `# DEVIATION: …`:

```
grep -rh '^# DEVIATION' build/common/lfs | sort | uniq -c
```

## Recipe format

A recipe is a bash fragment:

```bash
# TARBALL=gcc-16.2.0.tar.xz      # unpacked in the sources dir, recipe runs inside it
# SOURCE=https://…/x.tar.xz      # (ConnectOS recipes) extra download for the sources stage
# SHA256=…                       # (ConnectOS recipes) checksum for that download
./configure --prefix=/usr
make
make -j1 install
```

`scripts/lib/run-recipe.sh` executes one recipe. It unpacks the tarball, runs
the commands under `set -e` (no `nounset` or `pipefail`, matching the book's
interactive shell), then removes the source tree. ConnectOS's own stages
(`60-system-config`, `70-kernel`, `80-boot`) use the same format, so they
resume and report the same way.

## Execution contexts

| kind | used by | environment |
|---|---|---|
| `host` | `prep` | `env -i`, root, `LFS`, `LFS_TGT` |
| `lfs` | ch. 5–6 | `su lfs` + `env -i`, `LC_ALL=POSIX`, `PATH=$LFS/tools/bin:/usr/bin`, `CONFIG_SITE` (LFS ch. 4.4) |
| `chroot` | ch. 7+ and all ConnectOS stages | `chroot $LFS env -i HOME=/root PATH=/usr/bin:/usr/sbin`, virtual file systems mounted and always unmounted |

## State, logs, reports

```
/srv/connectos/
  sources/            download cache (verified)
  rootfs/             the common OS being built ($LFS)
  editions/<ed>/      edition roots (copy of rootfs + desktop layers)
  state/<stage>/*.done, state/<stage>.done, state/history
  logs/<stage>/<recipe>.log, logs/pipeline.log, logs/pipeline.status
  snapshots/temp-system.tar.zst, base-system.tar.zst
  reports/build-report.txt  → copied to D:\ConnectOS\out\build-reports\
```

Nothing is marked done unless its command exited 0. `state/history` records
every attempt, failures included, with its duration.

#!/bin/bash
# ConnectOS build orchestrator.
#
# Usage (run as root inside WSL Ubuntu-24.04 or any x86_64 Linux host):
#   scripts/connectos-build.sh <command> [args]
#
# Commands:
#   list                 show stages and their state
#   all                  run every common stage that is not yet done
#   <stage>              run one stage (resumes at the first unfinished recipe)
#   upto <stage>         run every unfinished stage up to and including <stage>
#   from <stage>         run <stage> and every later common stage
#   reset <stage>        forget completion markers of <stage> (and later stages)
#   edition kde|gnome    build an edition root file system on top of the common OS
#   iso kde|gnome        produce out/ConnectOS-<EDITION>.iso
#   report               regenerate the build report and copy it to out/
#   umount               unmount the chroot virtual file systems (after a crash)
#
# Every recipe runs under `set -e`. A failing recipe stops the build, prints the
# last lines of its log and exits non-zero; nothing is ever marked done unless
# its command succeeded. Re-running the same command continues from that recipe.

set -o errexit -o nounset -o pipefail

PROJECT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
# shellcheck source=../config/common/build.conf
source "$PROJECT/config/common/build.conf"
# shellcheck source=lib/common.sh
source "$PROJECT/scripts/lib/common.sh"

# name | kind | recipe dir (relative to build/)
# kind: host = runs as root on the host; lfs = runs as the unprivileged lfs user
#       with a clean environment (LFS ch. 4.4); chroot = runs inside $LFS.
STAGES=(
  "host-check|internal|"
  "sources|internal|"
  "prep|host|common/lfs/10-prep"
  "cross-toolchain|lfs|common/lfs/20-cross-toolchain"
  "temp-tools|lfs|common/lfs/30-temp-tools"
  "chroot-tools|chroot|common/lfs/40-chroot-tools"
  "base-system|chroot|common/lfs/50-base-system"
  "system-config|chroot|common/60-system-config"
  "kernel|chroot|common/70-kernel"
  "boot|chroot|common/80-boot"
)

stage_field() { # stage_field NAME FIELDNO
  local s
  for s in "${STAGES[@]}"; do
    IFS='|' read -r n k d <<<"$s"
    if [ "$n" = "$1" ]; then
      case "$2" in 1) echo "$n";; 2) echo "$k";; 3) echo "$d";; esac
      return 0
    fi
  done
  return 1
}

stage_names() { local s; for s in "${STAGES[@]}"; do echo "${s%%|*}"; done; }

# ---------------------------------------------------------------- internals

stage_host_check() {
  need_root
  info "Checking host requirements (LFS 13.1 ch. 2.2 + ConnectOS tooling)"
  # the book's check writes version-check.sh into the current directory
  local tmpd; tmpd="$(mktemp -d)"
  (cd "$tmpd" && bash "$PROJECT/build/common/lfs/host-version-check.sh") | tee "$LOGDIR/host-check.log"
  rm -rf "$tmpd"
  if grep -q '^ERROR' "$LOGDIR/host-check.log"; then
    die "host requirements not met (see $LOGDIR/host-check.log)"
  fi
  local missing=0 t
  for t in xorriso mksquashfs mkfs.fat mcopy grub-mkrescue qemu-system-x86_64 \
           zstd cpio rsync wget md5sum sha256sum python3; do
    if ! command -v "$t" >/dev/null; then err "missing host tool: $t"; missing=1; fi
  done
  [ -d /usr/share/OVMF ] || { err "missing OVMF firmware (apt install ovmf)"; missing=1; }
  [ "$missing" = 0 ] || die "install the missing host tools (see documentation/BUILDING.md)"
  mkdir -p "$WORK"
  case "$(findmnt -no FSTYPE -T "$WORK")" in
    9p|v9fs|drvfs|fuseblk|ntfs*|vfat|exfat)
      die "WORK=$WORK is on a Windows/non-POSIX file system; use ext4/xfs/btrfs";;
  esac
  local avail_gb; avail_gb=$(( $(df -Pk "$WORK" | awk 'NR==2{print $4}') / 1024 / 1024 ))
  [ "$avail_gb" -ge 120 ] || die "need >= 120 GB free in $WORK (have ${avail_gb} GB)"
  ok "host is ready"
}

stage_sources() {
  need_root
  mkdir -p "$SOURCES_CACHE"
  local list="$PROJECT/sources/lfs-13.1/wget-list" sums="$PROJECT/sources/lfs-13.1/md5sums"
  info "Fetching $(wc -l <"$list") LFS sources into $SOURCES_CACHE"
  local url f failed=0
  fetch_one() {
    local f="${1##*/}"
    [ -s "$SOURCES_CACHE/$f" ] && return 0
    if wget -q --tries=3 --timeout=60 -O "$SOURCES_CACHE/$f.part" "$1"; then
      mv "$SOURCES_CACHE/$f.part" "$SOURCES_CACHE/$f"
    else
      echo "ERROR download failed: $1" >&2; rm -f "$SOURCES_CACHE/$f.part"; return 1
    fi
  }
  export -f fetch_one; export SOURCES_CACHE
  # LFS wget-list plus extra sources declared by ConnectOS recipes ('# SOURCE=<url>')
  local excl="$PROJECT/sources/lfs-13.1/exclude" xre
  xre="$(sed 's/#.*//;s/[[:space:]]//g;/^$/d;s/\./\\./g' "$excl" | paste -sd'|')"
  { grep -v '^\s*$' "$list" | grep -Ev "/(${xre:-^$})\$"; grep -rhoP '^# SOURCE=\K\S+' "$PROJECT/build" || true; } \
    | sort -u | xargs -r -P 8 -n 1 bash -c 'fetch_one "$1"' _ || failed=1
  [ "$failed" = 0 ] || die "some downloads failed; re-run 'sources' to retry"

  info "Verifying checksums"
  (cd "$SOURCES_CACHE" && grep -Ev "  (${xre:-^$})\$" "$sums" | md5sum -c --quiet -) \
    || die "md5 mismatch in LFS sources"
  local r sum
  while IFS= read -r r; do
    url="$(sed -n 's/^# SOURCE=//p' "$r" | head -n1)"; sum="$(sed -n 's/^# SHA256=\([0-9a-f]*\).*/\1/p' "$r" | head -n1)"
    [ -n "$url" ] && [ -n "$sum" ] || continue
    echo "$sum  $SOURCES_CACHE/${url##*/}" | sha256sum -c --quiet - || die "sha256 mismatch: ${url##*/} ($r)"
  done < <(grep -rl '^# SOURCE=' "$PROJECT/build" || true)
  ok "all sources present and verified"
}

# Prepare $LFS before chapter 5: directories, the lfs user, sources.
prepare_lfs_root() {
  mkdir -p "$LFS/sources"
  chmod -v a+wt "$LFS/sources" >/dev/null
  rsync -a "$SOURCES_CACHE/" "$LFS/sources/"
  if ! id lfs >/dev/null 2>&1; then
    groupadd lfs
    useradd -s /bin/bash -g lfs -m -k /dev/null lfs
  fi
}

run_recipe_dir() { # run_recipe_dir STAGE KIND DIR
  local stage="$1" kind="$2" dir="$PROJECT/build/$3"
  [ -d "$dir" ] || die "stage $stage: recipe directory build/$3 does not exist"
  mkdir -p "$LOGDIR/$stage" "$STATEDIR/$stage"
  local recipes=() r
  mapfile -t recipes < <(find "$dir" -maxdepth 1 -name '*.sh' | sort)
  [ "${#recipes[@]}" -gt 0 ] || die "stage $stage: no recipes in build/$3"

  case "$kind" in
    lfs)    prepare_lfs_root
            chown -R lfs:lfs "$LFS"/{usr,var,etc,tools} "$LFS/lib64" 2>/dev/null || true
            chown -R lfs:lfs "$LFS/sources" ;;
    chroot) mkdir -p "$LFS/sources"; rsync -a "$SOURCES_CACHE/" "$LFS/sources/"
            install_runner_into_chroot; mount_vkfs; trap umount_vkfs EXIT ;;
    host)   prepare_lfs_root ;;
  esac

  for r in "${recipes[@]}"; do
    local name; name="$(basename "$r" .sh)"
    if [ -f "$STATEDIR/$stage/$name.done" ]; then continue; fi
    local log="$LOGDIR/$stage/$name.log" t0 rc
    t0=$(date +%s)
    info "[$stage] $name"
    local attempt
    for attempt in 1 2; do
    set +o errexit
    case "$kind" in
      host)
        env -i HOME=/root PATH=/usr/bin:/usr/sbin:/bin:/sbin LFS="$LFS" LFS_TGT="$LFS_TGT" \
            MAKEFLAGS="-j$JOBS" CONNECTOS_RUN_TESTS="$CONNECTOS_RUN_TESTS" \
            bash --noprofile --norc "$PROJECT/scripts/lib/run-recipe.sh" "$r" "$LFS/sources" >"$log" 2>&1
        ;;
      lfs)
        # LFS ch. 4.4: clean environment, umask 022, LC_ALL=POSIX, tools first in PATH
        install -m 0644 "$r" "/home/lfs/recipe.sh"
        install -m 0755 "$PROJECT/scripts/lib/run-recipe.sh" /home/lfs/run-recipe.sh
        su lfs -s /bin/bash -c "umask 022; env -i HOME=/home/lfs TERM=dumb LC_ALL=POSIX \
            LFS='$LFS' LFS_TGT='$LFS_TGT' PATH='$LFS/tools/bin:/usr/bin' \
            CONFIG_SITE='$LFS/usr/share/config.site' MAKEFLAGS='-j$JOBS' \
            CONNECTOS_RUN_TESTS='$CONNECTOS_RUN_TESTS' \
            bash --noprofile --norc /home/lfs/run-recipe.sh /home/lfs/recipe.sh '$LFS/sources'" >"$log" 2>&1
        ;;
      chroot)
        install -m 0644 "$r" "$LFS/connectos-build/recipe.sh"
        chroot "$LFS" /usr/bin/env -i HOME=/root TERM=dumb PATH=/usr/bin:/usr/sbin \
            MAKEFLAGS="-j$JOBS" TESTSUITEFLAGS="-j$JOBS" \
            CONNECTOS_RUN_TESTS="$CONNECTOS_RUN_TESTS" CONNECTOS_VERSION="$CONNECTOS_VERSION" \
            CONNECTOS_CODENAME="$CONNECTOS_CODENAME" CONNECTOS_HOME_URL="$CONNECTOS_HOME_URL" \
            /bin/bash --noprofile --norc /connectos-build/run-recipe.sh \
            /connectos-build/recipe.sh /sources >"$log" 2>&1
        ;;
    esac
    rc=$?
    set -o errexit
    # WSL corrects its clock in jumps. A backward jump during a build makes
    # just-written files look newer than "now", and make/ninja then fail
    # ("modification time ... in the future", "still dirty"). Such a failure
    # says nothing about the recipe: retry it once from a clean unpack.
    if [ "$rc" -ne 0 ] && [ "$attempt" = 1 ] && \
       grep -qE 'modification time .* in the future|still dirty after|Clock skew detected' "$log"; then
      warn "[$stage] $name hit a clock jump (see $log); retrying once"
      cp "$log" "$log.clockskew"
      sleep 15
      continue
    fi
    break
    done
    local dt=$(( $(date +%s) - t0 ))
    if [ "$rc" -ne 0 ]; then
      echo "$stage $name FAILED rc=$rc ${dt}s" >>"$STATEDIR/history"
      err "[$stage] $name FAILED (exit $rc, ${dt}s). Last 30 lines of $log:"
      tail -n 30 "$log" >&2
      write_report
      die "fix the problem and re-run: scripts/connectos-build.sh $stage"
    fi
    echo "$stage $name ok ${dt}s" >>"$STATEDIR/history"
    touch "$STATEDIR/$stage/$name.done"
  done

  if [ "$kind" = chroot ]; then umount_vkfs; trap - EXIT; fi
}

install_runner_into_chroot() {
  mkdir -p "$LFS/connectos-build"
  install -m 0755 "$PROJECT/scripts/lib/run-recipe.sh" "$LFS/connectos-build/run-recipe.sh"
  rsync -a --delete "$PROJECT/config/" "$LFS/connectos-build/config/"
  rsync -a --delete "$PROJECT/branding/" "$LFS/connectos-build/branding/"
}

run_stage() {
  local stage="$1" kind dir
  kind="$(stage_field "$stage" 2)" || die "unknown stage: $stage (see: list)"
  dir="$(stage_field "$stage" 3)"
  need_root
  mkdir -p "$LOGDIR" "$STATEDIR" "$SNAPDIR" "$REPORTDIR" "$LFS"
  if [ -f "$STATEDIR/$stage.done" ]; then ok "stage $stage already done"; return 0; fi
  info "=== stage $stage ==="
  case "$stage" in
    host-check) stage_host_check ;;
    sources)    stage_sources ;;
    chroot-tools)
      # LFS ch. 7.2: from here on everything in $LFS belongs to root.
      chown -R root:root "$LFS"/{usr,var,etc,tools} "$LFS/lib64" 2>/dev/null || true
      chown -R root:root "$LFS/sources"
      run_recipe_dir "$stage" "$kind" "$dir"
      snapshot temp-system ;;
    base-system)
      run_recipe_dir "$stage" "$kind" "$dir"
      snapshot base-system ;;
    *)          run_recipe_dir "$stage" "$kind" "$dir" ;;
  esac
  touch "$STATEDIR/$stage.done"
  ok "stage $stage complete"
  write_report
}

snapshot() {
  local f="$SNAPDIR/$1.tar.zst"
  info "Saving snapshot $f (restore with: tar -C \$LFS -xpf $f)"
  tar --exclude=./sources --exclude=./connectos-build -C "$LFS" -cpf - . | zstd -T0 -q -o "$f" -f
}

write_report() {
  mkdir -p "$REPORTDIR"
  local rep="$REPORTDIR/build-report.txt"
  {
    echo "ConnectOS build report"
    echo "version:   $CONNECTOS_VERSION ($CONNECTOS_CODENAME)"
    echo "generated: $(date -u +%FT%TZ)"
    echo "host:      $(uname -srm); $(. /etc/os-release; echo "$PRETTY_NAME")"
    echo "jobs:      $JOBS   tests: $CONNECTOS_RUN_TESTS"
    echo
    echo "Stage status:"
    local s
    for s in $(stage_names); do
      if [ -f "$STATEDIR/$s.done" ]; then printf '  %-16s DONE\n' "$s"
      elif [ -d "$STATEDIR/$s" ] && ls "$STATEDIR/$s"/*.done >/dev/null 2>&1; then
        printf '  %-16s PARTIAL (%s recipes done)\n' "$s" "$(ls "$STATEDIR/$s"/*.done | wc -l)"
      else printf '  %-16s not started\n' "$s"; fi
    done
    echo
    echo "Recipe history (stage recipe result duration):"
    [ -f "$STATEDIR/history" ] && cat "$STATEDIR/history"
  } >"$rep"
  if [ -d "$(dirname "$OUT_WIN")" ]; then
    mkdir -p "$OUT_WIN/build-reports"
    cp "$rep" "$OUT_WIN/build-reports/build-report.txt"
    [ -f "$LOGDIR/host-check.log" ] && cp "$LOGDIR/host-check.log" "$OUT_WIN/build-reports/" || true
  fi
}

# ---------------------------------------------------------------- dispatch

# Everything runs from main() and the file ends in `exit`, so editing this
# script while a build is running cannot make bash execute half-read lines.
main() {
local cmd s st start end go
cmd="${1:-list}"; shift || true
case "$cmd" in
  list)
    for s in $(stage_names); do
      if [ -f "$STATEDIR/$s.done" ]; then st=done; else st=pending; fi
      printf '%-16s %-8s %s\n' "$s" "$st" "$(stage_field "$s" 3)"
    done ;;
  all)
    for s in $(stage_names); do run_stage "$s"; done ;;
  upto)
    end="${1:?usage: upto <stage>}"
    stage_field "$end" 1 >/dev/null || die "unknown stage $end"
    for s in $(stage_names); do run_stage "$s"; [ "$s" = "$end" ] && break; done ;;
  from)
    start="${1:?usage: from <stage>}"; go=0
    stage_field "$start" 1 >/dev/null || die "unknown stage $start"
    for s in $(stage_names); do [ "$s" = "$start" ] && go=1; [ "$go" = 1 ] && run_stage "$s"; done ;;
  reset)
    start="${1:?usage: reset <stage>}"; go=0
    stage_field "$start" 1 >/dev/null || die "unknown stage $start"
    for s in $(stage_names); do
      [ "$s" = "$start" ] && go=1
      [ "$go" = 1 ] && rm -rf "$STATEDIR/$s" "$STATEDIR/$s.done"
    done
    warn "markers cleared from $start on. The root file system itself is unchanged:"
    warn "restore a snapshot from $SNAPDIR if the stage modified it." ;;
  edition) need_root; bash "$PROJECT/scripts/build-edition.sh" "${1:?kde|gnome}" ;;
  run-dir)
    # internal: run a recipe directory in a chroot of $LFS (used by build-edition.sh)
    need_root; mkdir -p "$LOGDIR" "$STATEDIR"
    run_recipe_dir "${1:?step}" chroot "${2:?dir}" ;;
  iso)     need_root; bash "$PROJECT/scripts/make-iso.sh" "${1:?kde|gnome}" ;;
  report)  write_report; cat "$REPORTDIR/build-report.txt" ;;
  umount)  umount_vkfs ;;
  *)
    stage_field "$cmd" 1 >/dev/null || die "unknown command or stage: $cmd"
    run_stage "$cmd" ;;
esac
}

main "$@"
exit $?

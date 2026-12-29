#!/usr/bin/env bash
# Runs ON THE SERVER, from the upload folder made by "release.py live". Based on the v1.0.16 rollout.
#   precheck  looks only, changes nothing; the server keeps running
#   update    wait until nobody is connected, stop, full world copy, new files, start, health check
#   health    the checks after a start, on their own
#   rollback  the old jars, settings AND the world from the copy made by update
# DRY=1 prints every changing command instead of running it.
# update keeps clear of the nightly window (RELEASE_CHANNELS.md section 3): it never starts near it, and holds the
# window's own lock while it works. Exit code 75 and RESULT=NIGHTLY_WINDOW: nothing was changed, run it again later.
set -Eeuo pipefail

ACTION="${1:?precheck, update, health or rollback}"; shift
VERSION="" AT="now" BACKUP_ROOT="" BACKUP="" FROM_SCHEMA="" CHECK_EVERY=300 MAX_WAIT=720 START_TIMEOUT=900
# The nightly window: when it stops the servers, when its script starts and takes the lock (dingbox-nightly.timer),
# how long before that an update must not start any more, and the lock itself (vps-ops/channels/remote/nightly_window.sh).
WINDOW_STOP="03:00" WINDOW_LOCKED_FROM="01:50" WINDOW_MARGIN=45 NIGHTLY_LOCK="${DB_NIGHTLY_LOCK:-/run/dingbox-nightly.lock}"
# Only when the owner says so, and only on the unstable server: do not wait for 0 players, but warn them in game.
NO_WAIT=0 WARN_SECONDS=""
# The server's own copies of these stay, unless --overwrite-live names them: the settings guard on the server owns them.
KEEP=(config/ftbbackups2.json server.properties) OVERWRITE=()
while [ $# -gt 0 ]; do
  case "$1" in
    --version) VERSION="$2"; shift 2 ;;
    --at) AT="$2"; shift 2 ;;                       # not before: "now" or seconds since 1970
    --check-every) CHECK_EVERY="$2"; shift 2 ;;     # seconds
    --max-wait) MAX_WAIT="$2"; shift 2 ;;           # minutes
    --backup-root) BACKUP_ROOT="$2"; shift 2 ;;
    --backup) BACKUP="$2"; shift 2 ;;               # rollback: which copy
    --from-schema) FROM_SCHEMA="$2"; shift 2 ;;     # empty: no save conversion expected
    --start-timeout) START_TIMEOUT="$2"; shift 2 ;;
    --keep-live) KEEP+=("$2"); shift 2 ;;
    --overwrite-live) OVERWRITE+=("$2"); shift 2 ;;
    --no-wait-empty) NO_WAIT=1; shift ;;
    --warn-seconds) WARN_SECONDS="$2"; shift 2 ;;   # with --no-wait-empty: 60 (default) to 600
    --window-stop) WINDOW_STOP="$2"; shift 2 ;;               # HH:MM, server time
    --window-locked-from) WINDOW_LOCKED_FROM="$2"; shift 2 ;; # HH:MM, server time
    --window-margin) WINDOW_MARGIN="$2"; shift 2 ;;           # minutes
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
done
[ -n "$VERSION" ] || { echo "--version is missing" >&2; exit 2; }

ROOT="${DB_ROOT:-/opt/minecraft}"                   # DB_ROOT and DB_SERVICE: the nightly window sets them for the stable server; the other DB_* are for tests
SERVER="$ROOT/server"; WORLD="$SERVER/world"; LOG="$SERVER/logs/latest.log"
STAGING="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_ROOT="${BACKUP_ROOT:-$ROOT/backups}"
RCON="${DB_RCON:-python3 $ROOT/scripts/mc-rcon.py}"
SUDO="${DB_SUDO-sudo}"; OWNER="${DB_OWNER:-minecraft:minecraft}"
SERVICE="${DB_SERVICE:-minecraft.service}"             # default: the unstable server
DRY="${DRY:-0}"; NOW="$(date +%Y%m%d-%H%M%S)"
OWN_MODS="dingaloos_npcs dingaloos_technology dingaloos_gregtech_adjustments dingaloos_optimizations"
PLAYERS="unknown"
SAVED_LINE="All dimensions are saved"
PHASE="check"; IN_WINDOW=0

say() { echo "[$(date +%H:%M:%S)] $*"; }
stop_here() { say "STOP: $*"; exit 1; }
run() { echo "  + $*"; if [ "$DRY" != 1 ]; then "$@"; fi; }
napp() { echo "  + sleep $1"; if [ "$DRY" != 1 ]; then sleep "$1"; fi; }
active() { systemctl is-active --quiet "$SERVICE"; }
files_and_bytes() { $SUDO find "$1" -type f -printf '%s\n' | awk '{n++; b+=$1} END {printf "%d %.0f\n", n, b}'; }
lf_sha() { tr -d '\r' < "$1" | sha256sum | cut -c1-64; }
contains() { local want="$1" x; shift; for x in "$@"; do [ "$x" = "$want" ] && return 0; done; return 1; }
own_jars() { find "$SERVER/mods" -maxdepth 1 -type f -name 'dingaloos_*.jar' | sort; }

on_exit() {
  local rc=$?
  trap - EXIT
  if [ $rc -eq 75 ]; then echo "RESULT=NIGHTLY_WINDOW"; exit $rc; fi
  if [ $rc -ne 0 ]; then
    case "$PHASE" in
      stopped) say "Nothing was replaced. Starting the old version again."; run $SUDO systemctl start "$SERVICE" || true ;;
      installed) say "The new files are in place. To go back, jars and world:"
                 say "  bash $STAGING/server_update.sh rollback --version $VERSION --backup $BACKUP" ;;
      rolling) say "The rollback did not finish. The copy in $BACKUP is untouched unless a line above says it was moved. Do not start the server before looking." ;;
    esac
    echo "RESULT=FAILED"
  else
    echo "RESULT=OK"
  fi
  exit $rc
}
trap on_exit EXIT

# --- the nightly window ---
later() { say "NIGHTLY WINDOW: $*. Nothing was changed. Run the update again after the window."; exit 75; }

called_by_window() { # true if a parent holds the nightly lock and passed it on: then this run is part of the window
  local fd
  [ -e "$NIGHTLY_LOCK" ] && command -v flock >/dev/null || return 1
  for fd in /proc/$$/fd/*; do
    if [ "$(readlink -f "$fd")" = "$(readlink -f "$NIGHTLY_LOCK")" ] && flock -n "${fd##*/}"; then return 0; fi
  done
  return 1
}

near_window() { # true from WINDOW_MARGIN minutes before the window's script starts until the servers have been stopped
  local now stop from
  now="$(date +%s)"; stop="$(date -d "today $WINDOW_STOP" +%s)"
  if [ "$stop" -le "$now" ]; then stop="$(date -d "tomorrow $WINDOW_STOP" +%s)"; fi
  from="$(date -d "$(date -d "@$stop" +%Y-%m-%d) $WINDOW_LOCKED_FROM" +%s)"
  if [ "$from" -gt "$stop" ]; then from=$((from - 86400)); fi
  [ "$now" -ge $((from - WINDOW_MARGIN * 60)) ]
}

take_nightly_lock() { # false if the window has it. Held until this script ends, or until let_go
  if [ "$IN_WINDOW" = 1 ]; then return 0; fi
  if [ "$DRY" = 1 ]; then echo "  + flock -n $NIGHTLY_LOCK   (shared with the nightly window)"; return 0; fi
  if ! command -v flock >/dev/null; then
    [ "$(uname -s)" != Linux ] || stop_here "flock is missing, so the nightly window cannot be kept out"
    return 0
  fi
  if [ ! -e "$NIGHTLY_LOCK" ]; then $SUDO touch "$NIGHTLY_LOCK"; fi
  exec 7< "$NIGHTLY_LOCK"
  flock -n 7 || { exec 7<&-; return 1; }
}
let_go() { exec 7<&-; }

check_no_wait() { # where and how --no-wait-empty may be used
  if [ "$NO_WAIT" = 0 ]; then
    [ -z "$WARN_SECONDS" ] || stop_here "--warn-seconds goes with --no-wait-empty"
    return 0
  fi
  WARN_SECONDS="${WARN_SECONDS:-60}"
  [ "$ACTION" = update ] || stop_here "--no-wait-empty is for update only"
  if [ "$SERVICE" != minecraft.service ] || [ "$IN_WINDOW" = 1 ]; then stop_here "--no-wait-empty is for the unstable server only, not for $SERVICE or the nightly window"; fi
  [[ "$WARN_SECONDS" =~ ^[1-9][0-9]{1,2}$ ]] && [ "$WARN_SECONDS" -ge 60 ] && [ "$WARN_SECONDS" -le 600 ] || stop_here "--warn-seconds must be 60 to 600"
}

right_server() { # the folder and the service must belong together
  case "$ROOT $SERVICE" in
    "/opt/minecraft minecraft.service" | "/opt/minecraft-stable minecraft-stable.service") ;;
    "/opt/minecraft "* | "/opt/minecraft-stable "* | *" minecraft-stable.service") stop_here "$SERVICE is not the service of $ROOT" ;;
  esac
  if [ "$SERVICE" != minecraft.service ] && [ "$ACTION" = update ] && [ "$IN_WINDOW" = 0 ] && [ "$DRY" != 1 ]; then
    stop_here "$SERVICE is updated only by the nightly window, after the owner's Approve (RELEASE_CHANNELS.md R5)"
  fi
}

plan_files() { # writes the list of settings and scripts to install to stdout; problems to stderr
  local base new path live bad=0
  while read -r base new path; do
    if [ ! -f "$SERVER/$path" ]; then echo "$path"; continue; fi
    live="$(lf_sha "$SERVER/$path")"
    if [ "$live" = "$new" ]; then continue; fi
    if ! contains "$path" ${OVERWRITE[@]+"${OVERWRITE[@]}"} && contains "$path" ${KEEP[@]+"${KEEP[@]}"}; then echo "  keeping the live $path" >&2; continue; fi
    if [ "$live" = "$base" ] || contains "$path" ${OVERWRITE[@]+"${OVERWRITE[@]}"}; then echo "$path"; continue; fi
    echo "  changed on the server since the last release: $path (choose --keep-live or --overwrite-live)" >&2
    bad=1
  done < "$STAGING/settings.txt"
  return $bad
}

precheck() {
  say "Checking, nothing is changed"
  (cd "$STAGING/files" && sha256sum --quiet -c ../payload.sha256) || stop_here "the upload is damaged"
  [ -f "$WORLD/level.dat" ] || stop_here "no world in $WORLD"
  if active; then say "server is running"
  elif [ "$ACTION" = update ] && [ "$IN_WINDOW" = 0 ] && [ "$DRY" != 1 ]; then
    stop_here "the server is not running. That does not count as empty: somebody stopped it, or it crashed. Find out why and start it first"
  else say "NOTE: server is not running"; fi
  say "own mods now:"; own_jars | sed 's|.*/|    |'
  if [ -f "$SERVER/.dingbox-release" ] && [ "$(cat "$SERVER/.dingbox-release")" = "$VERSION" ]; then
    stop_here "v$VERSION is already installed. Use health or rollback; a second update would back up the converted world"
  fi
  local list; list="$(plan_files)" || stop_here "see the lines above"
  say "settings and scripts to install:"; echo "${list:-(none)}" | sed 's/^/    /'
  local bytes free
  bytes="$($SUDO du -sb "$WORLD" | cut -f1)"
  free="$(df --output=avail -B1 "$(existing_parent "$BACKUP_ROOT")" | tail -n 1 | tr -d ' ')"
  say "world: $((bytes / 1048576)) MB; free for the copy: $((free / 1048576)) MB"
  [ "$free" -gt $((bytes + bytes / 10 + 2147483648)) ] || stop_here "not enough free space for a full world copy; use --backup-root on a bigger disk"
  if ls "$SERVER"/mods/DistantHorizons*.jar >/dev/null 2>&1; then say "NOTE: Distant Horizons is in the server's mods folder; it was taken out on purpose on 23 December"; fi
  grep -qx 'view-distance=10' "$SERVER/server.properties" && grep -qx 'simulation-distance=8' "$SERVER/server.properties" \
    || say "NOTE: server.properties does not have view-distance=10 and simulation-distance=8"
  look_at_players
  if [ "$DRY" != 1 ]; then say "players connected: $PLAYERS"; fi
}

existing_parent() { local d="$1"; while [ ! -d "$d" ]; do d="$(dirname "$d")"; done; echo "$d"; }

look_at_players() { # sets PLAYERS to a number, "stopped", or "unknown" if the server gave no clear answer
  if [ "$DRY" = 1 ]; then echo "  + $RCON list"; PLAYERS=0; return; fi
  if ! active; then PLAYERS=stopped; return; fi
  PLAYERS="$({ $RCON "list" 2>/dev/null || true; } | sed -nE 's/.*There are ([0-9]+) of a max.*/\1/p' | head -n 1)"
  PLAYERS="${PLAYERS:-unknown}"
}

wait_for_time() { # --at
  if [ "$AT" != now ] && [ "$AT" -gt "$(date +%s)" ]; then
    say "not before $(date -d "@$AT" '+%Y-%m-%d %H:%M:%S %Z')"
    napp $((AT - $(date +%s)))
  fi
}
keep_clear() {
  if [ "$DRY" != 1 ] && near_window; then later "it is less than $WINDOW_MARGIN min before $WINDOW_LOCKED_FROM, when the nightly window (stop at $WINDOW_STOP) begins"; fi
}
not_cancelled() { if [ -f "$STAGING/cancel" ]; then stop_here "cancelled while waiting; nothing was changed"; fi; }

warn_and_go() { # --no-wait-empty: in place of waiting for 0 players. Returns with the lock held, directly before the stop
  local left="$WARN_SECONDS" next
  wait_for_time
  not_cancelled; keep_clear
  take_nightly_lock || later "it is running now"
  say "NOT waiting for 0 players (players: $PLAYERS). Warning them $WARN_SECONDS s ahead"
  while :; do
    # Without an answer nobody was warned, so nothing happens then.
    run $RCON "say The server restarts for an update in $left seconds." || stop_here "the server did not take the warning for the players; nothing was changed"
    next=0; if [ "$left" -gt 30 ]; then next=30; elif [ "$left" -gt 10 ]; then next=10; fi
    napp $((left - next)); left=$next
    if [ -f "$STAGING/cancel" ]; then run $RCON "say The update was cancelled." || true; fi
    not_cancelled
    if [ "$DRY" != 1 ] && ! active; then stop_here "somebody stopped the server during the warning; nothing was changed"; fi
    [ "$left" -gt 0 ] || break
  done
  # Plain save-all: with "flush" the log line that proves the save at the stop would already be there.
  run $RCON "save-all" || say "NOTE: save-all got no answer; the stop itself saves the world"
}

wait_until_empty() { # returns only when a running server says 0 players; "unknown" and "stopped" never count as empty
  local deadline
  if [ "$IN_WINDOW" = 1 ]; then
    ! active || stop_here "called by the nightly window, but the server is running"
    say "the nightly window stopped the server"; return
  fi
  wait_for_time
  deadline=$(($(date +%s) + MAX_WAIT * 60))
  while :; do
    not_cancelled
    keep_clear
    look_at_players
    if [ "$DRY" = 1 ]; then echo "  (ends with RESULT=NIGHTLY_WINDOW and changes nothing from $WINDOW_MARGIN min before $WINDOW_LOCKED_FROM until the window at $WINDOW_STOP is over)"
      echo "  (goes on at 0 players; otherwise looks again every $CHECK_EVERY s, for at most $MAX_WAIT min, then ends with an error)"; return; fi
    if [ "$PLAYERS" = 0 ]; then say "nobody is connected"; return; fi
    if [ $(($(date +%s) + CHECK_EVERY)) -gt $deadline ]; then
      stop_here "still not empty after $MAX_WAIT min (players: $PLAYERS). Nothing was changed; run the update again later"
    fi
    if [ "$PLAYERS" = stopped ]; then say "the server is stopped; that does not count as empty. Waiting, next look in $CHECK_EVERY s"
    else say "players connected: $PLAYERS. Waiting, next look in $CHECK_EVERY s"; fi
    sleep "$CHECK_EVERY"
  done
}

stop_server() {
  local before=0 after i
  if [ "$IN_WINDOW" = 1 ]; then PHASE="stopped"; return; fi
  if [ "$NO_WAIT" = 1 ]; then warn_and_go; fi
  before="$(grep -c "$SAVED_LINE" "$LOG" || true)"
  while [ "$NO_WAIT" = 0 ]; do # the last look, with the lock, directly before the stop
    take_nightly_lock || later "it is running now"
    look_at_players
    if [ "$PLAYERS" = 0 ]; then break; fi
    let_go # waiting with the lock would make the nightly window skip its backup
    if [ "$PLAYERS" = stopped ]; then say "the server was stopped in the meantime"; else say "somebody joined in the meantime"; fi
    wait_until_empty
  done
  PHASE="stopped"
  run $SUDO systemctl stop "$SERVICE"
  if [ "$DRY" = 1 ]; then return; fi
  for i in $(seq 1 180); do active || break; sleep 1; done
  ! active || stop_here "the server did not stop"
  after="$(grep -c "$SAVED_LINE" "$LOG" || true)"
  [ "$after" -gt "$before" ] || stop_here "the log does not say '$SAVED_LINE' after the stop; the world may be incomplete"
  say "server stopped, world saved"
}

back_up() {
  BACKUP="$BACKUP_ROOT/pre-v$VERSION-$NOW"
  say "Full copy of the stopped world to $BACKUP"
  run $SUDO mkdir -p "$BACKUP/mods" "$BACKUP/root"
  run $SUDO cp -a "$WORLD" "$BACKUP/world"
  local d f
  for d in config defaultconfigs kubejs; do if [ -d "$SERVER/$d" ]; then run $SUDO cp -a "$SERVER/$d" "$BACKUP/$d"; fi; done
  while read -r f; do if [ -n "$f" ]; then run $SUDO cp -a "$f" "$BACKUP/mods/"; fi; done < <(own_jars)
  for f in server.properties LICENSE THIRD_PARTY_NOTICES.md SERVER_README.txt; do
    if [ -f "$SERVER/$f" ]; then run $SUDO cp -a "$SERVER/$f" "$BACKUP/root/"; fi
  done
  if [ "$DRY" = 1 ]; then echo "  (then: file count and bytes of both worlds must match, level.dat and all NPC files compared byte by byte)"; return; fi
  local want got
  want="$(files_and_bytes "$WORLD")"; got="$(files_and_bytes "$BACKUP/world")"
  [ "$want" = "$got" ] || stop_here "the copy differs: world has '$want', copy has '$got' (files bytes)"
  [ "${got#* }" -gt 0 ] || stop_here "the copy is empty"
  $SUDO cmp "$WORLD/level.dat" "$BACKUP/world/level.dat" || stop_here "level.dat differs"
  if [ -d "$WORLD/dingaloos_npcs" ]; then $SUDO diff -r "$WORLD/dingaloos_npcs" "$BACKUP/world/dingaloos_npcs" || stop_here "the NPC files differ"; fi
  [ -n "$($SUDO find "$BACKUP/mods" -name 'dingaloos_npcs-*.jar')" ] || stop_here "the old NPC jar is not in the copy"
  echo "$got" | $SUDO tee "$BACKUP/COMPLETE" >/dev/null
  say "BACKUP OK: ${got% *} files, $(( ${got#* } / 1048576 )) MB in $BACKUP/world"
}

prune_old_backups() { # keep only the single newest pre-v* rollback copy (or $1 if named); never touch restic-repo or other entries
  local keep="${1:-}" d kept=0
  [ -d "$BACKUP_ROOT" ] || return 0
  while IFS= read -r d; do
    [ -n "$d" ] || continue
    d="${d%/}"
    [ -d "$d" ] || continue
    if [ -n "$keep" ]; then
      [ "$d" != "$keep" ] || continue
    elif [ "$kept" -eq 0 ]; then
      kept=1; continue
    fi
    say "Pruning superseded pre-update backup $d (keep-only-most-recent policy)"
    run $SUDO rm -rf -- "$d"
  done < <(ls -1dt "$BACKUP_ROOT"/pre-v*/ 2>/dev/null || true)
}

install_files() {
  local list path f
  list="$(plan_files 2>/dev/null)" || stop_here "a setting changed on the server meanwhile; run precheck"
  PHASE="installed"
  say "Removing the old jars of Dingaloo's mods, installing v$VERSION"
  while read -r f; do if [ -n "$f" ]; then run $SUDO rm -f -- "$f"; fi; done < <(own_jars)
  for f in "$STAGING"/files/mods/*.jar; do run $SUDO cp "$f" "$SERVER/mods/"; run $SUDO chown "$OWNER" "$SERVER/mods/$(basename "$f")"; done
  while read -r path; do
    if [ -z "$path" ]; then continue; fi
    if [ ! -d "$(dirname "$SERVER/$path")" ]; then run $SUDO mkdir -p "$(dirname "$SERVER/$path")"; run $SUDO chown "$OWNER" "$(dirname "$SERVER/$path")"; fi
    run $SUDO cp "$STAGING/files/$path" "$SERVER/$path"
    run $SUDO chown "$OWNER" "$SERVER/$path"
  done <<< "$list"
  if [ "$DRY" = 1 ]; then echo "  + echo $VERSION > $SERVER/.dingbox-release"; return; fi
  echo "$VERSION" | $SUDO tee "$SERVER/.dingbox-release" >/dev/null
}

check_jars() { # folder with the jars that should be there
  local mod want have
  for mod in $OWN_MODS; do
    want="$(find "$1" -maxdepth 1 -name "$mod-*.jar" | sort | xargs -r -n1 basename)"
    have="$(find "$SERVER/mods" -maxdepth 1 -name "$mod-*.jar" | sort | xargs -r -n1 basename)"
    [ "$want" = "$have" ] || stop_here "$mod: mods folder has '$have', expected '$want'"
    if [ -n "$want" ]; then cmp -s "$1/$want" "$SERVER/mods/$want" || stop_here "$want is damaged"; say "  ok $want"; fi
  done
}

start_server() {
  START_TS="$(date +%s)"
  run $SUDO systemctl start "$SERVICE"
  if [ "$DRY" = 1 ]; then echo "  (then: wait up to $START_TIMEOUT s for 'Done' in $LOG)"; return; fi
  local i done_line=""
  for ((i = 0; i < START_TIMEOUT; i += 2)); do
    active || { tail -n 60 "$LOG"; stop_here "the server ended while starting"; }
    if [ -f "$LOG" ] && [ "$(stat -c %Y "$LOG")" -ge "$START_TS" ]; then
      done_line="$(grep -E 'Done \([0-9.,]+s\)! For help' "$LOG" | tail -n 1 || true)"
      [ -z "$done_line" ] || break
    fi
    sleep 2
  done
  [ -n "$done_line" ] || stop_here "no 'Done' within $START_TIMEOUT s"
  say "SERVER UP: $done_line"
}

health() { # folder with the expected jars, schema the save must have been converted from (or empty)
  if [ "$DRY" = 1 ]; then
    echo "  (then: one jar for each mod and the right one; versions as the running server reports them; no SAFE MODE, ERROR or"
    echo "   exception from Dingaloo's mods; save converted from schema ${2:-(not expected)}; still running after ${DB_SETTLE:-60} s)"
    echo "  + $RCON forge mods"; echo "  + $RCON forge tps"; echo "  + $RCON list"; return
  fi
  local errors mods jar id ver unsure=0
  sleep "${DB_SETTLE:-60}"
  active || stop_here "the server is not running"
  check_jars "$1"
  if grep -q 'SAFE MODE' "$LOG"; then grep -A3 'SAFE MODE' "$LOG" | head -n 8; stop_here "the NPC mod could not read the save"; fi
  errors="$(grep -iE '(dingaloos_npcs|dingaloos_gregtech_adjustments|dingaloos_technology|dingaloos_optimizations|com\.dingaloo|\[co\.di\.)' "$LOG" | grep -E '/(ERROR|FATAL)\]|Exception' || true)"
  [ -z "$errors" ] || { echo "$errors" | head -n 20; stop_here "errors from Dingaloo's mods"; }
  say "  ok no errors from Dingaloo's mods"
  if [ -n "$2" ]; then
    grep -q "bringing data of schema $2 up to date" "$LOG" && [ -d "$WORLD/dingaloos_npcs/backup-schema-$2" ] \
      || stop_here "the save was not converted from schema $2; see the RECOVERY lines in $LOG"
    say "  ok save converted from schema $2"
  fi
  mods="$($RCON "forge mods" || true)"
  for jar in "$1"/*.jar; do
    id="$(basename "$jar" .jar)"; ver="${id##*-}"; id="${id%-*}"
    if echo "$mods" | grep -qF "$id-$ver.jar" || echo "$mods" | grep -F "$id" | grep -qF "$ver" || grep -qE "$id[ :-]+v?${ver//./\\.}([^0-9.]|\.jar|$)" "$LOG"; then
      say "  ok running $id $ver"
    else say "  NOT CONFIRMED: $id $ver is in the mods folder, but the server did not name it"; unsure=1; fi
  done
  $RCON "forge tps" | tail -n 3 || true
  $RCON "list" || true
  [ $unsure = 0 ] || say "Look at the server's own mod list before telling players it is done"
  say "HEALTH OK"
}

roll_back() {
  [ -n "$BACKUP" ] || BACKUP="$(ls -1dt "$BACKUP_ROOT/pre-v$VERSION-"*/ 2>/dev/null | head -n 1 | sed 's|/$||' || true)"
  if [ "$DRY" = 1 ] && [ ! -d "$BACKUP" ]; then BACKUP="$BACKUP_ROOT/pre-v$VERSION-<time of the update>"; fi
  say "Rolling back from $BACKUP. Everything played since the update is lost."
  if [ "$DRY" != 1 ]; then
    [ -f "$BACKUP/COMPLETE" ] || stop_here "$BACKUP is not a finished copy"
    [ "$(files_and_bytes "$BACKUP/world")" = "$(cat "$BACKUP/COMPLETE")" ] || stop_here "the copy changed since it was made"
  fi
  run $RCON "say The server goes back to the previous version in 10 seconds." || true
  napp 10
  if active; then run $SUDO systemctl stop "$SERVICE"; fi
  if [ "$DRY" != 1 ]; then for _ in $(seq 1 180); do active || break; sleep 1; done; ! active || stop_here "the server did not stop"; fi
  PHASE="rolling"
  local aside="$SERVER/replaced-v$VERSION-$NOW" d f bytes free
  run $SUDO mkdir -p "$aside/mods"
  run $SUDO mv "$WORLD" "$aside/world"
  if [ "$DRY" = 1 ]; then run cp -a "$BACKUP/world" "$WORLD"; else
    bytes="$(cut -d' ' -f2 "$BACKUP/COMPLETE")"
    free="$(df --output=avail -B1 "$SERVER" | tail -n 1 | tr -d ' ')"
    if [ "$free" -gt $((bytes + 1073741824)) ]; then run $SUDO cp -a "$BACKUP/world" "$WORLD"
    else say "too little space for a second copy: MOVING the backup world into place"; run $SUDO mv "$BACKUP/world" "$WORLD"; fi
    [ "$(files_and_bytes "$WORLD")" = "$(cat "$BACKUP/COMPLETE")" ] || stop_here "the restored world is incomplete"
  fi
  for d in config defaultconfigs kubejs; do
    if [ -d "$BACKUP/$d" ] || [ "$DRY" = 1 ]; then run $SUDO mv "$SERVER/$d" "$aside/$d"; run $SUDO cp -a "$BACKUP/$d" "$SERVER/$d"; fi
  done
  while read -r f; do if [ -n "$f" ]; then run $SUDO mv "$f" "$aside/mods/"; fi; done < <(own_jars)
  if [ "$DRY" = 1 ]; then echo "  + cp -a $BACKUP/mods/*.jar $SERVER/mods/"; echo "  + cp -a $BACKUP/root/. $SERVER/"; echo "  + rm -f $SERVER/.dingbox-release"
  else
    $SUDO cp -a "$BACKUP"/mods/*.jar "$SERVER/mods/"
    $SUDO cp -a "$BACKUP/root/." "$SERVER/"
    $SUDO rm -f "$SERVER/.dingbox-release"
  fi
  start_server
  health "$BACKUP/mods" ""
  say "ROLLBACK DONE. The replaced world and files are in $aside; delete them when nobody needs them."
}

if [ "$DRY" != 1 ] && { [ "$ACTION" = update ] || [ "$ACTION" = rollback ]; } && command -v flock >/dev/null; then
  exec 9> "$ROOT/staging/.release.lock"
  flock -n 9 || stop_here "another update or rollback is running"
fi

if called_by_window; then IN_WINDOW=1; fi
right_server
check_no_wait
if [ "$ACTION" = rollback ]; then
  take_nightly_lock || stop_here "the nightly window is running; roll back when it is over"
  if [ "$DRY" != 1 ] && near_window; then say "NOTE: the nightly window is near. If this still runs at $WINDOW_LOCKED_FROM, tonight's backup is skipped."; fi
fi

case "$ACTION" in
  precheck) precheck ;;
  update) prune_old_backups; precheck; if [ "$NO_WAIT" = 0 ]; then wait_until_empty; fi; stop_server; back_up; install_files; start_server; health "$STAGING/files/mods" "$FROM_SCHEMA"; prune_old_backups "$BACKUP"; say "UPDATE DONE. Copy for a rollback: $BACKUP" ;;
  health) health "$STAGING/files/mods" "$FROM_SCHEMA" ;;
  rollback) roll_back ;;
  *) echo "unknown action $ACTION" >&2; exit 2 ;;
esac

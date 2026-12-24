"""Step 5: updates the UNSTABLE server ("the live server"), never the stable one. Dry run unless --execute. The work on the server is done by server_update.sh."""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
import zipfile

from common import CONFIG, HERE, SERVER_MODS, Outward, Release, Stop, confirm, crc, say, sha
from publish import need_ready
from stage import matches

REMOTE = "/opt/minecraft"  # unstable. Stable is updated by the nightly window only (vps-ops/channels), never from here
# Never replace the upload folder while a run is waiting or working. server_update.sh itself holds a lock against a second run.
FREE = "if pgrep -f '[s]erver_update.sh' > /dev/null; then echo 'another update or rollback is running'; exit 1; fi"


def payload(rel: Release) -> Path:
    """work/live: the server jars plus every server file that differs from the previous release."""
    root = rel.work / "live"
    if root.exists():
        shutil.rmtree(root)
    (root / "files" / "mods").mkdir(parents=True)
    changes = json.loads((rel.work / "server_changes.json").read_text(encoding="utf-8"))
    sums, settings = [], []
    with zipfile.ZipFile(rel.assets / rel.server_zip) as new, zipfile.ZipFile(rel.base_dir / CONFIG["base"]["server_zip"]) as old:
        before = set(old.namelist())
        jars = [f"mods/{rel.jars[m].name}" for m in SERVER_MODS]
        for path in jars + sorted(p for p, kind in changes.items() if kind != "removed" and not p.startswith("mods/")):
            if matches(path, CONFIG["never_sent_to_live_server"]):
                continue
            if " " in path:
                raise Stop(f"no spaces allowed in {path}")
            data = new.read(path)
            target = root / "files" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            sums.append(f"{sha(data)}  {path}")
            if path not in jars:
                was = sha(crc.lf(old.read(path))) if path in before else "-"
                settings.append(f"{was} {sha(crc.lf(data))} {path}")
    (root / "payload.sha256").write_text("\n".join(sums) + "\n", encoding="utf-8", newline="\n")
    (root / "settings.txt").write_text("".join(s + "\n" for s in settings), encoding="utf-8", newline="\n")
    (root / "server_update.sh").write_bytes(crc.lf((HERE / "server_update.sh").read_bytes()))
    with tarfile.open(rel.work / "live.tar.gz", "w:gz") as tar:
        for name in ("files", "payload.sha256", "settings.txt", "server_update.sh"):
            tar.add(root / name, arcname=name)
    say(f"Upload for the server ({(rel.work / 'live.tar.gz').stat().st_size:,} bytes):")
    for line in sums:
        say("  " + line[66:])
    return root


def when(text: str) -> str:
    """'now', or a local time as seconds since 1970."""
    if text == "now":
        return text
    moment = datetime.fromisoformat(text).astimezone()
    if moment.timestamp() < time.time():
        raise Stop(f"{moment:%Y-%m-%d %H:%M %z} has passed")
    say(f"Update time: {moment:%Y-%m-%d %H:%M:%S %Z}")
    return str(int(moment.timestamp()))


def options(rel: Release, args, action: str) -> list[str]:
    opts = [action, "--version", rel.version]
    if action in ("precheck", "update"):
        for flag, values in (("--keep-live", args.keep_live), ("--overwrite-live", args.overwrite_live)):
            for v in values or []:
                opts += [flag, v]
        if args.backup_root:
            opts += ["--backup-root", args.backup_root]
    if args.no_wait_empty and action != "update":
        raise Stop("--no-wait-empty is for --action update only")
    if args.warn_seconds and not args.no_wait_empty:
        raise Stop("--warn-seconds goes with --no-wait-empty")
    if args.no_wait_empty:
        opts += ["--no-wait-empty", "--warn-seconds", str(args.warn_seconds or 60)]
        say("NO WAIT: the update does not wait for 0 players; they are warned in game. Only when the owner said so for this version.")
    if action == "update":
        opts += ["--at", when(args.at), "--check-every", str(args.check_every), "--max-wait", str(args.max_wait)]
    if action in ("update", "rollback"):
        w = CONFIG["nightly_window"]
        opts += ["--window-stop", w["stop_at"], "--window-locked-from", w["locked_from"], "--window-margin", str(w["margin_minutes"])]
    if action in ("update", "health") and CONFIG["save_conversion"]:
        opts += ["--from-schema", str(CONFIG["save_conversion"]["from_schema"])]
    if action == "rollback":
        if args.backup_root:
            opts += ["--backup-root", args.backup_root]
        if args.backup:
            opts += ["--backup", args.backup]
    return opts


def ssh(host: str, command: str) -> list[str]:
    return ["ssh", "-o", "BatchMode=yes", "-o", "ServerAliveInterval=15", host, command]


def live(rel: Release, args) -> None:
    action, host = args.action, CONFIG["ssh_host"]
    execute = confirm(args, rel)
    out, there = Outward(execute), f"{REMOTE}/staging/release-{rel.tag}"
    if action == "players":  # one look, needs no staged release
        out.run(ssh(host, "mc-cmd 'list'"))
        return
    if action == "cancel":  # only works while the update is still waiting for an empty server
        out.run(ssh(host, f"touch {there}/cancel && tail -n 3 {there}/update.log"))
        return
    if action != "rollback":
        need_ready(rel, execute)
    if action in ("precheck", "update"):
        payload(rel)
        say("\n1. Upload and unpack")
        out.run(ssh(host, f"{FREE}; rm -rf {there} && mkdir -p {there}"))
        out.run(["scp", "-q", "-o", "BatchMode=yes", str(rel.work / "live.tar.gz"), f"{host}:{there}/"])
        out.run(ssh(host, f"echo '{crc.sha_file(rel.work / 'live.tar.gz')}  {there}/live.tar.gz' | sha256sum -c - && tar -xzf {there}/live.tar.gz -C {there}"))
    opts = " ".join(options(rel, args, action))
    say(f"\n2. {action} on the server")
    if action in ("update", "rollback"):
        log = f"{there}/{action}.log"
        out.run(ssh(host, start_command(there, action, opts)))
        if execute:
            follow(host, log)
        else:
            out.run(ssh(host, f"cat {log}"))
    else:
        out.run(ssh(host, f"bash {there}/server_update.sh {opts}"))
    if not execute:
        say(f"\nWhat server_update.sh would run on the server (simulated here on an invented copy of the folders):")
        say(simulate(rel, opts.split(), dry=True)[1])
        say("LIVE DRY RUN DONE")


def start_command(there: str, action: str, opts: str) -> str:
    """Starts the script detached, so a dropped connection cannot leave the server half updated."""
    return f"nohup setsid bash {there}/server_update.sh {opts} > {there}/{action}.log 2>&1 < /dev/null & echo started"


def follow(host: str, log: str) -> None:
    seen, quiet = 0, 0
    while True:
        p = subprocess.run(ssh(host, f"tail -n +{seen + 1} {log}"), capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode:
            quiet += 1
            if quiet > 40:  # 10 minutes
                raise Stop(f"no connection for 10 minutes. The update goes on by itself; read {log} on the server")
            say("  (no connection, trying again; the update goes on by itself)")
        else:
            quiet = 0
            for line in p.stdout.splitlines():
                seen += 1
                say("  | " + line)
                if line.startswith("RESULT="):
                    if line == "RESULT=NIGHTLY_WINDOW":
                        raise Stop("the update stopped waiting because of the nightly window. The server was not changed. Run the update again after the window")
                    if line != "RESULT=OK":
                        raise Stop("the server reports a failure, see above")
                    return
        time.sleep(15)


# --- simulation: a small invented server folder, fake systemctl and RCON; also used by the tests ---

SYSTEMCTL = r'''#!/usr/bin/env bash
# is-active / stop / start against files in $DB_ROOT
state="$DB_ROOT/running"; log="$DB_ROOT/server/logs/latest.log"
case "$1" in
  is-active) [ -f "$state" ] ;;
  stop) rm -f "$state"; [ -n "$FAKE_NO_SAVE" ] || echo "[x] [Server thread/INFO] [net.minecraft.server.MinecraftServer/]: ThreadedAnvilChunkStorage: All dimensions are saved" >> "$log" ;;
  start)
    touch "$state"; : > "$log"
    if ls "$DB_ROOT"/server/mods/dingaloos_npcs-"$FAKE_NEW".jar >/dev/null 2>&1; then
      if [ "$FAKE_BROKEN" = safemode ]; then echo "[x] [Server thread/ERROR] [com.dingaloostudios.npcs.persist.Persistence/]: SAFE MODE: the saved NPCs cannot be used." >> "$log"
      else
        echo "[x] [Server thread/INFO] [com.dingaloostudios.npcs.persist.RegistryStore/]: RECOVERY bringing data of schema 4 up to date" >> "$log"
        mkdir -p "$DB_ROOT/server/world/dingaloos_npcs/backup-schema-4"; echo schema5 > "$DB_ROOT/server/world/dingaloos_npcs/registry.1.dat"
      fi
    fi
    echo '[x] [Server thread/INFO] [net.minecraft.server.dedicated.DedicatedServer/]: Done (1.0s)! For help, type "help"' >> "$log" ;;
esac
'''
RCON = r'''#!/usr/bin/env bash
case "$1" in
  "say "* | save-all) # FAKE_MUTE: the server takes no command
    [ -z "$FAKE_MUTE" ] || exit 1; echo "$1" >> "$DB_ROOT/said" ;;
  "forge mods") ls "$DB_ROOT/server/mods" ;;
  list) # FAKE_PLAYERS: how many are on at each look, for example "2 0 1 0 0"; the last one stays; x: no answer; stop: the server goes down
    n=$(($(cat "$DB_ROOT/looks" 2>/dev/null || echo 0) + 1)); echo $n > "$DB_ROOT/looks"
    set -- ${FAKE_PLAYERS:-0}; [ $n -le $# ] || n=$#; [ "${!n}" != x ] || exit 1
    [ "${!n}" != stop ] || { rm -f "$DB_ROOT/running"; exit 1; }  # somebody else stops the server
    echo "There are ${!n} of a max of 20 players online:" ;;
  "forge tps") echo "Overall: Mean tick time: 5.0 ms. Mean TPS: 20.000" ;;
esac
'''


def bash() -> str:
    for path in (Path(os.environ.get("ProgramFiles", "")) / "Git" / "bin" / "bash.exe", Path("/bin/bash")):
        if path.is_file():
            return str(path)
    raise Stop("Git Bash was not found; it is needed for the simulation")


def fake_server(rel: Release, root: Path) -> None:
    server = root / "server"
    for d in ("mods", "logs", "world/dingaloos_npcs", "world/region", "config", "defaultconfigs", "kubejs"):
        (server / d).mkdir(parents=True)
    (server / "world/level.dat").write_bytes(b"level")
    (server / "world/dingaloos_npcs/registry.1.dat").write_text("schema4\n", newline="\n")
    (server / "world/region/r.0.0.mca").write_bytes(b"\0" * 4096)
    (server / "server.properties").write_text("view-distance=10\nsimulation-distance=8\n", newline="\n")
    (server / "logs/latest.log").write_text("", newline="\n")
    for m in SERVER_MODS:
        (server / rel.base_jars()[m]["path"]).write_text("old jar\n")
    with zipfile.ZipFile(rel.base_dir / CONFIG["base"]["server_zip"]) as old:
        names = set(old.namelist())
        for line in (rel.work / "live" / "settings.txt").read_text(encoding="utf-8").splitlines():
            path = line.split(" ", 2)[2]
            if path in names:
                (server / path).parent.mkdir(parents=True, exist_ok=True)
                (server / path).write_bytes(old.read(path))
    (root / "running").touch()
    (root / "bin").mkdir()
    (root / "bin/systemctl").write_text(SYSTEMCTL, newline="\n")
    (root / "bin/rcon").write_text(RCON, newline="\n")
    (root / "bin/chown").write_text("#!/usr/bin/env bash\n", newline="\n")
    (root / "bin/sleep").write_text("#!/usr/bin/env bash\n", newline="\n")
    (root / "staging").mkdir()
    for tool in (root / "bin").iterdir():
        tool.chmod(0o755)


def bash_path(path: Path) -> str:
    return f"/{path.drive[0].lower()}{path.as_posix()[2:]}" if os.name == "nt" else str(path)


def fake_env(rel: Release, root: Path, dry: bool = False, **fake: str) -> dict[str, str]:
    posix = bash_path(root)
    return {**os.environ, "DB_ROOT": posix, "DB_SUDO": "", "DB_SERVICE": "", "DB_NIGHTLY_LOCK": f"{posix}/nightly.lock", "DB_RCON": f"{posix}/bin/rcon", "DB_SETTLE": "60" if dry else "0", "DRY": "1" if dry else "0",
            "FAKE_NEW": rel.jars["dingaloos-npcs"].stem.split("-", 1)[1], "FAKE_NO_SAVE": "", "FAKE_BROKEN": "", "FAKE_MUTE": "", "FAKE_PLAYERS": "0", **fake}


def simulate(rel: Release, opts: list[str], dry: bool, root: Path | None = None, **fake: str) -> tuple[int, str]:
    """Runs server_update.sh on this PC against an invented server folder. Reaches nothing else."""
    if not (rel.work / "live" / "settings.txt").is_file():
        payload(rel)
    with tempfile.TemporaryDirectory(prefix="dingbox-sim-") as tmp:
        if root is None:
            root = Path(tmp) / "opt"
            fake_server(rel, root)
        env = fake_env(rel, root, dry, **fake)
        posix = env["DB_ROOT"]
        script = (rel.work / "live" / "server_update.sh").as_posix()
        p = subprocess.run([bash(), "-c", 'export PATH="$DB_ROOT/bin:$PATH"; bash "$0" "$@"', script, *opts], env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        text = (p.stdout + p.stderr).replace(posix, REMOTE)
        text = re.sub(r"[^\s]*/work/live(?=/)", f"{REMOTE}/staging/release-{rel.tag}", text).replace(f"{REMOTE}/bin/rcon", f"python3 {REMOTE}/scripts/mc-rcon.py")
        text = text.replace(f"{REMOTE}/nightly.lock", "/run/dingbox-nightly.lock")
        return p.returncode, text

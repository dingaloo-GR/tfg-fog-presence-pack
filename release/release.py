#!/usr/bin/env python3
"""The release chain of Dingaloo's Civilization. See docs/RELEASE_RUNBOOK.md for the order and the stop conditions.

    python release/release.py <step> [--version 1.1.0] [options]

For the unstable server:  record-versions, preflight, stage, check, github (pre-release), live
After the owner approved the version for stable:  approval (shows the record), cf-mods, cf-pack
Without the server and network:  rehearse
Everything that leaves this PC is a dry run unless --execute --confirm <version> is given.
"""

from __future__ import annotations

import argparse
import sys

import live
from common import CONFIG, Outward, Release, Stop, av, crc, say, stable_approval
from prepare import preflight, record_versions
from publish import cf_mods, cf_pack, check, github
from stage import stage, verify


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("record-versions", "preflight", "stage", "check", "github", "live", "approval", "cf-mods", "cf-pack", "rehearse"))
    ap.add_argument("--version", help=f"pack version (default {CONFIG['release']['version']})")
    ap.add_argument("--channel", choices=("development", "pre-alpha", "alpha"), help=f"release channel (default {CONFIG['release']['channel']})")
    ap.add_argument("--out", help="release folder (default release/out/v<version>)")
    ap.add_argument("--notes", help="patch notes (.md); the first plain paragraph is shown by the launcher")
    ap.add_argument("--jar", action="append", metavar="MOD=PATH", help="built jar of a mod (default: its build/libs)")
    ap.add_argument("--repo", action="append", metavar="MOD=PATH", help="source folder of a mod (default: beside modpack)")
    ap.add_argument("--launcher-exe", help="default: launcher/dist/DingBoxLauncher.exe")
    ap.add_argument("--base-dir", help="folder of the previous release (default: release/config.json)")
    ap.add_argument("--versions-json", help="default: versioning/versions.json")
    ap.add_argument("--reason", default="", help="record-versions: text for the history")
    ap.add_argument("--write", action="store_true", help="record-versions: really change versions.json")
    ap.add_argument("--online", action="store_true", help="preflight: also ask GitHub (read only)")
    ap.add_argument("--dry-run", action="store_true", help="the default; wins over --execute")
    ap.add_argument("--execute", action="store_true", help="really publish, upload or update")
    ap.add_argument("--confirm", metavar="VERSION", help="must repeat the version together with --execute")
    ap.add_argument("--wait-minutes", type=int, default=40, help="cf-mods: how long to wait for approval")
    ap.add_argument("--accept-open-items", type=int, default=-1, metavar="N", help="cf-pack: the owner accepts the N open compliance items")
    ap.add_argument("--action", choices=("players", "precheck", "update", "cancel", "health", "rollback"), default="players", help="live: what to do on the unstable server")
    ap.add_argument("--at", default="now", help='live update: not before this time, "2026-12-27 05:00" (this PC\'s time); default now')
    ap.add_argument("--check-every", type=int, default=300, metavar="SECONDS", help="live update: pause between two looks at the player count (default 300)")
    ap.add_argument("--max-wait", type=int, default=720, metavar="MINUTES", help="live update: give up if players are still on after this long (default 720)")
    ap.add_argument("--no-wait-empty", action="store_true", help="live update: do not wait for 0 players, warn them in game instead. Only when the owner says so for this version")
    ap.add_argument("--warn-seconds", type=int, metavar="SECONDS", help="with --no-wait-empty: how long before the stop the first warning comes, 60 to 600 (default 60)")
    ap.add_argument("--keep-live", action="append", metavar="PATH", help="live: keep the server's own version of this setting")
    ap.add_argument("--overwrite-live", action="append", metavar="PATH", help="live: replace a setting that was changed on the server")
    ap.add_argument("--backup-root", help="live: folder on the server for the world copy (default /opt/minecraft/backups)")
    ap.add_argument("--backup", help="live rollback: which copy (default: the newest for this version)")
    return ap


def rehearse(args) -> int:
    """The whole chain with stand-ins, as a dry run. A rehearsal folder can never be published."""
    say("REHEARSAL: stand-in builds, dry run only. Nothing leaves this PC.")
    args.version, args.rehearsal = args.version or CONFIG["release"]["version"], True
    args.execute, args.accept_open_items = False, -1
    if not args.out:
        raise Stop("rehearse needs --out <scratch folder>")
    rel = Release(args)
    if not rel.rehearsal:
        raise Stop(f"{rel.out} holds a real release; choose another folder")
    if rel.notes is None:
        rel.work.mkdir(parents=True, exist_ok=True)
        rel.notes = rel.work / "notes.md"
        rel.notes.write_text(f"# Rehearsal {rel.version}\n\nPlaceholder notes for the rehearsal of {rel.version}.\n", encoding="utf-8", newline="\n")
    results = {}

    def step(name: str, action) -> None:
        say(f"\n{'=' * 20} {name} {'=' * 20}")
        try:
            code = action()
            results[name] = "ok" if not code else f"{code} problem(s), see above" if name == "preflight" else "NOT READY, see above"
        except Stop as e:
            say(f"STOP: {e}")
            results[name] = f"STOPPED: {e}"

    rel.save()
    step("record-versions", lambda: record_versions(rel, True, args.reason))
    rel.save()
    step("preflight", lambda: preflight(rel, False))
    step("stage", lambda: (stage(rel), verify(rel))[0])
    step("check", lambda: check(rel))
    Outward.log.clear()
    step("github", lambda: github(rel, args))
    for args.action in ("players", "precheck", "update", "cancel", "rollback"):
        step(f"live {args.action}", lambda: live.live(rel, args))

    args.action, args.no_wait_empty = "update", True
    step("update, no wait", lambda: live.live(rel, args))

    def refused(action) -> None:
        try:
            action(rel, args)
        except Stop as e:
            say(f"  ok    refused: {e}")
            return
        raise Stop("this step ran without the owner's approval for stable")

    step("cf-mods refuses", lambda: refused(cf_mods))
    step("cf-pack refuses", lambda: refused(cf_pack))

    def rules() -> None:
        problems = crc.unstable_command_problems(Outward.log)
        if problems:
            raise Stop("; ".join(problems))
        say(f"  ok    {len(Outward.log)} commands: a pre-release, never latest, nothing to CurseForge, nothing to the stable server")

    step("channel rules", rules)
    say(f"\n{'=' * 20} summary {'=' * 20}")
    for name, result in results.items():
        say(f"  {name:18}{result}")
    return 0 if not any(r.startswith("STOPPED") for r in results.values()) else 1


def main() -> int:
    args = parser().parse_args()
    args.rehearsal = False
    if args.dry_run:
        args.execute = False
    if args.step == "rehearse":
        return rehearse(args)
    rel = Release(args)
    if args.step == "record-versions":
        record_versions(rel, args.write, args.reason)
        return 0
    if args.step == "preflight":
        return 1 if preflight(rel, args.online) else 0
    if args.step == "stage":
        stage(rel)
        verify(rel)
        say("\nSTAGE OK. Next: check")
        return 0
    if not (rel.work / "params.json").is_file():
        raise Stop(f"nothing is staged in {rel.out}; run stage first")
    if args.step == "approval":
        say(stable_approval(rel))
        return 0
    if args.step == "check":
        return check(rel, write=not rel.published())  # published files stay as they are
    {"cf-mods": cf_mods, "github": github, "cf-pack": cf_pack, "live": live.live}[args.step](rel, args)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as e:
        say(f"\nSTOP: {e}")
        sys.exit(1)
    except av.VersioningError as e:
        say(f"\nSTOP: {e}")
        sys.exit(1)

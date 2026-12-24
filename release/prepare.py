"""Step 1 (record-versions) and step 2 (preflight). Neither reaches the network unless --online is given."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil

from common import CONFIG, MODS, REPO, Release, Stop, av, crc, file_version, git, gradle_version, jar_version, local, say, sha_file, write_json


def record_versions(rel: Release, write: bool, reason: str) -> None:
    """Puts the jars, the launcher and the pack version into versions.json, with one history line each."""
    if not write:
        if rel.rehearsal:
            raise Stop("a rehearsal always writes its own copy")
        say("DRY RUN: add --write to change versions.json")
    data = rehearsal_versions() if rel.rehearsal else rel.versions()
    comps, now = data["components"], datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    problems: list[str] = []

    def record(name: str, version: str, commit: str, digest: str) -> None:
        old = comps[name]["version"]
        if not av.SemanticTupleVersion.parse(old) < av.SemanticTupleVersion.parse(version):
            problems.append(f"{name}: new content, but {version} is not above {old}")
        say(f"  {name}: {old} -> {version}  {digest[:12]}  {commit}")
        comps[name].update(version=version, commit_sha=commit, content_sha256=digest)
        data["history"].append({"component": name, "version": version, "branch": "main", "commit_sha": commit,
                                "content_sha256": digest, "allocated_at_utc": now, "reason": reason or f"Pack v{rel.version} release"})

    for m in MODS:
        digest = sha_file(rel.jars[m])
        if digest == comps[m]["content_sha256"]:
            say(f"  {m}: {comps[m]['version']} unchanged")
        else:
            record(m, jar_version(rel.jars[m]), git(rel.repos[m], "rev-parse", "--short=8", "HEAD"), digest)
    pack = comps["modpack"]
    record("modpack", rel.version, git(REPO, "rev-parse", "--short=7", "HEAD"), comps["dingaloos-npcs"]["content_sha256"])
    if data["release_channel"] != rel.channel:
        say(f"  release channel: {data['release_channel']} -> {rel.channel}")
        data["release_channel"] = rel.channel
    pack["client_bundle_version"] = pack["server_bundle_version"] = rel.version
    pack["launcher_version"] = file_version(rel.launcher_exe)
    pack["launcher_sha256"] = sha_file(rel.launcher_exe)
    say(f"  launcher: {pack['launcher_version']}  {pack['launcher_sha256'][:12]}")
    if problems and not rel.rehearsal:
        raise Stop("; ".join(problems) + ". Raise mod_version, rebuild, try again. Nothing was written.")
    for p in problems:
        say(f"  FAIL  {p} (expected in a rehearsal)")
    if rel.rehearsal:
        rel.versions_json = rel.work / "versions.json"
        write_json(rel.versions_json, data)
    elif write:
        with av.file_lock(rel.versions_json.with_suffix(".lock")):
            av.save_manifest_atomic(rel.versions_json, data)
        say(f"Written: {rel.versions_json}. Commit it now.")


def rehearsal_versions() -> dict:
    """What versions.json will hold after main is merged: main's versions and history, this branch's title."""
    here = json.loads((REPO / "versioning" / "versions.json").read_text(encoding="utf-8"))
    main = json.loads(git(REPO, "show", "main:versioning/versions.json"))
    here["components"], here["history"] = main["components"], main["history"]
    return here


def preflight(rel: Release, online: bool) -> int:
    """Everything that must be true before anything is built or published. Returns the number of problems."""
    r = crc.Report()
    base, comps = CONFIG["base"], rel.versions()["components"]
    r.section("Previous release (the base)")
    for name, want in base["sha256"].items():
        path = rel.base_dir / name
        r.check(path.is_file() and sha_file(path) == want, name, f"{path} is missing or not the file named in release/config.json")

    r.section("Version")
    parse = av.SemanticTupleVersion.parse
    r.check(parse(rel.version) > parse(base["version"]), f"{rel.version} is above {base['version']}", f"{rel.version} is not above the last release {base['version']}")
    r.check(comps["modpack"]["version"] == rel.version, "versions.json has this pack version", f"versions.json says {comps['modpack']['version']}; run record-versions")
    channel = rel.versions()["release_channel"]
    r.check(channel == rel.channel, f"release channel {channel}", f"versions.json says {channel}, this release is {rel.channel}; run record-versions")
    r.check(git(REPO, "tag", "--list", rel.tag) == "", f"no local tag {rel.tag}", f"tag {rel.tag} exists already")
    for problem in av.validate_all(rel.versions_json, REPO):
        r.check(False, "", f"versions.json: {problem}")

    r.section("Repositories")
    for name, repo in [("modpack", REPO), *rel.repos.items()]:
        branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
        dirty = [x for x in git(repo, "status", "--porcelain", "--untracked-files=no").splitlines() if x]
        r.check(not dirty, f"{name}: no uncommitted changes", f"{name}: {len(dirty)} uncommitted change(s) in {repo}")
        r.check(branch == "main", f"{name}: on main ({git(repo, 'rev-parse', '--short=8', 'HEAD')})", f"{name}: on {branch}, a release comes from main")
        behind = git(repo, "rev-list", "--count", "HEAD..main")
        r.check(behind == "0", f"{name}: contains main", f"{name}: lacks {behind} commit(s) of main; merge first, or released settings are undone")
        ahead = git(repo, "rev-list", "--count", "origin/main..HEAD")
        if ahead != "0":
            r.note(f"{name}: {ahead} commit(s) not on GitHub yet (as of the last fetch)")

    r.section("Mods")
    published = rel.base_jars()
    for m in MODS:
        jar, prefix = rel.jars[m], m.replace("-", "_")
        if not r.check(jar.is_file(), f"{m}: {jar.name}", f"{m}: {jar} does not exist"):
            continue
        inside, wanted = jar_version(jar), gradle_version(rel.repos[m])
        named = jar.stem.removeprefix(prefix + "-")
        same = named == wanted and crc.same_version(inside, wanted) and crc.same_version(inside, comps[m]["version"])
        r.check(same, f"{m}: {inside} in the name, the jar, gradle.properties and versions.json",
                f"{m}: versions differ: name {named}, jar {inside}, gradle.properties {wanted}, versions.json {comps[m]['version']}")
        digest = sha_file(jar)
        r.check(digest == comps[m]["content_sha256"], f"{m}: is the file in versions.json", f"{m}: not the file in versions.json; run record-versions")
        if digest != published[m]["sha256"].lower():
            r.check(published[m]["path"] != f"mods/{jar.name}", f"{m}: changed, has a new version",
                    f"{m}: changed, but {jar.name} was already published with other content; raise mod_version and rebuild")
            built, committed = jar.stat().st_mtime, int(git(rel.repos[m], "log", "-1", "--format=%ct"))
            r.check(built >= committed, f"{m}: built after the last commit", f"{m}: the jar is older than the last commit; rebuild")
        else:
            r.note(f"{m}: unchanged since v{base['version']}")

    r.section("Launcher")
    if r.check(rel.launcher_exe.is_file(), str(rel.launcher_exe), f"{rel.launcher_exe} does not exist"):
        ver, old = file_version(rel.launcher_exe), rel.base_manifest()["launcher"]
        r.check(ver == comps["modpack"]["launcher_version"], f"launcher {ver}", f"the exe is {ver}, versions.json says {comps['modpack']['launcher_version']}")
        r.check(sha_file(rel.launcher_exe) == old["sha256"] or parse(ver) > parse(old["version"]), f"launcher {ver} may replace {old['version']}",
                f"launcher changed but is not above {old['version']}; players' launchers would not update")

    r.section("Release notes")
    if r.check(rel.notes is not None and rel.notes.is_file(), str(rel.notes), "no notes; give --notes <file.md>"):
        text = rel.notes.read_text(encoding="utf-8")
        r.check(rel.version in text, "name this version", f"the notes do not mention {rel.version}")
        r.check(summary(text) != rel.base_manifest()["releaseNotes"], "differ from the last release", "the notes are those of the last release")

    r.section("Tools")
    for tool in ("git", "gh", "ssh", "scp"):
        r.check(shutil.which(tool) is not None, tool, f"{tool} is not installed")
    secrets = Path.home() / ".dingbox-secrets"
    if not ((secrets / "cf_api_token.dpapi").is_file() and (secrets / "load_cf_token.ps1").is_file()):
        r.note("CurseForge token file or loader is missing. Not needed now; needed once the owner has approved this version for stable")
    if online:
        r.section("GitHub (read only)")
        who = local(["gh", "api", "user", "--jq", ".login"])
        r.check(who == CONFIG["github_account"], f"gh uses {who}", f"gh uses {who}; run: gh auth switch --user {CONFIG['github_account']}")
        tags = local(["gh", "release", "list", "--repo", CONFIG["github_repo"], "--limit", "100", "--json", "tagName", "--jq", ".[].tagName"]).split()
        r.check(rel.tag not in tags, f"{rel.tag} is not published yet", f"{rel.tag} is already published")
        r.check(f"v{base['version']}" in tags, f"the base v{base['version']} is published", f"v{base['version']} is not on GitHub")
    else:
        r.note("GitHub was not asked (--online does that)")
    say(f"\nPREFLIGHT {'OK' if not r.errors else f'FAILED: {r.errors} problem(s)'}")
    return r.errors


def summary(notes: str) -> str:
    """The first ordinary paragraph of the notes; the launcher shows it."""
    for block in notes.replace("\r\n", "\n").split("\n\n"):
        text = " ".join(block.split())
        if text and not text.startswith(("#", "-", "*", "|", ">")):
            return text
    raise Stop("the release notes need one plain paragraph near the top; the launcher shows it")

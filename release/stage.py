"""Step 3: builds the release folder from the previous release plus everything the pack tree changes.

The older staging scripts only swapped jars. This one also copies every file of versioned-overrides, the server
configs, LICENSE, THIRD_PARTY_NOTICES.md and all of licenses/, and stops if a file changes that nobody expected.
"""

from __future__ import annotations

from datetime import datetime, timezone
from fnmatch import fnmatchcase
import json
from pathlib import Path
import re
import shutil
import zipfile

from common import CONFIG, MODS, REPO, SERVER_MODS, Release, Stop, crc, file_version, on_curseforge, say, server_addresses, sha, sha_file, write_json
from prepare import summary

GAME_FOLDERS = ("config", "defaultconfigs", "kubejs")
OWN_JAR = re.compile(r"mods/dingaloos_[^/]+\.jar")
VERSIONS_IN_PACK = "config/dingaloos_versioning_manifest.json"  # versions.json as the settler mod looks for it in a game folder


def matches(rel: str, patterns: list[str]) -> bool:
    return any(fnmatchcase(rel, p) for p in patterns)


def tree_files(root: Path, strip: int) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        parts = path.relative_to(root).parts[strip:]
        if parts and parts[0] in GAME_FOLDERS:
            rel = "/".join(parts)
            if rel in out:
                raise Stop(f"two overrides hold {rel}: {out[rel]} and {path}")
            out[rel] = path
    return out


def legal_files() -> dict[str, Path]:
    return {name: REPO / name for name in crc.notice_files()}


def blend(old: bytes | None, new: bytes) -> bytes:
    """The new content. Line endings alone are no change: then, or for new lines, the old style stays."""
    if b"\0" in new:
        return new
    new = crc.lf(new)
    if old is None:
        return new
    if crc.lf(old) == new:
        return old
    return new.replace(b"\n", b"\r\n") if old.count(b"\r\n") > old.count(b"\n") / 2 else new


def rebuild(source: Path, target: Path, prefix: str, files: dict[str, bytes], drop) -> dict[str, str]:
    """Copies a zip with some files replaced, added or dropped. Returns {path: added|changed|removed}."""
    changes, left = {}, dict(files)
    tmp = target.with_suffix(".tmp")
    with zipfile.ZipFile(source) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            rel = info.filename.replace("\\", "/")
            rel = rel[len(prefix):] if rel.startswith(prefix) else "\0" + rel
            data = zin.read(info)
            if rel in left:
                new = left.pop(rel)
                if new != data:
                    changes[rel] = "changed"
                data = new
            elif drop(rel):
                changes[rel] = "removed"
                continue
            info.filename = info.filename.replace("\\", "/")
            zout.writestr(info, data, zipfile.ZIP_DEFLATED)
        for rel, data in sorted(left.items()):
            zout.writestr(prefix + rel, data)
            changes[rel] = "added"
    tmp.replace(target)
    return changes


def with_ids(manifest: dict, ids: dict[str, int]) -> dict:
    """The mod list with exactly these files of our own mods in it."""
    ours = set(crc.FIRST_PARTY.values())
    files = [f for f in manifest["files"] if f["projectID"] not in ours]
    files += [{"projectID": crc.FIRST_PARTY[m], "fileID": i, "required": True} for m, i in ids.items()]
    return {**manifest, "files": files}


def curseforge_zip(rel: Release, ids: dict[str, int]) -> Path:
    """The published player zip in CurseForge's form: the same files, but every mod of ours by its file id."""
    source, target = rel.assets / rel.player_zip, rel.work / "curseforge" / rel.cf_zip
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(source) as z:
        manifest = json.loads(z.read("manifest.json"))
    rebuild(source, target, "overrides/", {}, lambda r: OWN_JAR.fullmatch(r) is not None)
    put_manifest(target, with_ids(manifest, ids))
    return target


def stage(rel: Release) -> None:
    if rel.published():
        raise Stop(f"{rel.tag} is on GitHub already. Stable must get the same files (RELEASE_CHANNELS.md R6); a fix is a new version")
    for name, want in CONFIG["base"]["sha256"].items():
        if sha_file(rel.base_dir / name) != want:
            raise Stop(f"{rel.base_dir / name} is not the file named in release/config.json")
    if rel.notes is None:
        raise Stop("give --notes <file.md>")
    versions = rel.versions()
    title, notes = versions["pack_name"], rel.notes.read_text(encoding="utf-8")
    if versions["components"]["modpack"]["version"] != rel.version:
        raise Stop("versions.json does not have this pack version; run record-versions")
    rel.save()
    # assets/ is made of nothing but this step's output, so start empty.
    shutil.rmtree(rel.assets)
    rel.assets.mkdir()

    overrides = tree_files(REPO / "versioned-overrides", 1)
    canonical = tree_files(REPO / "server-config-canonical", 0)
    legal = legal_files()
    player = {k: v for k, v in {**overrides, **legal}.items() if not matches(k, CONFIG["not_in_player_pack"])}
    server = {k: v for k, v in {**overrides, **canonical, **legal}.items() if not matches(k, CONFIG["not_in_server_pack"])}
    jars = {m: rel.jars[m] for m in MODS}

    base_player = rel.base_dir / CONFIG["base"]["player_zip"]
    base_server = rel.base_dir / CONFIG["base"]["server_zip"]
    with zipfile.ZipFile(base_player) as z:
        names = set(z.namelist())
        new_player = {k: blend(z.read("overrides/" + k) if "overrides/" + k in names else None, p.read_bytes()) for k, p in player.items()}
        manifest = json.loads(z.read("manifest.json").decode("utf-8-sig"))
    with zipfile.ZipFile(base_server) as z:
        names = set(z.namelist())
        new_server = {k: blend(z.read(k) if k in names else None, p.read_bytes()) for k, p in server.items()}
    new_server["SERVER_README.txt"] = server_readme(rel, title, versions).encode("utf-8")
    # The settler mod reads this file on both sides (VersioningService: config/dingaloos_versioning_manifest.json) and takes the pack
    # version it shows and compares at join from it. Without the file both sides fall back to pack 1.0. The same bytes go to both
    # packs, so a client and a server of one release always agree.
    shipped_versions = crc.lf(rel.versions_json.read_bytes())
    new_player[VERSIONS_IN_PACK] = new_server[VERSIONS_IN_PACK] = shipped_versions
    new_server.update({f"mods/{jars[m].name}": jars[m].read_bytes() for m in SERVER_MODS})

    # Player zip: mod list from the previous release. A mod of ours that CurseForge does not have goes in as a file:
    # nothing is uploaded to CurseForge before the owner approved the version for stable.
    ids = {m: i for m in MODS if (i := on_curseforge(m, sha_file(jars[m])))}
    bundled = [m for m in MODS if m not in ids]
    manifest = with_ids({**manifest, "name": title, "version": rel.version}, ids)
    new_player.update({f"mods/{jars[m].name}": jars[m].read_bytes() for m in bundled})
    changed_p = rebuild(base_player, rel.assets / rel.player_zip, "overrides/", new_player, lambda r: OWN_JAR.fullmatch(r) is not None)
    put_manifest(rel.assets / rel.player_zip, manifest)
    changed_s = rebuild(base_server, rel.assets / rel.server_zip, "", new_server, lambda r: OWN_JAR.fullmatch(r) is not None)

    for m in MODS:
        shutil.copy2(jars[m], rel.assets / jars[m].name)
    shutil.copy2(rel.launcher_exe, rel.assets / "DingBoxLauncher.exe")
    (rel.assets / f"PATCH_NOTES_{rel.tag}.md").write_text(notes, encoding="utf-8", newline="\n")
    launcher_manifest(rel, versions, title, summary(notes), new_player, changed_p)

    lines = [f"Changes against v{CONFIG['base']['version']}"]
    surprises = []
    for where, changes in (("player pack", changed_p), ("server pack", changed_s)):
        lines.append(f"\n{where}: {len(changes)}")
        for path, kind in sorted(changes.items()):
            ok = matches(path, CONFIG["expected_changes"]) or OWN_JAR.fullmatch(path)
            lines.append(f"  {kind:8}{path}{'' if ok else '   <-- NOT EXPECTED'}")
            if not ok:
                surprises.append(f"{where}: {path}")
    (rel.work / "changes.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    say("\n".join(lines))
    write_json(rel.work / "server_changes.json", changed_s)
    if surprises:
        raise Stop("files changed that release/config.json does not expect: " + "; ".join(surprises)
                   + ". If they are right, add them to expected_changes.")
    say(f"\nIn the player zip as files: {', '.join(bundled) or 'none'}. By CurseForge file id (unchanged there): {', '.join(ids) or 'none'}.")


def put_manifest(path: Path, manifest: dict) -> None:
    """Replaces manifest.json; the only entry outside overrides/."""
    tmp = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        zout.writestr("manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        for info in zin.infolist():
            if info.filename != "manifest.json":
                zout.writestr(info, zin.read(info), zipfile.ZIP_DEFLATED)
    tmp.replace(path)


def launcher_manifest(rel: Release, versions: dict, title: str, text: str, player: dict[str, bytes], changed: dict[str, str]) -> None:
    pm = rel.base_manifest()
    here = f"https://github.com/{CONFIG['github_repo']}/releases/download/{rel.tag}/"
    launcher = rel.assets / "DingBoxLauncher.exe"
    pm.update(packName=title, packVersion=rel.version, releaseChannel=versions["release_channel"], releaseNotes=text,
              publishedAt=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    # The launcher has no server address of its own. Everyone can read this file.
    pm.pop("servers", None)
    servers = server_addresses()
    if servers:
        pm["servers"] = servers
    say(f"  server addresses for the launcher (public): {', '.join(servers.values()) or 'none, so it shows none'}")
    # This release's own exe, not releases/latest: for a pre-release that is an older exe, which fails the checksum.
    pm["launcher"].update(version=file_version(launcher), sha256=sha_file(launcher), size=launcher.stat().st_size, downloadUrl=here + "DingBoxLauncher.exe")
    if pm["launcher"]["version"] != rel.base_manifest()["launcher"]["version"]:
        pm["launcher"]["releaseNotes"] = f"Launcher v{pm['launcher']['version']}: see the notes of pack {rel.tag}."

    files = {f["path"]: f for f in pm["files"] if not f["path"].startswith("mods/dingaloos_")}
    gone = [f["path"] for f in pm["files"] if f["path"].startswith("mods/dingaloos_")]
    must = set(crc.notice_files()) | {p for p, kind in changed.items() if kind != "removed" and not OWN_JAR.fullmatch(p)} | {p for p in files if p in player}
    must |= {"config/" + p.relative_to(crc.STAMP_DIR).as_posix() for p in crc.STAMP_DIR.rglob("*") if p.is_file()}
    used = {p.name.lower() for p in rel.assets.iterdir()}
    for path in sorted(must):
        data = player[path]
        entry = {"path": path, "sha256": sha(data), "size": len(data)}
        if path in files and files[path]["sha256"].lower() == entry["sha256"]:
            continue  # same file: keeps its old download address
        asset = path.rsplit("/", 1)[1] if "/" in path else path
        if asset.lower() in used:
            asset = path.replace("/", "-")
        if asset.lower() in used or not re.fullmatch(r"[A-Za-z0-9._-]+", asset):
            raise Stop(f"no usable GitHub file name for {path}")
        used.add(asset.lower())
        (rel.assets / asset).write_bytes(data)
        files[path] = {**entry, "url": here + asset}
    for m in MODS:
        jar = rel.jars[m]
        files[f"mods/{jar.name}"] = {"path": f"mods/{jar.name}", "sha256": sha_file(jar), "size": jar.stat().st_size, "url": here + jar.name}
    pm["files"] = list(files.values())
    pm["removeFiles"] = [p for p in dict.fromkeys(pm["removeFiles"] + gone) if p not in files]
    write_json(rel.assets / "pack-manifest.json", pm)


def server_readme(rel: Release, title: str, versions: dict) -> str:
    up, comps = versions["upstream"], versions["components"]
    mods = "\n".join(f"    * {rel.jars[m].name}" for m in SERVER_MODS)
    return f"""{title} - Server Pack v{rel.version}
Base: {up['modpack']} {up['modpack_version']} (Minecraft {up['minecraft_version']}, Forge {up['forge_version']})
Unofficial: not made, endorsed or supported by the TerraFirmaGreg team.

Contents:
- mods/: Dingaloo's mods for the server
{mods}
  (dingaloos_optimizations {comps['dingaloos-optimizations']['version']} is client only and left out.)
- config/, defaultconfigs/, kubejs/: server settings and scripts
- LICENSE, THIRD_PARTY_NOTICES.md, licenses/

Install onto a clean Forge {up['forge_version']} + {up['modpack']} {up['modpack_version']} server.
Updating: stop the server, make a FULL copy of the world, delete every older mods/dingaloos_*.jar, then copy these files in.
Do not install: From The Fog (watching), Presence (presence), Lootr, Chunky.
"""


def verify(rel: Release) -> None:
    """Lists what was staged and proves that the branding and licence files are inside."""
    title = rel.versions()["pack_name"]
    say(f"Release folder: {rel.assets}")
    for p in sorted(rel.assets.iterdir(), key=lambda p: p.name.lower()):
        say(f"  {p.stat().st_size:>12,}  {p.name}")
    stamps = ["config/" + p.relative_to(crc.STAMP_DIR).as_posix() for p in sorted(crc.STAMP_DIR.rglob("*")) if p.is_file()]
    legal, bad = list(crc.notice_files()), 0
    pm = json.loads((rel.assets / "pack-manifest.json").read_text(encoding="utf-8"))
    for what, path, prefix, need in ((f"player zip {rel.player_zip}", rel.assets / rel.player_zip, "overrides/", legal + stamps),
                                     (f"server zip {rel.server_zip}", rel.assets / rel.server_zip, "", legal),
                                     ("pack-manifest.json (launcher)", None, "", legal + stamps)):
        if path:
            with zipfile.ZipFile(path) as z:
                broken, names = z.testzip(), set(z.namelist())
                if broken:
                    raise Stop(f"{path.name} is damaged at {broken}")
        else:
            names = {f["path"] for f in pm["files"]}
        say(f"\n{what}: {len(names)} files")
        for n in need:
            ok = prefix + n in names
            bad += not ok
            say(f"  {'ok     ' if ok else 'MISSING'} {prefix}{n}")
        say("  own mods: " + (", ".join(sorted(n for n in names if "mods/dingaloos_" in n)) or "none as files (CurseForge ids)"))
    with zipfile.ZipFile(rel.assets / rel.player_zip) as z:
        m = json.loads(z.read("manifest.json"))
        stamped = z.read("overrides/config/fancymenu/customization/gui_main_menu.txt").decode("utf-8", "replace")
    say(f"\nplayer manifest: \"{m['name']}\" {m['version']}, {len(m['files'])} CurseForge files; own mods: "
        + ", ".join(f"{c}={f['fileID']}" for c, pid in crc.FIRST_PARTY.items() for f in m["files"] if f["projectID"] == pid))
    if m["name"] != title or "Dingaloo's Mods by DingBox Games" not in stamped:
        bad += 1
        say("  MISSING the new title or the stamp")
    if bad:
        raise Stop(f"{bad} file(s) missing from the staged pack")

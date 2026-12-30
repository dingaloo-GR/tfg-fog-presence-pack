"""Release check and GitHub (pre-release) for unstable; CurseForge only for a version the owner approved for stable. Dry run unless --execute."""

from __future__ import annotations

import http.client
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
import zipfile

from common import CONFIG, MODS, REPO, Outward, Release, Stop, confirm, crc, git, label, local, on_curseforge, say, sha_file, stable_approval, write_json
from stage import curseforge_zip

CF_HOST = "minecraft.curseforge.com"
AGENT = "DingBoxRelease/2.0"


def check(rel: Release, write: bool = True, quiet: bool = False) -> int:
    """The release check; also writes the updater files and checksums when write is on."""
    tags = git(REPO, "tag", "--list", "v*").split()
    if not write:  # later steps run after this release's own tag was made
        tags = [t for t in tags if t != rel.tag]
    cmd = [sys.executable, str(REPO / "versioning" / "check_release_channels.py"), "--release-dir", str(rel.assets),
           "--versions-json", str(rel.versions_json), "--published", *tags]
    if write:
        cmd.append("--stage")
    p = subprocess.run(cmd, text=True, encoding="utf-8", errors="replace", capture_output=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if quiet:
        say("\n".join(x[:300] for x in (p.stdout + p.stderr).splitlines() if "  FAIL  " in x))
    else:
        say(p.stdout + p.stderr)
    return p.returncode


def need_ready(rel: Release, execute: bool) -> None:
    if check(rel, write=False, quiet=True):
        if execute:
            raise Stop("the release check is not READY")
        say("  STOP  a real run would end here: the release check is not READY. The dry run goes on.\n")
    else:
        say("  ok    release check READY\n")


def for_stable(rel: Release) -> None:
    """The gate of both CurseForge steps, also for a look: the owner approved, and these are the files that ran on unstable."""
    say(f"  ok    {stable_approval(rel)}")
    public, sums = rel.published(), rel.assets / crc.SUMS
    if not public or public["tag"] != rel.tag:
        raise Stop(f"{rel.out} is not the folder {rel.tag} was published from (no work/published.json)")
    if not sums.is_file() or sha_file(sums) != public["sums_sha256"]:
        raise Stop(f"{crc.SUMS} changed since {rel.tag} was published; stable must get the same files")
    listed = dict(reversed(line.split("  ", 1)) for line in sums.read_text(encoding="utf-8").splitlines())
    there = {p.name: sha_file(p) for p in rel.assets.iterdir() if p.name != crc.SUMS}
    if there != listed:
        raise Stop(f"files changed since {rel.tag} was published: {', '.join(sorted({k for k, _ in set(there.items()) ^ set(listed.items())})[:6])}")
    say(f"  ok    the {len(there)} files are the ones published as {rel.tag}")


def own_jar(rel: Release, mod: str) -> Path:
    return rel.assets / rel.jars[mod].name


def changed_mods(rel: Release) -> list[str]:
    """Mods whose jar CurseForge does not have yet."""
    return [m for m in MODS if on_curseforge(m, sha_file(own_jar(rel, m))) is None]


def file_ids(rel: Release) -> tuple[dict[str, int], list[str]]:
    """CurseForge file id of each mod, and the mods that have no approved file yet."""
    done, ids, waiting = rel.state().get("mods", {}), {}, []
    for m in MODS:
        digest, slot = sha_file(own_jar(rel, m)), done.get(m, {})
        known = on_curseforge(m, digest)
        if known:
            ids[m] = known
        elif slot.get("approved") and slot["sha256"] == digest:
            ids[m] = slot["file_id"]
        else:
            waiting.append(m)
    return ids, waiting


# --- GitHub ---

def github(rel: Release, args) -> None:
    """Publishes as a pre-release. "Latest" comes later, once the stable server runs the version, and never from here."""
    execute = confirm(args, rel)
    need_ready(rel, execute)
    out, repo = Outward(execute), CONFIG["github_repo"]
    if execute:
        if git(REPO, "rev-parse", "--abbrev-ref", "HEAD") != "main" or git(REPO, "status", "--porcelain", "--untracked-files=no"):
            raise Stop("the pack repository must be on main with nothing uncommitted")
        who = local(["gh", "api", "user", "--jq", ".login"])
        if who != CONFIG["github_account"]:
            raise Stop(f"gh is signed in as {who}, not {CONFIG['github_account']}")
    title = f"{rel.versions()['pack_name']} - {label(rel.version, rel.channel)}"
    assets = sorted((p for p in rel.assets.iterdir()), key=lambda p: p.name.lower())
    say("1. Push main and the tag")
    out.run(["git", "-C", str(REPO), "push", "origin", "main"])
    if not (execute and git(REPO, "tag", "--list", rel.tag)):
        out.run(["git", "-C", str(REPO), "tag", "-a", rel.tag, "-m", title])
    out.run(["git", "-C", str(REPO), "push", "origin", rel.tag])
    say("2. Create the release as a draft (players see nothing yet)")
    out.run(["gh", "release", "create", rel.tag, "--repo", repo, "--verify-tag", "--draft", "--prerelease", "--latest=false", "--title", title,
             "--notes-file", str(rel.assets / f"PATCH_NOTES_{rel.tag}.md"), *map(str, assets)])
    say("3. Compare what GitHub received with the folder")
    seen = out.run(["gh", "release", "view", rel.tag, "--repo", repo, "--json", "assets"], capture=True)
    here = {p.name: p.stat().st_size for p in assets}
    if execute:
        there = {a["name"]: a["size"] for a in json.loads(seen)["assets"]}
        if there != here:
            raise Stop(f"GitHub does not hold the same files: {sorted(set(there.items()) ^ set(here.items()))[:6]}. The release is still a draft")
        say(f"  ok    all {len(here)} files arrived")
    missing = crc.missing_assets(here)
    if missing:
        raise Stop("required files are missing: " + ", ".join(missing))
    say(f"  ok    {crc.UPDATER_ASSET}, {crc.INDEX_ASSET} and the player zip are among the {len(here)} files")
    say("4. Publish it as a PRE-RELEASE (the latest release stays what it is)")
    out.run(["gh", "release", "edit", rel.tag, "--repo", repo, "--draft=false", "--prerelease", "--latest=false"])
    if execute:  # from here on the files are public and may not change any more
        write_json(rel.work / "published.json", {"tag": rel.tag, "sums_sha256": sha_file(rel.assets / crc.SUMS)})
    flags = out.run(["gh", "release", "view", rel.tag, "--repo", repo, "--json", "isDraft,isPrerelease"], capture=True)
    latest = out.run(["gh", "api", f"repos/{repo}/releases/latest", "--jq", ".tag_name"], capture=True)
    if execute:
        problems = crc.prerelease_problems(json.loads(flags), latest, rel.tag)
        if problems:
            raise Stop("; ".join(problems))
    say(f"\nGITHUB {'OK: ' + rel.tag + ' is a pre-release; latest is still ' + latest if execute else 'DRY RUN DONE'}")


# --- CurseForge: stable versions only ---

# HARD PROJECT RULE (2026-12-30): 100% of CurseForge uploads (every Dingaloo mod jar, player pack zip,
# and server pack zip) MUST be marked "beta" — NEVER "release", and NEVER "alpha".
CF_RELEASE_TYPE = "beta"

class CurseForge:
    def __init__(self, execute: bool) -> None:
        self.execute = execute
        self._token = os.environ.get("CF_API_TOKEN", "").strip() if execute else ""
        if execute and not self._token:
            raise Stop("the CurseForge token is not loaded: CF_API_TOKEN is empty. Start this step through release/Upload-CurseForge.ps1, which loads it. Nothing was uploaded")

    def game_versions(self) -> dict[str, int]:
        say(f"  {'RUN   ' if self.execute else 'WOULD '}GET https://{CF_HOST}/api/game/versions")
        if not self.execute:
            return {n: 0 for n in ("1.20.1", "Forge", "Java 17", "Client", "Server")}
        req = urllib.request.Request(f"https://{CF_HOST}/api/game/versions", headers={"X-Api-Token": self._token, "User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=60) as r:
            found = json.loads(r.read().decode("utf-8"))
        kinds = {"1.20.1": 75125, "Forge": 68441}
        out = {}
        for name in ("1.20.1", "Forge", "Java 17", "Client", "Server"):
            hit = [v["id"] for v in found if v.get("name") == name and v.get("gameVersionTypeID") == kinds.get(name, v.get("gameVersionTypeID"))]
            if hit:
                out[name] = hit[0]
        if not {"1.20.1", "Forge"} <= set(out):
            raise Stop("CurseForge did not list 1.20.1 and Forge")
        return out

    def upload(self, project: int, meta: dict, path: Path) -> int:
        release_type = meta.get("releaseType")
        if release_type != CF_RELEASE_TYPE:
            raise Stop(
                f"CurseForge upload blocked: releaseType={release_type!r} is forbidden. "
                f"100% of CurseForge uploads must use releaseType={CF_RELEASE_TYPE!r} (never 'release' or 'alpha')."
            )
        shown = {**meta, "changelog": f"<{len(meta['changelog'])} characters from the patch notes>"}
        say(f"  {'RUN   ' if self.execute else 'WOULD '}POST https://{CF_HOST}/api/projects/{project}/upload-file")
        Outward.log.append(f"POST https://{CF_HOST}/api/projects/{project}/upload-file")
        say(f"          file {path.name} ({path.stat().st_size:,} bytes, sha256 {sha_file(path)[:16]})")
        say(f"          metadata {json.dumps(shown, ensure_ascii=False)}")
        if not self.execute:
            return 0
        edge = "----DingBox" + uuid.uuid4().hex
        head = (f'--{edge}\r\nContent-Disposition: form-data; name="metadata"\r\nContent-Type: application/json\r\n\r\n{json.dumps(meta)}\r\n'
                f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode("utf-8")
        tail = f"\r\n--{edge}--\r\n".encode()
        conn = http.client.HTTPSConnection(CF_HOST, 443, context=ssl.create_default_context(), timeout=900)
        try:
            conn.putrequest("POST", f"/api/projects/{project}/upload-file")
            for k, v in (("X-Api-Token", self._token), ("User-Agent", AGENT), ("Content-Type", f"multipart/form-data; boundary={edge}"),
                         ("Content-Length", str(len(head) + path.stat().st_size + len(tail)))):
                conn.putheader(k, v)
            conn.endheaders()
            conn.send(head)
            with path.open("rb") as f:
                while chunk := f.read(1 << 20):
                    conn.send(chunk)
            conn.send(tail)
            resp = conn.getresponse()
            body = resp.read().decode("utf-8", "replace")
        finally:
            conn.close()
        if resp.status not in (200, 201):
            raise Stop(f"CurseForge answered {resp.status}: {body[:400]}")
        return int(json.loads(body)["id"])


def file_status(project: int, file_id: int) -> int | None:
    """Public page data; 4 = approved. No token is sent."""
    # The list showed the approval of v1.0.20 when the page of the single file did not.
    for tail in ("files?pageIndex=0&pageSize=20", f"files/{file_id}"):
        req = urllib.request.Request(f"https://www.curseforge.com/api/v1/mods/{project}/{tail}",
                                     headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8")).get("data") or {}
        except (urllib.error.URLError, TimeoutError, ValueError):
            continue
        hit = next((f for f in data if f.get("id") == file_id), None) if isinstance(data, list) else data
        if hit and hit.get("status") is not None:
            return hit["status"]
    return None


def send_once(rel: Release, cf: CurseForge, group: str, key: str, project: int, meta: dict, path: Path) -> int:
    """Uploads a file unless this release already did. A cut-off upload is never repeated blindly."""
    state = rel.state()
    slot = state.setdefault(group, {}).get(key)
    digest = sha_file(path)
    if slot and slot["sha256"] == digest and slot.get("file_id"):
        say(f"  ok    {path.name} is already on CurseForge as file {slot['file_id']}")
        return slot["file_id"]
    if slot and not slot.get("file_id"):
        raise Stop(f"an earlier upload of {path.name} was cut off. Look at the project's file list on CurseForge first: if the file is there, "
                   f"write its id into {rel.work / 'curseforge.json'}; if not, delete that entry. Then run this again")
    if slot:
        raise Stop(f"another {path.name} (file {slot['file_id']}) was uploaded for this release. Archive it on CurseForge and raise the version")
    if cf.execute:
        state[group][key] = {"sha256": digest, "file": path.name, "project": project}
        rel.save_state(state)
    try:
        file_id = cf.upload(project, meta, path)
    except Stop:  # CurseForge said no, so there is no file
        if cf.execute:
            del state[group][key]
            rel.save_state(state)
        raise
    except (OSError, http.client.HTTPException) as e:
        raise Stop(f"the upload of {path.name} was cut off ({type(e).__name__}). Look at the project's file list on CurseForge before trying again") from None
    if cf.execute:
        state[group][key]["file_id"] = file_id
        rel.save_state(state)
        say(f"  ok    file id {file_id}")
    return file_id


def notes_of(rel: Release) -> str:
    return (rel.assets / f"PATCH_NOTES_{rel.tag}.md").read_text(encoding="utf-8")


def cf_mods(rel: Release, args) -> None:
    """Uploads the mods whose content changed and waits for CurseForge to approve them."""
    for_stable(rel)
    execute = confirm(args, rel)
    cf, changed = CurseForge(execute), changed_mods(rel)
    say(f"Changed mods: {', '.join(changed) or 'none'}")
    ids = cf.game_versions()
    for m in changed:
        jar = own_jar(rel, m)
        send_once(rel, cf, "mods", m, crc.FIRST_PARTY[m], {
            "changelog": notes_of(rel), "changelogType": "markdown", "displayName": jar.name,
            "gameVersions": list(ids.values()), "releaseType": CF_RELEASE_TYPE}, jar)
    say(f"Wait for approval, at most {args.wait_minutes} minutes")
    deadline = time.time() + args.wait_minutes * 60
    for m in changed:
        project = crc.FIRST_PARTY[m]
        if not execute:
            say(f"  WOULD GET https://www.curseforge.com/api/v1/mods/{project}/files until the new file has status 4 (approved)")
            continue
        while True:
            state = rel.state()
            slot = state["mods"][m]
            status = 4 if slot.get("approved") else file_status(project, slot["file_id"])
            if status == 4:
                slot["approved"] = True
                rel.save_state(state)
                say(f"  ok    {m}: file {slot['file_id']} is approved")
                break
            if status in (5, 6, 7):
                raise Stop(f"CurseForge rejected {m}, file {slot['file_id']} (status {status})")
            if time.time() > deadline:
                raise Stop(f"{m} is not approved yet (status {status}). Nothing is lost: run cf-mods again later, it goes on from here")
            time.sleep(20)
    say(f"\nCF-MODS {'OK. Next: cf-pack' if execute else 'DRY RUN DONE'}")


def cf_pack(rel: Release, args) -> None:
    """Builds the player pack in CurseForge's form and uploads it and, linked to it, the server pack."""
    for_stable(rel)
    execute = confirm(args, rel)
    items = crc.open_compliance_items(crc.CHECKLIST)
    if items is None:
        raise Stop(f"cannot read the open compliance items in {crc.CHECKLIST}")
    say(f"This upload carries {len(items)} open compliance item(s):")
    for item in items:
        say(f"  OPEN  {item}")
    if items and args.accept_open_items != len(items):
        text = f"the owner has to accept these: --accept-open-items {len(items)}"
        if execute:
            raise Stop(text)
        say(f"  STOP  a real run would end here: {text}. The dry run goes on.\n")
    mods, waiting = file_ids(rel)
    if waiting:
        text = f"no approved CurseForge file yet for {', '.join(waiting)}; run cf-mods"
        if execute:
            raise Stop(text)
        say(f"  STOP  a real run would end here: {text}. The dry run goes on with file id 0.\n")
    # An uploaded pack is kept as it is: zipping again would give another file.
    slot, pack = rel.state().get("pack", {}).get("player"), rel.work / "curseforge" / rel.cf_zip
    if not (slot and pack.is_file() and sha_file(pack) == slot["sha256"]):
        pack = curseforge_zip(rel, {**mods, **dict.fromkeys(waiting, 0)})
    with zipfile.ZipFile(pack) as z:
        title = json.loads(z.read("manifest.json"))["name"]
    cf, project = CurseForge(execute), CONFIG["curseforge_pack_project"]
    ids = cf.game_versions()
    shown = label(rel.version, rel.channel)
    common = {"changelog": notes_of(rel), "changelogType": "markdown", "releaseType": CF_RELEASE_TYPE}
    parent = send_once(rel, cf, "pack", "player", project,
                       {**common, "displayName": f"{title} - {shown}", "gameVersions": [ids["1.20.1"], ids["Forge"]]}, pack)
    send_once(rel, cf, "pack", "server", project,
              {**common, "displayName": f"{title} Server - {shown}", "parentFileID": parent or "<id of the player pack>"}, rel.assets / rel.server_zip)
    say(f"\nCF-PACK {'OK (beta). When CurseForge has approved it, the owner confirms that in the review window' if execute else 'DRY RUN DONE'}")

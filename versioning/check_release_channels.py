#!/usr/bin/env python3
"""Checks that one release says and ships the same thing in every channel (6.1 E3).

Point --release-dir at a folder holding everything that will be attached to the GitHub release:

    python versioning/check_release_channels.py --release-dir <folder> --stage
    python versioning/check_release_channels.py --release-dir <folder>

--stage first writes the updater's files (Update-FogPack.cmd, Update-Pack.cmd and
fogpack-index.txt) and SHA256SUMS.txt into that folder. Without it nothing is written.
Works offline. Exit code 0 = ready, 1 = problems, 2 = could not run.

What the files are for:
  <name>-<version>.zip          player pack (CurseForge import, and the updater's fallback)
  <name>-Server-<version>.zip   server pack
  pack-manifest.json, DingBoxLauncher.exe     launcher
  Update-FogPack.cmd, fogpack-index.txt       one-click updater. Copies on players' PCs look for
                                              exactly these names in the LATEST release, and every
                                              release becomes that once stable runs it, so every
                                              release needs them (missing from v1.0.14 to v1.0.17).
  LICENSE, THIRD_PARTY_NOTICES.md, licenses/  must be inside both packs and in pack-manifest.json
  dingaloos_*.jar (all four)    the updater downloads them one by one, also the unchanged ones
A release is made for the UNSTABLE server first (RELEASE_CHANNELS.md): it is a GitHub pre-release and nothing of it is
on CurseForge, so the player pack must carry each mod that CurseForge does not have as a file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

import allocate_version as av

REPO = Path(__file__).resolve().parent.parent
UPDATER = REPO / "updater" / "Update-Pack.cmd"
UPDATER_ASSET = "Update-FogPack.cmd"
UPDATER_ALIAS = "Update-Pack.cmd"  # the name used in the README and in the game's messages
INDEX_ASSET = "fogpack-index.txt"
SUMS = "SHA256SUMS.txt"
CHECKLIST = REPO / "docs" / "RELEASE_CHECKLIST.md"
OPEN_ITEMS_HEADING = "## Open compliance items"
STAMP_DIR = REPO / "versioned-overrides" / "branding-and-compliance" / "config"
# Must match $OurProjects in the updater.
FIRST_PARTY = {
    "dingaloos-npcs": 1878177,
    "dingaloos-gregtech-adjustments": 1878269,
    "dingaloos-technology": 1878224,
    "dingaloos-optimizations": 1878234,
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def notice_files() -> tuple[str, ...]:
    """LICENSE, the notices and every file in licenses/. All of them ship in every channel."""
    texts = sorted(p.relative_to(REPO).as_posix() for p in (REPO / "licenses").rglob("*") if p.is_file())
    if not texts:
        raise ValueError("the licenses folder is empty")
    return ("LICENSE", "THIRD_PARTY_NOTICES.md", *texts)


def missing_assets(names) -> list[str]:
    """What a GitHub release must never lack. Players' updaters read these from the latest release."""
    names = set(names)
    need = [UPDATER_ASSET, INDEX_ASSET, "pack-manifest.json", "DingBoxLauncher.exe", SUMS]
    missing = [n for n in need if n not in names]
    # The updater takes the first zip that is neither the server pack nor a script bundle.
    if not any(n.endswith(".zip") and "server" not in n.lower() and not n.startswith("kubejs-") for n in names):
        missing.append("the player pack zip")
    if not any(n.endswith(".zip") and "server" in n.lower() for n in names):
        missing.append("the server pack zip")
    missing += [f"{c.replace('-', '_')}-*.jar" for c in FIRST_PARTY
                if not any(n.startswith(c.replace("-", "_") + "-") and n.endswith(".jar") for n in names)]
    return missing


def prerelease_problems(flags: dict, latest: str, tag: str) -> list[str]:
    """What is wrong with a release just published for unstable. flags: gh release view --json isDraft,isPrerelease"""
    problems = []
    if flags.get("isDraft"):
        problems.append(f"{tag} is still a draft")
    if not flags.get("isPrerelease"):
        problems.append(f"{tag} is not marked as a pre-release")
    if latest == tag:
        problems.append(f"{tag} is the latest release; players on stable would get a pack their server does not run")
    return problems


def unstable_command_problems(commands: list[str]) -> list[str]:
    """Checks the outward commands of an unstable release against RELEASE_CHANNELS.md."""
    problems, publishing = [], [c for c in commands if re.match(r"gh release (create|edit)\b", c)]
    if not publishing:
        problems.append("no GitHub release is made")
    for c in publishing:
        if not re.search(r"--prerelease(=true)?(\s|$)", c) or not re.search(r"--latest=false(\s|$)", c):
            problems.append("not published as a pre-release that leaves latest alone: " + c[:80])
    for c in commands:
        if "curseforge" in c.lower():
            problems.append("reaches CurseForge: " + c[:80])
        if "minecraft-stable" in c or "pending-update" in c:
            problems.append("reaches the stable server: " + c[:80])
    return problems


def curseforge_files() -> dict[str, dict]:
    """The newest file of each of our mods on CurseForge, from release/config.json."""
    return json.loads((REPO / "release" / "config.json").read_text(encoding="utf-8"))["curseforge_files"]


def own_mod_problem(comp: str, ids: list[int], inside: dict[str, str], jar_sha: str, known: dict) -> str | None:
    """A mod of ours must be in the player pack once, as the released jar: as a file, or by an id that is the same jar."""
    if len(ids) + len(inside) != 1:
        return f"{comp}: must be in the player pack once, found {len(inside)} file(s) and {len(ids)} CurseForge id(s)"
    if inside and set(inside.values()) != {jar_sha}:
        return f"{comp}: the jar in the player pack is not the released one"
    if ids and (ids[0] != known["file_id"] or jar_sha != known["sha256"]):
        return f"{comp}: the player pack names CurseForge file {ids[0]}, which is not the released jar"
    return None


def lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def same_version(a: str, b: str) -> bool:
    """1.0 and 1.0.0 are the same version; 1.1 and 1.10 are not."""
    def parts(v: str) -> tuple[int, ...]:
        nums = [int(n) for n in v.split(".")]
        while nums and nums[-1] == 0:
            nums.pop()
        return tuple(nums)
    try:
        return parts(a) == parts(b)
    except ValueError:
        return a == b


class Report:
    def __init__(self) -> None:
        self.errors = 0

    def section(self, title: str) -> None:
        print(f"\n{title}")

    def check(self, ok: bool, good: str, bad: str | None = None) -> bool:
        if ok:
            print(f"  ok    {good}")
        else:
            self.errors += 1
            print(f"  FAIL  {bad or good}")
        return ok

    def note(self, text: str) -> None:
        print(f"  note  {text}")


class Pack:
    """The player pack zip, hashed once."""

    def __init__(self, path: Path) -> None:
        self.path = path
        with zipfile.ZipFile(path) as z:
            self.manifest = json.loads(z.read("manifest.json").decode("utf-8-sig"))
            self.files: dict[str, str] = {}
            self.stamp: dict[str, bytes] = {}
            for info in z.infolist():
                name = info.filename.replace("\\", "/")
                if info.is_dir() or not name.startswith("overrides/"):
                    continue
                data = z.read(info)
                rel = name[len("overrides/"):]
                self.files[rel] = sha(data)
                if rel.startswith("config/fancymenu/"):
                    self.stamp[rel] = data
        self.cf = [(int(f["projectID"]), int(f["fileID"])) for f in self.manifest.get("files", [])]


def is_player_pack(path: Path) -> bool:
    try:
        with zipfile.ZipFile(path) as z:
            return "manifest.json" in z.namelist()
    except zipfile.BadZipFile:
        return False


def own_jars(folder: Path, components: dict) -> dict[str, list[Path]]:
    return {c: sorted(folder.glob(components[c]["artifact_prefix"] + "-*.jar")) for c in FIRST_PARTY}


def index_files(pack: Pack, jars: dict[str, list[Path]]) -> dict[str, str]:
    files = dict(pack.files)
    for found in jars.values():
        for jar in found:
            files["mods/" + jar.name] = sha_file(jar)
    return files


def read_index(path: Path) -> dict:
    out: dict = {"version": "", "cf": [], "files": {}}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if m := re.fullmatch(r"file ([0-9a-f]{64}) (.+)", line):
            out["files"][m[2]] = m[1]
        elif m := re.fullmatch(r"cf (\d+):(\d+)", line):
            out["cf"].append((int(m[1]), int(m[2])))
        elif m := re.fullmatch(r"version (.+)", line):
            out["version"] = m[1]
    return out


def stage(folder: Path, pack: Pack, jars: dict[str, list[Path]]) -> None:
    script = lf(UPDATER.read_bytes()).replace(b"\n", b"\r\n")
    for name in (UPDATER_ASSET, UPDATER_ALIAS):
        (folder / name).write_bytes(script)
    lines = [
        f"# {pack.manifest['name']} pack index: CurseForge mods (project:file) and SHA-256 of each file in overrides/",
        f"version {pack.manifest['version']}",
    ]
    lines += [f"cf {p}:{f}" for p, f in pack.cf]
    lines += [f"file {h} {rel}" for rel, h in sorted(index_files(pack, jars).items())]
    (folder / INDEX_ASSET).write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8"))
    assets = sorted(p for p in folder.iterdir() if p.is_file() and p.name != SUMS)
    (folder / SUMS).write_text("".join(f"{sha_file(p)}  {p.name}\n" for p in assets), encoding="utf-8", newline="\n")
    print(f"Staged {UPDATER_ASSET}, {UPDATER_ALIAS}, {INDEX_ASSET} and {SUMS} in {folder}")


def open_compliance_items(path: Path) -> list[str] | None:
    """Unticked lines under the checklist's open-items heading; None if the list cannot be found."""
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    items, inside, found = [], False, False
    for line in lines:
        if line.startswith("## "):
            inside = line.strip() == OPEN_ITEMS_HEADING
            found = found or inside
        elif inside and (m := re.match(r"\s*[-*] \[ \] +(.+)", line)):
            items.append(m[1].strip())
    return items if found else None


def warn_open_compliance_items(path: Path = CHECKLIST) -> None:
    """A reminder on every release. It never counts as an error."""
    items = open_compliance_items(path)
    if items is None:
        print(f"\nWARNING: could not read the open compliance items in {path}")
    elif items:
        print(f"\nWARNING: {len(items)} open compliance item(s), see {path.name} (does not block the release)")
        for item in items:
            text = f"  warn  {item}"
            encoding = sys.stdout.encoding or "utf-8"
            print(text.encode(encoding, "replace").decode(encoding))


def compare(r: Report, what: str, left: dict, right: dict, left_name: str, right_name: str) -> None:
    diff = sorted(str(k) for k in left.keys() | right.keys() if left.get(k) != right.get(k))
    shown = ", ".join(diff[:5]) + (f" and {len(diff) - 5} more" if len(diff) > 5 else "")
    r.check(not diff, f"{what}: {len(left)} the same in {left_name} and {right_name}",
            f"{what}: {len(diff)} differ between {left_name} and {right_name}: {shown}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Release channel parity and version uniqueness check")
    ap.add_argument("--release-dir", type=Path, required=True, help="folder with every file to attach to the release")
    ap.add_argument("--versions-json", type=Path, default=REPO / "versioning" / "versions.json")
    ap.add_argument("--published", nargs="*", default=[], metavar="TAG", help="release tags that already exist, e.g. v1.0.17")
    ap.add_argument("--stage", action="store_true", help="write the updater files and checksums first")
    args = ap.parse_args()

    folder = args.release_dir
    if not folder.is_dir():
        print(f"Not a folder: {folder}", file=sys.stderr)
        return 2
    data = av.load_manifest(args.versions_json)
    comps, r = data["components"], Report()
    version, title = comps["modpack"]["version"], data["pack_name"]
    print(f"Release check: {title} {version}\nFolder: {folder}")

    zips = sorted(folder.glob("*.zip"), key=lambda p: p.name.lower())
    players = [z for z in zips if is_player_pack(z)]
    servers = [z for z in zips if "server" in z.name.lower()]
    jars = own_jars(folder, comps)
    pack = Pack(players[0]) if len(players) == 1 else None
    if args.stage:
        if pack is None:
            print("--stage needs exactly one player pack zip (a zip with manifest.json) in the folder.", file=sys.stderr)
            return 2
        stage(folder, pack, jars)

    r.section("Versions")
    problems = av.validate_all(args.versions_json, REPO)
    r.check(not problems, "versions.json is consistent and no version is used twice", "versions.json: " + "; ".join(problems))
    tag = "v" + version
    r.check(tag not in args.published, f"{tag} is not in the list of published tags" if args.published else "no published tags given to compare with",
            f"{tag} is already published; allocate a new version")
    seen: dict[tuple[str, str], str] = {}
    for h in data["history"]:
        if h["component"] == "modpack":
            continue
        first = seen.setdefault((h["component"], h["content_sha256"]), h["version"])
        if first != h["version"]:
            r.note(f"history: {h['component']} {first} and {h['version']} are the same file")

    r.section("Files to attach")
    missing = missing_assets(p.name for p in folder.iterdir() if p.is_file())
    r.check(not missing, f"nothing required is missing ({UPDATER_ASSET}, {INDEX_ASSET}, player pack, server pack, launcher, mods, checksums)",
            "missing, do not publish without: " + ", ".join(missing))
    r.check(len(players) == 1, f"player pack: {players[0].name if players else ''}", f"need exactly one player pack zip, found {len(players)}")
    r.check(len(servers) == 1, f"server pack: {servers[0].name if servers else ''}", f"need exactly one server pack zip, found {len(servers)}")
    for z in players[:1] + servers[:1]:
        r.check(re.search(rf"(?<![\d.]){re.escape(version)}(?![\d.]*\d)", z.stem) is not None, f"{z.name} carries {version}", f"{z.name} does not carry version {version}")
    if zips and players:
        r.check(zips[0] in players, "the player pack sorts first among the zips (older updaters take the first one)",
                f"{zips[0].name} sorts before the player pack; older updaters would download it")
    if (folder / UPDATER_ASSET).is_file():
        raw = (folder / UPDATER_ASSET).read_bytes()
        r.check(lf(raw) == lf(UPDATER.read_bytes()), f"{UPDATER_ASSET} is the current updater", f"{UPDATER_ASSET} is not the updater in this repository")
        r.check(raw.count(b"\n") == raw.count(b"\r\n"), f"{UPDATER_ASSET} has Windows line endings")

    r.section("Dingaloo's mods")
    jar_sha: dict[str, str] = {}
    for comp, found in jars.items():
        want = comps[comp]
        if not r.check(len(found) == 1, f"{comp}: {found[0].name if found else ''}", f"{comp}: need exactly one jar, found {len(found)}"):
            continue
        jar_sha["mods/" + found[0].name] = digest = sha_file(found[0])
        r.check(digest == want["content_sha256"], f"{comp}: matches versions.json", f"{comp}: {found[0].name} is not the file recorded in versions.json")
        named = found[0].stem[len(want["artifact_prefix"]) + 1:]
        r.check(same_version(named, want["version"]), f"{comp}: version {want['version']}", f"{comp}: file says {named}, versions.json says {want['version']}")

    if pack:
        r.section("Player pack")
        r.check(pack.manifest["name"] == title, f"name: {title}", f"name is \"{pack.manifest['name']}\", should be \"{title}\"")
        r.check(pack.manifest["version"] == version, f"version {version}", f"version is {pack.manifest['version']}, should be {version}")
        for comp, prefix in ((c, comps[c]["artifact_prefix"]) for c in FIRST_PARTY):
            ids = [f for p, f in pack.cf if p == FIRST_PARTY[comp]]
            inside = {p: h for p, h in pack.files.items() if p.startswith(f"mods/{prefix}-")}
            digest = next((h for p, h in jar_sha.items() if p.startswith(f"mods/{prefix}-")), "")
            problem = own_mod_problem(comp, ids, inside, digest, curseforge_files()[comp])
            r.check(problem is None, f"{comp}: " + ("carried as a file" if inside else "unchanged on CurseForge, named by id"), problem)
        for name in notice_files():
            source = lf((REPO / name).read_bytes())
            with zipfile.ZipFile(pack.path) as z:
                ok = f"overrides/{name}" in z.namelist() and lf(z.read(f"overrides/{name}")) == source
            r.check(ok, f"{name} is included and current", f"{name} is missing or out of date")
        for path in sorted(p for p in STAMP_DIR.rglob("*") if p.is_file()):
            rel = "config/" + path.relative_to(STAMP_DIR).as_posix()
            r.check(lf(pack.stamp.get(rel, b"")) == lf(path.read_bytes()), rel, f"{rel} is missing or out of date (stamp)")
    if len(servers) == 1:
        with zipfile.ZipFile(servers[0]) as z:
            names = set(z.namelist())
            inside = {n: sha(z.read(n)) for n in names if re.fullmatch(r"mods/dingaloos_[^/]+\.jar", n)}
            backups = z.read("config/ftbbackups2.json").decode("utf-8", "replace") if "config/ftbbackups2.json" in names else ""
        r.check(re.search(r'^\s*"enabled"\s*:\s*false\b', backups, re.M) is not None, "FTB Backups is off in the server pack",
                "the server pack must ship config/ftbbackups2.json with \"enabled\": false; the nightly window makes the only backup")
        missing = [n for n in notice_files() if n not in names]
        r.check(not missing, "server pack includes the licence files", "server pack lacks " + ", ".join(missing))
        optional = comps["dingaloos-optimizations"]["artifact_prefix"]  # client only
        compare(r, "Dingaloo's mods", inside, {p: h for p, h in jar_sha.items() if optional not in p}, "the server pack", "the release")

    if pack and (folder / INDEX_ASSET).is_file():
        r.section("Updater index")
        index = read_index(folder / INDEX_ASSET)
        r.check(index["version"] == version, f"version {version}", f"version is {index['version']}, should be {version}")
        compare(r, "files", index["files"], index_files(pack, jars), INDEX_ASSET, "the player pack")
        compare(r, "CurseForge mods", dict(index["cf"]), dict(pack.cf), INDEX_ASSET, "the player pack")

    if (folder / "pack-manifest.json").is_file():
        r.section("Launcher")
        pm = json.loads((folder / "pack-manifest.json").read_text(encoding="utf-8-sig"))
        r.check(pm.get("packName") == title, f"name: {title}", f"name is \"{pm.get('packName')}\", should be \"{title}\"")
        r.check(pm.get("packVersion") == version, f"version {version}", f"version is {pm.get('packVersion')}, should be {version}")
        channel = data["release_channel"]
        r.check(pm.get("releaseChannel") == channel, f"release channel: {channel}", f"release channel is {pm.get('releaseChannel')}, should be {channel}")
        listed = {f["path"]: f["sha256"].lower() for f in pm.get("files", [])}
        ours = {p: h for p, h in listed.items() if PurePosixPath(p).name.startswith("dingaloos_") and p.startswith("mods/")}
        compare(r, "Dingaloo's mods", ours, jar_sha, "pack-manifest.json", "the release")
        if pack:
            shared = {p: h for p, h in listed.items() if p in pack.files}
            compare(r, "files", shared, {p: pack.files[p] for p in shared}, "pack-manifest.json", "the player pack")
            only = sorted(p for p in listed if p not in pack.files and p not in ours)
            r.check(not only, "no file ships through the launcher only", "only in pack-manifest.json: " + ", ".join(only[:5]))
            theirs = {(int(f.get("projectID", f.get("projectId", 0))), int(f.get("fileID", f.get("fileId", 0)))) for f in pm.get("curseForgeFiles", [])}
            own = set(FIRST_PARTY.values())
            compare(r, "CurseForge mods", {p: f for p, f in theirs if p not in own}, {p: f for p, f in pack.cf if p not in own}, "pack-manifest.json", "the player pack")
        need = list(notice_files()) + ["config/" + p.relative_to(STAMP_DIR).as_posix() for p in STAMP_DIR.rglob("*") if p.is_file()]
        missing = sorted(n for n in need if n not in listed)
        r.check(not missing, "licence and stamp files are delivered", "pack-manifest.json lacks " + ", ".join(missing))
        here = f"/releases/download/{tag}/"
        urls = [f["url"] for f in pm.get("files", []) + pm.get("overrideBundles", [])]
        gone = sorted({u.rsplit("/", 1)[1] for u in urls if here in u and not (folder / u.rsplit("/", 1)[1]).is_file()})
        r.check(not gone, "every download from this release is in the folder", "not in the folder: " + ", ".join(gone[:5]))
        launcher, exe = pm.get("launcher") or {}, folder / "DingBoxLauncher.exe"
        want = comps["modpack"]
        r.check(launcher.get("version") == want.get("launcher_version"), f"launcher {launcher.get('version')}",
                f"launcher is {launcher.get('version')} in pack-manifest.json, {want.get('launcher_version')} in versions.json")
        r.check(here in str(launcher.get("downloadUrl")), "the launcher downloads its update from this release",
                f"launcher.downloadUrl is {launcher.get('downloadUrl')}; a pre-release needs its own address, the latest release has another exe")
        if exe.is_file():
            digest = sha_file(exe)
            r.check(digest == str(launcher.get("sha256", "")).lower(), "DingBoxLauncher.exe matches pack-manifest.json", "DingBoxLauncher.exe is not the file recorded in pack-manifest.json")
            r.check(digest == want.get("launcher_sha256"), "DingBoxLauncher.exe matches versions.json", "DingBoxLauncher.exe is not the file recorded in versions.json")

    if (folder / SUMS).is_file():
        r.section("Checksums")
        sums = {}
        for line in (folder / SUMS).read_text(encoding="utf-8-sig").splitlines():
            if m := re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)", line.strip()):
                sums[m[2]] = m[1].lower()
        actual = {p.name: sha_file(p) for p in folder.iterdir() if p.is_file() and p.name != SUMS}
        compare(r, "checksums", {n: sums.get(n, "") for n in actual}, actual, SUMS, "the folder")

    warn_open_compliance_items()
    print("\nPublish it as a GitHub PRE-RELEASE. It becomes latest, and goes to CurseForge, only through stable (RELEASE_CHANNELS.md).")
    print(f"\n{'READY' if not r.errors else f'NOT READY: {r.errors} problem(s)'}")
    return 1 if r.errors else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (av.VersioningError, OSError, KeyError, ValueError) as exc:
        print(f"Could not run the check: {exc!r}", file=sys.stderr)
        sys.exit(2)

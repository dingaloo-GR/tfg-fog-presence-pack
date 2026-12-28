"""Shared pieces of the release chain: settings, paths, output, and the one place that runs outward commands."""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import zipfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORKSPACE = REPO.parent.parent
sys.path.insert(0, str(REPO / "versioning"))
import allocate_version as av  # noqa: E402
import check_release_channels as crc  # noqa: E402

CONFIG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
MODS = tuple(crc.FIRST_PARTY)  # component names
CHANNELS = WORKSPACE / "vps-ops" / "channels"  # the server-setup tools; only ever read from here
SERVER_MODS = MODS  # since 1.1.1 dingaloos-optimizations too: it makes the server's ticks shorter. Players may still leave it out


class Stop(Exception):
    """A stop condition. The chain ends here with exit code 1."""


def say(text: str = "") -> None:
    enc = sys.stdout.encoding or "utf-8"
    print(text.encode(enc, "replace").decode(enc), flush=True)


def label(version: str, channel: str) -> str:
    """"Alpha 1.1.1", for text people read. Versions in files, tags and names stay bare."""
    stage = {"alpha": "Alpha", "pre-alpha": "Pre-Alpha", "development": "Development"}.get(channel)
    return f"{stage} {version}" if stage else version


def sha_file(path: Path) -> str:
    return crc.sha_file(path)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def server_addresses() -> dict[str, str]:
    """{"unstable": "host:port", "stable": ...} for the launcher, from vps-ops/channels/channels.json.

    "public_host" of a server is its DNS name. "public_ip" is used only when there is no name, and is then public in
    pack-manifest.json. A server with neither is left out: the launcher then shows no address for it.
    """
    path = CHANNELS / "channels.json"
    servers = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    found = {}
    for name in ("unstable", "stable"):
        server = servers.get(name) or {}
        host = str(server.get("public_host") or server.get("public_ip") or "").strip()
        if not host:
            continue
        if not re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9.-]{0,251}[A-Za-z0-9])?", host):
            raise Stop(f"the public address of the {name} server in channels.json is no host name")
        found[name] = f"{host}:{int(server['game_port'])}"
    return found


def show_command(args: list[str]) -> str:
    return " ".join(a if re.fullmatch(r"[\w@%+=:,./\\-]+", a) else '"' + a.replace('"', '\\"') + '"' for a in args)


def local(args: list[str], cwd: Path | None = None) -> str:
    """A read-only command on this PC."""
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise Stop(f"{show_command(args)} failed: {(p.stderr or p.stdout).strip()[:500]}")
    return p.stdout.strip()


def git(repo: Path, *args: str) -> str:
    return local(["git", "-C", str(repo), *args])


class Outward:
    """Commands that reach GitHub or the live server. Only printed, unless execute is on."""

    log: list[str] = []  # every command shown or run; the rehearsal checks them against the channel rules

    def __init__(self, execute: bool) -> None:
        self.execute = execute

    def run(self, args: list[str], capture: bool = False, check: bool = True) -> str:
        Outward.log.append(show_command(args))
        say(("  RUN   " if self.execute else "  WOULD ") + show_command(args))
        if not self.execute:
            return ""
        p = subprocess.run(args, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE if capture else None)
        if check and p.returncode:
            raise Stop(f"command failed with exit code {p.returncode}")
        return (p.stdout or "").strip()


class Release:
    """One release: version, input files and the two folders work/ and assets/ below --out."""

    FIELDS = ("version", "notes", "launcher_exe", "launcher_version", "versions_json", "base_dir", "rehearsal", "channel", "jars", "repos")

    def __init__(self, args) -> None:
        self.out = Path(args.out).resolve() if args.out else None
        if self.out is None:
            self.out = HERE / "out" / f"v{args.version or CONFIG['release']['version']}"
        self.work, self.assets = self.out / "work", self.out / "assets"
        saved_at = self.work / "params.json"
        saved = json.loads(saved_at.read_text(encoding="utf-8")) if saved_at.is_file() else {}

        def pick(name, default=None):
            given = getattr(args, name, None)
            return given if given else saved.get(name, default)

        self.version = pick("version", CONFIG["release"]["version"])
        self.channel = pick("channel", CONFIG["release"]["channel"])
        if saved and saved["version"] != self.version:
            raise Stop(f"{self.out} belongs to version {saved['version']}, not {self.version}")
        av.SemanticTupleVersion.parse(self.version)
        self.rehearsal = bool(pick("rehearsal", False))
        self.repos = {m: WORKSPACE / m for m in MODS}
        self.repos.update({k: Path(v) for k, v in {**saved.get("repos", {}), **pairs(getattr(args, "repo", None))}.items()})
        self.jars = {k: Path(v) for k, v in {**saved.get("jars", {}), **pairs(getattr(args, "jar", None))}.items()}
        for m in set(self.repos) | set(self.jars):
            if m not in MODS:
                raise Stop(f"unknown mod {m}; use one of {', '.join(MODS)}")
        self.launcher_exe = Path(pick("launcher_exe") or WORKSPACE / "launcher" / "dist" / "DingBoxLauncher.exe")
        self.launcher_version = pick("launcher_version")
        self.notes = Path(pick("notes")).resolve() if pick("notes") else None
        self.versions_json = Path(pick("versions_json") or REPO / "versioning" / "versions.json").resolve()
        self.base_dir = Path(pick("base_dir") or CONFIG["base"]["dir"])
        self.tag = f"v{self.version}"
        self.player_zip = f"Dingaloos-Civilization-{self.version}.zip"  # GitHub; carries the changed mods itself
        self.cf_zip = f"Dingaloos-Civilization-{self.version}-CF.zip"  # CurseForge; built by cf-pack, names every mod by file id
        self.server_zip = f"Dingaloos-Civilization-Server-{self.version}.zip"
        for m in MODS:
            if m not in self.jars:
                prefix, ver = m.replace("-", "_"), gradle_version(self.repos[m])
                self.jars[m] = self.repos[m] / "build" / "libs" / f"{prefix}-{ver}.jar"

    def save(self) -> None:
        self.work.mkdir(parents=True, exist_ok=True)
        self.assets.mkdir(parents=True, exist_ok=True)
        data = {n: getattr(self, n) for n in self.FIELDS if n not in ("jars", "repos")}
        data = {k: str(v) if isinstance(v, Path) else v for k, v in data.items() if v is not None}
        data["jars"] = {k: str(v) for k, v in self.jars.items()}
        data["repos"] = {k: str(v) for k, v in self.repos.items()}
        write_json(self.work / "params.json", data)

    def versions(self) -> dict:
        return av.load_manifest(self.versions_json)

    def base_manifest(self) -> dict:
        return json.loads((self.base_dir / "pack-manifest.json").read_text(encoding="utf-8-sig"))

    def base_jars(self) -> dict[str, dict]:
        """component -> entry of the previous pack-manifest.json"""
        out = {}
        for entry in self.base_manifest()["files"]:
            for m in MODS:
                if entry["path"].startswith(f"mods/{m.replace('-', '_')}-"):
                    out[m] = entry
        return out

    def published(self) -> dict | None:
        """What step github put on GitHub: the tag and the SHA-256 of its checksum list."""
        path = self.work / "published.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def state(self) -> dict:
        path = self.work / "curseforge.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}

    def save_state(self, state: dict) -> None:
        write_json(self.work / "curseforge.json", state)


def pairs(items: list[str] | None) -> dict[str, str]:
    out = {}
    for item in items or []:
        name, sep, value = item.partition("=")
        if not sep:
            raise Stop(f"expected NAME=PATH, got {item}")
        out[name] = str(Path(value).resolve())
    return out


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def gradle_version(repo: Path) -> str:
    path = repo / "gradle.properties"
    m = re.search(r"^mod_version\s*=\s*(\S+)", path.read_text(encoding="utf-8"), re.M) if path.is_file() else None
    if not m:
        raise Stop(f"no mod_version in {path}")
    return m[1]


def jar_version(jar: Path) -> str:
    with zipfile.ZipFile(jar) as z:
        toml = tomllib.loads(z.read("META-INF/mods.toml").decode("utf-8"))
        version = str(toml["mods"][0]["version"])
        if version == "${file.jarVersion}":
            m = re.search(r"Implementation-Version: *(\S+)", z.read("META-INF/MANIFEST.MF").decode("utf-8"))
            version = m[1] if m else version
        return version


def file_version(exe: Path) -> str:
    """1.1.11 for an exe with file version 1.1.11.0"""
    out = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Item -LiteralPath $env:DB_EXE).VersionInfo.FileVersion"],
                         env={**os.environ, "DB_EXE": str(exe)}, capture_output=True, text=True).stdout.strip()
    return re.sub(r"\.0$", "", out) if out.count(".") == 3 else out


def on_curseforge(mod: str, digest: str) -> int | None:
    """File id if CurseForge already has exactly this jar."""
    known = CONFIG["curseforge_files"][mod]
    return known["file_id"] if known["sha256"] == digest else None


def has_r10_exception(version: str) -> bool:
    """True only when vps-ops/channels/state/exceptions.md has a recorded R10 exception naming this exact version."""
    path = CHANNELS / "state" / "exceptions.md"
    if not path.is_file():
        return False
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return False
    return re.search(rf"(?m)^-\s*\*\*Named version:\*\*\s*`{re.escape(version)}`\s*$", text) is not None


def stable_approval(rel: Release) -> str:
    """Reads the owner's Approve from the record of the review window; a Stop if there is none. Never writes it."""
    why = f"v{rel.version} is not approved for stable, and CurseForge gets approved versions only (RELEASE_CHANNELS.md R7)"
    if rel.rehearsal:
        raise Stop(why + ": a rehearsal never has an approval")
    try:
        state = json.loads((CHANNELS / "state" / "state.json").read_text(encoding="utf-8"))
        entry = state["versions"].get(rel.version) or {}
        soak = json.loads((CHANNELS / "channels.json").read_text(encoding="utf-8"))["soak_hours"]
        decision, hours, at = entry.get("decision"), float(entry.get("hours") or 0), entry.get("decided_at")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise Stop(f"{why}: the approval record cannot be read ({type(e).__name__})") from None
    if decision != "approved" or not at:
        raise Stop(f"{why}: the record says {decision or 'nothing'}. Only the owner approves, in the review window")
    if hours < soak:
        if entry.get("r10_exception") is True and has_r10_exception(rel.version):
            return f"v{rel.version} was approved by the owner for stable on {datetime.fromtimestamp(at):%Y-%m-%d %H:%M} (R10 exception; {hours:.1f} h on unstable)"
        raise Stop(f"{why}: the record says {hours:.1f} h on unstable, {soak} h are needed")
    return f"v{rel.version} was approved by the owner for stable on {datetime.fromtimestamp(at):%Y-%m-%d %H:%M}, after {hours:.1f} h on unstable"


def confirm(args, rel: Release) -> bool:
    """True if the step may really act. Dry run is the default."""
    if not args.execute:
        say("DRY RUN: nothing leaves this PC. Add --execute --confirm <version> for the real thing.")
        return False
    if rel.rehearsal:
        raise Stop("this is a rehearsal folder; it can never be published")
    if args.confirm != rel.version:
        raise Stop(f"--execute needs --confirm {rel.version}")
    return True


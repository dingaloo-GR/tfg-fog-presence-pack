#!/usr/bin/env python3
"""
VER-01 Serialized Monotonic Version Allocator & Validator.

Canonical source of truth: modpack/repo/versioning/versions.json

Guarantees:
  - Integer-tuple version comparison (1.10 > 1.2 > 1.1; never decimal/float or lexicographic).
  - Serialized allocation via an exclusive OS file lock + atomic temp-file replacement.
  - No duplicate version reuse across distinct artifacts or branch collisions.
  - No recursive version-bump pushes (guards on [version-bump] marker and metadata-only diffs).
  - Independent component bumps (unaffected mods are not bumped unnecessarily) with pack rollup
    and strict client/server bundle alignment.
  - Removed-mod guard ensuring Fog (`watching`, CF 852533) and Presence (`presence`, CF 1517861)
    never reappear in manifest.template.json or versioned-overrides.
"""

from __future__ import annotations

import argparse
import contextlib
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any, Iterator

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_VERSIONS_FILE = SCRIPT_DIR / "versions.json"
DEFAULT_REPO_ROOT = SCRIPT_DIR.parent

REQUIRED_REPOS = (
    "dingaloos-npcs",
    "dingaloos-technology",
    "dingaloos-optimizations",
    "dingaloos-gregtech-adjustments",
    "modpack",
)

PACK_RELEVANT_PREFIXES = (
    "manifest.template.json",
    "versioned-overrides/",
    "updater/",
    "config/",
    "kubejs/",
    "defaultconfigs/",
    "mods/",
)

BUMP_MARKER = "[version-bump]"
_VERSION_RE = re.compile(
    r"^v?(?P<core>\d+(?:\.\d+)+)(?:-(?P<pre>[0-9A-Za-z.-]+))?(?:\+(?P<build>[0-9A-Za-z.-]+))?$"
)


class VersioningError(Exception):
    """Raised when a versioning invariant, lock, or policy check fails."""


@dataclass(frozen=True)
class SemanticTupleVersion:
    """Integer-tuple version with optional SemVer prerelease and build metadata."""

    segments: tuple[int, ...]
    prerelease: str = ""
    build_metadata: str = ""

    @classmethod
    def parse(cls, raw: str) -> "SemanticTupleVersion":
        if not isinstance(raw, str) or not raw.strip():
            raise VersioningError(f"Version string must be non-empty, got: {raw!r}")
        text = raw.strip()
        m = _VERSION_RE.match(text)
        if not m:
            raise VersioningError(
                f"Invalid integer-tuple version {raw!r}; expected forms like '1.0', '1.10', '1.2.3-pre.1'"
            )
        core_parts = m.group("core").split(".")
        segments: list[int] = []
        for part in core_parts:
            if len(part) > 1 and part.startswith("0"):
                raise VersioningError(
                    f"Ambiguous leading zero in segment {part!r} of version {raw!r}"
                )
            segments.append(int(part))
        pre = m.group("pre") or ""
        build = m.group("build") or ""
        return cls(tuple(segments), pre, build)

    def _compare_key(self, other: "SemanticTupleVersion") -> tuple[int, int]:
        max_len = max(len(self.segments), len(other.segments))
        for idx in range(max_len):
            a = self.segments[idx] if idx < len(self.segments) else 0
            b = other.segments[idx] if idx < len(other.segments) else 0
            if a != b:
                return (-1, 1) if a < b else (1, -1)

        if self.prerelease == other.prerelease:
            return (0, 0)
        if not self.prerelease:
            return (1, -1)
        if not other.prerelease:
            return (-1, 1)

        a_ids = self.prerelease.split(".")
        b_ids = other.prerelease.split(".")
        for idx in range(min(len(a_ids), len(b_ids))):
            ai, bi = a_ids[idx], b_ids[idx]
            if ai == bi:
                continue
            a_num = ai.isdigit()
            b_num = bi.isdigit()
            if a_num and b_num:
                diff = int(ai) - int(bi)
                return (-1, 1) if diff < 0 else (1, -1)
            if a_num != b_num:
                return (-1, 1) if a_num else (1, -1)
            return (-1, 1) if ai < bi else (1, -1)

        if len(a_ids) != len(b_ids):
            return (-1, 1) if len(a_ids) < len(b_ids) else (1, -1)
        return (0, 0)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, SemanticTupleVersion):
            return NotImplemented
        return self._compare_key(other)[0] < 0

    def __le__(self, other: object) -> bool:
        if not isinstance(other, SemanticTupleVersion):
            return NotImplemented
        return self._compare_key(other)[0] <= 0

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, SemanticTupleVersion):
            return NotImplemented
        return self._compare_key(other)[0] > 0

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, SemanticTupleVersion):
            return NotImplemented
        return self._compare_key(other)[0] >= 0

    def precedence_equals(self, other: "SemanticTupleVersion") -> bool:
        return self._compare_key(other)[0] == 0

    def bump(self, part: str = "minor", prerelease: str = "") -> "SemanticTupleVersion":
        segs = list(self.segments)
        if part == "major":
            new_segs = (segs[0] + 1, 0) if len(segs) == 2 else (segs[0] + 1, 0, 0)
        elif part == "minor":
            new_segs = (segs[0], segs[1] + 1) if len(segs) == 2 else (segs[0], segs[1] + 1, 0)
        elif part == "patch":
            while len(segs) < 3:
                segs.append(0)
            new_segs = (segs[0], segs[1], segs[2] + 1)
        else:
            raise VersioningError(f"Unsupported bump part {part!r}; expected major|minor|patch")
        return SemanticTupleVersion(new_segs, prerelease=prerelease)

    def canonical(self) -> str:
        core = ".".join(str(s) for s in self.segments)
        if self.prerelease:
            core = f"{core}-{self.prerelease}"
        if self.build_metadata:
            core = f"{core}+{self.build_metadata}"
        return core

    def __str__(self) -> str:
        return self.canonical()


@contextlib.contextmanager
def file_lock(lock_path: Path) -> Iterator[None]:
    """Cross-platform exclusive advisory file lock for serialized monotonic allocation."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a+b") as handle:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            handle.write(b"0")
            handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def load_manifest(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise VersioningError(f"Versions manifest not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def save_manifest_atomic(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".versions.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def should_skip_recursive_bump(commit_message: str, changed_paths: list[str] | None = None) -> tuple[bool, str]:
    """Prevents recursive version pushes triggered by bump commits themselves."""
    if os.environ.get("SKIP_VERSION_BUMP", "").strip() in ("1", "true", "TRUE", "yes"):
        return True, "SKIP_VERSION_BUMP environment variable is set"
    if BUMP_MARKER in (commit_message or ""):
        return True, f"Commit message contains recursive-push guard marker {BUMP_MARKER}"
    if changed_paths is not None and len(changed_paths) > 0:
        normalized = [p.replace("\\", "/").lstrip("./") for p in changed_paths]
        if all(p == "versioning/versions.json" or p.endswith("/versions.json") for p in normalized):
            return True, "Diff touches only versioning/versions.json (metadata-only bump commit)"
    return False, ""


def is_pack_content_affected(changed_paths: list[str]) -> bool:
    """Returns True when changed paths affect shipped modpack manifest/config/scripts/recipes."""
    for raw in changed_paths:
        norm = raw.replace("\\", "/").lstrip("./")
        if norm.startswith("versioning/"):
            continue
        if any(norm == p or norm.startswith(p) for p in PACK_RELEVANT_PREFIXES):
            return True
    return False


def validate_alignment(data: dict[str, Any]) -> list[str]:
    """Checks client/server version alignment and controlled-repo completeness."""
    errors: list[str] = []
    components = data.get("components", {})

    for repo in REQUIRED_REPOS:
        if repo not in components:
            errors.append(f"Missing required controlled repo entry: {repo}")

    modpack = components.get("modpack")
    if modpack:
        pv = modpack.get("version", "")
        cv = modpack.get("client_bundle_version", "")
        sv = modpack.get("server_bundle_version", "")
        try:
            p_ver = SemanticTupleVersion.parse(pv)
            c_ver = SemanticTupleVersion.parse(cv)
            s_ver = SemanticTupleVersion.parse(sv)
            if not (p_ver.precedence_equals(c_ver) and p_ver.precedence_equals(s_ver)):
                errors.append(
                    f"Modpack client/server bundle misalignment: pack={pv}, client={cv}, server={sv}"
                )
        except VersioningError as exc:
            errors.append(f"Invalid modpack bundle version: {exc}")

    for name, comp in components.items():
        try:
            SemanticTupleVersion.parse(comp.get("version", ""))
        except VersioningError as exc:
            errors.append(f"Component {name} has invalid version: {exc}")

        role = comp.get("role", "")
        if role == "REQUIRED_BOTH_SIDES":
            if not (comp.get("required_on_server") and comp.get("required_on_client")):
                errors.append(
                    f"Component {name} has role REQUIRED_BOTH_SIDES but required_on_server/client is not both true"
                )
        elif role == "CLIENT_OPTIONAL_IGNORE_VERSION":
            if comp.get("required_on_server"):
                errors.append(
                    f"Client-optional component {name} must NOT be required_on_server"
                )
            if comp.get("display_test") != "IGNORE_ALL_VERSION":
                errors.append(
                    f"Client-optional component {name} must declare display_test=IGNORE_ALL_VERSION"
                )

    return errors


def validate_removed_mods(data: dict[str, Any], repo_root: Path) -> list[str]:
    """Verifies removed mods (Fog `watching` & Presence `presence`) remain purged from the pack."""
    errors: list[str] = []
    removed = data.get("removed_mods", [])
    removed_ids = {entry.get("mod_id") for entry in removed}
    for must_be_removed in ("watching", "presence"):
        if must_be_removed not in removed_ids:
            errors.append(f"removed_mods manifest is missing required guard entry for '{must_be_removed}'")

    # Ensure no removed mod is registered as an active component.
    for comp_name, comp in data.get("components", {}).items():
        if comp.get("mod_id") in removed_ids:
            errors.append(f"Forbidden removed mod '{comp.get('mod_id')}' appears in active component '{comp_name}'")

    # Check CurseForge manifest.template.json for forbidden project IDs.
    manifest_file = repo_root / "manifest.template.json"
    if manifest_file.exists():
        cf_manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        installed_project_ids = {f.get("projectID") for f in cf_manifest.get("files", [])}
        for entry in removed:
            pid = entry.get("curseforge_project_id")
            if pid in installed_project_ids:
                errors.append(
                    f"Forbidden removed mod '{entry.get('mod_id')}' (CurseForge projectID {pid}) "
                    f"reappeared in {manifest_file.name}"
                )

    # Check versioned-overrides for forbidden config filenames (preserving unrelated craftpresence).
    overrides_dir = repo_root / "versioned-overrides"
    if overrides_dir.exists():
        forbidden_exact = []
        for entry in removed:
            for pat in entry.get("forbidden_config_patterns", []):
                if pat.endswith(".toml") or pat.endswith(".json") or pat.endswith(".cfg"):
                    forbidden_exact.append((entry.get("mod_id"), pat.lower()))
        for path in overrides_dir.rglob("*"):
            if not path.is_file():
                continue
            fname = path.name.lower()
            for mod_id, bad_name in forbidden_exact:
                if fname == bad_name:
                    errors.append(
                        f"Forbidden config file '{path.relative_to(repo_root)}' for removed mod '{mod_id}' found"
                    )

    return errors


def validate_history_monotonicity(data: dict[str, Any]) -> list[str]:
    """Ensures every component's history is strictly monotonic and never reuses a version for a different artifact."""
    errors: list[str] = []
    seen_per_comp: dict[str, dict[str, tuple[str, str]]] = {}
    last_ver_per_comp: dict[str, SemanticTupleVersion] = {}

    for idx, rec in enumerate(data.get("history", [])):
        comp = rec.get("component", "")
        raw_ver = rec.get("version", "")
        commit = rec.get("commit_sha", "")
        digest = rec.get("content_sha256", "")
        try:
            ver = SemanticTupleVersion.parse(raw_ver)
        except VersioningError as exc:
            errors.append(f"history[{idx}] invalid version for {comp}: {exc}")
            continue

        comp_seen = seen_per_comp.setdefault(comp, {})
        key = ver.canonical()
        if key in comp_seen:
            prev_commit, prev_digest = comp_seen[key]
            if (prev_commit, prev_digest) != (commit, digest):
                errors.append(
                    f"Duplicate version collision in history for {comp}@{key}: "
                    f"({prev_commit}, {prev_digest}) vs ({commit}, {digest})"
                )
        else:
            comp_seen[key] = (commit, digest)

        if comp in last_ver_per_comp and ver <= last_ver_per_comp[comp]:
            errors.append(
                f"Non-monotonic history for {comp}: {ver} is not strictly greater than {last_ver_per_comp[comp]}"
            )
        last_ver_per_comp[comp] = ver

    for comp_name, comp in data.get("components", {}).items():
        try:
            cur = SemanticTupleVersion.parse(comp.get("version", ""))
        except VersioningError:
            continue
        if comp_name in last_ver_per_comp and cur < last_ver_per_comp[comp_name]:
            errors.append(
                f"Component {comp_name} current version {cur} is older than history head {last_ver_per_comp[comp_name]}"
            )

    return errors


def validate_all(versions_file: Path, repo_root: Path) -> list[str]:
    data = load_manifest(versions_file)
    errors: list[str] = []
    errors.extend(validate_alignment(data))
    errors.extend(validate_history_monotonicity(data))
    errors.extend(validate_removed_mods(data, repo_root))
    return errors


def _sanitize_branch_tag(branch: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-z]+", "-", branch.strip()).strip("-").lower()
    return cleaned or "branch"


def allocate_bump(
    versions_file: Path,
    component: str,
    commit_sha: str,
    content_sha256: str,
    *,
    part: str = "minor",
    branch: str = "main",
    reason: str = "",
    commit_message: str = "",
    changed_paths: list[str] | None = None,
    bump_pack: bool = False,
    allow_prerelease_branch: bool = False,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """
    Serialized monotonic allocation for one component (plus optional modpack rollup).

    Returns a summary dict with `skipped`, `allocated` map, and `manifest_path`.
    """
    skip, skip_reason = should_skip_recursive_bump(commit_message, changed_paths)
    if skip:
        return {"skipped": True, "reason": skip_reason, "allocated": {}}

    if not commit_sha or not commit_sha.strip():
        raise VersioningError("commit_sha must be non-empty")
    if not content_sha256 or not content_sha256.strip():
        raise VersioningError("content_sha256 must be non-empty")

    lock_path = versions_file.with_suffix(".lock")
    with file_lock(lock_path):
        data = load_manifest(versions_file)
        primary_branch = data.get("policy", {}).get("primary_branch", "main")
        components = data.get("components", {})

        if component not in components:
            raise VersioningError(f"Unknown component {component!r}; known: {sorted(components)}")

        is_non_primary_branch = branch != primary_branch
        if is_non_primary_branch and not allow_prerelease_branch:
            raise VersioningError(
                f"Branch collision guard: cannot allocate release version on branch '{branch}' "
                f"(primary branch is '{primary_branch}'). Pass --allow-prerelease-branch for scoped prereleases."
            )

        if repo_root is not None:
            removed_errs = validate_removed_mods(data, repo_root)
            if removed_errs:
                raise VersioningError("Removed-mod guard failed: " + "; ".join(removed_errs))

        def _allocate_one(target: str, c_sha: str, d_sha: str, note: str) -> str:
            comp = components[target]
            cur_ver = SemanticTupleVersion.parse(comp["version"])
            history = data.setdefault("history", [])

            # Check for exact-same artifact already allocated at head (idempotent guard vs collision).
            if comp.get("commit_sha") == c_sha and comp.get("content_sha256") == d_sha:
                raise VersioningError(
                    f"No release-relevant content change for {target}: commit={c_sha} & content_sha256={d_sha} already at {cur_ver}"
                )

            # Find highest version ever recorded in history for this component.
            highest = cur_ver
            existing_versions: dict[str, tuple[str, str]] = {}
            for rec in history:
                if rec.get("component") == target:
                    hv = SemanticTupleVersion.parse(rec["version"])
                    existing_versions[hv.canonical()] = (rec.get("commit_sha", ""), rec.get("content_sha256", ""))
                    if hv > highest:
                        highest = hv

            if is_non_primary_branch:
                pre_tag = f"{_sanitize_branch_tag(branch)}.{c_sha[:7]}"
                candidate = highest.bump(part=part, prerelease=pre_tag)
            else:
                candidate = highest.bump(part=part)

            if candidate <= highest:
                raise VersioningError(
                    f"Monotonicity violation for {target}: candidate {candidate} <= highest {highest}"
                )
            if candidate.canonical() in existing_versions:
                raise VersioningError(
                    f"Duplicate version collision for {target}@{candidate.canonical()}"
                )

            new_ver_str = candidate.canonical()
            now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

            if not is_non_primary_branch:
                comp["version"] = new_ver_str
                comp["branch"] = branch
                comp["commit_sha"] = c_sha
                comp["content_sha256"] = d_sha
                if target == "modpack":
                    comp["client_bundle_version"] = new_ver_str
                    comp["server_bundle_version"] = new_ver_str

            history.append(
                {
                    "component": target,
                    "version": new_ver_str,
                    "branch": branch,
                    "commit_sha": c_sha,
                    "content_sha256": d_sha,
                    "allocated_at_utc": now_iso,
                    "reason": note or f"Bump {target} ({part})",
                }
            )
            return new_ver_str

        allocated: dict[str, str] = {}
        allocated[component] = _allocate_one(component, commit_sha, content_sha256, reason)

        should_rollup_pack = component != "modpack" and (
            bump_pack or (changed_paths is not None and is_pack_content_affected(changed_paths))
        )
        if should_rollup_pack:
            pack_note = f"Pack rollup for {component} {allocated[component]}"
            pack_digest = f"rollup-{component}-{allocated[component]}-{content_sha256[:12]}"
            allocated["modpack"] = _allocate_one("modpack", commit_sha, pack_digest, pack_note)

        align_errs = validate_alignment(data)
        if align_errs:
            raise VersioningError("Post-allocation alignment check failed: " + "; ".join(align_errs))

        save_manifest_atomic(versions_file, data)
        return {
            "skipped": False,
            "allocated": allocated,
            "manifest_path": str(versions_file),
            "commit_marker": BUMP_MARKER,
        }


def run_self_test() -> None:
    """Runs comprehensive VER-01 self-tests in an isolated temporary workspace plus real repo checks."""
    # 1. Integer-tuple comparison: 1.10 > 1.2 > 1.1 (never decimal/lexicographic bugs).
    v1_1 = SemanticTupleVersion.parse("1.1")
    v1_2 = SemanticTupleVersion.parse("1.2")
    v1_10 = SemanticTupleVersion.parse("1.10")
    v1_2_0 = SemanticTupleVersion.parse("1.2.0")
    v1_2_dev = SemanticTupleVersion.parse("1.2-dev")
    assert v1_10 > v1_2 > v1_1, "Expected 1.10 > 1.2 > 1.1"
    assert not v1_10.precedence_equals(v1_1), "1.10 must NOT equal 1.1 (decimal bug)"
    assert v1_2.precedence_equals(v1_2_0), "1.2 must equal 1.2.0 in precedence"
    assert v1_2 > v1_2_dev, "Release 1.2 must be greater than prerelease 1.2-dev"

    # Leading-zero ambiguity rejection.
    try:
        SemanticTupleVersion.parse("1.02")
        raise AssertionError("Should reject ambiguous leading zero '1.02'")
    except VersioningError:
        pass

    # 2. Validate actual modpack/repo/versioning/versions.json and manifest.template.json.
    real_errors = validate_all(DEFAULT_VERSIONS_FILE, DEFAULT_REPO_ROOT)
    assert not real_errors, f"Real repo validation failed: {real_errors}"

    # 3. Isolated allocation tests (1.0 -> ... -> 1.10, component independence, pack alignment, guards).
    with tempfile.TemporaryDirectory(prefix="ver01_selftest_") as tmp:
        tmp_root = Path(tmp)
        tmp_versions = tmp_root / "versioning" / "versions.json"
        tmp_versions.parent.mkdir(parents=True, exist_ok=True)
        # Build a clean 1.0 baseline fixture from the live manifest schema so the 1.0->1.10 test
        # stays deterministic even as real versions advance past 1.0.13+.
        fixture = load_manifest(DEFAULT_VERSIONS_FILE)
        for comp_name, comp in fixture["components"].items():
            comp["version"] = "1.0"
            comp["commit_sha"] = f"base-{comp_name}"
            comp["content_sha256"] = f"sha256-base-{comp_name}"
            if comp_name == "modpack":
                comp["client_bundle_version"] = "1.0"
                comp["server_bundle_version"] = "1.0"
        fixture["history"] = []
        save_manifest_atomic(tmp_versions, fixture)

        # Clean manifest.template.json without removed mods.
        (tmp_root / "manifest.template.json").write_text(
            json.dumps({"files": [{"projectID": 979809, "fileID": 9239318}]}), encoding="utf-8"
        )

        # Bump dingaloos-npcs 10 times: 1.0 -> 1.1 ... -> 1.9 -> 1.10.
        last_seen = SemanticTupleVersion.parse("1.0")
        for step in range(1, 11):
            res = allocate_bump(
                tmp_versions,
                "dingaloos-npcs",
                commit_sha=f"abc000{step:02d}",
                content_sha256=f"sha256-npcs-{step:02d}",
                bump_pack=(step == 10),
                repo_root=tmp_root,
            )
            assert not res["skipped"]
            allocated_ver = SemanticTupleVersion.parse(res["allocated"]["dingaloos-npcs"])
            assert allocated_ver > last_seen, f"{allocated_ver} must be > {last_seen}"
            last_seen = allocated_ver

        assert last_seen.canonical() == "1.10", f"Expected 1.10 after 10 minor bumps, got {last_seen}"

        data = load_manifest(tmp_versions)
        # Unaffected repos MUST NOT have been bumped.
        assert data["components"]["dingaloos-technology"]["version"] == "1.0"
        assert data["components"]["dingaloos-optimizations"]["version"] == "1.0"
        assert data["components"]["dingaloos-gregtech-adjustments"]["version"] == "1.0"
        # Modpack rolled up once on step 10 with aligned client/server bundles.
        assert data["components"]["modpack"]["version"] == "1.1"
        assert data["components"]["modpack"]["client_bundle_version"] == "1.1"
        assert data["components"]["modpack"]["server_bundle_version"] == "1.1"

        # Recursive version-bump loop guard.
        skip_res = allocate_bump(
            tmp_versions,
            "dingaloos-npcs",
            commit_sha="deadbeef",
            content_sha256="sha256-recursive",
            commit_message=f"chore: bump versions {BUMP_MARKER}",
        )
        assert skip_res["skipped"] is True

        skip_diff = allocate_bump(
            tmp_versions,
            "dingaloos-npcs",
            commit_sha="deadbee2",
            content_sha256="sha256-metaonly",
            changed_paths=["versioning/versions.json"],
        )
        assert skip_diff["skipped"] is True

        # Branch collision guard (disallowed without explicit prerelease flag).
        try:
            allocate_bump(
                tmp_versions,
                "dingaloos-npcs",
                commit_sha="feed1234",
                content_sha256="sha256-branch",
                branch="feature/experiment",
            )
            raise AssertionError("Branch collision guard must block release bump on non-main branch")
        except VersioningError:
            pass

        # Prerelease branch allocation succeeds without advancing main component version.
        pre_res = allocate_bump(
            tmp_versions,
            "dingaloos-npcs",
            commit_sha="feed1234",
            content_sha256="sha256-branch",
            branch="feature/experiment",
            allow_prerelease_branch=True,
        )
        assert pre_res["allocated"]["dingaloos-npcs"] == "1.11-feature-experiment.feed123"
        assert load_manifest(tmp_versions)["components"]["dingaloos-npcs"]["version"] == "1.10"

        # Client/server alignment failure detection.
        bad_data = load_manifest(tmp_versions)
        bad_data["components"]["modpack"]["server_bundle_version"] = "1.0"
        align_errs = validate_alignment(bad_data)
        assert any("misalignment" in e.lower() for e in align_errs), f"Expected misalignment error: {align_errs}"

        # Removed-mod guard catches re-introduced Fog (852533) and Presence (1517861).
        (tmp_root / "manifest.template.json").write_text(
            json.dumps({"files": [{"projectID": 852533, "fileID": 4603882}, {"projectID": 1517861, "fileID": 9536128}]}),
            encoding="utf-8",
        )
        removed_errs = validate_removed_mods(load_manifest(tmp_versions), tmp_root)
        assert len(removed_errs) == 2, f"Expected 2 removed-mod errors, got: {removed_errs}"

        # 4. Live-copy patch-bump test: verify independent per-mod patch bump + pack rollup from current versions.json.
        live_copy = tmp_root / "versioning" / "versions_live_copy.json"
        live_copy.write_text(DEFAULT_VERSIONS_FILE.read_text(encoding="utf-8"), encoding="utf-8")
        (tmp_root / "manifest.template.json").write_text(
            json.dumps({"files": [{"projectID": 979809, "fileID": 9239318}]}), encoding="utf-8"
        )
        before_live = load_manifest(live_copy)["components"]
        expected_npcs_next = SemanticTupleVersion.parse(before_live["dingaloos-npcs"]["version"]).bump("patch").canonical()
        expected_pack_next = SemanticTupleVersion.parse(before_live["modpack"]["version"]).bump("patch").canonical()
        patch_res = allocate_bump(
            live_copy,
            "dingaloos-npcs",
            commit_sha="testpatch1",
            content_sha256="sha256-test-patch-1",
            part="patch",
            bump_pack=True,
            repo_root=tmp_root,
        )
        assert patch_res["allocated"]["dingaloos-npcs"] == expected_npcs_next
        assert patch_res["allocated"]["modpack"] == expected_pack_next
        after_live = load_manifest(live_copy)["components"]
        assert after_live["dingaloos-technology"]["version"] == before_live["dingaloos-technology"]["version"]
        assert after_live["dingaloos-gregtech-adjustments"]["version"] == before_live["dingaloos-gregtech-adjustments"]["version"]
        assert after_live["dingaloos-optimizations"]["version"] == before_live["dingaloos-optimizations"]["version"]
        assert after_live["modpack"]["client_bundle_version"] == expected_pack_next
        assert after_live["modpack"]["server_bundle_version"] == expected_pack_next

    print("VER-01 allocate_version.py self-test PASSED (integer-tuple, monotonic 1.0->1.10, live patch rollup, independence, alignment, branch/recursive/removed-mod guards).")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="VER-01 canonical monotonic version allocator & validator")
    parser.add_argument("--versions-file", type=Path, default=DEFAULT_VERSIONS_FILE)
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT)
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification tests and exit")

    sub = parser.add_subparsers(dest="command")

    sub.add_parser("show", help="Print current canonical versions for all controlled repos")
    sub.add_parser("validate", help="Validate monotonicity, client/server alignment, and removed-mod guards")
    sub.add_parser("check-alignment", help="Check client/server bundle alignment")

    bump = sub.add_parser("bump", help="Allocate the next monotonic version for an affected component")
    bump.add_argument("component", choices=REQUIRED_REPOS)
    bump.add_argument("--commit", required=True, help="Git commit SHA triggering the bump")
    bump.add_argument("--content-sha256", required=True, help="Content/artifact SHA-256 checksum")
    bump.add_argument("--part", choices=("major", "minor", "patch"), default="minor")
    bump.add_argument("--branch", default="main")
    bump.add_argument("--reason", default="")
    bump.add_argument("--commit-message", default="")
    bump.add_argument("--changed-path", action="append", default=None)
    bump.add_argument("--bump-pack", action="store_true", help="Also roll up modpack version & client/server bundles")
    bump.add_argument("--allow-prerelease-branch", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        run_self_test()
        return 0

    if args.command == "show":
        data = load_manifest(args.versions_file)
        print(json.dumps(data["components"], indent=2))
        return 0

    if args.command == "validate":
        errors = validate_all(args.versions_file, args.repo_root)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        print("OK: versions.json valid (monotonicity, client/server alignment, removed-mod guards).")
        return 0

    if args.command == "check-alignment":
        data = load_manifest(args.versions_file)
        errors = validate_alignment(data)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        print("OK: client/server versions aligned.")
        return 0

    if args.command == "bump":
        result = allocate_bump(
            args.versions_file,
            args.component,
            args.commit,
            args.content_sha256,
            part=args.part,
            branch=args.branch,
            reason=args.reason,
            commit_message=args.commit_message,
            changed_paths=args.changed_path,
            bump_pack=args.bump_pack,
            allow_prerelease_branch=args.allow_prerelease_branch,
            repo_root=args.repo_root,
        )
        print(json.dumps(result, indent=2))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except VersioningError as exc:
        print(f"VERSIONING ERROR: {exc}", file=sys.stderr)
        sys.exit(2)

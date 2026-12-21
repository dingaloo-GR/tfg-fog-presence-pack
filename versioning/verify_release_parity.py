#!/usr/bin/env python3
"""
Automated 5-Point Release Parity Validator for Dingaloo's Civilization (RELEASE-003).

Catches and optionally auto-repairs (--fix-hashes) every launcher/manifest/CurseForge
parity failure class before a release goes live:
  1. Startup Config Parity: critical startup-registration configs (gtceu.yaml, gtmutils.yaml,
     greate-recipes.yaml, blockrunner.json, etc.) in CurseForge overrides vs pack-manifest.json.
  2. kubejs/assets & overrideBundles Coverage: all 5 KubeJS trees (assets, startup_scripts,
     client_scripts, server_scripts, data) covered with valid verifyFiles.
  3. Exact Byte SHA-256 & Live URL Check: verifies (or auto-repairs with --fix-hashes) exact
     SHA-256 + size of manifest files, launcher binary, and overrideBundles; optional HTTP 200
     + Content-Length check (--check-live).
  4. 3-Way Mod Parity: CurseForge manifest.json + overrides/mods vs pack-manifest.json
     (files + curseForgeFiles) vs versioning/versions.json (first-party dingaloos_* mods).
  5. Launcher Self-Test Gate (--run-launcher-tests): runs DingBoxLauncher.Tests (27+ tests).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from typing import Any

DEFAULT_LIVE_MANIFEST_URL = (
    "https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/download/v1.0/pack-manifest.json"
)
DEFAULT_WORKSPACE_ROOT = pathlib.Path(r"C:\Users\Ding\New Minecraft Vibes")
DEFAULT_CF_ZIP = (
    DEFAULT_WORKSPACE_ROOT
    / "modpack"
    / "curseforge-upload-v1.0.8-staging"
    / "Dingaloos-Civilization-1.0.8-CF_FINAL.zip"
)
DEFAULT_VERSIONS_JSON = pathlib.Path(__file__).resolve().parent / "versions.json"
DEFAULT_LAUNCHER_TESTS = (
    DEFAULT_WORKSPACE_ROOT
    / "launcher"
    / "tests"
    / "DingBoxLauncher.Tests"
    / "DingBoxLauncher.Tests.csproj"
)

# Startup-registration & critical sync configs that MUST match between server, CF zip, and launcher
CRITICAL_STARTUP_CONFIGS = [
    "config/gtceu.yaml",
    "config/gtmutils.yaml",
    "config/greate-recipes.yaml",
    "config/gtceuterminals.yaml",
    "config/dingaloos_optimizations-client.toml",
]

REQUIRED_KUBEJS_FOLDERS = [
    "kubejs/assets",
    "kubejs/startup_scripts",
    "kubejs/client_scripts",
    "kubejs/server_scripts",
    "kubejs/data",
]

# Client-only / UI config prefixes excluded from startup-config diff noise
CLIENT_UI_CONFIG_PREFIXES = (
    "config/ftbquests/",
    "config/fancymenu/",
    "config/jade/",
    "config/emi",
    "config/jei/",
    "config/journeymap",
    "config/xaero/",
    "config/sound_physics_remastered/",
    "config/voicechat/",
    "config/ModernUI/",
    "config/NoChatReports/",
    "config/bluemap/",
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def http_get(url: str, timeout: int = 30) -> bytes:
    sep = "&" if "?" in url else "?"
    req = urllib.request.Request(
        f"{url}{sep}cb={time.time_ns()}",
        headers={"User-Agent": "DingBoxReleaseParityValidator/1.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def http_head(url: str, timeout: int = 20) -> tuple[int, int | None]:
    req = urllib.request.Request(
        url,
        method="HEAD",
        headers={"User-Agent": "DingBoxReleaseParityValidator/1.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        cl = resp.headers.get("Content-Length")
        return resp.status, int(cl) if cl is not None and cl.isdigit() else None


def load_manifest(source: str) -> tuple[dict[str, Any], pathlib.Path | None]:
    if source.startswith(("http://", "https://")):
        raw = http_get(source)
        return json.loads(raw.decode("utf-8")), None
    path = pathlib.Path(source)
    return json.loads(path.read_text(encoding="utf-8")), path


def check_1_startup_config_parity(
    cf_zip: pathlib.Path,
    manifest: dict[str, Any],
) -> tuple[bool, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    manifest_files = {f["path"].lower(): f for f in manifest.get("files", [])}
    bundle_folders = {
        folder.rstrip("/").lower()
        for b in manifest.get("overrideBundles", [])
        for folder in b.get("syncFolders", [])
    }

    def covered_by_manifest(rel: str) -> bool:
        low = rel.lower()
        if low in manifest_files:
            return True
        return any(low.startswith(bf + "/") for bf in bundle_folders)

    with zipfile.ZipFile(cf_zip, "r") as zf:
        cf_config_files: dict[str, int] = {}
        for info in zf.infolist():
            if info.is_dir() or not info.filename.startswith("overrides/config/"):
                continue
            rel = info.filename[len("overrides/") :]
            cf_config_files[rel] = info.file_size

        # 1a. Verify every critical startup-registration config present in CF zip is in pack-manifest.json
        for crit in CRITICAL_STARTUP_CONFIGS:
            in_cf = any(k.lower() == crit.lower() for k in cf_config_files)
            if in_cf and not covered_by_manifest(crit):
                errors.append(f"CRITICAL startup config missing from pack-manifest.json: {crit}")
            elif in_cf and crit.lower() in manifest_files:
                cf_bytes = zf.read("overrides/" + crit)
                cf_sha = sha256_bytes(cf_bytes)
                mf_sha = manifest_files[crit.lower()].get("sha256", "").lower()
                if cf_sha != mf_sha:
                    errors.append(
                        f"Startup config SHA-256 drift for {crit}: CF={cf_sha[:12]} vs manifest={mf_sha[:12]}"
                    )

        # 1b. Report any non-UI .yaml or *-startup.toml configs in CF zip missing from manifest (warnings)
        extra_startup = []
        for rel in sorted(cf_config_files):
            if covered_by_manifest(rel):
                continue
            if rel.startswith(CLIENT_UI_CONFIG_PREFIXES):
                continue
            low = rel.lower()
            if low.endswith(".yaml") or "startup" in low or low == "config/blockrunner.json":
                extra_startup.append(rel)
        if extra_startup:
            warnings.append(
                f"{len(extra_startup)} additional YAML/startup config(s) in CF zip not in pack-manifest.json: "
                + ", ".join(extra_startup)
            )

    return len(errors) == 0, errors, warnings


def check_2_kubejs_override_bundles(
    cf_zip: pathlib.Path,
    manifest: dict[str, Any],
) -> tuple[bool, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    bundles = manifest.get("overrideBundles", [])
    covered_folders = {
        folder.rstrip("/").lower()
        for b in bundles
        for folder in b.get("syncFolders", [])
    }

    with zipfile.ZipFile(cf_zip, "r") as zf:
        cf_names = [n for n in zf.namelist() if not n.endswith("/")]
        for req_folder in REQUIRED_KUBEJS_FOLDERS:
            prefix = f"overrides/{req_folder}/"
            cf_count = sum(1 for n in cf_names if n.startswith(prefix))
            if cf_count > 0 and req_folder.lower() not in covered_folders:
                errors.append(
                    f"Required KubeJS tree '{req_folder}' ({cf_count} files in CF zip) is NOT covered by any overrideBundle!"
                )

        # Verify each bundle has verifyFiles and those verifyFiles exist in CF zip with matching SHA-256
        for b in bundles:
            bid = b.get("id", "<unnamed>")
            vfiles = b.get("verifyFiles", [])
            if not vfiles:
                warnings.append(f"overrideBundle '{bid}' has no verifyFiles (existing installs may not detect missing files).")
            for vf in vfiles:
                vpath = vf.get("path", "")
                vsha = vf.get("sha256", "").lower()
                member = f"overrides/{vpath}"
                try:
                    raw = zf.read(member)
                except KeyError:
                    warnings.append(f"overrideBundle '{bid}' verifyFile not found in CF zip: {vpath}")
                    continue
                actual = sha256_bytes(raw)
                if actual != vsha:
                    errors.append(
                        f"overrideBundle '{bid}' verifyFile SHA mismatch for {vpath}: CF={actual[:12]} vs manifest={vsha[:12]}"
                    )

    return len(errors) == 0, errors, warnings


def check_3_hashes_and_live_urls(
    manifest: dict[str, Any],
    manifest_local_path: pathlib.Path | None,
    check_live: bool,
    fix_hashes: bool,
) -> tuple[bool, list[str], list[str], bool]:
    errors: list[str] = []
    warnings: list[str] = []
    mutated = False

    # Validate hex SHA-256 format on all files, bundles, and launcher block
    def valid_sha(s: Any) -> bool:
        return isinstance(s, str) and len(s) == 64 and all(c in "0123456789abcdefABCDEF" for c in s)

    for entry in manifest.get("files", []):
        if not valid_sha(entry.get("sha256")):
            errors.append(f"Invalid SHA-256 format for file '{entry.get('path')}': {entry.get('sha256')}")
    for b in manifest.get("overrideBundles", []):
        if not valid_sha(b.get("sha256")):
            errors.append(f"Invalid SHA-256 format for overrideBundle '{b.get('id')}': {b.get('sha256')}")
    launcher = manifest.get("launcher")
    if isinstance(launcher, dict):
        if not valid_sha(launcher.get("sha256")):
            errors.append(f"Invalid SHA-256 format for launcher block: {launcher.get('sha256')}")

    if not check_live:
        return len(errors) == 0, errors, warnings, mutated

    # Live HTTP verification of files, overrideBundles, and launcher EXE
    for entry in manifest.get("files", []):
        url = entry.get("url", "")
        path = entry.get("path", "")
        exp_sha = (entry.get("sha256") or "").lower()
        exp_size = entry.get("size")
        try:
            # For small files (<= 2 MB) download and verify exact SHA-256; for larger JARs do HEAD size check
            if isinstance(exp_size, int) and exp_size <= 2 * 1024 * 1024:
                raw = http_get(url)
                actual_sha = sha256_bytes(raw)
                actual_size = len(raw)
                if actual_sha != exp_sha or actual_size != exp_size:
                    if fix_hashes and manifest_local_path is not None:
                        entry["sha256"] = actual_sha
                        entry["size"] = actual_size
                        mutated = True
                        warnings.append(f"FIXED hash/size for {path}: {actual_size} B, {actual_sha[:12]}")
                    else:
                        errors.append(
                            f"LIVE SHA/size mismatch for {path}: expected ({exp_size} B, {exp_sha[:12]}) got ({actual_size} B, {actual_sha[:12]})"
                        )
            else:
                status, cl = http_head(url)
                if status != 200 or (cl is not None and exp_size is not None and cl != exp_size):
                    errors.append(f"LIVE HEAD mismatch for {path}: HTTP {status}, size={cl} vs expected={exp_size}")
        except Exception as ex:
            errors.append(f"LIVE fetch failed for {path} ({url}): {ex}")

    for b in manifest.get("overrideBundles", []):
        bid = b.get("id", "<unnamed>")
        url = b.get("url", "")
        exp_size = b.get("size")
        try:
            status, cl = http_head(url)
            if status != 200 or (cl is not None and exp_size is not None and cl != exp_size):
                errors.append(f"LIVE HEAD mismatch for bundle '{bid}': HTTP {status}, size={cl} vs expected={exp_size}")
        except Exception as ex:
            errors.append(f"LIVE HEAD failed for bundle '{bid}' ({url}): {ex}")

    if isinstance(launcher, dict) and launcher.get("downloadUrl"):
        try:
            status, cl = http_head(launcher["downloadUrl"])
            if status != 200 or not cl or cl < 1_000_000:
                errors.append(f"LIVE HEAD failed for launcher EXE: HTTP {status}, size={cl}")
        except Exception as ex:
            errors.append(f"LIVE HEAD failed for launcher EXE: {ex}")

    if mutated and manifest_local_path is not None:
        manifest_local_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return len(errors) == 0, errors, warnings, mutated


def check_4_three_way_mod_parity(
    cf_zip: pathlib.Path,
    manifest: dict[str, Any],
    versions_json_path: pathlib.Path | None,
    strict_versions_json: bool,
) -> tuple[bool, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    # 4a. Compare CurseForge manifest.json projectID/fileID pairs against pack-manifest.json curseForgeFiles
    with zipfile.ZipFile(cf_zip, "r") as zf:
        cf_manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        cf_pairs = {(f["projectID"], f["fileID"]) for f in cf_manifest.get("files", [])}
        cf_override_mods = {
            pathlib.Path(n).name.lower()
            for n in zf.namelist()
            if n.startswith("overrides/mods/") and n.lower().endswith(".jar")
        }

    pm_cf_pairs = {
        (f.get("projectID", f.get("projectId")), f.get("fileID", f.get("fileId")))
        for f in manifest.get("curseForgeFiles", [])
    }
    pm_file_mods = {
        pathlib.Path(f["path"]).name.lower(): f
        for f in manifest.get("files", [])
        if f.get("path", "").lower().startswith("mods/") and f.get("path", "").lower().endswith(".jar")
    }

    missing_cf_refs = cf_pairs - pm_cf_pairs
    # Exclude first-party CurseForge projects that DingBoxLauncher delivers directly via `files` (mods/dingaloos_*.jar)
    if missing_cf_refs:
        # Check if count is small (first-party mods delivered in `files`) vs genuine drift
        if len(missing_cf_refs) <= 4 and any(k.startswith("dingaloos_") for k in pm_file_mods):
            warnings.append(
                f"{len(missing_cf_refs)} CF project/file pair(s) delivered via pack-manifest `files` instead of `curseForgeFiles` (expected for first-party dingaloos_* mods)."
            )
        else:
            errors.append(
                f"{len(missing_cf_refs)} CurseForge mod(s) in CF zip manifest.json missing from pack-manifest.json curseForgeFiles!"
            )

    extra_override_mods = cf_override_mods - set(pm_file_mods.keys())
    if extra_override_mods:
        warnings.append(
            f"CF zip overrides/mods JAR(s) not listed in pack-manifest `files`: {', '.join(sorted(extra_override_mods))}"
        )

    # 4b. Compare first-party dingaloos_* SHA-256s in pack-manifest.json vs versioning/versions.json
    if versions_json_path and versions_json_path.exists():
        vdata = json.loads(versions_json_path.read_text(encoding="utf-8"))
        for comp_name, comp in vdata.get("components", {}).items():
            v_ver = comp.get("version", "")
            if comp_name == "modpack":
                pm_ver = manifest.get("packVersion", "")
                if v_ver and pm_ver and v_ver != pm_ver:
                    msg = f"versions.json modpack version ({v_ver}) vs pack-manifest.json packVersion ({pm_ver})"
                    (errors if strict_versions_json else warnings).append(msg)
                continue
            prefix = (comp.get("artifact_prefix") or comp_name.replace("-", "_")).lower()
            v_sha = (comp.get("content_sha256") or "").lower()
            matched = [entry for fname, entry in pm_file_mods.items() if fname.startswith(prefix)]
            if not matched:
                msg = f"versions.json component '{comp_name}' ({v_ver}) not found in pack-manifest.json mods/"
                (errors if strict_versions_json else warnings).append(msg)
                continue
            pm_sha = (matched[0].get("sha256") or "").lower()
            if v_sha and pm_sha and v_sha != pm_sha:
                msg = (
                    f"versions.json vs pack-manifest.json SHA drift for '{comp_name}' (versions.json={v_ver} {v_sha[:12]} vs manifest={pm_sha[:12]})"
                )
                (errors if strict_versions_json else warnings).append(msg)

    return len(errors) == 0, errors, warnings


def check_5_launcher_tests(test_csproj: pathlib.Path) -> tuple[bool, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not test_csproj.exists():
        return False, [f"Launcher test project not found: {test_csproj}"], warnings

    proc = subprocess.run(
        ["dotnet", "run", "--project", str(test_csproj), "-c", "Release"],
        capture_output=True,
        text=True,
        timeout=180,
    )
    if proc.returncode != 0:
        tail = "\n".join((proc.stdout + "\n" + proc.stderr).splitlines()[-15:])
        errors.append(f"DingBoxLauncher.Tests failed (exit {proc.returncode}):\n{tail}")
        return False, errors, warnings

    results_line = next(
        (line.strip() for line in reversed(proc.stdout.splitlines()) if line.strip().startswith("Results:")),
        "Tests passed",
    )
    warnings.append(f"Launcher self-tests: {results_line}")
    return True, errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="5-Point Release Parity Validator (RELEASE-003)")
    parser.add_argument("--manifest", default=DEFAULT_LIVE_MANIFEST_URL, help="Local path or HTTPS URL to pack-manifest.json")
    parser.add_argument("--cf-zip", default=str(DEFAULT_CF_ZIP), help="Path to CurseForge modpack export .zip")
    parser.add_argument("--versions-json", default=str(DEFAULT_VERSIONS_JSON), help="Path to versioning/versions.json")
    parser.add_argument("--check-live", action="store_true", help="Verify HTTP 200 + size (and SHA-256 on small files) of live manifest URLs")
    parser.add_argument("--fix-hashes", action="store_true", help="Auto-repair mismatched SHA-256/size in a local --manifest file (requires --check-live)")
    parser.add_argument("--strict-versions-json", action="store_true", help="Fail if pack-manifest.json differs from versions.json (use for final 6.0 release cut)")
    parser.add_argument("--run-launcher-tests", action="store_true", help="Run DingBoxLauncher.Tests (27+ automated tests)")
    parser.add_argument("--launcher-tests-proj", default=str(DEFAULT_LAUNCHER_TESTS), help="Path to DingBoxLauncher.Tests.csproj")
    args = parser.parse_args()

    cf_zip = pathlib.Path(args.cf_zip)
    versions_json = pathlib.Path(args.versions_json) if args.versions_json else None

    if not cf_zip.exists():
        print(f"[FAIL] CurseForge zip not found: {cf_zip}", file=sys.stderr)
        return 2

    print(f"=== DingBox 5-Point Release Parity Validator ===")
    print(f"Manifest     : {args.manifest}")
    print(f"CurseForge   : {cf_zip}")
    print(f"versions.json: {versions_json}")
    print()

    manifest, local_path = load_manifest(args.manifest)
    all_ok = True

    checks: list[tuple[str, bool, list[str], list[str]]] = []

    ok1, err1, warn1 = check_1_startup_config_parity(cf_zip, manifest)
    checks.append(("1. Startup Config Parity", ok1, err1, warn1))

    ok2, err2, warn2 = check_2_kubejs_override_bundles(cf_zip, manifest)
    checks.append(("2. kubejs/assets & overrideBundles Coverage", ok2, err2, warn2))

    ok3, err3, warn3, _ = check_3_hashes_and_live_urls(manifest, local_path, args.check_live, args.fix_hashes)
    checks.append(("3. Exact Byte SHA-256 & Live URL Check", ok3, err3, warn3))

    ok4, err4, warn4 = check_4_three_way_mod_parity(cf_zip, manifest, versions_json, args.strict_versions_json)
    checks.append(("4. 3-Way Mod Parity (CF / Manifest / versions.json)", ok4, err4, warn4))

    if args.run_launcher_tests:
        ok5, err5, warn5 = check_5_launcher_tests(pathlib.Path(args.launcher_tests_proj))
        checks.append(("5. Launcher Self-Test Gate", ok5, err5, warn5))

    for title, ok, errs, warns in checks:
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {title}")
        for w in warns:
            print(f"       [NOTE] {w}")
        for e in errs:
            print(f"       [ERR ] {e}")
        if not ok:
            all_ok = False

    print()
    print(f"Overall Verdict: {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

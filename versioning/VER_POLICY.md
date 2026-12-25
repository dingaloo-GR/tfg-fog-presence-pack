# Versioning & Client/Server Compatibility Policy (`VER-01` & `VER-02`)

This document defines the canonical versioning and compatibility contract for **Dingaloo's Civilization with TerraFirmaGreg-Modern** (developed by **DingBox Games**).

---

## 1. Canonical Version Source (`VER-01`)

- **Canonical manifest:** [`versioning/versions.json`](./versions.json)
- **Serialized allocator & validator:** [`versioning/allocate_version.py`](./allocate_version.py)
- **Covered controlled repositories (5 total):**
  1. `dingaloos-npcs` (`dingaloos_npcs`, `REQUIRED_BOTH_SIDES`)
  2. `dingaloos-technology` (`dingaloos_technology`, `REQUIRED_BOTH_SIDES`)
  3. `dingaloos-gregtech-adjustments` (`dingaloos_gregtech_adjustments`, `REQUIRED_BOTH_SIDES`)
  4. `dingaloos-optimizations` (`dingaloos_optimizations`, `CLIENT_OPTIONAL_IGNORE_VERSION`, Forge `displayTest = "IGNORE_ALL_VERSION"`)
  5. `modpack` (`dingaloos_modpack`, `MODPACK_BUNDLE`, aligned `client_bundle_version` & `server_bundle_version`)

### Separation of Identifiers
- **Release artifact versions** (`1.0`, `1.1`, ..., `1.9`, `1.10`) identify immutable published artifacts per component and never identify two different builds.
- **Milestones** (`5.0`) track engineering/product scope and are strictly separate from per-release artifact versions.
- **Upstream modpack version** (`TerraFirmaGreg-Modern 0.13.21`, Minecraft `1.20.1`, Forge `47.4.13`) is recorded independently.
- **Build provenance** (`commit_sha`, `content_sha256`, `branch`) accompanies every release record in `history` so stale artifacts carrying an identical version label are immediately detected.

### Monotonic Integer-Tuple Rules
- All versions are compared as **integer tuples** (`SemanticTupleVersion`), never floats/decimals and never raw lexicographic strings:
  - `1.10 > 1.2 > 1.1` (never `1.10 == 1.1` or `"1.10" < "1.2"`).
  - Leading-zero numeric segments (e.g. `1.02`) are rejected as ambiguous.
  - Prerelease tags sort strictly below their corresponding release (`1.2-dev < 1.2`).
- **Serialized allocation:** `allocate_version.py` acquires an exclusive OS lock (`versions.lock`) and writes `versions.json` atomically via temp file + `os.replace`.
- **No unnecessary bumps:** Pushing a change to `dingaloos-npcs` increments `dingaloos-npcs` (and rolls up `modpack` when bundled), without bumping genuinely unaffected sibling mods.
- **No recursive version pushes:** Commits containing `[version-bump]`, diffs touching only `versioning/versions.json`, or runs with `SKIP_VERSION_BUMP=1` are skipped cleanly.
- **No branch or duplicate collisions:** Non-`main` branches cannot allocate `main` release tuples; they must pass `--allow-prerelease-branch` to emit branch-scoped prerelease tags without advancing `main`.
- **Immutable history:** Every allocated version is appended to `history` and previous published artifacts are preserved.

---

## 2. Removed-Mod Guard (`watching` & `presence`)

As of commit `5b00616` (5.0 baseline compliance and pack cleanup), the following two mods are **permanently removed** from both client and server distributions and enforced by both `allocate_version.py validate` and the in-game `HandshakeCompatibilityService`:

| Mod ID | Display Name | CurseForge Project ID | Removed File ID | Removed JAR | Notes |
| --- | --- | --- | --- | --- | --- |
| `watching` | From The Fog | `852533` | `4603882` | `From-The-Fog-1.20-v1.9.2-Forge-Fabric.jar` | Removed from manifest, overrides, and server. |
| `presence` | Presence | `1517861` | `9536128` | `presence-2.4.6.jar` | Removed including `presence-common.toml`. Unrelated upstream Discord Rich Presence mod (`craftpresence`) is intentionally preserved. |

If either `watching` or `presence` is detected in `manifest.template.json`, `versioned-overrides/`, or on a connecting client/server at runtime, validation fails and the client receives actionable remediation to remove the stale JAR or re-import the clean pack profile.

---

## 3. Client/Server Compatibility & Optional Client Settings (`VER-02`)

### Checked (Incompatible if Mismatched)
- Required both-sides controlled mods (`dingaloos_npcs`, `dingaloos_technology`, `dingaloos_gregtech_adjustments`): presence, integer-tuple version, and build/content checksum (catches stale identical labels and partial updates).
- Pack bundle version & branch alignment (`main` vs feature branches).
- Gameplay-relevant server/common configuration digest (`GameplayConfigDigest`: civic order mode, combat/skill/needs/family gameplay rules).
- Forbidden/removed mods (`watching`, `presence`).

### Explicitly Exempt (Never Trigger Incompatibility)
- `dingaloos_optimizations` (`displayTest = "IGNORE_ALL_VERSION"`): optional performance mod; any version or absence on client/server is always compatible. Since 1.0.5 (pack 1.1.1) it also shortens the server's ticks, so the server pack ships it.
- Optional client presentation/performance settings:
  - `dingaloos_optimizations` presets (`STANDARD`, `PERFORMANCE`, `ULTRA`), LOD, and telemetry settings.
  - `dingaloos_npcs` client-only preferences (`ClientConfig` preset/view distance/HUD cadence, `NpcConfig.Client` voice volume, mood icons, bed names, expressive poses, kingdom tab).

### Forge 47.4.13 Handshake Mechanism & Documented Limitations
- Forge 1.20.1 (`47.4.13`) `SimpleChannel` login negotiation rejects mismatched channel protocols before play state with a generic disconnect screen that does not support rich multi-tab remediation UI.
- Therefore, `dingaloos_npcs:main` keeps its channel protocol stable while running an authoritative `VER-02` compatibility handshake immediately on join using reserved packet IDs `250..254` (`ServerVersionHelloPacket`, `ClientVersionReportPacket`, `VersionCompatibilityResultPacket`, `VersionCheckRequestPacket`, `VersionMismatchAckPacket`).
- On any incompatibility, the client automatically opens `VersionMismatchScreen` (`KitScreen`, KB/M + controller accessible) displaying exact expected vs installed versions, config digest mismatch reasons, a Copy Report button, Re-check, and Disconnect with actionable remediation steps (`Update-Pack.cmd` or CurseForge profile import).
- **Limitation:** If a client lacks `dingaloos_npcs` entirely or runs a completely incompatible Forge `SimpleChannel` protocol, Forge's built-in login rejection fires before `VersionMismatchScreen` can open; in that case players see Forge's standard mod mismatch message.

---

## 4. Maintainer Commands

```bash
# Run full VER-01 self-test (tuple ordering, monotonic 1.0->1.10, alignment, removed-mod guards)
python versioning/allocate_version.py --self-test

# Validate canonical manifest, client/server alignment, and removed-mod guards
python versioning/allocate_version.py validate

# Inspect current canonical versions
python versioning/allocate_version.py show

# Bump a single affected repo (and optionally roll up modpack)
python versioning/allocate_version.py bump dingaloos-npcs \
  --part patch --commit <git-sha> --content-sha256 <artifact-sha256> --bump-pack
```

---

## 5. Unified Modpack Release Tagging & Independent Per-Mod JAR Policy (Starting `v1.0.14`)

Starting with **`v1.0.14`**, every release follows these strict rules:

1. **Unified high-level modpack version everywhere:**
   - GitHub Release tag (`v1.0.14`), GitHub Release title (`<pack_name> - Alpha <pack_version>` from `v1.1.1` on), `pack-manifest.json` (`packVersion: "1.0.14"`), `versioning/versions.json` (`components.modpack.version`, `client_bundle_version`, `server_bundle_version`), `DingBoxLauncher` UI, and CurseForge Client + Linked Server Pack (`1.0.14`) MUST all carry the exact same version string.
   - Do **not** overwrite the legacy `v1.0` GitHub Release for ongoing releases; publish a real immutable GitHub Release tagged `v<pack_version>` (e.g., `v1.0.14`, `v1.0.15`, ...). From `v1.1.0` on it is published as a **pre-release** and becomes **Latest** only once the stable server runs it (`RELEASE_CHANNELS.md` in the workspace root, R7).
   - `DingBoxLauncher` (`v1.1.4+`) resolves `https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/latest/download/pack-manifest.json` (and also supports GitHub's `/releases/latest` API), automatically following each new versioned tag.
2. **Independent per-mod JAR versioning:**
   - Each of the 4 first-party mods (`dingaloos-npcs`, `dingaloos-gregtech-adjustments`, `dingaloos-technology`, `dingaloos-optimizations`) owns its own independent version in `versioning/versions.json` and its repo's `gradle.properties` (`mod_version`).
   - A mod's version only increments when that mod's code/assets actually change. Unchanged mods keep their existing version and JAR filename.
   - Both `DingBoxLauncher` (`v1.1.4+`) and `updater/Update-Pack.cmd` automatically remove/backup older versioned JARs matching any of the 4 first-party prefixes (`dingaloos_npcs-*.jar`, `dingaloos_gregtech_adjustments-*.jar`, `dingaloos_technology-*.jar`, `dingaloos_optimizations-*.jar`) when installing a newly versioned JAR, preventing duplicate JARs in `mods/`.

3. **Every release attaches the updater files, and every channel matches (from 6.1):**
   - Copies of the one-click updater on players' PCs look in the **latest** release for `fogpack-index.txt`, the player pack zip and the first-party JARs, and the README links to `Update-FogPack.cmd` there. Releases `v1.0.14` to `v1.0.17` had none of the updater files and no player pack zip, so the updater could not work with them.
   - Put everything to attach in one folder and run the check. It must end with `READY`:
     ```bash
     python versioning/check_release_channels.py --release-dir <folder> --stage --published <existing tags>
     ```
   - The scripts in `release/` do all of this in order; see [`docs/RELEASE_RUNBOOK.md`](../docs/RELEASE_RUNBOOK.md).
   - Attach **all four** first-party JARs, also the unchanged ones.
   - The pack was renamed in 6.1. `pack_name` in `versions.json` is the display title and `legacy_pack_names` lists the older ones. `pack_id`, artifact prefixes, project ids and folder names did not change. Never remove a legacy name: the updater and launcher find existing profiles by them.

### One-Time `v1.0` Bridge Step (During `v1.0.14` Rollout Only)

Because historical releases prior to `v1.0.14` overwrote the `v1.0` GitHub Release tag, perform this one-time bridge when publishing **`v1.0.14`**:

1. Publish the new **`v1.0.14`** GitHub Release (marked **Latest**) containing `DingBoxLauncher.exe` (`v1.1.4`), `pack-manifest.json` (`packVersion: "1.0.14"`, `launcher.version: "1.1.4"`, asset URLs pointing to `/releases/download/v1.0.14/...`), all custom mod JARs, overrides, and `SHA256SUMS.txt`.
2. **One-time bridge:** Upload `DingBoxLauncher.exe` (`v1.1.4`) and the `v1.0.14` `pack-manifest.json` onto the legacy `v1.0` GitHub Release **once**.
   - Existing `v1.1.3` users already default to `/releases/latest/download/pack-manifest.json` and will pick up `v1.0.14` + OTA self-update to `v1.1.4` directly.
   - Any user whose `settings.json` was manually pinned to `/releases/download/v1.0/pack-manifest.json` will OTA self-update to `v1.1.4` via the bridge, and `v1.1.4` (`SettingsStore.Load()`) automatically migrates their saved URL to `/releases/latest/download/pack-manifest.json`.
3. Starting with `v1.0.15` onward, never touch the legacy `v1.0` release again — only publish `v<pack_version>` (from `v1.1.0` on as a pre-release first, see above).

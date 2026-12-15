# Versioning & Client/Server Compatibility Policy (`VER-01` & `VER-02`)

This document defines the canonical versioning and compatibility contract for **Dingaloo's NPCs in TerraFirmaGreg** (developed by **DingBox Games**).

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
- `dingaloos_optimizations` (`displayTest = "IGNORE_ALL_VERSION"`): optional client-only performance mod; any version or absence on client/server is always compatible.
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
  --commit <git-sha> --content-sha256 <artifact-sha256> --bump-pack
```

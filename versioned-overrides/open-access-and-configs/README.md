# Staged Open-Access & Server Config Overrides (`open-access-and-configs`)

## Purpose

This directory documents the staged open-access multiplayer rules and server-side gameplay config overrides for **Dingaloo's NPCs in TerraFirmGreg `0.13.18-fp.13`** (Minecraft `1.20.1`, Forge `47.4.13`) as part of slice **J01B**.

**Important:** Live `server/` files were **not** modified by J01B, and no host secrets (such as `rcon.password`) are stored here. This folder serves as the versioned audit trail and deployment checklist for reproducing or promoting these settings cleanly.

## Documented Overrides

### 1. Open-Access & Protection Rules

| File | Live Source Path | Target Deployment Path | Source SHA-256 | Key Staged Settings |
| --- | --- | --- | --- | --- |
| `corpse-server.toml` | `server/defaultconfigs/corpse-server.toml` | `defaultconfigs/corpse-server.toml` | `419F4A2BEF3C1ADE556B6CDA2BA04D2A5D5B5B3DCC75501B3134C616DBA14535` | `death_storage_duration = -1`, `corpse.access.only_owner = true`, `corpse.access.skeleton = true` (`skeleton_time = 72000`), `corpse.despawn.force_time = -1`, `fall_into_void = false`, `lava_damage = false` |
| `ftbchunks-world.snbt` | `server/defaultconfigs/ftbchunks-world.snbt` (world copy at `server/world/serverconfig/ftbchunks-world.snbt`; nested copy at `server/defaultconfigs/ftbchunks/ftbchunks-world.snbt`) | `defaultconfigs/ftbchunks-world.snbt` | `01254834BFA653BA3DB24F60C35B196D8B22F35683F484D4C21D407B8DA927F0` | `disable_protection: false`, `no_wilderness: false`, `pvp_mode: "per_team"`, `force_disable_minimap: true`, `location_mode_override: true`, `def_block_edit: "allies"`, `def_block_interact: "allies"`, `def_claim_visibility: "public"`, `def_pvp: true` |
| `server.properties` | `server/server.properties` | `server.properties` (templated; exclude `rcon.password`) | `1C0ACAB656619E08ADC787DFC3A622742BF1267C545A78ED05C7DC4100D95504` | `white-list=false`, `enforce-whitelist=false`, `online-mode=true`, `pvp=true`, `difficulty=normal`, `gamemode=survival`, `max-players=64`, `allow-flight=true`, `allow-nether=false`, `level-type=tfc\:overworld`, `view-distance=10`, `simulation-distance=8`, `spawn-protection=16` |
| `playerrevive.json` | `server/config/playerrevive.json` | `config/playerrevive.json` | `034BAC3752CEF1B6055F5600DFF29313564B779556F6F7743B821C023E1F5343` | `banPlayerAfterDeath: false`, `bleedTime: 1200`, `bleeding.disableMobDamage: true`, `revive.needReviveItem: false`, `revive.consumeReviveItem: false`, `revive.haltBleedTime: true`, `revive.maxDistance: 3`, `revive.healthAfter: 2` |

### 2. Server Gameplay Config Overrides

| File | Live Source Path | Target Deployment Path | Source SHA-256 | Key Staged Settings |
| --- | --- | --- | --- | --- |
| `tfc-server.toml` | `server/defaultconfigs/tfc-server.toml` | `defaultconfigs/tfc-server.toml` | `A434EE62EE2A71E92E97F958B274D2C010B1C1EB4F322834EA5494664E20E430` | `foodDecayModifier = 0.5` (50% food decay rate), `foodDecayStackWindow = 6` |
| `presence-common.toml` | `server/config/presence-common.toml` | `config/presence-common.toml` | `90280A6CBF7153E649084E43E839CC2DA38F3CC68BFC0850335E90B0D759A128` | `rollChance = 0.0`, `freezeDurationSeconds = 0`, `mobsApproachPlayer = false`, `enableProximityGrowls = false`, `narrowFovBy = 0.0`, `soundMode = 0`, `spawnMobsNearPlayer = false`, `replaceMobWithKiller = false` (disables Presence events/Killer spawning; also ensure `watching` `ftf.configOptions` `dayDelayConfig = -1`, `true ftf.startedEvents` reset, and feature scores `0` in `world/data/scoreboard.dat`) |

### 3. Disabled Server Mods (Baseline Parity)

| Mod Jar | Disabled Path | Baseline Parity | Reason |
| --- | --- | --- | --- |
| `Chunky-1.3.146.jar` | `mods/Chunky-1.3.146.jar.disabled` | `server/mods/Chunky-1.3.146.jar.disabled` (`0.13.18-fp.15`) | Prevents `IllegalStateException: Chunky is not loaded.` crash on server boot when `DistantHorizons-3.3.3` hooks `ChunkEvent.Load` during `ModernFix` `remove_spawn_chunks` `prepareLevels()` before `Chunky` initializes in `ServerStartedEvent`. |

## Registry & Save Compatibility

- **Registry IDs Added/Modified:** None.
- **Live Server State:** Untouched (`server/` was inspected read-only to capture hashes and active config values).

## Deployment & Rollback Notes

1. **Before Deploying to Any Server Instance:**
   - Back up the target server's `defaultconfigs/`, `config/`, `world/serverconfig/`, and `server.properties`.
   - For `ftbchunks-world.snbt`, note that Forge reads world-specific `world/serverconfig/ftbchunks-world.snbt` on existing worlds and `defaultconfigs/ftbchunks-world.snbt` when initializing new worlds; keep both synchronized if promoting changes.
   - For `server.properties`, merge only non-secret open-access/gameplay keys (`white-list`, `enforce-whitelist`, `pvp`, `max-players`, `view-distance`, `simulation-distance`, `level-type`) and keep host-local `rcon.password` / `server-port` managed on the host.
2. **Rollback:**
   - Restore the pre-deployment config backups and restart the server (or run `/reload` where supported).
   - For the staged J01B branch documentation itself, revert the commit on `j01a/wild-food-override` without affecting `main` or `server/`.

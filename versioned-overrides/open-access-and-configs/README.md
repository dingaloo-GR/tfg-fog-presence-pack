# Staged Open-Access & Server Config Overrides (`open-access-and-configs`)

## Purpose

This directory documents the staged open-access multiplayer rules and server-side gameplay config overrides for **Dingaloo's Civilization with TerraFirmaGreg-Modern `0.13.21`** (developed by **DingBox Games**, based on **TerraFirmaGreg-Modern `0.13.21`** by **Exception, Xikaro**; Minecraft `1.20.1`, Forge `47.4.13`) as part of slice **J01B**.

**Important:** Live `server/` files were **not** modified by J01B, and no host secrets (such as `rcon.password`) are stored here. This folder serves as the versioned audit trail and deployment checklist for reproducing or promoting these settings cleanly.

## Documented Overrides

### 1. Open-Access & Protection Rules

| File | Live Source Path | Target Deployment Path | Source SHA-256 | Key Staged Settings |
| --- | --- | --- | --- | --- |
| `corpse-server.toml` | `server/defaultconfigs/corpse-server.toml` | `defaultconfigs/corpse-server.toml` | `419F4A2BEF3C1ADE556B6CDA2BA04D2A5D5B5B3DCC75501B3134C616DBA14535` | `death_storage_duration = -1`, `corpse.access.only_owner = true`, `corpse.access.skeleton = true` (`skeleton_time = 72000`), `corpse.despawn.force_time = -1`, `fall_into_void = false`, `lava_damage = false` |
| `server.properties` | `server/server.properties` | `server.properties` (templated; exclude `rcon.password`) | `1C0ACAB656619E08ADC787DFC3A622742BF1267C545A78ED05C7DC4100D95504` | `white-list=false`, `enforce-whitelist=false`, `online-mode=true`, `pvp=true`, `difficulty=normal`, `gamemode=survival`, `max-players=64`, `allow-flight=true`, `allow-nether=false`, `level-type=tfc\:overworld`, `view-distance=10`, `simulation-distance=8`, `spawn-protection=16` |
| `playerrevive.json` | `server/config/playerrevive.json` | `config/playerrevive.json` | `D48A716F320484C12B0D6F6889909D932E28CAF975FAE21B8B8C8759B156C0CB` | `banPlayerAfterDeath: false`, `bleedTime: 6000`, `bleeding.disableMobDamage: true`, `revive.needReviveItem: false`, `revive.consumeReviveItem: false`, `revive.haltBleedTime: true`, `revive.maxDistance: 3`, `revive.healthAfter: 2` |

### 2. Server & Client Config Overrides

| File | Live Source Path | Target Deployment Path | Source SHA-256 | Key Staged Settings |
| --- | --- | --- | --- | --- |
| `tfc-server.toml` | `server/defaultconfigs/tfc-server.toml` | `defaultconfigs/tfc-server.toml` | `A434EE62EE2A71E92E97F958B274D2C010B1C1EB4F322834EA5494664E20E430` | `foodDecayModifier = 0.5` (50% food decay rate), `foodDecayStackWindow = 6` |
| `dingaloos_optimizations-client.toml` | `versioned-overrides/open-access-and-configs/config/dingaloos_optimizations-client.toml` | `config/dingaloos_optimizations-client.toml` | `DA98B9BABE7B424FE64C267C785B7DBC27EB875A5FD2B1A1392F3ECE5F133C54` | `performancePreset = "STANDARD"`, `applyPresetOnLogin = false`, `enableLoginWarmupThrottle = false` (preserves player Video Settings), `managedLoadingMode = "DISABLED"`, `gateEmiRemiReadiness = false`, `gateDistantHorizonsNearbyCache = false`, `enablePressureAdaptiveLod = false`, `enableDynamicLoadSpeed = false` (matches `OptimizationsToggleService` default OFF with `enableDynamicLoadSpeed` under `[dynamic_load_speed]` for in-place launcher toggling), `enableTmrvFrameSlicing = true`, `enableEmiStuckReloadRecovery = true`, `join_gate.enabled = false` (`1.0.6` schema parity) |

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
   - For `server.properties`, merge only non-secret open-access/gameplay keys (`white-list`, `enforce-whitelist`, `pvp`, `max-players`, `view-distance`, `simulation-distance`, `level-type`) and keep host-local `rcon.password` / `server-port` managed on the host.
2. **Rollback:**
   - Restore the pre-deployment config backups and restart the server (or run `/reload` where supported).
   - For the staged J01B branch documentation itself, revert the commit on `j01a/wild-food-override` without affecting `main` or `server/`.

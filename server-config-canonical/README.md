# Canonical Server Configs (`server-config-canonical`)

Permanent version-controlled source of truth for live dedicated-server configuration (`dingbox-vps`, Minecraft 1.20.1 Forge / `v1.0.14+`).

Keeping these files in `main` prevents tuned server settings from being overwritten or drifting during modpack updates, server rebuilds, or maintenance rollouts.

## Included Files & Key Settings

| File | SHA-256 | Key Canonical Settings |
|---|---|---|
| `config/DistantHorizons.toml` | `b7efcaa82d2cb526d3eff03cccd9e35c4754d3088559933b95aeb34671e295b2` | **Server-side Distant Horizons DISABLED on live `dingbox-vps` (2026-12-23):** `DistantHorizons*.jar` moved out of `/opt/minecraft/server/mods/` to `/opt/minecraft/backups/disabled-mods/` because DH spawned 148 per-dimension background threads consuming 102–123% CPU on 6 cores (clients retain local DH). Config retained here for reference/rollback (`serverId` omitted; live `dingbox-vps` preserves `serverId = -1024908396`). |
| `config/ftbbackups2.json` | `72ba730cda052d9dee33065e8de6ab70bd2c1e97409e80f9cf777b137792de7b` | **`enabled = false`: FTB Backups is OFF** since 2026-12-23; the nightly window makes the only backup (`RELEASE_CHANNELS.md` section 3). The rest is kept for reference: `backup_cron = "0 0 4,16 * * ? *"`, `excluded` includes `"*DistantHorizons.sqlite*"` and `"*voxy*"`, `minimum_free_space = 10240`, `max_backups = 2`, `only_if_players_been_online = true`, `notify_op_only = true`, `do_not_notify = true`. |
| `config/xaero/lib/common.cfg` | `98f698d96a6d21d830a455b4ad045b70516fa63c298021742d8499e7f0366cd2` | `everyone_tracks_everyone = false` (prevents global minimap/worldmap player tracking across the server). |
| `config/dingaloos_npcs-common.toml` | `00e8acddb6e356ffbd4a8289cdb5fb041647dbc8afe7f24fac74465b0362c900` | `autoJoinOnLogin = false`, `distantNewPlayerSpawnEnabled = true`, `distantNewPlayerSpawnDistance = 10000`, `respectClimateWindow = true`, `alertAggregationPopulation = 20`, `maxMillisPerTick = 5.0`, `adaptiveSchedulerBudgetMillis = 2.5`, `territoryBaseClaims = 144` (4x base + 25% of base per joined player), `territoryClaimsPerCitizen = 8` (4x per-citizen). |
| `config/blockrunner.json` | `181a934adc9d2bf41ecb64ffeb28a8285ab5efe570fd09f8b048e91059e65ce7` | Road speed hierarchy (`v1.0.14`): paths `1.0`, hoggin/gravel `1.3`, macadam/sett/flagstones/cobbled `1.4`, concrete/asphalt/titanium concrete `1.5`. |
| `config/immersive_optimization.json` | `a34202e831cf638bfd44620ce0cbb49e2870c2e76d00afc98204797fe5c3ffe1` | `enableBlockEntities = false` (`v1.0.16` Spark perf fix: eliminates ImmersiveOptimization's per-tick block-entity throttling overhead across TFC/GTCEu/Create machines while keeping `enableEntities = true` and all other live keys preserved). |
| `config/playerrevive.json` | `d48a716f320484c12b0d6f6889909d932e28caf975fae21b8b8c8759b156c0cb` | `bleedTime = 6000` (5-minute downed bleed-out timer for `v1.0.19`, matching downed NPC revive gameplay). |
| `config/fml.toml` | `af0de8b65d5c606b9a7ac4dad3e50ada75658e66ff533271b30ba8180fa83a40` | `maxThreads = 1`: mods load one after the other. With more threads Create lost a registration (`Registry entry not present: create:cardboard`) and ModernFix changed a list that Forge was reading (`ConcurrentModificationException` in TaCZ Ammo Query and in Additional Placements): 3 of about 300 test starts failed. Server only; players' packs are not changed. |

## Non-Config Server Invariants

- **`server.properties`**: Keep `simulation-distance=8` and `view-distance=10` (do **not** lower `simulation-distance`).
- **Distant Horizons (Server-Side Disabled):** Do **not** install `DistantHorizons*.jar` in `/opt/minecraft/server/mods/` on `dingbox-vps` (archived in `/opt/minecraft/backups/disabled-mods/`); players still use Distant Horizons client-side.
- **FTB Backups 2:** off. All backups are made in the nightly window while the servers are stopped; do not add another backup time.
- **Optional Server-Side Profiler**: `spark-1.10.53-forge.jar` (MC 1.20.1 Forge, official Modrinth release, SHA-256 `eba275ba9bb0cb5b542913c3138c6eeff6a752898266d63d125d185f26ac99ed`) is deployed on `dingbox-vps` for live profiling with minimal idle overhead.

## Live VPS Deployment & Rollback (Empty-Server Window Only)

1. Confirm zero players online via RCON (`list`), then cleanly stop the server (`sudo systemctl stop minecraft`).
2. Back up live `/opt/minecraft/server/config/` to `/opt/minecraft/backups/pre-perf-maintenance-<date>/`.
3. Copy staged files from `/opt/minecraft/staging/perf-maintenance/`:
   - `DistantHorizons.toml` (which retains live `serverId = -1024908396`) -> `/opt/minecraft/server/config/DistantHorizons.toml`
   - `ftbbackups2.json` -> `/opt/minecraft/server/config/ftbbackups2.json`
   - `spark-1.10.53-forge.jar` -> `/opt/minecraft/server/mods/spark-1.10.53-forge.jar`
4. Ensure ownership `minecraft:minecraft` (`sudo chown minecraft:minecraft ...`) and start the server (`sudo systemctl start minecraft`).
5. Verify clean startup (`20.000 TPS`, `/spark health` available). Roll back by restoring the backup directory and removing `spark-1.10.53-forge.jar`.

# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.4.1

Alpha 1.4.1 delivers a targeted `NewPlayerSpawnService` hotfix (`Dingaloo's NPCs 1.0.45`) and updated 8-locale welcome chat branding on top of the full Alpha 1.4.0 milestone (30-second undoable trash slot across all container screens, per-town Alert Management, lectern-anchored scribe writing with Work vs. Cultural book focus, rebuilt 526-page Patchouli Field Guide with screen Guide buttons, TerraFirmaGreg/Firmalife facility compatibility, GTCEu EU power and scrollable 10-entry Radio/TV history in Dingaloo's Technology, localized maintenance guidance for automation wear, and client optimization updates that keep your Video Settings intact on login).

## What Changed in 1.4.1

### New-Player Distant Spawn Hotfix (`Dingaloo's NPCs 1.0.45`)

- **Migrated Save Legacy-Player Recovery (`NewPlayerSpawnData`):**
  - Servers upgraded from older saves whose spawn state had `legacySeeded=1` with an empty `legacyPlayers` list now automatically re-seed existing players from `world/playerdata/*.dat` and civic founders on startup, ensuring returning players are never relocated while brand-new players receive their own distant spawn.
- **Fresh Dedicated Server & Disabled-Config Semantics (`NewPlayerSpawnService`):**
  - On fresh dedicated servers with distant spawns enabled, the first joining player stays at world spawn and is recorded as a legacy player so subsequent new players each receive randomized `9,500–10,500`-block distant spawns (`>= 1,500` blocks apart).
  - Properly respects `distantNewPlayerSpawnEnabled = false` for shared-spawn servers while preserving bedless respawn at each assigned player's own distant spawn when enabled (without overriding custom beds or End returns).
- **Online & Offline Player/Bed Separation Exclusions:**
  - Extended distant-spawn exclusion checks to also inspect all online players' Overworld positions/beds and all offline players' saved Overworld `Pos` and `SpawnX/Y/Z` beds from `world/playerdata/*.dat`, guaranteeing `>= 1,500`-block separation even from players without a town yet.

### Branding Polish (`Modpack`)

- **Updated 8-Locale In-Game Welcome Greeting:**
  - Updated `tfg.clientmessage.welcome.1` across all 8 localized `other.json` files (`en_us`, `ja_jp`, `pl_pl`, `pt_br`, `ru_ru`, `uk_ua`, `zh_cn`, `zh_tw`) to display `"Dingaloo's Civilizations with TerraFirmaGreg-Modern"`.

## Highlights Included From Alpha 1.4.0 (For Stable Players Upgrading From `1.3.4`)

- **`Dingaloo's NPCs` (`1.0.43 -> 1.0.45`):**
  - **30-Second Inventory Trash Slot** (`Ctrl+Shift+Click`) across all container screens, cleanly avoiding open Recipe Books and non-inventory screens.
  - **Per-Town Alert Management** (`/civicui alerts` and Kingdom Management Alerts tab) with per-town Enable/Mute All, delivery preferences, and category filters.
  - **Lectern-Anchored Scribe Writing & Work vs. Cultural Book Focus** at vanilla and TerraFirmaCraft lecterns without disturbing player-placed books.
  - **Rebuilt `"Dingaloo's Mods"` Patchouli Field Guide** (11 categories, 63 entries, 526 pages) with visible screen `Guide` buttons and fixed tab/screen `GuideLinks` routing.
  - **TerraFirmaGreg & Firmalife Facility Tags**, Quarry/Pasture `StepInspector` fixes, live lesson `Z`/`B` keybinds, Job Studio `Add -> Room Take`, craftable `Information Sign`, Water Barrel `Sources` tab & dry-shore `StandingSpots` pathing, builder missing-book notices, command-only `WorldPrepOrchestrator` with `>= 85%` heap safety stop, and default-OFF 6.4 telemetry hooks.
- **`Dingaloo's Technology` (`1.0 -> 1.0.1`):**
  - Updated 7-topic built-in manual (new Computing & Networking topic, `Left Alt / Right Alt` octave controls, Sustain/Release Fade/Record docs, `Records` `?` manual button), scrollable 10-entry Radio & TV history with clickable TV archive cards, GTCEu EU cable/adjacent power (`1 EU = 4 FE`) with 20x idle pull throttling (`AdjacentPullGate`), direct Ground Relay adjacency linking, and `pianoRate` fallback fix (`32`).
- **`Dingaloo's GregTech Adjustments` (`1.0.6 -> 1.0.7`):**
  - Localized all Tier-1 degradation and automation wear/repair/cleaning actionbar messages (`en_us.json`) with proactive tool and threshold hints.
- **`Dingaloo's Optimizations` (`1.0.6 -> 1.0.7`) & Modpack:**
  - Preserved player Video Settings on login (`applyPresetOnLogin = false`, `enableLoginWarmupThrottle = false`), kept `enablePressureAdaptiveLod = true`, enabled TMRV frame slicing and EMI stuck-reload recovery, bounded `EntityTextureWarmup` tracking at 256 entities, added default-OFF `[diagnostics_64]` config section, and cleaned up optional `"Dingaloo's Mods"` FTB Quests chapters (36 craftable instruments, autonomous vs. player mine buffer clarification).

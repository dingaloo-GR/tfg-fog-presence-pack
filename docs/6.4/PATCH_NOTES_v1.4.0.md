# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.4.0

Alpha 1.4.0 delivers a major quality-of-life, documentation, and performance milestone across all four Dingaloo's mods and the modpack: a 30-second undoable trash slot in every container screen, per-town Alert Management, lectern-anchored scribe writing with Work vs. Cultural book focus, randomized distant new-player spawns, a rebuilt 526-page in-game Field Guide with screen Guide buttons, TerraFirmaGreg/Firmalife facility compatibility, GTCEu EU power and scrollable 10-entry Radio/TV history in Dingaloo's Technology, localized maintenance guidance for automation wear, and client optimization updates that keep your Video Settings intact on login.

## What Changed in 1.4.0

### New Gameplay & UI Features (`Dingaloo's NPCs`)

- **30-Second Inventory Trash Slot Across All Container Screens:**
  - Extended the undoable 30-second trash slot (`Ctrl+Shift+Click` to trash) to appear across all inventory-bearing container screens (chests, barrels, vessels, machines, and more), cleanly avoiding open Recipe Books and non-inventory screens.
- **Per-Town Alert Management & `/civicui alerts`:**
  - Added a per-town **Alerts** tab inside Kingdom Management (fully synced with `/civicui alerts`) so players can control Enable/Mute All, delivery preferences, and alert categories independently for each town.
- **Lectern-Anchored Scribe Writing & Work vs. Cultural Book Focus:**
  - Scribes now write at vanilla and TerraFirmaCraft lecterns using a dedicated writing pose and display their open book on empty stands without ever disturbing player-placed books.
  - Added a **Work vs. Cultural** book focus setting for scribes and libraries so settlements can prioritize Job and Skill Books or cultural books.
- **Randomized Distant New-Player Spawns (`1.3.5`):**
  - New players now spawn at cryptographically randomized (`SecureRandom`) distant locations with at least 1,500 blocks of separation from existing towns, territory claims, and other players, backed by upgraded spawn persistence.
- **Safe World Pre-Generation & 6.4 Server Telemetry (`1.3.5` / `6.4-perf`):**
  - Changed `WorldPrepOrchestrator` to command-triggered only (`DISABLED` by default) and added an `>= 85%` JVM heap safety stop.
  - Added default-OFF 6.4 server performance instrumentation hooks (`NpcServerMetricsBridge`, Review Center performance telemetry, and `BakeCoordinatorGate`).

### Complete In-Game Field Guide Overhaul (`Dingaloo's NPCs`)

- **Rebuilt `"Dingaloo's Mods"` Patchouli Field Guide (11 Categories, 63 Entries, 526 Pages):**
  - Reorganized the Field Guide into 10 dedicated subcategories under `"Dingaloo's Mods"`, giving every structured job wizard, all 10 land/gathering job areas, all 16 facilities, all 8 Civilization Scales, all 18+ specialist and civic roles, Technology/Computing networks, pack rules, and optimizations troubleshooting clear, accurate, dedicated chapters.
- **Visible Screen `Guide` Buttons & Fixed Routing:**
  - Added visible `Guide` buttons across management screens and fixed `GuideLinks` routing for previously unmapped side tabs, sub-tabs, Kingdom Settings/Alerts, Bank, and job setup screens so opening the guide jumps directly to the matching entry.

### Cross-Repo UX, Compatibility & Performance Fixes

- **NPCs Facility Compatibility, Job Studio & Pathing (`Dingaloo's NPCs`):**
  - **TerraFirmaGreg & Firmalife Facilities:** Facilities now recognize TFC, Firmalife, and Forge block tags (bookshelves, looms, sewing tables, lecterns, dining/cooking stations, music blocks, and town ledgers) instead of requiring vanilla-only blocks.
  - **Quarry & Pasture Controls:** Fixed `StepInspector` labels and bounds for **Pasture Herd Limit** and **Quarry Size (`4–32`)**, and added **Quarry Fixed Depth** editing.
  - **Live Lesson Keybinds & Room Take:** Bound **`Z`** (Undo) and **`B`** (Cycle Binding) in-game during live lessons, and added an **`Add -> Room Take`** button directly in Job Studio.
  - **Craftable `Information Sign`:** Added a survival crafting recipe and localized screen UI for the `Information Sign` block.
  - **Water Barrel & Bulk Binding Polish:** Added a **Sources** tab, `Save` button, and unsaved-leave guard to Water Barrel setup; bulk binding cycling now preserves per-step radii and fresh-barrel toggles.
  - **Builder Missing-Book Blockers:** Builders now report an explicit blocker notice when they do not physically carry the required `Design Book` or `Job Book`.
  - **Dry-Shore Water-Barrel Pathing (`StandingSpots`):** Close work-approach spots now require dry, safe footing so water-barrel haulers stay on solid shoreline blocks instead of stalling in water.
- **Technology Manual, Receiver History & GTCEu Power (`Dingaloo's Technology`):**
  - **Updated 7-Topic Built-In Manual:** Added a dedicated **Computing & Networking** topic, updated octave controls to **`Left Alt / Right Alt`**, documented **Sustain**, **Release Fade**, and live **Record**, removed stale placeholder descriptions, and added `?` / `Ctrl+Click` manual access to the dual-mode `Records` UI.
  - **Scrollable 10-Entry Radio & TV History:** Added scrollbars, buttons, and mouse-wheel scrolling so all 10 archived bulletins are accessible on Radio Receivers and Televisions, and made TV history sidebar cards clickable to inspect archived bulletins on screen.
  - **GTCEu EU Power & Idle Pull Throttling:** Added GTCEu EU cable and adjacent power support (`1 EU = 4 FE`) on Radio/TV Transmitters, every panel of multi-block Shared Displays, Server Racks, Wi-Fi Access Points, and Ground Relays, with adaptive 20x idle pull throttling (`AdjacentPullGate`) to reduce idle tick cost.
  - **Direct Ground Relay Adjacency & Config Fix:** Computers, Wi-Fi Access Points, Server Racks, and Shared Displays placed directly touching Regional or Backbone Ground Relays now link cleanly without needing an intermediate `Network Cable` (preserving strict 3D wireless and wired-relay rules), and fixed the `pianoRate` config fallback to `32`.
- **Localized Wear & Proactive Maintenance Guidance (`Dingaloo's GregTech Adjustments`):**
  - Migrated all Tier-1 degradation and automation wear/repair/cleaning actionbar messages to localized translation keys (`en_us.json`), adding proactive maintenance hints for exact repair tools and thresholds (Create Hammer `>0%` / Wrench `>=75%`, GT Steam Mallet `>0%` / Wrench `>=75%`, GT Electric Mallet or Soldering Iron `>0%` / Wrench `>=75%`, free Sprinkler clearing, and free Solar Panel cleaning).
- **Client Video-Settings Protection, Performance & FTB Quests Cleanup (`Dingaloo's Optimizations` & Modpack):**
  - **Video Settings Preserved on Login:** Updated shipped `config/dingaloos_optimizations-client.toml` to `applyPresetOnLogin = false` and `enableLoginWarmupThrottle = false` so render, simulation, and entity distances are no longer overwritten on login.
  - **Client Stability & 6.4 Controls:** Kept `enablePressureAdaptiveLod = true`, enabled **TMRV frame slicing** and **EMI stuck-reload recovery**, kept optional loading overlay and dynamic load-speed switches aligned with the DingBox Launcher toggle (`managedLoadingMode = "DISABLED"`, `enableDynamicLoadSpeed = false`), bounded `EntityTextureWarmup` tracking at a 256-entity cap, and added the default-OFF `[diagnostics_64]` diagnostics and adaptive Distant Horizons yield configuration section.
  - **Cleaned Optional FTB Quests:** Updated the optional `"Dingaloo's Mods"` FTB Quests chapters to reflect **36 physical craftable instruments** (28 in Dingaloo's NPCs and 8 in Dingaloo's Technology), clarified that the 3-chunk horizontal mine buffer applies only to autonomous NPC/guild mines (player-placed mines are exempt), and removed internal roadmap/milestone labels.

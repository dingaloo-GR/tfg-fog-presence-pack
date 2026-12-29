# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.3.4

Alpha 1.3.4 updates Dingaloo's NPCs to `1.0.43` and refreshes the modpack window title, taskbar icon, and in-game welcome message. Highlights include letting players place mines anywhere (keeping the 3-chunk exclusion strictly for autonomous NPC/guild mining), broader intermediate-item reuse across multi-step station jobs, full prohibited-door containment across background relocations and physical push/unstuck paths, closer work approach (~1 block) with graceful fallback, HIGH-priority-only 600-block storage scanning, and a fix for a Scale < 5 Civic UI crash.

## What Changed in 1.3.4

- **Player Mine Placement Anywhere (3-Chunk Buffer Strictly Autonomous):**
  - Players can now place and excavate mines anywhere — including directly adjacent to player structures, beds, chests, desks, or other mines — while keeping foreign-kingdom claim protection and `CollapseSafetyGuard` cave-in safety enforced.
  - Autonomous NPC and Guild mine establishment continues to respect the 3-chunk clearance from player structures and existing mines.
- **Broader Intermediate-Item Reuse Across Station & Partial-Batch Jobs (`UseStorageFirst`, `Work`):**
  - Expanded default intermediate reuse beyond basic crafting to cover station, machine, and gathering workflows (such as Quern, Anvil, Artisan Table, Barrel, and Smithing chains), skipping entire upstream station sub-chains when the intermediate output is already carried or in storage.
  - Added partial-batch reuse for `up_to` downstream steps (e.g., using 3 already-carried grain instead of restarting at Step 0 for a full batch) and included job-referenced non-station storage containers alongside marked settler storage.
  - Final job outputs remain `OFF` by default so finished products in storage never falsely satisfy a production job.
- **Prohibited-Door Containment & Background-Relocation Hardening (`ProhibitedDoors`, `BodyManager`, `CaveIns`, `EntityBody`):**
  - Restricted `BodyManager.roomAround()` materialization/relocation and reduced-mode `CaveIns.digOut()` to a bounded local walkable BFS that never crosses walls, closed doors, or prohibited doors (even open ones) and never enters blocked rooms from outside.
  - Hardened bed relocations (`bedNear`, `SkipProcessor`), physical unstuck paths (`getOutOfWall`, `recoverFromFenceSpin`, `besidePerch`), crowd/player pushes (`NpcEntity.push`/`makeRoom`, `NpcNavigation.isCrowdWalkable`), and unloaded-chunk `Route.isBlocked()` checks against prohibited doors.
- **Close Work Approach with Graceful Fallback (`CloseWorkApproach`, `StandingSpots`, `Walker`):**
  - Settlers now default to walking within ~1 block of the block/station/chest/crop they are working on before beginning work, while preserving existing maximum reach (`maxRange`) unchanged.
  - If getting closer is obstructed or takes more than 1.5 seconds once already inside `maxRange`, settlers immediately stop trying to get closer and start working from where they stand with zero oscillation.
- **6.2 Storage Priority Refinement (`StoragePriority`, `SupplyService`, `BookService`):**
  - Scoped the extended 600-block storage priority pull strictly to `HIGH` priority containers while keeping `MEDIUM` and `LOW` containers within normal supply reach (`MEDIUM` filled before `LOW`).
- **Civic UI Stability Fix (`CivicUiService`):**
  - Fixed a live `NullPointerException` when opening Government or Diplomacy screens in countries below Scale 5 (before a Constitution exists).
- **Pack Branding & Welcome Message Refresh (`modpack`):**
  - Updated the Minecraft game window title to **`Dingaloo's Civilization with TerraFirmaGreg-Modern`**.
  - Replaced the game window and taskbar icons (`16x16`, `32x32`, `64x64`, `128x128`, and `macOS.icns`) with the approved DingBox Games `"Hearth in the Cog"` pack icon.
  - Updated the in-game welcome chat greeting across all 8 supported locales to **`Welcome to Dingaloo's Civilization by DingBox Games.`** while referring to TerraFirmaGreg's wiki and offline guides in the third person (preserving all clickable links).
- **Mod & Launcher versions:**
  - `dingaloos_npcs`: `1.0.42` -> **`1.0.43`**
  - `dingaloos_gregtech_adjustments`: `1.0.6` (unchanged)
  - `dingaloos_optimizations`: `1.0.6` (unchanged)
  - `dingaloos_technology`: `1.0.0` (unchanged)
  - `DingBoxLauncher`: `1.1.13` (unchanged)

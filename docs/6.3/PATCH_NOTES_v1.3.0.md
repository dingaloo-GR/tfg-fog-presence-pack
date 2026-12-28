# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.3.0

Alpha 1.3.0 updates Dingaloo's NPCs to `1.0.41` with the complete DingBox 6.3 Gameplay Quality & Accessibility + 6.3.1 Guild-Tailored UX milestone: 36 physical craftable/playable musical instruments, a complete in-game "Dingaloo's Mods" Field Guide, simulation physical-vs-reduced parity & handoff integrity, lifetime nutrition/health & medical guilds, Guild-Tailored UX with experiential crop-season memory and autonomous Woodcutting groves, physical 5-demo leader peer teaching, context-aware Organizers with Pass-2 priority cleanup, library-based Scribe assignment, dense grove sapling planting, dedicated guild leaders with slow idle hiring, and whole-pack stow with autonomous Guild Leader log-storage discovery.

## What Changed in 1.3.0

- **Whole-Pack Inventory Stow & Guild Leader Autonomous Log Storage (Live Unstable Fix):**
  - Added once-daily evening/shift-end and off-duty high-fill whole-pack stow windows (strictly preserving `OwnGear`, worn armor, personal `VESSEL`/`FLASK`, combat/survival kit, and active job inputs).
  - Routed TFC `VERY_LARGE` logs cleanly through `OrgStow` and real TFC log-pile delivery (`PileStow`) across `MorningStowDrive`, `TidyDrive`, and `Unloading`, recognizing `STANDING_AUTO` Woodcutting guild products even with zero explicit targets.
  - Active Guild Leaders with missing or full guild storage now autonomously establish a clear `5x5` guild stacking area for pileable goods (such as TFC logs), bind an open settlement chest, or craft and place a real chest from non-`OwnGear` materials (1:1 conservation, zero conjuring).
- **Guild-Tailored UX, Flexible Log Goals & Experiential Farming (`6.3` / `6.3.1`):**
  - Tailored `Manager's Desk` profiles across all 13 trades (`STANDING_AUTO` for Woodcutting, Farming, Mining, Hunting — no mandatory goals required; `QUOTA_DRIVEN` for Smithing, Crafting, Cooking; `OPERATIONAL` for Building, Service, Scouting, Culture, Coordination, and Scale-2 Doctors).
  - Added 1-click `#tag` stock presets (`+ Any Logs`, `+ Hardwood`, `+ Softwood`, `+ Any Crops`, `+ Any Ore`) and `Stop at cap` toggle, plus dynamic `Farming` sub-profiles (`Fields & Orchards`, `Pastures`, `Mixed`) with inline `[Crop plan (optional)...]` and `[Herd limit...]` controls.
  - Added non-omniscient per-NPC experiential `CropMemory`: farmers learn viable vs frost-killed crop months from observed harvests and dead crops (prioritizing dead-crop clearing before sowing), share learned crop knowledge with co-workers, and obey Priority-1 explicit player crop plans.
  - Added in-world autonomous Woodcutting grove establishment (leader physically walks to `ManagerDeskBlock` to register known woodland `>= 6 chunks` from player builds) and dense grove sapling planting from real storage (`3`-block trunk spacing, prioritizing guild wood targets).
- **Leader Peer Teaching, Dedicated Guild Leaders & Slow Opportunistic Idle Hiring (`6.3.1`):**
  - Re-enabled physical 5-demonstration leader-to-settler skill teaching at real guild sites using real tools from storage when no `Job Book` is available.
  - Enforced the dedicated Guild Leader invariant (promotion clears outside manual/other-guild jobs; external manual/organizer/scribe assignments are refused on active leaders while regular workers remain free to hold multiple jobs) and added slow rate-limited opportunistic idle-worker hiring (at most 1 hire/day/guild, preferring unemployed then `>= 60%` observed-idle multi-job settlers).
- **Context-Aware Organizer Scope & Pass-2 Priority Cleanup (`6.3.1`):**
  - Scale-aware Organizer assignment (`General Organizer` at Scale 1; `General` or specific `Guild` at Scale 2–5; `General`, `Guild`, or `Business` at Scale 6+), plus physical Pass-2 cleanup moving misplaced items to the highest-priority allowed chest (`High -> Medium -> Low`).
- **Library-Based Scribe Assignment (`6.3.1`):**
  - Decoupled scribes from bed-proximity lecterns: scribes auto-assign to any recognized Library facility with a lectern, or can be assigned manually via Scribe dialogue (`Assign library`) or automatically staffed by NPC leadership.
- **36 Physical Craftable/Playable Instruments, Zero-Placeholder Audio & 3D Artifacts (`6.3`):**
  - Added 28 new physical instruments in `dingaloos_npcs` (16 held items + 12 placed stage blocks) alongside 8 companion `dingaloos_technology` instruments (36/36 physical, 28/28 TFG-native survival recipes, 238 calibrated MIT DSP multisamples, 0 vanilla `note_block` placeholders), `PhysicalInstrumentPlayScreen`, and 3D `ArtifactRenderer`.
- **Simulation Integrity, Food/Health/Preferences, Moving-Frame Jobs & Complete Field Guide (`6.3`):**
  - Added `SimAuthorityGuard` and atomic physical-vs-reduced handoffs (verified 0 violations across 1,008,999 real-time ticks), monotonic biological-age longevity with lifetime nutrition & Scale-2 `MEDICAL` guilds/checkups, step-aware `JobPreferenceFit`, `TransportRouteStopAdapter` + `CoordinateFrame62Bridge` (6.2 moving vessel frames), 73/73 contextual `Home` UI screens on dedicated `Quality63Net`, and the complete 48-entry `"Dingaloo's Mods"` Patchouli Field Guide.
- **Mod & Launcher versions:**
  - `dingaloos_npcs`: `1.0.22` -> **`1.0.41`**
  - `dingaloos_gregtech_adjustments`: `1.0.6` (unchanged)
  - `dingaloos_optimizations`: `1.0.6` (unchanged)
  - `dingaloos_technology`: `1.0.0` (unchanged)
  - `DingBoxLauncher`: `1.1.13` (unchanged)

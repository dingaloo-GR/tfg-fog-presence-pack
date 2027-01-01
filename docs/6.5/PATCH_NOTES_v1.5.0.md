# Dingaloo's Civilizations with TerraFirmaGreg-Modern — Alpha 1.5.0

Alpha 1.5.0 delivers the **DingBox 6.5 Transportation & Logistics Expansion** alongside major quality-of-life improvements, deep server and client performance optimizations, zero-lag Distant Horizons hardening, and refreshed DingBox Games branding. Updating `dingaloos_npcs` to `1.0.46`, `dingaloos_optimizations` to `1.0.8`, and `DingBoxLauncher` to `1.1.14`, this release introduces full native vehicle operations across all 14 applicable pack vehicle classes (including autonomous NPC road, water, rail, fixed-wing aircraft, and VTOL rotorcraft services), the Scale 3 Pathfinder profession and Transportation Ledger, multimodal door-to-door travel and freight chains, a 5-tier road surface speed hierarchy, domesticated animal aging/wear/care and lawful funeral disposal, strict stranger-spawn eligibility gating, and major tick-time and frame-pacing optimizations.

## What Changed in 1.5.0

### DingBox 6.5 — Transportation & Logistics Expansion (`Dingaloo's NPCs`)

- **Full Native Vehicle Operations Across All 14 Applicable Pack Classes (Zero Invented Physics):**
  - **Mounts & Carts:** Native TerraFirmaCraft Riding Horses, Donkeys, and Mules (with sliced 15-slot saddlebag freight and `horsescanswim` water crossings) plus Astikor Supply Carts (54 cargo slots) and Animal Carts (2 booked passengers), preserving the authoritative 25,000-block `Tier1DegradationHandler` wear counter with 75%/90% maintenance alerts.
  - **Watercraft:** Native FirmaCiv Kayaks and Dugout Canoes plus AlekiShips Rowboats and Sloops, supporting oars/paddles vs. wind-driven sails, anchor windlasses, mooring cleats, and block cargo compartments.
  - **Rail Backbone:** Native Minecarts, Create Minecart Contraptions, Steam 'n' Rails Handcars, and **Create Trains** enabled by default with dynamic placed `#create:seats` counts (separate `OPERATOR` / `CREW` / `PASSENGER` allocations), mandatory `realisticTrains` fuel, native `track_signal` obedience, `PortableStorageInterface` freight, and company rail track leasing while keeping public roads open.
  - **Full Autonomous Immersive Vehicles (MTS) Fleet:** Complete NPC-operated road vehicles (cars, trucks, buses) with hitched trailers, powered motorized boats, fixed-wing aircraft (7-phase physical runway takeoff, cruise, approach, flare landing, parking, and weather/obstruction abort/diversion), and rotorcraft/helicopters (genuine VTOL lift, hover-hold alignment, and vertical LZ touchdown) — zero player-pilot fallback and 100% ARR-compliant reflection interop.
- **Scale 3 Pathfinder Profession, Empirical Surveys & Transportation Ledger:**
  - Unlocks the **Pathfinder** profession, 5-demonstration Route Planning skill, Pathfinder Guild, and pathfinding companies at **Scale 3**, featuring a shared national/town **Transportation Ledger** (`TRANSPORT` tab) with non-omniscient paper courier relay early, digital sync later, and explicit staleness/uncertainty indicators.
  - Adds recurring route demand triggers (~300 blocks), up to 3 concurrent pathfinders per route exploring disjoint deviations with multi-funder co-funding, empirical 3-traversal physical measurement loops persisted in `RouteCache`, vehicle-class route qualification (walking surveys never auto-qualify carts, trucks, boats, or aircraft), and **demand-only** infrastructure proposals (roads, bridges, tunnels, lighting, walls/fences — zero autonomous terrain edits) with post-construction re-survey.
- **Multimodal Door-to-Door Travel, Teaching, Stops & Freight Chains:**
  - Universal Scale 0+ direct A-to-B walking and automatic accessible shore boat/ferry seeking without requiring pathfinders or route books.
  - Mode-specific 5-demonstration vehicle teaching (no universal unlock) with both 2-seat ride-along recording and single-seat semantic book / observable training via `ThisPlaceScreen`, plus open-space stops/berths/docks/runways with on-demand `StopMarkerOverlay65` wireframes (no compulsory buildings).
  - Multimodal door-to-door trip planning (walk + wait + ride + transfer + final walk, fare, safety, reliability, missed-connection recovery), local deadlock-free traffic clearance/yielding, communal guild vs. commercial company fares, and Freight & Organizer extensions (source/destination item & `#tag` filters, stock floors/ceilings, per-trip limits, `SCHEDULED` / `FULL_LOAD` / `HYBRID_FULL_OR_TIMEOUT` / `ON_DEMAND` dispatch, multi-stop & multi-leg transfer storage, and blocked-route fallback to other work).
- **Physical Identity, `SimAuthorityGuard` Handoff & 5-Tier Road Speed Hierarchy:**
  - Bound `VehicleAuthority65` and `SimAuthoritySeam65` into `SimAuthorityGuard` (`v0.192`) for single-executor physical<->reduced handoff across all 4 mediums — eliminating off-line snap teleports, 48-block unobserved reset teleports, water/rail/air bed fallbacks, transient trip/fare loss, forced dismount on valid signal/stop dwell, and blanket non-player passenger eviction (bounded `<= 4` chunk tickets per service; stuck vehicles stay physically placed as `INDISPOSED_STUCK`).
  - Reconciled the approved **5-tier road surface speed hierarchy** (**`1.00`** ordinary ground / **`1.20`** worn trail / **`1.30`** gravel / **`1.40`** stone-cobbled / **`1.50`** advanced paved) consistently across players, NPCs, mounts, carts, MTS road vehicles, and reduced simulation with zero `BlockRunner` double-scaling (water/rail/air remain `1.00`).
- **Domesticated Animal Aging, 70/30 Wear, Remains & Lawful Funeral Disposal:**
  - Multi-year calendar-relative domesticated animal aging (`JUVENILE -> ADULT -> OLD_ADULT -> ELDERLY -> natural death`, wild animals strictly excluded) honoring `enableTimeStopWhenServerEmpty`, immutable across release/retame/stabling/chunk unload, reconciled with TFC's 60-use penalty, and paired with subtle non-particle coat-wash aging visuals (`AnimalAgingVisuals65`).
  - Tunable **70/30 recoverable/permanent wear** slowed and recovered (recoverable portion only) by real food, rest, water, craftable **`Grooming Brush`** care, and ARR-safe `tfcgroomer` (`ForgeCapabilities.ITEM_HANDLER`) integration, with workload rotation, light duty, retirement (no forced age slaughter), and breeding replacement.
  - All confirmed dead domesticated animals — including unnamed culled livestock — leave physical recognizable remains alongside exact-once native drops, supporting named grave history and lawful non-burial physical disposal for both humans and animals via **Funeral Pyre** (early) and **Crematorium** (later, more fuel-efficient) with hard server-side safety guards strictly refusing living, downed, or revivable NPCs.
- **UI, Field Guide & Original Art Assets:**
  - Added 7 `KitScreen`-compliant (`320x240` floor, controller-ready, non-color-only) transport, animal care, and funeral UIs/HUDs, 9 final original PNG assets (items, blocks, hatched/solid wear bar, icons `55–68`), and 6 new/updated Patchouli Field Guide chapters (`pathfinders`, `animal_care`, `funerals_pyres`, `transport`, `postal_logistics`, `relationships`) with `GuideLinks` routing.

### Additional Quality-of-Life & Bug Fixes (`Dingaloo's NPCs`)

- **Stranger Spawn Eligibility Gate (`StrangerSpawnGate`, `PopulationService`):**
  - Strangers will no longer spawn or relocate near any player unless the player belongs to an established kingdom with a physically placed **Kingdom Ledger**, an established town with a physically placed **Town Ledger**, and at least one ready unassigned settler bed located **within that kingdom's claimed borders**.
- **Clickable Family Tree Skills & Known Jobs Detail:**
  - Clicking entries in the Family Tree now opens detailed skills-at-death and known-jobs history for citizens and ancestors.
- **Colonist Rain Drinking:**
  - Settlers exposed to active rainfall can now satisfy thirst directly from clean rainwater when drinking water is needed outdoors.
- **Remote Map Chunk Claiming:**
  - Authorized players can claim chunks remotely via the map interface once their Kingdom and Town Ledgers are physically placed.
- **Town Ledger Read-Only Workers Directory:**
  - Added a read-only **Workers** directory tab inside the Town Ledger listing every town worker's assigned jobs and current status.
- **Vertical Quarry & Tunnel Mine `"Collect raw stone"` Mode:**
  - Added a `"Collect raw stone"` toggle for Vertical Quarries and Tunnel Mines that performs genuine TerraFirmaCraft 6-sided stone isolation to harvest intact raw stone blocks cleanly.
- **Quarry Stair-Block Fetch Pathing Fix:**
  - Resolved quarry stair-block fetch `NO_PATH` stalls, trap-recovery handoffs, and batch fetch sizing so quarry stairs build reliably without stranding workers.
- **Consolidated Expandable Job Lists, Location Deduplication & Xaero Map Job Locator:**
  - Deduplicated location-based jobs, grouped job lists into clean expandable sections, and added a direct Xaero World Map job locator pin.

### Performance & Zero-Lag Distant Horizons Hardening (`Dingaloo's NPCs` & `Dingaloo's Optimizations`)

- **Server & Client Performance Overhaul (`Dingaloo's NPCs`):**
  - Delivered a **48x Vertical Quarry survey speedup** via hotpath memoization alongside second-pass optimizations across survival, water, rain, animal, wellbeing, economy, and organizer loops.
  - Eliminated server-tick lag spikes with a shared `ContainerIndex` chunk-scan cooldown, a `2.0 ms` `Simulation` periodic service tick budget, loom recipe caching, and modulo ticking stagger.
  - Completed a deep `Alpha 1.2.3`-vs-current regression sweep across **26 server and client files**, eliminating tick-time and frame-pacing regressions introduced since `1.2.3`.
- **Zero-Lag Distant Horizons Hardening (`Dingaloo's Optimizations 1.0.8`):**
  - Wired `ServerDhThrottleController` onto `ServerTickEvent` (1 Hz, O(1) fast-exit when disabled or DH absent) and enabled `enableServerDhThrottle = true` by default: whenever players are online, DH is clamped to `1` thread, low runtime ratio (`<= 0.05–0.10`), and `enableDistantWorldGeneration = false` (serving pre-built LODs only), with live **MSPT backpressure** dropping runtime ratio to `0.01` when `p95 > 35 ms` or a tick spikes `> 120 ms` until `p95 < 25 ms` holds for `10 s`. Idle single-worker generation runs only after `>= 5 min` with `0` players and pauses immediately on join, restoring cleanly via `clearValue()` on shutdown.
  - Enabled client **`enableDhAdaptiveYield = true`** by default so `DhAdaptiveYieldController` actively yields DH LOD work during real frame-time hitches to protect 60 FPS pacing.
  - Staged a hardened canonical `server-DistantHorizons.toml` (`numberOfThreads=1`, `threadRunTimeRatio="0.10"`, `threadPriority=1`, `enableDistantGeneration=false`, `enableRealTimeUpdates=false`, `syncOnLoadRateLimit=2`, `playerBandwidthLimit=125`, `globalBandwidthLimit=250`) ready whenever server-side DH is re-enabled.

### Pack Branding & Launcher (`modpack` & `DingBoxLauncher`)

- **DingBox Games Launcher `1.1.14`:** Updated the launcher artwork with the new DingBox Games logo and 7-size `dingbox-icon.ico`.
- **8-Locale Welcome Greeting Refresh:** Updated the in-game welcome greeting across all 8 supported locales (`en_us`, `ja_jp`, `pl_pl`, `pt_br`, `ru_ru`, `uk_ua`, `zh_cn`, `zh_tw`) to **`"Dingaloo's Civilizations with TerraFirmaGreg-Modern"`**.

### Mod & Launcher Versions

- `dingaloos_npcs`: `1.0.44` -> **`1.0.46`**
- `dingaloos_optimizations`: `1.0.7` -> **`1.0.8`**
- `dingaloos_gregtech_adjustments`: `1.0.7` (unchanged)
- `dingaloos_technology`: `1.0.1` (unchanged)
- `DingBoxLauncher`: `1.1.13` -> **`1.1.14`**

---

## Unstable `v1.5.0` Local Staging Runbook (Maintainers Only — Pre-Deploy)

> **STRICT GUARDRAIL:** Local staging only. Do **NOT** pass `--execute` to `github`, `live`, or `cf-*`, and do **NOT** push to remotes or deploy to live VPS / CurseForge until qualification and explicit owner authorization are complete.

1. **Candidate Artifacts & Hanging-Branch Disposition:**
   - **Included:** `dingaloos_npcs-1.0.46.jar` (built from `6.5-worktrees/npcs-6.5` `feat/6.5-transport`, incorporating the 2 testmod-only `feat/6.1.1` soak fixes if cleanly cherry-picked), `dingaloos_optimizations-1.0.8.jar` (built from `6.5-worktrees/optimizations-6.5` `feat/6.5-dh-hardening`), `DingBoxLauncher.exe` (`1.1.14`).
   - **Already Merged / Skipped:** `feat/6.2-foundation` (`3f519816`, already on `main` as `1cef208d`), `6.3` / `1.3.*` / `1.4.*` / `6.4` (`0` commits ahead of `main`).
   - **Out of Scope (DO NOT PULL):** `feat/6.6-vehicles` (`6f1659cc`, `f954c21c`).
2. **Convergence & Modpack Preparation (Once Main Merges Are Authorized):**
   - Merge `feat/6.5-transport` -> `dingaloos-npcs` `main` (`1.0.46`) and `feat/6.5-dh-hardening` -> `dingaloos-optimizations` `main` (`1.0.8`).
   - Review/commit pending `modpack/repo` changes: 8-locale `"Dingaloo's Civilizations with TerraFirmaGreg-Modern"` `other.json` greeting + branding icons, verify `feat/1.4.1-ux-fixes` (`a0f22e5`), apply `docs/6.5/staged-patches/blockrunner_65_convergence.json` to `server-config-canonical/config/blockrunner.json` and `versioned-overrides/road-speed-hierarchy/config/blockrunner.json` (adding `config/blockrunner.json` to `release/config.json` `expected_changes`), update `release/config.json` `base` -> `v1.4.0` and `release.version` -> `"1.5.0"`, and copy `PATCH_NOTES_v1.5.0.md` to `modpack/repo/docs/6.5/PATCH_NOTES_v1.5.0.md` (stripping this internal runbook section for public player notes).
   - Keep `docs/6.5/server-DistantHorizons.toml` staged unless server-side `DistantHorizons` jar re-enablement is explicitly authorized.
3. **Local Unstable Package Staging Commands (Run inside `modpack/repo`):**
   ```powershell
   python release/release.py record-versions --version 1.5.0 --launcher-exe ..\launcher\dist\DingBoxLauncher.exe --reason "Alpha 1.5.0 (6.5 Transportation & Logistics)" --write
   # Commit updated versioning/versions.json locally
   python release/release.py preflight --version 1.5.0 --launcher-exe ..\launcher\dist\DingBoxLauncher.exe --notes docs\6.5\PATCH_NOTES_v1.5.0.md
   python release/release.py stage     --version 1.5.0 --launcher-exe ..\launcher\dist\DingBoxLauncher.exe --notes docs\6.5\PATCH_NOTES_v1.5.0.md
   python release/release.py check     --version 1.5.0
   ```
   - Produces local candidate assets in `modpack/repo/release/out/v1.5.0/assets/` with zero live/remote mutation.
4. **Post-Staging Gates (Before Any Live Unstable Deploy or Stable Promotion):**
   - Execute owner-authorized cloud qualification (`docs/6.5/65_qualification_schedule.md`) and `~03:00 ET` local GPU-client benchmark + recording windows -> `>= 24h` ordinary Unstable observation (`soak_watch.py`) -> explicit owner **Approve** -> `03:00 ET` Stable window & mandatory CurseForge `alpha -> beta` parity (`RELEASE_CHANNELS.md` R1–R12).

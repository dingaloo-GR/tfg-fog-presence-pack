# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.2.2

Alpha 1.2.2 updates Dingaloo's NPCs to `1.0.21` with an O(1) sealed-barrel and stockpile-quota server performance fix, Gathering & Woodcutting Guild UX improvements, and benchmark harness fixes.

## What Changed in 1.2.2

- **Server TPS & sealed-barrel performance fix (`dingaloos_npcs 1.0.21`):**
  - Replaced repeated TFC `SealedBarrelRecipe` recipe-manager scans in `Seals` with an O(1) cached/direct `BarrelBlockEntity` lookup, eliminating tick spikes when settlers scan storage near sealed barrels.
  - Added short-lived per-spec stockpile quota caching and invalidation in `JobService` / `StockpileQuota` / `ContainerIndex` to prevent redundant container scans across idle/working settlers.
- **Gathering & Woodcutting Guild UX (Part A):**
  - Exposed real grove/orchard/field outputs (`guildOutputs`) so Gathering and Woodcutting guilds cleanly derive and display their produced logs, fruits, and crops in the Guild Desk (`MakesPage`, `OverviewPage`, `ChestsPage`, `PlaceHeader`) and daily planner (`DailyPlannerService`).
- **Benchmark harness fixes:**
  - Fixed `BenchMoney`, `BenchJobs`, and `tools/bench.py` for clean `B-LIVE` soak measurement.
- **Mod & Launcher versions:**
  - `dingaloos_npcs`: `1.0.20` -> **`1.0.21`**
  - `dingaloos_gregtech_adjustments`: `1.0.6` (unchanged)
  - `dingaloos_optimizations`: `1.0.6` (unchanged)
  - `dingaloos_technology`: `1.0.0` (unchanged)
  - `DingBoxLauncher`: `1.1.13` (unchanged)

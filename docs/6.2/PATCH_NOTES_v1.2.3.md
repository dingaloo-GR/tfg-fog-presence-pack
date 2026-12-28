# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.2.3

Alpha 1.2.3 updates Dingaloo's NPCs to `1.0.22` with Storage Priority (`High` / `Medium` / `Low`), a two-layer unsealed barrel-deposit lockdown, debounced block-change performance optimizations, and benchmark bookkeeping fixes.

## What Changed in 1.2.3

- **Storage Priority (`High` / `Medium` / `Low`, 600-block deposit range):**
  - Marked containers and racks now support a per-container deposit priority (`High`, `Medium` default, `Low`) configurable directly in `FilterScreen` and `RackScreen` and displayed in `StorageButton` and Jade tooltips.
  - Settler deposit pickers (`SupplyService`, `OrgStores`, `ContainerBindingResolver`, yard/pit/kiln/water-barrel jobs, transport stop storage, and book storage) fill `High` containers first, then `Medium`, then `Low` within 600 blocks, falling back cleanly when higher-priority containers are full or reject the item.
- **Two-layer unsealed barrel-deposit lockdown:**
  - General item storage, morning stow, tidy, pickup, and yard/freight deposits never select TFC barrels (even allowlisted or `High`-priority barrels), backed by a `PutAdapter` execution-time guard (`general_storage=true`), while preserving explicit barrel recipes, fluid tasks, fresh-barrel allocation, and explicitly mapped Organizer barrel rules.
- **Debounced/paced block-change optimizations:**
  - Debounced and paced block-change re-evaluation in `ProhibitedDoors`, `GuildHouseService`, and `TerritoryClaimService` (with immediate desk/ledger removal and zero unnecessary `SavedData` dirtying on natural terrain breaks).
- **Benchmark harness fix:**
  - Fixed `BenchTown.shop()` bookkeeping.
- **Mod & Launcher versions:**
  - `dingaloos_npcs`: `1.0.21` -> **`1.0.22`**
  - `dingaloos_gregtech_adjustments`: `1.0.6` (unchanged)
  - `dingaloos_optimizations`: `1.0.6` (unchanged)
  - `dingaloos_technology`: `1.0.0` (unchanged)
  - `DingBoxLauncher`: `1.1.13` (unchanged)

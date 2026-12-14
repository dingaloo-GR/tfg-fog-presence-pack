# 4U-LOOT-001 — Lootr Removal & Static Wooden Structure Chests (`DEC-LOOT-001` Option A)

## Summary

Implements `4U-LOOT-001` (`DEC-LOOT-001` Option A) on top of **`TerraFirmaGreg-Modern 0.13.21`** (`151dec3267870115da2d5fd0356741b88f9e2dac`, Serverpack SHA-256 `f6cd644d71593695c9d3d8082f8515b4afd19ee52717954b94cfb82f2568dfff`):

1. **Removed Lootr Mod & Configs:**
   - Removed `mods/lootr-forge-1.20-0.7.35.94.jar`
   - Removed `config/lootr-common.toml` and `config/lootr-client.toml`
2. **Patched KubeJS Scripts (`4` files) & Configs (`4` files):**
   - `kubejs/server_scripts/main_server_script.js`: removed `registerLootrLoots(event)`
   - Removed `kubejs/server_scripts/lootr/loot.js`
   - `kubejs/server_scripts/minecraft/loot.js`: removed `lootr:chests/elytra` modifier
   - `kubejs/server_scripts/tfg/worldgen/tags.general_worldgen.js`: removed 4 `lootr:lootr_chest` tag lines
   - `config/gtceuterminals.yaml`: removed `- lootr:lootr_chest` from schematic & dismantler blacklists
   - `config/ali/ali_common.json`: changed `ali:chest_loot` icon from `lootr:lootr_chest` to `tfc:wood/chest/oak`
   - `config/jade/plugins.json` & `config/jade/sort-order.json`: removed `jadeaddons.lootr` and `lootr` entries
   - Added `kubejs/server_scripts/tfg_static_loot_chest_safeguard.js` (startup safeguard checking `Platform.isLoaded('lootr')` and logging `4U-LOOT-001` enforcement alongside `dingaloos_gregtech_adjustments`'s `StaticStructureLootChestGuard`).
3. **Deterministic Structure `.nbt` Template Rewrite (`tools/rewrite_lootr_templates.py`):**
   - Scanned all **`514`** `.nbt` files under `kubejs/data/`.
   - Rewrote all **`92`** structure templates containing `lootr:lootr_chest` (**`123`** total chest placements across 24 loot tables: `86` with BE `lootr:lootr_chest` + `37` Bastion placements with BE `minecraft:chest`), replacing palette block `lootr:lootr_chest` with `tfc:wood/chest/oak` and BE ID with `tfc:chest`, preserving `facing`/`type`/`waterlogged` and exact `LootTable`/`LootTableSeed` NBT verbatim.
   - Verified **`0`** remaining `lootr:*` hits across all `514` `.nbt` files and **`0`** changes on second `--apply` pass (100% idempotent). Full per-file SHA-256 audit recorded in `lootr_template_rewrite_manifest.json`.

## Reproducing / Verifying on Any Fresh `0.13.21` Extraction

```powershell
python tools\rewrite_lootr_templates.py --root <pack>\kubejs\data --apply
python tools\rewrite_lootr_templates.py --root <pack>\kubejs\data --verify
```

## Rollback

Restore `mods/lootr-forge-1.20-0.7.35.94.jar`, `config/lootr-{common,client}.toml`, stock `0.13.21` KubeJS/config files, and the original 92 `.nbt` templates from the verified `TerraFirmaGreg-Modern-0.13.21-serverpack.zip`.

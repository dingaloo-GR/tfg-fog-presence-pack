# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.2.1 (Hotfix)

Alpha 1.2.1 is a hotfix restoring the KubeJS `main_server_script.js` override to the exact TFG `0.13.21-fp.16` version so all TerraFirmaCraft, TerraFirmaGreg, and Immersive Vehicles recipes and quern/crafting interactions load cleanly with zero KubeJS errors.

## What Changed in 1.2.1

- **Restored `kubejs/server_scripts/main_server_script.js`:** Reverted commit `43267b3e` so `TFCEvents.data` and `ServerEvents.recipes` match the live TFG `0.13.21-fp.16` script set (`registerImmersiveVehicles*`) and no longer abort on undefined helper names.
- **Mod jars unchanged from Alpha 1.2.0:**
  - `dingaloos_npcs` `1.0.20`
  - `dingaloos_gregtech_adjustments` `1.0.6`
  - `dingaloos_optimizations` `1.0.6`
  - `dingaloos_technology` `1.0.0`
  - `DingBoxLauncher` `1.1.13`

# FTB Xaero Compat Removal & FTB Chunks Disablement (`ftbchunks-removal`)

Removes **FTB Xaero Compat** (CurseForge `1357724`, file `9387327`) from **Dingaloo's Civilization with TerraFirmaGreg-Modern `0.13.21`** so Xaero's World Map has zero FTB Chunks overlays or FTB claim buttons, while retaining **FTB Chunks (Forge)** (CurseForge `314906`, file `10218557`) for `TerraFirmaGreg-Core-Modern-0.9.34.jar` (`ServerTickHandlerMixin` unconditionally references `dev.ftb.mods.ftbchunks.api.FTBChunksAPI` at Forge `COMMON_SETUP`) and disabling FTB Chunks 100% via world config:

- Removed: `ftbxaerocompat` (`1357724`, file `9387327`).
- Retained (disabled via config): `ftbchunks` (`314906`, file `10218557`).
- Preserved: `ftbteams`, `ftbquests`, `ftblibrary`, `ftbranks`, `ftbessentials`, `ftbbackups2`, `xaerominimap`, `xaeroworldmap`.

## Included Overrides

- `defaultconfigs/ftbchunks-world.snbt`: disables FTB Chunks claiming, force-loading, land protection, and minimap while preserving all baseline SNBT keys:
  - `disable_protection: true`
  - `max_claimed_chunks: 0`
  - `max_force_loaded_chunks: 0`
  - `claim_dimension_blacklist: ["*"]`
  - `force_disable_minimap: true`
- `config/ftbquests/quests/chapters/tips__transportation.snbt`: replaces `"ftbchunks:textures/faces/minecraft/horse.png"` on the Equines observation task (`39B185B16CC5E612`) with `"minecraft:saddle"`.
- `config/fancymenu/options.txt`: `default_gui_scale` from `3` to `-1` (off). On the first start of a profile FancyMenu set this scale and saved `options.txt` before the modded keys were loaded. In a profile made from copied settings (the launcher's Unstable profile) that reset 27 keys to their mods' own defaults, and `M` opened FTB Chunks' map instead of Xaero's World Map. New players still get scale 3 from `config/defaultoptions/options.txt`. The rest is the file as FancyMenu 3.11.1 completes it, so the launcher does not see a changed file after every start.

## Instance / Server Cleanup Notes

- On existing instances/servers, remove any leftover `ftbxaerocompat-*.jar`, ensure `ftb-chunks-forge-*.jar` is present, and apply `defaultconfigs/ftbchunks-world.snbt` (and `world/serverconfig/ftbchunks-world.snbt` for existing worlds).

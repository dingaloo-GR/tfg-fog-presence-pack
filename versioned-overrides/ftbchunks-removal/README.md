# FTB Chunks & FTB Xaero Compat Removal (`ftbchunks-removal`)

Removes **FTB Chunks (Forge)** (CurseForge `314906`, file `10218557`) and **FTB Xaero Compat** (CurseForge `1357724`, file `9387327`) from **Dingaloo's NPCs in TerraFirmaGreg `0.13.21`** while keeping all companion FTB and Xaero mods intact:

- Preserved: `ftbteams`, `ftbquests`, `ftblibrary`, `ftbranks`, `ftbessentials`, `ftbbackups2`, `xaerominimap`, `xaeroworldmap`.

## Included Overrides

- `config/ftbquests/quests/chapters/tips__transportation.snbt`: replaces `"ftbchunks:textures/faces/minecraft/horse.png"` on the Equines observation task (`39B185B16CC5E612`) with `"minecraft:saddle"` so FTB Quests renders cleanly with zero missing textures.

## Removed Configs

- `defaultconfigs/ftbchunks-world.snbt` (removed from `versioned-overrides/open-access-and-configs/`).
- On existing instances/servers, remove any leftover `ftbchunks-*.jar`, `ftbxaerocompat-*.jar`, `defaultconfigs/ftbchunks-world.snbt`, `world/serverconfig/ftbchunks-world.snbt`, and `config/ftbchunks-client.snbt`.

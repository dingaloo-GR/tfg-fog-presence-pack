# Third-Party Notices, Licensing & Attribution (`THIRD_PARTY_NOTICES.md`)

**Product:** Dingaloo's Civilization with TerraFirmaGreg-Modern (Unofficial Derivative Modpack & Companion Mod Suite)  
**Publisher / Developer:** DingBox Games  
**Reviewed:** 2026-12-22 (6.1 licensing pass; last broad review 2026-12-15)  

> **Unofficial Minecraft Project Disclaimer (Minecraft Usage Guidelines):**  
> NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.  
> Neither the modpack nor any DingBox Games mod redistributes Minecraft client/server binaries (`minecraft.jar`, `minecraft_server.jar`) or modified Mojang core game executables, and zero in-game advertising or paywalls are included.

---

## 0. What Is Ours, What Is Not

- **DingBox Games' own work** is Dingaloo's mods, the Dingaloo quest chapters, the pack's own scripts, overrides, packaging tools, updater and documentation. Copyright (c) 2026 DingBox Games, under the **MIT License** (text in `LICENSE`). Where that work changes a TerraFirmaGreg-Modern file, the changed file stays under `LGPL-3.0`.
- **The voice and sound recordings are not under that MIT License**, or any other open licence: `assets/dingaloos_npcs/sounds/**/*.ogg` inside `dingaloos_npcs-*.jar`. Recordings made by friends remain the property of the people who recorded them and are used with their permission. The files are not labelled by speaker, so treat everything under that path as excluded (details in `LICENSE`, section 4).
- **TerraFirmaGreg-Modern** is the base of this pack and belongs to its authors (section 1). This pack is not made, endorsed or supported by the TerraFirmaGreg team. Please report problems with this pack to DingBox Games, not to them.
- **Everything else** (mods, shader packs, resource packs, gun packs, fonts and other assets) belongs to its own authors and stays under its own licence. Nothing in this pack relicenses it, and DingBox Games' MIT License does not cover it. A licence that limits commercial use or changes still applies to you when you get the file here.
- Names and trade marks belong to their owners. Minecraft is a trade mark of Mojang / Microsoft.

Licence texts that travel with the pack are in `licenses/` (list in section 7).

---

## 1. Upstream Modpack Attribution & `LGPL-3.0` Notice

**"Dingaloo's Civilization with TerraFirmaGreg-Modern"** (Minecraft `1.20.1`, Forge `47.4.13`) is an unofficial derivative modpack built upon:

- **TerraFirmaGreg-Modern (`0.13.21`)**
  - **Upstream Authors:** **Exception**, **Xikaro**, and the **TerraFirmaGreg-Team**
  - **CurseForge:** https://www.curseforge.com/minecraft/modpacks/terrafirmagreg-modern
  - **GitHub:** https://github.com/TerraFirmaGreg-Team/Modpack-Modern
  - **License:** GNU Lesser General Public License v3.0 (**`LGPL-3.0`**) for TerraFirmaGreg-Modern scripts, configurations, and pack files (third-party mods, shaders, and resource packs included in upstream TFG retain their own individual licenses).

### Summary of DingBox Games Modifications to Upstream TFG `0.13.21`
In accordance with **`LGPL-3.0`** (see `LICENSE`, with the GPL-3.0 text it builds on in `licenses/GPL-3.0.txt`), all modified KubeJS scripts, configs, and FancyMenu overrides retain upstream copyright notices, document changes prominently, and remain licensed under **`LGPL-3.0`**:
1. **Lootr & Chunky Removal / Static Wooden Chests (`versioned-overrides/lootr-removal-static-chests/`):** Removed `Lootr` and `Chunky` (preventing DH `3.3.3` boot crash), patched `4` KubeJS scripts and `4` configs (`gtceuterminals.yaml`, `ali_common.json`, `jade/plugins.json`, `jade/sort-order.json`), added `tfg_static_loot_chest_safeguard.js`, and rewrote `92` structure `.nbt` templates (`123` chest placements) to `tfc:wood/chest/oak` (`tfc:chest`).
2. **Fog (`watching`) & Presence (`presence`) Removal (`5b00616`):** Permanently removed `From The Fog` (CF `852533`) and `Presence` (CF `1517861`) from `manifest.template.json` and overrides while preserving unrelated `CraftPresence`.
3. **Open-Access & Gameplay Configs (`versioned-overrides/open-access-and-configs/`):** Documented server parity overrides for `corpse-server.toml`, `ftbchunks-world.snbt`, `playerrevive.json`, `tfc-server.toml` (`foodDecayModifier = 0.5`), and `Chunky-1.3.146.jar.disabled`.
4. **Wild Berry Bush Foraging Override (`versioned-overrides/wild-food-berry-bush/`):** Extracted `berry_bush_foraging_fix.js` (single-active-implementation invariant alongside `dingaloos_gregtech_adjustments`).
5. **Main Menu Attribution (`versioned-overrides/branding-and-compliance/`, `BRD-01`):** Preserved all upstream TFG main menus, loading screens, logos, panoramas, and credits unchanged; added only a one-line lower-corner FancyMenu text element (`Dingaloo's Mods by DingBox Games`), also shown on the startup, world loading, joining and disconnected screens.
6. **Optional Onboarding Questbook (`versioned-overrides/dingaloo-quests/`, `4.0-08-001`, `UX-01`):** Preserved all 18 upstream TFG chapters unchanged and appended the optional `Dingaloo's Mods` chapter group (`3` chapters, `32` quests).
7. **Automation realism (`versioned-overrides/automation-realism-configs/`):** Steam 'n' Rails trains need fuel; Firmalife machines need real power.
8. **FTB Chunks (`versioned-overrides/ftbchunks-removal/`):** Removed `FTB Xaero Compat`, disabled FTB Chunks by config, adjusted one quest chapter, turned off FancyMenu's default GUI scale (`config/fancymenu/options.txt`), which reset key bindings.
9. **Road speed (`versioned-overrides/road-speed-hierarchy/`):** Changed `config/blockrunner.json` road speed multipliers.
10. **GTCEu repair tooltip (`versioned-overrides/gtceu-repair-tooltip-fix/`):** Changed `kubejs/assets/gtceu/lang/` text.

---

## 2. First-Party DingBox Games Notices (`MIT License`)

All four first-party Forge mods are original works developed by **DingBox Games** (Copyright © 2026 DingBox Games, **MIT License** — freely usable, modifiable, and redistributable with required attribution to DingBox Games; the voice and sound recordings in section 0 are excluded) and contain **zero** Mojang assets, **zero** decompiled third-party code, and **zero** private/secret data:

| Mod ID | Repository | License | Notes & Provenance |
|---|---|---|---|
| `dingaloos_npcs` | `dingaloos-npcs` | `MIT` (`LICENSE`), recordings excluded | Original Java code, procedural textures/models (`tools/art/*.py`) and narrative packs. The recorded OGG voice/effect files are **not** MIT (section 0). Vanilla textures/sounds are referenced by `ResourceLocation` only. |
| `dingaloos_technology` | `dingaloos-technology` | `MIT` (`LICENSE`) + `CC0-1.0` audio | Original Java code, procedural textures (`tools/gen_textures.py`), models/recipes (`tools/gen_assets.py`), and 58 `CC0 1.0` instrument samples listed in §3 below. |
| `dingaloos_optimizations` | `dingaloos-optimizations` | `MIT` (`LICENSE`) | Optional on either side (`IGNORE_ALL_VERSION`), original Java code, zero third-party assets. |
| `dingaloos_gregtech_adjustments` | `dingaloos-gregtech-adjustments` | `MIT` (`LICENSE`) | Original Java code referencing `tfgcore-0.9.38` via `compileOnly` (never shaded). |

---

## 3. Instrument Audio Samples (`CC0 1.0 Universal` — `dingaloos-technology`)

`dingaloos-technology` ships **58** mono Ogg Vorbis instrument samples under `assets/dingaloos_technology/sounds/instrument/**`, built deterministically by `tools/make_samples.py` (`tools/sample-manifest.json`) from **6 verified `CC0 1.0 Universal` (Public Domain Dedication)** packs (`licences/CC0-1.0.txt`, `docs/licences.md`). No attribution is legally required by `CC0 1.0`, and full credit is provided here:

| Sample Pack | Instruments / Usage | Source URL | License |
|---|---|---|---|
| **FreePats World Percussion** (2020-09-05) | Drum (`darbuka`, `cajon`); Rattle (`egg shaker`, `maracas`) | https://freepats.zenvoid.org/Percussion/world-and-rare-percussion.html | `CC0 1.0` *(CC-BY cover photo explicitly excluded)* |
| **FreePats Recorder** (2020-12-05) | Flute | https://freepats.zenvoid.org/Wind/recorder.html | `CC0 1.0` |
| **FreePats Concert Harp (small)** (2020-07-02) | Lyre | https://freepats.zenvoid.org/OrchestralStrings/harp.html | `CC0 1.0` |
| **FreePats Spanish Classical Guitar** (2019-06-18) | Lute | https://freepats.zenvoid.org/Guitar/acoustic-guitar.html | `CC0 1.0` |
| **FreePats Upright Piano KW (small)** (2019-07-03) | Piano | https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html | `CC0 1.0` |
| **VSCO 2 Community Edition** (Solo Violin, Glockenspiel) | Fiddle (`arco vibrato, forte`); Bell | https://github.com/sgossner/VSCO-2-CE | `CC0 1.0` |

---

## 4. Complementary Shaders Notice & Liability Disclaimer (`RF-03`)

Upstream TerraFirmaGreg-Modern `0.13.21` ships `ComplementaryUnbound_r5.10.1.zip` (Complementary License Agreement `1.8`) and `TerraFirmaGreg-Shaders-Complementary-3.1.6.zip` (Complementary License Agreement `1.5`) by **EminGTR / Complementary Development**:

- **Credit:** Complementary Shaders is created by **EminGTR / Complementary Development** (https://www.complementary.dev/).
- **Required CLA Liability Disclaimer:** *Any issues, incompatibilities, or visual artifacts arising from the inclusion or configuration of Complementary Shaders in "Dingaloo's Civilization with TerraFirmaGreg-Modern" are the responsibility of DingBox Games as modpack publisher, not Complementary Development.*

---

## 5. Files Shipped Inside the Pack

Most third-party mods are referenced by CurseForge project and file id and downloaded from CurseForge. The files below are inside the pack itself, unmodified by DingBox Games and carried over from TerraFirmaGreg-Modern `0.13.21` unless noted. Each stays under its own licence.

### Mods

| File | Authors | Licence | Source code |
|---|---|---|---|
| `mods/steampowered-1.20.1-3.1.0.jar` (Create: Steam Powered 3.1.0) | TeamMoeg (YueSha, khjxiaogu, goumo_g); fork by tilera (Anvilcraft); contributors | GNU GPL v3 (`licenses/GPL-3.0.txt`) | https://github.com/TeamMoegMC/Steam-Powered (project address given by the mod) |
| `mods/cc-tweaked-1.20.1-forge-1.122.0.jar` (CC: Tweaked 1.122.0) | Daniel Ratcliffe, Aaron Mills, SquidDev; contributors listed in the jar (`rom/help/credits.md`) | ComputerCraft Public License 1.0.0 (`licenses/ComputerCraft-Public-License.txt`), parts MPL-2.0 (`licenses/MPL-2.0.txt`) | https://github.com/cc-tweaked/CC-Tweaked/tree/v1.20.1-1.122.0 |

### Source code for the two mods above

**CC: Tweaked 1.122.0.** The complete source of this version is available at no cost from its authors: https://github.com/cc-tweaked/CC-Tweaked/tree/v1.20.1-1.122.0 (tag `v1.20.1-1.122.0`). It remains under the ComputerCraft Public License and its MPL-2.0 file headers.

Libraries bundled inside its jar: **Cobalt** 0.9.10, a fork of LuaJ (MIT, Copyright (c) 2009-2011 Luaj.org, modifications (c) 2015-2020 SquidDev, `licenses/MIT-Cobalt.txt`, https://github.com/cc-tweaked/Cobalt) and **JZlib** 1.1.3 (BSD-style, Copyright (c) 2000-2011 ymnk, JCraft, Inc., `licenses/BSD-JZlib.txt`, https://github.com/ymnk/jzlib).

**Create: Steam Powered 1.20.1-3.1.0 (GPL v3).** The jar is the unmodified release `steampowered-1.20.1-3.1.0.jar` (SHA-1 `5bab2cc52204eb1773d31675cb015c00224b923b`, same file as the authors' Modrinth release). You may copy, change and share it under `licenses/GPL-3.0.txt`. It comes with no warranty.

- Release page: https://modrinth.com/mod/create-steam-powered/version/1.20.1-3.1.0
- Source address the authors give for this release: https://git.tilera.org/Anvilcraft/SteamPowered (did not resolve on 2026-12-22)
- Closest public source found, the fork developer's mirror: https://github.com/leytilera/SteamPowered/tree/1e241f4c93458e4c14beea811cbd1d22a5e42f34 (dated the day of the build, but it still says version 3.0.2, so it is **not confirmed to be the exact source** of 3.1.0)
- Original project: https://github.com/TeamMoegMC/SteamPowered

If you want the source of the shipped version and cannot get it from these addresses, open an issue at https://github.com/dingaloo-GR/tfg-fog-presence-pack/issues and DingBox Games will help you request it from the authors.

### Shader packs

`ComplementaryUnbound_r5.10.1.zip` and `TerraFirmaGreg-Shaders-Complementary-3.1.6.zip`: see section 4. Each zip contains its own licence file, which governs it. TerraFirmaGreg's fork source: https://github.com/TerraFirmaGreg-Team/Shaders-Complementary

### Resource packs

"Not stated" means no licence was found in the file or on a project page. It does not mean the pack is free to copy; all rights stay with the authors.

| File | Credit | Licence |
|---|---|---|
| `Perfected Anvil Helper.zip` | Vizzy, from Anvil GUI by Simon; changed: hit indicators for 3, 6, 19 and 22 hits (https://github.com/SokvisalMong/PerfectAnvilFix) | CC BY 4.0 (`licenses/CC-BY-4.0.txt`) |
| `midnight_but_it_works.zip` | AE2 Midnight and Daybreak Editions, from AE2 Blackout by Void_Fractal; textures from Applied Energistics 2, AE2 Dark Mode and AE2 Blackout | CC BY-NC-SA 4.0 (`licenses/CC-BY-NC-SA-4.0.txt`) |
| `ComputerCraft Greg Refreshed 1.1 - 1.20.1.zip` | Copyright (c) 2024 BirbIrl (https://github.com/BirbIrl/ComputerCraft-Greg-Flavored) | MIT (`licenses/MIT-ComputerCraft-Greg-Flavored.txt`) |
| `Vexxed_Visuals_TFC_v1.2.7.1.zip` | Vexxel; TFC:TNG Team and TFC Discord; SixFootBlue/Blue Haven (Itembound); Jappa/Mojang (full list in its `CREDITS.txt`) | None in the file. The project pages state EUPL-1.2 (`licenses/EUPL-1.2.txt`, https://www.curseforge.com/minecraft/texture-packs/terrafirmacraft-vexxed-visuals/license, checked 2026-12-23; the shipped file is the CurseForge one) |
| `Vexxed-TFG` | TerraFirmaGreg-Team | not stated |
| `Icon Xaero's 1.23.zip` | Kyo98 (godkyo98) | All Rights Reserved (https://modrinth.com/resourcepack/icon-xaeros) |
| `TFC_Ambiental_Refreshed_1.18-1.21.1.zip` | NoCube | All Rights Reserved; the author's page allows modpacks with a link to it, but not re-uploading (https://www.curseforge.com/minecraft/texture-packs/tfc-ambiental-refreshed) |
| `TerraFirmaCraft_New_Animals.zip` | Black Aures (BlackAuresArt) | All Rights Reserved; the author's page allows modpack use only inside the CurseForge system (https://www.curseforge.com/minecraft/texture-packs/new-animals-for-terrafirmacraft) |
| `modern_steam_powered_1_20_1.zip` | Pyrox645 | All Rights Reserved (https://www.curseforge.com/minecraft/texture-packs/modern-create-steam-powered) |
| `HardcoreHeartsTFC.zip` | drethan77 | MIT, as stated on the project page (`licenses/MIT-HardcoreHeartsTFC.txt`, https://www.curseforge.com/minecraft/texture-packs/i-3-tfc-hardcore-resource-pack) |
| `tfg-accurate-create-machines.zip` | Pyritie | LGPL-3.0, as stated on the project page (LGPL text in `LICENSE`; source is the zip itself; https://www.curseforge.com/minecraft/texture-packs/accurate-tfg-create-machines) |

### TaCZ gun packs

| File | Credit | Licence stated in the file |
|---|---|---|
| `Applied Armorer-v1.1.4.1.TFG-for114+.zip` | Koei, Ithaqua; modified by TerraFirmaGreg (`changes_notice.txt`) | CC BY-NC-ND 4.0 |
| `Create Armorer-v1.2.0-for115.zip` | Koei | CC BY-NC-ND 4.0 |
| `ulv_guns.zip` | Gamestar/BlueBoat | CC BY-NC-ND 4.0 |

Licence text: `licenses/CC-BY-NC-ND-4.0.txt` (https://creativecommons.org/licenses/by-nc-nd/4.0/). These gun packs are for non-commercial use only, and you may not share changed versions of them. Original authors' page as named in the packs: https://space.bilibili.com/407541278. The original Applied Armorer: https://www.curseforge.com/minecraft/customization/tacz-applied-armorer-koei. The CurseForge pages of Koei's Applied Armorer and Create Armorer (https://www.curseforge.com/minecraft/customization/tacz-create-armorer-koei) show CC BY 4.0, and so does `tacz/LICENSE.txt` from upstream. That does not match the files. Until Koei confirms which applies, treat the stricter licence stated inside each pack as binding. `ulv_guns` was added to TerraFirmaGreg-Modern by its contributor GameStar.

### Fonts and other bundled assets

| File | Credit | Licence |
|---|---|---|
| `config/ModernUI/unifont-17.0.03.otf` (GNU Unifont) | Roman Czyborra, Paul Hardy, Qianqian Fang, Andrew Miller, Johnnie Weaver, David Corbett, Ælla Chiana Moskopp, Rebecca Bettencourt, Ho-Seok Ee and others (https://unifoundry.com/unifont/) | Dual licensed; distributed here under the SIL Open Font License 1.1 (`licenses/Unifont-OFL-1.1.txt`) |
| `kubejs/assets/betterend/` (textures and other assets from Better End) | Copyright (c) 2020 paulevsGitch (https://github.com/quiqueck/BetterEnd) | MIT (`licenses/MIT-BetterEnd.txt`) |
| `kubejs/assets/betterend/lang/de_de.json` | Team BetterX | CC BY-NC-SA 4.0 (`licenses/CC-BY-NC-SA-4.0.txt`; file list in `licenses/BetterEnd-LICENSE.ASSETS.txt`) |



## 6. Mods Downloaded from CurseForge

They remain governed by their own licences. In particular:

- **FancyMenu** and **Drippy Loading Screen** (Keksuccino): `DSMSLv3.1`. **FTB Quests, Library, Teams, Chunks** (FTB Team): All Rights Reserved. **EntityCulling** and **Not Enough Animations**: `tr7zw Protective License`.
- **Distant Horizons**: `LGPL`; its logos are not reused.
- **Jade** (`CC BY-NC-SA 4.0`) and **TaCZ** (`GPL3 / CC BY-NC-ND 4.0`) carry non-commercial terms.

---

## 7. Licence Texts and Where They Came From

All fetched or copied 2026-12-22, unchanged except where noted.

| File in the pack | Source |
|---|---|
| `LICENSE` (MIT for DingBox Games' work, LGPL-3.0) | this repository |
| `licenses/GPL-3.0.txt` | https://www.gnu.org/licenses/gpl-3.0.txt |
| `licenses/CC-BY-4.0.txt`, `CC-BY-NC-SA-4.0.txt`, `CC-BY-NC-ND-4.0.txt`, `MPL-2.0.txt`, `EUPL-1.2.txt` | SPDX licence list, https://github.com/spdx/license-list-data/tree/main/text |
| `licenses/Unifont-OFL-1.1.txt` | copyright line from the font file, then the SPDX `OFL-1.1` text (same address) |
| `licenses/ComputerCraft-Public-License.txt` | https://raw.githubusercontent.com/dan200/ComputerCraft/master/LICENSE (the address the mod names) |
| `licenses/MIT-Cobalt.txt` | https://github.com/cc-tweaked/Cobalt/blob/master/LICENSE |
| `licenses/BSD-JZlib.txt` | https://github.com/ymnk/jzlib/blob/master/LICENSE.txt |
| `licenses/MIT-ComputerCraft-Greg-Flavored.txt` | https://github.com/BirbIrl/ComputerCraft-Greg-Flavored/blob/main/LICENSE |
| `licenses/MIT-BetterEnd.txt`, `BetterEnd-LICENSE.ASSETS.txt` | https://github.com/quiqueck/BetterEnd/tree/1.20 |
| `licenses/MIT-HardcoreHeartsTFC.txt` (2026-12-23) | https://www.curseforge.com/minecraft/texture-packs/i-3-tfc-hardcore-resource-pack/license |


# Dingaloo's Mods FTB Quests Questbook (`dingaloo-quests`)

Developed by **DingBox Games** for **Dingaloo's Civilization with TerraFirmaGreg-Modern `0.13.21`** (built upon **TerraFirmaGreg-Modern `0.13.21`** by **Exception, Xikaro**; Minecraft `1.20.1`, Forge `47.4.13`).

Implements requirements **`4.0-08-001`** and **`UX-01`**.

## Design Principles

- **Upstream Preservation:** All 18 upstream TerraFirmaGreg FTB Quests chapters remain completely untouched. `config/ftbquests/quests/chapter_groups.snbt` preserves all 5 upstream TFG chapter groups unchanged and adds a dedicated **`Dingaloo's Mods`** group (`353187BAFA213A35`).
- **Optional Onboarding Only:** Every quest uses `optional: true` and `checkmark` tasks with zero mandatory tutorial walls, zero artificial item/progression gates, and zero duplicated rewards.
- **Full KB/M & Controller Accessibility:** Clean spaced grid coordinates and concise literal descriptions readable on both keyboard/mouse and `Controllable` gamepads without external lang-pack dependencies.
- **Self-Contained & Validated:** All FTB Quests IDs are unique 63-bit positive 16-hex strings verified collision-free against all upstream TFG quests, and all item/block icons use verified `dingaloos_npcs`, `dingaloos_technology`, and TFG registry IDs.

## Chapters (3 Chapters, 32 Quests)

1. **`dingaloos_mods_settlements.snbt` — Getting Started & Settlements (1.0–2.0)** (9 quests)
   - Welcome & Controls, Settler Beds & First Recruit, Food/Water/Needs, Marking Storage (chests, racks, shelves, barrels, vessels, log piles & filters), Teaching Jobs by Demonstration, Scribes & Books, Families & Raising Children, Housing/Construction/Quarries, Culture/Faith/Memorials.
2. **`dingaloos_mods_society.snbt` — Society, Governance & Culture (3.0)** (8 quests)
   - Civilization Scales (1–8), Country Ledger & Storage Designation, Guilds & Daily Plans, Postal Network & Logistics, Formal Government & Laws, Minting/Currency/Treasuries, Companies & Mixed Economy, Radio & Television Broadcasting.
3. **`dingaloos_mods_info_age.snbt` — Information Age (4.0)** (15 quests)
   - Information Age Overview, Scale 1 Organizer & Modpack Catalog, Solo Job Book Recording, Organization Responsibilities, Information Signs & Clerks, Defended Areas & Breach Discovery, Unified Downed/Revive & Shields, Transport Guilds & Multimodal Routes, Prospecting & Autonomous Tunnel Mines, Dual-Mode Computers & Data Drives, Shared Displays & Terrestrial Networks, Digital Records/Email/Telemetry, Surveillance Cameras & Digital Staff, Physical & Digital Banking, Music Catalog/Skill/Concerts.

## Files

- `OVERRIDE.json`
- `README.md`
- `config/ftbquests/quests/chapter_groups.snbt`
- `config/ftbquests/quests/chapters/dingaloos_mods_settlements.snbt`
- `config/ftbquests/quests/chapters/dingaloos_mods_society.snbt`
- `config/ftbquests/quests/chapters/dingaloos_mods_info_age.snbt`

## Deployment & Rollback

- **Deploy:** Copy `config/ftbquests/quests/` from this override into the target modpack instance's `config/ftbquests/quests/`, backing up `chapter_groups.snbt` first.
- **Rollback:** Restore stock `config/ftbquests/quests/chapter_groups.snbt` from `TerraFirmaGreg-Modern 0.13.21` and remove `config/ftbquests/quests/chapters/dingaloos_mods_*.snbt`.

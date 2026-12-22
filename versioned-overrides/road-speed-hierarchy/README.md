# Road-Speed Hierarchy Override (`blockrunner.json`) — DingBox 6.0 Resolution B

Implements owner-approved **Resolution B** (`Dingaloos_NPCs_Civilization_Design_v0.137.txt` §130.2):

| Surface Tier | Multiplier | Source / Mod |
|---|---:|---|
| Ordinary ground / `#tfc:paths` | `1.00` | Base / `blockrunner.json` |
| Worn / established wear trail | `1.10` / `1.20` | `dingaloos_npcs` `TrailRules` (non-stacking) |
| Constructed gravel (`rnr:hoggin*`, `#rnr:gravel_road_*`, `#rnr:overheight_gravel_blocks`) | `1.30` | `config/blockrunner.json` |
| Stone / cobbled / macadam / sett / flagstones (`#rnr:*`) | `1.40` | `config/blockrunner.json` |
| Advanced paved (`#rnr:functional_concrete_road*`, `#tfg:functional_asphalt_road*`, `#tfg:titanium_concrete`) | `1.50` | `config/blockrunner.json` |

Supersedes the upstream TFG `0.13.21` `blockrunner.json` values (`1.1` gravel / `1.2` stone / `1.3` concrete / `1.4` asphalt) that inverted gravel roads below free established wear trails (`1.20`).

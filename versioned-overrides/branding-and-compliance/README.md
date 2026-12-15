# BRD-01 Main Menu Two-Line Attribution Override (`branding-and-compliance`)

## Summary

Implements requirement **`BRD-01`** on top of **`TerraFirmaGreg-Modern 0.13.21`** (by **Exception, Xikaro**, licensed under `LGPL-3.0`):

- Preserves all upstream TerraFirmaGreg main menu layouts, loading screens, panoramas, logos, social/changelog buttons, Mojang copyright widget, and TFG version credits **completely unchanged**.
- Adds a single non-interactive `text_v2` FancyMenu element (`DingBox Attribution`, `anchor_point = bottom-right`, `x = -168`, `y = -25`, `width = 164`, `height = 22`, `scale = 0.8`, `base_opacity = 0.65`, `shadow = true`) displaying two lines:
  - `Dingaloo's Mods and Adjustments`
  - `Developed by DingBox Games`
- Contains no long dash, links, advertisements, commission CTAs, or claims of upstream ownership.

## Files

- `config/fancymenu/customization/gui_main_menu.txt`
- `config/fancymenu/customization/gui_main_menu_beneath.txt`
- `OVERRIDE.json`

## Rollback

Restore stock `config/fancymenu/customization/gui_main_menu.txt` and `gui_main_menu_beneath.txt` from `TerraFirmaGreg-Modern 0.13.21`.

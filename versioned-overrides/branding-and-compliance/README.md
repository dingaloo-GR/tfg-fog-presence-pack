# BRD-01 Menu and Loading Screen Stamp (`branding-and-compliance`)

Adds one small stamp, **`Dingaloo's Mods by DingBox Games`**, on top of `TerraFirmaGreg-Modern 0.13.21` (by **Exception, Xikaro**, `LGPL-3.0`).

- Upstream artwork, logos, panoramas, buttons, tips, loading bar, layout and credits are unchanged.
- The stamp is a non-interactive FancyMenu text element (`DingBox Attribution`) in the bottom-right corner: scale 0.8, opacity 0.65, with shadow. No links, adverts or claims of upstream ownership.

| Screen | File |
| --- | --- |
| Main menu (both layouts) | `gui_main_menu.txt`, `gui_main_menu_beneath.txt` (upstream file plus the stamp) |
| Game startup | `gui_loading_screen.txt` (upstream file plus the stamp) |
| World loading and generation | `dingbox_stamp_level_loading_screen.txt` |
| Entering a world, changing dimension | `dingbox_stamp_receiving_level_screen.txt` |
| Joining a server | `dingbox_stamp_connect_screen.txt` |
| Progress and "please wait" screens | `dingbox_stamp_progress_screen.txt`, `dingbox_stamp_generic_dirt_message_screen.txt` |
| Disconnected | `dingbox_stamp_disconnected_screen.txt` |

`config/fancymenu/customizablemenus.txt` is the upstream list plus the last six screens. FancyMenu ignores a layout whose screen is not in that list, so the file has to ship with the layouts.

All of these files must reach both the CurseForge pack and the launcher's `pack-manifest.json`. `versioning/check_release_channels.py` checks that.

## Rollback

See `rollbackSteps` in `OVERRIDE.json`.

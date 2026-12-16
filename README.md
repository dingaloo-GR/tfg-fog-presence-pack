# Dingaloo's NPCs in TerraFirmaGreg

Developed by **DingBox Games**.

An unofficial derivative **CurseForge** modpack built on **[TerraFirmaGreg-Modern 0.13.21](https://www.curseforge.com/minecraft/modpacks/terrafirmagreg-modern)** by **Exception, Xikaro, and the TerraFirmaGreg-Team** (Minecraft 1.20.1, Forge 47.4.13), with the following first-party mods and additions pre-configured:

- **[ILAORE's TFC 32x](https://www.curseforge.com/minecraft/texture-packs/ilaores-tfc-32x)** (ver 0.23) — 32x32 TerraFirmaCraft resource pack (automatically downloaded **and** pre-enabled in Resource Packs on first launch)
- **Dingaloo's NPCs** — DingBox Games mod: villagers for TerraFirmaGreg that live, work, build civilizations, and raise families. Still **in development**, so expect rough edges. **Required to join the server.**
- **Dingaloo's Technology** — Companion mod adding instruments (two-handed playing poses), recordings, record players, speakers, piano, club venue, binoculars, and a full Radio & TV Broadcast System. **Required to join the server.**
- **Dingaloo's Gregtech Adjustments** — Companion mod with GregTech & TerraFirmaGreg gameplay adjustments. **Required to join the server.**
- **Dingaloo's Optimizations** — Client-only hardware performance presets (`STANDARD`, `PERFORMANCE`, `ULTRA`) and post-login render-distance warmup throttle.
- **Distant Horizons** (3.3.3) — Long-range LOD terrain rendering (pre-configured; Chunky & Lootr removed for compatibility and static shared structure loot).
- **Controllable** (0.21.9) + **Framework** (0.8.0) + **TACZ Controllable Compat** (1.0.7) — Full game controller support pre-tuned for TerraFirmaGreg, FTB Quests, EMI, and Dingaloo's mods.
- **TFC Anvil Helper** (1.5) — Client-side TerraFirmaCraft anvil forging step calculator overlay.

> **Unofficial Derivative Notice:** NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT. Built upon TerraFirmaGreg-Modern (`Exception, Xikaro`, TerraFirmaGreg-Team) under LGPL-3.0 for derivative scripts and configs; see [LICENSE](LICENSE) for full attribution and third-party license terms.

---

## Quick Install (CurseForge App)

1. Download the latest modpack `.zip` from **[Releases](https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/latest)**.
2. Open the **CurseForge** desktop app and go to **Minecraft**.
3. Click **+ Create Custom Profile** (top right) -> click **"import a previously exported profile"** (or **Import**).
4. Select the downloaded modpack `.zip` file.
5. Recommended RAM: In CurseForge **Settings -> Minecraft -> Java Settings**, allocate **6,144 MB – 8,192 MB (6–8 GB)** of RAM.
6. Launch the pack and join the server!

---

## Update with one click

Already have the pack in CurseForge? Let the updater do it for you.

1. **[Download Update-Pack.cmd](https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/latest/download/Update-Pack.cmd)** and keep it somewhere handy. It checks GitHub for the latest pack every time it runs.
2. Close Minecraft, then double-click **Update-Pack.cmd**.
   - If your browser warns about the download, choose **Keep**.
   - If Windows says **"Windows protected your PC"**, click **More info** -> **Run anyway**.
3. Read what it says, then press a key to close the window.

If an older copy reports that `Get-FileHash` is unavailable, download the current updater and run it again.

What it does: it finds your Dingaloo's NPCs in TerraFirmaGreg profile in CurseForge (if it finds several, it asks which one), checks GitHub for the newest release and updates only the files the pack ships: Dingaloo's mods and pack settings you haven't changed yourself. It **never** touches your worlds, `options.txt`, servers list, screenshots, minimap waypoints, or mods and resource/shader packs you added. Anything it replaces is moved to `pack-updater\backup ...` inside the profile folder, not deleted. It won't run while the game is open. If a new version changes the CurseForge mods themselves, it changes nothing and tells you how to import the new zip instead.

<sub>For maintainers: attach the current `Update-Pack.cmd` and `pack-index.txt` to each new release. Generate the index with `updater\Update-Pack.cmd /makeindex <release zip>` so players only download what changed. `updater\Update-Pack.cmd /list` shows which profiles the updater finds.</sub>

---

## Manual Profile Upgrade

When a release updates the CurseForge mod list (for example, removing or adding CurseForge mods), import the new `.zip` as a fresh profile:

1. Import the new release `.zip` as a new profile (steps 1–5 of **Quick Install** above).
2. If you want to keep them, copy these from your old profile's folder (right-click -> **Open Folder**) into the new one:
   - the `xaero` folder (minimap & waypoints)
   - `options.txt` (your settings & keybinds)
   - the `saves` folder (single-player worlds)
3. Launch the new profile and join the server!

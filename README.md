# Dingaloo's NPCs in TerraFirmGreg

Version **0.13.18-fp.14** is a custom **CurseForge** modpack built on **[TerraFirmaGreg-Modern 0.13.18](https://www.curseforge.com/minecraft/modpacks/terrafirmagreg-modern)** (Minecraft 1.20.1, Forge 47.4.13) with the following additions pre-configured:

- **[From The Fog](https://www.curseforge.com/minecraft/mc-mods/from-the-fog)** (v1.9.2) — Subtle, legend-accurate Herobrine stalking & ambient horror
- **[Presence (An Ambient Horror Mod)](https://www.curseforge.com/minecraft/mc-mods/presence-an-ambient-horror-mod)** (v2.4.6) — Atmospheric dread & unsettled creature behavior
- **[ILAORE's TFC 32x](https://www.curseforge.com/minecraft/texture-packs/ilaores-tfc-32x)** (ver 0.23) — 32x32 TerraFirmaCraft resource pack (automatically downloaded **and** pre-enabled in Resource Packs on first launch)
- **Dingaloo's NPCs** (1.0.0-dev) — Dingaloo's own mod: villagers for TerraFirmaGreg that live, work, build civilizations, and raise families. Still **in development**, so expect rough edges. **Required to join the server.**
- **Dingaloo's Technology** (1.0.0-dev) — Companion mod adding instruments (two-handed playing poses), recordings, record players, speakers, piano, club venue, binoculars, and a full Radio & TV Broadcast System. **Required to join the server.**
- **Dingaloo's Optimizations** (1.0.0-dev) — Client-only hardware performance presets (`STANDARD`, `PERFORMANCE`, `ULTRA`) and post-login render-distance warmup throttle.
- **Controllable** (0.21.9) + **Framework** (0.8.0) + **TACZ Controllable Compat** (1.0.7) — Full game controller support pre-tuned for TerraFirmaGreg, FTB Quests, EMI, and Dingaloo's mods.

---

## Quick Install (CurseForge App)

1. **[Click here to download TerraFirmaGreg-Modern-Fog-Presence-0.13.18.zip](https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/latest/download/TerraFirmaGreg-Modern-Fog-Presence-0.13.18.zip)**
2. Open the **CurseForge** desktop app and go to **Minecraft**.
3. Click **+ Create Custom Profile** (top right) -> click **"import a previously exported profile"** (or **Import**).
4. Select the downloaded TerraFirmaGreg-Modern-Fog-Presence-0.13.18.zip file.
5. Recommended RAM: In CurseForge **Settings -> Minecraft -> Java Settings**, allocate **6,144 MB – 8,192 MB (6–8 GB)** of RAM.
6. Launch the pack and join the server!

---

## Update with one click

Already have the pack in CurseForge? Let the updater do it for you.

1. **[Download Update-FogPack.cmd](https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/latest/download/Update-FogPack.cmd)** and keep it somewhere handy. It checks GitHub for the latest pack every time it runs.
2. Close Minecraft, then double-click **Update-FogPack.cmd**.
   - If your browser warns about the download, choose **Keep**.
   - If Windows says **"Windows protected your PC"**, click **More info** -> **Run anyway**.
3. Read what it says, then press a key to close the window.

If an older copy reports that `Get-FileHash` is unavailable, download the current updater and run it again.

What it does: it finds your Fog & Presence profile in CurseForge (if it finds several, it asks which one), checks GitHub for the newest release and updates only the files the pack ships: Dingaloo's NPCs, the other mods in the pack's `mods` overrides, and pack settings you haven't changed yourself. It **never** touches your worlds, `options.txt`, servers list, screenshots, minimap waypoints, or mods and resource/shader packs you added. Anything it replaces is moved to `fogpack-updater\backup ...` inside the profile folder, not deleted. It won't run while the game is open. If a new version changes the CurseForge mods themselves, it changes nothing and tells you how to import the new zip instead (see **B** below).

<sub>For Dingaloo: attach the current `Update-FogPack.cmd` and `fogpack-index.txt` to each new release. Generate the index with `updater\Update-FogPack.cmd /makeindex <release zip>` so players only download what changed. Before reopening the updated server to players, verify that GitHub marks the matching release as latest and that its two Dingaloo mod JARs match the server builds. `Update-FogPack.cmd /list` shows which profiles the updater finds.</sub>

---

## Updating

Already playing an earlier version and prefer to update by hand? Pick one of these.

**A. Quick (keeps everything)** — only if your profile is **0.13.18-fp.2** through **fp.13**.

1. Download these JARs from the **v0.13.18-fp.14** release:
   - **[dingaloos_npcs-1.0.0-dev.jar](https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/download/v0.13.18-fp.14/dingaloos_npcs-1.0.0-dev.jar)**
   - **[dingaloos_technology-1.0.0-dev.jar](https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/download/v0.13.18-fp.14/dingaloos_technology-1.0.0-dev.jar)**
   - **[dingaloos_optimizations-1.0.0-dev.jar](https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/download/v0.13.18-fp.14/dingaloos_optimizations-1.0.0-dev.jar)**
   - **[controllable-forge-1.20.1-0.21.9.jar](https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/download/v0.13.18-fp.14/controllable-forge-1.20.1-0.21.9.jar)**
   - **[framework-forge-1.20.1-0.8.0.jar](https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/download/v0.13.18-fp.14/framework-forge-1.20.1-0.8.0.jar)**
   - **[tacz_controllable_compat-1.0.7.jar](https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/download/v0.13.18-fp.14/tacz_controllable_compat-1.0.7.jar)**
2. In **CurseForge**, right-click your existing profile -> **Open Folder**.
3. In the **mods** folder, move any older Dingaloo's NPCs or Technology JARs out of the profile. Copy all downloaded JARs into `mods`, even if any old files had the same names.
4. Launch the pack and join the server!

**B. Full (fresh profile)** — if you're on fp.1, or if the quick way doesn't work.

1. Import the new TerraFirmaGreg-Modern-Fog-Presence-0.13.18.zip as a new profile (steps 1–5 of **Quick Install** above).
2. If you want to keep them, copy these from your old profile's folder (right-click -> **Open Folder**) into the new one:
   - the `xaero` folder (minimap & waypoints)
   - `options.txt` (your settings & keybinds)
   - the `saves` folder (single-player worlds)
3. Launch the new profile and join the server!

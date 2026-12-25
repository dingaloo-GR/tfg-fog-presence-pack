# Wild-Food Berry Bush Foraging & Regrowth Override (`wild-food-berry-bush`)

## Purpose

This versioned override packages the existing TerraFirmaCraft (TFC) berry bush foraging/regrowth fix (`berry_bush_foraging_fix.js`) as a cleanly isolated, separately maintained pack-specific adjustment for **Dingaloo's Civilization with TerraFirmaGreg-Modern `0.13.21`** (developed by **DingBox Games**, based on **TerraFirmaGreg-Modern `0.13.21`** by **Exception, Xikaro**; Minecraft `1.20.1`, Forge `47.4.13`).

In stock TFC, if a chunk was not loaded during a berry bush's `FLOWERING` month (or a bush was generated/updated in `HEALTHY`), `Lifecycle.HEALTHY.advanceTowards(FRUITING)` remains `HEALTHY` for the rest of the calendar year. This server-side KubeJS script checks loaded `BerryBushBlockEntity` instances in the 3×3 chunk neighborhood around each player every 40 ticks (2 seconds), transitions valid bushes to `FRUITING` when the current month is a fruiting month and local temperature is valid, and records `tfgForageFixHarvestedYear` in each bush's persistent BlockEntity NBT on harvest so bushes cannot be re-harvested infinitely within the same year.

## Provenance & Integrity

- **Slice:** `J01A` (bounded first implementation slice per `Dingaloos_NPCs_3.0_Java_Specification_v0.69.md`)
- **Source:** `server/kubejs/server_scripts/berry_bush_foraging_fix.js` (read-only extraction; live server untouched)
- **Target Deployment Path:** `kubejs/server_scripts/berry_bush_foraging_fix.js`
- **SHA-256:** `7B11F071F95ED24508211C00762899391F3AB946212A98678C2E25E63E5FF701`
- **Byte Length:** `5016` bytes (`LF` line endings)
- **Registry / Save ID Changes:** None (since 1.1.1 it no longer waits for land that is still being made, which stopped the server for up to two seconds; preserves existing `tfgForageFixHarvestedYear` persistent NBT key)
- **Future Migration Target:** `Dingaloo's Gregtech Adjustments`

## Single-Active-Implementation Policy

**Exactly one active implementation may run at any time.**

- In the staged J01A state, the live server continues running `server/kubejs/server_scripts/berry_bush_foraging_fix.js` untouched, and this directory is **not** loaded by the live server.
- Never place a second copy of `berry_bush_foraging_fix.js` under `kubejs/server_scripts/` under another filename, and never run a Java port in `Dingaloo's Gregtech Adjustments` concurrently with this KubeJS script.

## Activation Procedure (Future Deployment Only)

1. Confirm the target server/pack matches `0.13.21` (MC `1.20.1`, Forge `47.4.13`).
2. Back up any existing `<instance>/kubejs/server_scripts/berry_bush_foraging_fix.js` before replacing it.
3. Verify no duplicate berry bush foraging script or Java replacement is active in the target instance.
4. Copy `kubejs/server_scripts/berry_bush_foraging_fix.js` from this directory to `<instance>/kubejs/server_scripts/berry_bush_foraging_fix.js`.
5. Verify SHA-256 parity (`7B11F071F95ED24508211C00762899391F3AB946212A98678C2E25E63E5FF701`) and run `/kubejs reload server_scripts` (or perform a scheduled server restart).

## Deactivation & Rollback Procedure

### Rolling Back the Staged J01A Extraction (No Live Deployment)

Because J01A does not modify `server/` or `main`:

```powershell
git -C "c:\Users\Ding\New Minecraft Vibes\modpack\repo" worktree remove "..\wt-j01a"
git -C "c:\Users\Ding\New Minecraft Vibes\modpack\repo" branch -D j01a/wild-food-override
```

### Rolling Back a Deployed Instance

1. Restore the pre-deployment backup of `<instance>/kubejs/server_scripts/berry_bush_foraging_fix.js` (or delete the file if reverting to stock TFC berry bush lifecycle behavior).
2. Run `/kubejs reload server_scripts` or restart the server.
3. Confirm only one (or zero, if reverting to stock) implementation is active and check server logs for clean KubeJS server script loading.

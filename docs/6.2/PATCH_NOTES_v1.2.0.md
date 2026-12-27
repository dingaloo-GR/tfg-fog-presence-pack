# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.2.0

Alpha 1.2.0 (6.2 Foundation, converged with Alpha 1.1.1) teaches settlers to pick up items left on the ground and store them safely in your chests, introduces the underlying frame, rebase, trajectory, and flight-plan foundation for future updates, labels pack versions as "Alpha", and adds seven quality-of-life improvements including a unified Settler Permissions keybind, prohibited doors, private-by-default placement, and TFC pot/barrel fixes. It is a pre-release for the unstable server.

**Mod & Launcher Updates:**
- **Dingaloo's NPCs:** 1.0.17 -> **1.0.20**
- **Dingaloo's GregTech Adjustments:** 1.0.6 (unchanged)
- **Dingaloo's Optimizations:** 1.0.6 (unchanged)
- **Dingaloo's Technology:** 1.0.0 (unchanged)
- **DingBox Launcher:** 1.1.13 (unchanged)

---

## New

- **Settlers pick up things from the ground (crash-safe `WAIT` default).** Items that have lain on the ground in a settlement's land for more than 30 seconds (after the world has saved, under the default `WAIT` policy for strict item conservation across crashes) are fetched by a settler of that settlement and carried to a chest that may take them.
  - **Who does it:** settlers with nothing else to do look around where they stand; Organizers also collect what lies near the chests of their plan between sorting rounds.
  - **Where things go:** to an Organizer's plan chest, to the stores of the settler's guild or company, or to a chest marked for settlers. If no chest may take a thing, it stays where it lies.
  - **What they leave alone:** things you have just dropped, graves and belongings of the dead, things at hoppers, belts, or sluices, things in another country's land, and anything inside a marked leave-alone area.
- **"Things on the ground" screen & Field Guide page.** Talk to a settler and choose **Things on the ground** to see whether they collect (and why not), or to **mark a place to leave alone** by clicking two corners. Full details are in the Field Guide under *Settlers & Kingdoms*.
- **Unified `G` (`Settler Permissions`) keybind.** Press `G` while looking at a door, bed, rack, shelf, or storage block to manage settler permissions in one place — freeing `Shift+Right-Click` for TFC and Firmalife food racks.
- **Prohibited doors.** Press `G` on a door to mark it prohibited for settlers. Enclosed rooms behind prohibited doors automatically block settler access to storage and beds inside, with a visual overlay showing the prohibited door.
- **Private-by-Default placement setting.** Toggle per-player private-by-default placement under **Inventory -> Kingdom -> Settings** or via `/npcsettings` so newly placed storage and beds start private to you.
- **Zero-overhead `/dnpc drops` audit log.** Inspect ground-item drop and pickup audit history in-game without performance impact.
- **6.2 Foundation architecture.** Adds the backend-neutral Frame/Rebase API and Trajectory/Flight Plan foundation inside Dingaloo's NPCs (inert on ground worlds; no existing saves are converted).

## Changed & Fixed

- **Guild & business stacking areas up to 192 blocks away.** Walk-to-pick now lets you place guild and business stacking areas up to 192 blocks from the desk.
- **Auto-named frequented locations spaced 50 blocks apart.** Automatically named frequented places (gardens, taverns, etc.) now require at least 50 blocks of spacing between them.
- **Sealed TFC barrels.** Settlers can now take finished or non-transforming items from sealed TFC barrels, with an explicit room-take override for transforming barrels.
- **Cooking soup in a TFC pot counts toward Cooking.** Ladling soup from a TFC pot now properly registers as a Cooking demonstration so settlers can learn Cooking by watching you.
- **Guild Founding NPE fixed.** Fixed a null-pointer crash when founding a guild and replaced it with explicit refusal messages.
- **Alpha version labels.** Pack version checks, "How to Fix" steps, compatibility reports, and server status lines now display "Alpha" in front of the pack version (e.g., `Alpha 1.2.0`).
- **6.1.1 convergence.** Includes all Alpha 1.1.1 fixes and optimizations (guarded areas, transport, Organizer talk fix, and server tick optimizations).

## What did not change

- Your worlds open as they are. Nothing saved is converted in this version.
- Collecting from the ground never interrupts a settler's own work.
- Menus, loading screens, and credits of TerraFirmaGreg-Modern are untouched.

## Known issues

- Under the default crash-safe `WAIT` policy, items that nobody threw (such as broken blocks or mob drops) wait until after the world's next save before settlers fetch them; some may expire naturally before then.
- This is a **pre-release on the unstable server**. Expect bugs and please report them.

## How to update

- **DingBox Launcher:** open it. The profile for the Unstable server gets this version. Your Stable profile stays as it is.
- **`Update-FogPack.cmd /unstable`** updates that Unstable profile too. Without `/unstable` the updater stays on the latest stable release.
- The client and the server must be on the same version.

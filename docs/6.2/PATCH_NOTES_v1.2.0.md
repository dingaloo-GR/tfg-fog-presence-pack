# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.2.0

> **DRAFT. NOT PUBLISHED.** These are the notes of the first checkpoint of update 6.2 ("6.2 Foundation"). Nothing in them is released, uploaded or installed on a server. Lines in *[square brackets]* are filled in when the candidate is frozen; this block and those lines are removed before the notes are used for a release.

Alpha 1.2.0 (update 6.2) teaches settlers to pick up things that lie on the ground in their own land and put them away in your chests, and the game now says "Alpha" in front of the pack version where it tells you which version you and the server are on. It is a pre-release for the unstable server.

**Mod & Launcher Updates:**
- **Dingaloo's NPCs:** *[version in Alpha 1.1.1]* -> **1.0.20**
- **Dingaloo's GregTech Adjustments:** *[unchanged, version in Alpha 1.1.1]*
- **Dingaloo's Optimizations:** *[unchanged, version in Alpha 1.1.1]*
- **Dingaloo's Technology:** 1.0.0 (unchanged)
- **DingBox Launcher:** *[unchanged, version in Alpha 1.1.1]*

---

## New

- **Settlers pick up things from the ground.** A thing that has lain on the ground in a settlement's land for more than 30 seconds is fetched by a settler of that settlement. The settler walks to it, picks it up, carries it to a chest that may take it and puts it in.
  - **Who does it:** settlers with nothing else to do look around where they stand. A settler whose job is Organizer also collects what lies near the chests it sorts, between two rounds of sorting.
  - **Where things go:** to a chest of the Organizer's plan, to the stores of the settler's guild or company, or to a chest you have marked for settlers. The rules of each chest still apply.
  - **What they leave alone:** things you have only just dropped, graves and the belongings of the dead, things lying where a hopper or a machine will take them, things in another country's land, and everything in a place you have marked.
  - **If no chest may take a thing, it stays where it lies.** Settlers never throw it away and never move it somewhere else on the ground.
- **"Things on the ground" when you talk to a settler.** The screen says whether this settler collects and, if not, why (for example: no chest is marked for settlers, or its pack is full). There you can also **mark a place to leave alone**: choose two corners in the world, and nothing between them is collected by any settler. You can remove the mark again on the same screen.
- **A page in the Field Guide,** "Settlers & Kingdoms", explains all of this.

## Changed

- **The pack version is called "Alpha".** The version check you see when your pack and the server's differ, its "How to Fix" steps, the report you can copy from it and the server's version status line now read "Alpha" in front of the pack version, for example "Your pack (Alpha 1.1.1) is older than the server's (Alpha 1.2.0)."

## What did not change

- Your worlds open as they are. Nothing saved is converted in this version.
- Settlers' jobs, needs, families, trade and everything else from Alpha 1.1.1 work as before. Collecting from the ground never comes before a settler's own work.
- Menus, loading screens and credits of TerraFirmaGreg-Modern are untouched.

## Known issues

- *[To confirm in the final test session, or to remove:]* the version check can show "Alpha 1.0" on both sides instead of this version's number. It still tells you correctly whether your mods match the server's.
- After you come back to a place, a thing lying there may wait a few seconds longer before a settler fetches it.
- This is a **pre-release on the unstable server**. Expect bugs and please report them.

## How to update

- *[The launcher and updater steps of Alpha 1.1.1, with this version's numbers.]*
- The client and the server must be on the same version.

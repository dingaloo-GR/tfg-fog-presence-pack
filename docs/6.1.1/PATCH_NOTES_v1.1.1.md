# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.1.1

Alpha 1.1.1 finishes what Alpha 1.1.0 left open: guards now protect guarded areas, settlers drive boats, carts, minecarts and aircraft on a timetable, and the mailbox has an inbox and parcels. Settlers also find their way much better, and the server runs more smoothly with many players. It is a pre-release for the unstable server.

**Mod & Launcher Updates:**
- **Dingaloo's NPCs:** 1.0.16 -> **1.0.17**
- **Dingaloo's GregTech Adjustments:** 1.0.5 -> **1.0.6**
- **Dingaloo's Optimizations:** 1.0.4 -> **1.0.6**
- **Dingaloo's Technology:** 1.0.0 (unchanged)
- **DingBox Launcher:** 1.1.12 -> **1.1.13**

---

## Read this first (existing worlds)

- **Guards now attack players.** Whoever may not enter a guarded area is warned, and attacked if they stay, even where players cannot hurt each other. Look at your guarded areas and set who may come in: stand in the area and press Alt+H.
- **Companies that settlers found by themselves now need books too.** Their settlers set up a desk, a ledger and an accountant on their own. Leave two free places on the floor near their shelves.
- **A guild and its shop each keep their own books.** The shop needs a second ledger at the guild's desk, and its own accountant. One settler may keep both.
- **A ledger book is full after 30 written days.** Use a blank Book on the ledger to go on. Without one, no page is written, and after three days the guild or business stops.
- **Music needs instruments.** Settlers no longer make music out of thin air. Give your musicians an instrument, and they keep it.
- **Old transport routes** recorded before this version must be driven once more, with the same stops, before a settler can drive them.
- **Leftover Organizer jobs from before** are switched off and must be taught again; teaching the Organizer by talking now works.
- **New land must touch land you already have,** and the number of towns is limited: the capital, one more for every 2 players and one more for every 10 settlers. Towns you already have stay.

## New

- **Guarded areas work.** They can be anywhere, on your land or not. You choose who may come in and set hours for visitors. Customers of a shop or bank are left alone. Guards can remember the walls, and a settler puts missing blocks back.
- **Settlers drive.** Boats, minecarts, animal carts and aircraft leave on time, carry goods between marked storage, and take you along. Drive the route once yourself, then choose the vehicle and the driver at the desk of a services guild.
- **Mailbox:** an inbox, letters, and parcels of up to nine stacks.
- **Racks and shelves:** crouch and right-click one to say what settlers may do with it: use it, leave it alone, or use it only for the items on your list.
- **Storage for things too large for a chest.** At the desk, tools and finished goods can also get a rack and a stacking area. Settlers pile logs there and lay down anvils and tools.
- **Monument:** a new block for your culture. Traditions, art and music are managed there.
- **Write the books yourself.** At the Organization Ledger you can write today's page. An accountant is less trouble.
- **Time off:** settlers ask for a free day when they want to go to a wedding, a funeral, a rite or a birth. You allow or refuse it at the desk.
- **Shops sell to visitors** from other kingdoms, for the money of the shop.
- **Teenagers learn to fight** by watching you or by their own kills. Each kind of weapon is a skill of its own. Only adults stand guard.
- **The Employment Board has a recipe.**

## Changed

- **Only whoever leads the guild or manages the work of the kingdom** can change a settler's job. This goes for players too.
- **Several owners:** a new owner, other shares or closing the business needs the consent of every owner.
- **A mine or home goes to the family** when its owner dies, and to the kingdom only if there is none.
- **A Treasury works only on your own kingdom's land.**
- **What you give a settler stays with that settler.** It is no longer put away with borrowed tools in the morning.
- **An accountant who misses two days in a row is replaced** by the settlers themselves.
- **Emptied water barrels** in a drop-off area are taken back and filled again.
- **Discord** shows "Dingaloo's Civilization" while you play.
- **Performance:** chunk loading, creature spawning, chunk saving, and server terrain-generation threads (`smoothboot.json`) have been tuned across two optimization rounds so the server needs much less time near many players. Plants grow and animals appear at the same rate as before; creatures at the edge of sight may appear up to 0.25 s later, and chunks may save a moment later.

## Fixed

- **Teaching the Organizer by talking** now assigns the job cleanly; leftover Organizer jobs from before that nobody held are switched off so they can be taught again.
- **Reviving a downed settler** no longer needs a relog.
- **Wells of one block are fine.** Settlers drink there by hand and go on working. To fill a jug they still need a larger well.
- Settlers find ways round dead ends, walls and long detours, and notice when a way opens again. They get off ladders with a chest, slab or bed at the top.
- Foresters bring their logs to the place you set, also when they are far away or have a full pack.
- A tree stump could stay without a new sapling for ever.
- Newborn babies are laid in a crib that is further away.
- Readers put their book back before they do something else.
- Things could vanish when a settler lit a torch, kiln, charcoal pit or fire, filled a composter, sewed clothes or dressed for a rite with a full pack.
- **M opens the world map** in new profiles.
- The server sometimes did not start, or stood still while starting.

## Known issues

- **Settlers do not drive trains.** You can still drive them yourself.
- One trip carries only what fits into the driver's pack.
- In winter open water freezes, and boats cannot run. The desk says so.
- Routes you recorded before this version have to be driven once more, with the same stops, before a settler can drive them.
- Things that lie on the ground can disappear sooner than after five minutes when the server is busy.
- This is a **pre-release on the unstable server**. Expect bugs and please report them.

## How to update

- **DingBox Launcher:** open it. The profile for the Unstable server gets this version. Your Stable profile stays as it is.
- **`Update-FogPack.cmd /unstable`** updates that Unstable profile too. Without `/unstable` the updater stays on the latest stable release.
- The client and the server must be on the same version.

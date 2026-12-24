# Dingaloo's Civilization — Pack v1.1.0

Alpha 1.1.0 (update 6.1, "Pre-Space Optimization & Polish") redesigns how you run your kingdom: guilds, businesses, towns and government are now managed at their own places, with new ledgers and bookkeeping, a Field Guide section for settlers and a Find screen on H. It is a pre-release for the unstable server.

**Mod & Launcher Updates:**
- **Dingaloo's NPCs:** 1.0.15 -> **1.0.16**
- **Dingaloo's GregTech Adjustments:** 1.0.4 -> **1.0.5**
- **Dingaloo's Optimizations:** 1.0.3 -> **1.0.4**
- **Dingaloo's Technology:** 1.0.0 (unchanged)
- **DingBox Launcher:** 1.1.10 -> **1.1.12**

---

## Read this first (existing worlds)

- **Every business, and every guild in a kingdom that is an Organized village (from 10 citizens) or bigger, now needs an Organization Ledger and an accountant.** You have 7 days after the update to set them up. After that, 3 days in a row without bookkeeping stops the business or guild. Nothing is lost, and one day of bookkeeping starts it again.
- **A guild or business without a Manager's Desk** keeps working for now and is shown as having no desk. Place a desk and choose "Move an organization here".
- **A guild you lead yourself no longer plans or hires on its own.** You do that at its desk. A guild led by a settler still plans and hires by itself.
- **The settlers' saved data is converted to a new format.** A backup is made. Older versions of the mod cannot open the converted data.

## New

- **Organization Ledger and accountants.** The ledger keeps one day-by-day page for a guild or business: who worked, what was made, what was missing and, with money, wages and income. Appoint the accountant at the desk. Keeping one set of books takes an hour of their working day. Companies that settlers found by themselves need no books.
- **"Settlers & Kingdoms" in the Field Guide.** The mod's guide is now a section of the pack's Field Guide. Ctrl+Click a tab or button on the settlers' screens to open the matching page.
- **Find (H).** Lists your ledgers, towns, guilds, businesses, buildings, mines and guarded areas, with town, distance and direction.
- **This place (Alt+H).** Manage the mine, guarded area or route where you are standing, or start a mine or guard the place.
- **New blocks:** the Teller's Desk for banks and the Building Board for building projects.
- **Water barrel drop-off areas.** The water barrel job can put full barrels down in up to 8 marked areas, one after the other.
- **Settlers get out of holes** by placing steps, bridging or digging, and ask for help when they can't.

## Changed

- **Nothing is managed from far away any more.** Guilds and businesses are run at a Manager's Desk, government at the Kingdom Ledger, towns at their Town Ledger, money at the Treasury, Mint or bank desk, and faith at the shrine. Typed commands that manage something follow the same rule. Things about yourself, such as your vote, still work anywhere.
- **Redesigned kingdom, guild and business screens.** The Kingdom tab of your inventory shows how everything is doing and where to go.
- **Fetching from storage:** settlers only take from public storage of their own kingdom, never from private chests, and only fetch for members of that kingdom. With money, the fee is held until you get the goods.
- **Dirt paths** turn historic only after 200 in-game days with nobody walking or riding on them. Use a shovel on a historic path to turn it back into a dirt path. Shovelled dirt paths stay dirt paths.
- **Mines have an owner and a country,** which settlers respect.
- **Guarded areas** must connect to the land of a town with a ledger. A Town Ledger inside another country's borders needs 3x3 chunks.
- **Shops:** shop staff at work near the shelves now serve customers, so settlers may start buying in existing worlds.
- **Settlers near and far from players** now work and travel at a much closer pace.
- **Performance:** cheaper settler rendering, steadier frame pacing, better recovery of distant detail, and lighter machine-wear and cart checks on the server.

## Fixed

- Items, money and goods passing between players and settlers are much better protected against being lost or doubled when the server crashes.
- After everyone had left a server, settlers could take from private storage, and some terminal, transport and music features stayed off until a restart.
- Placing a ledger where it was refused no longer founds a town and claims land anyway.
- A broken chest no longer passes its owner on to the next chest at that spot, and half of a private double chest no longer becomes public.
- One blocked task no longer keeps a settler from doing their other jobs.
- Trips no longer end at once, and stranded bookings are released and refunded.
- Water barrel hauling now stores water where TerraFirmaCraft reads it.
- Screens with very large numbers of adults or beds now open.
- The Mint now accepts any copper ingot. Before, money could not be minted in the pack at all.
- Settlers no longer get stuck when they look for food in a shop's storage.
- Security fixes.

## Removed

- The Control Hub (H now opens Find) and the mod's separate guide screen.
- The old Guild & Industry Manager and business screens.
- The Song Books screen, "Plan now" for building and "Gather" trips.
- Reserving guild stock by hand, and the "Rel. Top" and "Crisis!" buttons.

## Known issues

- **Settlers cannot fill a jug at a one-block-wide well.** Make wells 2x2 for now.
- A settler can occasionally fall off a ladder without being hurt.
- **Reviving a downed settler may need a relog:** it can stop responding until you leave the server and rejoin. The fix comes in 1.1.1.
- Teenagers cannot learn fighting by watching yet. This is fixed in 1.1.1.
- **Guarded areas, transport services and the mailbox are unfinished** and come in 1.1.1. Guarded areas do little yet, nobody drives transport services, and the mailbox has no inbox or parcel screen.
- A few actions have no final home yet. You find them under "Still moving" on the Kingdom tab and in Find.
- Banks are not yet listed under Places or in Find.
- This is a **pre-release on the unstable server**. Expect bugs and please report them.

## How to update

- **DingBox Launcher (1.1.12):** open it and let it update itself. It then sets up a separate profile for the Unstable server, and that profile gets this version. Your old profile stays on 1.0.20.
- **`Update-FogPack.cmd /unstable`** updates that Unstable profile too. Without `/unstable` the updater stays on the latest stable release, 1.0.20.
- The client and the server must be on the same version.

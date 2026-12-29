# Dingaloo's Civilization with TerraFirmaGreg-Modern — Alpha 1.3.2

Alpha 1.3.2 updates Dingaloo's NPCs to `1.0.42` with six focused gameplay quality fixes and polish updates: mutual stop and busy-deny for NPC conversations, upfront multi-step job material pre-fetch, disabling unprompted `V`-key ground placement when chests are full, fixing cross-job blocker text leaks in the Job Editor, enforcing the in-town Kingdom Ledger requirement with map visibility and existing-save self-healing, and enabling reliable autonomous free-time skill and job recording with scribes.

## What Changed in 1.3.2

- **NPC Conversation Mutual Stop & Busy-Deny (`PeerConversations`):**
  - When an NPC starts a peer conversation (visiting, storytelling, interviews, or dictation), both NPCs cleanly halt and face each other instead of one continuing to walk away.
  - NPCs busy with higher-priority activities (active work, combat, emergencies, expeditions, transport driving, logistics, sleep, or talking to a player) cleanly decline interruptions with an anti-spam cooldown so active jobs stay uninterrupted.
- **Multi-Step Job Upfront Material Pre-Fetch (`MultiStepPrefetchPlanner`):**
  - Workers executing multi-step jobs (such as `Take -> Craft -> Put` or multi-station chains) now compute net future material needs across upcoming steps and fetch them upfront in one storage visit within pack capacity rather than making redundant back-and-forth trips between steps.
- **No Unprompted `V`-Key Ground Placement:**
  - Disabled automatic TFC `V`-key ground placement (`GroundPlacementAdapter`) as a default fallback across `MorningStowDrive`, `TidyDrive`, `TunnelMiningDrive`, and default `AreaRun` jobs so settlers never litter the ground when chests are full (real chests and real TFC log/ingot piles via `PileDelivery` still work normally; explicit ground-placement job steps remain allowed).
- **Job Editor Cross-Job Blocker Fix (`JobPages`):**
  - Fixed a UI bug where a blocker notice from one of a settler's jobs (e.g., waiting for grain) could appear on Step 1 of a different job in that settler's round (such as a torch patrol) by matching `job.id` against both `worker.work.job` and `cursor.job`.
- **Kingdom Ledger In-Town Requirement, Map Sync & Existing-Save Self-Heal (`TerritoryClaimService`):**
  - Enforced that a Kingdom or Town Ledger must physically stand inside a town for that town to be considered `"right here"` or attributed as its seat, preventing a ledger placed in one town from hijacking another town's coordinates.
  - Fixed the Xaero Territory Map snapshot so active towns with valid anchors (even before claiming chunks) appear consistently with synced banner coordinates, and added automatic on-load self-healing for existing saves with misbound town ledgers.
- **Autonomous Free-Time Skill & Job Scribe Recording (`Dictation`, `ScribeModule`):**
  - Settlers now automatically visit an available same-country scribe (preferring recognized library scribes) during free time to dictate both newly learned gated skills (first-book unlock without waiting for 125% proficiency) and unwritten known jobs into physical books.
  - Prioritized short dictation ahead of multi-minute leisure reading sessions, added a brief busy-scribe retry instead of long `NO_SCRIBE` backoffs, and decoupled dictation from transient pocket blank-book checks while keeping 100% physical book consumption.
- **OwnGear High-Fill Stow Fix (`MorningStowDrive`, `TidyDrive`):**
  - Excluded player-gifted `OwnGear` slots from the `>= 18/27` off-duty high-fill stow threshold so personal gear never triggers premature pack stowing.
- **Mod & Launcher versions:**
  - `dingaloos_npcs`: `1.0.41` -> **`1.0.42`**
  - `dingaloos_gregtech_adjustments`: `1.0.6` (unchanged)
  - `dingaloos_optimizations`: `1.0.6` (unchanged)
  - `dingaloos_technology`: `1.0.0` (unchanged)
  - `DingBoxLauncher`: `1.1.13` (unchanged)

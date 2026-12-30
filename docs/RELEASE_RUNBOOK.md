# Release runbook

> **Read [`RELEASE_CHANNELS.md`](../../../RELEASE_CHANNELS.md) first** (workspace root, `C:\Users\Ding\New Minecraft Vibes\RELEASE_CHANNELS.md`). It is binding and wins over this file.
> "The live server" here is always the **unstable** server (`/opt/minecraft`, port 1111). The **stable** server (port 1112) is never updated by hand or by these tools, only by the nightly window after the owner's Approve.

How to publish a pack release for the unstable server. For 6.1 this is **alpha 1.1.0** (pack version `1.1.0`, release channel `alpha`, launcher `1.1.12`); both are the defaults in `release/config.json`, so `--version` can be left out.

- Run everything from the main pack checkout (`modpack\repo`, branch `main`) in PowerShell.
- **Every step is a dry run** that prints what it would do. `--execute --confirm 1.1.0` makes it real.
- Each step ends the chain with `STOP: ...` and exit code 1 when something is wrong. Do not work around a stop; fix the cause and run the step again.
- Publishing and the live update each need the owner's yes.

| When | What | Who |
|---|---|---|
| Now, one sitting | steps 1 to 6: build, GitHub **pre-release**, unstable server | an agent, on the owner's yes |
| After 24 hours on unstable | **Approve** in the review window | the owner only |
| After that | step 7: CurseForge, held back from players | the owner, or an agent he asks |
| CurseForge has approved the files | "CurseForge approved it" in the review window; the stable server updates at 03:00 | the owner only, then the nightly window |
| The stable server runs it | step 8: GitHub "latest", CurseForge "release" | see step 8 |

What the tools refuse: `cf-mods` and `cf-pack` without the owner's Approve on record, also as a dry run; `stage` once the version is published; an update near or in the nightly window, on a stopped server, or on the stable server outside the window. No step makes a release "latest" or a CurseForge file "release".

## Version numbers for 6.1

The pack has its own number. Each mod has its own too, and gets the next patch number only if its content changed. That is how every release since v1.0.14 did it, also for big changes.

| | Last release (pack 1.0.20) | 6.1 (pack 1.1.0) |
|---|---|---|
| dingaloos-npcs | 1.0.15 | **1.0.16** |
| dingaloos-gregtech-adjustments | 1.0.4 | **1.0.5** |
| dingaloos-optimizations | 1.0.3 | **1.0.4** |
| dingaloos-technology | 1.0 | 1.0, unchanged |
| Launcher | 1.1.10 | **1.1.12** |

Client and server need the same NPC, technology and GregTech versions, so GitHub and the unstable server belong in one sitting.

### For 1.1.1

The defaults in `release/config.json` are set to **1.1.1** on the base 1.1.0. Where this file says 1.1.0, read 1.1.1. What is different this time:

- npcs **1.0.17**, gregtech-adjustments **1.0.6**, optimizations **1.0.5**, technology unchanged, launcher **1.1.13**. Patch notes: `docs/6.1.1/PATCH_NOTES_v1.1.1.md`.
- **The optimizations jar goes to the server too** (it makes the server's ticks shorter). Players may still leave it out.
- The live update needs `--overwrite-live config/fml.toml` (mods load one after the other) and `--overwrite-live config/smoothboot.json` (1 thread makes land instead of 31: on a server with 5 cores, more of them slow the game down each time players walk into new land).
- No save conversion: the format stays 5. So the line `ok save converted` does not appear.

## Before you start

1. All 6.1 branches are merged into `main` in every repository, with nothing uncommitted. The pack's `main` holds server settings that 6.1 lacks (backup times, 5 minute revive); without the merge a release would undo them. In `versions.json` keep `main`'s versions and history, and 6.1's title, `legacy_pack_names` and `alpha`.
2. `mod_version` in `gradle.properties` is raised as in the table, committed, and the jars are built **after** that commit.
3. The merged build passed its tests, including the save conversion on a copy of a real world, and a clean install and an update from v1.0.20 by launcher and by updater.
4. Patch notes are written (a `.md` file). They name `1.1.0`, and one plain paragraph near the top says what is new: the launcher shows that paragraph.

`TESTING_METHODOLOGY` in the NPC repository asks for a valid 24-hour soak before "alpha". There is none yet. The owner chose alpha on 2026-12-23.

Set these once in the window:

```powershell
$notes = 'C:\path\to\PATCH_NOTES_v1.1.0.md'
$exe   = 'C:\Users\Ding\New Minecraft Vibes\launcher\dist-v1.1.12\DingBoxLauncher.exe'
```

## The steps

### 1. Record the versions

```powershell
python release/release.py record-versions --launcher-exe $exe --reason "Pack v1.1.0 (6.1)"          # look
python release/release.py record-versions --launcher-exe $exe --reason "Pack v1.1.0 (6.1)" --write
git commit -am "[version-bump] Pack v1.1.0"
```

Success: `Written: ...versions.json`. Stops if a changed mod still has its old number. Run `--write` once only.

### 2. Preflight

```powershell
python release/release.py preflight --launcher-exe $exe --notes $notes --online
```

Success: `PREFLIGHT OK`. Checks clean repositories on `main`, versions everywhere, jars, launcher, notes, tools, and that v1.1.0 is not published. `--online` only reads from GitHub.

### 3. Build the release folder and check it

```powershell
python release/release.py stage --launcher-exe $exe --notes $notes
python release/release.py check
```

Success: `STAGE OK`, then `READY`. The folder is `release\out\v1.1.0\assets`. `stage` starts from v1.0.20, adds everything the pack tree changes, and lists each change. A mod that CurseForge does not have yet goes into the player zip **as a jar**, so nothing has to be uploaded there first; an unchanged mod keeps its CurseForge file id (`curseforge_files` in `release/config.json`). It stops at a change that is not in `expected_changes` (`release/config.json`): look at the file, and add it only if it is meant to ship. `check` writes `Update-FogPack.cmd`, `fogpack-index.txt` and the checksums, and fails without them or the player zip.

**After every `stage`, run `check` again.**

**Server addresses.** The launcher holds none; it reads `servers` from `pack-manifest.json`. `stage` fills that field from `public_host` (a DNS name, without port) of each server in `vps-ops/channels/channels.json`, else from `public_ip`, and prints what it wrote. With neither, the field is left out and the launcher shows no address. **Anyone can read the manifest on GitHub**, so what stands there is public.

### 4. GitHub, as a pre-release

First look at the server (step 5, `players`), and at the clock: not after 01:05 server time (step 5). Then:

```powershell
python release/release.py github                             # look
python release/release.py github --execute --confirm 1.1.0
```

Success: `GITHUB OK: v1.1.0 is a pre-release; latest is still v1.0.20`. It pushes `main` and the tag, uploads everything to a **draft**, compares it, makes it public as a pre-release, and checks both flags. If it stops before that, players see nothing; delete the draft before trying again (`gh release delete v1.1.0 --repo dingaloo-GR/tfg-fog-presence-pack`). After it, the files are fixed: `stage` refuses, and a fix is a new version.

**Nobody with an older launcher gets a pre-release by himself.** Launchers up to 1.1.11 and `Update-FogPack.cmd` read the latest release, so those players stay on v1.0.20 and cannot join the unstable server once step 5 is done. They can join the stable server, which runs v1.0.20. Launcher 1.1.12 follows pre-releases by itself (channel Unstable, the default), but it has to reach the players first: see [LAUNCHER_CHANNEL_SWITCH.md](LAUNCHER_CHANNEL_SWITCH.md). With an older launcher, whoever plays on unstable sets this under Settings, manifest URL:

`https://github.com/dingaloo-GR/tfg-fog-presence-pack/releases/download/v1.1.0/pack-manifest.json`

and presses **Reset** there to go back. That address stays on v1.1.0; the next version needs a new one. `Update-FogPack.cmd /unstable` updates only the Unstable profile that launcher 1.1.12 made.

### 5. The unstable server

There is no fixed time: the update waits until nobody is connected. It asks the server itself (RCON `list`), again directly before the stop. No clear answer counts as "somebody is on". **A stopped server does not count as empty:** the update does not begin on one, and waits on if it is stopped meanwhile.

**The nightly window** (all servers stop at 03:00 server time) and an update never overlap:
- The window's script starts at **01:50** and holds a lock (`/run/dingbox-nightly.lock`) until its work is done. The update takes the same lock before it stops the server.
- The update stops waiting 45 minutes before that, at **01:05**, with `RESULT=NIGHTLY_WINDOW` and nothing changed. The margin counts from 01:50 and not from 03:00, because an update that still holds the lock at 01:50 would make that night's backup and stable update be skipped.
- It does not go on by itself. Run it again after the window (about 03:30), or start it with `--at` after the window.
- Times and margin: `nightly_window` in `release/config.json`.

```powershell
python release/release.py live --action players --execute --confirm 1.1.0     # who is on now
python release/release.py live --action precheck --execute --confirm 1.1.0    # changes nothing in the game
python release/release.py live --action update                                # look
python release/release.py live --action update --execute --confirm 1.1.0
```

| Option | Meaning | Default |
|---|---|---|
| `--check-every` | seconds between two looks at the player count | 300 |
| `--max-wait` | minutes until it gives up, with an error and nothing changed | 720 |
| `--at "2026-12-27 05:00"` | not before this time (this PC's clock) | now |
| `--keep-live` / `--overwrite-live <path>` | what to do with a setting that was changed on the server; `precheck` names them | stop; `config/ftbbackups2.json` and `server.properties` keep the server's copy |
| `--backup-root <folder>` | another disk on the server for the world copy | `/opt/minecraft/backups` |

**Not waiting for players (exception).** `RELEASE_CHANNELS.md` R2 says the update waits until nobody is connected. For the **unstable update of v1.1.0** the owner said on 2026-12-23: "for the unstable update you may bypass waiting for everyone to sign out and just give a 60 second warning". Use this option only when the owner says so for that version; it is off otherwise and never carries over to the next one.

```powershell
python release/release.py live --action update --no-wait-empty --warn-seconds 60                                # look
python release/release.py live --action update --no-wait-empty --warn-seconds 60 --execute --confirm 1.1.0
```

Players read in the game chat, at 60, 30 and 10 seconds, that the server restarts for an update. Then the world is saved and everything goes on as below. Unchanged: a stopped server is refused, the nightly window and its lock, the full world copy, the checks, the way back. If the server does not take the warning, nothing happens. `--action cancel` works during the warning too. The stable service and the nightly window refuse the option.

What it does: wait for 0 players, stop, check the log says the world is saved, copy the **whole world** plus settings and old jars, compare the copy, remove the old jars, install the new ones, start, check.

Success, in this order: `nobody is connected`, `server stopped, world saved`, `BACKUP OK: ... files, ... MB in ...`, `SERVER UP`, `ok save converted from schema 4`, `HEALTH OK`, `UPDATE DONE. Copy for a rollback: ...`, `RESULT=OK`. **Write down the folder of the copy.** Then join once yourself.

It runs on the server on its own, so closing this window does not stop it. While it is still waiting, `--action cancel --execute --confirm 1.1.0` ends it. The log is `/opt/minecraft/staging/release-v1.1.0/update.log`.

Stops:

| Message | State | Do |
|---|---|---|
| `RESULT=NIGHTLY_WINDOW` | nothing changed | run it again after the nightly window |
| `the server is not running. That does not count as empty` | nothing changed | find out who or what stopped it |
| `still not empty after ...` | nothing changed | run it again later |
| `changed on the server since the last release` | nothing changed | decide with `--keep-live` or `--overwrite-live` |
| `not enough free space` | nothing changed | `--backup-root`, or free some space |
| `the world may be incomplete`, `the copy differs` | old version was started again | find out why first |
| anything after `Removing the old jars` | new files are in place | roll back, or fix it with the owner |
| `NOT CONFIRMED: <mod>` | running | look at `mc-cmd 'forge mods'` by hand |

### 6. Afterwards

- Player count, speed and errors on the server after an hour.
- Install once with the launcher, with the manifest URL from step 4. `Update-FogPack.cmd` can only be tried once v1.1.0 is the latest release.
- Copy `release\out\v1.1.0` somewhere safe and point `base` in `release/config.json` at it (version, folder, file names, SHA-256). The next release is built from it.
- Never delete old GitHub releases: the launcher still downloads files from v1.0, v1.0.14 and v1.0.19.

## Later: stable and CurseForge

**CurseForge gets only versions the owner approved for stable**, the mods' own files too. Until then both steps refuse, and do not even load the token.

### 7. CurseForge, after the owner's Approve

The tools read the owner's decision from `vps-ops/channels/state/state.json`. **Never write that file, press Approve or run `promote.py`.** They also check that the release folder is still exactly what was published. Keep `release\out\v1.1.0` until then.

```powershell
python release/release.py approval                         # shows the owner's decision, or refuses
.\release\Upload-CurseForge.ps1 -Step cf-mods              # look
.\release\Upload-CurseForge.ps1 -Step cf-mods -Execute     # changed mods; waits up to 40 minutes for CurseForge's approval
.\release\Upload-CurseForge.ps1 -Step cf-pack              # look; shows the open compliance items
.\release\Upload-CurseForge.ps1 -Step cf-pack -AcceptOpenItems 1 -Execute     # the number it printed
```

Success: `CF-MODS OK`, then `CF-PACK OK (beta)`. **Hard rule: 100% of CurseForge uploads (every Dingaloo mod jar, player pack zip, and server pack zip) MUST be marked `"beta"` — NEVER `"release"`, and NEVER `"alpha"`** (enforced programmatically in `release/publish.py`). `cf-mods` can be run again if the wait was too short; it uploads nothing twice. `cf-pack` makes the CurseForge form of the published player zip (`...-CF.zip`): the same files, but each of our mods by its CurseForge file id instead of as a jar.

The pack upload carries the open compliance items. **The step prints them, and the owner has to accept their number.** [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) is the list.

When CurseForge has approved the mods **and** the pack, the owner presses "CurseForge approved it" in the review window. That queues the stable update for the next nightly window. If CurseForge rejects a file, the version does not go to stable.

### 8. After the stable server runs it

Never earlier, and not at all if the stable update failed:
- **GitHub "latest"**: `soak_watch.py` does it when `github.promote` in `vps-ops/channels/channels.json` is `true`. It is `false` now; until the server-setup thread turns it on, the owner decides who does it.
- **CurseForge release type**: every file is uploaded directly as **`beta`** (NEVER `release`, NEVER `alpha`). Confirm on the CurseForge Authors dashboard that no file is left as `alpha` or `release`.
- Put the new file ids and SHA-256 from `release\out\v1.1.0\work\curseforge.json` into `curseforge_files` in `release/config.json`.

## Going back

**Unstable server.** 6.1 changes the save format, so old jars need the old world. This restores both; **everything played since the update is lost**, and it does not wait for players to leave.

```powershell
python release/release.py live --action rollback                              # look
python release/release.py live --action rollback --execute --confirm 1.1.0
```

It takes the newest copy; `--backup <folder>` picks another. The replaced world is moved to `/opt/minecraft/server/replaced-v1.1.0-...`, not deleted. Success: `ROLLBACK DONE`, `RESULT=OK`. It refuses while the nightly window is running (01:50 until the servers are back). The stable server is not touched by this; a failed stable update is the owner's decision (R11).

**GitHub.** Nothing to undo for the others: v1.0.20 is still the latest release. Whoever set the manifest URL of v1.1.0 presses Reset in the launcher. Leave the pre-release where it is; the fix is a new version.

**CurseForge.** Nothing is there before the owner's Approve. After that, archive the files by hand on the project pages.

## Credentials

Names and places only. Never print, copy or write down a value.

| For | Where it lives | How it is loaded |
|---|---|---|
| CurseForge | `%USERPROFILE%\.dingbox-secrets\cf_api_token.dpapi`, encrypted by Windows for this user account | `release\Upload-CurseForge.ps1 -Execute` runs `load_cf_token.ps1` from the same folder. That sets the variable `CF_API_TOKEN` for this one window; `release/publish.py` reads it, and the wrapper removes it at the end |
| GitHub | Windows credential store | `gh` and `git`, account `dingaloo-GR` |
| Unstable server | SSH key of the alias `dingbox-vps` | `ssh`, `scp` |

If the token cannot be loaded, the upload ends with `STOP: the CurseForge token could not be loaded from ...` and the reason, before anything is sent. A revoked token shows only at the first request (`CurseForge` answers 401 or 403); then the owner makes a new one and stores it the same way.

## Rehearsal and tests

```powershell
python release/release.py rehearse --out <empty folder>    # the unstable release as a dry run, and that the CurseForge steps refuse; --repo MOD=PATH for other checkouts
python release/test_release_tools.py                       # runs the server script on an invented server folder (also works in WSL)
python versioning/test_required_assets.py
```

A rehearsal folder can never be published.

# Stable / Unstable switch in the launcher

**Built in launcher 1.1.12** (2026-12-23), tested on invented folders only, not published. Rules: `RELEASE_CHANNELS.md` in the workspace root, R7. Details: `launcher/README.md`, "Server Channels".

## How it works

1. **Setting.** Settings, Server Channel. **Unstable is the default, for new and existing installs** (owner's decision: most launcher players play on that server). A manifest URL typed by hand wins over the channel; Reset follows the channel again.
2. **Finding the release.** Stable: GitHub "latest". Unstable: the highest version in the release list that has a `pack-manifest.json`, pre-release or not, drafts left out. If GitHub does not answer, the installed version stays; Unstable never falls back to Stable. A channel never installs an older version than the profile has.
3. **One profile per channel.** Unstable: `Dingaloo's Civilization (Unstable)`. The existing profile becomes the Stable one and is not changed by that. The first install of a channel copies base pack files, settings, keybinds, packs and maps from the other profile, but no file the launcher manages, no worlds and no screenshots. After that nothing crosses over. If a manifest URL was set by hand, the existing profile stays in use as the Unstable one, because it may hold worlds of a newer version.
4. **The server's address is not in the launcher.** It comes from the manifest: `"servers": {"unstable": "host:port", "stable": "host:port"}`, written by `release/stage.py` from `public_host` (else `public_ip`) in `vps-ops/channels/channels.json`. The launcher shows it and adds it to the profile's server list once. Without the field it does neither. A launcher test fails if an IP address gets into the exe.
5. **Launcher updates.** `stage` writes the address of the release's own exe. For older manifests that name `releases/latest`, the launcher takes the exe next to the manifest it read.
6. **Updater.** `Update-FogPack.cmd` follows "latest" and leaves the Unstable profile alone. `Update-FogPack.cmd /unstable` updates only that profile.

## Getting it to players

Older launchers read only the latest release, so a launcher attached to a pre-release reaches **nobody** by itself. The owner has to choose:

- players download the new `DingBoxLauncher.exe` once, for example from the pre-release page, or
- they set the manifest URL of the pre-release by hand, let the launcher update itself, and press Reset afterwards, or
- the owner allows launcher 1.1.12 on the "latest" release, with the pack still at v1.0.20: the exe, the `launcher` block in `pack-manifest.json` and the checksums change together. That is an exception to R7 that he has to name in chat, and it moves every launcher player to Unstable by default.

# Release checklist

Go through this for every release. The commands, in order, are in [RELEASE_RUNBOOK.md](RELEASE_RUNBOOK.md). Every version goes to the unstable server and a GitHub pre-release first; CurseForge only after the owner approved it for stable.

1. Build the release folder, then run `python versioning/check_release_channels.py --release-dir <folder> --stage`. It must end in `READY`.
2. Read the reminder it prints. It comes from the list below.
3. A new or updated file under `overrides/mods`, `shaderpacks`, `resourcepacks` or `tacz` needs a licence check before it ships, and a line in `THIRD_PARTY_NOTICES.md`.
4. Every file in `licenses/` must reach the player zip, the server zip and the launcher. `release/release.py stage` puts them there and the release check fails if one is missing.

## Open compliance items

One item per line. The release check reads these lines, so keep the `- [ ]` form. Open items warn; they do not block a release.

- [ ] Go through the maintainers' own licence review list for this release.

# Automation Realism Server Config Overrides (`automation-realism-configs`)

## Purpose

Adds two server-side automation realism config overrides for **Dingaloo's Civilization with TerraFirmaGreg-Modern `0.13.21`** (based on **TerraFirmaGreg-Modern `0.13.21`**; Minecraft `1.20.1`, Forge `47.4.13`), preserving all other upstream TFG defaults verbatim.

## Included Overrides

| File | Baseline Source | Target Deployment Path | Baseline SHA-256 | Changed Setting |
| --- | --- | --- | --- | --- |
| `railways-server.toml` | `server/defaultconfigs/railways-server.toml` | `defaultconfigs/railways-server.toml` | `553CC8F8B05FF7EEB5A13B8358B88214C62AF88F0BCD5AB741451572A6BAF820` | `[realism] realisticTrains = true` (was `false`) — Steam 'n' Rails trains require real fuel instead of running infinitely for free. |
| `firmalife-server.toml` | `server/defaultconfigs/firmalife-server.toml` | `defaultconfigs/firmalife-server.toml` | `DE510D1D4626978FABC55801D34B90F3ECE3115DF1903A36A62035A0BCAD9051` | `[general] mechanicalPowerCheatMode = false` (was `true`) — `firmalife:compost_tumbler` and pumping station require real kinetic power instead of a redstone signal. |

## Registry & Save Compatibility

- **Registry IDs Added/Modified:** None.
- **Deployment Note:** Forge seeds `world/serverconfig/` from `defaultconfigs/` for new worlds. On existing worlds/servers, also update `world/serverconfig/railways-server.toml` and `world/serverconfig/firmalife-server.toml` (or remove them before restart so Forge re-seeds from `defaultconfigs/`).
- **Rollback:** Restore `realisticTrains = false` in `railways-server.toml` and `mechanicalPowerCheatMode = true` in `firmalife-server.toml`.

// priority: 0
"use strict";

/**
 * 4U-LOOT-001 (DEC-LOOT-001 Option A) — Pack-level static structure loot chest safeguard.
 *
 * Ensures that:
 * 1. Lootr is NOT loaded alongside this static-chest pack configuration (logs a clear error
 *    warning if Lootr is accidentally re-added to mods/).
 * 2. All generated structure chests use native static wooden chests (tfc:wood/chest/oak / tfc:chest)
 *    with their original LootTable intact (single-roll, shared, finite, never regenerating).
 * 3. Runtime worldgen/chunk enforcement is handled by dingaloos_gregtech_adjustments
 *    (StaticStructureLootChestGuard) without duplicating block-entity ticking here.
 */
ServerEvents.loaded(event => {
	if (Platform.isLoaded('lootr')) {
		console.error(
			'[4U-LOOT-001] SAFEGUARD VIOLATION: mod "lootr" is loaded! ' +
			'This pack is configured for DEC-LOOT-001 Option A (static shared wooden chests: ' +
			'tfc:wood/chest/oak / tfc:chest). Remove lootr-forge-*.jar immediately to prevent ' +
			'per-player loot conversion.'
		);
	} else {
		console.info(
			'[4U-LOOT-001] Static structure loot chest safeguard active: lootr absent; ' +
			'structure templates enforce static tfc:wood/chest/oak (tfc:chest) with shared finite loot.'
		);
	}
});

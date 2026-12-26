// Server-side foraging fix for TFC berry bushes (all stationary, spreading, cane & waterlogged bushes):
// In TFC, if a chunk wasn't loaded during the Flowering month (or a bush was generated/updated
// in Healthy), Lifecycle.HEALTHY.advanceTowards(FRUITING) stays HEALTHY for the rest of the year.
// This script lets healthy/flowering berry bushes in loaded chunks bear fruit immediately when
// it is their fruiting month and temperature/climate is valid, while tracking harvested bushes
// per-year in BlockEntity persistent NBT so bushes cannot be re-harvested infinitely.

const BerryBushBlockEntity = Java.loadClass('net.dries007.tfc.common.blockentities.BerryBushBlockEntity');
const SeasonalPlantBlock = Java.loadClass('net.dries007.tfc.common.blocks.plant.fruit.SeasonalPlantBlock');
const IBushBlock = Java.loadClass('net.dries007.tfc.common.blocks.plant.fruit.IBushBlock');
const Lifecycle = Java.loadClass('net.dries007.tfc.common.blocks.plant.fruit.Lifecycle');
const Calendars = Java.loadClass('net.dries007.tfc.util.calendar.Calendars');
const Climate = Java.loadClass('net.dries007.tfc.util.climate.Climate');

// Access protected SeasonalPlantBlock methods/fields once at load time
const getLifecycleMethod = SeasonalPlantBlock.__javaObject__.getDeclaredMethod('getLifecycleForCurrentMonth');
getLifecycleMethod.setAccessible(true);

const climateRangeField = SeasonalPlantBlock.__javaObject__.getDeclaredField('climateRange');
climateRangeField.setAccessible(true);

const HARVEST_KEY = 'tfgForageFixHarvestedYear';

// Mark bush as harvested for the current calendar year when a player picks its berries
BlockEvents.rightClicked(event => {
    const { level, block, hand } = event;
    if (level.isClientSide() || hand != 'MAIN_HAND') return;

    const mcBlock = block.blockState.getBlock();
    if (!(mcBlock instanceof SeasonalPlantBlock) || !(mcBlock instanceof IBushBlock)) return;

    const currentLifecycle = block.blockState.getValue(SeasonalPlantBlock.LIFECYCLE);
    if (Lifecycle.FRUITING.equals(currentLifecycle)) {
        const be = level.getBlockEntity(block.pos);
        if (be instanceof BerryBushBlockEntity) {
            const year = Calendars.SERVER.getTotalYears();
            be.getPersistentData().putInt(HARVEST_KEY, year);
            be.setChanged();
        }
    }
});

let berryFixCounter = 0;

// Every 40 ticks (2 seconds), check loaded BerryBushBlockEntities in the 3x3 chunks around each player
PlayerEvents.tick(event => {
    const player = event.player;
    const level = player.level;
    if (level.isClientSide()) return;
    berryFixCounter++;
    if (berryFixCounter % 40 !== 0) return;

    const currentYear = Calendars.SERVER.getTotalYears();
    const pChunkX = Math.floor(player.x / 16);
    const pChunkZ = Math.floor(player.z / 16);

    for (let dx = -1; dx <= 1; dx++) {
        for (let dz = -1; dz <= 1; dz++) {
            // Not hasChunk and getChunk: the first says yes to land that is still being made, the second then stops the server until it is.
            const chunk = level.getChunkSource().getChunkNow(pChunkX + dx, pChunkZ + dz);
            if (!chunk) continue;
            const blockEntities = chunk.getBlockEntities().values().toArray();

            for (let i = 0; i < blockEntities.length; i++) {
                const be = blockEntities[i];
                if (!(be instanceof BerryBushBlockEntity)) continue;

                const pos = be.getBlockPos();
                const state = level.getBlockState(pos);
                const mcBlock = state.getBlock();
                if (!(mcBlock instanceof SeasonalPlantBlock) || !(mcBlock instanceof IBushBlock)) continue;

                // Only upgrade bushes whose current month IS a fruiting month
                const targetLifecycle = getLifecycleMethod.invoke(mcBlock);
                if (!Lifecycle.FRUITING.equals(targetLifecycle)) continue;

                const currentLifecycle = state.getValue(SeasonalPlantBlock.LIFECYCLE);
                if (Lifecycle.FRUITING.equals(currentLifecycle)) continue;

                // Don't re-fruit a bush that was already picked this year
                const pData = be.getPersistentData();
                if (pData.contains(HARVEST_KEY) && pData.getInt(HARVEST_KEY) === currentYear) continue;

                // Verify local temperature is valid for this bush's climate range
                const temp = Climate.getTemperature(level, pos);
                const rangeSupplier = climateRangeField.get(mcBlock);
                if (rangeSupplier) {
                    const range = rangeSupplier.get();
                    if (range && range.checkTemperature(temp, false).toString() !== 'VALID') continue;
                }

                // Transition bush to FRUITING!
                level.setBlock(pos, state.setValue(SeasonalPlantBlock.LIFECYCLE, Lifecycle.FRUITING), 3);
                be.setLastBushTick(Calendars.SERVER.getTicks());
                be.setChanged();
            }
        }
    }
});

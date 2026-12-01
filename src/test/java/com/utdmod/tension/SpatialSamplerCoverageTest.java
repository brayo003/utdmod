package com.utdmod.tension;

import com.utdmod.field.RoadWearModel;
import net.minecraft.nbt.NbtCompound;
import org.junit.jupiter.api.Test;

import java.util.LinkedHashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression coverage for D2: each spatial cell must own its sampler cursor.
 *
 * <p>The pre-repair ledger used one shared cursor whose modulus was the slot count of a single
 * cell. With several eligible cells in a pass, the cursor advanced by {@code 2·k} and could only
 * reach a small cycle, so most columns of every cell were never sampled. These tests drive the
 * production arithmetic and require eventual exhaustive coverage per cell, independent of how
 * many other cells are active.
 */
class SpatialSamplerCoverageTest {

    private static final int SLOTS = SpatialTrafficLedger.CELL_SIZE * SpatialTrafficLedger.CELL_SIZE;
    private static final int PER_PASS = RoadWearModel.COLUMNS_PER_CELL;

    @Test
    void eachCellReachesEverySlotDespiteOtherEligibleCells() {
        SpatialTrafficLedger ledger = new SpatialTrafficLedger();
        Map<Integer, boolean[]> covered = new LinkedHashMap<>();
        for (int cell = 0; cell < SpatialTrafficLedger.CELLS; cell++) {
            covered.put(cell, new boolean[SLOTS]);
        }

        int passes = SLOTS / PER_PASS;
        for (int pass = 0; pass < passes; pass++) {
            // Interleave cells in the same order the actuator walks them.
            for (int cell = 0; cell < SpatialTrafficLedger.CELLS; cell++) {
                int cursor = ledger.nextSampleCursor(cell, PER_PASS);
                for (int c = 0; c < PER_PASS; c++) {
                    covered.get(cell)[Math.floorMod(cursor + c, SLOTS)] = true;
                }
            }
        }

        for (int cell = 0; cell < SpatialTrafficLedger.CELLS; cell++) {
            int reached = 0;
            for (boolean seen : covered.get(cell)) {
                if (seen) reached++;
            }
            assertEquals(SLOTS, reached,
                "cell " + cell + " must reach every column slot after " + passes + " passes");
        }
    }

    @Test
    void cursorsAreIndependentPerCell() {
        SpatialTrafficLedger ledger = new SpatialTrafficLedger();
        ledger.nextSampleCursor(5, PER_PASS);

        for (int cell = 0; cell < SpatialTrafficLedger.CELLS; cell++) {
            int expected = cell == 5 ? PER_PASS : 0;
            assertEquals(expected, ledger.getSampleCursor(cell),
                "advancing one cell must not move another cell's cursor");
        }
    }

    @Test
    void legacySingleArgumentStillAdvanceCellZero() {
        SpatialTrafficLedger ledger = new SpatialTrafficLedger();
        assertNotEquals(0, PER_PASS);
        assertEquals(0, ledger.nextSampleCursor(PER_PASS));
        assertEquals(PER_PASS, ledger.getSampleCursor(0));
        for (int cell = 1; cell < SpatialTrafficLedger.CELLS; cell++) {
            assertEquals(0, ledger.getSampleCursor(cell));
        }
    }

    @Test
    void perCellCursorsRoundTripThroughNbt() {
        SpatialTrafficLedger ledger = new SpatialTrafficLedger();
        for (int cell = 0; cell < SpatialTrafficLedger.CELLS; cell++) {
            for (int i = 0; i <= cell; i++) {
                ledger.nextSampleCursor(cell, PER_PASS);
            }
        }

        NbtCompound nbt = ledger.toNbt();
        SpatialTrafficLedger restored = SpatialTrafficLedger.fromNbt(nbt);

        for (int cell = 0; cell < SpatialTrafficLedger.CELLS; cell++) {
            assertEquals(ledger.getSampleCursor(cell), restored.getSampleCursor(cell),
                "cell " + cell + " cursor must survive persistence");
        }
    }

    @Test
    void legacySingleCursorRecordSeedsEveryCellWithoutSharing() {
        NbtCompound legacy = new NbtCompound();
        legacy.putInt("cursor", 5);
        legacy.put("cells", new net.minecraft.nbt.NbtList());

        SpatialTrafficLedger restored = SpatialTrafficLedger.fromNbt(legacy);
        for (int cell = 0; cell < SpatialTrafficLedger.CELLS; cell++) {
            assertEquals(5, restored.getSampleCursor(cell),
                "a legacy chunk-wide cursor becomes each cell's starting phase");
        }

        // The cells must still be independent after migration.
        restored.nextSampleCursor(3, PER_PASS);
        assertEquals(5 + PER_PASS, restored.getSampleCursor(3));
        assertEquals(5, restored.getSampleCursor(4));
    }

    @Test
    void zeroCursorsSerializeAsAbsentAndLoadAsZero() {
        SpatialTrafficLedger ledger = new SpatialTrafficLedger();
        NbtCompound nbt = ledger.toNbt();
        assertTrue(!nbt.contains("cursors"), "all-zero cursors add no NBT weight");

        SpatialTrafficLedger restored = SpatialTrafficLedger.fromNbt(nbt);
        for (int cell = 0; cell < SpatialTrafficLedger.CELLS; cell++) {
            assertEquals(0, restored.getSampleCursor(cell));
        }
    }
}

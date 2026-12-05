package com.utdmod.tension;

import com.utdmod.field.RoadWearModel;
import com.utdmod.field.RoadWearModel.Composition;
import com.utdmod.field.RoadWearModel.RoadStage;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Regression coverage for the organic road-formation subsystem: the 4x4 spatial traffic ledger
 * ({@link SpatialTrafficLedger}), the pure progressive wear model ({@link RoadWearModel}) and the
 * spatial persistence/migration contract added at {@code FIELD_CONTRACT_VERSION = 4}.
 *
 * <p>These are world-free tests of the decision and state layers. Block mutation (the
 * {@code ServerWorld} path in {@code SpatialBehaviorHelper.wearColumnTo} / {@code GrassWearActuator})
 * is exercised by runtime validation, not here.
 */
class SpatialRoadWearTest {

    private static ChunkPos p(int x, int z) {
        return new ChunkPos(x, z);
    }

    private static SpatialTrafficLedger ledger(ChunkTensionData data, ChunkPos pos) {
        return data.getOrCreateSpatialTraffic(pos);
    }

    // -----------------------------------------------------------------------
    // Spatial attribution
    // -----------------------------------------------------------------------

    @Test
    void straightTraversalIsAttributedToTheCellsItCrosses() {
        ChunkTensionData data = new ChunkTensionData();
        // A 15-block pass along X at z=200.5 inside chunk (19,12): local z 8.5 -> row gz=2,
        // local x 0.5..15.5 -> columns gx 0..3, i.e. cell indices 8,9,10,11.
        data.addSpatialTrafficSegment(304.5, 200.5, 319.5, 200.5);

        SpatialTrafficLedger led = data.getSpatialTraffic(p(19, 12));
        assertNotNull(led, "A traversed chunk must have a spatial ledger");
        for (int index : new int[] {8, 9, 10, 11}) {
            assertTrue(led.getExposure(index) > 0.0,
                "Cell " + index + " on the traversed row must receive exposure");
        }
        // Cells off the route (other rows / unreached columns) stay untouched.
        assertEquals(0.0, led.getExposure(0), 0.0);
        assertEquals(0.0, led.getExposure(4), 0.0);
        assertEquals(0.0, led.getExposure(12), 0.0);
        assertEquals(0.0, led.getExposure(15), 0.0);
    }

    @Test
    void oneTickSegmentSplitsAcrossTheChunkBoundary() {
        ChunkTensionData data = new ChunkTensionData();
        // Crossing from chunk 18 into 20 past chunk 19, exactly like the chunk ledger test.
        data.addSpatialTrafficSegment(303.5, 200.5, 320.5, 200.5);

        SpatialTrafficLedger left = data.getSpatialTraffic(p(18, 12));
        SpatialTrafficLedger mid = data.getSpatialTraffic(p(19, 12));
        SpatialTrafficLedger right = data.getSpatialTraffic(p(20, 12));
        assertNotNull(left);
        assertNotNull(mid);
        assertNotNull(right);
        assertTrue(left.maxExposure() > 0.0);
        assertTrue(mid.maxExposure() > 0.0);
        assertTrue(right.maxExposure() > 0.0);
        // The full 16-block interior dominates the two 0.5-block edge fragments.
        assertTrue(mid.maxExposure() > left.maxExposure());
        assertTrue(mid.maxExposure() > right.maxExposure());
    }

    @Test
    void fastMovementDoesNotSkipIntermediateCells() {
        ChunkTensionData data = new ChunkTensionData();
        // A single large displacement (e.g. an elytra tick) along a diagonal. Interpolation at
        // 0.25-block spacing must touch every cell the line passes through, not just its ends.
        data.addSpatialTrafficSegment(304.0, 192.0, 319.0, 207.0);

        SpatialTrafficLedger led = data.getSpatialTraffic(p(19, 12));
        assertNotNull(led);
        int touched = 0;
        for (int i = 0; i < SpatialTrafficLedger.CELLS; i++) {
            if (led.getExposure(i) > 0.0) touched++;
        }
        assertTrue(touched >= 4,
            "A diagonal crossing must be attributed to several cells, not two endpoints");
    }

    @Test
    void stationaryAndNonFiniteSegmentsDepositNothing() {
        ChunkTensionData data = new ChunkTensionData();
        data.addSpatialTrafficSegment(310.0, 200.0, 310.0, 200.0);
        data.addSpatialTrafficSegment(Double.NaN, 200.0, 310.0, 200.0);
        data.addSpatialTrafficSegment(310.0, 200.0, Double.POSITIVE_INFINITY, 200.0);

        assertNull(data.getSpatialTraffic(p(19, 12)),
            "No movement must leave no spatial ledger entry");
    }

    @Test
    void unrelatedCellsAndChunksRemainAtZero() {
        ChunkTensionData data = new ChunkTensionData();
        data.addSpatialTrafficSegment(304.5, 200.5, 319.5, 200.5);

        SpatialTrafficLedger led = data.getSpatialTraffic(p(19, 12));
        double sum = 0.0;
        for (int i = 0; i < SpatialTrafficLedger.CELLS; i++) {
            sum += led.getExposure(i);
        }
        assertEquals(15.0, sum, 1e-6, "All depositions must stay on the traversed route");
        assertNull(data.getSpatialTraffic(p(40, 40)),
            "A chunk that was never traversed must have no ledger");
    }

    // -----------------------------------------------------------------------
    // Curves, branches and width
    // -----------------------------------------------------------------------

    @Test
    void curvedRouteOccupiesCellsInMoreThanOneRow() {
        ChunkTensionData data = new ChunkTensionData();
        // An L-shaped route: east along row z=194.5 then south along column x=314.5.
        data.addSpatialTrafficSegment(304.5, 194.5, 314.5, 194.5);
        data.addSpatialTrafficSegment(314.5, 194.5, 314.5, 202.5);

        SpatialTrafficLedger led = data.getSpatialTraffic(p(19, 12));
        assertNotNull(led);
        // Row gz=0 (z 192..196) and row gz=2 (z 200..204) must both be present.
        boolean row0 = false;
        boolean row2 = false;
        for (int i = 0; i < SpatialTrafficLedger.CELLS; i++) {
            if (led.getExposure(i) > 0.0) {
                int gz = SpatialTrafficLedger.cellGridZ(i);
                if (gz == 0) row0 = true;
                if (gz == 2) row2 = true;
            }
        }
        assertTrue(row0, "Horizontal leg must occupy the first row");
        assertTrue(row2, "Vertical leg must occupy a later row");
    }

    @Test
    void branchingRoutesOccupySeparateCellsWithAGap() {
        ChunkTensionData data = new ChunkTensionData();
        // Two parallel branches in row 0 and row 3, leaving the middle rows untravelled.
        data.addSpatialTrafficSegment(304.5, 194.5, 319.5, 194.5);
        data.addSpatialTrafficSegment(304.5, 205.5, 319.5, 205.5);

        SpatialTrafficLedger led = data.getSpatialTraffic(p(19, 12));
        assertTrue(led.getExposure(0) > 0.0 || led.getExposure(1) > 0.0);
        assertTrue(led.getExposure(12) > 0.0 || led.getExposure(13) > 0.0);
        assertEquals(0.0, led.getExposure(4), 0.0, "Middle row must stay untravelled");
        assertEquals(0.0, led.getExposure(8), 0.0, "Middle row must stay untravelled");
    }

    @Test
    void broaderTrafficDistributionTouchesMoreCellsThanANarrowLine() {
        ChunkTensionData narrow = new ChunkTensionData();
        ChunkTensionData broad = new ChunkTensionData();
        // Narrow: repeated passes on one row.
        for (int i = 0; i < 4; i++) {
            narrow.addSpatialTrafficSegment(304.5, 200.5, 319.5, 200.5);
        }
        // Broad: same total distance spread over three rows.
        for (int i = 0; i < 4; i++) {
            broad.addSpatialTrafficSegment(304.5, 198.5, 319.5, 198.5);
            broad.addSpatialTrafficSegment(304.5, 200.5, 319.5, 200.5);
            broad.addSpatialTrafficSegment(304.5, 202.5, 319.5, 202.5);
        }

        int narrowCells = countTouched(narrow.getSpatialTraffic(p(19, 12)));
        int broadCells = countTouched(broad.getSpatialTraffic(p(19, 12)));
        assertTrue(broadCells > narrowCells,
            "A broad traffic distribution must occupy more cells than a narrow line");
    }

    private static int countTouched(SpatialTrafficLedger led) {
        assertNotNull(led);
        int count = 0;
        for (int i = 0; i < SpatialTrafficLedger.CELLS; i++) {
            if (led.getExposure(i) > 0.0) count++;
        }
        return count;
    }

    // -----------------------------------------------------------------------
    // Decay: movement exposure vs durable physical wear
    // -----------------------------------------------------------------------

    @Test
    void spatialExposureDecaysWithTheTraversalHalfLife() {
        ChunkTensionData data = new ChunkTensionData();
        data.addSpatialTrafficSegment(304.5, 200.5, 319.5, 200.5);
        SpatialTrafficLedger led = data.getSpatialTraffic(p(19, 12));
        double start = led.getExposure(9);

        int steps = (int) Math.round(ChunkTensionData.TRAVERSAL_HALF_LIFE_SECONDS
            / ParameterSet.INTEGRATION_DT_SECONDS);
        for (int i = 0; i < steps; i++) data.decayTraversalExposure();

        assertEquals(start * 0.5, led.getExposure(9), 0.5,
            "One traversal half-life must halve movement exposure");
    }

    @Test
    void durableWearOutlivesMovementExposureDecay() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = p(19, 12);
        SpatialTrafficLedger led = ledger(data, pos);
        led.addSegment(304.5, 200.5, 319.5, 200.5);
        int index = 9;
        led.raiseDurableWear(index, 50.0);

        int steps = (int) Math.round(ChunkTensionData.TRAVERSAL_HALF_LIFE_SECONDS
            / ParameterSet.INTEGRATION_DT_SECONDS);
        for (int i = 0; i < steps; i++) data.decayTraversalExposure();

        assertTrue(led.getDurableWear(index) > led.getExposure(index) * 10.0,
            "Physical wear must relax far more slowly than movement exposure");
    }

    @Test
    void fullyRelaxedLedgersArePruned() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = p(19, 12);
        data.addSpatialTrafficSegment(304.5, 200.5, 319.5, 200.5);
        assertNotNull(data.getSpatialTraffic(pos));

        // Aggressive but legal decay step drops every cell under the prune epsilon.
        data.getOrCreateSpatialTraffic(pos).decay(0.0, 0.0);
        data.decayTraversalExposure();

        assertNull(data.getSpatialTraffic(pos),
            "A ledger with no remaining exposure or wear must be pruned");
    }

    // -----------------------------------------------------------------------
    // Progressive wear model
    // -----------------------------------------------------------------------

    @Test
    void stageThresholdsAreMonotonic() {
        assertEquals(RoadStage.NATURAL, RoadWearModel.stageFor(0.0));
        assertEquals(RoadStage.NATURAL, RoadWearModel.stageFor(RoadWearModel.STAGE1_THRESHOLD - 0.1));
        assertEquals(RoadStage.INITIAL_WEAR, RoadWearModel.stageFor(RoadWearModel.STAGE1_THRESHOLD));
        assertEquals(RoadStage.ESTABLISHED_TRAIL, RoadWearModel.stageFor(RoadWearModel.STAGE2_THRESHOLD));
        assertEquals(RoadStage.ESTABLISHED_ROAD, RoadWearModel.stageFor(RoadWearModel.STAGE3_THRESHOLD));
    }

    @Test
    void stageDowngradeRequiresFallingBelowTheHysteresisFloor() {
        // Just below the trail threshold but within hysteresis: stay an established trail.
        assertEquals(RoadStage.ESTABLISHED_TRAIL, RoadWearModel.stageFor(
            RoadWearModel.STAGE2_THRESHOLD - 1.0, RoadStage.ESTABLISHED_TRAIL));
        // Clearly below the floor: allow the downgrade.
        assertEquals(RoadStage.INITIAL_WEAR, RoadWearModel.stageFor(
            RoadWearModel.STAGE2_THRESHOLD - RoadWearModel.STAGE_HYSTERESIS - 1.0,
            RoadStage.ESTABLISHED_TRAIL));
    }

    @Test
    void smoothingBlendsUsedNeighboursButCannotFabricateWear() {
        SpatialTrafficLedger led = new SpatialTrafficLedger();
        led.raiseDurableWear(5, 100.0); // isolated cell, all orthogonal neighbours empty

        assertEquals(100.0, RoadWearModel.effectiveValue(led, 5), 1e-9,
            "An isolated worn cell must not gain a smoothing bonus");
        assertEquals(0.0, RoadWearModel.effectiveValue(led, 4), 1e-9,
            "Smoothing must not fabricate wear in an unused neighbour");

        // With used orthogonal neighbours, the bounded bonus applies.
        led.raiseDurableWear(4, 100.0);
        led.raiseDurableWear(6, 100.0);
        // Neighbours of cell 5 are 4, 6 (100 each) and 1, 9 (0). Avg = 50, >= 0.5*self.
        assertEquals(100.0 + RoadWearModel.SMOOTHING_WEIGHT * 50.0,
            RoadWearModel.effectiveValue(led, 5), 1e-9);
    }

    @Test
    void compositionDensityIncreasesWithStage() {
        int initial = countWornColumns(RoadStage.INITIAL_WEAR);
        int trail = countWornColumns(RoadStage.ESTABLISHED_TRAIL);
        int road = countWornColumns(RoadStage.ESTABLISHED_ROAD);

        assertTrue(initial < trail, "An established trail must cover more ground than initial wear");
        assertTrue(trail < road, "An established road must cover more ground than a trail");
        assertTrue(initial > 0, "Initial wear must produce at least some exposed ground");
        assertTrue(road > trail, "Road width must exceed trail width");
    }

    private static int countWornColumns(RoadStage stage) {
        int count = 0;
        for (int x = 0; x < 16; x++) {
            for (int z = 0; z < 16; z++) {
                if (RoadWearModel.compositionFor(x, z, stage) != Composition.NONE) count++;
            }
        }
        return count;
    }

    @Test
    void compositionIsDeterministicForAGivenCoordinateAndStage() {
        for (int x = -8; x < 8; x++) {
            for (int z = -8; z < 8; z++) {
                assertEquals(RoadWearModel.compositionFor(x, z, RoadStage.ESTABLISHED_ROAD),
                    RoadWearModel.compositionFor(x, z, RoadStage.ESTABLISHED_ROAD),
                    "Composition must be a pure function of coordinate and stage");
            }
        }
    }

    @Test
    void naturalStageNeverProducesComposition() {
        for (int x = 0; x < 16; x++) {
            for (int z = 0; z < 16; z++) {
                assertEquals(Composition.NONE, RoadWearModel.compositionFor(x, z, RoadStage.NATURAL));
            }
        }
    }

    @Test
    void samplingCursorCyclesWithinBounds() {
        SpatialTrafficLedger led = new SpatialTrafficLedger();
        int slotSize = SpatialTrafficLedger.CELL_SIZE * SpatialTrafficLedger.CELL_SIZE;
        boolean[] covered = new boolean[slotSize];
        int passes = slotSize / RoadWearModel.COLUMNS_PER_CELL;
        for (int i = 0; i < passes; i++) {
            int cursor = led.nextSampleCursor(RoadWearModel.COLUMNS_PER_CELL);
            assertTrue(cursor >= 0 && cursor < SpatialTrafficLedger.CELLS);
            // Each pass covers COLUMNS_PER_CELL consecutive slots from the returned cursor.
            for (int c = 0; c < RoadWearModel.COLUMNS_PER_CELL; c++) {
                covered[Math.floorMod(cursor + c, slotSize)] = true;
            }
        }
        for (boolean s : covered) {
            assertTrue(s, "Bounded sampling must eventually cover every column slot");
        }
    }

    // -----------------------------------------------------------------------
    // Persistence and migration
    // -----------------------------------------------------------------------

    @Test
    void spatialLedgerSurvivesNbtRoundTrip() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = p(19, 12);
        data.addSpatialTrafficSegment(304.5, 200.5, 319.5, 200.5);
        data.getSpatialTraffic(pos).raiseDurableWear(9, 50.0);

        NbtCompound nbt = data.writeNbt(new NbtCompound());
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);

        SpatialTrafficLedger led = restored.getSpatialTraffic(pos);
        assertNotNull(led, "Spatial ledger must survive a save/load round trip");
        SpatialTrafficLedger original = data.getSpatialTraffic(pos);
        for (int i = 0; i < SpatialTrafficLedger.CELLS; i++) {
            assertEquals(original.getExposure(i), led.getExposure(i), 1e-9);
            assertEquals(original.getDurableWear(i), led.getDurableWear(i), 1e-9);
        }
    }

    @Test
    void contractVersionFiveIsCurrent() {
        // v5 (2026-12-03): adds the extent ledger E (sExtent) and the
        // world-time last-access stamp (lastAccessWorldTicks). v1-v4 records
        // migrate (E=0, load-time world stamp).
        assertEquals(5, ChunkTensionData.FIELD_CONTRACT_VERSION);
    }

    @Test
    void preV4RecordsLoadWithNoSpatialTraffic() {
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 19);
        chunk.putInt("z", 12);
        chunk.putInt("state", 0);
        chunk.putInt("fieldContractVersion", 3); // v4 introduced the spatial ledger
        chunk.putDouble("tExposure", 32.0);
        chunk.putDouble("tAxisX", 32.0);
        chunk.putDouble("tAxisZ", 0.0);

        NbtCompound root = new NbtCompound();
        NbtList list = new NbtList();
        list.add(chunk);
        root.put("substrateChunks", list);

        ChunkTensionData restored = ChunkTensionData.fromNbt(root);

        assertEquals(32.0, restored.getTraversalExposure(p(19, 12)), 1e-9,
            "v3 traversal ledger must still load");
        assertNull(restored.getSpatialTraffic(p(19, 12)),
            "A pre-v4 record must load as 'no attributed traffic', not be quarantined");
    }

    @Test
    void malformedSpatialCellsAreIgnoredWithoutCorruption() {
        NbtCompound cellList = new NbtCompound();
        NbtList cells = new NbtList();
        NbtCompound bad = new NbtCompound();
        bad.putInt("i", 999); // out of range
        bad.putDouble("e", 10.0);
        cells.add(bad);
        NbtCompound good = new NbtCompound();
        good.putInt("i", 9);
        good.putDouble("e", 12.0);
        good.putDouble("x", 12.0);
        good.putDouble("z", 0.0);
        good.putDouble("w", 5.0);
        cells.add(good);
        cellList.put("cells", cells);

        SpatialTrafficLedger led = SpatialTrafficLedger.fromNbt(cellList);

        assertEquals(12.0, led.getExposure(9), 1e-9);
        assertEquals(5.0, led.getDurableWear(9), 1e-9);
        assertFalse(led.isEmpty());
    }
}

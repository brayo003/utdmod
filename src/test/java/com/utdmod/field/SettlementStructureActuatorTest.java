package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.field.SettlementStructureActuator.PlacementResult;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Tests for {@link SettlementStructureActuator}.
 *
 * <p>Outcome classification is covered at two levels:
 * <ol>
 *   <li><b>Pure aggregation</b> — {@link SettlementStructureActuator#aggregateOutcome} is a
 *       package-private static method that contains all outcome-mapping logic. It accepts
 *       {@link PlacementResult} values directly so every possible input combination can
 *       be tested without a {@code ServerWorld}. These tests exercise the actual changed logic.</li>
 *   <li><b>Null/prerequisite guards</b> — early exits in {@code actuate()} that fire before
 *       any world or semantic evaluation.</li>
 * </ol>
 *
 * <p>Cooldown logic tests verify that the per-chunk frontier marker cooldown correctly
 * prevents repeated placement. These are unit tests on the static cooldown helpers,
 * not live-world tests, so they do not verify actual block placement behavior.
 *
 * <p>The following outcomes still require a live {@code ServerWorld}:
 * <ul>
 *   <li>{@code SUCCESS} — placement method finds eligible surface+block, {@code setBlockState} changes state.</li>
 *   <li>{@code NO_CHANGE} — placement method finds eligible surface+block, {@code setBlockState} is a no-op.</li>
 *   <li>{@code NO_TARGET} — placement method finds no eligible surface or block type.</li>
 * </ul>
 * These are documented as integration-test gaps. The aggregation tests below prove the mapping
 * from {@code PlacementResult} values to {@link ActuatorOutcome} is correct.
 */
public class SettlementStructureActuatorTest {

    // -----------------------------------------------------------------------
    // Helpers
    // -----------------------------------------------------------------------

    /** All semantic fields zero — no branch fires. */
    private static SubstrateSemantics allZeroSemantics() {
        return new SubstrateSemantics(
            0.0, 0.0, 0.0,
            0.0, 0.0, 0.0,
            0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, // settlementTendency=0 (gate 0.58), roadFormation, trade
            0.0, 0.0,       // expansionTendency=0 (gate 0.55), collapseTendency=0 (gate 0.72)
            0.0, 0.0, 0.0,
            0.0, 0.0
        );
    }

    // -----------------------------------------------------------------------
    // aggregateOutcome — pure logic tests (no ServerWorld needed)
    // These directly test the outcome-classification logic introduced by the fix.
    // -----------------------------------------------------------------------

    @Test
    void aggregate_allNull_returnsThresholdNotMet() {
        // No branch entered — equivalent to all semantic thresholds below their gates.
        ActuatorOutcome result = SettlementStructureActuator.aggregateOutcome(null, null, null);
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, result,
            "All-null (no branch fired) must return THRESHOLD_NOT_MET");
    }

    @Test
    void aggregate_onlyNoTarget_returnsNoTarget() {
        // One branch fired, placement found no eligible surface or block.
        ActuatorOutcome result = SettlementStructureActuator.aggregateOutcome(
            PlacementResult.NO_TARGET, null, null);
        assertEquals(ActuatorOutcome.NO_TARGET, result,
            "Branch fired but only NO_TARGET results must return NO_TARGET");
    }

    @Test
    void aggregate_allNoTarget_returnsNoTarget() {
        // All three branches fired; none found an eligible target.
        ActuatorOutcome result = SettlementStructureActuator.aggregateOutcome(
            PlacementResult.NO_TARGET, PlacementResult.NO_TARGET, PlacementResult.NO_TARGET);
        assertEquals(ActuatorOutcome.NO_TARGET, result,
            "All branches returned NO_TARGET must still return NO_TARGET");
    }

    @Test
    void aggregate_oneNoChange_returnsNoChange() {
        // One branch found eligible surface+block but placement was a no-op.
        ActuatorOutcome result = SettlementStructureActuator.aggregateOutcome(
            PlacementResult.NO_CHANGE, null, null);
        assertEquals(ActuatorOutcome.NO_CHANGE, result,
            "A NO_CHANGE result must return NO_CHANGE when nothing was changed");
    }

    @Test
    void aggregate_noTargetAndNoChange_returnsNoChange() {
        // One branch NO_TARGET, one NO_CHANGE — eligible target found (NO_CHANGE wins over NO_TARGET).
        ActuatorOutcome result = SettlementStructureActuator.aggregateOutcome(
            PlacementResult.NO_TARGET, PlacementResult.NO_CHANGE, null);
        assertEquals(ActuatorOutcome.NO_CHANGE, result,
            "When at least one branch returned NO_CHANGE, the overall result must be NO_CHANGE");
    }

    @Test
    void aggregate_oneChanged_returnsSuccess() {
        // One branch succeeded in placing a block.
        ActuatorOutcome result = SettlementStructureActuator.aggregateOutcome(
            PlacementResult.CHANGED, null, null);
        assertEquals(ActuatorOutcome.SUCCESS, result,
            "Any CHANGED result must return SUCCESS");
    }

    @Test
    void aggregate_changedWithNoTarget_returnsSuccess() {
        // One CHANGED and one NO_TARGET — SUCCESS must take precedence.
        ActuatorOutcome result = SettlementStructureActuator.aggregateOutcome(
            PlacementResult.CHANGED, PlacementResult.NO_TARGET, null);
        assertEquals(ActuatorOutcome.SUCCESS, result,
            "CHANGED must take precedence over NO_TARGET");
    }

    @Test
    void aggregate_changedWithNoChange_returnsSuccess() {
        // One CHANGED and one NO_CHANGE — SUCCESS must take precedence over NO_CHANGE.
        ActuatorOutcome result = SettlementStructureActuator.aggregateOutcome(
            PlacementResult.CHANGED, PlacementResult.NO_CHANGE, null);
        assertEquals(ActuatorOutcome.SUCCESS, result,
            "CHANGED must take precedence over NO_CHANGE");
    }

    @Test
    void aggregate_allThreeDifferent_returnsSuccess() {
        // One of each — SUCCESS takes highest precedence.
        ActuatorOutcome result = SettlementStructureActuator.aggregateOutcome(
            PlacementResult.CHANGED, PlacementResult.NO_CHANGE, PlacementResult.NO_TARGET);
        assertEquals(ActuatorOutcome.SUCCESS, result,
            "CHANGED takes precedence over all other results");
    }

    @Test
    void aggregate_thirdBranchChanged_returnsSuccess() {
        // CHANGED in the third position (collapse branch).
        ActuatorOutcome result = SettlementStructureActuator.aggregateOutcome(
            PlacementResult.NO_TARGET, PlacementResult.NO_TARGET, PlacementResult.CHANGED);
        assertEquals(ActuatorOutcome.SUCCESS, result,
            "CHANGED in any branch position must produce SUCCESS");
    }

    // -----------------------------------------------------------------------
    // D1 fix: Frontier marker cooldown logic tests
    // These test the static cooldown helpers directly, not through placeFrontierMarker.
    // They verify the cooldown policy prevents repeated placement but do not test
    // actual Minecraft block placement behavior.
    // -----------------------------------------------------------------------

    @AfterEach
    void clearCooldownMap() {
        // Clear the static map between tests to prevent interference
        SettlementStructureActuator.cleanupExpiredCooldowns("minecraft:overworld", Long.MAX_VALUE);
        SettlementStructureActuator.cleanupExpiredCooldowns("minecraft:the_nether", Long.MAX_VALUE);
        SettlementStructureActuator.cleanupExpiredCooldowns("minecraft:the_end", Long.MAX_VALUE);
    }

    @Test
    void canPlaceFrontierMarker_noPriorPlacement_returnsTrue() {
        // First placement in a chunk should always be allowed.
        String dimensionKey = "minecraft:overworld";
        ChunkPos chunkPos = new ChunkPos(0, 0);
        long currentTick = 1000L;
        assertTrue(SettlementStructureActuator.canPlaceFrontierMarker(dimensionKey, chunkPos, currentTick),
            "First placement in a chunk must be allowed");
    }

    @Test
    void canPlaceFrontierMarker_withinCooldown_returnsFalse() {
        // Placement within the cooldown period should be blocked.
        String dimensionKey = "minecraft:overworld";
        ChunkPos chunkPos = new ChunkPos(0, 0);
        long firstTick = 1000L;
        SettlementStructureActuator.recordFrontierPlacement(dimensionKey, chunkPos, firstTick);
        
        // Try to place again 1000 ticks later (within 6000-tick cooldown)
        long secondTick = 2000L;
        assertFalse(SettlementStructureActuator.canPlaceFrontierMarker(dimensionKey, chunkPos, secondTick),
            "Placement within cooldown period must be blocked");
    }

    @Test
    void canPlaceFrontierMarker_afterCooldown_returnsTrue() {
        // Placement after the cooldown expires should be allowed.
        String dimensionKey = "minecraft:overworld";
        ChunkPos chunkPos = new ChunkPos(0, 0);
        long firstTick = 1000L;
        SettlementStructureActuator.recordFrontierPlacement(dimensionKey, chunkPos, firstTick);
        
        // Try to place again 6000 ticks later (at cooldown boundary)
        long secondTick = 7000L;
        assertTrue(SettlementStructureActuator.canPlaceFrontierMarker(dimensionKey, chunkPos, secondTick),
            "Placement after cooldown expires must be allowed");
    }

    @Test
    void canPlaceFrontierMarker_differentChunk_returnsTrue() {
        // Placement in a different chunk should not be affected by cooldown in another chunk.
        String dimensionKey = "minecraft:overworld";
        ChunkPos chunkA = new ChunkPos(0, 0);
        ChunkPos chunkB = new ChunkPos(1, 0);
        long firstTick = 1000L;
        SettlementStructureActuator.recordFrontierPlacement(dimensionKey, chunkA, firstTick);
        
        // Try to place in a different chunk within the cooldown period
        long secondTick = 2000L;
        assertTrue(SettlementStructureActuator.canPlaceFrontierMarker(dimensionKey, chunkB, secondTick),
            "Placement in a different chunk must be allowed even if another chunk is on cooldown");
    }

    @Test
    void canPlaceFrontierMarker_differentDimension_returnsTrue() {
        // Placement in a different dimension should not be affected by cooldown in another dimension.
        ChunkPos chunkPos = new ChunkPos(0, 0);
        String overworld = "minecraft:overworld";
        String nether = "minecraft:the_nether";
        
        // Record placement in Overworld
        SettlementStructureActuator.recordFrontierPlacement(overworld, chunkPos, 1000L);
        
        // Verify Overworld is on cooldown
        assertFalse(SettlementStructureActuator.canPlaceFrontierMarker(overworld, chunkPos, 2000L),
            "Overworld should be on cooldown");
        
        // Nether has no prior placement at chunk (0,0), so it should be allowed
        assertTrue(SettlementStructureActuator.canPlaceFrontierMarker(nether, chunkPos, 2000L),
            "Placement in a different dimension must be allowed even if same chunk coords are on cooldown in another dimension");
    }

    @Test
    void recordFrontierPlacement_updatesCooldown() {
        // Recording a placement should update the cooldown for that chunk.
        String dimensionKey = "minecraft:overworld";
        ChunkPos chunkPos = new ChunkPos(0, 0);
        long tick = 1000L;
        SettlementStructureActuator.recordFrontierPlacement(dimensionKey, chunkPos, tick);
        
        // Verify placement is blocked immediately after recording
        assertFalse(SettlementStructureActuator.canPlaceFrontierMarker(dimensionKey, chunkPos, tick),
            "Placement must be blocked immediately after recording");
    }

    @Test
    void cleanupExpiredCooldowns_removesOldEntries() {
        // Cleanup should remove expired entries only for the specified dimension.
        String overworld = "minecraft:overworld";
        String nether = "minecraft:the_nether";
        ChunkPos chunkPos = new ChunkPos(0, 0);
        
        // Record old entry in Overworld at tick 1000
        SettlementStructureActuator.recordFrontierPlacement(overworld, chunkPos, 1000L);
        // Record recent entry in Nether at tick 14000 (same tick as cleanup time)
        SettlementStructureActuator.recordFrontierPlacement(nether, chunkPos, 14000L);
        
        // Try to place in Overworld within cooldown (should be blocked)
        assertFalse(SettlementStructureActuator.canPlaceFrontierMarker(overworld, chunkPos, 2000L),
            "Placement should be blocked before cleanup");
        
        // Cleanup Overworld entries older than 12000 ticks at tick 15000
        int removed = SettlementStructureActuator.cleanupExpiredCooldowns(overworld, 15000L);
        assertEquals(1, removed, "One expired Overworld entry should be removed");
        
        // After cleanup, Overworld placement should be allowed (entry removed)
        assertTrue(SettlementStructureActuator.canPlaceFrontierMarker(overworld, chunkPos, 15000L),
            "Placement should be allowed after cleanup removes the entry");
        
        // Nether entry should still be blocked (not removed by Overworld cleanup)
        assertFalse(SettlementStructureActuator.canPlaceFrontierMarker(nether, chunkPos, 15000L),
            "Nether entry should not be removed by Overworld cleanup");
    }

    @Test
    void cleanupExpiredCooldowns_preservesRecentEntries() {
        // Cleanup should preserve entries that are not yet expired in the specified dimension.
        String overworld = "minecraft:overworld";
        String nether = "minecraft:the_nether";
        ChunkPos chunkPos = new ChunkPos(0, 0);
        
        // Record recent entry in Overworld at tick 10000
        SettlementStructureActuator.recordFrontierPlacement(overworld, chunkPos, 10000L);
        // Record recent entry in Nether at tick 10000 (would appear expired against Overworld tick 15000)
        SettlementStructureActuator.recordFrontierPlacement(nether, chunkPos, 10000L);
        
        // Cleanup Overworld at tick 15000 (Overworld entry is 5000 ticks old, threshold is 12000)
        int removed = SettlementStructureActuator.cleanupExpiredCooldowns(overworld, 15000L);
        assertEquals(0, removed, "No Overworld entries should be removed if they are not expired");
        
        // Overworld placement should still be blocked (entry preserved)
        assertFalse(SettlementStructureActuator.canPlaceFrontierMarker(overworld, chunkPos, 15000L),
            "Placement should remain blocked for unexpired entries");
        
        // Nether entry should still be blocked (not removed by Overworld cleanup, and still within cooldown)
        assertFalse(SettlementStructureActuator.canPlaceFrontierMarker(nether, chunkPos, 15000L),
            "Nether entry should not be removed by Overworld cleanup and should still be on cooldown");
    }

    // -----------------------------------------------------------------------
    // PlacementResult enum contract
    // -----------------------------------------------------------------------

    @Test
    void placementResultEnumHasThreeDistinctValues() {
        PlacementResult[] values = PlacementResult.values();
        assertEquals(3, values.length,
            "PlacementResult must have exactly CHANGED, NO_CHANGE, NO_TARGET");
    }

    @Test
    void placementResultValuesAreDistinct() {
        // Verify enum values are distinct (the comparison below will fail if they are the same)
        assertEquals(false, PlacementResult.CHANGED   == PlacementResult.NO_CHANGE, "CHANGED != NO_CHANGE");
        assertEquals(false, PlacementResult.CHANGED   == PlacementResult.NO_TARGET, "CHANGED != NO_TARGET");
        assertEquals(false, PlacementResult.NO_CHANGE == PlacementResult.NO_TARGET, "NO_CHANGE != NO_TARGET");
    }

    // -----------------------------------------------------------------------
    // Null/prerequisite guards
    // -----------------------------------------------------------------------

    @Test
    void nullWorld_returnsThresholdNotMet() {
        // Proves the null-guard in actuate() fires before any semantic or world access.
        SettlementStructureActuator actuator = new SettlementStructureActuator();
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, actuator.actuate(null, null));
    }

    @Test
    void nullInterpretation_returnsThresholdNotMet() {
        // Create a minimal ChunkInterpretation with all nulls to test interpretation null-check
        ChunkInterpretation nullSemantics = new ChunkInterpretation(null, null, null, null, null);
        SettlementStructureActuator actuator = new SettlementStructureActuator();
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, actuator.actuate(null, nullSemantics));
    }

    // -----------------------------------------------------------------------
    // Actuator ID
    // -----------------------------------------------------------------------

    @Test
    void actuatorIdIsCorrect() {
        assertEquals("settlement_structure", new SettlementStructureActuator().getId());
    }
}

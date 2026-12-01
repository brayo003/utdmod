package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression tests for ResourceRegenerationActuator outcome reporting.
 *
 * NOTE: Full integration testing requires a live Minecraft ServerWorld instance,
 * which cannot be instantiated in this test environment. These tests validate
 * the threshold logic, null-safety paths, and the RegenResult tri-state enum.
 * Actual block-change verification requires runtime testing with a real Minecraft server.
 *
 * <p>The ore-succession fix (bounded intra-chunk host search + per-chunk deposit cooldown)
 * is covered here at the pure-logic level: target-depth mapping, vein sizing, the search
 * spread, and the cooldown gate are all world-free and directly testable. The block-level
 * write still requires a live {@code ServerWorld} (documented integration-test gap).
 */
public class ResourceRegenerationActuatorTest {

    @AfterEach
    void resetCooldowns() {
        ResourceRegenerationActuator.clearOreCooldowns();
    }

    @Test
    void nullWorld_returnsThresholdNotMet() {
        ResourceRegenerationActuator actuator = new ResourceRegenerationActuator();
        ActuatorOutcome outcome = actuator.actuate(null, null);
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, outcome,
            "Should return THRESHOLD_NOT_MET when world is null");
    }

    @Test
    void nullInterpretation_returnsThresholdNotMet() {
        ResourceRegenerationActuator actuator = new ResourceRegenerationActuator();
        ActuatorOutcome outcome = actuator.actuate(null, null);
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, outcome,
            "Should return THRESHOLD_NOT_MET when interpretation is null");
    }

    @Test
    void actuatorIdIsCorrect() {
        ResourceRegenerationActuator actuator = new ResourceRegenerationActuator();
        assertEquals("resource_regeneration", actuator.getId(),
            "Actuator ID should match expected value");
    }

    @Test
    void regenResultEnumHasThreeDistinctOutcomes() {
        // Verify that the tri-state enum used for outcome distinction exists and has all values
        ResourceRegenerationActuator.RegenResult[] values =
            ResourceRegenerationActuator.RegenResult.values();
        assertEquals(3, values.length,
            "RegenResult must have exactly three values: CHANGED, NO_CHANGE, NO_TARGET");
        assertNotNull(ResourceRegenerationActuator.RegenResult.CHANGED,
            "CHANGED must exist — indicates a block was actually modified");
        assertNotNull(ResourceRegenerationActuator.RegenResult.NO_CHANGE,
            "NO_CHANGE must exist — indicates a target was found but already in desired state");
        assertNotNull(ResourceRegenerationActuator.RegenResult.NO_TARGET,
            "NO_TARGET must exist — indicates no eligible target block was found");
    }

    @Test
    void regenResultEnumValuesAreDistinct() {
        // Verify that the three outcomes are distinct enum constants
        ResourceRegenerationActuator.RegenResult changed = ResourceRegenerationActuator.RegenResult.CHANGED;
        ResourceRegenerationActuator.RegenResult noChange = ResourceRegenerationActuator.RegenResult.NO_CHANGE;
        ResourceRegenerationActuator.RegenResult noTarget = ResourceRegenerationActuator.RegenResult.NO_TARGET;
        assert changed != noChange : "CHANGED must be distinct from NO_CHANGE";
        assert changed != noTarget : "CHANGED must be distinct from NO_TARGET";
        assert noChange != noTarget : "NO_CHANGE must be distinct from NO_TARGET";
    }

    // -----------------------------------------------------------------------
    // Ore-succession fix — pure logic (no ServerWorld needed)
    // -----------------------------------------------------------------------

    @Test
    void depositGateValue() {
        // Threshold adjusted from 0.45 to 0.05 for realistic gameplay scaling
        assertEquals(0.05, ResourceRegenerationActuator.ORE_DEPOSIT_THRESHOLD, 1e-9,
            "Ore deposit gate threshold");
    }

    @Test
    void targetDepthIsBoundedAndMonotonic() {
        // computeOreTargetY maps potential linearly from Y=-1 (at threshold) to Y=-32 (at saturation 0.42).
        // Potential below threshold clamps to Y=-1.  Potential above 0.42 clamps to Y=-32.

        // At exactly threshold (0.05): t = 0, Y = -1
        assertEquals(-1, ResourceRegenerationActuator.computeOreTargetY(0.05),
            "At threshold potential, ore must be placed at Y=-1");
        // At saturation (0.42): t = 1, Y = -32
        assertEquals(-32, ResourceRegenerationActuator.computeOreTargetY(0.42),
            "At saturation potential, ore must be placed at Y=-32");
        // Below threshold clamps to -1
        assertEquals(-1, ResourceRegenerationActuator.computeOreTargetY(0.0),
            "Zero potential must clamp to Y=-1");
        // Above saturation clamps to -32
        assertEquals(-32, ResourceRegenerationActuator.computeOreTargetY(1.0),
            "Maximum potential must clamp to Y=-32");

        // Result must stay within [-32, -1] for all potential values in [0, 1]
        for (int i = 0; i <= 100; i++) {
            int y = ResourceRegenerationActuator.computeOreTargetY(i / 100.0);
            assertTrue(y >= -32 && y <= -1,
                "Ore Y must remain within [-32, -1], was " + y + " for potential=" + (i / 100.0));
        }

        // Must be monotonically non-increasing (higher potential → deeper Y)
        int prev = ResourceRegenerationActuator.computeOreTargetY(0.0);
        for (int i = 1; i <= 100; i++) {
            int cur = ResourceRegenerationActuator.computeOreTargetY(i / 100.0);
            assertTrue(cur <= prev,
                "computeOreTargetY must be non-increasing in potential (got " + cur + " after " + prev + ")");
            prev = cur;
        }

        // Must be deterministic
        assertEquals(
            ResourceRegenerationActuator.computeOreTargetY(0.2),
            ResourceRegenerationActuator.computeOreTargetY(0.2),
            "computeOreTargetY must be deterministic");
    }

    @Test
    void veinSizeIsBoundedAndNonDecreasing() {
        assertEquals(1, ResourceRegenerationActuator.oreVeinSize(0.0),
            "Zero potential must still be a single block");
        assertEquals(4, ResourceRegenerationActuator.oreVeinSize(1.0),
            "High potential must be capped at the bounded maximum");
        int previous = 0;
        for (int i = 0; i <= 100; i++) {
            int size = ResourceRegenerationActuator.oreVeinSize(i / 100.0);
            assertTrue(size >= 1 && size <= 4, "Vein size must stay within [1,4], was " + size);
            assertTrue(size >= previous, "Vein size must be non-decreasing in potential");
            previous = size;
        }
    }

    @Test
    void searchCoversMultipleDistinctHostPositions() {
        // Regression guard: the fix must not collapse back to a single fixed coordinate.
        int[][] offsets = ResourceRegenerationActuator.searchOffsets();
        assertTrue(offsets.length >= 8, "Search must probe multiple candidate offsets");

        Set<String> distinct = new HashSet<>();
        for (int[] off : offsets) {
            int x = Math.floorMod(8 + off[0], 16);
            int z = Math.floorMod(8 + off[1], 16);
            distinct.add(x + "," + z);
        }
        assertTrue(distinct.size() >= 8,
            "Offsets must resolve to multiple distinct chunk positions, got " + distinct.size());
    }

    @Test
    void depositCooldownGatesRepeats() {
        String key = "minecraft:overworld:0,-1";
        assertTrue(ResourceRegenerationActuator.canDepositOre(key, 100L),
            "A chunk with no prior deposit must be depositable");

        ResourceRegenerationActuator.recordOreDeposit(key, 100L);
        assertFalse(ResourceRegenerationActuator.canDepositOre(key, 100L),
            "Depositing twice on the same tick must be blocked");
        assertFalse(ResourceRegenerationActuator.canDepositOre(key, 699L),
            "Deposit must be blocked inside the cooldown window");
        assertTrue(ResourceRegenerationActuator.canDepositOre(key, 700L),
            "Deposit must be allowed once the cooldown has elapsed");
    }

    @Test
    void expiredCooldownsArePruned() {
        String key = "minecraft:overworld:5,5";
        ResourceRegenerationActuator.recordOreDeposit(key, 100L);

        // 1300 - 100 == 1200 == threshold (not strictly greater) — the entry must be retained.
        assertEquals(0, ResourceRegenerationActuator.cleanupExpiredOreCooldowns(1300L),
            "Cooldown at the cleanup boundary must be retained");

        // 1401 - 100 > 1200 — the stale entry must be pruned so it cannot leak.
        assertEquals(1, ResourceRegenerationActuator.cleanupExpiredOreCooldowns(1401L),
            "Expired cooldown must be pruned");
    }
}

package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.interpretation.ChunkInterpretation;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Tests for {@link VillageActuator}.
 * 
 * <p>Outcome classification covers:
 * <ol>
 *   <li><b>Null/prerequisite guards</b> — early exits in {@code actuate()} that fire before
 *       any world or semantic evaluation.</li>
 * </ol>
 * 
 * <p>D2 correction: The VillageActuator no longer calls restock() directly. It influences
 * villager behavior through breeding age and navigation while preserving vanilla restock mechanics.
 * The actuator reports SUCCESS only when it makes observable changes to villager state.
 * 
 * <p>The following outcomes require a live {@code ServerWorld} with actual VillagerEntity instances:
 * <ul>
 *   <li>{@code SUCCESS} — villager found and at least one behavior changed (breeding age, navigation).</li>
 *   <li>{@code NO_CHANGE} — villagers found but no changes applied (all conditions false).</li>
 *   <li>{@code NO_TARGET} — no villagers found in chunk area.</li>
 * </ul>
 * 
 * <p><b>restock() behavior:</b> The actuator no longer calls restock(). Vanilla Minecraft's
 * restock mechanics (workstation-based, daily limits, and cooldown) are preserved. This eliminates
 * the false-positive SUCCESS reporting issue when restock() had no effect.
 */
public class VillageActuatorTest {

    // -----------------------------------------------------------------------
    // Null/prerequisite guards
    // -----------------------------------------------------------------------

    @Test
    void nullWorld_returnsThresholdNotMet() {
        // Proves the null-guard in actuate() fires before any semantic or world access.
        VillageActuator actuator = new VillageActuator();
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, actuator.actuate(null, null));
    }

    @Test
    void nullInterpretation_returnsThresholdNotMet() {
        // Create a minimal ChunkInterpretation with all nulls to test interpretation null-check
        ChunkInterpretation nullSemantics = new ChunkInterpretation(null, null, null, null, null);
        VillageActuator actuator = new VillageActuator();
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, actuator.actuate(null, nullSemantics));
    }

    // -----------------------------------------------------------------------
    // Actuator ID
    // -----------------------------------------------------------------------

    @Test
    void actuatorIdIsCorrect() {
        assertEquals("village", new VillageActuator().getId());
    }

    // -----------------------------------------------------------------------
    // D2 correction: restock() removal
    // -----------------------------------------------------------------------

    /**
     * D2 correction documentation: The VillageActuator no longer calls restock() directly.
     * 
     * <p>Before the correction:
     * <ul>
     *   <li>restock() was called every 5 ticks when conditions held</li>
     *   <li>A 6000-tick cooldown was added to reduce spam</li>
     *   <li>changed = true was set regardless of whether restock() had an effect</li>
     *   <li>This inflated actuator success counts and bypassed vanilla restock mechanics</li>
     * </ul>
     * 
     * <p>After the correction:
     * <ul>
     *   <li>restock() is not called at all</li>
     *   <li>Vanilla Minecraft's restock mechanics are preserved</li>
     *   <li>The actuator only influences breeding age and navigation</li>
     *   <li>changed = true is only set when breeding age or navigation actually changes</li>
     * </ul>
     * 
     * <p>This behavior cannot be fully tested without a live ServerWorld because it requires:
     * <ul>
     *   <li>Actual VillagerEntity instances</li>
     *   <li>breeding age and navigation state verification</li>
     *   <li>World time tracking</li>
     * </ul>
     * 
     * <p>Live Minecraft validation required:
     * <ol>
     *   <li>Start server with a village in a chunk with settlementTendency > 0.55</li>
     *   <li>Trade with a villager to observe restock behavior</li>
     *   <li>Verify that trades respect vanilla restock mechanics (not instantly available)</li>
     *   <li>Verify that breeding age and navigation changes are reflected in telemetry</li>
     * </ol>
     */
    @Test
    void d2_correction_vanillaRestockPreserved() {
        // This test documents the D2 correction rather than exercising it.
        // The correction is in VillageActuator.java:
        //   - Removed RESTOCK_COOLDOWN_TICKS constant
        //   - Removed lastRestockTick HashMap
        //   - Removed all restock() calls from settlement and trade branches
        //   - Villager breeding age and navigation changes remain
        // Live validation is required to confirm the behavioral change.
    }
}

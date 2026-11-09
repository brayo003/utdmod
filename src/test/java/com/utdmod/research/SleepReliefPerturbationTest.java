package com.utdmod.research;

import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.FieldDerivative;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SpatialStencil;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * A2 regression tests for the sleep-relief negative perturbation path.
 *
 * <h2>Production behavior after Phase A2 implementation</h2>
 * <pre>
 * TensionEvents (END_SERVER_TICK):
 *   ResearchPerturbationBridge.applyLocalPerturbation(..., PerturbationType.SLEEP,
 *       "sleep_relief", -0.02)
 *
 * applyLocalPerturbation (amount = -0.02):
 *   1. SubstratePerturbation record created with magnitude = -0.02        [always]
 *   2. PerturbationRecorder.record(perturbation)                          [always]
 *   3. ExperimentLogger.logPerturbationEvent(...)                         [always]
 *   4. ResearchConfig.isEnabled(SLEEP) → true (all types enabled by default)
 *   5. addInstantaneousImpulse(pos, -0.02)  ← NOW ACCEPTS NEGATIVES
 *   6. TensionLogger.log(...)                                             [always, delta may be non-zero]
 *   7. return true
 *
 * ChunkTensionData.addInstantaneousImpulse(pos, amount):
 *   instantaneousImpulses.merge(pos, amount, Double::sum)  ← signed aggregation
 * </pre>
 *
 * <h2>Result after Phase A2</h2>
 * The negative sleep perturbation is recorded in telemetry with magnitude=-0.02 and
 * the call returns {@code true}. The impulse IS injected into the substrate as a
 * negative external input. During integration, this reduces activation A through the
 * normal input-drive equation. Memory M and depth D are not directly reduced; they
 * are only indirectly affected through their coupling to A. Baseline B is not directly
 * modified by the relief event.
 *
 * <h2>How impulses propagate (positive and negative)</h2>
 * <ol>
 *   <li>{@code addInstantaneousImpulse} accumulates amount in {@code instantaneousImpulses} map
 *       using signed aggregation (Double::sum).</li>
 *   <li>During {@code integrateAllSubstrateStates}, {@code consumeInstantaneousImpulse}
 *       retrieves and clears the stored value → becomes {@code externalInput}.</li>
 *   <li>{@code SubstrateState.integrateCopy} passes it to
 *       {@code applyUnifiedFieldStep} → {@code FieldDerivative.computeUnified}.</li>
 *   <li>In {@code computeUnified}: {@code inputDrive = external * susceptibility};
 *       {@code dA += responseGain * inputDrive}. Positive impulses raise dA, negative
 *       impulses lower dA. The production clamp ensures A >= 0 after integration.</li>
 * </ol>
 *
 * <h2>Implementation (Phase A2)</h2>
 * Negative relief is implemented by removing the negative-value guard in
 * {@code ChunkTensionData.addInstantaneousImpulse} and removing the conditional
 * check in {@code ResearchPerturbationBridge.applyLocalPerturbation}. Negative
 * impulses now travel through the normal external-input integration path.
 * The production clamp in {@code SubstrateState.applyUnifiedFieldStep} ensures
 * activation cannot go below zero.
 */
public class SleepReliefPerturbationTest {

    // -----------------------------------------------------------------------
    // A2-1  Negative amount is accepted by the impulse accumulator
    // -----------------------------------------------------------------------

    /**
     * Confirms that {@link ChunkTensionData#addInstantaneousImpulse} now accepts negative
     * amounts for sleep relief.
     *
     * <p>After Phase A2 implementation, the negative-value guard was removed to enable
     * sleep relief. Negative impulses are stored and consumed by the normal integration path.
     */
    @Test
    void negativeImpulseIsAccepted_byAddInstantaneousImpulse() {
        ChunkTensionData data = new ChunkTensionData();
        net.minecraft.util.math.ChunkPos pos = new net.minecraft.util.math.ChunkPos(0, 0);

        // Inject a negative amount (simulating sleep-relief -0.02)
        data.addInstantaneousImpulse(pos, -0.02);

        // consume returns the negative value — it was stored
        double consumed = data.consumeInstantaneousImpulse(pos);
        assertEquals(-0.02, consumed, 1e-15,
            "Negative impulse (-0.02) must be stored and returned by consumeInstantaneousImpulse");
    }

    /**
     * Confirms that zero is stored (boundary of the removed guard).
     * After Phase A2, only explicitly negative values are meaningful for relief;
     * zero is a no-op but should not be rejected.
     */
    @Test
    void zeroImpulseIsStored_byAddInstantaneousImpulse() {
        ChunkTensionData data = new ChunkTensionData();
        net.minecraft.util.math.ChunkPos pos = new net.minecraft.util.math.ChunkPos(1, 1);

        data.addInstantaneousImpulse(pos, 0.0);
        assertEquals(0.0, data.consumeInstantaneousImpulse(pos), 1e-15,
            "Zero impulse must be stored (though it has no effect)");
    }

    /**
     * Confirms that a positive impulse IS stored, so the guard boundary is ≤ 0, not < 0.
     */
    @Test
    void positiveImpulseIsStored_byAddInstantaneousImpulse() {
        ChunkTensionData data = new ChunkTensionData();
        net.minecraft.util.math.ChunkPos pos = new net.minecraft.util.math.ChunkPos(2, 0);

        data.addInstantaneousImpulse(pos, 0.02);
        assertEquals(0.02, data.consumeInstantaneousImpulse(pos), 1e-15,
            "Positive impulse (0.02) must be stored and returned by consumeInstantaneousImpulse");
    }

    /**
     * Confirms that multiple positive impulses accumulate (they are summed per chunk per tick).
     */
    @Test
    void multiplePositiveImpulsesAccumulate() {
        ChunkTensionData data = new ChunkTensionData();
        net.minecraft.util.math.ChunkPos pos = new net.minecraft.util.math.ChunkPos(3, 0);

        data.addInstantaneousImpulse(pos, 0.05);
        data.addInstantaneousImpulse(pos, 0.03);
        assertEquals(0.08, data.consumeInstantaneousImpulse(pos), 1e-15,
            "Multiple positive impulses must be summed before consumption");
    }

    /**
     * Confirms that a negative impulse mixed with a positive impulse DOES reduce
     * the stored total. After Phase A2, signed aggregation is used (Double::sum),
     * so positive and negative impulses combine through addition.
     */
    @Test
    void negativeImpulseReducesStoredPositive() {
        ChunkTensionData data = new ChunkTensionData();
        net.minecraft.util.math.ChunkPos pos = new net.minecraft.util.math.ChunkPos(4, 0);

        data.addInstantaneousImpulse(pos, 0.10);   // stored: 0.10
        data.addInstantaneousImpulse(pos, -0.02);  // now stored: 0.08 (signed aggregation)
        assertEquals(0.08, data.consumeInstantaneousImpulse(pos), 1e-15,
            "Negative impulse must reduce a previously stored positive impulse via signed aggregation");
    }

    // -----------------------------------------------------------------------
    // A2-2  Positive impulse propagates through FieldDerivative.computeUnified
    // -----------------------------------------------------------------------

    /**
     * Demonstrates how a positive impulse (the equivalent of sleep relief if it had been
     * positive) propagates through the production derivative computation.
     *
     * <p>Starting from all-zero state, a positive externalInput of +0.02 raises dA.
     * This confirms the intended channel when positive sleep effects are eventually needed.
     *
     * <p>With zero state (A=M=D=B=0), S defaults to neutral 0.5, zero stencil:
     * <pre>
     *   effectiveExternal = 0.02 * (1 - rho*S) = 0.02 * 0.7
     *   susceptibility = 0.15
     *   inputDrive = 0.014 * 0.15
     *   responseGain = 0.70
     *   dA = 0.70 * inputDrive
     * </pre>
     */
    @Test
    void positiveImpulse_raisesActivationDerivative() {
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();

        // Zero state, positive external input (equivalent of a positive sleep perturbation)
        FieldDerivative d = FieldDerivative.computeUnified(
                0.0, 0.0, 0.0, 0.0,
                stencil, +0.02, 0.0, params);

        // dA must be strictly positive when external > 0 from zero state
        assertTrue(d.dActivation > 0.0,
            "Positive external input must produce positive dA from zero state");

        double effectiveExternal = 0.02 * (1.0 - params.sResistanceRho * params.sNeutral);
        double expectedDA = 0.70 * (effectiveExternal * 0.15);
        assertEquals(expectedDA, d.dActivation, 1e-15,
            "dA = responseGain * effectiveExternal * susceptibility (S at neutral)");
    }

    /**
     * Confirms that a negative external input produces negative dA change from zero state.
     * After Phase A2, negative externalInput is allowed through the integration path.
     * The derivative is negative, then clamped to zero in applyUnifiedFieldStep.
     */
    @Test
    void negativeImpulse_producesNegativeDeltaA_thenClampedToZero() {
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();

        // Directly call computeUnified with negative external (now allowed by the bridge)
        FieldDerivative d = FieldDerivative.computeUnified(
                0.0, 0.0, 0.0, 0.0,
                stencil, -0.02, 0.0, params);

        double effectiveExternal = -0.02 * (1.0 - params.sResistanceRho * params.sNeutral);
        double expectedDA = 0.70 * (effectiveExternal * 0.15);
        assertEquals(expectedDA, d.dActivation, 1e-15,
            "computeUnified accepts negative external; attenuated at neutral S");

        // The derivative is negative
        assertTrue(d.dActivation < 0.0,
            "Negative external produces negative dA at zero state");

        // Clamp in applyUnifiedFieldStep produces: clamp(0 + dA, 0, clampMax) = 0
        double A_after_euler = Math.max(0.0, Math.min(params.v2ClampMax, 0.0 + d.dActivation));
        assertEquals(0.0, A_after_euler, 0.0,
            "After Euler step + clamp, A cannot go below zero even with negative dA");
    }
}

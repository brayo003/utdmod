package com.utdmod.coupling;

import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

/**
 * Endogenous ecological contribution to the existing UTD substrate derivative.
 *
 * <h2>Derivation summary</h2>
 *
 * <p>The substrate integrator advances by a <em>per-integration-step increment</em>, not a
 * per-second rate ({@code ParameterSet.INTEGRATION_DT_SECONDS = 0.25 s}). The endogenous source
 * therefore returns an increment in the same units as {@code FieldDerivative}, and is added
 * exactly once to the derivative produced for that step.
 *
 * <p>Only two substrate variables receive an endogenous source, and both are accumulative
 * structural ledgers:
 * <ul>
 *   <li><b>Memory (M)</b> — ecological organic legacy ({@code organicMemoryForcing}) is recorded
 *       as retained field memory. The source uses the same logistic ceiling as intrinsic Memory
 *       formation, so it cannot exceed {@code memoryMaximum}. It is distinct from intrinsic
 *       formation, whose driver is sustained Activation above threshold.</li>
 *   <li><b>Depth (D)</b> — persistent ecological structure ({@code structuralDepthForcing}) is
 *       recorded as field depth. The source is attenuated by the same dynamic capacity
 *       {@code depthMaximum + depthCapacityFromMemory·M/(1+M)} used by the intrinsic depth
 *       ledger, so it cannot exceed the existing capacity envelope.</li>
 * </ul>
 *
 * <p>Activation and Baseline intentionally receive no endogenous source:
 * <ul>
 *   <li>A is a transient perturbation-response variable. Standing ecology must not generate
 *       perpetual activation; physical disturbance already enters through {@code U_ext}.</li>
 *   <li>B is an estimator-like regional baseline; adding ecology would duplicate its existing
 *       persistent-local-signal aggregation and create an unjustified feedback.</li>
 * </ul>
 *
 * <p>Structural Resistance (S) receives an <em>optional, independently switchable</em> ecological
 * reinforcement, disabled by default. It is additive to the existing organisation/recentering/
 * damage balance law and uses its own coefficient
 * ({@code com.utdmod.tension.ParameterSet#substrateEcologicalStructuralResistanceGain} on the
 * tension side). When the
 * feature is disabled or the ecological signal is zero the increment is exactly zero, so the
 * original S equation is recoverable bit-for-bit. The contribution saturates with {@code (1-S)}
 * and is never permitted to override impulse/burst damage or neutral recentering.</p>
 *
 * <p>Both gains are deliberately small fractions of the corresponding intrinsic maximum
 * per-step gain. They are not tuned for visual effect:
 * {@code MEMORY_GAIN_PER_STEP} is 1.1% of the maximum intrinsic Memory formation
 * (~0.036/step), and {@code DEPTH_GAIN_PER_STEP} is 1.6% of the maximum intrinsic Depth ledger
 * (~0.00248/step). See {@code analysis/AWE3_COUPLING_MODEL.md}.
 *
 * <p>The source is non-negative, state-dependent, saturating and deterministic. It is reversible
 * through the existing intrinsic decay of M and D: when ecological forcing falls, the source
 * falls to zero and the unmodified operators relax the accumulated substrate.
 */
public final class EndogenousCoupling {

    /**
     * Maximum Memory increment per integration step at full organic forcing and empty Memory.
     * Units: substrate Memory increment per 0.25 s step.
     */
    public static final double MEMORY_GAIN_PER_STEP = 0.0004;

    /**
     * Maximum Depth increment per integration step at full structural forcing and empty Depth.
     * Units: substrate Depth increment per 0.25 s step.
     */
    public static final double DEPTH_GAIN_PER_STEP = 0.00004;

    /**
     * Default maximum Structural Resistance increment per integration step at full ecological
     * structural forcing and {@code S = 0}. Units: substrate S increment per 0.25 s step.
     * The production value is overridable through
     * {@code com.utdmod.tension.ParameterSet#substrateEcologicalStructuralResistanceGain}.
     */
    public static final double STRUCTURAL_RESISTANCE_GAIN_PER_STEP = 0.0002;

    private static volatile EndogenousProvider provider;

    private EndogenousCoupling() {}

    /**
     * Install the process-wide provider. The production owner is
     * {@code RegionEcologyManager.register()}; harnesses may install their own provider.
     * A later install replaces the previous provider deterministically.
     */
    public static void installProvider(EndogenousProvider newProvider) {
        provider = newProvider;
    }

    /** Remove the provider. Used by tests and by headless harnesses that need the exact baseline. */
    public static void clearProvider() {
        provider = null;
    }

    /** Observational: whether a provider is installed. */
    public static boolean hasProvider() {
        return provider != null;
    }

    /**
     * Sample once for one chunk. A missing provider, missing world or throwing provider yields
     * {@link EndogenousSource#NONE}, which reproduces the uncoupled baseline exactly.
     */
    public static EndogenousSource sample(ServerWorld world, ChunkPos pos) {
        EndogenousProvider current = provider;
        if (current == null || world == null || pos == null) {
            return EndogenousSource.NONE;
        }
        try {
            EndogenousSource sampled = current.sample(world, pos);
            return sampled == null ? EndogenousSource.NONE : sampled;
        } catch (RuntimeException missingRuntimeContext) {
            // Headless/constructor-bypassed worlds may not expose a registry key. No ecological
            // mapping is available in that case, so the mathematically safe result is zero.
            return EndogenousSource.NONE;
        }
    }

    /**
     * Memory source increment. Bounded by the existing Memory logistic ceiling.
     *
     * @param memory        current Memory
     * @param memoryMaximum existing {@code ParameterSet.memoryMaximum}
     * @param source        sampled ecological forcing
     * @return increment in {@code [0, MEMORY_GAIN_PER_STEP]}
     */
    public static double memorySource(double memory, double memoryMaximum, EndogenousSource source) {
        if (source == null || source.organicMemoryForcing() == 0.0) {
            return 0.0;
        }
        double ceiling = Math.max(1e-6, memoryMaximum);
        double headroom = 1.0 - clamp01(memory / ceiling);
        if (headroom <= 0.0) {
            return 0.0;
        }
        return MEMORY_GAIN_PER_STEP * source.organicMemoryForcing() * headroom;
    }

    /**
     * Depth source increment. Bounded by the existing dynamic Depth capacity.
     *
     * @param depth                current Depth
     * @param dynamicDepthMaximum  existing {@code depthMaximum + depthCapacityFromMemory·M/(1+M)}
     * @param source               sampled ecological forcing
     * @return increment in {@code [0, DEPTH_GAIN_PER_STEP]}
     */
    public static double depthSource(double depth, double dynamicDepthMaximum, EndogenousSource source) {
        if (source == null || source.structuralDepthForcing() == 0.0) {
            return 0.0;
        }
        double ceiling = Math.max(1e-6, dynamicDepthMaximum);
        double headroom = 1.0 - clamp01(depth / ceiling);
        if (headroom <= 0.0) {
            return 0.0;
        }
        return DEPTH_GAIN_PER_STEP * source.structuralDepthForcing() * headroom;
    }

    /**
     * Structural Resistance source increment, using the built-in default gain.
     *
     * @see #structuralResistanceSource(double, EndogenousSource, double)
     */
    public static double structuralResistanceSource(double structuralResistance,
                                                    EndogenousSource source) {
        return structuralResistanceSource(structuralResistance, source,
            STRUCTURAL_RESISTANCE_GAIN_PER_STEP);
    }

    /**
     * Structural Resistance source increment: {@code gain · F_S · (1 - S)}.
     *
     * <p>The caller supplies the configured gain, so the coupling package stays independent of
     * the tension {@code ParameterSet}. A disabled feature is expressed as a zero gain by the
     * caller. The result is always finite and non-negative and is exactly zero when the forcing
     * is zero, the gain is zero/non-finite, or S has reached its upper bound.
     *
     * @param structuralResistance current S
     * @param source               sampled ecological forcing
     * @param gainPerStep          configured per-step gain (must be finite and non-negative)
     * @return increment in {@code [0, gainPerStep]}
     */
    public static double structuralResistanceSource(double structuralResistance,
                                                    EndogenousSource source,
                                                    double gainPerStep) {
        if (source == null || !Double.isFinite(gainPerStep) || gainPerStep <= 0.0) {
            return 0.0;
        }
        double forcing = source.structuralResistanceForcing();
        if (forcing == 0.0) {
            return 0.0;
        }
        double headroom = 1.0 - clamp01(structuralResistance);
        if (headroom <= 0.0) {
            return 0.0;
        }
        return gainPerStep * forcing * headroom;
    }

    private static double clamp01(double value) {
        if (!Double.isFinite(value)) {
            return 0.0;
        }
        return Math.max(0.0, Math.min(1.0, value));
    }
}

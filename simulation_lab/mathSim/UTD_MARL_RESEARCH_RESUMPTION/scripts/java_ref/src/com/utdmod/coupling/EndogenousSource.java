package com.utdmod.coupling;

/**
 * Immutable, bounded endogenous forcing signal derived from existing AWE ecological state.
 *
 * <p>The three components are deliberately <em>not</em> substrate variables. They are normalized
 * ecological drivers in {@code [0,1]}:
 * <ul>
 *   <li>{@code organicMemoryForcing} — organic legacy available to be recorded as field
 *       Memory (current litter plus accumulated soil organic matter).</li>
 *   <li>{@code structuralDepthForcing} — persistent ecological structure available to be
 *       recorded as field Depth (soil maturity plus standing woody structure).</li>
 *   <li>{@code structuralResistanceForcing} — ecological structural integrity available to
 *       reinforce field Structural Resistance (soil maturity, woody structure, habitat
 *       complexity and surface litter). This is a distinct derivation from the Depth forcing;
 *       see {@link com.utdmod.ecology.EcologicalEndogenousCoupling}.</li>
 * </ul>
 *
 * <p>The signal is a pure value object. It owns no state, has no time step, and is recomputed
 * from the owning ecological state on every sample. It therefore cannot be applied twice after a
 * reload and adds nothing to persistence.
 */
public final class EndogenousSource {

    /** Exact zero forcing. Sampling this instance must reproduce the uncoupled baseline bit-exactly. */
    public static final EndogenousSource NONE = new EndogenousSource(0.0, 0.0, 0.0);

    private final double organicMemoryForcing;
    private final double structuralDepthForcing;
    private final double structuralResistanceForcing;

    /**
     * Backward-compatible two-component construction. The structural-resistance component
     * defaults to exactly zero, so every pre-existing caller and fixture keeps its behaviour.
     */
    public EndogenousSource(double organicMemoryForcing, double structuralDepthForcing) {
        this(organicMemoryForcing, structuralDepthForcing, 0.0);
    }

    public EndogenousSource(double organicMemoryForcing, double structuralDepthForcing,
                            double structuralResistanceForcing) {
        this.organicMemoryForcing = clamp01(organicMemoryForcing);
        this.structuralDepthForcing = clamp01(structuralDepthForcing);
        this.structuralResistanceForcing = clamp01(structuralResistanceForcing);
    }

    /** Organic legacy driver for field Memory, in {@code [0,1]}. */
    public double organicMemoryForcing() {
        return organicMemoryForcing;
    }

    /** Persistent structural driver for field Depth, in {@code [0,1]}. */
    public double structuralDepthForcing() {
        return structuralDepthForcing;
    }

    /** Ecological structural-integrity driver for field Structural Resistance, in {@code [0,1]}. */
    public double structuralResistanceForcing() {
        return structuralResistanceForcing;
    }

    /** True when all components are exactly zero, i.e. the uncoupled baseline applies. */
    public boolean isZero() {
        return organicMemoryForcing == 0.0
            && structuralDepthForcing == 0.0
            && structuralResistanceForcing == 0.0;
    }

    private static double clamp01(double value) {
        if (!Double.isFinite(value)) {
            return 0.0;
        }
        return Math.max(0.0, Math.min(1.0, value));
    }

    @Override
    public String toString() {
        return String.format(java.util.Locale.ROOT,
            "EndogenousSource{organicMemory=%.6f, structuralDepth=%.6f, structuralResistance=%.6f}",
            organicMemoryForcing, structuralDepthForcing, structuralResistanceForcing);
    }
}

package com.utdmod.tension;

/**
 * Per-step history gates and exposures for field integration.
 * Produced by {@link SubstrateState} from persistent timers/filters; pure equation callers may use
 * {@link #unqualified()} or {@link #fullyQualified()}.
 */
public final class FieldStepContext {
    /** Smooth Memory formation gate in [0, 1] after sustained above-threshold exposure. */
    public final double memoryFormationGate;
    /** Smooth elevated-S formation gate in [0, 1] under stable coherent conditions. */
    public final double stabilityFormationGate;
    /** Smoothed burst-rate signal used for S damage (impulse/sec proxy). */
    public final double burstEwma;
    /** Neighborhood coherence scale in (0, 1]; 1 = fully coherent. */
    public final double coherenceGate;
    /** Discrete external impulse this step (for impulse damage; usually equals external). */
    public final double discreteImpulse;
    /** Low-pass filtered Activation history for the Depth ledger. */
    public final double activationExposure;
    /** Low-pass filtered absolute transport throughput for the Depth ledger. */
    public final double flowExposure;
    /**
     * Regional Baseline attractor ({@code B_region}) in [0, ~1].
     * Built from persistent M/D/fragility (+ optional aspect history) — never from transient A.
     */
    public final double regionalBaselineTarget;
    /**
     * Mean filtered aspect exposure in [0, 1] for the Depth ledger aspect term.
     * Zero when modal/aspects are unused — keeps A/M/D/B fixtures unchanged.
     */
    public final double aspectExposure;
    /**
     * Extent ledger E in [0, 1] (D-4 fix): bounded monotone record of cumulative
     * physical disturbance (block-removal equivalents / 500). Feeds the Depth
     * formation ledger only; zero on the uncoupled path.
     */
    public final double extent;

    public FieldStepContext(double memoryFormationGate,
                            double stabilityFormationGate,
                            double burstEwma,
                            double coherenceGate,
                            double discreteImpulse,
                            double activationExposure,
                            double flowExposure,
                            double regionalBaselineTarget,
                            double aspectExposure) {
        this(memoryFormationGate, stabilityFormationGate, burstEwma, coherenceGate, discreteImpulse,
            activationExposure, flowExposure, regionalBaselineTarget, aspectExposure, 0.0);
    }

    /**
     * Full constructor with the extent ledger E (2026-12-03 substrate correction, D-4).
     * E is the bounded [0,1] monotone physical-disturbance ledger; zero on the uncoupled
     * path so all pre-existing callers are behaviour-identical.
     */
    public FieldStepContext(double memoryFormationGate,
                            double stabilityFormationGate,
                            double burstEwma,
                            double coherenceGate,
                            double discreteImpulse,
                            double activationExposure,
                            double flowExposure,
                            double regionalBaselineTarget,
                            double aspectExposure,
                            double extent) {
        this.memoryFormationGate = clamp01(memoryFormationGate);
        this.stabilityFormationGate = clamp01(stabilityFormationGate);
        this.burstEwma = Math.max(0.0, burstEwma);
        this.coherenceGate = clamp01(coherenceGate);
        this.discreteImpulse = Math.max(0.0, discreteImpulse);
        this.activationExposure = Math.max(0.0, activationExposure);
        this.flowExposure = Math.max(0.0, flowExposure);
        this.regionalBaselineTarget = Math.max(0.0, regionalBaselineTarget);
        this.aspectExposure = clamp01(aspectExposure);
        this.extent = clamp01(extent);
    }

    public FieldStepContext(double memoryFormationGate,
                            double stabilityFormationGate,
                            double burstEwma,
                            double coherenceGate,
                            double discreteImpulse,
                            double activationExposure,
                            double flowExposure,
                            double regionalBaselineTarget) {
        this(memoryFormationGate, stabilityFormationGate, burstEwma, coherenceGate, discreteImpulse,
            activationExposure, flowExposure, regionalBaselineTarget, 0.0);
    }

    /** Convenience for callers that do not track Depth exposures / regional B yet. */
    public FieldStepContext(double memoryFormationGate,
                            double stabilityFormationGate,
                            double burstEwma,
                            double coherenceGate,
                            double discreteImpulse) {
        this(memoryFormationGate, stabilityFormationGate, burstEwma, coherenceGate, discreteImpulse,
            0.0, 0.0, 0.0, 0.0);
    }

    public FieldStepContext(double memoryFormationGate,
                            double stabilityFormationGate,
                            double burstEwma,
                            double coherenceGate,
                            double discreteImpulse,
                            double activationExposure,
                            double flowExposure) {
        this(memoryFormationGate, stabilityFormationGate, burstEwma, coherenceGate, discreteImpulse,
            activationExposure, flowExposure, 0.0, 0.0);
    }

    /** No sustained Memory qualification and no elevated S build (safe default). */
    public static FieldStepContext unqualified() {
        return new FieldStepContext(0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    }

    /** Full Memory formation gate; still no elevated S build unless stability gate set. */
    public static FieldStepContext fullyQualified() {
        return new FieldStepContext(1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    }

    public FieldStepContext withImpulse(double impulse) {
        return new FieldStepContext(memoryFormationGate, stabilityFormationGate, burstEwma,
            coherenceGate, impulse, activationExposure, flowExposure, regionalBaselineTarget, aspectExposure, extent);
    }

    public FieldStepContext withExposures(double activationExposure, double flowExposure) {
        return new FieldStepContext(memoryFormationGate, stabilityFormationGate, burstEwma,
            coherenceGate, discreteImpulse, activationExposure, flowExposure, regionalBaselineTarget,
            aspectExposure, extent);
    }

    public FieldStepContext withRegionalBaseline(double regionalBaselineTarget) {
        return new FieldStepContext(memoryFormationGate, stabilityFormationGate, burstEwma,
            coherenceGate, discreteImpulse, activationExposure, flowExposure, regionalBaselineTarget,
            aspectExposure, extent);
    }

    public FieldStepContext withAspectExposure(double aspectExposure) {
        return new FieldStepContext(memoryFormationGate, stabilityFormationGate, burstEwma,
            coherenceGate, discreteImpulse, activationExposure, flowExposure, regionalBaselineTarget,
            aspectExposure, extent);
    }

    public FieldStepContext withExtent(double extent) {
        return new FieldStepContext(memoryFormationGate, stabilityFormationGate, burstEwma,
            coherenceGate, discreteImpulse, activationExposure, flowExposure, regionalBaselineTarget,
            aspectExposure, extent);
    }

    private static double clamp01(double v) {
        return Math.max(0.0, Math.min(1.0, v));
    }
}

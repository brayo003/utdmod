package com.utdmod.coupling;

/**
 * Minimal offline stub of EndogenousCoupling for the reference harness.
 *
 * The harness always supplies EndogenousSource.NONE (AWE-3 ecological coupling disabled), so every
 * method here returns exactly 0.0 and the uncoupled production path is reproduced bit-exactly.
 */
public final class EndogenousCoupling {
    private EndogenousCoupling() {}

    public static final double STRUCTURAL_RESISTANCE_GAIN_PER_STEP = 0.0002;

    public static double memorySource(double memory, double memoryMaximum, EndogenousSource s) {
        if (s == null || s.isZero()) return 0.0;
        return (memoryMaximum - memory) * s.organicMemoryForcing();
    }

    public static double depthSource(double depth, double depthMaximum, EndogenousSource s) {
        if (s == null || s.isZero()) return 0.0;
        return (depthMaximum - depth) * s.structuralDepthForcing();
    }

    public static double structuralResistanceSource(double S, EndogenousSource s, double gain) {
        if (s == null || s.isZero()) return 0.0;
        return gain * s.structuralResistanceForcing() * (1.0 - S);
    }
}

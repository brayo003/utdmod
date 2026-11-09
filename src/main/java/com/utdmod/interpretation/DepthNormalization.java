package com.utdmod.interpretation;

/**
 * Contract normalization for Depth → {@code deepHistory}.
 *
 * <p>From {@code demo/hia/UTD_FIELD_CONTRACT_AND_COUPLING_V1.md}:
 * {@code deep_history = clamp(D / D_REFERENCE, 0, 1)} where {@code D_REFERENCE} is a
 * versioned reference scale, not the hard maximum of raw D.
 *
 * <p>Raw D consumers (actuators using {@code getFieldDepth()}) are unaffected.
 */
public final class DepthNormalization {
    /** Interpretation/API schema version that introduced normalized deepHistory. */
    public static final int SCHEMA_VERSION = 1;

    /**
     * Versioned reference Depth for normalization.
     * Chosen as 1.0 for schema v1 so deepHistory ≈ raw D when D ∈ [0,1], while raw D
     * may still exceed 1 without clamping field state.
     */
    public static final double D_REFERENCE = 1.0;

    private DepthNormalization() {}

    /** {@code clamp(depthRaw / D_REFERENCE, 0, 1)} with non-finite → 0. */
    public static double deepHistory(double depthRaw) {
        if (!Double.isFinite(depthRaw) || depthRaw <= 0.0) {
            return 0.0;
        }
        return Math.min(1.0, depthRaw / D_REFERENCE);
    }

    /** Saturating map used for activation/memory semantic channels: {@code x/(1+x)}. */
    public static double saturating01(double raw) {
        if (!Double.isFinite(raw) || raw <= 0.0) {
            return 0.0;
        }
        return raw / (1.0 + raw);
    }

    public static double clamp01(double v) {
        if (!Double.isFinite(v)) {
            return 0.0;
        }
        return Math.max(0.0, Math.min(1.0, v));
    }
}

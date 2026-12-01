package com.utdmod.tension;

/**
 * Explicit per-step source attribution for the unified field derivative.
 *
 * <p>Every derivative increment is partitioned at the point of computation into exactly four
 * contributions:
 *
 * <pre>
 *   dX = F_intrinsic + F_transport + G_endo + U_ext
 * </pre>
 *
 * <p>The partition is by <em>term</em>, not inferred from the final value. It is recorded only
 * when the caller supplies an instance; production integration passes {@code null} and pays no
 * allocation or memory cost. Evidence harnesses reuse one instance across steps.
 *
 * <p>Variable indices follow the production order: {@link #ACTIVATION}, {@link #MEMORY},
 * {@link #DEPTH}, {@link #BASELINE}, {@link #STRUCTURAL_RESISTANCE}. Kind indices follow the
 * equation order: {@link #INTRINSIC}, {@link #TRANSPORT}, {@link #ENDOGENOUS}, {@link #EXTERNAL}.
 */
public final class FieldAttribution {

    public static final int ACTIVATION = 0;
    public static final int MEMORY = 1;
    public static final int DEPTH = 2;
    public static final int BASELINE = 3;
    public static final int STRUCTURAL_RESISTANCE = 4;

    public static final int INTRINSIC = 0;
    public static final int TRANSPORT = 1;
    public static final int ENDOGENOUS = 2;
    public static final int EXTERNAL = 3;

    public static final int VARIABLES = 5;
    public static final int KINDS = 4;

    private final double[] parts = new double[VARIABLES * KINDS];

    /** Clear every contribution. Called by the derivative before each step. */
    public void reset() {
        java.util.Arrays.fill(parts, 0.0);
    }

    /** Record the four contributions for one variable. */
    public void set(int variable, double intrinsic, double transport,
                    double endogenous, double external) {
        if (variable < 0 || variable >= VARIABLES) {
            return;
        }
        int base = variable * KINDS;
        parts[base + INTRINSIC] = intrinsic;
        parts[base + TRANSPORT] = transport;
        parts[base + ENDOGENOUS] = endogenous;
        parts[base + EXTERNAL] = external;
    }

    /** Contribution of one kind to one variable. */
    public double get(int variable, int kind) {
        if (variable < 0 || variable >= VARIABLES || kind < 0 || kind >= KINDS) {
            return 0.0;
        }
        return parts[variable * KINDS + kind];
    }

    /** Sum of the four recorded contributions for one variable. */
    public double sum(int variable) {
        if (variable < 0 || variable >= VARIABLES) {
            return 0.0;
        }
        int base = variable * KINDS;
        return parts[base] + parts[base + 1] + parts[base + 2] + parts[base + 3];
    }

    /** The endogenous contribution for one variable. */
    public double endogenous(int variable) {
        return get(variable, ENDOGENOUS);
    }
}

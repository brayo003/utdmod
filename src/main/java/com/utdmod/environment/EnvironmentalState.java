package com.utdmod.environment;

import net.minecraft.nbt.NbtCompound;

/**
 * Bounded autonomous environmental process state for one chunk (AWE-1).
 *
 * <p>This is the initialization-time container for the ecological process state proposed by the
 * succession directive: {@code E = (P, G, Hs, V, N, L, C)}.
 *
 * <h2>Definitions and scales</h2>
 * <ul>
 *   <li>{@code pioneer} (P) — pioneer organism abundance, {@code [0,1]}.</li>
 *   <li>{@code grass} (G) — grass and herbaceous vegetation abundance, {@code [0,1]}.</li>
 *   <li>{@code shrub} (Hs) — shrub abundance, {@code [0,1]}.</li>
 *   <li>{@code tree} (V) — tree / larger vegetation biomass, {@code [0,1]}.</li>
 *   <li>{@code nutrients} (N) — available environmental nutrients, {@code [0,1]}.</li>
 *   <li>{@code litter} (L) — organic litter / decomposable material, {@code [0,1]}.</li>
 *   <li>{@code habitatComplexity} (C) — structural complexity, {@code [0,1]}.</li>
 * </ul>
 *
 * <p>All seven are <em>normalized indices</em>, not physical masses. P, G, Hs and V are a fractional
 * cover partition: their sum is constrained to {@code <= 1} so one unit of ground cannot be counted
 * as several fully covering classes. N, L and C are independent normalized quantities.
 *
 * <h2>What is stored vs derived (provisional)</h2>
 * At initialization, L is computed from the vegetation classes and N, and C is computed from
 * V/Hs/G. They are stored explicitly so the initial condition is inspectable and persistable.
 * AWE-2.5 will decide which of them require independent numerical integration; this class does not
 * pre-judge that decision. If C is later made purely derived, its stored field can be dropped
 * without a schema break because absent fields load as zero and are recomputed.
 *
 * <h2>Initialization lifecycle</h2>
 * {@link #isInitialized()} distinguishes "never seeded" from "seeded and possibly evolved since".
 * Once true it is never cleared by initialization, so reloading a chunk cannot overwrite an evolved
 * state with a fresh seed. A legacy save with no environment compound loads as uninitialized and is
 * seeded on first live access.
 */
public final class EnvironmentalState {
    public static final int SCHEMA_VERSION = 1;

    private double pioneer;
    private double grass;
    private double shrub;
    private double tree;
    private double nutrients;
    private double litter;
    private double habitatComplexity;
    private boolean initialized;

    public EnvironmentalState() {
        this.pioneer = 0.0;
        this.grass = 0.0;
        this.shrub = 0.0;
        this.tree = 0.0;
        this.nutrients = 0.0;
        this.litter = 0.0;
        this.habitatComplexity = 0.0;
        this.initialized = false;
    }

    // ---------------------------------------------------------------------------------------------
    // Accessors.
    // ---------------------------------------------------------------------------------------------

    public double pioneer() { return pioneer; }
    public double grass() { return grass; }
    public double shrub() { return shrub; }
    public double tree() { return tree; }
    public double nutrients() { return nutrients; }
    public double litter() { return litter; }
    public double habitatComplexity() { return habitatComplexity; }

    public boolean isInitialized() { return initialized; }

    /** Fractional vegetation cover, {@code P + G + Hs + V}, in {@code [0,1]}. */
    public double totalCover() { return pioneer + grass + shrub + tree; }

    public double[] toArray() {
        return new double[] {pioneer, grass, shrub, tree, nutrients, litter, habitatComplexity};
    }

    // ---------------------------------------------------------------------------------------------
    // Mutation.
    // ---------------------------------------------------------------------------------------------

    /**
     * Set all seven values. Every value is clamped to {@code [0,1]}; the vegetation partition is
     * scaled down if its sum exceeds 1. The initialized flag is set because a full state has been
     * supplied.
     */
    public void setValues(double pioneer, double grass, double shrub, double tree,
                          double nutrients, double litter, double habitatComplexity) {
        this.pioneer = clamp01(pioneer);
        this.grass = clamp01(grass);
        this.shrub = clamp01(shrub);
        this.tree = clamp01(tree);
        this.nutrients = clamp01(nutrients);
        this.litter = clamp01(litter);
        this.habitatComplexity = clamp01(habitatComplexity);
        enforceCoverPartition();
        this.initialized = true;
    }

    /** Copy another state verbatim (including its initialized flag). */
    public void apply(EnvironmentalState other) {
        if (other == null) {
            return;
        }
        this.pioneer = other.pioneer;
        this.grass = other.grass;
        this.shrub = other.shrub;
        this.tree = other.tree;
        this.nutrients = other.nutrients;
        this.litter = other.litter;
        this.habitatComplexity = other.habitatComplexity;
        this.initialized = other.initialized;
    }

    /** Reset to the uninitialized zero state so the next access seeds it again. */
    public void reset() {
        this.pioneer = 0.0;
        this.grass = 0.0;
        this.shrub = 0.0;
        this.tree = 0.0;
        this.nutrients = 0.0;
        this.litter = 0.0;
        this.habitatComplexity = 0.0;
        this.initialized = false;
    }

    public EnvironmentalState copy() {
        EnvironmentalState copy = new EnvironmentalState();
        copy.apply(this);
        return copy;
    }

    /**
     * Re-apply bounds and the cover invariant without changing the initialized flag. Used after
     * loading a save and after any future process step. Returns {@code true} if the state is valid.
     */
    public boolean sanitize() {
        this.pioneer = clamp01(this.pioneer);
        this.grass = clamp01(this.grass);
        this.shrub = clamp01(this.shrub);
        this.tree = clamp01(this.tree);
        this.nutrients = clamp01(this.nutrients);
        this.litter = clamp01(this.litter);
        this.habitatComplexity = clamp01(this.habitatComplexity);
        enforceCoverPartition();
        return isValid();
    }

    public boolean isValid() {
        for (double value : toArray()) {
            if (!Double.isFinite(value) || value < 0.0 || value > 1.0) {
                return false;
            }
        }
        return totalCover() <= 1.0 + 1e-9;
    }

    private void enforceCoverPartition() {
        double cover = totalCover();
        if (cover > 1.0 && cover > 0.0) {
            double scale = 1.0 / cover;
            this.pioneer *= scale;
            this.grass *= scale;
            this.shrub *= scale;
            this.tree *= scale;
        }
    }

    private static double clamp01(double value) {
        if (!Double.isFinite(value)) {
            return 0.0;
        }
        return Math.max(0.0, Math.min(1.0, value));
    }

    // ---------------------------------------------------------------------------------------------
    // Persistence. Additive compound; absent in saves written before AWE-1.
    // ---------------------------------------------------------------------------------------------

    private static final String KEY_VERSION = "v";
    private static final String KEY_PIONEER = "p";
    private static final String KEY_GRASS = "g";
    private static final String KEY_SHRUB = "hs";
    private static final String KEY_TREE = "v_tree";
    private static final String KEY_NUTRIENTS = "n";
    private static final String KEY_LITTER = "l";
    private static final String KEY_COMPLEXITY = "c";
    private static final String KEY_INITIALIZED = "init";

    public NbtCompound toNbt() {
        NbtCompound nbt = new NbtCompound();
        nbt.putInt(KEY_VERSION, SCHEMA_VERSION);
        nbt.putDouble(KEY_PIONEER, pioneer);
        nbt.putDouble(KEY_GRASS, grass);
        nbt.putDouble(KEY_SHRUB, shrub);
        nbt.putDouble(KEY_TREE, tree);
        nbt.putDouble(KEY_NUTRIENTS, nutrients);
        nbt.putDouble(KEY_LITTER, litter);
        nbt.putDouble(KEY_COMPLEXITY, habitatComplexity);
        nbt.putBoolean(KEY_INITIALIZED, initialized);
        return nbt;
    }

    /**
     * Read a state, treating every field as optional. Missing values load as zero and an absent
     * {@code init} flag loads as uninitialized, which is the correct migration for a save written
     * before AWE-1: the first live access seeds the unit deterministically.
     */
    public static EnvironmentalState fromNbt(NbtCompound nbt) {
        EnvironmentalState state = new EnvironmentalState();
        if (nbt == null) {
            return state;
        }
        if (nbt.contains(KEY_PIONEER)) state.pioneer = nbt.getDouble(KEY_PIONEER);
        if (nbt.contains(KEY_GRASS)) state.grass = nbt.getDouble(KEY_GRASS);
        if (nbt.contains(KEY_SHRUB)) state.shrub = nbt.getDouble(KEY_SHRUB);
        if (nbt.contains(KEY_TREE)) state.tree = nbt.getDouble(KEY_TREE);
        if (nbt.contains(KEY_NUTRIENTS)) state.nutrients = nbt.getDouble(KEY_NUTRIENTS);
        if (nbt.contains(KEY_LITTER)) state.litter = nbt.getDouble(KEY_LITTER);
        if (nbt.contains(KEY_COMPLEXITY)) state.habitatComplexity = nbt.getDouble(KEY_COMPLEXITY);
        if (nbt.contains(KEY_INITIALIZED)) state.initialized = nbt.getBoolean(KEY_INITIALIZED);
        state.sanitize();
        return state;
    }

    @Override
    public String toString() {
        return String.format(java.util.Locale.ROOT,
            "EnvironmentalState{P=%.4f G=%.4f Hs=%.4f V=%.4f N=%.4f L=%.4f C=%.4f init=%s}",
            pioneer, grass, shrub, tree, nutrients, litter, habitatComplexity, initialized);
    }
}

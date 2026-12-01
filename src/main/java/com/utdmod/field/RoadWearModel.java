package com.utdmod.field;

import com.utdmod.tension.SpatialTrafficLedger;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;

/**
 * Progressive road-wear model: the pure (world-free) decision layer that turns local traffic
 * state into wear stages and deterministic surface-composition decisions.
 *
 * <h2>Stages</h2>
 * <ul>
 *   <li>{@link RoadStage#NATURAL} — no visible wear.</li>
 *   <li>{@link RoadStage#INITIAL_WEAR} — sparse, discontinuous exposed patches.</li>
 *   <li>{@link RoadStage#ESTABLISHED_TRAIL} — connected exposed ground with irregular edges.</li>
 *   <li>{@link RoadStage#ESTABLISHED_ROAD} — wider, mixed-composition, irregular route.</li>
 * </ul>
 *
 * <h2>Formation vs persistence</h2>
 * A cell's effective wear value is {@code max(exposure, durableWear)} plus a bounded
 * smoothing bonus from strongly-used neighbours. Movement exposure decays with the validated
 * 30-minute traversal half-life; durable wear decays far more slowly, so a mature road does
 * not disappear when recent traffic stops. Stage transitions use hysteresis so a cell on a
 * threshold boundary cannot flicker between stages.
 *
 * <h2>Determinism</h2>
 * Composition decisions are a pure function of world coordinates and stage, so the same saved
 * state always produces the same surface. Variation is controlled (irregular margins), never
 * chaotic noise.
 */
public final class RoadWearModel {
    private RoadWearModel() {}

    public enum RoadStage {
        NATURAL,
        INITIAL_WEAR,
        ESTABLISHED_TRAIL,
        ESTABLISHED_ROAD
    }

    /**
     * Per-cell effective-wear thresholds (provisional gameplay targets).
     *
     * <p><b>Derivation.</b> A movement segment deposits its length (block-distance units) into
     * the cells it crosses, so a straight 16-block crossing of a chunk deposits ~4 units into
     * each of the 4 cells it passes through (a 4-block cell per crossing). A single-cell-wide
     * straight route also receives the bounded smoothing bonus (≈1.175× for an isolated line),
     * so the effective value after {@code n} crossings ≈ {@code 4.7·n}.
     *
     * <p>Targets therefore map to: {@code STAGE1} ≈ 4–5 perfect crossings (≈5–8 realistic
     * crossings once routing is imperfect, matching the specification's "noticeable wear after
     * 5–8 traversals" target), {@code STAGE2} ≈ 8–9 crossings, {@code STAGE3} ≈ 15 crossings.
     * These are <em>provisional</em>: the specification explicitly requires controlled walking
     * measurement before final calibration, which belongs to the deferred gameplay campaign.
     */
    public static final double STAGE1_THRESHOLD = 20.0;
    public static final double STAGE2_THRESHOLD = 40.0;
    public static final double STAGE3_THRESHOLD = 72.0;
    /** Stage downgrades require falling this far below the formation threshold. */
    public static final double STAGE_HYSTERESIS = 4.0;

    /** Weight of the neighbour average in the smoothed effective value. */
    public static final double SMOOTHING_WEIGHT = 0.35;
    /** A neighbour only contributes when it carries at least this fraction of the cell value. */
    public static final double SMOOTHING_NEIGHBOUR_FLOOR = 0.5;

    /** Columns sampled per cell per wear application (bounded work). */
    public static final int COLUMNS_PER_CELL = 2;

    /** Surface composition decision for a single column. */
    public enum Composition {
        NONE,
        EXPOSED_DIRT,
        DIRT_PATH,
        COARSE_DIRT
    }

    /**
     * Position of a composition on the monotone wear ladder
     * {@code NONE < EXPOSED_DIRT < DIRT_PATH < COARSE_DIRT}.
     *
     * <p>The ladder exists because a column already converted by an earlier stage must still be
     * able to reach a later stage's target. Before this rule existed, {@code DIRT_PATH} was not
     * accepted by {@code canWearAsRoad}, so a path column could never become the coarse-dirt
     * composition that {@link #compositionFor} demands at {@link RoadStage#ESTABLISHED_ROAD}.
     * Progression is one-way: a later wear pass may keep or advance a column, never downgrade it.
     */
    public static int compositionRank(Composition composition) {
        if (composition == null) {
            return -1;
        }
        return switch (composition) {
            case NONE -> 0;
            case EXPOSED_DIRT -> 1;
            case DIRT_PATH -> 2;
            case COARSE_DIRT -> 3;
        };
    }

    /**
     * Composition currently present in a block, or {@code null} when the block is not part of the
     * wear ladder. Natural grass is {@link Composition#NONE}: unclaimed soil that any stage may
     * convert.
     */
    public static Composition compositionOf(Block block) {
        if (block == Blocks.GRASS_BLOCK) {
            return Composition.NONE;
        }
        if (block == Blocks.DIRT) {
            return Composition.EXPOSED_DIRT;
        }
        if (block == Blocks.DIRT_PATH) {
            return Composition.DIRT_PATH;
        }
        if (block == Blocks.COARSE_DIRT) {
            return Composition.COARSE_DIRT;
        }
        return null;
    }

    /**
     * True when {@code target} may replace {@code existing} without downgrading the column.
     * Equal ranks are allowed (idempotent: the caller can skip the write); a lower rank is
     * refused, so repeated passes cannot flicker a mature surface back to an earlier material.
     */
    public static boolean canProgress(Composition existing, Composition target) {
        if (existing == null || target == null || target == Composition.NONE) {
            return false;
        }
        return compositionRank(target) >= compositionRank(existing);
    }

    public static RoadStage stageFor(double value) {
        if (value >= STAGE3_THRESHOLD) return RoadStage.ESTABLISHED_ROAD;
        if (value >= STAGE2_THRESHOLD) return RoadStage.ESTABLISHED_TRAIL;
        if (value >= STAGE1_THRESHOLD) return RoadStage.INITIAL_WEAR;
        return RoadStage.NATURAL;
    }

    /**
     * Stage with downgrade hysteresis. Escalation uses the raw thresholds; de-escalation
     * requires dropping {@link #STAGE_HYSTERESIS} below the current stage's threshold.
     */
    public static RoadStage stageFor(double value, RoadStage previous) {
        RoadStage raw = stageFor(value);
        if (previous == null || raw.ordinal() >= previous.ordinal()) {
            return raw;
        }
        // Only allow a downgrade once the value falls clearly below the previous stage floor.
        return switch (previous) {
            case ESTABLISHED_ROAD ->
                value >= STAGE3_THRESHOLD - STAGE_HYSTERESIS ? previous : raw;
            case ESTABLISHED_TRAIL ->
                value >= STAGE2_THRESHOLD - STAGE_HYSTERESIS ? previous : raw;
            case INITIAL_WEAR ->
                value >= STAGE1_THRESHOLD - STAGE_HYSTERESIS ? previous : raw;
            default -> raw;
        };
    }

    public static boolean isWearable(RoadStage stage) {
        return stage != null && stage != RoadStage.NATURAL;
    }

    /**
     * Effective per-cell wear value: the cell's own {@code max(exposure, durableWear)} plus a
     * bounded smoothing bonus from strongly-used orthogonal neighbours. Smoothing only makes
     * adjacent transitions coherent; because neighbours must carry at least
     * {@link #SMOOTHING_NEIGHBOUR_FLOOR} of the cell value to contribute, it cannot fabricate
     * a route into unused terrain.
     */
    public static double effectiveValue(SpatialTrafficLedger ledger, int index) {
        double self = Math.max(ledger.getExposure(index), ledger.getDurableWear(index));
        if (self <= 0.0) {
            return 0.0;
        }
        int gx = SpatialTrafficLedger.cellGridX(index);
        int gz = SpatialTrafficLedger.cellGridZ(index);
        double neighborSum = 0.0;
        int neighborCount = 0;
        if (gx > 0) { neighborSum += neighborValue(ledger, index - 1); neighborCount++; }
        if (gx < SpatialTrafficLedger.GRID - 1) { neighborSum += neighborValue(ledger, index + 1); neighborCount++; }
        if (gz > 0) { neighborSum += neighborValue(ledger, index - SpatialTrafficLedger.GRID); neighborCount++; }
        if (gz < SpatialTrafficLedger.GRID - 1) { neighborSum += neighborValue(ledger, index + SpatialTrafficLedger.GRID); neighborCount++; }
        if (neighborCount == 0) {
            return self;
        }
        double neighborAvg = neighborSum / neighborCount;
        if (neighborAvg < self * SMOOTHING_NEIGHBOUR_FLOOR) {
            return self;
        }
        return self + SMOOTHING_WEIGHT * neighborAvg;
    }

    private static double neighborValue(SpatialTrafficLedger ledger, int index) {
        return Math.max(ledger.getExposure(index), ledger.getDurableWear(index));
    }

    /**
     * Deterministic composition for one surface column. Uses two stable hashes of the world
     * coordinate: one decides whether the column is worn at all (producing irregular margins),
     * the second selects the worn material where the stage allows a mixture.
     */
    public static Composition compositionFor(int worldX, int worldZ, RoadStage stage) {
        if (!isWearable(stage)) {
            return Composition.NONE;
        }
        double density = unitHash(worldX, worldZ, 0x51ED);
        double material = unitHash(worldX, worldZ, 0x9E37);
        return switch (stage) {
            case INITIAL_WEAR ->
                density < 0.30 ? Composition.EXPOSED_DIRT : Composition.NONE;
            case ESTABLISHED_TRAIL ->
                density < 0.74
                    ? (material < 0.80 ? Composition.DIRT_PATH : Composition.EXPOSED_DIRT)
                    : Composition.NONE;
            case ESTABLISHED_ROAD ->
                density < 0.93
                    ? (material < 0.65 ? Composition.DIRT_PATH : Composition.COARSE_DIRT)
                    : Composition.NONE;
            default -> Composition.NONE;
        };
    }

    /** Stable 53-bit uniform hash of a coordinate with a salt, in [0, 1). */
    public static double unitHash(int x, int z, int salt) {
        long h = 1125899906842597L;
        h = h * 31 + x;
        h = h * 31 + z;
        h = h * 31 + salt;
        h ^= (h >>> 33);
        h *= 0xff51afd7ed558ccdL;
        h ^= (h >>> 33);
        h *= 0xc4ceb9fe1a85ec53L;
        h ^= (h >>> 33);
        return (h >>> 11) * 0x1.0p-53;
    }
}

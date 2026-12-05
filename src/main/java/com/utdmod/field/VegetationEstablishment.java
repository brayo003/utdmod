package com.utdmod.field;

import com.utdmod.core.TerrainMutationSafety;
import com.utdmod.core.TerrainMutationSafety.GroundMaterial;

/**
 * Pure, world-free establishment policy for the AWE-5 ecological vegetation actuator.
 *
 * <p>This class does not read Minecraft state and does not write blocks. It answers exactly one
 * question: <em>given the interpreted substrate semantics and the local ecological unit, may a
 * visible vegetation layer be established here, and what kind of cover does the accumulated state
 * support?</em> The production actuator
 * ({@link EcologicalVegetationActuator}) supplies the inputs, applies the site-safety rules and
 * performs the bounded world write.
 *
 * <h2>Why this is substrate-driven rather than stage-to-palette</h2>
 * The decision is a continuous function of the interpreted substrate variables
 * ({@code deepHistory}, {@code memory}, {@code activation}), the local ecological history
 * ({@code soilMaturity}, {@code vegetationCondition}, {@code regenerationPotential}) and the
 * bounded AWE-4 neighbour propagule pressure. The succession stage is a necessary condition for
 * mature composition, never the sole cause: a mature stage on a thin, stressed substrate still
 * produces no establishment, and an immature substrate never produces woody cover merely because
 * a stage label is high.
 *
 * <h2>Determinism</h2>
 * Every function is pure. The same inputs always produce the same decision and the same candidate
 * offsets. Candidate offsets depend only on the world seed, the chunk coordinates and a discrete
 * state variant, so repeated evaluations of an unchanged chunk nominate the same columns. Since a
 * successful placement makes the target non-air, a repeated evaluation is idempotent by
 * construction rather than by remembering what it did.
 *
 * <h2>Safety</h2>
 * All site rules are expressed over the block-free {@link GroundMaterial} classification and
 * booleans supplied by the actuator. The actuator only ever writes an air position above plantable
 * natural soil whose local neighbourhood contains no non-decorative obstruction. Nothing in this
 * policy can request the replacement of an existing block, a player structure or a fluid.
 */
public final class VegetationEstablishment {
    private VegetationEstablishment() {}

    /** The visible cover the policy may request. {@code NONE} means "do not touch the column". */
    public enum Cover {
        NONE,
        SHORT_GRASS,
        FERN,
        OAK_SAPLING,
        MOSS_CARPET
    }

    /** Why a candidate column was accepted or rejected. */
    public enum SiteRejection {
        ELIGIBLE,
        NOT_LOADED,
        OUT_OF_HEIGHT,
        TARGET_NOT_AIR,
        SURFACE_NOT_PLANTABLE,
        OBSTRUCTED,
        TOO_DARK
    }

    // ---------------------------------------------------------------------------------------------
    // Bounds and calibrated gates.
    // ---------------------------------------------------------------------------------------------

    /** A substrate with less interpreted history than this is not authorised to act. */
    public static final double MIN_DEEP_HISTORY = 0.10;
    /**
     * Retired 2026-12-03 (D-2 fix): memory is no longer an authorization gate. The
     * intermediate trace M decays before D, so keying recovery on M made recovery
     * structurally impossible. M now contributes via the establishment score
     * (weight 0.20) and the woody composition gate ({@link #WOODY_MEMORY}).
     * Constant retained for documentation of the pre-correction value.
     */
    public static final double MIN_MEMORY = 0.04;
    /** Above this interpreted stress the site is degrading, not establishing. */
    public static final double MAX_STRESS = 0.65;
    /**
     * Recent-calmness gate (D-9 fix, 2026-12-03): interpreted activation
     * (A/(1+A)) must be at or below this for a chunk to be authorized. Measured
     * (exp2_5): a walking player holds normalized activation ~0.07-0.08; sparse
     * stationary mining peaks ~0.043; a chunk minutes after the last event sits
     * below 0.01. 0.03 therefore rejects currently-disturbed sites while
     * admitting historically-disturbed, now-calm ones.
     */
    public static final double CALM_ACTIVATION_MAX = 0.03;
    /** Below this local vegetation condition the unit is barren and must recover first. */
    public static final double MIN_VEGETATION_CONDITION = 0.35;
    /** Minimum continuous establishment score that produces any cover at all. */
    public static final double MIN_ESTABLISHMENT_SCORE = 0.18;
    /** Woody establishment requires genuinely deep substrate history and recorded propagules. */
    public static final double WOODY_DEEP_HISTORY = 0.55;
    public static final double WOODY_MEMORY = 0.12;
    public static final double WOODY_PROPAGULE_PRESSURE = 0.02;
    /** Mature/ancient composition additionally requires developed soil. */
    public static final double MATURE_DEEP_HISTORY = 0.70;
    public static final double MATURE_SOIL = 0.30;
    /** Normalisation reference for the AWE-4 propagule pressure (its practical maximum is 0.25). */
    public static final double PROPAGULE_REFERENCE = 0.09;

    /** Maximum candidate columns inspected per actuator evaluation. */
    public static final int MAX_CANDIDATES = 4;
    /** Maximum successful placements per actuator evaluation. */
    public static final int MAX_PLACEMENTS_PER_EVALUATION = 2;
    /** Minimum vanilla light level for grass/sapling establishment. */
    public static final int MIN_LIGHT = 9;
    /** Evaluate a chunk at most once per this many ticks. */
    public static final int EVALUATION_INTERVAL_TICKS = 200;
    /** After a successful placement, leave the chunk alone for this many ticks. */
    public static final int PLACEMENT_COOLDOWN_TICKS = 1200;

    /** Inputs of one establishment decision, all already interpreted or locally recorded. */
    public record State(
        double activation,
        double memory,
        double deepHistory,
        double ecologicalStress,
        double recoveryState,
        double prosperityPotential,
        double localDensity,
        double propagulePressure,
        double vegetationCondition,
        double regenerationPotential,
        double soilMaturity,
        int stageIndex,
        boolean mature,
        boolean recovering) {}

    /** The pure decision: what to establish and why. */
    public record Decision(Cover cover, double score, String rationale) {
        public boolean establishes() {
            return cover != Cover.NONE;
        }
    }

    // ---------------------------------------------------------------------------------------------
    // Decision.
    // ---------------------------------------------------------------------------------------------

    /**
     * Cheap authorisation gate used by the actuator before any local-state or world access.
     *
     * <p>Corrected semantics (2026-12-03, D-2/D-9 fix): structural history (D via
     * {@code deepHistory}) authorizes; recent calmness (interpreted
     * {@code activation} ≤ {@link #CALM_ACTIVATION_MAX}) is a hard gate; stress
     * stays bounded. Memory no longer gates — it is an intermediate trace that
     * legitimately expires while the structural record (and physical extent) persists.
     */
    public static boolean isSubstrateAuthorised(double deepHistory, double activation, double stress) {
        return finite(deepHistory) && finite(activation) && finite(stress)
            && deepHistory >= MIN_DEEP_HISTORY
            && activation <= CALM_ACTIVATION_MAX
            && stress <= MAX_STRESS;
    }

    /**
     * Continuous establishment score. Substrate memory and depth dominate; ecological condition
     * modulates whether the site can express that potential; propagule pressure contributes a
     * bounded spatial term. Stress above the neutrality point subtracts.
     */
    public static double score(State state) {
        if (state == null) {
            return 0.0;
        }
        double stress = clamp01(state.ecologicalStress());
        double stressPenalty = 0.40 * Math.max(0.0, stress - 0.45);
        double propagule = clamp01(state.propagulePressure() / PROPAGULE_REFERENCE);
        double raw = 0.30 * clamp01(state.deepHistory())
            + 0.20 * clamp01(state.memory())
            + 0.10 * clamp01(state.activation())
            + 0.15 * clamp01(state.soilMaturity())
            + 0.10 * clamp01(state.vegetationCondition())
            + 0.05 * clamp01(state.regenerationPotential())
            + 0.05 * clamp01(state.localDensity())
            + 0.10 * propagule
            - stressPenalty;
        return clamp01(raw);
    }

    /**
     * Decide whether the state supports visible establishment and which composition it supports.
     * The rationale is deterministic and evidence-friendly; it is never parsed by production code.
     */
    public static Decision decide(State state) {
        if (state == null) {
            return new Decision(Cover.NONE, 0.0, "no interpreted state");
        }
        if (!isSubstrateAuthorised(state.deepHistory(), state.activation(), state.ecologicalStress())) {
            return new Decision(Cover.NONE, 0.0,
                "substrate not authorised: deepHistory=" + fmt(state.deepHistory())
                    + " activation=" + fmt(state.activation()) + " stress=" + fmt(state.ecologicalStress()));
        }
        if (!finite(state.vegetationCondition())
            || state.vegetationCondition() < MIN_VEGETATION_CONDITION) {
            return new Decision(Cover.NONE, 0.0,
                "local vegetation condition below recovery threshold: "
                    + fmt(state.vegetationCondition()));
        }
        double score = score(state);
        if (score < MIN_ESTABLISHMENT_SCORE) {
            return new Decision(Cover.NONE, score,
                "establishment score below threshold: " + fmt(score));
        }

        boolean woody = state.deepHistory() >= WOODY_DEEP_HISTORY
            && state.memory() >= WOODY_MEMORY
            && (state.propagulePressure() >= WOODY_PROPAGULE_PRESSURE
                || state.soilMaturity() >= MATURE_SOIL);
        boolean ancient = state.mature()
            && state.deepHistory() >= MATURE_DEEP_HISTORY
            && state.soilMaturity() >= MATURE_SOIL;

        if (ancient && score >= 0.55) {
            return new Decision(Cover.MOSS_CARPET, score,
                "mature substrate: deepHistory=" + fmt(state.deepHistory())
                    + " soilMaturity=" + fmt(state.soilMaturity()));
        }
        if (woody && score >= 0.45) {
            return new Decision(Cover.OAK_SAPLING, score,
                "woody establishment: deepHistory=" + fmt(state.deepHistory())
                    + " memory=" + fmt(state.memory())
                    + " propagule=" + fmt(state.propagulePressure()));
        }
        if (score >= 0.50) {
            return new Decision(Cover.FERN, score,
                "established herbaceous cover: score=" + fmt(score));
        }
        return new Decision(Cover.SHORT_GRASS, score,
            "colonising herbaceous cover: score=" + fmt(score));
    }

    // ---------------------------------------------------------------------------------------------
    // Site safety.
    // ---------------------------------------------------------------------------------------------

    /**
     * The single site-safety predicate used by the actuator for every placement.
     *
     * @param surface     block-free classification of the block directly below the target
     * @param loaded      the target chunk is loaded and owned by this evaluation
     * @param inHeight    the target lies inside the dimension's valid block range
     * @param targetAir   the target position contains air
     * @param obstructed  a bounded neighbourhood check found a non-decorative block
     * @param light       vanilla light level at the target
     */
    public static SiteRejection checkSite(GroundMaterial surface, boolean loaded, boolean inHeight,
                                          boolean targetAir, boolean obstructed, int light) {
        if (!loaded) {
            return SiteRejection.NOT_LOADED;
        }
        if (!inHeight) {
            return SiteRejection.OUT_OF_HEIGHT;
        }
        if (!targetAir) {
            return SiteRejection.TARGET_NOT_AIR;
        }
        if (!TerrainMutationSafety.isPlantableSoil(surface)) {
            return SiteRejection.SURFACE_NOT_PLANTABLE;
        }
        if (obstructed) {
            return SiteRejection.OBSTRUCTED;
        }
        if (light < MIN_LIGHT) {
            return SiteRejection.TOO_DARK;
        }
        return SiteRejection.ELIGIBLE;
    }

    public static boolean isEligible(SiteRejection rejection) {
        return rejection == SiteRejection.ELIGIBLE;
    }

    // ---------------------------------------------------------------------------------------------
    // Deterministic candidate selection.
    // ---------------------------------------------------------------------------------------------

    /**
     * Discrete state variant used to rotate candidate columns when the ecological state changes.
     * It only changes at coarse bands, so an unchanged chunk keeps nominating the same columns and
     * repeated evaluation is idempotent.
     */
    public static int variant(State state) {
        if (state == null) {
            return 0;
        }
        int variant = Math.floorMod(state.stageIndex(), 8);
        if (state.mature()) variant += 8;
        if (state.recovering()) variant += 16;
        if (state.deepHistory() >= 0.50) variant += 32;
        if (state.memory() >= 0.20) variant += 64;
        if (state.soilMaturity() >= MATURE_SOIL) variant += 128;
        return Math.floorMod(variant, 256);
    }

    /**
     * Deterministic intra-chunk offset in {@code [0,255]} (low nibble = x, high nibble = z).
     * A different attempt index selects a different column for the same state.
     */
    public static int candidateOffset(long seed, int chunkX, int chunkZ, int variant, int attempt) {
        long h = seed
            ^ (0x9E3779B97F4A7C15L * (chunkX + 1L))
            ^ (0xC2B2AE3D27D4EB4FL * (chunkZ + 1L))
            ^ (0xD6E8FEB86659FD93L * (variant + 1L));
        h = mix(h);
        int base = (int) (h & 0xFFL);
        // Odd stride => a full-period permutation of 0..255, so attempt 0..3 always selects
        // distinct columns even before the site guard rejects occupied ones.
        int stride = (int) ((h >>> 8) & 0xFEL) | 1;
        return (base + attempt * stride) & 0xFF;
    }

    /** SplitMix64 finaliser: cheap, deterministic, well-distributed. */
    static long mix(long value) {
        long z = value;
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        return z ^ (z >>> 31);
    }

    private static boolean finite(double value) {
        return Double.isFinite(value);
    }

    private static double clamp01(double value) {
        if (!Double.isFinite(value)) {
            return 0.0;
        }
        return Math.max(0.0, Math.min(1.0, value));
    }

    private static String fmt(double value) {
        if (!Double.isFinite(value)) {
            return String.valueOf(value);
        }
        // Cheap 4-decimal rendering for a diagnostic rationale string. Deliberately avoids
        // String.format on the hot decision path; the value is evidence, never parsed by code.
        return String.valueOf(Math.round(value * 10_000.0) / 10_000.0);
    }
}

package com.utdmod.ecology;

/**
 * Deterministic spatial presentation layer for ecological succession: the pure, world-free,
 * block-free decision layer that turns a column's <em>persistent ecological state</em> into a
 * spatially heterogeneous visual outcome.
 *
 * <h2>What this class is not</h2>
 * This class is <b>not</b> a succession model and it does not influence succession. It never
 * advances, suppresses or restores ecological state; it only reads a state the model has already
 * produced and decides how that state is <em>presented</em> at one coordinate. Every constant here
 * is a <b>visual presentation parameter</b>, not a physical or ecological coefficient, and none of
 * them is fed back into {@link SuccessionModel}.
 *
 * <h2>Why a field instead of a region-wide flag</h2>
 * A single region-wide stage applied to every block produces the exact failure this layer exists
 * to prevent: a degraded region becomes a uniform field of dirt with a rectangular edge. Instead,
 * {@link #intactnessField} is a smooth, low-frequency value field over stable world coordinates.
 * A column is exposed only where its intactness falls below an exposure target derived from the
 * ecological state, and cover is thinned in the larger band below the thinning target. Because the
 * thinning target always exceeds the exposure target, the result is a bare core surrounded by a
 * transitional sparse band and then intact vegetation — irregular transitions, not rings.
 *
 * <h2>Determinism</h2>
 * All decisions are pure functions of {@code (world seed, x, z, ecological state)}. There is no
 * random source, no tick dependence and no mutable state, so the same column yields the same
 * outcome before and after chunk unload, server restart, region split or region merge. Sampling
 * order only decides <em>when</em> a column is visited, never <em>what</em> it becomes.
 *
 * <h2>Refuges</h2>
 * {@link #refugeField} is an independent low-frequency field. High-refuge columns suppress the
 * exposure and thinning targets, so a degraded region keeps irregular intact refuges inside it
 * rather than becoming uniformly bare. The suppression is multiplicative and bounded, so a
 * sufficiently severe state still thins even a refuge; refuges are resilient, not immune.
 *
 * <h2>Recovery</h2>
 * Recovery uses <em>different</em> fields from degradation, so recovering patches do not exactly
 * retrace the degraded patches and the boundary stays irregular. Ground restoration and cover
 * regrowth use separate fields and separate coverage curves, so ground recovers before
 * undergrowth returns and the two fronts do not coincide.
 *
 * <h2>Calibration status</h2>
 * The targets below are presentation parameters chosen to make the ecological state legible. They
 * are not fitted values and must not be reported as ecological measurements.
 */
public final class VisualPattern {
    private VisualPattern() {}

    // ---------------------------------------------------------------------------------------------
    // Visual presentation parameters (NOT ecological coefficients).
    // ---------------------------------------------------------------------------------------------

    /** Primary intactness lattice cell in blocks (largest patch scale). */
    public static final int PRIMARY_CELL = 17;
    /** Secondary intactness lattice cell in blocks (breaks up the primary lattice). */
    public static final int SECONDARY_CELL = 7;
    /** Tertiary intactness lattice cell in blocks (fine irregularity at patch edges). */
    public static final int TERTIARY_CELL = 3;
    /** Octave weights; they sum to 1 so the field stays in {@code [0, 1]}. */
    public static final double PRIMARY_WEIGHT = 0.58;
    public static final double SECONDARY_WEIGHT = 0.30;
    public static final double TERTIARY_WEIGHT = 0.12;
    /** Domain-warp cell and amplitude: bends patch boundaries away from lattice-aligned edges. */
    public static final int WARP_CELL = 29;
    public static final double WARP_AMPLITUDE = 7.0;

    /** Refuge field cell sizes (independent of the intactness lattice). */
    public static final int REFUGE_CELL = 23;
    public static final int REFUGE_DETAIL_CELL = 9;
    public static final double REFUGE_PRIMARY_WEIGHT = 0.7;
    public static final double REFUGE_DETAIL_WEIGHT = 0.3;

    /**
     * Fraction by which a full refuge suppresses the exposure target. At 0.9 a full refuge keeps
     * 10% of the normal exposure pressure, so it is visibly intact in a degraded region but not
     * absolutely immune at extreme severity.
     */
    public static final double REFUGE_EXPOSURE_SUPPRESSION = 0.90;
    /** Fraction by which a full refuge suppresses the thinning target (refuges thin less). */
    public static final double REFUGE_THINNING_SUPPRESSION = 0.55;

    /**
     * Exposure target by degradation severity index (0 HEALTHY .. 4 FRACTURED): the fraction of
     * columns whose intactness must fall below this value to be exposed. Deliberately below 1 even
     * at FRACTURED: a fractured region must never become a uniform dirt field.
     */
    private static final double[] EXPOSURE_TARGET = {0.00, 0.06, 0.22, 0.40, 0.58};
    /**
     * Thinning target by degradation severity index. Always greater than the exposure target, so
     * every exposed column is also in the thinned band and a sparse transitional band surrounds
     * each bare patch.
     */
    private static final double[] THINNING_TARGET = {0.00, 0.38, 0.60, 0.78, 0.92};
    /**
     * Recovery ground coverage by recovery ladder index (1 EARLY .. 4 MATURE): the fraction of
     * columns restored to grass at that stage. It rises monotonically, so recovery spreads
     * progressively instead of reverting at once.
     */
    private static final double[] RECOVERY_GROUND_COVERAGE = {0.00, 0.28, 0.50, 0.72, 0.90};
    /**
     * Recovery cover (undergrowth) coverage by recovery index. Deliberately lags ground coverage:
     * ground is restored before undergrowth re-establishes.
     */
    private static final double[] RECOVERY_COVER_COVERAGE = {0.00, 0.10, 0.26, 0.46, 0.68};

    /** Dead-bush accent probability by degradation severity index. */
    private static final double[] DEAD_BUSH_CHANCE = {0.00, 0.00, 0.10, 0.22, 0.34};

    /** Rubble-scar probability at FRACTURED severity, mining vs other treatments. */
    public static final double SCAR_CHANCE_MINING = 0.22;
    public static final double SCAR_CHANCE_OTHER = 0.08;

    /** Ground-restore probability in the settled recovery policy (model already says HEALTHY). */
    public static final double SETTLED_RECOVERY_COVERAGE = 0.90;

    /** Smoothing taps in the value noise (quintic fade): no visible lattice creases. */
    private static final long SALT_WARP_X = 0x1F123BB5L;
    private static final long SALT_WARP_Z = 0x2C9277B5L;
    private static final long SALT_PATCH_PRIMARY = 0x3C6EF372L;
    private static final long SALT_PATCH_SECONDARY = 0x5A17A3C9L;
    private static final long SALT_PATCH_TERTIARY = 0x6D2B79F5L;
    private static final long SALT_REFUGE_PRIMARY = 0x7F4A7C15L;
    private static final long SALT_REFUGE_DETAIL = 0x94D049BBL;
    private static final long SALT_RECOVERY_GROUND = 0x133111EBL;
    private static final long SALT_RECOVERY_COVER = 0x2BDF5631L;
    private static final long SALT_DEAD_BUSH = 0x41C64E6DL;
    private static final long SALT_SCAR = 0x5DEECE66DL;
    private static final long SALT_COVER = 0x68E31DA4L;
    private static final long SALT_FLOWER = 0x76B4A0C1L;
    private static final long SALT_GROWTH = 0x2545F491L;
    private static final long SALT_ANCIENT = 0x3A5C8E27L;

    // ---------------------------------------------------------------------------------------------
    // Deterministic coordinate hashing.
    // ---------------------------------------------------------------------------------------------

    /** SplitMix64 finalizer: a fixed, platform-independent 64-bit mix. */
    static long mix64(long value) {
        long z = value + 0x9E3779B97F4A7C15L;
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        return z ^ (z >>> 31);
    }

    /** Stable 64-bit hash of a world seed, block coordinate and caller salt. */
    public static long hash(long seed, int x, int y, int z, long salt) {
        long h = mix64(seed ^ 0x243F6A8885A308D3L);
        h = mix64(h + x * 0x9E3779B97F4A7C15L);
        h = mix64(h + y * 0xC2B2AE3D27D4EB4FL);
        h = mix64(h + z * 0x165667B19E3779F9L);
        return mix64(h ^ salt);
    }

    /** Deterministic value in {@code [0, 1)} for a coordinate and salt. */
    public static double hash01(long seed, int x, int y, int z, long salt) {
        return (hash(seed, x, y, z, salt) >>> 11) * 0x1.0p-53;
    }

    /** Deterministic index in {@code [0, bound)}. */
    public static int index(long seed, int x, int z, long salt, int bound) {
        if (bound <= 0) {
            return 0;
        }
        return (int) Math.floorMod(hash(seed, x, 0, z, salt), (long) bound);
    }

    /** Deterministic seed for a region step; used to rotate chunk/sample selection. */
    public static long stepSeed(long worldSeed, int identity, long step) {
        long h = mix64(worldSeed ^ 0x51ED270BL);
        h = mix64(h + identity * 0x9E3779B97F4A7C15L);
        return mix64(h + step * 0xD6E8FEB86659FD93L);
    }

    // ---------------------------------------------------------------------------------------------
    // Smooth value fields.
    // ---------------------------------------------------------------------------------------------

    private static double fade(double t) {
        return t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
    }

    private static double lerp(double a, double b, double t) {
        return a + (b - a) * t;
    }

    private static double lattice(long seed, int cellX, int cellZ, long salt) {
        return hash01(seed, cellX, 0, cellZ, salt);
    }

    /** Bilinear value noise with quintic interpolation; result in {@code [0, 1]}. */
    static double valueNoise(long seed, double x, double z, int cell, long salt) {
        double scaledX = x / cell;
        double scaledZ = z / cell;
        int x0 = (int) Math.floor(scaledX);
        int z0 = (int) Math.floor(scaledZ);
        double tx = fade(scaledX - x0);
        double tz = fade(scaledZ - z0);
        double v00 = lattice(seed, x0, z0, salt);
        double v10 = lattice(seed, x0 + 1, z0, salt);
        double v01 = lattice(seed, x0, z0 + 1, salt);
        double v11 = lattice(seed, x0 + 1, z0 + 1, salt);
        return lerp(lerp(v00, v10, tx), lerp(v01, v11, tx), tz);
    }

    /**
     * Intactness field in {@code [0, 1]}: high values are intact ground, low values are the
     * susceptible tail where exposure and thinning occur. Three octaves plus a domain warp produce
     * irregular, non-rectangular patches with soft edges.
     */
    public static double intactnessField(long seed, int x, int z) {
        double warpX = x + (valueNoise(seed, x, z, WARP_CELL, SALT_WARP_X) * 2.0 - 1.0) * WARP_AMPLITUDE;
        double warpZ = z + (valueNoise(seed, x, z, WARP_CELL, SALT_WARP_Z) * 2.0 - 1.0) * WARP_AMPLITUDE;
        double primary = valueNoise(seed, warpX, warpZ, PRIMARY_CELL, SALT_PATCH_PRIMARY);
        double secondary = valueNoise(seed, warpX, warpZ, SECONDARY_CELL, SALT_PATCH_SECONDARY);
        double tertiary = valueNoise(seed, warpX, warpZ, TERTIARY_CELL, SALT_PATCH_TERTIARY);
        double value = PRIMARY_WEIGHT * primary
            + SECONDARY_WEIGHT * secondary
            + TERTIARY_WEIGHT * tertiary;
        return clamp(value, 0.0, 1.0);
    }

    /**
     * Refuge field in {@code [0, 1]}: independent of the intactness field, so refuges are not
     * simply the high tail of the same patches. High values are ecological refuges.
     */
    public static double refugeField(long seed, int x, int z) {
        double primary = valueNoise(seed, x, z, REFUGE_CELL, SALT_REFUGE_PRIMARY);
        double detail = valueNoise(seed, x, z, REFUGE_DETAIL_CELL, SALT_REFUGE_DETAIL);
        return clamp(REFUGE_PRIMARY_WEIGHT * primary + REFUGE_DETAIL_WEIGHT * detail, 0.0, 1.0);
    }

    // ---------------------------------------------------------------------------------------------
    // Targets (ecological state -> presentation pressure).
    // ---------------------------------------------------------------------------------------------

    /**
     * Fraction of columns the current state can expose. Scales with ground disturbance (physically
     * disturbed ground exposes more readily) and with vegetation loss (a bare unit has less cover
     * holding the soil), but never reaches 1.
     */
    public static double exposureTarget(int severity, double groundDisturbance, double vegetationCondition) {
        int index = clampIndex(severity, EXPOSURE_TARGET.length - 1);
        if (index == 0) {
            return 0.0;
        }
        double ground = clamp(groundDisturbance, 0.0, 1.0);
        double vegetation = clamp(vegetationCondition, 0.0, 1.0);
        return clamp(EXPOSURE_TARGET[index]
            * (0.55 + 0.45 * ground)
            * (0.75 + 0.25 * (1.0 - vegetation)), 0.0, 1.0);
    }

    /**
     * Fraction of columns whose ground cover may be thinned. Always at least the exposure target,
     * so a sparse transitional band surrounds every bare patch.
     */
    public static double thinningTarget(int severity, double vegetationCondition) {
        int index = clampIndex(severity, THINNING_TARGET.length - 1);
        if (index == 0) {
            return 0.0;
        }
        double vegetation = clamp(vegetationCondition, 0.0, 1.0);
        return clamp(THINNING_TARGET[index] * (0.60 + 0.40 * (1.0 - vegetation)), 0.0, 1.0);
    }

    /** Ground coverage target during recovery, modulated by the capacity to regenerate. */
    public static double recoveryGroundTarget(int recoveryIndex, double regenerationPotential,
                                              double ecologicalStability) {
        int index = clampIndex(recoveryIndex, RECOVERY_GROUND_COVERAGE.length - 1);
        if (index == 0) {
            return 0.0;
        }
        double regeneration = clamp(regenerationPotential, 0.0, 1.0);
        double stability = clamp(ecologicalStability, 0.0, 1.0);
        return clamp(RECOVERY_GROUND_COVERAGE[index]
            * (0.55 + 0.45 * regeneration)
            * (0.60 + 0.40 * stability), 0.0, 1.0);
    }

    /** Cover (undergrowth) coverage target during recovery; lags ground coverage by design. */
    public static double recoveryCoverTarget(int recoveryIndex, double regenerationPotential,
                                             double ecologicalStability) {
        int index = clampIndex(recoveryIndex, RECOVERY_COVER_COVERAGE.length - 1);
        if (index == 0) {
            return 0.0;
        }
        double regeneration = clamp(regenerationPotential, 0.0, 1.0);
        double stability = clamp(ecologicalStability, 0.0, 1.0);
        return clamp(RECOVERY_COVER_COVERAGE[index]
            * (0.55 + 0.45 * regeneration)
            * (0.60 + 0.40 * stability), 0.0, 1.0);
    }

    // ---------------------------------------------------------------------------------------------
    // Per-column plans.
    // ---------------------------------------------------------------------------------------------

    /**
     * Ground cover the visual layer may place. Every value maps to a single-block plant that can be
     * placed and removed as one position, so the visual layer never creates orphaned halves of a
     * double-height plant. Pure enum; block mapping lives in the manager.
     */
    public enum Cover {
        NONE,
        SHORT_GRASS,
        FERN,
        FLOWER,
        SAPLING,
        MOSS_CARPET,
        MUSHROOM
    }

    /**
     * The visual decision for one degradation visit. All booleans are authorisations: the manager
     * still checks the current block state before writing.
     *
     * @param intactness    the column's intactness field value, for observation/evidence
     * @param refuge        the column's refuge field value, for observation/evidence
     * @param thinCover     cover may be removed (transitional / bare band)
     * @param exposeGround  natural grass may be replaced with the treatment's bare material
     * @param deadBush      a dead-bush accent may be placed in an air position
     * @param scar          rubble may be scattered (FRACTURED mining/other)
     */
    public record DegradationPlan(double intactness, double refuge, boolean thinCover,
                                  boolean exposeGround, boolean deadBush, boolean scar) {
        /** No visual change authorised. */
        public static final DegradationPlan KEEP = new DegradationPlan(1.0, 0.0, false, false, false, false);

        /** True when the column is inside the sparse transition band but not exposed. */
        public boolean transitional() {
            return thinCover && !exposeGround;
        }

        /** True when the column was protected by the refuge field. */
        public boolean refugeProtected() {
            return refuge > 0.5 && !exposeGround;
        }
    }

    /**
     * Compute the degradation plan for one column.
     *
     * @param severity            effective degradation severity index {@code 0..4}
     * @param groundDisturbance   local ecological ground disturbance {@code [0, 1]}
     * @param vegetationCondition local ecological vegetation condition {@code [0, 1]}
     * @param mining              whether the dominant treatment is mining (raises rubble chance)
     */
    public static DegradationPlan degradationPlan(long seed, int x, int z, int severity,
                                                  double groundDisturbance,
                                                  double vegetationCondition, boolean mining) {
        int index = clampIndex(severity, EXPOSURE_TARGET.length - 1);
        if (index == 0) {
            return DegradationPlan.KEEP;
        }
        double intactness = intactnessField(seed, x, z);
        double refuge = refugeField(seed, x, z);
        double refugeExposureFactor = 1.0 - REFUGE_EXPOSURE_SUPPRESSION * refuge;
        double refugeThinningFactor = 1.0 - REFUGE_THINNING_SUPPRESSION * refuge;

        double exposure = exposureTarget(index, groundDisturbance, vegetationCondition) * refugeExposureFactor;
        double thinning = thinningTarget(index, vegetationCondition) * refugeThinningFactor;

        boolean expose = intactness < exposure;
        boolean thin = intactness < thinning;
        boolean deadBush = thin && hash01(seed, x, 0, z, SALT_DEAD_BUSH) < DEAD_BUSH_CHANCE[index];
        boolean scar = index >= 4
            && hash01(seed, x, 0, z, SALT_SCAR) < (mining ? SCAR_CHANCE_MINING : SCAR_CHANCE_OTHER);
        return new DegradationPlan(intactness, refuge, thin, expose, deadBush, scar);
    }

    /**
     * The visual decision for one recovery visit.
     *
     * @param restoreGround  transitional soil may be restored to grass
     * @param clearDeadBush  an ecology-owned dead bush may be cleared
     * @param cover          undergrowth to place when the cover position is air, or {@link Cover#NONE}
     */
    public record RecoveryPlan(boolean restoreGround, boolean clearDeadBush, Cover cover) {
        /** A step that authorises nothing. */
        public static final RecoveryPlan KEEP = new RecoveryPlan(false, false, Cover.NONE);
    }

    /**
     * Compute the recovery plan for one column. Ground and cover use different fields and coverage
     * curves so they do not recover in lockstep.
     */
    public static RecoveryPlan recoveryPlan(long seed, int x, int z, int recoveryIndex,
                                            double regenerationPotential, double ecologicalStability) {
        int index = clampIndex(recoveryIndex, RECOVERY_GROUND_COVERAGE.length - 1);
        if (index <= 0) {
            return RecoveryPlan.KEEP;
        }
        double groundTarget = recoveryGroundTarget(index, regenerationPotential, ecologicalStability);
        double coverTarget = recoveryCoverTarget(index, regenerationPotential, ecologicalStability);
        double groundField = valueNoise(seed, x, z, PRIMARY_CELL, SALT_RECOVERY_GROUND);
        double coverField = valueNoise(seed, x, z, SECONDARY_CELL, SALT_RECOVERY_COVER);
        boolean restore = groundField < groundTarget;
        boolean regrow = coverField < coverTarget;
        Cover cover = regrow ? recoveryCover(seed, x, z, index) : Cover.NONE;
        // A dead bush is the ecology layer's own degraded marker: clearing it is part of recovery,
        // but it is gated by the same ground front so clearing is progressive, not instantaneous.
        return new RecoveryPlan(restore, restore, cover);
    }

    /** Undergrowth composition for a recovering column; richer with each recovery stage. */
    public static Cover recoveryCover(long seed, int x, int z, int recoveryIndex) {
        double roll = hash01(seed, x, 0, z, SALT_COVER);
        int index = clampIndex(recoveryIndex, 4);
        return switch (index) {
            case 1 -> roll < 0.60 ? Cover.SHORT_GRASS : Cover.NONE;
            case 2 -> roll < 0.44 ? Cover.SHORT_GRASS
                : roll < 0.68 ? Cover.FERN
                : roll < 0.80 ? Cover.FLOWER
                : Cover.NONE;
            case 3 -> roll < 0.36 ? Cover.SHORT_GRASS
                : roll < 0.60 ? Cover.FERN
                : roll < 0.76 ? Cover.FLOWER
                : roll < 0.86 ? Cover.MOSS_CARPET
                : Cover.NONE;
            default -> roll < 0.30 ? Cover.SHORT_GRASS
                : roll < 0.54 ? Cover.FERN
                : roll < 0.72 ? Cover.FLOWER
                : roll < 0.84 ? Cover.MOSS_CARPET
                : Cover.SAPLING;
        };
    }

    /** Undergrowth composition for intact / healthy ground, modulated by vegetation condition. */
    public static Cover healthyCover(long seed, int x, int z, double vegetationCondition) {
        double vegetation = clamp(vegetationCondition, 0.0, 1.0);
        double roll = hash01(seed, x, 0, z, SALT_GROWTH);
        double density = 0.35 + 0.65 * vegetation;
        if (roll > density) {
            return Cover.NONE;
        }
        double pick = hash01(seed, x, 1, z, SALT_COVER);
        if (vegetation < 0.55) {
            return pick < 0.70 ? Cover.SHORT_GRASS : pick < 0.88 ? Cover.FERN : Cover.NONE;
        }
        return pick < 0.46 ? Cover.SHORT_GRASS
            : pick < 0.68 ? Cover.FERN
            : pick < 0.84 ? Cover.FLOWER
            : pick < 0.94 ? Cover.MOSS_CARPET
            : Cover.NONE;
    }

    /** Undergrowth composition for the mature ANCIENT condition. */
    public static Cover ancientCover(long seed, int x, int z) {
        double roll = hash01(seed, x, 0, z, SALT_ANCIENT);
        return roll < 0.30 ? Cover.FERN
            : roll < 0.48 ? Cover.FLOWER
            : roll < 0.64 ? Cover.MUSHROOM
            : roll < 0.82 ? Cover.MOSS_CARPET
            : Cover.NONE;
    }

    /** Deterministic flower species index in {@code [0, 4)} for a recovering/healthy column. */
    public static int flowerVariety(long seed, int x, int z) {
        return index(seed, x, z, SALT_FLOWER, 4);
    }

    /** Whether an intact column may be colonised by fresh undergrowth this visit. */
    public static boolean colonisationGate(long seed, int x, int z, double vegetationCondition) {
        double density = 0.35 + 0.65 * clamp(vegetationCondition, 0.0, 1.0);
        return hash01(seed, x, 2, z, SALT_GROWTH) < density * 0.22;
    }

    /** Deterministic ancient accent gates (amethyst, mossy stone, vine). */
    public static boolean ancientAccent(long seed, int x, int z, int kind) {
        long salt = SALT_ANCIENT + kind * 0x9E3779B97F4A7C15L;
        double chance = switch (kind) {
            case 0 -> 0.125;
            case 1 -> 0.10;
            default -> 0.083;
        };
        return hash01(seed, x, kind, z, salt) < chance;
    }

    /** Settled-recovery ground gate used once the model itself reports a healthy condition. */
    public static boolean settledRecoveryGate(long seed, int x, int z) {
        return valueNoise(seed, x, z, PRIMARY_CELL, SALT_RECOVERY_GROUND) < SETTLED_RECOVERY_COVERAGE;
    }

    // ---------------------------------------------------------------------------------------------
    // Helpers.
    // ---------------------------------------------------------------------------------------------

    private static int clampIndex(int value, int max) {
        if (value < 0) {
            return 0;
        }
        return Math.min(value, max);
    }

    private static double clamp(double value, double lo, double hi) {
        if (Double.isNaN(value)) {
            return lo;
        }
        if (value < lo) return lo;
        return Math.min(value, hi);
    }
}

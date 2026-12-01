package com.utdmod.tension;

/**
 * Shared threshold definitions for tension-based classification and gameplay effects.
 * All values are grounded in the observation model T(x) = (wA*A' + wM*M' + wD*D') / wSum
 * where A' = A/(1+A), M' = M/(1+M), D' = D/(1+D).
 * 
 * With runtime clamp v2ClampMax = 4.0, the maximum attainable T(x) is approximately 0.80.
 * These thresholds are chosen to be reachable below that ceiling while providing
 * meaningful progression from normal gameplay to escalating states.
 */
public final class TensionThresholds {

    private TensionThresholds() {}

    /**
     * Chunk state thresholds for local tension T(x).
     * Must be strictly increasing and below the attainable ceiling (~0.80).
     */
    public static final double CHUNK_STRAINED_THRESHOLD = 0.35;
    public static final double CHUNK_FRACTURED_THRESHOLD = 0.60;
    public static final double CHUNK_DECOUPLED_THRESHOLD = 0.72;

    /**
     * Hysteresis margin for chunk state transitions.
     * Ensures states persist briefly as tension falls, preventing rapid oscillation.
     * Must be small enough that thresholds don't overlap:
     * - Upward transition: T(x) >= threshold
     * - Downward transition: T(x) < threshold - hysteresis
     */
    public static final double CHUNK_STATE_HYSTERESIS = 0.08;

    /**
     * Contamination memory thresholds for chunk-level T(x).
     * Medium contamination slows recovery (decay multiplier 0.68).
     * Heavy contamination further slows recovery (decay multiplier 0.38).
     * Must be strictly between CHUNK_STRAINED_THRESHOLD and CHUNK_FRACTURED_THRESHOLD
     * to represent meaningful post-strain state.
     */
    public static final double CONTAMINATION_MEDIUM_THRESHOLD = 0.55;
    public static final double CONTAMINATION_HEAVY_THRESHOLD  = 0.68;

    /**
     * Tension below which contamination memory begins to clear (tick gate).
     * Active contamination is only re-evaluated when T(x) has fallen below this value.
     */
    public static final double CONTAMINATION_DECAY_GUARD = 0.50;

    /**
     * Tension below which a contamination level can be decremented (full decay).
     * Below this value the chunk is considered calm enough to begin recovery.
     */
    public static final double CONTAMINATION_DECAY_CLEAR = 0.35;

    /**
     * T(x) above which TTL pruning extends a chunk's retention window.
     * A chunk that remains above this value is still active and should not be pruned.
     * Set to CHUNK_STRAINED_THRESHOLD so any active-state chunk is retained.
     */
    public static final double PRUNE_HIGH_TENSION_GUARD = CHUNK_STRAINED_THRESHOLD;

    /**
     * Wraith aggression onset threshold.
     * Wraiths become aggressive when local tension exceeds this value.
     */
    public static final double WRAITH_AGGRESSION_THRESHOLD = 0.40;

    /**
     * T(x) threshold for event-triggered Serpent spawn.
     * Higher than wraith — serpent is a boss-tier event.
     * Serpent only manifests when at least one chunk has crossed into FRACTURED state.
     */
    public static final double SERPENT_SPAWN_THRESHOLD = 0.60;

    /**
     * Storm readiness threshold.
     * Storms become possible when regional tension exceeds this value.
     */
    public static final double STORM_READINESS_THRESHOLD = 0.50;

    /**
     * Research perturbation threshold.
     * Research agents begin perturbing when tension exceeds this value.
     */
    public static final double RESEARCH_PERTURBATION_THRESHOLD = 0.30;

    /**
     * Ecology escalation threshold.
     * Regional ecology policies escalate when tension exceeds this value.
     */
    public static final double ECOLOGY_ESCALATION_THRESHOLD = 0.45;

    /**
     * Minimum T(x) for a chunk to be included in region formation (BFS seed condition).
     *
     * Previously this was set equal to CHUNK_STRAINED_THRESHOLD (0.35), which prevented
     * regions from ever forming from forestry or movement alone — both activities produce
     * T(x) well below 0.35. This made ecology and path formation inaccessible unless mining
     * had already strained the region.
     *
     * Lowering this to 0.02 (just above numerical noise floor) allows regions to form
     * from any meaningful substrate activity. Region STATE (DORMANT/GROWING/STRAINED/FRACTURED)
     * is still computed from Region.getState() using the original tension thresholds, so
     * STRAINED ecology actions remain correctly gated behind T >= CHUNK_STRAINED_THRESHOLD.
     *
     * Calibration rationale: 50 trees with updated forestry impulse (0.025/tree) produce
     * peak T ≈ 0.015–0.04. Region formation at 0.02 is reachable from ~30 concentrated trees.
     * Walking 200+ traversals over the same corridor produces T ≈ 0.005–0.025 per chunk.
     * Mining 13+ diamonds produces T ≈ 0.05+ (well above this threshold).
     *
     * Change logged in: INTEGRATED_MECHANICS_READINESS/PARAMETER_CHANGE_REGISTER.md
     */
    public static final double CHUNK_REGION_FORMATION_THRESHOLD = 0.02;

    /**
     * Verify that chunk thresholds are ordered and below the attainable ceiling.
     * @return true if thresholds are valid
     */
    public static boolean areChunkThresholdsValid() {
        return CHUNK_STRAINED_THRESHOLD < CHUNK_FRACTURED_THRESHOLD
                && CHUNK_FRACTURED_THRESHOLD < CHUNK_DECOUPLED_THRESHOLD
                && CHUNK_DECOUPLED_THRESHOLD < 0.80
                && CHUNK_STATE_HYSTERESIS > 0.0
                && CHUNK_STATE_HYSTERESIS < (CHUNK_FRACTURED_THRESHOLD - CHUNK_STRAINED_THRESHOLD)
                && CHUNK_STATE_HYSTERESIS < (CHUNK_DECOUPLED_THRESHOLD - CHUNK_FRACTURED_THRESHOLD);
    }
}

package com.utdmod.replay;

/**
 * Schema versions for opt-in semantic telemetry / offline replay fixtures.
 * Additive field changes keep the same major version; breaking renames bump it.
 */
public final class SemanticTelemetrySchema {
    private SemanticTelemetrySchema() {}

    /** Stage D semantic event / snapshot schema. */
    public static final int VERSION = 1;

    public static final String EVENT_RUN_META = "semantic_run_meta";
    public static final String EVENT_PERTURBATION = "semantic_perturbation";
    public static final String EVENT_FIELD_SNAPSHOT = "semantic_field_snapshot";
    public static final String EVENT_ASPECT_SNAPSHOT = "semantic_aspect_snapshot";
    /** Build/runtime provenance record; written once per session, immediately after the header. */
    public static final String EVENT_PROVENANCE = "semantic_provenance";
    /** Emitted only when the effective configuration changes after the provenance record is frozen. */
    public static final String EVENT_PROVENANCE_INTEGRITY_WARNING = "semantic_provenance_integrity_warning";

    /**
     * Durable final accounting record for a persistence session, written by the asynchronous writer
     * at shutdown where the output file is writable. Records accepted, written, overflow-dropped and
     * left-unpersisted counts so that no accepted record is lost silently. Purely additive.
     */
    public static final String EVENT_PERSIST_ACCOUNTING = "semantic_telemetry_accounting";

    /**
     * Observational record of a single field-actuator evaluation (Stage 5.1).
     * Captures the exact values consumed by the actuator decision path so that
     * substrate-conditioned eligibility can be distinguished from other gates
     * (intent bypass, cooldown) and from the placement outcome. Purely additive:
     * existing event types are unchanged and this event alters no decision.
     */
    public static final String EVENT_ACTUATOR_EVALUATION = "semantic_actuator_evaluation";

    // ---------------------------------------------------------------------------------------------
    // S3-B observational recovery-diagnostic events.
    //
    // These records observe the existing production decision points (succession transition,
    // disturbance decomposition, recovery support, ground restoration, AWE-5 gate, scheduler
    // selection, terrain persistence). They are purely additive: no existing event type changes and
    // no record alters a decision. Every record carries a session id (nullable), the game tick, a
    // monotonic sequence number and an explicit reason/gate field. Missing values are recorded as
    // null, never substituted with zero.
    // ---------------------------------------------------------------------------------------------

    /** One local-unit (or regional) succession ladder transition. */
    public static final String EVENT_SUCCESSION_TRANSITION = "semantic_succession_transition";
    /** Disturbance-energy decomposition at the local update boundary (fresh / memory / neighbour). */
    public static final String EVENT_DISTURBANCE_DECOMPOSITION = "semantic_disturbance_decomposition";
    /** Recovery-support / regeneration eligibility, with gate inputs and rejection reason. */
    public static final String EVENT_RECOVERY_SUPPORT = "semantic_recovery_support";
    /** Ground-restoration eligibility, attempt and acceptance (kept distinct from vegetation cover). */
    public static final String EVENT_GROUND_RESTORATION = "semantic_ground_restoration";
    /** Scheduler chunk selection for one region step. */
    public static final String EVENT_SCHEDULER_SELECTION = "semantic_scheduler_selection";
    /** Terrain/ecology persistence capture distinguishing restored vs unrestored persisted units. */
    public static final String EVENT_TERRAIN_PERSISTENCE = "semantic_terrain_persistence";
    /** One AWE-5 ecological-vegetation actuator invocation, with gate-by-gate pass/fail. */
    public static final String EVENT_VEGETATION_ACTUATOR = "semantic_vegetation_actuator";
}

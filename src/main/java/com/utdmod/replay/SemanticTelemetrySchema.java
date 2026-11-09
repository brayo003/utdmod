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
     * Observational record of a single field-actuator evaluation (Stage 5.1).
     * Captures the exact values consumed by the actuator decision path so that
     * substrate-conditioned eligibility can be distinguished from other gates
     * (intent bypass, cooldown) and from the placement outcome. Purely additive:
     * existing event types are unchanged and this event alters no decision.
     */
    public static final String EVENT_ACTUATOR_EVALUATION = "semantic_actuator_evaluation";
}

package com.utdmod.reference.experiment;

/**
 * Phase 3G experiment classes. A record, report or readiness statement must carry exactly one
 * class; classes are never combined without an explicit qualifier.
 */
public enum ExperimentClass {
    /** Production-reference: production defaults and production code are the authority. No overrides. */
    CLASS_A("production-reference",
        "Production defaults and production code. No parameter overrides are permitted."),
    /** Controlled parameter: one or more production parameters are varied through a guarded session. */
    CLASS_B("controlled parameter",
        "Controlled production-parameter variation through ParameterOverrideSession. "
            + "Results are not production-default claims."),
    /** Exploratory: hypothesis generation only; never presented as production behaviour. */
    CLASS_C("exploratory",
        "Exploratory hypothesis generation. Must not be merged with CLASS_A or CLASS_B evidence."),
    /** Runtime-dependent: requires a live Minecraft/Fabric runtime or world mutation. */
    CLASS_D("runtime-dependent",
        "Requires a live Minecraft/Fabric runtime or world mutation; not verifiable headlessly.");

    public final String label;
    public final String description;

    ExperimentClass(String label, String description) {
        this.label = label;
        this.description = description;
    }

    public static ExperimentClass parse(String value) {
        if (value == null) {
            throw new IllegalArgumentException("experiment class is required");
        }
        String normalized = value.trim().toUpperCase(java.util.Locale.ROOT);
        for (ExperimentClass c : values()) {
            if (c.name().equals(normalized)) {
                return c;
            }
        }
        throw new IllegalArgumentException("unknown experiment class: " + value);
    }
}

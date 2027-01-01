package com.utdmod.marl.phase10;

/** Exact schema/action/dimension gate for a Phase 10 learned policy. */
public record Phase10PolicyCompatibilityReport(boolean compatible, String reason) {
    public String reasonSummary() { return reason; }
    public static Phase10PolicyCompatibilityReport check(Phase10SkeletonPolicy policy) {
        if (policy == null) return new Phase10PolicyCompatibilityReport(false, "POLICY_NULL");
        if (!Phase10ObservationContract.SCHEMA_ID.equals(policy.observationSchemaId())) {
            return new Phase10PolicyCompatibilityReport(false, "OBSERVATION_SCHEMA_MISMATCH");
        }
        if (!Phase10ObservationContract.ACTION_SCHEMA_ID.equals(policy.actionSchemaId())) {
            return new Phase10PolicyCompatibilityReport(false, "ACTION_SCHEMA_MISMATCH");
        }
        return new Phase10PolicyCompatibilityReport(true, "COMPATIBLE");
    }
}

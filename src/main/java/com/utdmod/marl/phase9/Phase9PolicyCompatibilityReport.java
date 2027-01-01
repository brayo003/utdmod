package com.utdmod.marl.phase9;

import com.utdmod.marl.SkeletonActionContract;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Explicit Phase 9 compatibility gate: exact schema, dimension, and action contract match. */
public final class Phase9PolicyCompatibilityReport {
    private final boolean compatible;
    private final List<String> reasons;

    public Phase9PolicyCompatibilityReport(boolean compatible, List<String> reasons) {
        this.compatible = compatible;
        this.reasons = Collections.unmodifiableList(new ArrayList<>(reasons));
    }

    public boolean compatible() { return compatible; }
    public List<String> reasons() { return reasons; }
    public String reasonSummary() { return String.join("; ", reasons); }

    public static Phase9PolicyCompatibilityReport check(Phase9SkeletonPolicy policy) {
        List<String> reasons = new ArrayList<>();
        if (policy == null) {
            reasons.add("POLICY_NULL");
            return new Phase9PolicyCompatibilityReport(false, reasons);
        }
        if (!Phase9ObservationContract.SCHEMA_ID.equals(policy.observationSchemaId())) {
            reasons.add("OBSERVATION_SCHEMA_INCOMPATIBLE: policy requires "
                + policy.observationSchemaId() + " but Phase 9 controller provides "
                + Phase9ObservationContract.SCHEMA_ID);
        }
        if (!SkeletonActionContract.SCHEMA_ID.equals(policy.actionSchemaId())) {
            reasons.add("ACTION_SCHEMA_INCOMPATIBLE: policy emits "
                + policy.actionSchemaId() + " but controller requires "
                + SkeletonActionContract.SCHEMA_ID);
        }
        return new Phase9PolicyCompatibilityReport(reasons.isEmpty(), reasons);
    }
}

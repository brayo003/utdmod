package com.utdmod.marl.phase2;

import com.utdmod.marl.SkeletonActionContract;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Explicit Phase 2 compatibility gate: exact observation and action schema match. */
public final class Phase2PolicyCompatibilityReport {
    private final boolean compatible;
    private final List<String> reasons;

    public Phase2PolicyCompatibilityReport(boolean compatible, List<String> reasons) {
        this.compatible = compatible;
        this.reasons = Collections.unmodifiableList(new ArrayList<>(reasons));
    }

    public boolean compatible() { return compatible; }
    public List<String> reasons() { return reasons; }
    public String reasonSummary() { return String.join("; ", reasons); }

    public static Phase2PolicyCompatibilityReport check(Phase2SkeletonPolicy policy) {
        List<String> reasons = new ArrayList<>();
        if (policy == null) {
            reasons.add("POLICY_NULL");
            return new Phase2PolicyCompatibilityReport(false, reasons);
        }
        if (!Phase2ObservationContract.SCHEMA_FULL.equals(policy.observationSchemaId())) {
            reasons.add("OBSERVATION_SCHEMA_INCOMPATIBLE: policy requires "
                + policy.observationSchemaId() + " but Phase 2 controller provides "
                + Phase2ObservationContract.SCHEMA_FULL);
        }
        if (!SkeletonActionContract.SCHEMA_ID.equals(policy.actionSchemaId())) {
            reasons.add("ACTION_SCHEMA_INCOMPATIBLE: policy emits "
                + policy.actionSchemaId() + " but controller requires "
                + SkeletonActionContract.SCHEMA_ID);
        }
        return new Phase2PolicyCompatibilityReport(reasons.isEmpty(), reasons);
    }
}

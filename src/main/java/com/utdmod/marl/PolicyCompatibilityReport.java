package com.utdmod.marl;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Explicit gate result comparing a policy's schemas with a target contract pair. */
public final class PolicyCompatibilityReport {
    private final boolean compatible;
    private final List<String> reasons;

    public PolicyCompatibilityReport(boolean compatible, List<String> reasons) {
        this.compatible = compatible;
        this.reasons = Collections.unmodifiableList(new ArrayList<>(reasons));
    }

    public boolean compatible() { return compatible; }
    public List<String> reasons() { return reasons; }
    public String reasonSummary() { return String.join("; ", reasons); }

    public static PolicyCompatibilityReport check(MinecraftSkeletonPolicy policy) {
        List<String> reasons = new ArrayList<>();
        if (policy == null) {
            reasons.add("POLICY_NULL");
            return new PolicyCompatibilityReport(false, reasons);
        }
        if (!MinecraftObservationContract.SCHEMA_ID.equals(policy.observationSchemaId())) {
            reasons.add("OBSERVATION_SCHEMA_INCOMPATIBLE: policy requires "
                + policy.observationSchemaId() + " but controller provides "
                + MinecraftObservationContract.SCHEMA_ID);
        }
        if (!SkeletonActionContract.SCHEMA_ID.equals(policy.actionSchemaId())) {
            reasons.add("ACTION_SCHEMA_INCOMPATIBLE: policy emits "
                + policy.actionSchemaId() + " but controller requires "
                + SkeletonActionContract.SCHEMA_ID);
        }
        return new PolicyCompatibilityReport(reasons.isEmpty(), reasons);
    }
}

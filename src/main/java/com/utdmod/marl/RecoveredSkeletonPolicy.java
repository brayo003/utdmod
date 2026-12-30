package com.utdmod.marl;

/**
 * Adapter exposing the recovered Stage 5E policy. The recovered policy is intentionally
 * NOT relabeled as a Minecraft-combat policy: its schemas fail the controller's
 * compatibility gate, and its {@link #decide} always returns HOLD.
 */
public final class RecoveredSkeletonPolicy implements MinecraftSkeletonPolicy {
    private final MarlModel model;

    public RecoveredSkeletonPolicy(MarlModel model) {
        if (model == null) throw new NullPointerException("model");
        this.model = model;
    }

    public MarlModel model() { return model; }

    /** Faithful historical inference on an exact 32-D historical observation. */
    public MarlInferenceResult inferHistorical(double[] historicalObservation) {
        return TwoHeadInference.infer(model, historicalObservation);
    }

    @Override public String policyId() { return model.modelId(); }
    @Override public String observationSchemaId() { return model.observationSchemaId(); }
    @Override public String actionSchemaId() { return model.actionSchemaId(); }

    @Override
    public MinecraftPolicyOutput decide(MinecraftObservation observation, long tick) {
        return new MinecraftPolicyOutput(SkeletonAction.HOLD, 0L,
            "RECOVERED_POLICY_INCOMPATIBLE: " + PolicyCompatibilityReport.check(this).reasonSummary());
    }
}

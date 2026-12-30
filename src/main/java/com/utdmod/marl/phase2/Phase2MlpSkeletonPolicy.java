package com.utdmod.marl.phase2;

/** Policy adapter exposing the frozen Phase 2 MLP model through the Phase 2 interface. */
public final class Phase2MlpSkeletonPolicy implements Phase2SkeletonPolicy {
    private final Phase2PolicyModel model;

    public Phase2MlpSkeletonPolicy(Phase2PolicyModel model) {
        if (model == null) throw new NullPointerException("model");
        this.model = model;
    }

    public Phase2PolicyModel model() { return model; }
    @Override public String policyId() { return model.policyId(); }
    @Override public String modelVersion() { return model.modelVersion(); }
    @Override public String observationSchemaId() { return model.observationSchemaId(); }
    @Override public String actionSchemaId() { return model.actionSchemaId(); }

    @Override
    public Phase2PolicyOutput decide(Phase2Observation observation, long tick) {
        Phase2InferenceResult result = Phase2Inference.infer(model, observation);
        return new Phase2PolicyOutput(
            com.utdmod.marl.SkeletonAction.fromId(result.action()),
            result.inferenceNanos(), "phase2_mlp:" + model.modelId(),
            result.probabilities());
    }
}

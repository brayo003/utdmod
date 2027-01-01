package com.utdmod.marl.phase9;

/** Policy adapter exposing the frozen Phase 9 MLP model through the Phase 9 interface. */
public final class Phase9MlpSkeletonPolicy implements Phase9SkeletonPolicy {
    private final Phase9PolicyModel model;

    public Phase9MlpSkeletonPolicy(Phase9PolicyModel model) {
        if (model == null) throw new NullPointerException("model");
        this.model = model;
    }

    public Phase9PolicyModel model() { return model; }
    @Override public String policyId() { return model.policyId(); }
    @Override public String modelVersion() { return model.modelVersion(); }
    @Override public String observationSchemaId() { return model.observationSchemaId(); }
    @Override public String actionSchemaId() { return model.actionSchemaId(); }

    @Override
    public Phase9PolicyOutput decide(Phase9Observation observation, long tick) {
        Phase9InferenceResult result = Phase9Inference.infer(model, observation);
        return new Phase9PolicyOutput(
            com.utdmod.marl.SkeletonAction.fromId(result.action()),
            result.inferenceNanos(), "phase9_mlp:" + model.modelId(),
            result.probabilities());
    }
}

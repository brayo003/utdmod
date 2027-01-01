package com.utdmod.marl.phase10;

import com.utdmod.marl.SkeletonAction;

/** Shared float64 tanh-MLP policy used independently by both skeleton UUIDs. */
public final class Phase10MlpSkeletonPolicy implements Phase10SkeletonPolicy {
    private final Phase10PolicyModel model;

    public Phase10MlpSkeletonPolicy(Phase10PolicyModel model) {
        if (model == null) throw new NullPointerException("model");
        this.model = model;
    }

    public Phase10PolicyModel model() { return model; }
    @Override public String policyId() { return model.policyId(); }
    @Override public String modelVersion() { return model.modelVersion(); }
    @Override public String observationSchemaId() { return model.observationSchemaId(); }
    @Override public String actionSchemaId() { return model.actionSchemaId(); }

    @Override
    public Phase10PolicyOutput decide(Phase10Observation observation, long tick) {
        Phase10InferenceResult result = Phase10Inference.infer(model, observation);
        return new Phase10PolicyOutput(SkeletonAction.fromId(result.action()),
            result.inferenceNanos(), "phase10_mlp:" + model.modelId(), result.probabilities());
    }
}

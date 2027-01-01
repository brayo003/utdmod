package com.utdmod.marl.phase10;

/** Immutable deterministic Phase 10 inference result. */
public record Phase10InferenceResult(String modelId, String modelVersion, double[] logits,
                                    double[] probabilities, int action, double value,
                                    long inferenceNanos) {
    public Phase10InferenceResult {
        logits = logits == null ? new double[0] : logits.clone();
        probabilities = probabilities == null ? new double[0] : probabilities.clone();
    }
}

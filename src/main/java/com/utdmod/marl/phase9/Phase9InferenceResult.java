package com.utdmod.marl.phase9;

/** Immutable deterministic Phase 9 inference result. */
public record Phase9InferenceResult(String modelId, String modelVersion, double[] logits,
                                    double[] probabilities, int action, double value,
                                    long inferenceNanos) {
    public Phase9InferenceResult {
        logits = logits == null ? new double[0] : logits.clone();
        probabilities = probabilities == null ? new double[0] : probabilities.clone();
    }
}

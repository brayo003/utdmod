package com.utdmod.marl.phase2;

/**
 * Deterministic Phase 2 MLP inference: x_norm = (x - offset) * scale;
 * h = tanh(W1 x_norm + b1); logits = W2 h + b2; softmax with max shift and
 * [-60,60] exponent clip; greedy lowest-index argmax tie-break.
 */
public final class Phase2Inference {
    private static final double CLIP = 60.0;

    private Phase2Inference() {}

    public static Phase2InferenceResult infer(Phase2PolicyModel model, Phase2Observation observation) {
        long start = System.nanoTime();
        if (model == null) {
            throw new Phase2InferenceException(Phase2InferenceException.Reason.NULL_MODEL,
                "model is null");
        }
        if (observation == null) {
            throw new Phase2InferenceException(Phase2InferenceException.Reason.NULL_OBSERVATION,
                "observation is null");
        }
        if (!model.observationSchemaId().equals(observation.schemaId())) {
            throw new Phase2InferenceException(Phase2InferenceException.Reason.SCHEMA_MISMATCH,
                "model requires " + model.observationSchemaId() + " but got "
                    + observation.schemaId());
        }
        double[] obs = observation.features();
        if (obs.length != model.observationDimension()) {
            throw new Phase2InferenceException(Phase2InferenceException.Reason.DIMENSION_MISMATCH,
                "expected " + model.observationDimension() + "-D observation, got " + obs.length);
        }
        for (int i = 0; i < obs.length; i++) {
            if (!Double.isFinite(obs[i])) {
                throw new Phase2InferenceException(
                    Phase2InferenceException.Reason.NON_FINITE_OBSERVATION,
                    "observation[" + i + "] is not finite");
            }
        }
        double[] offset = model.copyInputOffset();
        double[] scale = model.copyInputScale();
        double[] normalized = new double[obs.length];
        for (int i = 0; i < obs.length; i++) {
            normalized[i] = (obs[i] - offset[i]) * scale[i];
            if (!Double.isFinite(normalized[i])) {
                throw new Phase2InferenceException(
                    Phase2InferenceException.Reason.NON_FINITE_OBSERVATION,
                    "normalized observation[" + i + "] overflowed");
            }
        }
        double[] hidden = model.hidden(normalized);
        double[] logits = model.logits(hidden);
        for (int i = 0; i < logits.length; i++) {
            if (!Double.isFinite(logits[i])) {
                throw new Phase2InferenceException(
                    Phase2InferenceException.Reason.NON_FINITE_LOGITS,
                    "logit[" + i + "] is not finite");
            }
        }
        double value = model.value(hidden);
        if (!Double.isFinite(value)) {
            throw new Phase2InferenceException(Phase2InferenceException.Reason.NON_FINITE_LOGITS,
                "value is not finite");
        }
        double[] probs = softmax(logits);
        int action = argmaxLowest(logits);
        long elapsed = Math.max(0L, System.nanoTime() - start);
        return new Phase2InferenceResult(model.modelId(), model.modelVersion(), logits, probs,
            action, value, elapsed);
    }

    private static double[] softmax(double[] logits) {
        double max = Double.NEGATIVE_INFINITY;
        for (double z : logits) if (z > max) max = z;
        double[] exps = new double[logits.length];
        double sum = 0.0;
        for (int i = 0; i < logits.length; i++) {
            double shifted = logits[i] - max;
            double clipped = Math.max(-CLIP, Math.min(CLIP, shifted));
            double e = Math.exp(clipped);
            exps[i] = e;
            sum += e;
        }
        if (!(sum > 0.0) || !Double.isFinite(sum)) {
            throw new Phase2InferenceException(
                Phase2InferenceException.Reason.NON_FINITE_PROBABILITY,
                "softmax denominator invalid");
        }
        for (int i = 0; i < exps.length; i++) {
            exps[i] /= sum;
            if (!Double.isFinite(exps[i])) {
                throw new Phase2InferenceException(
                    Phase2InferenceException.Reason.NON_FINITE_PROBABILITY,
                    "probability overflow");
            }
        }
        return exps;
    }

    private static int argmaxLowest(double[] values) {
        int best = 0;
        double bestValue = values[0];
        for (int i = 1; i < values.length; i++) {
            if (values[i] > bestValue) {
                best = i;
                bestValue = values[i];
            }
        }
        return best;
    }
}

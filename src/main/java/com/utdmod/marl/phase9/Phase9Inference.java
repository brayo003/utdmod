package com.utdmod.marl.phase9;

/**
 * Deterministic Phase 9 MLP inference. Identical arithmetic to the frozen Phase 2 path
 * but gated to the versioned 85-D Phase 9 observation schema.
 */
public final class Phase9Inference {
    private static final double CLIP = 60.0;

    private Phase9Inference() {}

    public static Phase9InferenceResult infer(Phase9PolicyModel model, Phase9Observation observation) {
        long start = System.nanoTime();
        if (model == null) {
            throw new Phase9ModelException("model is null");
        }
        if (observation == null) {
            throw new Phase9ModelException("observation is null");
        }
        if (!model.observationSchemaId().equals(observation.schemaId())) {
            throw new Phase9ModelException("model requires " + model.observationSchemaId()
                + " but got " + observation.schemaId());
        }
        double[] obs = observation.features();
        if (obs.length != model.observationDimension()) {
            throw new Phase9ModelException("expected " + model.observationDimension()
                + "-D observation, got " + obs.length);
        }
        for (int i = 0; i < obs.length; i++) {
            if (!Double.isFinite(obs[i])) {
                throw new Phase9ModelException("observation[" + i + "] is not finite");
            }
        }
        double[] offset = model.copyInputOffset();
        double[] scale = model.copyInputScale();
        double[] normalized = new double[obs.length];
        for (int i = 0; i < obs.length; i++) {
            normalized[i] = (obs[i] - offset[i]) * scale[i];
            if (!Double.isFinite(normalized[i])) {
                throw new Phase9ModelException("normalized observation[" + i + "] overflowed");
            }
        }
        double[] hidden = model.hidden(normalized);
        double[] logits = model.logits(hidden);
        for (int i = 0; i < logits.length; i++) {
            if (!Double.isFinite(logits[i])) {
                throw new Phase9ModelException("logit[" + i + "] is not finite");
            }
        }
        double value = model.value(hidden);
        if (!Double.isFinite(value)) {
            throw new Phase9ModelException("value is not finite");
        }
        double[] probs = softmax(logits);
        int action = argmaxLowest(logits);
        long elapsed = Math.max(0L, System.nanoTime() - start);
        return new Phase9InferenceResult(model.modelId(), model.modelVersion(), logits, probs,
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
            throw new Phase9ModelException("softmax denominator invalid");
        }
        for (int i = 0; i < exps.length; i++) {
            exps[i] /= sum;
            if (!Double.isFinite(exps[i])) {
                throw new Phase9ModelException("probability overflow");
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

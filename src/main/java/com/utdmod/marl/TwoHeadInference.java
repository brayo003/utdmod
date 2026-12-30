package com.utdmod.marl;

/**
 * Deterministic inference for the recovered two-head linear policy.
 *
 * <p>Formula is historical {@code TwoHeadPolicy._pi}: {@code z = W @ obs + b};
 * {@code z = z - max(z)}; {@code e = exp(clip(z, -20, 20))}; {@code p = e / sum(e)}.
 * Greedy selection uses lowest-index tie breaking (NumPy argmax semantics).
 */
public final class TwoHeadInference {
    private static final double CLIP = 20.0;

    private TwoHeadInference() {}

    public static MarlInferenceResult infer(MarlModel model, double[] observation) {
        long start = System.nanoTime();
        if (model == null) {
            throw new MarlInferenceException(MarlInferenceException.Reason.NULL_MODEL, "model is null");
        }
        if (observation == null) {
            throw new MarlInferenceException(MarlInferenceException.Reason.NULL_OBSERVATION,
                "observation is null");
        }
        if (observation.length != model.columns()) {
            throw new MarlInferenceException(MarlInferenceException.Reason.DIMENSION_MISMATCH,
                "expected " + model.columns() + "-D observation, got " + observation.length);
        }
        for (int i = 0; i < observation.length; i++) {
            if (!Double.isFinite(observation[i])) {
                throw new MarlInferenceException(MarlInferenceException.Reason.NON_FINITE_OBSERVATION,
                    "observation[" + i + "] is not finite");
            }
        }
        double[] dz = model.scoreDirection(observation);
        double[] ez = model.scoreExploit(observation);
        checkFinite(dz, "direction logits");
        checkFinite(ez, "exploit logits");
        double[] dp = softmax(dz);
        double[] ep = softmax(ez);
        int da = argmaxLowest(dp);
        int ea = argmaxLowest(ep);
        long elapsed = Math.max(0L, System.nanoTime() - start);
        return new MarlInferenceResult(model.modelId(), dz, ez, dp, ep, da, ea, elapsed);
    }

    private static void checkFinite(double[] values, String label) {
        for (double value : values) {
            if (!Double.isFinite(value)) {
                throw new MarlInferenceException(MarlInferenceException.Reason.NON_FINITE_LOGITS,
                    label + " overflowed to non-finite");
            }
        }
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
            throw new MarlInferenceException(MarlInferenceException.Reason.NON_FINITE_PROBABILITY,
                "softmax denominator invalid");
        }
        for (int i = 0; i < exps.length; i++) {
            exps[i] /= sum;
            if (!Double.isFinite(exps[i])) {
                throw new MarlInferenceException(MarlInferenceException.Reason.NON_FINITE_PROBABILITY,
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

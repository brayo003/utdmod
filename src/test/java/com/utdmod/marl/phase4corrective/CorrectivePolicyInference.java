package com.utdmod.marl.phase4corrective;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Deterministic Java inference matching the Phase 4 NumPy tanh MLP contract. */
public final class CorrectivePolicyInference {
    private CorrectivePolicyInference() {}

    @SuppressWarnings("unchecked")
    public static Map<String, Object> infer(Map<String, Object> model, double[] obs) {
        double[][] w1 = matrix((List<List<Double>>) model.get("W1"));
        double[] b1 = vector((List<Double>) model.get("b1"));
        double[][] w2 = matrix((List<List<Double>>) model.get("W2"));
        double[] b2 = vector((List<Double>) model.get("b2"));
        double[] offset = model.get("input_offset") == null ? new double[obs.length]
            : vector((List<Double>) model.get("input_offset"));
        double[] scale = model.get("input_scale") == null ? ones(obs.length)
            : vector((List<Double>) model.get("input_scale"));
        if (offset.length != obs.length || scale.length != obs.length) {
            throw new IllegalArgumentException("normalization dimension mismatch");
        }
        double[] x = new double[obs.length];
        for (int i = 0; i < obs.length; i++) x[i] = (obs[i] - offset[i]) * scale[i];
        int hidden = b1.length;
        double[] h = new double[hidden];
        for (int j = 0; j < hidden; j++) {
            double z = b1[j];
            for (int i = 0; i < x.length; i++) z += w1[j][i] * x[i];
            h[j] = Math.tanh(z);
        }
        double[] logits = new double[b2.length];
        for (int k = 0; k < b2.length; k++) {
            double z = b2[k];
            for (int j = 0; j < hidden; j++) z += w2[k][j] * h[j];
            logits[k] = z;
        }
        double max = Double.NEGATIVE_INFINITY;
        for (double v : logits) max = Math.max(max, v);
        double sum = 0.0;
        double[] exps = new double[logits.length];
        for (int k = 0; k < logits.length; k++) {
            exps[k] = Math.exp(Math.max(-60.0, Math.min(60.0, logits[k] - max)));
            sum += exps[k];
        }
        double[] probs = new double[logits.length];
        for (int k = 0; k < logits.length; k++) probs[k] = exps[k] / sum;
        int argmax = 0;
        for (int k = 1; k < logits.length; k++) if (logits[k] > logits[argmax]) argmax = k;
        Map<String, Object> out = new java.util.LinkedHashMap<>();
        out.put("logits", logits);
        out.put("probabilities", probs);
        out.put("greedy_action", argmax);
        return out;
    }

    private static double[] ones(int n) {
        double[] a = new double[n];
        java.util.Arrays.fill(a, 1.0);
        return a;
    }

    private static double[] vector(List<Double> l) {
        double[] a = new double[l.size()];
        for (int i = 0; i < a.length; i++) a[i] = l.get(i).doubleValue();
        return a;
    }

    private static double[][] matrix(List<List<Double>> l) {
        double[][] a = new double[l.size()][];
        for (int i = 0; i < l.size(); i++) a[i] = vector(l.get(i));
        return a;
    }
}

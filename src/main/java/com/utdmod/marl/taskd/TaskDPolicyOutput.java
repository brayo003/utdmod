package com.utdmod.marl.taskd;

/** Immutable output of deterministic Task D frozen-MLP inference. */
public final class TaskDPolicyOutput {
    private final String modelId;
    private final String modelVersion;
    private final double[] logits;
    private final double[] probabilities;
    private final int greedyAction;

    public TaskDPolicyOutput(String modelId, String modelVersion, double[] logits,
                             double[] probabilities, int greedyAction) {
        this.modelId = modelId;
        this.modelVersion = modelVersion;
        this.logits = logits == null ? new double[0] : logits.clone();
        this.probabilities = probabilities == null ? new double[0] : probabilities.clone();
        this.greedyAction = greedyAction;
    }

    public String modelId() { return modelId; }
    public String modelVersion() { return modelVersion; }
    public double[] logits() { return logits.clone(); }
    public double[] probabilities() { return probabilities.clone(); }
    public int greedyAction() { return greedyAction; }
}

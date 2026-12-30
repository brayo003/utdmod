package com.utdmod.mob;

/** Observational-only metrics for zombie substrate contribution. */
public final class ZombieSubstrateContributionMetrics {
    public record Snapshot(long evaluations, long disabledSkipped, long zeroCountSkipped,
                           long cooldownSkipped, long chunksContributed, double totalImpulse,
                           double maxImpulse, long injections) {}

    private long evaluations;
    private long disabledSkipped;
    private long zeroCountSkipped;
    private long cooldownSkipped;
    private long chunksContributed;
    private double totalImpulse;
    private double maxImpulse;
    private long injections;

    void recordDisabled() { disabledSkipped++; }
    void recordEvaluation() { evaluations++; }
    void recordZeroCount() { zeroCountSkipped++; }
    void recordCooldown() { cooldownSkipped++; }
    void recordContribution(double impulse) {
        chunksContributed++;
        injections++;
        if (Double.isFinite(impulse) && impulse > 0.0) {
            totalImpulse += impulse;
            if (impulse > maxImpulse) maxImpulse = impulse;
        }
    }

    public Snapshot snapshot() {
        return new Snapshot(evaluations, disabledSkipped, zeroCountSkipped, cooldownSkipped,
            chunksContributed, totalImpulse, maxImpulse, injections);
    }

    public void reset() {
        evaluations = disabledSkipped = zeroCountSkipped = cooldownSkipped = 0L;
        chunksContributed = injections = 0L;
        totalImpulse = maxImpulse = 0.0;
    }
}

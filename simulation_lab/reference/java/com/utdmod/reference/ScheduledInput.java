package com.utdmod.reference;

/** Fully resolved deterministic input event. */
public final class ScheduledInput {
    public final long tick;
    public final int chunkX;
    public final int chunkZ;
    public final InputType type;
    /** Explicit override, or NaN to use the production default for {@link #type}. */
    public final double magnitudeOverride;
    public final String blockIdOverride;

    public ScheduledInput(long tick, int chunkX, int chunkZ, InputType type,
                          double magnitudeOverride, String blockIdOverride) {
        this.tick = tick;
        this.chunkX = chunkX;
        this.chunkZ = chunkZ;
        this.type = type;
        this.magnitudeOverride = magnitudeOverride;
        this.blockIdOverride = blockIdOverride;
    }

    public double baseMagnitude() {
        return Double.isNaN(magnitudeOverride) ? type.baseMagnitude(blockIdOverride) : magnitudeOverride;
    }

    @Override
    public String toString() {
        return "tick=" + tick + " @(" + chunkX + "," + chunkZ + ") " + type;
    }
}

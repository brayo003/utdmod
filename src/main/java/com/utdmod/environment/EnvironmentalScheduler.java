package com.utdmod.environment;

/**
 * Pure cadence logic for AWE-2 environmental process updates.
 *
 * <p>Environmental processing is demand-driven: a chunk is stepped when the existing
 * {@code RegionEcologyManager} selects it, not on a global world scan. Selection can skip a chunk
 * for a while, so the step size is the <em>elapsed game time</em> since that chunk's previous
 * environmental step, not a fixed one-step constant.
 *
 * <h2>Time units</h2>
 * <ul>
 *   <li>1 Minecraft tick = 0.05 simulated seconds (20 TPS).</li>
 *   <li>{@link #MIN_INTERVAL_TICKS} = 20 ticks = 1.0 simulated second is the minimum gap between
 *       environmental steps for one chunk. This prevents duplicate updates when the same chunk is
 *       selected more than once within a gate.</li>
 *   <li>{@link #MAX_ELAPSED_SECONDS} = 30 s caps a single catch-up interval. AWE-6 owns true
 *       dormant catch-up; AWE-2 deliberately does not simulate an unbounded absence.</li>
 * </ul>
 *
 * <p>The class is stateless and order-independent: a chunk's elapsed time depends only on its own
 * previous step tick, never on how many other chunks were processed.
 */
public final class EnvironmentalScheduler {
    private EnvironmentalScheduler() {}

    public static final long TICKS_PER_SECOND = 20L;
    public static final double SECONDS_PER_TICK = 0.05;
    public static final long MIN_INTERVAL_TICKS = 20L;
    public static final double MAX_ELAPSED_SECONDS = 30.0;

    /** True when a state that last stepped at {@code lastTick} is due at {@code nowTick}. */
    public static boolean shouldStep(long lastTick, long nowTick) {
        if (lastTick <= 0L || nowTick < lastTick) {
            return false;
        }
        return nowTick - lastTick >= MIN_INTERVAL_TICKS;
    }

    /**
     * Elapsed simulated seconds for one chunk, clamped to
     * {@link #MAX_ELAPSED_SECONDS}. Returns {@code 0} for a never-stepped or non-monotonic state.
     */
    public static double elapsedSeconds(long lastTick, long nowTick) {
        if (lastTick <= 0L || nowTick <= lastTick) {
            return 0.0;
        }
        double seconds = (nowTick - lastTick) * SECONDS_PER_TICK;
        return Math.min(MAX_ELAPSED_SECONDS, seconds);
    }
}

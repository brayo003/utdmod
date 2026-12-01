package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalProcess;
import com.utdmod.environment.EnvironmentalScheduler;

/**
 * AWE-6 bounded dormant catch-up operator.
 *
 * <p>This is not a second ecology model. It is the scheduling/partitioning layer around the
 * existing AWE-2 environmental process and AWE-2.5 succession process. It exists because a chunk
 * can remain unloaded (or simply unselected) for longer than the AWE-2 single-call horizon, and the
 * AWE-2 processes deliberately refuse to integrate an unbounded interval in one call.
 *
 * <h2>What a dormant interval is</h2>
 * {@code Δt = nowTick - lastTick} is the elapsed simulation time since the local unit's last
 * environmental step. The state's persisted {@code environmentLastStepTick} is the only timestamp
 * used; there is no second clock and no wall-clock component. On reactivation the interval is
 * advanced through the <em>same</em> production operators used by an actively loaded chunk.
 *
 * <h2>Bounds</h2>
 * <ul>
 *   <li>{@link #MAX_CATCH_UP_SECONDS} = 120 simulated seconds is the most a single invocation may
 *       process. Anything beyond that is deferred.</li>
 *   <li>{@link #MAX_SLICE_SECONDS} = the AWE-2 process substep (0.5 s). A dormant interval longer
 *       than the AWE-2 single-call horizon is interleaved as environmental-then-succession slices of
 *       at most this size, which is the same substep the active path uses internally.</li>
 *   <li>{@link #MAX_SLICES} = 240 is therefore the fixed per-invocation slice bound.</li>
 * </ul>
 *
 * <p>An interval at or below {@link EnvironmentalScheduler#MAX_ELAPSED_SECONDS} is represented as a
 * single slice and therefore takes the exact AWE-2/AWE-2.5 call sequence. Only longer intervals
 * use the multi-slice dormant path, so normal loaded-region behaviour is unchanged.
 *
 * <h2>Deferred remainder</h2>
 * The plan advances {@code environmentLastStepTick} by exactly the processed tick count. The
 * unprocessed remainder is therefore represented explicitly by the existing persisted timestamp;
 * it is not stored in a second counter and cannot be silently discarded. Repeated invocations drain
 * the remainder in deterministic order.
 *
 * <h2>No world access</h2>
 * This class is world-free. It never loads a chunk, never reads a block, and never mutates a block.
 * The caller must already own a loaded chunk and a sampled {@link EnvironmentContext}. Block
 * mutation remains the separate AWE-5 actuator path.
 */
public final class DormantEvolution {
    private DormantEvolution() {}

    /** Maximum simulated time a single catch-up invocation may process. */
    public static final double MAX_CATCH_UP_SECONDS = 120.0;

    /** Maximum single environmental/succession slice; matches the AWE-2 substep. */
    public static final double MAX_SLICE_SECONDS = EnvironmentalProcess.MAX_SUBSTEP_SECONDS;

    /** Fixed per-invocation slice cap implied by the two bounds above. */
    public static final int MAX_SLICES = (int) Math.ceil(MAX_CATCH_UP_SECONDS / MAX_SLICE_SECONDS);

    /** Maximum elapsed ticks a single invocation may consume. */
    public static final long MAX_CATCH_UP_TICKS = (long) Math.ceil(
        MAX_CATCH_UP_SECONDS * EnvironmentalScheduler.TICKS_PER_SECOND);

    /**
     * One deterministic catch-up plan.
     *
     * @param lastTick         persisted timestamp the plan starts from
     * @param nextTick         timestamp after this invocation ({@code lastTick + processedTicks})
     * @param processedSeconds simulated seconds this invocation will advance
     * @param slices           number of interleaved environmental/succession slices
     * @param sliceSeconds     duration of each slice (<= {@link #MAX_SLICE_SECONDS})
     * @param deferred         true when elapsed time remains after this invocation
     * @param remainingTicks   unprocessed ticks retained at {@code nextTick}
     */
    public record Plan(
        long lastTick,
        long nextTick,
        double processedSeconds,
        int slices,
        double sliceSeconds,
        boolean deferred,
        long remainingTicks
    ) {
        public boolean hasWork() {
            return processedSeconds > 0.0 && slices > 0;
        }
    }

    /**
     * Build the bounded plan for one local unit. A never-stepped, non-positive or non-monotonic
     * clock yields an empty plan: there is no defensible interval to integrate.
     */
    public static Plan plan(long lastTick, long nowTick) {
        if (lastTick <= 0L || nowTick <= lastTick) {
            return new Plan(lastTick, lastTick, 0.0, 0, 0.0, false, 0L);
        }
        long availableTicks = nowTick - lastTick;
        if (availableTicks < 0L) {
            return new Plan(lastTick, lastTick, 0.0, 0, 0.0, false, 0L);
        }

        long activeHorizonTicks = (long) Math.max(1.0,
            EnvironmentalScheduler.MAX_ELAPSED_SECONDS * EnvironmentalScheduler.TICKS_PER_SECOND);
        long processedTicks;
        if (availableTicks <= activeHorizonTicks) {
            processedTicks = availableTicks;
        } else {
            processedTicks = Math.min(availableTicks, MAX_CATCH_UP_TICKS);
        }

        double processedSeconds = processedTicks * EnvironmentalScheduler.SECONDS_PER_TICK;
        int slices;
        double sliceSeconds;
        if (processedSeconds <= EnvironmentalScheduler.MAX_ELAPSED_SECONDS) {
            slices = processedSeconds > 0.0 ? 1 : 0;
            sliceSeconds = slices == 0 ? 0.0 : processedSeconds;
        } else {
            slices = (int) Math.ceil(processedSeconds / MAX_SLICE_SECONDS);
            if (slices > MAX_SLICES) {
                slices = MAX_SLICES;
            }
            if (slices <= 0) {
                return new Plan(lastTick, lastTick, 0.0, 0, 0.0, false, 0L);
            }
            sliceSeconds = processedSeconds / slices;
        }

        long nextTick = lastTick + processedTicks;
        long remainingTicks = nowTick - nextTick;
        return new Plan(lastTick, nextTick, processedSeconds, slices, sliceSeconds,
            remainingTicks > 0L, Math.max(0L, remainingTicks));
    }

    /**
     * Advance the production local state through one plan.
     *
     * <p>The state is mutated exactly as the active path mutates it: the AWE-2 process first, then
     * AWE-2.5 succession on the same context and interval. For a multi-slice dormant interval the
     * two processes are interleaved per slice so the result is equivalent to repeated active
     * substeps rather than to one coarse environmental pass followed by one coarse succession pass.
     *
     * <p>A disturbance is an event, not a rate. It is applied exactly once: in the single-slice
     * (active-horizon) path it is passed to the existing succession step; in the multi-slice path
     * it is applied once after the backlog slices so it cannot be multiplied by the slice count.
     *
     * @return the simulated seconds actually advanced, or {@code 0} when the plan is empty or the
     *         state is not initialized
     */
    public static double step(LocalEcologyState local, EnvironmentContext context, Plan plan,
                              double disturbanceEnergy, double neighbourPropagulePressure) {
        if (local == null || context == null || plan == null
            || !local.environment().isInitialized() || !plan.hasWork()) {
            return 0.0;
        }

        double disturbance = Double.isFinite(disturbanceEnergy)
            ? Math.max(0.0, disturbanceEnergy) : 0.0;
        double pressure = Double.isFinite(neighbourPropagulePressure)
            ? Math.min(1.0, Math.max(0.0, neighbourPropagulePressure)) : 0.0;

        if (plan.slices() == 1) {
            // Exact AWE-2/AWE-2.5 active-horizon path, including the existing event-at-start
            // semantics of SuccessionProcess.step.
            EnvironmentalProcess.step(local.environment(), context, plan.processedSeconds());
            SuccessionProcess.step(local.environment(), context, local.succession(),
                disturbance, plan.processedSeconds(), pressure);
            return plan.processedSeconds();
        }

        double slice = plan.sliceSeconds();
        for (int i = 0; i < plan.slices(); i++) {
            EnvironmentalProcess.step(local.environment(), context, slice);
            SuccessionProcess.step(local.environment(), context, local.succession(),
                0.0, slice, pressure);
        }
        if (disturbance > 0.0) {
            SuccessionProcess.applyDisturbance(local.environment(), local.succession(),
                disturbance);
        }
        return plan.processedSeconds();
    }
}

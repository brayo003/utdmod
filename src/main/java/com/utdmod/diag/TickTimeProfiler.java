package com.utdmod.diag;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.server.MinecraftServer;

import java.util.Arrays;

/**
 * Whole-server-tick (MSPT) sampler for Phase 9.1 release instrumentation (G-09).
 *
 * <p>Fabric runs {@code START_SERVER_TICK} at the head of {@link MinecraftServer#tick} and
 * {@code END_SERVER_TICK} after vanilla world/entity work, so start-to-end captures the tick cost
 * that the dedicated-server "Can't keep up" warning is about. UTD's own tick hook is registered
 * before this profiler's end hook, so its work is included.
 *
 * <p>The vanilla comparison server does not load UTD; its numbers are read from
 * {@code /tick query}. Definitions used in Phase 9.1 reports:
 * <ul>
 *   <li>overrun50 — a tick taking longer than 50 ms (the 20 TPS budget)</li>
 *   <li>warning100 — a tick taking longer than 100 ms (visibly late tick)</li>
 *   <li>tps — {@code min(20, 1000 / mean_ms)} for the reporting window</li>
 * </ul>
 */
public final class TickTimeProfiler {

    private static final int CAPACITY = 72_000; // one hour at 20 TPS
    private static final int REPORT_INTERVAL_TICKS = 1_200; // 60 s at 20 TPS

    public static final class Snapshot {
        public final int count;
        public final double meanMs;
        public final double medianMs;
        public final double p90Ms;
        public final double p95Ms;
        public final double p99Ms;
        public final double maxMs;
        public final double tps;
        public final int overrun50;
        public final int warning100;
        public final double sampleSeconds;

        Snapshot(int count, double meanMs, double medianMs, double p90Ms, double p95Ms,
                 double p99Ms, double maxMs, double tps, int overrun50, int warning100,
                 double sampleSeconds) {
            this.count = count;
            this.meanMs = meanMs;
            this.medianMs = medianMs;
            this.p90Ms = p90Ms;
            this.p95Ms = p95Ms;
            this.p99Ms = p99Ms;
            this.maxMs = maxMs;
            this.tps = tps;
            this.overrun50 = overrun50;
            this.warning100 = warning100;
            this.sampleSeconds = sampleSeconds;
        }

        public String toLine() {
            return String.format(
                "mspt count=%d mean_ms=%.3f median_ms=%.3f p90_ms=%.3f p95_ms=%.3f p99_ms=%.3f max_ms=%.3f tps=%.3f overrun50=%d warning100=%d sample_s=%.1f",
                count, meanMs, medianMs, p90Ms, p95Ms, p99Ms, maxMs, tps, overrun50,
                warning100, sampleSeconds);
        }
    }

    private static final long[] samples = new long[CAPACITY];
    private static int cursor = 0;
    private static int filled = 0;
    private static long windowTicks = 0L;
    private static long startNanos = 0L;
    private static boolean registered = false;
    private static long lastReportedTicks = 0L;

    private TickTimeProfiler() {}

    public static void register() {
        if (registered) return;
        registered = true;
        ServerTickEvents.START_SERVER_TICK.register(server -> startNanos = System.nanoTime());
        ServerTickEvents.END_SERVER_TICK.register(TickTimeProfiler::onEndTick);
    }

    private static void onEndTick(MinecraftServer server) {
        long start = startNanos;
        startNanos = 0L;
        if (start == 0L) return;
        long elapsed = System.nanoTime() - start;
        synchronized (TickTimeProfiler.class) {
            samples[cursor] = elapsed;
            cursor = (cursor + 1) % CAPACITY;
            if (filled < CAPACITY) filled++;
            windowTicks++;
            if (windowTicks % REPORT_INTERVAL_TICKS == 0) {
                long window = windowTicks - lastReportedTicks;
                lastReportedTicks = windowTicks;
                // Report is emitted outside the synchronized block below.
                emitSnapshot("window=" + Math.min(window, filled), false);
            }
        }
    }

    public static synchronized Snapshot snapshot() {
        int n = filled;
        if (n == 0) {
            return new Snapshot(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
        }
        long[] sorted = Arrays.copyOf(samples, n);
        Arrays.sort(sorted);
        double total = 0;
        int overrun = 0;
        int warn = 0;
        for (long s : sorted) {
            total += s;
            if (s > 50_000_000L) overrun++;
            if (s > 100_000_000L) warn++;
        }
        double meanMs = total / n / 1_000_000.0;
        return new Snapshot(
            n,
            meanMs,
            percentile(sorted, 0.50) / 1_000_000.0,
            percentile(sorted, 0.90) / 1_000_000.0,
            percentile(sorted, 0.95) / 1_000_000.0,
            percentile(sorted, 0.99) / 1_000_000.0,
            sorted[n - 1] / 1_000_000.0,
            Math.min(20.0, meanMs <= 0 ? 0 : 1000.0 / meanMs),
            overrun, warn, n / 20.0);
    }

    /**
     * Report the current window. {@code resetWindow} clears the ring so the next report covers a
     * fresh experiment interval.
     */
    public static synchronized Snapshot reportAndMaybeReset(boolean resetWindow) {
        Snapshot s = snapshot();
        if (resetWindow) {
            cursor = 0;
            filled = 0;
            windowTicks = 0L;
            lastReportedTicks = 0L;
        }
        return s;
    }

    public static void logNow(String label) {
        Snapshot s = snapshot();
        System.out.println("[UTD-PERF] " + label + " " + s.toLine());
    }

    private static void emitSnapshot(String label, boolean reset) {
        Snapshot s = reportAndMaybeReset(reset);
        System.out.println("[UTD-PERF] " + label + " " + s.toLine());
    }

    private static long percentile(long[] sorted, double p) {
        if (sorted.length == 0) return 0L;
        int idx = (int) Math.ceil(p * sorted.length) - 1;
        if (idx < 0) idx = 0;
        if (idx >= sorted.length) idx = sorted.length - 1;
        return sorted[idx];
    }
}

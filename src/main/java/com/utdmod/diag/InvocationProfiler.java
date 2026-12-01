package com.utdmod.diag;

import java.util.Arrays;

/**
 * Bounded, allocation-light latency recorder used for Phase 9.1 release instrumentation.
 *
 * <p>Records individual invocation durations in nanoseconds in a fixed-size ring buffer and
 * reports count, min, mean, median, p90, p95, p99 and max. Recording is intended for paths that
 * run at most a few thousand times per second; the synchronized block is deliberately simple and
 * only protects the ring cursor and counters. Sampling never feeds back into the measured code.
 *
 * <p>Phase 9.1 addition (G-08): the resource-regeneration actuator used to be evaluated only by
 * code review after the hot-scan fix. This class makes the claim measurable.
 */
public final class InvocationProfiler {

    public static final class Snapshot {
        public final String name;
        public final int count;
        public final long minNanos;
        public final long meanNanos;
        public final long medianNanos;
        public final long p90Nanos;
        public final long p95Nanos;
        public final long p99Nanos;
        public final long maxNanos;
        public final double totalMillis;
        /** Wall-clock duration since the window was opened (not just the retained samples). */
        public final double sampleSeconds;

        Snapshot(String name, int count, long minNanos, long meanNanos, long medianNanos,
                 long p90Nanos, long p95Nanos, long p99Nanos, long maxNanos, double totalMillis,
                 double sampleSeconds) {
            this.name = name;
            this.count = count;
            this.minNanos = minNanos;
            this.meanNanos = meanNanos;
            this.medianNanos = medianNanos;
            this.p90Nanos = p90Nanos;
            this.p95Nanos = p95Nanos;
            this.p99Nanos = p99Nanos;
            this.maxNanos = maxNanos;
            this.totalMillis = totalMillis;
            this.sampleSeconds = sampleSeconds;
        }

        public String toLine() {
            return String.format(
                "%s count=%d min_us=%.3f mean_us=%.3f median_us=%.3f p90_us=%.3f p95_us=%.3f p99_us=%.3f max_us=%.3f total_ms=%.3f sample_s=%.1f",
                name, count, minNanos / 1000.0, meanNanos / 1000.0, medianNanos / 1000.0,
                p90Nanos / 1000.0, p95Nanos / 1000.0, p99Nanos / 1000.0, maxNanos / 1000.0,
                totalMillis, sampleSeconds);
        }
    }

    private final String name;
    private final long[] samples;
    private int cursor = 0;
    private int filled = 0;
    private long totalSamples = 0L;
    private long totalNanos = 0L;
    private long minNanos = Long.MAX_VALUE;
    private long maxNanos = 0L;
    private long windowStartNanos = System.nanoTime();

    public InvocationProfiler(String name, int capacity) {
        if (capacity < 1) throw new IllegalArgumentException("capacity must be positive");
        this.name = name;
        this.samples = new long[capacity];
    }

    public String getName() { return name; }

    public long start() {
        return System.nanoTime();
    }

    public synchronized void record(long elapsedNanos) {
        if (elapsedNanos < 0L) return;
        samples[cursor] = elapsedNanos;
        cursor = (cursor + 1) % samples.length;
        if (filled < samples.length) filled++;
        totalSamples++;
        totalNanos += elapsedNanos;
        if (elapsedNanos < minNanos) minNanos = elapsedNanos;
        if (elapsedNanos > maxNanos) maxNanos = elapsedNanos;
    }

    public synchronized Snapshot snapshot() {
        int n = filled;
        double sampleSeconds = Math.max(0.0,
            (System.nanoTime() - windowStartNanos) / 1_000_000_000.0);
        if (n == 0) {
            return new Snapshot(name, 0, 0, 0, 0, 0, 0, 0, 0, 0.0, sampleSeconds);
        }
        long[] sorted = Arrays.copyOf(samples, n);
        Arrays.sort(sorted);
        long mean = totalNanos / totalSamples;
        return new Snapshot(
            name, n,
            sorted[0],
            mean,
            percentile(sorted, 0.50),
            percentile(sorted, 0.90),
            percentile(sorted, 0.95),
            percentile(sorted, 0.99),
            sorted[n - 1],
            totalNanos / 1_000_000.0,
            sampleSeconds);
    }

    /** Snapshot of the current window, then clear the window (totals keep accumulating for mean). */
    public synchronized Snapshot snapshotAndReset() {
        Snapshot s = snapshot();
        cursor = 0;
        filled = 0;
        windowStartNanos = System.nanoTime();
        return s;
    }

    /** Full reset including cumulative totals. Used by {@code utdserver perf reset}. */
    public synchronized void reset() {
        cursor = 0;
        filled = 0;
        totalSamples = 0L;
        totalNanos = 0L;
        minNanos = Long.MAX_VALUE;
        maxNanos = 0L;
        windowStartNanos = System.nanoTime();
    }

    private static long percentile(long[] sorted, double p) {
        if (sorted.length == 0) return 0L;
        int idx = (int) Math.ceil(p * sorted.length) - 1;
        if (idx < 0) idx = 0;
        if (idx >= sorted.length) idx = sorted.length - 1;
        return sorted[idx];
    }
}

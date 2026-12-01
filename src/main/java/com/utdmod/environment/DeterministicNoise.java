package com.utdmod.environment;

/**
 * Platform-independent deterministic value noise used by AWE initialization.
 *
 * <p>This is deliberately not {@link java.util.Random}: a per-chunk RNG would produce white noise
 * (neighbouring chunks uncorrelated). AWE-1 requires <em>spatially coherent</em> initial conditions,
 * so the sampler is a seeded lattice value-noise / fBm evaluated directly from chunk coordinates.
 *
 * <p>Properties relied on by tests and by the persistence contract:
 * <ul>
 *   <li>Pure: the same {@code (seed, x, z, scale)} always returns the same value.</li>
 *   <li>Order-independent: no state is carried between calls, so chunk load order cannot matter.</li>
 *   <li>Bounded: the result is in {@code [0, 1]}.</li>
 *   <li>Coherent: values vary smoothly at the lattice scale, so adjacent chunks are correlated.</li>
 * </ul>
 */
public final class DeterministicNoise {
    private DeterministicNoise() {}

    private static final long GOLDEN = 0x9E3779B97F4A7C15L;
    private static final long MIX_A = 0xBF58476D1CE4E5B9L;
    private static final long MIX_B = 0x94D049BB133111EBL;

    /** SplitMix64 finalizer. */
    static long mix(long value) {
        long z = value + GOLDEN;
        z = (z ^ (z >>> 30)) * MIX_A;
        z = (z ^ (z >>> 27)) * MIX_B;
        return z ^ (z >>> 31);
    }

    /** Stable 2-D hash of a lattice cell for a seed. */
    static long hash2(long seed, int x, int z) {
        long spatial = (((long) x) << 32) ^ (z & 0xFFFFFFFFL);
        return mix(seed ^ mix(spatial));
    }

    /** Map a hash to {@code [0, 1)} without touching global RNG state. */
    static double unit(long hash) {
        return (hash >>> 11) * 0x1.0p-53;
    }

    /** Smoothstep interpolation weight. */
    static double smooth(double t) {
        return t * t * (3.0 - 2.0 * t);
    }

    /**
     * Bilinear value noise on a lattice whose cell size is {@code scale} chunks.
     *
     * @param scale lattice cell size in chunk units; must be {@code > 0}
     * @return value in {@code [0, 1]}
     */
    public static double value(long seed, int x, int z, double scale) {
        if (!(scale > 0.0) || !Double.isFinite(scale)) {
            throw new IllegalArgumentException("scale must be finite and > 0: " + scale);
        }
        double fx = x / scale;
        double fz = z / scale;
        int x0 = (int) Math.floor(fx);
        int z0 = (int) Math.floor(fz);
        double tx = smooth(fx - x0);
        double tz = smooth(fz - z0);

        double v00 = unit(hash2(seed, x0, z0));
        double v10 = unit(hash2(seed, x0 + 1, z0));
        double v01 = unit(hash2(seed, x0, z0 + 1));
        double v11 = unit(hash2(seed, x0 + 1, z0 + 1));

        double a = v00 + (v10 - v00) * tx;
        double b = v01 + (v11 - v01) * tx;
        return a + (b - a) * tz;
    }

    /**
     * Fractal Brownian motion over {@link #value}. Octaves halve the cell size and the amplitude,
     * giving a regional mosaic plus local texture while remaining bounded by construction.
     */
    public static double fbm(long seed, int x, int z, double baseScale, int octaves) {
        if (octaves < 1) {
            throw new IllegalArgumentException("octaves must be >= 1: " + octaves);
        }
        double sum = 0.0;
        double norm = 0.0;
        double amplitude = 1.0;
        double scale = baseScale;
        long octaveSeed = seed;
        for (int i = 0; i < octaves; i++) {
            sum += amplitude * value(octaveSeed, x, z, scale);
            norm += amplitude;
            amplitude *= 0.5;
            scale *= 0.5;
            octaveSeed = mix(octaveSeed + i);
        }
        return sum / norm;
    }
}

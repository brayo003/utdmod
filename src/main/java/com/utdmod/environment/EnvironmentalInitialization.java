package com.utdmod.environment;

/**
 * Initialization lifecycle for {@link EnvironmentalState}.
 *
 * <p>The single rule that matters: <strong>initialization is idempotent and never overwrites an
 * already-initialized state.</strong> A state may be seeded once, from a deterministic function of
 * the world seed, chunk coordinates and sampled context. After that, only the AWE process model may
 * change it — never a reload, a chunk-order change, or a retry.
 *
 * <p>Deferral is explicit: if the context cannot be sampled (for example the chunk is not loaded),
 * {@link #ensureInitialized} returns {@code false} and leaves the state untouched so a later access
 * can seed it. This prevents both force-loading and "seed with a neutral guess" corruption.
 */
public final class EnvironmentalInitialization {
    private EnvironmentalInitialization() {}

    /**
     * Seed {@code state} if and only if it has never been initialized and a context is available.
     *
     * @return {@code true} if this call seeded the state, {@code false} if it was already
     *         initialized, absent, or deferred because {@code context == null}
     */
    public static boolean ensureInitialized(EnvironmentalState state, long worldSeed,
                                            int chunkX, int chunkZ, EnvironmentContext context) {
        if (state == null || state.isInitialized() || context == null) {
            return false;
        }
        state.apply(EnvironmentalInitializer.initialize(worldSeed, chunkX, chunkZ, context));
        return true;
    }

    /** Convenience overload for callers that already hold a {@code ChunkPos} as two ints. */
    public static EnvironmentalState initializedCopy(long worldSeed, int chunkX, int chunkZ,
                                                     EnvironmentContext context) {
        return EnvironmentalInitializer.initialize(worldSeed, chunkX, chunkZ, context);
    }
}

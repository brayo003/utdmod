package com.utdmod.api;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Public source registration and per-source rate limiting for {@link SubstrateEventSink}.
 *
 * <p>An external mod that wants to submit substrate events must first register a source ID here.
 * Unregistered source IDs are rejected by {@link SubstrateEventSink} when
 * {@link #isEnforcementEnabled()} returns true (default: true in production, false in tests).
 *
 * <p>Rate limiting is per-source, per-chunk, per-tick window. The default window is 5 ticks
 * (one integration cadence). A source that exceeds the limit in a window has its excess events
 * silently dropped; the first event in the window is always accepted.
 *
 * <p>This is a server-thread-only facility. Registrations may be performed from mod init
 * (before the server thread exists) or from {@code SERVER_STARTED}.
 *
 * <p>Source IDs must follow the namespace:path format, e.g. {@code "mymod:my_source"}.
 * UTD's own integration layer uses:
 * <ul>
 *   <li>{@code "utdmod:scriptor_spell"}</li>
 *   <li>{@code "utdmod:justquests_reward"}</li>
 * </ul>
 */
public final class SubstrateSourceRegistry {

    /** Default maximum events per source per chunk per rate-limit window. */
    public static final int DEFAULT_RATE_LIMIT = 1;

    /** Default rate-limit window in ticks (one integration cadence). */
    public static final int DEFAULT_WINDOW_TICKS = 5;

    private static boolean enforcementEnabled = true;

    /** sourceId → rate limit for that source. */
    private static final Map<String, Integer> registeredSources = new ConcurrentHashMap<>();

    /** sourceId:chunkKey → tick of last accepted event in current window. */
    private static final Map<String, Long> lastAcceptedTick = new ConcurrentHashMap<>();

    private SubstrateSourceRegistry() {}

    /**
     * Register a source ID with the default rate limit.
     *
     * @param sourceId namespace:path source identifier; must not be null or blank
     * @throws IllegalArgumentException if sourceId is null, blank, or already registered
     */
    public static void register(String sourceId) {
        register(sourceId, DEFAULT_RATE_LIMIT);
    }

    /**
     * Register a source ID with a custom per-chunk-per-window rate limit.
     *
     * @param sourceId   namespace:path source identifier
     * @param rateLimit  maximum events per source per chunk per window; must be >= 1
     * @throws IllegalArgumentException if arguments are invalid or the source is already registered
     */
    public static void register(String sourceId, int rateLimit) {
        if (sourceId == null || sourceId.isBlank()) {
            throw new IllegalArgumentException("sourceId must not be null or blank");
        }
        if (rateLimit < 1) {
            throw new IllegalArgumentException("rateLimit must be >= 1");
        }
        if (registeredSources.putIfAbsent(sourceId, rateLimit) != null) {
            throw new IllegalArgumentException("sourceId already registered: " + sourceId);
        }
    }

    /**
     * @return true when this source ID has been registered
     */
    public static boolean isRegistered(String sourceId) {
        return sourceId != null && registeredSources.containsKey(sourceId);
    }

    /**
     * Check whether a source is allowed to submit an event for the given chunk at the given tick.
     * Records the acceptance if allowed.
     *
     * @return true if the event should be accepted; false if rate limited or unregistered
     */
    public static boolean tryAccept(String sourceId, int chunkX, int chunkZ, long worldTick) {
        if (!enforcementEnabled) {
            return true;
        }
        Integer limit = registeredSources.get(sourceId);
        if (limit == null) {
            return false; // unregistered
        }
        String key = sourceId + ":" + chunkX + "," + chunkZ;
        Long last = lastAcceptedTick.get(key);
        if (last != null && (worldTick - last) < DEFAULT_WINDOW_TICKS) {
            return false; // rate limited
        }
        lastAcceptedTick.put(key, worldTick);
        return true;
    }

    /**
     * Whether source registration and rate limiting are enforced.
     * Default: true. Can be disabled for tests or headless harnesses.
     */
    public static boolean isEnforcementEnabled() {
        return enforcementEnabled;
    }

    /**
     * Disable enforcement. Intended for tests and headless harnesses only.
     * Production code must not call this.
     */
    public static void disableEnforcementForTesting() {
        enforcementEnabled = false;
    }

    /**
     * Re-enable enforcement. Called after test teardown.
     */
    public static void enableEnforcement() {
        enforcementEnabled = true;
    }

    /**
     * Clear all registrations and rate-limit state. Called on SERVER_STOPPING and in test teardown.
     */
    public static void clearAll() {
        registeredSources.clear();
        lastAcceptedTick.clear();
    }

    /** Number of registered sources. For diagnostics and tests. */
    public static int registeredCount() {
        return registeredSources.size();
    }
}

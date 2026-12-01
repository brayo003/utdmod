package com.utdmod.integration;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

/**
 * Per-source, per-(dimension, chunk) tick-interval rate limiter for companion-originated
 * actuation. Implements the audit default from blaac §3.3: one event per source per chunk per
 * {@value #DEFAULT_INTERVAL_TICKS} ticks.
 *
 * <p>Not thread-safe by design: every submission already happens on the server thread, and the
 * enclosing gate rejects off-thread calls before reaching this limiter.
 *
 * <p>The backing map is bounded. Entries older than the interval can never block a future event, so
 * once the map reaches {@value #MAX_ENTRIES} the stale entries are pruned before inserting. This
 * keeps the limiter O(1) under normal operation without an unbounded-growth hazard.
 */
final class ActuationRateLimiter {

    /** Default actuation interval, in ticks (blaac §3.3). */
    static final long DEFAULT_INTERVAL_TICKS = 5L;

    private static final int MAX_ENTRIES = 4096;

    private static final class Key {
        final String sourceId;
        final String dimension;
        final int x;
        final int z;

        Key(String sourceId, String dimension, int x, int z) {
            this.sourceId = sourceId;
            this.dimension = dimension;
            this.x = x;
            this.z = z;
        }

        @Override
        public boolean equals(Object o) {
            if (this == o) {
                return true;
            }
            if (!(o instanceof Key other)) {
                return false;
            }
            return x == other.x && z == other.z
                && sourceId.equals(other.sourceId)
                && dimension.equals(other.dimension);
        }

        @Override
        public int hashCode() {
            int result = sourceId.hashCode();
            result = 31 * result + dimension.hashCode();
            result = 31 * result + x;
            result = 31 * result + z;
            return result;
        }
    }

    private final Map<Key, Long> lastAcceptedTick = new HashMap<>();
    private final long intervalTicks;

    ActuationRateLimiter(long intervalTicks) {
        this.intervalTicks = Math.max(1L, intervalTicks);
    }

    /**
     * @return {@code true} if an event from {@code sourceId} at this chunk is allowed now; on
     *         {@code true} the last-accepted tick is advanced to {@code gameTime}
     */
    boolean allow(String sourceId, String dimension, int x, int z, long gameTime) {
        Key key = new Key(sourceId, dimension, x, z);
        Long last = lastAcceptedTick.get(key);
        if (last != null && gameTime - last < intervalTicks) {
            return false;
        }
        if (lastAcceptedTick.size() >= MAX_ENTRIES) {
            pruneStale(gameTime);
        }
        lastAcceptedTick.put(key, gameTime);
        return true;
    }

    /**
     * Read-only variant of {@link #allow}: reports whether an event would be allowed <em>without</em>
     * recording the acceptance. Used by the gate's dry-run validation so that testing a request never
     * consumes a rate-limit slot.
     */
    boolean wouldAllow(String sourceId, String dimension, int x, int z, long gameTime) {
        Long last = lastAcceptedTick.get(new Key(sourceId, dimension, x, z));
        return last == null || gameTime - last >= intervalTicks;
    }

    private void pruneStale(long gameTime) {
        Iterator<Map.Entry<Key, Long>> it = lastAcceptedTick.entrySet().iterator();
        while (it.hasNext()) {
            if (gameTime - it.next().getValue() >= intervalTicks) {
                it.remove();
            }
        }
    }

    void reset() {
        lastAcceptedTick.clear();
    }

    /** Test seam: number of tracked keys. */
    int trackedKeys() {
        return lastAcceptedTick.size();
    }
}

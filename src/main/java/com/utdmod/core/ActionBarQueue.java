package com.utdmod.core;

import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;

import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Per-player priority action-bar message queue.
 *
 * <p>Callers post a message with a duration in ticks.  On every tick the HUD
 * code calls {@link #tick} to re-send active messages; active messages take
 * priority over the normal tension HUD readout so they are never overwritten.
 *
 * <p>Thread-safety: all methods are {@code synchronized}.  They are called
 * exclusively on the server thread, so contention never occurs; the guard
 * is present as a safety net against future off-thread calls.
 */
public final class ActionBarQueue {

    /** How often (in ticks) the queue re-sends an active message to keep it visible. */
    private static final int RESEND_INTERVAL_TICKS = 10;

    private static final class Entry {
        final Text message;
        /** Server tick at which this entry expires and is removed. */
        final long expiryTick;

        Entry(Text message, long expiryTick) {
            this.message = message;
            this.expiryTick = expiryTick;
        }
    }

    /** playerId → highest-priority pending entry for that player. */
    private static final Map<UUID, Entry> entries = new LinkedHashMap<>();

    private ActionBarQueue() {}

    /**
     * Post a priority action-bar message for {@code player} that will remain
     * visible for {@code durationTicks} ticks (20 ticks = 1 second).
     *
     * <p>If the player already has an active message, the new one replaces it
     * only if it would expire later (longer duration wins).
     */
    public static synchronized void post(ServerPlayerEntity player, Text message, long currentTick, int durationTicks) {
        long expiry = currentTick + durationTicks;
        UUID id = player.getUuid();
        Entry existing = entries.get(id);
        if (existing == null || expiry > existing.expiryTick) {
            entries.put(id, new Entry(message, expiry));
            // Send immediately so there is no initial delay.
            player.sendMessage(message, true);
        }
    }

    /**
     * Called once per server tick.  Re-sends active messages at
     * {@link #RESEND_INTERVAL_TICKS} intervals and expires old ones.
     *
     * @param currentTick the current server tick counter
     * @return {@code true} if the given player has an active priority message
     *         (the HUD caller uses this to suppress the normal tension readout)
     */
    public static synchronized boolean tick(ServerPlayerEntity player, long currentTick) {
        UUID id = player.getUuid();
        Entry entry = entries.get(id);
        if (entry == null) {
            return false;
        }
        if (currentTick >= entry.expiryTick) {
            entries.remove(id);
            return false;
        }
        // Re-send on the interval so the action bar never fades mid-message.
        if (currentTick % RESEND_INTERVAL_TICKS == 0) {
            player.sendMessage(entry.message, true);
        }
        return true;
    }

    /**
     * Expire all entries for a player who has disconnected so stale UUIDs
     * do not accumulate in the map.
     */
    public static synchronized void onPlayerDisconnect(UUID playerId) {
        entries.remove(playerId);
    }

    /** Test / world-reload reset. */
    public static synchronized void clear() {
        entries.clear();
    }
}

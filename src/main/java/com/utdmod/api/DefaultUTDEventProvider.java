package com.utdmod.api;

import java.util.Collection;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.Consumer;

/**
 * Default {@link UTDEventProvider} implementation.
 *
 * <p>Subscriptions are stored in a {@link CopyOnWriteArrayList} so that iteration during
 * emission is safe against concurrent unsubscribe calls. Dispatch always runs on the server
 * thread; no additional synchronisation is needed beyond the list's own write-lock.
 *
 * <p>The static subscription list is cleared on SERVER_STOPPING via
 * {@link #clearSubscriptions()} to prevent stale registrations surviving server restarts
 * in one JVM.
 */
final class DefaultUTDEventProvider implements UTDEventProvider {

    static final DefaultUTDEventProvider INSTANCE = new DefaultUTDEventProvider();

    /** All event types declared in {@link UTDEventType} are wired in production. */
    private static final Set<UTDEventType> SUPPORTED = EnumSet.allOf(UTDEventType.class);

    private record Subscription(Set<UTDEventType> types, Consumer<UTDEvent> listener) {}

    private static final CopyOnWriteArrayList<Subscription> SUBSCRIPTIONS =
        new CopyOnWriteArrayList<>();

    private DefaultUTDEventProvider() {}

    @Override
    public Runnable subscribe(Set<UTDEventType> types, Consumer<UTDEvent> listener) {
        if (types == null || types.isEmpty() || listener == null) {
            return () -> {};
        }
        Set<UTDEventType> copy = EnumSet.copyOf(types);
        Subscription sub = new Subscription(copy, listener);
        SUBSCRIPTIONS.add(sub);
        return () -> SUBSCRIPTIONS.remove(sub);
    }

    @Override
    public Collection<UTDEventType> getSupportedEventTypes() {
        return SUPPORTED;
    }

    /**
     * Emit an event to all matching subscribers. Called from production code on the server thread.
     * A faulty listener is silenced; it cannot break simulation execution.
     */
    static void emit(UTDEvent event) {
        if (event == null || SUBSCRIPTIONS.isEmpty()) {
            return;
        }
        for (Subscription sub : SUBSCRIPTIONS) {
            if (sub.types().contains(event.type())) {
                try {
                    sub.listener().accept(event);
                } catch (RuntimeException ignored) {
                    // A faulty companion listener must not break the simulation tick.
                }
            }
        }
    }

    /**
     * Remove all subscriptions. Called from SERVER_STOPPING so the static list cannot leak
     * stale registrations across server restarts in one JVM.
     */
    static void clearSubscriptions() {
        SUBSCRIPTIONS.clear();
    }

    /** Test seam: number of active subscriptions. */
    static int subscriptionCount() {
        return SUBSCRIPTIONS.size();
    }
}

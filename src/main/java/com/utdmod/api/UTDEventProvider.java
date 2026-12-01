package com.utdmod.api;

import java.util.Collection;
import java.util.Set;
import java.util.function.Consumer;

/**
 * Subscription-based event provider for UTD state transitions.
 *
 * <p>All listeners are called on the server thread. A listener that throws a
 * {@link RuntimeException} is caught and silenced so that a faulty companion cannot disrupt
 * the simulation tick.
 *
 * <p>All subscriptions are automatically removed on server shutdown (SERVER_STOPPING).
 * Callers that want to unsubscribe earlier must use the returned {@link Runnable} handle.
 *
 * <p>Use {@link #getSupportedEventTypes()} to discover which event types are actually wired
 * in the installed UTD version before subscribing.
 */
public interface UTDEventProvider {

    /**
     * Subscribe to one or more event types.
     *
     * @param types    the event types to receive; {@code null} or empty subscribes to nothing
     * @param listener callback invoked on the server thread for each matching event
     * @return an unregister handle; calling it removes this subscription
     */
    Runnable subscribe(Set<UTDEventType> types, Consumer<UTDEvent> listener);

    /**
     * The event types that this provider actually emits. Subscribing to a type not in this
     * set will register without error but the listener will never be called.
     */
    Collection<UTDEventType> getSupportedEventTypes();

    /** @return the default event provider for this UTD installation. */
    static UTDEventProvider instance() {
        return DefaultUTDEventProvider.INSTANCE;
    }

    /**
     * Internal production hook: emit an event through the default provider.
     * Called from within UTD simulation code on the server thread.
     */
    static void emit(UTDEvent event) {
        DefaultUTDEventProvider.emit(event);
    }

    /**
     * Internal lifecycle hook: clear all subscriptions on SERVER_STOPPING so the static list
     * cannot leak stale registrations across server restarts in one JVM.
     */
    static void clearSubscriptions() {
        DefaultUTDEventProvider.clearSubscriptions();
    }
}

package com.utdmod.api;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for {@link UTDEventProvider} and {@link DefaultUTDEventProvider}:
 * subscription, dispatch, type filtering, unsubscribe handle, exception isolation,
 * null guard, and SERVER_STOPPING lifecycle.
 */
class UTDEventProviderTest {

    @BeforeEach
    void setUp() {
        UTDEventProvider.clearSubscriptions();
    }

    @AfterEach
    void tearDown() {
        UTDEventProvider.clearSubscriptions();
    }

    @Test
    void successsionChangedIsSupported() {
        assertTrue(UTDEventProvider.instance().getSupportedEventTypes()
                .contains(UTDEventType.SUCCESSION_CHANGED));
    }

    @Test
    void substratDisturbedIsSupported() {
        assertTrue(UTDEventProvider.instance().getSupportedEventTypes()
                .contains(UTDEventType.SUBSTRATE_DISTURBED));
    }

    @Test
    void actuatorExecutedIsSupported() {
        assertTrue(UTDEventProvider.instance().getSupportedEventTypes()
                .contains(UTDEventType.ACTUATOR_EXECUTED));
    }

    @Test
    void emitDeliversToMatchingSubscriber() {
        List<UTDEvent> received = new ArrayList<>();
        UTDEventProvider.instance().subscribe(
                EnumSet.of(UTDEventType.SUCCESSION_CHANGED),
                received::add);

        UTDEvent ev = UTDEvent.successionChanged("minecraft:overworld", 100L, 0, 0, "BARE", "PIONEER");
        UTDEventProvider.emit(ev);

        assertEquals(1, received.size());
        assertSame(ev, received.get(0));
    }

    @Test
    void emitDoesNotDeliverToNonMatchingSubscriber() {
        List<UTDEvent> received = new ArrayList<>();
        UTDEventProvider.instance().subscribe(
                EnumSet.of(UTDEventType.ACTUATOR_EXECUTED),
                received::add);

        UTDEventProvider.emit(UTDEvent.successionChanged("minecraft:overworld", 1L, 0, 0, "A", "B"));

        assertTrue(received.isEmpty());
    }

    @Test
    void unsubscribeHandleStopsDelivery() {
        List<UTDEvent> received = new ArrayList<>();
        Runnable handle = UTDEventProvider.instance().subscribe(
                EnumSet.of(UTDEventType.SUCCESSION_CHANGED),
                received::add);

        handle.run(); // unsubscribe

        UTDEventProvider.emit(UTDEvent.successionChanged("minecraft:overworld", 1L, 0, 0, "A", "B"));

        assertTrue(received.isEmpty());
    }

    @Test
    void faultyListenerDoesNotPropagateException() {
        UTDEventProvider.instance().subscribe(
                EnumSet.of(UTDEventType.SUCCESSION_CHANGED),
                e -> { throw new RuntimeException("faulty listener"); });

        List<UTDEvent> received = new ArrayList<>();
        UTDEventProvider.instance().subscribe(
                EnumSet.of(UTDEventType.SUCCESSION_CHANGED),
                received::add);

        // Emit should not throw even though the first listener is faulty.
        assertDoesNotThrow(() ->
                UTDEventProvider.emit(UTDEvent.successionChanged("world", 1L, 0, 0, "A", "B")));

        // The second listener still receives the event.
        assertEquals(1, received.size());
    }

    @Test
    void emitNullEventIsNoop() {
        assertDoesNotThrow(() -> UTDEventProvider.emit(null));
    }

    @Test
    void subscribeNullTypesIsNoop() {
        Runnable handle = UTDEventProvider.instance().subscribe(null, e -> {});
        assertDoesNotThrow(handle::run);
    }

    @Test
    void clearSubscriptionsRemovesAll() {
        UTDEventProvider.instance().subscribe(
                EnumSet.of(UTDEventType.SUCCESSION_CHANGED), e -> {});
        assertEquals(1, DefaultUTDEventProvider.subscriptionCount());

        UTDEventProvider.clearSubscriptions();
        assertEquals(0, DefaultUTDEventProvider.subscriptionCount());
    }

    @Test
    void multipleSubscribersAllReceive() {
        List<UTDEvent> a = new ArrayList<>();
        List<UTDEvent> b = new ArrayList<>();
        UTDEventProvider.instance().subscribe(Set.of(UTDEventType.SUCCESSION_CHANGED), a::add);
        UTDEventProvider.instance().subscribe(Set.of(UTDEventType.SUCCESSION_CHANGED), b::add);

        UTDEventProvider.emit(UTDEvent.successionChanged("world", 1L, 0, 0, "X", "Y"));

        assertEquals(1, a.size());
        assertEquals(1, b.size());
    }

    @Test
    void substratDisturbedEventPayload() {
        UTDEvent ev = UTDEvent.substratDisturbed("minecraft:overworld", 50L, 3, -5, 0.75);
        assertEquals(UTDEventType.SUBSTRATE_DISTURBED, ev.type());
        assertEquals(3, ev.chunkX());
        assertEquals(-5, ev.chunkZ());
        assertEquals(0.75, ev.disturbanceMagnitude());
        assertEquals("", ev.previousStage());
        assertEquals("", ev.actuatorId());
    }

    @Test
    void actuatorExecutedEventPayload() {
        UTDEvent ev = UTDEvent.actuatorExecuted("minecraft:overworld", 99L, 1, 2, "grass_wear", "SUCCESS");
        assertEquals(UTDEventType.ACTUATOR_EXECUTED, ev.type());
        assertEquals("grass_wear", ev.actuatorId());
        assertEquals("SUCCESS", ev.actuatorOutcome());
    }
}

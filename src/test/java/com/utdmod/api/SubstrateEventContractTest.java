package com.utdmod.api;

import com.utdmod.tension.AspectType;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.EnumMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Boundary contract for the third-party {@link SubstrateEvent} surface.
 *
 * <p>Phase E, defect D1: {@code burstMagnitude} was validated by the API but never applied by
 * {@link SubstrateEventSink}. The owner decision was to <b>remove</b> it from the external contract
 * rather than invent behaviour for it. These tests pin that removal and the surviving magnitude
 * rules so the field cannot silently return.
 */
class SubstrateEventContractTest {

    private static SubstrateEvent event(Map<AspectType, Double> aspects, double disturbance) {
        return new SubstrateEvent(
            new Identifier("utdmod", "demo"),
            1,
            new Identifier("utdmod", "mine"),
            new Identifier("minecraft", "overworld"),
            new ChunkPos(0, 0),
            0L,
            aspects,
            disturbance);
    }

    private static Map<AspectType, Double> oneAspect() {
        Map<AspectType, Double> aspects = new EnumMap<>(AspectType.class);
        aspects.put(AspectType.EXTRACTIVE, 0.1);
        return aspects;
    }

    @Test
    void burstMagnitudeIsGoneFromTheExternalContract() {
        for (var field : SubstrateEvent.class.getDeclaredFields()) {
            assertFalse("burstMagnitude".equals(field.getName()),
                "burstMagnitude must be removed from SubstrateEvent, not validated-but-ignored");
        }
        assertEquals(2.0, SubstrateEvent.MAX_DISTURBANCE, 0.0,
            "the disturbance cap remains part of the contract");
    }

    @Test
    void disturbanceOverCapIsRejected() {
        SubstrateEventValidator.Result result =
            SubstrateEventValidator.validate(event(oneAspect(), SubstrateEvent.MAX_DISTURBANCE + 0.5));
        assertFalse(result.accepted);
        assertEquals(SubstrateEventValidator.RejectReason.MAGNITUDE_OVER_CAP, result.reason);
    }

    @Test
    void nanDisturbanceIsRejected() {
        SubstrateEventValidator.Result result = SubstrateEventValidator.validate(event(oneAspect(), Double.NaN));
        assertFalse(result.accepted);
        assertEquals(SubstrateEventValidator.RejectReason.NON_FINITE_MAGNITUDE, result.reason);
    }

    @Test
    void negativeDisturbanceIsRejected() {
        SubstrateEventValidator.Result result = SubstrateEventValidator.validate(event(oneAspect(), -0.1));
        assertFalse(result.accepted);
        assertEquals(SubstrateEventValidator.RejectReason.NEGATIVE_MAGNITUDE, result.reason);
    }

    @Test
    void disturbanceAtOrBelowCapIsAcceptedWhenAspectsAreValid() {
        assertTrue(SubstrateEventValidator.validate(event(oneAspect(), 0.0)).accepted);
        assertTrue(SubstrateEventValidator.validate(event(oneAspect(), SubstrateEvent.MAX_DISTURBANCE)).accepted);
    }

    @Test
    void boundaryRejectReasonsExistForDimensionAndThread() {
        assertTrue(reasonExists("DIMENSION_MISMATCH"));
        assertTrue(reasonExists("WRONG_THREAD"));
    }

    private static boolean reasonExists(String name) {
        for (SubstrateEventValidator.RejectReason reason : SubstrateEventValidator.RejectReason.values()) {
            if (reason.name().equals(name)) {
                return true;
            }
        }
        return false;
    }
}

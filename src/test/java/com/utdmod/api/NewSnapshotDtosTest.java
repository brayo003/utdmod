package com.utdmod.api;

import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Structural / availability tests for the three new snapshot DTOs added in the
 * API-gap remediation pass: SubstrateSnapshot, ModalSnapshot, EndogenousCouplingSnapshot.
 */
class NewSnapshotDtosTest {

    // ── SubstrateSnapshot ──────────────────────────────────────────────────────

    @Test
    void substrateUninitializedFactory() {
        SubstrateSnapshot s = SubstrateSnapshot.uninitialized("minecraft:overworld", 2, -3, 42L);
        assertEquals(SnapshotAvailability.UNINITIALIZED, s.availability());
        assertEquals("minecraft:overworld", s.worldId());
        assertEquals(2, s.chunkX());
        assertEquals(-3, s.chunkZ());
        assertEquals(42L, s.worldTick());
        assertEquals(0.0, s.activation());
        assertEquals(0.0, s.memory());
        assertEquals(0.0, s.fieldDepth());
        assertEquals(0.0, s.transport());
        assertEquals(0.0, s.structuralResistance());
        assertEquals(0.0, s.baseline());
        assertEquals(0.0, s.localTension());
        assertEquals(0.0, s.traversalExposure());
    }

    @Test
    void substrateSnapshotIsImmutable() {
        SubstrateSnapshot s = new SubstrateSnapshot(
                SnapshotAvailability.AVAILABLE, "minecraft:overworld",
                0, 0, 1L, 0.5, 0.3, 0.1, 0.05, 0.6, 0.2, 0.4, 12.0);
        // Records are inherently immutable; confirm the values round-trip.
        assertEquals(0.5, s.activation());
        assertEquals(0.3, s.memory());
        assertEquals(0.6, s.structuralResistance());
        assertEquals(12.0, s.traversalExposure());
    }

    // ── ModalSnapshot ──────────────────────────────────────────────────────────

    @Test
    void modalUnavailableFactory() {
        ModalSnapshot m = ModalSnapshot.unavailable("minecraft:the_nether", 1, 1, 10L);
        assertEquals(SnapshotAvailability.UNAVAILABLE, m.availability());
        assertEquals("NONE", m.dominantAspect());
        assertEquals("NONE", m.secondaryAspect());
        assertEquals(0.0, m.dominanceMagnitude());
        assertEquals(0.0, m.totalIntensity());
        assertTrue(m.aspectSignature().isEmpty());
    }

    @Test
    void modalUninitializedFactory() {
        ModalSnapshot m = ModalSnapshot.uninitialized("minecraft:overworld", 0, 0, 5L);
        assertEquals(SnapshotAvailability.UNINITIALIZED, m.availability());
        assertEquals("NONE", m.dominantAspect());
    }

    @Test
    void modalAvailablePayload() {
        ModalSnapshot m = new ModalSnapshot(
                SnapshotAvailability.AVAILABLE, "minecraft:overworld",
                3, 4, 20L, "FIRE", 0.8, "WATER", 1.1,
                Map.of("FIRE", 0.8, "WATER", 0.3));
        assertEquals("FIRE", m.dominantAspect());
        assertEquals(0.8, m.dominanceMagnitude());
        assertEquals("WATER", m.secondaryAspect());
        assertEquals(1.1, m.totalIntensity());
        assertEquals(2, m.aspectSignature().size());
    }

    // ── EndogenousCouplingSnapshot ─────────────────────────────────────────────

    @Test
    void endogenousUninitializedFactory() {
        EndogenousCouplingSnapshot e =
                EndogenousCouplingSnapshot.uninitialized("minecraft:overworld", 0, 0, 1L);
        assertEquals(SnapshotAvailability.UNINITIALIZED, e.availability());
        assertEquals(0.0, e.organicMemoryForcing());
        assertEquals(0.0, e.structuralDepthForcing());
        assertTrue(e.isZero());
    }

    @Test
    void endogenousAvailablePayload() {
        EndogenousCouplingSnapshot e = new EndogenousCouplingSnapshot(
                SnapshotAvailability.AVAILABLE, "minecraft:overworld",
                1, 2, 30L, 0.42, 0.65, false);
        assertEquals(0.42, e.organicMemoryForcing());
        assertEquals(0.65, e.structuralDepthForcing());
        assertFalse(e.isZero());
    }

    @Test
    void endogenousIsZeroTrueWhenBothZero() {
        EndogenousCouplingSnapshot e = new EndogenousCouplingSnapshot(
                SnapshotAvailability.AVAILABLE, "minecraft:overworld",
                0, 0, 1L, 0.0, 0.0, true);
        assertTrue(e.isZero());
    }

    // ── Capability IDs ─────────────────────────────────────────────────────────

    @Test
    void capabilityIdsExistAndAreDistinct() {
        String[] ids = {
            UTDStateProvider.CAPABILITY_SUBSTRATE,
            UTDStateProvider.CAPABILITY_SEMANTICS,
            UTDStateProvider.CAPABILITY_MODAL,
            UTDStateProvider.CAPABILITY_ECOLOGY,
            UTDStateProvider.CAPABILITY_ENDOGENOUS_COUPLING,
            UTDStateProvider.CAPABILITY_REGION,
            UTDStateProvider.CAPABILITY_GLOBAL
        };
        assertEquals(7, java.util.Set.of(ids).size(), "Capability IDs must be distinct");
    }
}

package com.utdmod.api.example;

import com.utdmod.api.UTDEnvironmentApi;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/** Behavioural proof for the example companion adapter (no server required). */
class CompanionCropGrowthAdapterTest {

    @Test
    void missingOrUnloadedDataIsVanillaNeutral() {
        assertEquals(CompanionCropGrowthAdapter.NEUTRAL,
            CompanionCropGrowthAdapter.growthMultiplier(null));
        assertEquals(CompanionCropGrowthAdapter.NEUTRAL,
            CompanionCropGrowthAdapter.growthMultiplier(snapshot(
                UTDEnvironmentApi.Availability.UNAVAILABLE, 0, "NONE", 0)));
        assertEquals(CompanionCropGrowthAdapter.NEUTRAL,
            CompanionCropGrowthAdapter.growthMultiplier(snapshot(
                UTDEnvironmentApi.Availability.CHUNK_UNLOADED, 0, "NONE", 0)));
    }

    @Test
    void loadedChunkWithoutRegionIsVanillaNeutral() {
        assertEquals(CompanionCropGrowthAdapter.NEUTRAL,
            CompanionCropGrowthAdapter.growthMultiplier(snapshot(
                UTDEnvironmentApi.Availability.NO_REGION, 0, "NONE", 0)));
    }

    @Test
    void regionalStressSlowsGrowthAndGrowingRegionSpeedsItSlightly() {
        double strained = CompanionCropGrowthAdapter.growthMultiplier(snapshot(
            UTDEnvironmentApi.Availability.AVAILABLE, 12, "STRAINED", 0));
        double fractured = CompanionCropGrowthAdapter.growthMultiplier(snapshot(
            UTDEnvironmentApi.Availability.AVAILABLE, 12, "FRACTURED", 0));
        double growing = CompanionCropGrowthAdapter.growthMultiplier(snapshot(
            UTDEnvironmentApi.Availability.AVAILABLE, 12, "GROWING", 0));

        assertTrue(fractured < strained, "Fractured must be worse than strained");
        assertTrue(strained < CompanionCropGrowthAdapter.NEUTRAL);
        assertTrue(growing > CompanionCropGrowthAdapter.NEUTRAL);
        assertTrue(growing <= 1.15);
    }

    @Test
    void cultivationHistoryOnlyAppliesToNonStressedRegions() {
        double stressedHistory = CompanionCropGrowthAdapter.growthMultiplier(snapshot(
            UTDEnvironmentApi.Availability.AVAILABLE, 12, "STRAINED", 64));
        double growingHistory = CompanionCropGrowthAdapter.growthMultiplier(snapshot(
            UTDEnvironmentApi.Availability.AVAILABLE, 12, "GROWING", 64));

        assertEquals(0.75, stressedHistory, 1e-12, "History must not rescue a stressed regime");
        assertEquals(1.10, growingHistory, 1e-12);
    }

    @Test
    void multiplierIsAlwaysBounded() {
        for (String state : new String[] {"GROWING", "DORMANT", "STRAINED", "FRACTURED", "ANCIENT", "UNKNOWN"}) {
            for (long crops : new long[] {0, 31, 32, 1_000_000}) {
                double m = CompanionCropGrowthAdapter.growthMultiplier(snapshot(
                    UTDEnvironmentApi.Availability.AVAILABLE, 1, state, crops));
                assertTrue(m >= 0.5 && m <= 1.15, state + "/" + crops + " -> " + m);
            }
        }
    }

    private static UTDEnvironmentApi.EnvironmentSnapshot snapshot(
        UTDEnvironmentApi.Availability availability, int identity, String state, long crops) {
        return new UTDEnvironmentApi.EnvironmentSnapshot(
            availability, "minecraft:overworld", 0, 0,
            0.1, 0.02, 0.01, 0.005, 0.001, 0.0, 0.0,
            identity, state, 10, 0.2, 2,
            0, 0, 0, 0, 0, crops);
    }
}

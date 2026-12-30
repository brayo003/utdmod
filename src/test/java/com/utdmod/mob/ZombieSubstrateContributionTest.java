package com.utdmod.mob;

import com.utdmod.tension.ChunkTensionData;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Properties;

import static org.junit.jupiter.api.Assertions.*;

/** Headless contract tests for bounded zombie substrate contribution. */
class ZombieSubstrateContributionTest {

    @BeforeEach
    void setUp() {
        ZombieSubstrateContributionConfig.reset();
        ZombieSubstrateContributionService.resetForTests();
    }

    @AfterEach
    void tearDown() {
        ZombieSubstrateContributionConfig.reset();
        ZombieSubstrateContributionService.resetForTests();
    }

    @Test
    void defaultsAreDisabledAndBoundedValuesMatchSpecification() {
        assertFalse(ZombieSubstrateContributionConfig.enabled);
        assertEquals(0.001, ZombieSubstrateContributionConfig.perZombie, 1e-15);
        assertEquals(8, ZombieSubstrateContributionConfig.maxZombiesPerChunk);
        assertEquals(0.008, ZombieSubstrateContributionConfig.maxImpulsePerChunk, 1e-15);
        assertEquals(5, ZombieSubstrateContributionConfig.cooldownTicks);
    }

    @Test
    void propertyLoadClampsUnsafeValuesToFallbackDefaults() {
        Properties p = new Properties();
        p.setProperty(ZombieSubstrateContributionConfig.KEY_ENABLED, "true");
        p.setProperty(ZombieSubstrateContributionConfig.KEY_PER_ZOMBIE, "999");
        p.setProperty(ZombieSubstrateContributionConfig.KEY_MAX_ZOMBIES, "-3");
        p.setProperty(ZombieSubstrateContributionConfig.KEY_MAX_IMPULSE, "NaN");
        p.setProperty(ZombieSubstrateContributionConfig.KEY_COOLDOWN, "abc");
        ZombieSubstrateContributionConfig.load(p);
        assertTrue(ZombieSubstrateContributionConfig.enabled);
        assertEquals(ZombieSubstrateContributionConfig.DEFAULT_PER_ZOMBIE,
            ZombieSubstrateContributionConfig.perZombie, 1e-15);
        assertEquals(ZombieSubstrateContributionConfig.DEFAULT_MAX_ZOMBIES,
            ZombieSubstrateContributionConfig.maxZombiesPerChunk);
        assertEquals(ZombieSubstrateContributionConfig.DEFAULT_MAX_IMPULSE,
            ZombieSubstrateContributionConfig.maxImpulsePerChunk, 1e-15);
        assertEquals(ZombieSubstrateContributionConfig.DEFAULT_COOLDOWN_TICKS,
            ZombieSubstrateContributionConfig.cooldownTicks);
    }

    @Test
    void impulseComputationIsBoundedAndRejectsInvalidInputs() {
        assertEquals(0.0, ZombieSubstrateContribution.computeImpulse(0, 0.001, 8, 0.008), 1e-15);
        assertEquals(0.0, ZombieSubstrateContribution.computeImpulse(-1, 0.001, 8, 0.008), 1e-15);
        assertEquals(0.001, ZombieSubstrateContribution.computeImpulse(1, 0.001, 8, 0.008), 1e-15);
        assertEquals(0.008, ZombieSubstrateContribution.computeImpulse(8, 0.001, 8, 0.008), 1e-15);
        assertEquals(0.008, ZombieSubstrateContribution.computeImpulse(100, 0.001, 8, 0.008), 1e-15);
        // Max impulse cap dominates if config allows higher per-zombie than chunk cap.
        assertEquals(0.005, ZombieSubstrateContribution.computeImpulse(8, 0.001, 8, 0.005), 1e-15);
        assertEquals(0.0, ZombieSubstrateContribution.computeImpulse(8, Double.NaN, 8, 0.008), 1e-15);
        assertEquals(0.0, ZombieSubstrateContribution.computeImpulse(8, 0.001, 8, Double.POSITIVE_INFINITY), 1e-15);
        assertEquals(0.0, ZombieSubstrateContribution.computeImpulse(8, -1, 8, 0.008), 1e-15);
        assertEquals(0.0, ZombieSubstrateContribution.computeImpulse(8, 0.001, 0, 0.008), 1e-15);
        // Extreme per-zombie overflow cannot exceed cap.
        assertEquals(0.008, ZombieSubstrateContribution.computeImpulse(8, Double.MAX_VALUE, 8, 0.008), 1e-15);
    }

    @Test
    void attributionIsDeterministicPerOwnChunkWithNoNeighborSpread() {
        Map<ChunkPos, Integer> counts = new LinkedHashMap<>();
        counts.put(new ChunkPos(5, -2), 3);
        counts.put(new ChunkPos(0, 0), 20);
        counts.put(new ChunkPos(9, 9), 0);
        Map<ChunkPos, Double> impulses = ZombieSubstrateContribution.impulsesByChunk(
            counts, 0.001, 8, 0.008);
        assertEquals(2, impulses.size());
        assertEquals(0.003, impulses.get(new ChunkPos(5, -2)), 1e-15);
        assertEquals(0.008, impulses.get(new ChunkPos(0, 0)), 1e-15);
        assertNull(impulses.get(new ChunkPos(9, 9)));
        assertNull(impulses.get(new ChunkPos(6, -2)), "no neighbor spread");
        assertTrue(Map.of().equals(ZombieSubstrateContribution.impulsesByChunk(
            null, 0.001, 8, 0.008)));
    }

    @Test
    void disabledSwitchIsNegativeControlWithNoInjectionOrMetrics() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(1, 1);
        ZombieSubstrateContributionService.ContributionReport report =
            ZombieSubstrateContributionService.applyCounts(data, Map.of(pos, 8), 1L);
        assertEquals(0, report.contributedChunks());
        assertEquals(0.0, report.totalImpulse(), 0.0);
        assertEquals(0.0, data.consumeInstantaneousImpulse(pos), 0.0);
        ZombieSubstrateContributionMetrics.Snapshot snap =
            ZombieSubstrateContributionService.metrics().snapshot();
        assertEquals(1, snap.disabledSkipped());
        assertEquals(0, snap.injections());
        assertEquals(0.0, snap.totalImpulse(), 0.0);
    }

    @Test
    void enabledServiceInjectsBoundedImpulseThroughAuthoritativeChunkTensionDataWithCooldown() {
        ZombieSubstrateContributionConfig.setEnabled(true);
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos a = new ChunkPos(0, 0);
        ChunkPos b = new ChunkPos(1, 0);
        Map<ChunkPos, Integer> counts = new LinkedHashMap<>();
        counts.put(a, 100);
        counts.put(b, 2);

        var first = ZombieSubstrateContributionService.applyCounts(data, counts, 10L);
        assertEquals(2, first.contributedChunks());
        assertEquals(0.008, first.impulsesByChunk().get(a), 1e-15);
        assertEquals(0.002, first.impulsesByChunk().get(b), 1e-15);
        assertEquals(0.010, first.totalImpulse(), 1e-15);
        // Authoritative queue holds exactly the injected amounts.
        assertEquals(0.008, data.consumeInstantaneousImpulse(a), 1e-15);
        assertEquals(0.002, data.consumeInstantaneousImpulse(b), 1e-15);

        // Inside cooldown: no additional injection.
        var second = ZombieSubstrateContributionService.applyCounts(data, counts, 12L);
        assertEquals(0, second.contributedChunks());
        assertEquals(2, second.skippedCooldown());
        assertEquals(0.0, data.consumeInstantaneousImpulse(a), 0.0);

        // At cooldown boundary, injection resumes.
        var third = ZombieSubstrateContributionService.applyCounts(data, counts, 15L);
        assertEquals(2, third.contributedChunks());
        assertEquals(0.008, data.consumeInstantaneousImpulse(a), 1e-15);

        // Unloading chunk clears its cooldown latch only.
        var fourth = ZombieSubstrateContributionService.applyCounts(data, Map.of(a, 1), 16L);
        assertEquals(0, fourth.contributedChunks());
        ZombieSubstrateContributionService.onChunkUnloaded(a);
        var fifth = ZombieSubstrateContributionService.applyCounts(data, Map.of(a, 1), 16L);
        assertEquals(1, fifth.contributedChunks());
        assertEquals(0.001, fifth.totalImpulse(), 1e-15);

        ZombieSubstrateContributionMetrics.Snapshot snap =
            ZombieSubstrateContributionService.metrics().snapshot();
        assertEquals(5, snap.injections());
        assertEquals(0.021, snap.totalImpulse(), 1e-12);
        assertEquals(0.008, snap.maxImpulse(), 1e-15);
    }

    @Test
    void zeroCountAndNullInputsAreNoOpsWhenEnabled() {
        ZombieSubstrateContributionConfig.setEnabled(true);
        ChunkTensionData data = new ChunkTensionData();
        var zero = ZombieSubstrateContributionService.applyCounts(data, Map.of(new ChunkPos(0, 0), 0), 1L);
        assertEquals(0, zero.contributedChunks());
        assertEquals(1, zero.skippedZero());
        var nullData = ZombieSubstrateContributionService.applyCounts(null, Map.of(new ChunkPos(0, 0), 2), 1L);
        assertEquals(0, nullData.contributedChunks());
        var nullMap = ZombieSubstrateContributionService.applyCounts(data, null, 1L);
        assertEquals(0, nullMap.contributedChunks());
    }
}

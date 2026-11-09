package com.utdmod.tension;

import com.utdmod.config.UTDConfig;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Forensic H1: impulses/aspects queued for chunks must enter the integration candidate set.
 * Full ServerWorld integration remains a live validation item; this suite proves the
 * scheduling precondition used by {@code TensionServerTick.tickSubstrate}.
 */
public class ImpulseSchedulingContractTest {

    private boolean originalModal;

    @BeforeEach
    void setUp() {
        originalModal = UTDConfig.modalEnabled;
        UTDConfig.modalEnabled = true;
    }

    @AfterEach
    void tearDown() {
        UTDConfig.modalEnabled = originalModal;
    }

    @Test
    void virginChunkImpulseCreatesSubstrateAndIsScheduled() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos virgin = new ChunkPos(17, -9);
        assertNull(data.getSubstrateState(virgin), "precondition: untouched chunk has no state");

        data.addInstantaneousImpulse(virgin, 0.042);

        assertNotNull(data.getSubstrateState(virgin), "impulse must create substrate state");
        List<ChunkPos> candidates = data.collectLoadedIntegrationCandidates((x, z) -> true);
        assertTrue(candidates.contains(virgin), "virgin chunk must be an integration candidate");
        assertEquals(0.042, data.consumeInstantaneousImpulse(virgin), 1e-15);
        assertEquals(0.0, data.consumeInstantaneousImpulse(virgin), 1e-15,
            "exactly-once: second consume must be zero");
    }

    @Test
    void forestryNeighborImpulsesCreateStateOnEachNeighbor() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos center = new ChunkPos(3, 4);
        double base = 0.0085;
        // Mirrors ChunkTensionManager.addForestryTension neighbor spread.
        data.addInstantaneousImpulse(center, base);
        int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        for (int[] d : dirs) {
            data.addInstantaneousImpulse(new ChunkPos(center.x + d[0], center.z + d[1]), base * 0.42);
        }

        Set<ChunkPos> expected = new HashSet<>();
        expected.add(center);
        for (int[] d : dirs) {
            expected.add(new ChunkPos(center.x + d[0], center.z + d[1]));
        }
        for (ChunkPos pos : expected) {
            assertNotNull(data.getSubstrateState(pos), "neighbor " + pos + " must have substrate");
            assertTrue(data.getPendingImpulsePositions().contains(pos));
        }
        List<ChunkPos> candidates = data.collectLoadedIntegrationCandidates((x, z) -> true);
        assertTrue(candidates.containsAll(expected));
        assertEquals(base * 0.42, data.consumeInstantaneousImpulse(new ChunkPos(4, 4)), 1e-15);
    }

    @Test
    void multiplePendingImpulsesAccumulateThenConsumeOnce() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        data.addInstantaneousImpulse(pos, 0.05);
        data.addInstantaneousImpulse(pos, 0.03);
        data.addInstantaneousImpulse(pos, -0.01);
        assertEquals(0.07, data.consumeInstantaneousImpulse(pos), 1e-15);
        assertEquals(0.0, data.consumeInstantaneousImpulse(pos), 1e-15);
        assertTrue(data.getPendingImpulsePositions().isEmpty());
    }

    @Test
    void unrelatedChunksAreNotInitialized() {
        ChunkTensionData data = new ChunkTensionData();
        data.addInstantaneousImpulse(new ChunkPos(1, 1), 0.01);
        assertNull(data.getSubstrateState(new ChunkPos(2, 2)));
        assertEquals(1, data.getSubstrateStatesView().size());
    }

    @Test
    void modalContributionAloneSchedulesChunk() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(8, 8);
        data.addModalContribution(pos, AspectType.ARCANE, 0.08);
        assertNotNull(data.getSubstrateState(pos));
        assertTrue(data.collectLoadedIntegrationCandidates((x, z) -> true).contains(pos));
    }

    @Test
    void pendingImpulsesAreNotSerialized() {
        // Lifecycle contract: instantaneousImpulses are transient (not in writeNbt).
        // Documented live validation: save/reload between enqueue and integrate loses pending.
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        data.addInstantaneousImpulse(pos, 0.042);
        var nbt = data.writeNbt(new net.minecraft.nbt.NbtCompound());
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);
        assertNotNull(restored.getSubstrateState(pos), "substrate state persists");
        assertEquals(0.0, restored.consumeInstantaneousImpulse(pos), 1e-15,
            "pending impulse must not survive NBT round-trip");
    }

    @Test
    void unloadedPredicateExcludesChunkFromCandidates() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(5, 5);
        data.addInstantaneousImpulse(pos, 0.01);
        List<ChunkPos> loaded = data.collectLoadedIntegrationCandidates((x, z) -> false);
        assertTrue(loaded.isEmpty());
        assertEquals(0.01, data.consumeInstantaneousImpulse(pos), 1e-15,
            "impulse remains queued while unloaded from the candidate set");
    }
}

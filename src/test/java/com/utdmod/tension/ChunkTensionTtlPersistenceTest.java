package com.utdmod.tension;

import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 7 persistence remediation: durable TTL access metadata.
 *
 * <p>TTL age is real-world retention metadata. It must survive save/reload but must never be
 * used to advance frozen field dynamics (see {@link ChunkTensionFreezeSemanticsTest}).
 */
class ChunkTensionTtlPersistenceTest {

    @Test
    void persistedTimestampSurvivesSaveAndReload() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(3, 4);
        data.getOrCreateSubstrateState(pos);
        long timestamp = data.getLastAccessMs(pos);
        assertTrue(timestamp > 0);

        ChunkTensionData reloaded = ChunkTensionData.fromNbt(data.writeNbt(new NbtCompound()));

        assertEquals(timestamp, reloaded.getLastAccessMs(pos),
            "Loading must not reset a persisted TTL timestamp");
    }

    @Test
    void loadingDoesNotResetPersistedAge() {
        long oldTimestamp = System.currentTimeMillis() - 123_456L;
        ChunkPos pos = new ChunkPos(9, 9);
        NbtCompound chunk = substrateChunk(pos, 0.4, 0.2, 0.01, 0.5, 0.1);
        chunk.putLong("lastAccessMs", oldTimestamp);

        ChunkTensionData loaded = ChunkTensionData.fromNbt(list(chunk));

        assertEquals(oldTimestamp, loaded.getLastAccessMs(pos),
            "Persisted age is preserved across load, not reset to now");
    }

    @Test
    void savingDoesNotMutateAccessTimestamp() throws Exception {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(1, 1);
        data.getOrCreateSubstrateState(pos);
        long before = data.getLastAccessMs(pos);

        Thread.sleep(5);
        data.writeNbt(new NbtCompound());

        assertEquals(before, data.getLastAccessMs(pos),
            "writeNbt must not touch retention metadata");
    }

    @Test
    void missingLegacyTimestampMigratesToLoadTime() {
        ChunkPos pos = new ChunkPos(5, 5);
        NbtCompound chunk = substrateChunk(pos, 0.4, 0.2, 0.01, 0.5, 0.1);

        long before = System.currentTimeMillis();
        ChunkTensionData loaded = ChunkTensionData.fromNbt(list(chunk));
        long after = System.currentTimeMillis();

        long migrated = loaded.getLastAccessMs(pos);
        assertTrue(migrated >= before && migrated <= after,
            "Missing legacy timestamp migrates to load time, not zero");
    }

    @Test
    void expiredTimestampIsPruned() {
        long oldTimestamp = System.currentTimeMillis() - 10_000L;
        ChunkPos pos = new ChunkPos(6, 6);
        NbtCompound chunk = substrateChunk(pos, 0.0, 0.0, 0.0, 0.0, 0.0);
        chunk.putLong("lastAccessMs", oldTimestamp);

        ChunkTensionData loaded = ChunkTensionData.fromNbt(list(chunk));
        assertTrue(loaded.getSubstrateStatesView().containsKey(pos));

        int pruned = loaded.pruneInactive(1_000L);

        assertEquals(1, pruned, "Expired record is eligible for TTL pruning");
        assertTrue(loaded.getSubstrateStatesView().isEmpty());
    }

    @Test
    void ttlMetadataUpdatesDoNotAlterFieldValues() {
        ChunkPos pos = new ChunkPos(7, 7);
        NbtCompound chunk = substrateChunk(pos, 0.42, 0.31, 0.02, 0.55, 0.12);
        chunk.putLong("lastAccessMs", System.currentTimeMillis() - 5_000L);

        ChunkTensionData loaded = ChunkTensionData.fromNbt(list(chunk));
        SubstrateState state = loaded.getSubstrateState(pos);
        assertNotNull(state);

        double a = state.getActivation();
        double m = state.getMemory();
        double t = state.getTransport();
        double d = state.getFieldDepth();
        double b = state.getBaseline();

        // Reading the chunk updates its retention timestamp (normal access semantics).
        long first = loaded.getLastAccessMs(pos);
        SubstrateState again = loaded.getSubstrateState(pos);
        long second = loaded.getLastAccessMs(pos);

        assertTrue(second >= first, "Normal access may refresh the timestamp");
        assertEquals(a, again.getActivation(), 0.0, "A unchanged by TTL metadata");
        assertEquals(m, again.getMemory(), 0.0, "M unchanged by TTL metadata");
        assertEquals(t, again.getTransport(), 0.0, "T unchanged by TTL metadata");
        assertEquals(d, again.getFieldDepth(), 0.0, "D unchanged by TTL metadata");
        assertEquals(b, again.getBaseline(), 0.0, "B unchanged by TTL metadata");
    }

    private static NbtCompound list(NbtCompound chunk) {
        NbtCompound root = new NbtCompound();
        NbtList list = new NbtList();
        list.add(chunk);
        root.put("substrateChunks", list);
        return root;
    }

    private static NbtCompound substrateChunk(ChunkPos pos,
                                               double a, double m, double t, double d, double b) {
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", pos.x);
        chunk.putInt("z", pos.z);
        chunk.putDouble("sActivation", a);
        chunk.putDouble("sMemory", m);
        chunk.putDouble("sTransport", t);
        chunk.putDouble("sFieldDepth", d);
        chunk.putDouble("sBaseline", b);
        return chunk;
    }
}

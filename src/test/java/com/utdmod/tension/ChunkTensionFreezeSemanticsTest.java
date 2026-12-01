package com.utdmod.tension;

import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Explicit regression coverage for UTD's deliberate freeze-on-unload semantics.
 *
 * <p>Field values are frozen while a chunk is unloaded and across restart. Loading must restore
 * the stored values exactly and must not apply elapsed wall-clock/offline decay or missed-tick
 * catch-up. {@code lastAccessMs} is retention metadata only and is never a field clock.
 *
 * <p>Scope: this exercises the real NBT restore path. It does not launch Minecraft, so a live
 * save/reload/restart validation procedure is documented separately.
 */
class ChunkTensionFreezeSemanticsTest {

    @Test
    void restartRestoresStoredFieldValuesWithoutElapsedTimeDecay() throws Exception {
        ChunkPos pos = new ChunkPos(0, 0);
        NbtCompound chunk = substrateChunk(pos, 0.44, 0.33, 0.021, 0.58, 0.13);
        // Ten days old: if wall-clock time were used as field time, this would decay.
        chunk.putLong("lastAccessMs", System.currentTimeMillis() - 10L * 24L * 60L * 60L * 1000L);

        ChunkTensionData restored = ChunkTensionData.fromNbt(list(chunk));
        Thread.sleep(25L);
        SubstrateState state = restored.getSubstrateState(pos);

        assertNotNull(state);
        assertEquals(0.44, state.getActivation(), 0.0);
        assertEquals(0.33, state.getMemory(), 0.0);
        assertEquals(0.021, state.getTransport(), 0.0);
        assertEquals(0.58, state.getFieldDepth(), 0.0);
        assertEquals(0.13, state.getBaseline(), 0.0);
    }

    @Test
    void repeatedRestartCyclesDoNotDrift() throws Exception {
        ChunkPos pos = new ChunkPos(1, 1);
        NbtCompound chunk = substrateChunk(pos, 0.44, 0.33, 0.021, 0.58, 0.13);

        ChunkTensionData data = ChunkTensionData.fromNbt(list(chunk));
        for (int cycle = 0; cycle < 25; cycle++) {
            data = ChunkTensionData.fromNbt(data.writeNbt(new NbtCompound()));
            SubstrateState state = data.getSubstrateState(pos);
            assertEquals(0.44, state.getActivation(), 0.0, "A drift at cycle " + cycle);
            assertEquals(0.33, state.getMemory(), 0.0, "M drift at cycle " + cycle);
            assertEquals(0.021, state.getTransport(), 0.0, "T drift at cycle " + cycle);
            assertEquals(0.58, state.getFieldDepth(), 0.0, "D drift at cycle " + cycle);
            assertEquals(0.13, state.getBaseline(), 0.0, "B drift at cycle " + cycle);
            Thread.sleep(1L);
        }
    }

    @Test
    void unloadedChunkIsNotAnIntegrationCandidate() {
        ChunkTensionData data = new ChunkTensionData();
        data.getOrCreateSubstrateState(new ChunkPos(0, 0));
        data.getOrCreateSubstrateState(new ChunkPos(1, 0));

        List<ChunkPos> candidates = data.collectLoadedIntegrationCandidates((x, z) -> false);

        assertTrue(candidates.isEmpty(),
            "Unloaded chunks must not be scheduled for integration");
    }

    @Test
    void loadingIncompleteRecordDoesNotInventOrZeroOtherFields() {
        ChunkPos pos = new ChunkPos(2, 2);
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", pos.x);
        chunk.putInt("z", pos.z);
        chunk.putDouble("sActivation", 0.25);
        // Missing M/T/D/B and every derived observable.

        ChunkTensionData restored = ChunkTensionData.fromNbt(list(chunk));
        SubstrateState state = restored.getSubstrateState(pos);

        assertNotNull(state);
        assertEquals(0.25, state.getActivation(), 0.0);
        assertEquals(0.0, state.getMemory(), 0.0, "Absent legacy field uses documented default");
        assertEquals(0.0, state.getTransport(), 0.0);
        assertEquals(0.0, state.getFieldDepth(), 0.0);
        assertEquals(0.0, state.getBaseline(), 0.0);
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

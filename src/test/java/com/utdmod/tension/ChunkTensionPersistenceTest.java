package com.utdmod.tension;

import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Focused tests for persistence defects D1, D2, D3, and D4 investigation.
 * Tests use the actual production NBT loading path with real Minecraft NBT classes.
 */
public class ChunkTensionPersistenceTest {

    // -----------------------------------------------------------------------
    // D1 — ChunkState ordinal validation
    // -----------------------------------------------------------------------

    @Test
    void validChunkStateOrdinalRestoresCorrectly() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 1);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        assertEquals(ChunkTensionData.ChunkState.STRAINED, 
            loaded.getChunkState(new ChunkPos(0, 0)),
            "Valid ordinal 1 should restore to STRAINED");
    }

    @Test
    void negativeStateOrdinalFallbackToStable() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", -1);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        assertEquals(ChunkTensionData.ChunkState.STABLE,
            loaded.getChunkState(new ChunkPos(0, 0)),
            "Negative ordinal should fallback to STABLE");
    }

    @Test
    void outOfRangeStateOrdinalFallbackToStable() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 99);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        assertEquals(ChunkTensionData.ChunkState.STABLE,
            loaded.getChunkState(new ChunkPos(0, 0)),
            "Out-of-range ordinal should fallback to STABLE");
    }

    @Test
    void missingStateOrdinalFallbackToStable() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        assertEquals(ChunkTensionData.ChunkState.STABLE,
            loaded.getChunkState(new ChunkPos(0, 0)),
            "Missing state ordinal should default to STABLE");
    }

    // -----------------------------------------------------------------------
    // D2 — Non-finite value validation
    // -----------------------------------------------------------------------

    @Test
    void nanInActivationDefaultsToZero() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("sActivation", Double.NaN);
        chunkNbt.putDouble("sMemory", 0.5);
        chunkNbt.putDouble("sTransport", 0.0);
        chunkNbt.putDouble("sFieldDepth", 1.0);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertEquals(0.0, state.getActivation(), 0.0,
            "NaN in sActivation should default to 0.0");
    }

    @Test
    void positiveInfinityInActivationDefaultsToZero() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("sActivation", Double.POSITIVE_INFINITY);
        chunkNbt.putDouble("sMemory", 0.5);
        chunkNbt.putDouble("sTransport", 0.0);
        chunkNbt.putDouble("sFieldDepth", 1.0);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertEquals(0.0, state.getActivation(), 0.0,
            "Positive infinity in sActivation should default to 0.0");
    }

    @Test
    void negativeInfinityInActivationDefaultsToZero() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("sActivation", Double.NEGATIVE_INFINITY);
        chunkNbt.putDouble("sMemory", 0.5);
        chunkNbt.putDouble("sTransport", 0.0);
        chunkNbt.putDouble("sFieldDepth", 1.0);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertEquals(0.0, state.getActivation(), 0.0,
            "Negative infinity in sActivation should default to 0.0");
    }

    @Test
    void nanInMemoryDefaultsToZero() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("sActivation", 0.5);
        chunkNbt.putDouble("sMemory", Double.NaN);
        chunkNbt.putDouble("sTransport", 0.0);
        chunkNbt.putDouble("sFieldDepth", 1.0);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertEquals(0.0, state.getMemory(), 0.0,
            "NaN in sMemory should default to 0.0");
    }

    @Test
    void nanInDepthDefaultsToZero() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("sActivation", 0.5);
        chunkNbt.putDouble("sMemory", 0.5);
        chunkNbt.putDouble("sTransport", 0.0);
        chunkNbt.putDouble("sFieldDepth", Double.NaN);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertEquals(0.0, state.getFieldDepth(), 0.0,
            "NaN in sFieldDepth should default to 0.0");
    }

    @Test
    void nanInBaselineDefaultsToZero() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("sActivation", 0.5);
        chunkNbt.putDouble("sMemory", 0.5);
        chunkNbt.putDouble("sTransport", 0.0);
        chunkNbt.putDouble("sFieldDepth", 1.0);
        chunkNbt.putDouble("sBaseline", Double.NaN);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertEquals(0.0, state.getBaseline(), 0.0,
            "NaN in sBaseline should default to 0.0");
    }

    @Test
    void nanInMiningRateIsIgnored() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("miningRate", Double.NaN);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        assertEquals(0.0, loaded.getRecentMiningRate(new ChunkPos(0, 0)), 0.0,
            "NaN in miningRate should be ignored");
    }

    @Test
    void nanInContaminationPeakIsIgnored() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("cPeak", Double.NaN);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        assertEquals(0.0, loaded.getContaminationPeak(new ChunkPos(0, 0)), 0.0,
            "NaN in cPeak should be ignored");
    }

    // -----------------------------------------------------------------------
    // Round-trip test
    // -----------------------------------------------------------------------

    @Test
    void validFiniteValuesRoundTripUnchanged() {
        ChunkTensionData original = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        
        SubstrateState state = original.getOrCreateSubstrateState(pos);
        original.setRecentMiningRate(pos, 0.5);
        original.setStormActive(pos, true);
        
        NbtCompound nbt = original.writeNbt(new NbtCompound());
        
        assertTrue(nbt.contains("substrateChunks"), "NBT should contain substrateChunks list");
        NbtList chunkList = nbt.getList("substrateChunks", 10);
        assertEquals(1, chunkList.size(), "Should have one chunk entry");
        
        NbtCompound chunkNbt = chunkList.getCompound(0);
        assertTrue(chunkNbt.contains("x"), "Chunk should have x coordinate");
        assertTrue(chunkNbt.contains("z"), "Chunk should have z coordinate");
        assertTrue(chunkNbt.contains("state"), "Chunk should have state ordinal");
        assertTrue(chunkNbt.contains("sActivation"), "Chunk should have activation");
        assertTrue(chunkNbt.contains("sMemory"), "Chunk should have memory");
        assertTrue(chunkNbt.contains("sTransport"), "Chunk should have transport");
        assertTrue(chunkNbt.contains("sFieldDepth"), "Chunk should have field depth");
        assertTrue(chunkNbt.contains("sBaseline"), "Chunk should have baseline");
        assertTrue(chunkNbt.contains("miningRate"), "Chunk should have mining rate");
        assertTrue(chunkNbt.contains("stormActive"), "Chunk should have storm active flag");
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState loadedState = loaded.getSubstrateState(pos);
        assertNotNull(loadedState, "Chunk should be restored");
        
        assertEquals(state.getActivation(), loadedState.getActivation(), 1e-9, "Activation should round-trip");
        assertEquals(state.getMemory(), loadedState.getMemory(), 1e-9, "Memory should round-trip");
        assertEquals(state.getTransport(), loadedState.getTransport(), 1e-9, "Transport should round-trip");
        assertEquals(state.getFieldDepth(), loadedState.getFieldDepth(), 1e-9, "Depth should round-trip");
        assertEquals(state.getBaseline(), loadedState.getBaseline(), 1e-9, "Baseline should round-trip");
        
        assertEquals(0.5, loaded.getRecentMiningRate(pos), 1e-9, "Mining rate should round-trip");
        assertTrue(loaded.isStormActive(pos), "Storm active should round-trip");
    }

    // -----------------------------------------------------------------------
    // Malformed entry recovery
    // -----------------------------------------------------------------------

    @Test
    void malformedEntryDoesNotPreventValidEntries() {
        ChunkTensionData data = new ChunkTensionData();
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunk1 = new NbtCompound();
        chunk1.putInt("x", 0);
        chunk1.putInt("z", 0);
        chunk1.putInt("state", 0);
        chunk1.putDouble("sActivation", 0.5);
        chunk1.putDouble("sMemory", 0.5);
        chunk1.putDouble("sTransport", 0.0);
        chunk1.putDouble("sFieldDepth", 1.0);
        chunkList.add(chunk1);
        
        NbtCompound chunk2 = new NbtCompound();
        chunk2.putInt("x", 1);
        chunk2.putInt("z", 0);
        chunk2.putInt("state", 99);
        chunk2.putDouble("sActivation", 0.5);
        chunk2.putDouble("sMemory", 0.5);
        chunk2.putDouble("sTransport", 0.0);
        chunk2.putDouble("sFieldDepth", 1.0);
        chunkList.add(chunk2);
        
        NbtCompound chunk3 = new NbtCompound();
        chunk3.putInt("x", 2);
        chunk3.putInt("z", 0);
        chunk3.putInt("state", 0);
        chunk3.putDouble("sActivation", 0.5);
        chunk3.putDouble("sMemory", 0.5);
        chunk3.putDouble("sTransport", 0.0);
        chunk3.putDouble("sFieldDepth", 1.0);
        chunkList.add(chunk3);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state1 = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertNotNull(state1, "Valid chunk 1 should load");
        assertEquals(0.5, state1.getActivation(), 1e-9, "Chunk 1 activation should be correct");
        
        assertEquals(ChunkTensionData.ChunkState.STABLE, loaded.getChunkState(new ChunkPos(1, 0)),
            "Malformed chunk 2 should fallback to STABLE");
        
        SubstrateState state3 = loaded.getSubstrateState(new ChunkPos(2, 0));
        assertNotNull(state3, "Valid chunk 3 should load");
        assertEquals(0.5, state3.getActivation(), 1e-9, "Chunk 3 activation should be correct");
    }

    // -----------------------------------------------------------------------
    // D3 — lastAccessMs behavior
    // -----------------------------------------------------------------------

    @Test
    void restoredChunksHaveAccessTimestamp() {
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("sActivation", 0.5);
        chunkNbt.putDouble("sMemory", 0.5);
        chunkNbt.putDouble("sTransport", 0.0);
        chunkNbt.putDouble("sFieldDepth", 1.0);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertNotNull(state, "Restored chunk should be accessible");
        
        int removed = loaded.pruneInactive(1L);
        
        assertEquals(0, removed, "Recently restored chunk should not be pruned with 1ms timeout");
        
        SubstrateState stateAfter = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertNotNull(stateAfter, "Chunk should still be accessible after prune");
    }

    @Test
    void recentlyAccessedChunksAreRetained() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        
        SubstrateState state = data.getOrCreateSubstrateState(pos);
        state = data.getSubstrateState(pos);
        
        try {
            Thread.sleep(10);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        
        int removed = data.pruneInactive(1000L);
        
        assertEquals(0, removed, "Recently accessed chunk should be retained");
        
        SubstrateState stateAfter = data.getSubstrateState(pos);
        assertNotNull(stateAfter, "Chunk should still be accessible");
    }

    @Test
    void inactiveChunksBecomeEligibleForPruning() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        
        SubstrateState state = data.getOrCreateSubstrateState(pos);
        
        try {
            Thread.sleep(1100);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        
        int removed = data.pruneInactive(1000L);
        
        assertEquals(1, removed, "Inactive chunk should be pruned");
        
        SubstrateState stateAfter = data.getSubstrateState(pos);
        assertNull(stateAfter, "Pruned chunk should no longer be accessible");
    }

    // -----------------------------------------------------------------------
    // D4 Investigation
    // -----------------------------------------------------------------------

    @Test
    void chunkStateOnlyEntryFromLegacyNbt() {
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 2);
        chunkNbt.putDouble("miningRate", 0.5);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        assertEquals(ChunkTensionData.ChunkState.FRACTURED, loaded.getChunkState(new ChunkPos(0, 0)),
            "Legacy chunkState should be loaded");
        assertEquals(0.5, loaded.getRecentMiningRate(new ChunkPos(0, 0)), 1e-9,
            "Legacy miningRate should be loaded");
        
        assertNull(loaded.getSubstrateState(new ChunkPos(0, 0)),
            "Substrate state should not be created from legacy format");
        
        NbtCompound written = loaded.writeNbt(new NbtCompound());
        NbtList writtenList = written.getList("substrateChunks", 10);

        assertEquals(1, writtenList.size(),
            "chunkStates-only legacy entry must survive writeNbt (P0 legacy-record fix)");

        NbtCompound writtenChunk = writtenList.getCompound(0);
        assertEquals(2, writtenChunk.getInt("state"),
            "Legacy chunk state must survive the save cycle");
        assertEquals(0.5, writtenChunk.getDouble("miningRate"), 1e-9,
            "Legacy mining rate must survive the save cycle");
        assertFalse(writtenChunk.contains("sActivation"),
            "Legacy chunk-only record must not fabricate substrate values");
    }

    @Test
    void substrateStateWithoutChunkState() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        
        SubstrateState state = data.getOrCreateSubstrateState(pos);
        
        data.updateChunkClassification(pos, 0.0, null);
        
        assertNotNull(data.getSubstrateState(pos),
            "Substrate state should persist after tension <= 0");
        
        assertEquals(ChunkTensionData.ChunkState.STABLE, data.getChunkState(pos),
            "Chunk state should be STABLE after tension <= 0");
        
        NbtCompound written = data.writeNbt(new NbtCompound());
        NbtList writtenList = written.getList("substrateChunks", 10);
        
        assertEquals(1, writtenList.size(),
            "Substrate state without explicit chunk state should still be saved");
        
        NbtCompound chunkNbt = writtenList.getCompound(0);
        assertEquals(0, chunkNbt.getInt("state"),
            "Saved state should be STABLE (ordinal 0)");
    }

    // -----------------------------------------------------------------------
    // D6 Investigation — Missing numeric keys
    // -----------------------------------------------------------------------

    @Test
    void missingMemoryDefaultsToZero() {
        // Test that missing sMemory defaults to 0.0
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("sActivation", 0.5);
        // sMemory missing
        chunkNbt.putDouble("sTransport", 0.01);
        chunkNbt.putDouble("sFieldDepth", 1.0);
        chunkNbt.putDouble("sBaseline", 0.4);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertNotNull(state, "Chunk should be loaded");
        assertEquals(0.5, state.getActivation(), 1e-9, "Activation should be preserved");
        assertEquals(0.0, state.getMemory(), 1e-9, "Missing sMemory should default to 0.0");
        assertEquals(0.01, state.getTransport(), 1e-9, "Transport should be preserved");
        assertEquals(1.0, state.getFieldDepth(), 1e-9, "Depth should be preserved");
        assertEquals(0.4, state.getBaseline(), 1e-9, "Baseline should be preserved");
    }

    @Test
    void missingTransportDefaultsToZero() {
        // Test that missing sTransport defaults to 0.0
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("sActivation", 0.5);
        chunkNbt.putDouble("sMemory", 0.5);
        // sTransport missing
        chunkNbt.putDouble("sFieldDepth", 1.0);
        chunkNbt.putDouble("sBaseline", 0.4);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertNotNull(state, "Chunk should be loaded");
        assertEquals(0.5, state.getActivation(), 1e-9, "Activation should be preserved");
        assertEquals(0.5, state.getMemory(), 1e-9, "Memory should be preserved");
        assertEquals(0.0, state.getTransport(), 1e-9, "Missing sTransport should default to 0.0");
        assertEquals(1.0, state.getFieldDepth(), 1e-9, "Depth should be preserved");
        assertEquals(0.4, state.getBaseline(), 1e-9, "Baseline should be preserved");
    }

    @Test
    void missingFieldDepthDefaultsToZero() {
        // Test that missing sFieldDepth defaults to 0.0
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", 0);
        chunkNbt.putInt("z", 0);
        chunkNbt.putInt("state", 0);
        chunkNbt.putDouble("sActivation", 0.5);
        chunkNbt.putDouble("sMemory", 0.5);
        chunkNbt.putDouble("sTransport", 0.01);
        // sFieldDepth missing
        chunkNbt.putDouble("sBaseline", 0.4);
        chunkList.add(chunkNbt);
        
        nbt.put("substrateChunks", chunkList);
        
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        
        SubstrateState state = loaded.getSubstrateState(new ChunkPos(0, 0));
        assertNotNull(state, "Chunk should be loaded");
        assertEquals(0.5, state.getActivation(), 1e-9, "Activation should be preserved");
        assertEquals(0.5, state.getMemory(), 1e-9, "Memory should be preserved");
        assertEquals(0.01, state.getTransport(), 1e-9, "Transport should be preserved");
        assertEquals(0.0, state.getFieldDepth(), 1e-9, "Missing sFieldDepth should default to 0.0");
        assertEquals(0.4, state.getBaseline(), 1e-9, "Baseline should be preserved");
    }

    @Test
    void currentFormatWritesAllSubstrateFields() {
        // Verify that the current writeNbt() always writes all 5 substrate fields
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        
        SubstrateState state = data.getOrCreateSubstrateState(pos);
        
        NbtCompound nbt = data.writeNbt(new NbtCompound());
        NbtList chunkList = nbt.getList("substrateChunks", 10);
        
        assertEquals(1, chunkList.size(), "Should have one chunk entry");
        
        NbtCompound chunkNbt = chunkList.getCompound(0);
        
        // Verify all 5 substrate fields are present
        assertTrue(chunkNbt.contains("sActivation"), "sActivation should be written");
        assertTrue(chunkNbt.contains("sMemory"), "sMemory should be written");
        assertTrue(chunkNbt.contains("sTransport"), "sTransport should be written");
        assertTrue(chunkNbt.contains("sFieldDepth"), "sFieldDepth should be written");
        assertTrue(chunkNbt.contains("sBaseline"), "sBaseline should be written");
    }

    @Test
    void normalRuntimeCreatesBothMaps() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        
        SubstrateState state = data.getOrCreateSubstrateState(pos);
        
        data.updateChunkClassification(pos, 1.0, null);
        
        assertNotNull(data.getSubstrateState(pos),
            "Substrate state should exist");
        assertNotNull(data.getChunkState(pos),
            "Chunk state should exist");
        
        NbtCompound written = data.writeNbt(new NbtCompound());
        ChunkTensionData loaded = ChunkTensionData.fromNbt(written);
        
        assertNotNull(loaded.getSubstrateState(pos),
            "Substrate state should round-trip");
        assertNotNull(loaded.getChunkState(pos),
            "Chunk state should round-trip");
    }
}

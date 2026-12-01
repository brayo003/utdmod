package com.utdmod.tension;

import com.utdmod.config.UTDConfig;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for modal state persistence (NBT save/reload).
 */
public class ModalPersistenceTest {

    private boolean originalModalEnabled;

    @BeforeEach
    public void setUp() {
        originalModalEnabled = UTDConfig.modalEnabled;
        UTDConfig.modalEnabled = true;
    }

    @AfterEach
    public void tearDown() {
        UTDConfig.modalEnabled = originalModalEnabled;
    }

    @Test
    public void F1_nbtRoundTripForModalState() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);

        // Create substrate state (required for writeNbt to process this chunk)
        SubstrateState substrate = data.getOrCreateSubstrateState(pos);

        // Create modal state with nonzero values
        ModalState modal = data.getOrCreateModalState(pos);
        modal.setIntensity(AspectType.EXTRACTIVE, 0.4);
        modal.setIntensity(AspectType.COMBATIVE, 0.7);

        // Write to NBT
        NbtCompound nbt = new NbtCompound();
        data.writeNbt(nbt);

        // Read back
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        ModalState restored = loaded.getModalState(pos);

        assertNotNull(restored, "Modal state restored");
        assertEquals(0.4, restored.getIntensity(AspectType.EXTRACTIVE), 1e-12, "EXTRACTIVE restored");
        assertEquals(0.7, restored.getIntensity(AspectType.COMBATIVE), 1e-12, "COMBATIVE restored");
    }

    @Test
    public void F2_oldWorldLoadsWithoutModalData() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);

        // Create NBT without modal sub-tag (old world format)
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", pos.x);
        chunkNbt.putInt("z", pos.z);
        chunkNbt.putInt("state", 0);  // STABLE
        chunkNbt.putDouble("sActivation", 0.1);
        chunkNbt.putDouble("sMemory", 0.2);
        chunkNbt.putDouble("sTransport", 0.0);
        chunkNbt.putDouble("sFieldDepth", 0.0);
        chunkNbt.putDouble("sBaseline", 0.0);
        chunkNbt.putDouble("sExternalInput", 0.0);
        chunkNbt.putDouble("sReadiness", 1.0);
        chunkNbt.putDouble("sRadius", 0.0);
        chunkNbt.putDouble("sCapacity", 1.0);
        chunkNbt.putDouble("sPeakActivation", 0.1);
        chunkNbt.putDouble("sConvergence", 1.0);
        chunkNbt.putDouble("sResistance", 0.0);
        // No "modal" sub-tag
        chunkList.add(chunkNbt);
        nbt.put("substrateChunks", chunkList);

        // Load
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);

        // Substrate should load correctly
        SubstrateState substrate = loaded.getSubstrateState(pos);
        assertNotNull(substrate, "Substrate state loaded");
        assertEquals(0.1, substrate.getActivation(), 1e-12, "Activation preserved");

        // Modal should be neutral (all zeros)
        ModalState modal = loaded.getOrCreateModalState(pos);
        assertNotNull(modal, "Modal state created");
        assertEquals(0.0, modal.getIntensity(AspectType.EXTRACTIVE), 1e-12, "EXTRACTIVE zero");
        assertEquals(0.0, modal.getIntensity(AspectType.COMBATIVE), 1e-12, "COMBATIVE zero");
    }

    @Test
    public void F3_modalStateSurvivesSaveWhenDisabled() {
        // modalEnabled gates modal simulation/input. It must not destroy state that was already
        // recorded before the flag changed.
        UTDConfig.modalEnabled = true;

        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);

        SubstrateState substrate = data.getOrCreateSubstrateState(pos);

        ModalState modal = data.getOrCreateModalState(pos);
        modal.setIntensity(AspectType.EXTRACTIVE, 0.5);

        // Disable modal before the save. The recorded state must still be written.
        UTDConfig.modalEnabled = false;
        NbtCompound nbt = new NbtCompound();
        data.writeNbt(nbt);

        NbtCompound chunk = nbt.getList("substrateChunks", 10).getCompound(0);
        assertTrue(chunk.contains("modal"), "Modal tag must survive save while disabled");

        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);

        SubstrateState restoredSubstrate = loaded.getSubstrateState(pos);
        assertNotNull(restoredSubstrate, "Substrate state intact");

        ModalState restored = loaded.getModalState(pos);
        assertNotNull(restored, "Modal state must be restored while disabled");
        assertEquals(0.5, restored.getIntensity(AspectType.EXTRACTIVE), 1e-12,
            "Recorded modal intensity must round-trip");
    }

    @Test
    public void F4_pruningClearsModalState() {
        // Verifies that pruneInactive() removes modal state for the pruned chunk.
        //
        // pruneInactive(timeoutMs) removes a chunk when:
        //   age = now - lastAccessMs  >  effectiveTimeout
        // where effectiveTimeout = max(timeoutMs, tension-based extension).
        //
        // A chunk with T(x) = 0 (zero substrate state) and no contamination has no TTL extension,
        // so effectiveTimeout == timeoutMs.
        //
        // We use NBT round-trip to create a stale chunk: fromNbt() migrates a missing legacy
        // timestamp to the load time. We then immediately call pruneInactive(1) — if more than
        // 1ms has elapsed since load (it always has), the chunk is pruned.
        //
        // The chunk has zero substrate state so T(x) = 0 — no TTL extension fires.

        UTDConfig.modalEnabled = true;

        // Build a minimal NBT with one chunk (zero substrate state, no contamination)
        ChunkPos pos = new ChunkPos(42, 42);
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        NbtCompound chunkNbt = new NbtCompound();
        chunkNbt.putInt("x", pos.x);
        chunkNbt.putInt("z", pos.z);
        chunkNbt.putInt("state", 0);           // STABLE
        chunkNbt.putDouble("sActivation", 0.0); // T(x) = 0, no TTL extension
        chunkNbt.putDouble("sMemory", 0.0);
        chunkNbt.putDouble("sTransport", 0.0);
        chunkNbt.putDouble("sFieldDepth", 0.0);
        chunkNbt.putDouble("sBaseline", 0.0);
        chunkNbt.putDouble("sExternalInput", 0.0);
        chunkNbt.putDouble("sReadiness", 1.0);
        chunkNbt.putDouble("sRadius", 0.0);
        chunkNbt.putDouble("sCapacity", 1.0);
        chunkNbt.putDouble("sPeakActivation", 0.0);
        chunkNbt.putDouble("sConvergence", 1.0);
        chunkNbt.putDouble("sResistance", 0.0);
        // Add modal sub-tag
        NbtCompound modalNbt = new NbtCompound();
        modalNbt.putByte("version", (byte) 1);
        modalNbt.putDouble("extractive", 0.6);
        modalNbt.putDouble("combative", 0.3);
        chunkNbt.put("modal", modalNbt);
        chunkList.add(chunkNbt);
        nbt.put("substrateChunks", chunkList);

        // Load — touch() records lastAccessMs = now
        ChunkTensionData data = ChunkTensionData.fromNbt(nbt);

        // Verify modal loaded
        ModalState before = data.getOrCreateModalState(pos);
        assertNotNull(before, "Modal state present after load");
        assertEquals(0.6, before.getIntensity(AspectType.EXTRACTIVE), 1e-12, "EXTRACTIVE loaded");

        // Wait at least 2ms to ensure age > 1
        try { Thread.sleep(2); } catch (InterruptedException ignored) {}

        // Prune with 1ms timeout. T(x)=0 so no TTL extension fires.
        int pruned = data.pruneInactive(1);

        assertTrue(pruned > 0, "At least one chunk was pruned (got " + pruned + ")");
        assertNull(data.getModalState(pos), "Modal state removed after prune");
    }

    @Test
    public void MC1_inputAccumSurvivesRoundTrip() {
        // Setup: ModalState with inputAccum for EXTRACTIVE = 0.08 (added but not yet integrated)
        ModalState original = new ModalState();
        original.setInputAccum(AspectType.EXTRACTIVE, 0.08);
        
        // Serialize to NbtCompound and deserialize back
        NbtCompound nbt = original.toNbt();
        ModalState restored = ModalState.fromNbt(nbt);
        
        // Assert: the restored ModalState has inputAccum for EXTRACTIVE == 0.08 (not lost)
        assertEquals(0.08, restored.getInputAccum(AspectType.EXTRACTIVE), 1e-12, "inputAccum preserved");
    }

    @Test
    public void MC2_integratedStatePreserved() {
        // Integrate first (inputAccum consumed, intensity > 0). Serialize. Deserialize.
        ModalState original = new ModalState();
        original.setInputAccum(AspectType.EXTRACTIVE, 0.5);
        original.setIntensity(AspectType.EXTRACTIVE, 0.0);
        
        ModalParams params = new ModalParams();
        original.integrateStep(params);
        
        // After integration, inputAccum should be 0, intensity should be > 0
        assertEquals(0.0, original.getInputAccum(AspectType.EXTRACTIVE), 1e-12, "inputAccum consumed");
        assertTrue(original.getIntensity(AspectType.EXTRACTIVE) > 0.0, "intensity increased");
        
        // Serialize and deserialize
        NbtCompound nbt = original.toNbt();
        ModalState restored = ModalState.fromNbt(nbt);
        
        // Assert: intensity restored correctly. inputAccum == 0.0 after integration
        assertEquals(original.getIntensity(AspectType.EXTRACTIVE), restored.getIntensity(AspectType.EXTRACTIVE), 1e-12, "intensity preserved");
        assertEquals(0.0, restored.getInputAccum(AspectType.EXTRACTIVE), 1e-12, "inputAccum remains 0");
    }

    @Test
    public void MC3_missingAccumKey_defaultsToZero() {
        // Deserialize an old NbtCompound that has no "modalInputAccum" key
        NbtCompound nbt = new NbtCompound();
        nbt.putByte("version", (byte) 1);
        nbt.putDouble("extractive", 0.5);
        nbt.putDouble("combative", 0.3);
        // No "modalInputAccum" key
        
        // Assert: no exception. inputAccum defaults to 0.0 for all aspects
        ModalState restored = ModalState.fromNbt(nbt);
        assertEquals(0.5, restored.getIntensity(AspectType.EXTRACTIVE), 1e-12, "intensity loaded");
        assertEquals(0.0, restored.getInputAccum(AspectType.EXTRACTIVE), 1e-12, "inputAccum defaults to 0");
        assertEquals(0.0, restored.getInputAccum(AspectType.COMBATIVE), 1e-12, "COMBATIVE inputAccum defaults to 0");
    }
}

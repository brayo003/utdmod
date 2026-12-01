package com.utdmod.tension;

import com.utdmod.config.UTDConfig;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 7 persistence remediation: legacy-record preservation, contract-version handling and
 * modal durability. Uses the real production NBT load/save path.
 */
class ChunkTensionSerializationRemediationTest {

    private boolean previousModal;

    @BeforeEach
    void setUp() {
        previousModal = UTDConfig.modalEnabled;
    }

    @AfterEach
    void tearDown() {
        UTDConfig.modalEnabled = previousModal;
    }

    // ------------------------------------------------------------------
    // Legacy chunk-only records
    // ------------------------------------------------------------------

    @Test
    void legacyChunkOnlyRecordSurvivesLoadSaveReload() {
        ChunkPos pos = new ChunkPos(2, -3);
        NbtCompound chunk = chunk(pos);
        chunk.putInt("state", ChunkTensionData.ChunkState.FRACTURED.ordinal());
        chunk.putDouble("miningRate", 0.5);
        chunk.putDouble("cPeak", 0.7);
        chunk.putByte("cLv", (byte) 2);
        chunk.putBoolean("stormActive", true);
        // No fieldContractVersion, no sActivation: a legacy chunk-only record.

        ChunkTensionData loaded = ChunkTensionData.fromNbt(list(chunk));
        assertChunkOnlyValues(loaded, pos);
        assertNull(loaded.getSubstrateState(pos), "Absent substrate must not be fabricated");

        ChunkTensionData reloaded = ChunkTensionData.fromNbt(loaded.writeNbt(new NbtCompound()));
        assertChunkOnlyValues(reloaded, pos);
        assertNull(reloaded.getSubstrateState(pos), "Still no fabricated substrate");
    }

    @Test
    void mixedLegacyAndCurrentRecordsSurviveRepeatedCycles() {
        ChunkPos legacyPos = new ChunkPos(0, 0);
        ChunkPos currentPos = new ChunkPos(1, 0);

        NbtCompound legacy = chunk(legacyPos);
        legacy.putInt("state", 1);
        legacy.putDouble("miningRate", 0.25);

        NbtCompound current = chunk(currentPos);
        current.putInt("fieldContractVersion", ChunkTensionData.FIELD_CONTRACT_VERSION);
        current.putInt("state", 2);
        current.putDouble("sActivation", 0.4);
        current.putDouble("sMemory", 0.2);
        current.putDouble("sTransport", 0.01);
        current.putDouble("sFieldDepth", 0.6);
        current.putDouble("sBaseline", 0.1);

        ChunkTensionData data = ChunkTensionData.fromNbt(list(legacy, current));
        for (int cycle = 0; cycle < 3; cycle++) {
            data = ChunkTensionData.fromNbt(data.writeNbt(new NbtCompound()));

            assertEquals(ChunkTensionData.ChunkState.STRAINED, data.getChunkState(legacyPos));
            assertEquals(0.25, data.getRecentMiningRate(legacyPos), 1e-12);
            assertNull(data.getSubstrateState(legacyPos));

            assertNotNull(data.getSubstrateState(currentPos), "Current record survives cycle " + cycle);
            assertEquals(0.4, data.getSubstrateState(currentPos).getActivation(), 1e-12);
            assertEquals(0.2, data.getSubstrateState(currentPos).getMemory(), 1e-12);
            assertEquals(0.6, data.getSubstrateState(currentPos).getFieldDepth(), 1e-12);
        }
    }

    @Test
    void malformedLegacyRecordIsQuarantinedNotDiscarded() {
        NbtCompound malformed = new NbtCompound();
        malformed.putInt("z", 0);
        malformed.putInt("state", 1);
        // Missing x.

        ChunkPos validPos = new ChunkPos(4, 4);
        NbtCompound valid = chunk(validPos);
        valid.putInt("state", 2);

        ChunkTensionData loaded = ChunkTensionData.fromNbt(list(malformed, valid));
        assertEquals(1, loaded.getQuarantinedChunkCount());
        assertEquals(ChunkTensionData.ChunkState.FRACTURED, loaded.getChunkState(validPos),
            "Valid records still load");

        NbtCompound written = loaded.writeNbt(new NbtCompound());
        NbtList writtenList = written.getList("substrateChunks", 10);
        assertEquals(2, writtenList.size(), "Quarantined record must be re-emitted");

        ChunkTensionData reloaded = ChunkTensionData.fromNbt(written);
        assertEquals(1, reloaded.getQuarantinedChunkCount(),
            "Quarantine survives a save/load cycle");
        assertEquals(ChunkTensionData.ChunkState.FRACTURED, reloaded.getChunkState(validPos));
    }

    // ------------------------------------------------------------------
    // Contract versions
    // ------------------------------------------------------------------

    @Test
    void currentVersionRoundTrips() {
        ChunkPos pos = new ChunkPos(0, 0);
        NbtCompound chunk = substrateChunk(pos, 0.3, 0.2, 0.01, 0.5, 0.1);
        chunk.putInt("fieldContractVersion", ChunkTensionData.FIELD_CONTRACT_VERSION);

        ChunkTensionData data = ChunkTensionData.fromNbt(list(chunk));
        assertSubstrate(data, pos, 0.3, 0.2, 0.01, 0.5, 0.1);

        NbtCompound written = data.writeNbt(new NbtCompound());
        assertEquals(ChunkTensionData.FIELD_CONTRACT_VERSION,
            written.getList("substrateChunks", 10).getCompound(0).getInt("fieldContractVersion"));
    }

    @Test
    void missingVersionIsTreatedAsLegacyV1AndMigratedToCurrent() {
        ChunkPos pos = new ChunkPos(0, 0);
        NbtCompound chunk = substrateChunk(pos, 0.3, 0.2, 0.01, 0.5, 0.1);
        // No fieldContractVersion.

        ChunkTensionData data = ChunkTensionData.fromNbt(list(chunk));
        assertSubstrate(data, pos, 0.3, 0.2, 0.01, 0.5, 0.1);

        NbtCompound written = data.writeNbt(new NbtCompound());
        NbtCompound out = written.getList("substrateChunks", 10).getCompound(0);
        assertEquals(ChunkTensionData.FIELD_CONTRACT_VERSION, out.getInt("fieldContractVersion"),
            "Legacy v1 is migrated to the current writer contract");
    }

    @Test
    void explicitV1IsSupported() {
        ChunkPos pos = new ChunkPos(0, 0);
        NbtCompound chunk = substrateChunk(pos, 0.3, 0.2, 0.01, 0.5, 0.1);
        chunk.putInt("fieldContractVersion", 1);

        ChunkTensionData data = ChunkTensionData.fromNbt(list(chunk));
        assertSubstrate(data, pos, 0.3, 0.2, 0.01, 0.5, 0.1);
    }

    @Test
    void unsupportedOlderVersionIsQuarantined() {
        ChunkPos pos = new ChunkPos(0, 0);
        NbtCompound chunk = substrateChunk(pos, 0.3, 0.2, 0.01, 0.5, 0.1);
        chunk.putInt("fieldContractVersion", 0);

        ChunkTensionData data = ChunkTensionData.fromNbt(list(chunk));
        assertEquals(1, data.getQuarantinedChunkCount());
        assertNull(data.getSubstrateState(pos), "Unsupported schema must not be interpreted");

        NbtCompound written = data.writeNbt(new NbtCompound());
        NbtCompound raw = findVersion(written.getList("substrateChunks", 10), 0);
        assertNotNull(raw, "Raw unsupported record preserved");
        assertEquals(0.3, raw.getDouble("sActivation"), 1e-12);
    }

    @Test
    void unsupportedFutureVersionIsQuarantinedAndNotOverwritten() {
        ChunkPos pos = new ChunkPos(0, 0);
        NbtCompound chunk = substrateChunk(pos, 9.9, 0.2, 0.01, 0.5, 0.1);
        chunk.putInt("fieldContractVersion", 99);

        ChunkTensionData data = ChunkTensionData.fromNbt(list(chunk));
        assertEquals(1, data.getQuarantinedChunkCount());
        assertNull(data.getSubstrateState(pos));

        NbtCompound written = data.writeNbt(new NbtCompound());
        NbtCompound raw = findVersion(written.getList("substrateChunks", 10), 99);
        assertNotNull(raw, "Raw unsupported future record preserved");
        assertEquals(9.9, raw.getDouble("sActivation"), 1e-12);

        ChunkTensionData reloaded = ChunkTensionData.fromNbt(written);
        assertEquals(1, reloaded.getQuarantinedChunkCount(), "Quarantine is stable across cycles");
        assertNull(reloaded.getSubstrateState(pos));
    }

    @Test
    void malformedVersionTypeIsQuarantined() {
        ChunkPos pos = new ChunkPos(0, 0);
        NbtCompound chunk = substrateChunk(pos, 0.3, 0.2, 0.01, 0.5, 0.1);
        chunk.putString("fieldContractVersion", "two");

        ChunkTensionData data = ChunkTensionData.fromNbt(list(chunk));
        assertEquals(1, data.getQuarantinedChunkCount());
        assertNull(data.getSubstrateState(pos));

        NbtCompound written = data.writeNbt(new NbtCompound());
        assertTrue(hasStringVersion(written.getList("substrateChunks", 10)));
    }

    @Test
    void v1MissingNewerFieldsUsesDocumentedDefaults() {
        ChunkPos pos = new ChunkPos(0, 0);
        NbtCompound chunk = chunk(pos);
        chunk.putInt("fieldContractVersion", 1);
        chunk.putDouble("sActivation", 0.2);
        chunk.putDouble("sMemory", 0.1);
        chunk.putDouble("sTransport", 0.0);
        chunk.putDouble("sFieldDepth", 0.4);
        // sBaseline, sResistance and extended observables absent.

        ChunkTensionData data = ChunkTensionData.fromNbt(list(chunk));
        SubstrateState state = data.getSubstrateState(pos);
        assertNotNull(state);
        assertEquals(0.0, state.getBaseline(), 1e-12);
        assertEquals(0.5, state.getStructuralResistance(), 1e-12,
            "Missing resistance keeps the neutral field-contract default");
    }

    // ------------------------------------------------------------------
    // Modal durability across config changes
    // ------------------------------------------------------------------

    @Test
    void modalStateSurvivesSaveWhileDisabledAndConfigChange() {
        ChunkPos pos = new ChunkPos(0, 0);
        ChunkTensionData data = new ChunkTensionData();
        data.getOrCreateSubstrateState(pos);
        ModalState modal = data.getOrCreateModalState(pos);
        modal.setIntensity(AspectType.EXTRACTIVE, 0.6);
        modal.setExposure(AspectType.COMBATIVE, 0.25);

        UTDConfig.modalEnabled = false;
        ChunkTensionData loaded = ChunkTensionData.fromNbt(data.writeNbt(new NbtCompound()));

        // Simulate a config change after load, then save again.
        UTDConfig.modalEnabled = true;
        ChunkTensionData reloaded = ChunkTensionData.fromNbt(loaded.writeNbt(new NbtCompound()));

        ModalState restored = reloaded.getModalState(pos);
        assertNotNull(restored, "Modal state must survive disabled save + config change");
        assertEquals(0.6, restored.getIntensity(AspectType.EXTRACTIVE), 1e-12);
        assertEquals(0.25, restored.getExposure(AspectType.COMBATIVE), 1e-12);
    }

    @Test
    void modalStateOnChunkOnlyRecordIsPreserved() {
        ChunkPos pos = new ChunkPos(8, 8);
        NbtCompound chunk = chunk(pos);
        chunk.putInt("state", 1);
        NbtCompound modalNbt = new NbtCompound();
        modalNbt.putByte("version", (byte) 2);
        modalNbt.putDouble("extractive", 0.35);
        chunk.put("modal", modalNbt);

        ChunkTensionData data = ChunkTensionData.fromNbt(list(chunk));
        ModalState modal = data.getModalState(pos);
        assertNotNull(modal, "Modal is loaded even without substrate");
        assertEquals(0.35, modal.getIntensity(AspectType.EXTRACTIVE), 1e-12);
        assertNull(data.getSubstrateState(pos), "Modal does not fabricate substrate");

        ChunkTensionData reloaded = ChunkTensionData.fromNbt(data.writeNbt(new NbtCompound()));
        assertNotNull(reloaded.getModalState(pos));
        assertEquals(0.35, reloaded.getModalState(pos).getIntensity(AspectType.EXTRACTIVE), 1e-12);
    }

    // ------------------------------------------------------------------
    // Helpers
    // ------------------------------------------------------------------

    private static NbtCompound findVersion(NbtList list, int version) {
        for (int i = 0; i < list.size(); i++) {
            NbtCompound candidate = list.getCompound(i);
            if (candidate.contains("fieldContractVersion", NbtElement.INT_TYPE)
                && candidate.getInt("fieldContractVersion") == version) {
                return candidate;
            }
        }
        return null;
    }

    private static boolean hasStringVersion(NbtList list) {
        for (int i = 0; i < list.size(); i++) {
            if (list.getCompound(i).contains("fieldContractVersion", NbtElement.STRING_TYPE)) {
                return true;
            }
        }
        return false;
    }

    private static void assertChunkOnlyValues(ChunkTensionData data, ChunkPos pos) {        assertEquals(ChunkTensionData.ChunkState.FRACTURED, data.getChunkState(pos));
        assertEquals(0.5, data.getRecentMiningRate(pos), 1e-12);
        assertEquals(0.7, data.getContaminationPeak(pos), 1e-12);
        assertEquals(2, data.getContaminationLevel(pos));
        assertTrue(data.isStormActive(pos));
    }

    private static void assertSubstrate(ChunkTensionData data, ChunkPos pos,
                                        double a, double m, double t, double d, double b) {
        SubstrateState state = data.getSubstrateState(pos);
        assertNotNull(state);
        assertEquals(a, state.getActivation(), 1e-12);
        assertEquals(m, state.getMemory(), 1e-12);
        assertEquals(t, state.getTransport(), 1e-12);
        assertEquals(d, state.getFieldDepth(), 1e-12);
        assertEquals(b, state.getBaseline(), 1e-12);
    }

    private static NbtCompound list(NbtCompound... chunks) {
        NbtCompound root = new NbtCompound();
        NbtList list = new NbtList();
        for (NbtCompound chunk : chunks) {
            list.add(chunk);
        }
        root.put("substrateChunks", list);
        return root;
    }

    private static NbtCompound chunk(ChunkPos pos) {
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", pos.x);
        chunk.putInt("z", pos.z);
        return chunk;
    }

    private static NbtCompound substrateChunk(ChunkPos pos,
                                               double a, double m, double t, double d, double b) {
        NbtCompound chunk = chunk(pos);
        chunk.putDouble("sActivation", a);
        chunk.putDouble("sMemory", m);
        chunk.putDouble("sTransport", t);
        chunk.putDouble("sFieldDepth", d);
        chunk.putDouble("sBaseline", b);
        return chunk;
    }
}

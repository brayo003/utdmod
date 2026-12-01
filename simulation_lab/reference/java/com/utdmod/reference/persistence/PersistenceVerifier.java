package com.utdmod.reference.persistence;

import com.utdmod.config.UTDConfig;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.reference.util.SimpleProperties;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.SubstrateState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;

import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Phase 3C persistence verification.
 *
 * <p>Runs the real production {@link ChunkTensionData#writeNbt}/{@link ChunkTensionData#fromNbt},
 * {@link ModalState#toNbt}/{@link ModalState#fromNbt} and
 * {@link SubstrateState#restoreFromPersistence} paths. NBT classes do not require the Minecraft
 * block registry, so this is exact serialization rather than emulation.
 *
 * <p>Scope boundary:
 * <ul>
 *   <li><b>Exact serialization</b> — the checks below.</li>
 *   <li><b>Headless emulation</b> — loaded/unloaded candidate filtering via
 *       {@code collectLoadedIntegrationCandidates}.</li>
 *   <li><b>NOT VERIFIED</b> — integration with Minecraft's
 *       {@code PersistentStateManager.save()} file IO, compression and DataFixer; no world was
 *       saved or loaded.</li>
 * </ul>
 */
public final class PersistenceVerifier {
    private PersistenceVerifier() {}

    public static final class Summary {
        public int cases;
        public long checks;
        public int failures;
        public final List<String> failedChecks = new ArrayList<>();
    }

    public static void main(String[] args) throws Exception {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path out = root.resolve("simulation_lab/reference/reports/phase3/persistence");
        Files.createDirectories(out);

        ContractVerifier.Check contract = ContractVerifier.verify(
            root, ContractVerifier.defaultManifest(root));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            System.err.println("Refusing persistence verification: production source contract changed.");
            System.exit(2);
        }

        Summary summary = run(root, out);
        System.out.printf(Locale.ROOT,
            "PERSISTENCE SUMMARY: cases=%d checks=%d failures=%d%n",
            summary.cases, summary.checks, summary.failures);
        for (String failure : summary.failedChecks) {
            System.out.println("  FAIL " + failure);
        }
        if (summary.failures > 0) {
            System.exit(1);
        }
    }

    public static Summary run(Path root, Path outputDir) throws Exception {
        Summary summary = new Summary();
        StringBuilder csv = new StringBuilder("case,check,expected,actual,pass\n");

        boolean previousModal = UTDConfig.modalEnabled;
        try {
            runFullRoundTrip(root, csv, summary);
            runTransientNotPersisted(root, csv, summary);
            runModalRoundTrip(root, csv, summary);
            summary.cases += 2;

            UTDConfig.modalEnabled = false;
            runInvalidStateOrdinal(csv, summary);
            runMissingActivation(csv, summary);
            runResistanceDefaults(csv, summary);
            runNonFiniteSanitized(csv, summary);
            runLegacyKey(csv, summary);
            runEmptyNbt(csv, summary);
            runModalDisabledPreserved(root, csv, summary);
            runModalV1Migration(csv, summary);
            runLoadedCandidateFilter(csv, summary);
            summary.cases += 10;
        } finally {
            UTDConfig.modalEnabled = previousModal;
        }

        Files.writeString(outputDir.resolve("persistence_results.csv"), csv.toString(),
            StandardCharsets.UTF_8);
        return summary;
    }

    private static void runFullRoundTrip(Path root, StringBuilder csv, Summary summary)
        throws Exception {
        SimpleProperties props = SimpleProperties.load(root.resolve(
            "simulation_lab/reference/fixtures/phase3/persistence/full_roundtrip.properties"));
        ChunkTensionData data = build(props);
        List<ChunkPos> positions = new ArrayList<>(data.getSubstrateStatesView().keySet());
        positions.sort((a, b) -> a.x != b.x ? Integer.compare(a.x, b.x) : Integer.compare(a.z, b.z));

        NbtCompound nbt = data.writeNbt(new NbtCompound());
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);
        String c = props.required("case");

        for (ChunkPos pos : positions) {
            SubstrateState expected = data.getSubstrateState(pos);
            SubstrateState actual = restored.getSubstrateState(pos);
            String p = pos.x + "," + pos.z + ":";
            if (actual == null) {
                fail(summary, csv, c, p + "substrate_present", "present", "missing");
                continue;
            }
            check(summary, csv, c, p + "A", expected.getActivation(), actual.getActivation());
            check(summary, csv, c, p + "M", expected.getMemory(), actual.getMemory());
            check(summary, csv, c, p + "T", expected.getTransport(), actual.getTransport());
            check(summary, csv, c, p + "D", expected.getFieldDepth(), actual.getFieldDepth());
            check(summary, csv, c, p + "B", expected.getBaseline(), actual.getBaseline());
            check(summary, csv, c, p + "external", expected.getExternalInput(), actual.getExternalInput());
            check(summary, csv, c, p + "readiness", expected.getReadiness(), actual.getReadiness());
            check(summary, csv, c, p + "radius", expected.getRadius(), actual.getRadius());
            check(summary, csv, c, p + "capacity", expected.getCapacity(), actual.getCapacity());
            check(summary, csv, c, p + "peakA", expected.getPeakActivation(), actual.getPeakActivation());
            check(summary, csv, c, p + "convergence", expected.getConvergence(), actual.getConvergence());
            check(summary, csv, c, p + "S", expected.getStructuralResistance(), actual.getStructuralResistance());
            check(summary, csv, c, p + "memoryTimer", expected.getMemoryTimerSeconds(), actual.getMemoryTimerSeconds());
            check(summary, csv, c, p + "stabilityTimer", expected.getStabilityTimerSeconds(), actual.getStabilityTimerSeconds());
            check(summary, csv, c, p + "burstEwma", expected.getBurstEwma(), actual.getBurstEwma());
            check(summary, csv, c, p + "activationExposure", expected.getActivationExposure(), actual.getActivationExposure());
            check(summary, csv, c, p + "flowExposure", expected.getFlowExposure(), actual.getFlowExposure());

            equal(summary, csv, c, p + "chunkState",
                data.getChunkState(pos).name(), restored.getChunkState(pos).name());
            check(summary, csv, c, p + "miningRate",
                data.getRecentMiningRate(pos), restored.getRecentMiningRate(pos));
            check(summary, csv, c, p + "contaminationPeak",
                data.getContaminationPeak(pos), restored.getContaminationPeak(pos));
            equal(summary, csv, c, p + "contaminationLevel",
                Integer.toString(data.getContaminationLevel(pos)),
                Integer.toString(restored.getContaminationLevel(pos)));
            equal(summary, csv, c, p + "stormActive",
                Boolean.toString(data.isStormActive(pos)),
                Boolean.toString(restored.isStormActive(pos)));
        }
    }

    private static void runTransientNotPersisted(Path root, StringBuilder csv, Summary summary)
        throws Exception {
        SimpleProperties props = SimpleProperties.load(root.resolve(
            "simulation_lab/reference/fixtures/phase3/persistence/full_roundtrip.properties"));
        ChunkTensionData data = build(props);
        ChunkPos pos = new ChunkPos(0, 0);
        data.addInstantaneousImpulse(pos, 0.25);
        equal(summary, csv, "transient", "queued_before_write",
            "true", Boolean.toString(data.getPendingImpulsePositions().contains(pos)));

        NbtCompound nbt = data.writeNbt(new NbtCompound());
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);
        equal(summary, csv, "transient", "queued_after_reload",
            "false", Boolean.toString(restored.getPendingImpulsePositions().contains(pos)));
        check(summary, csv, "transient", "external_input_still_persisted",
            data.getSubstrateState(pos).getExternalInput(),
            restored.getSubstrateState(pos).getExternalInput());
    }

    private static void runModalRoundTrip(Path root, StringBuilder csv, Summary summary)
        throws Exception {
        SimpleProperties props = SimpleProperties.load(root.resolve(
            "simulation_lab/reference/fixtures/phase3/persistence/modal_roundtrip.properties"));
        ChunkTensionData data = build(props);
        ChunkPos pos = new ChunkPos(0, 0);
        ModalState modal = data.getOrCreateModalState(pos);

        UTDConfig.modalEnabled = true;
        seedModal(props, "modal", modal);
        seedModal(props, "modalInput", modal);
        seedModal(props, "modalExposure", modal);

        NbtCompound nbt = data.writeNbt(new NbtCompound());
        equal(summary, csv, "modal_roundtrip", "modal_tag_present",
            "true", Boolean.toString(nbt.getList("substrateChunks", 10).getCompound(0).contains("modal")));
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);
        ModalState loaded = restored.getModalState(pos);
        if (loaded == null) {
            fail(summary, csv, "modal_roundtrip", "modal_present", "present", "missing");
            return;
        }
        for (AspectType aspect : AspectType.values()) {
            check(summary, csv, "modal_roundtrip", "intensity." + aspect.contractId,
                modal.getIntensity(aspect), loaded.getIntensity(aspect));
            check(summary, csv, "modal_roundtrip", "inputAccum." + aspect.contractId,
                modal.getInputAccum(aspect), loaded.getInputAccum(aspect));
            check(summary, csv, "modal_roundtrip", "exposure." + aspect.contractId,
                modal.getExposure(aspect), loaded.getExposure(aspect));
        }
    }

    private static void runInvalidStateOrdinal(StringBuilder csv, Summary summary) {
        NbtCompound nbt = chunkList(new NbtCompound());
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 0);
        chunk.putInt("z", 0);
        chunk.putInt("state", 99);
        putMinimalSubstrate(chunk, 0.10);
        nbt.getList("substrateChunks", 10).add(chunk);
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);
        equal(summary, csv, "invalid_state_ordinal", "state",
            "STABLE", restored.getChunkState(new ChunkPos(0, 0)).name());
        check(summary, csv, "invalid_state_ordinal", "activation_preserved",
            0.10, restored.getSubstrateState(new ChunkPos(0, 0)).getActivation());
    }

    private static void runMissingActivation(StringBuilder csv, Summary summary) {
        NbtCompound nbt = chunkList(new NbtCompound());
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 0);
        chunk.putInt("z", 0);
        chunk.putInt("state", 0);
        chunk.putDouble("sMemory", 0.10);
        nbt.getList("substrateChunks", 10).add(chunk);
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);
        equal(summary, csv, "missing_activation", "chunk_state_recorded",
            "STABLE", restored.getChunkState(new ChunkPos(0, 0)).name());
        equal(summary, csv, "missing_activation", "substrate_absent",
            "true", Boolean.toString(restored.getSubstrateState(new ChunkPos(0, 0)) == null));
    }

    private static void runResistanceDefaults(StringBuilder csv, Summary summary) {
        NbtCompound nbt = chunkList(new NbtCompound());
        NbtCompound missing = new NbtCompound();
        missing.putInt("x", 0);
        missing.putInt("z", 0);
        putMinimalSubstrate(missing, 0.10);
        nbt.getList("substrateChunks", 10).add(missing);
        NbtCompound zero = new NbtCompound();
        zero.putInt("x", 1);
        zero.putInt("z", 0);
        putMinimalSubstrate(zero, 0.10);
        zero.putDouble("sResistance", 0.0);
        nbt.getList("substrateChunks", 10).add(zero);
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);
        check(summary, csv, "resistance_default", "missing_resistance",
            0.5, restored.getSubstrateState(new ChunkPos(0, 0)).getStructuralResistance());
        check(summary, csv, "resistance_default", "explicit_zero_resistance",
            0.0, restored.getSubstrateState(new ChunkPos(1, 0)).getStructuralResistance());
    }

    private static void runNonFiniteSanitized(StringBuilder csv, Summary summary) {
        NbtCompound nbt = chunkList(new NbtCompound());
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 0);
        chunk.putInt("z", 0);
        chunk.putDouble("sActivation", Double.NaN);
        chunk.putDouble("sMemory", Double.POSITIVE_INFINITY);
        chunk.putDouble("sTransport", Double.NaN);
        chunk.putDouble("sFieldDepth", Double.NEGATIVE_INFINITY);
        chunk.putDouble("sBaseline", Double.NaN);
        chunk.putDouble("sReadiness", Double.NaN);
        chunk.putDouble("sMemoryTimer", -5.0);
        chunk.putDouble("sStabilityTimer", Double.NaN);
        chunk.putDouble("sBurstEwma", Double.NaN);
        chunk.putDouble("sActivationExposure", Double.NaN);
        chunk.putDouble("sFlowExposure", Double.NaN);
        nbt.getList("substrateChunks", 10).add(chunk);
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);
        SubstrateState state = restored.getSubstrateState(new ChunkPos(0, 0));
        check(summary, csv, "nonfinite", "A", 0.0, state.getActivation());
        check(summary, csv, "nonfinite", "M", 0.0, state.getMemory());
        check(summary, csv, "nonfinite", "T", 0.0, state.getTransport());
        check(summary, csv, "nonfinite", "D", 0.0, state.getFieldDepth());
        check(summary, csv, "nonfinite", "B", 0.0, state.getBaseline());
        check(summary, csv, "nonfinite", "memoryTimer_clamped", 0.0,
            state.getMemoryTimerSeconds());
        check(summary, csv, "nonfinite", "stabilityTimer", 0.0,
            state.getStabilityTimerSeconds());
        check(summary, csv, "nonfinite", "burstEwma", 0.0, state.getBurstEwma());
        check(summary, csv, "nonfinite", "activationExposure", 0.0,
            state.getActivationExposure());
        check(summary, csv, "nonfinite", "flowExposure", 0.0, state.getFlowExposure());
        equal(summary, csv, "nonfinite", "readiness_finite",
            "true", Boolean.toString(Double.isFinite(state.getReadiness())));
    }

    private static void runLegacyKey(StringBuilder csv, Summary summary) {
        NbtCompound nbt = new NbtCompound();
        NbtList list = new NbtList();
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 3);
        chunk.putInt("z", 4);
        chunk.putInt("state", 1);
        putMinimalSubstrate(chunk, 0.20);
        list.add(chunk);
        nbt.put("localTensions", list);
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);
        check(summary, csv, "legacy_key", "activation",
            0.20, restored.getSubstrateState(new ChunkPos(3, 4)).getActivation());
        equal(summary, csv, "legacy_key", "state",
            "STRAINED", restored.getChunkState(new ChunkPos(3, 4)).name());
    }

    private static void runEmptyNbt(StringBuilder csv, Summary summary) {
        ChunkTensionData restored = ChunkTensionData.fromNbt(new NbtCompound());
        equal(summary, csv, "empty_nbt", "substrate_empty",
            "true", Boolean.toString(restored.getSubstrateStatesView().isEmpty()));
        equal(summary, csv, "empty_nbt", "no_pending_impulses",
            "true", Boolean.toString(restored.getPendingImpulsePositions().isEmpty()));
    }

    private static void runModalDisabledPreserved(Path root, StringBuilder csv, Summary summary)
        throws Exception {
        SimpleProperties props = SimpleProperties.load(root.resolve(
            "simulation_lab/reference/fixtures/phase3/persistence/modal_roundtrip.properties"));
        ChunkTensionData data = build(props);
        ModalState modal = data.getOrCreateModalState(new ChunkPos(0, 0));
        modal.setIntensity(AspectType.EXTRACTIVE, 0.4);
        // modalEnabled gates simulation/input, not durability of already-recorded state.
        UTDConfig.modalEnabled = false;
        NbtCompound nbt = data.writeNbt(new NbtCompound());
        NbtCompound chunk = nbt.getList("substrateChunks", 10).getCompound(0);
        equal(summary, csv, "modal_disabled", "modal_tag_present",
            "true", Boolean.toString(chunk.contains("modal")));
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);
        ModalState restoredModal = restored.getModalState(new ChunkPos(0, 0));
        equal(summary, csv, "modal_disabled", "modal_restored",
            "true", Boolean.toString(restoredModal != null));
        if (restoredModal != null) {
            check(summary, csv, "modal_disabled", "extractive_intensity",
                0.4, restoredModal.getIntensity(AspectType.EXTRACTIVE));
        }
    }

    private static void runModalV1Migration(StringBuilder csv, Summary summary) {
        NbtCompound v1 = new NbtCompound();
        v1.putByte("version", (byte) 1);
        v1.putDouble("extractive", 0.25);
        v1.putDouble("combative", 0.10);
        ModalState migrated = ModalState.fromNbt(v1);
        check(summary, csv, "modal_v1", "extractive_intensity",
            0.25, migrated.getIntensity(AspectType.EXTRACTIVE));
        check(summary, csv, "modal_v1", "combative_intensity",
            0.10, migrated.getIntensity(AspectType.COMBATIVE));
        check(summary, csv, "modal_v1", "extractive_exposure_cold_start",
            0.25, migrated.getExposure(AspectType.EXTRACTIVE));
        check(summary, csv, "modal_v1", "unknown_channel_zero",
            0.0, migrated.getIntensity(AspectType.HYDROLOGICAL));

        NbtCompound alias = new NbtCompound();
        alias.putDouble("industrial", 0.30);
        ModalState aliased = ModalState.fromNbt(alias);
        check(summary, csv, "modal_v1", "contract_id_alias",
            0.30, aliased.getIntensity(AspectType.EXTRACTIVE));
    }

    private static void runLoadedCandidateFilter(StringBuilder csv, Summary summary) {
        ChunkTensionData data = new ChunkTensionData();
        data.getOrCreateSubstrateState(new ChunkPos(0, 0));
        data.getOrCreateSubstrateState(new ChunkPos(1, 0));
        List<ChunkPos> all = data.collectLoadedIntegrationCandidates((x, z) -> true);
        List<ChunkPos> none = data.collectLoadedIntegrationCandidates((x, z) -> false);
        List<ChunkPos> onlyFirst = data.collectLoadedIntegrationCandidates((x, z) -> x == 0);
        equal(summary, csv, "loaded_filter", "all_loaded",
            "2", Integer.toString(all.size()));
        equal(summary, csv, "loaded_filter", "none_loaded",
            "0", Integer.toString(none.size()));
        equal(summary, csv, "loaded_filter", "partial_loaded",
            "1", Integer.toString(onlyFirst.size()));
    }

    // ---- helpers ----

    private static ChunkTensionData build(SimpleProperties props) throws Exception {
        ChunkTensionData data = new ChunkTensionData();
        for (String raw : props.all("cell")) {
            double[] v = SimpleProperties.csvDoubles(raw, 18, "cell");
            ChunkPos pos = new ChunkPos((int) v[0], (int) v[1]);
            SubstrateState state = data.getOrCreateSubstrateState(pos);
            state.restoreFromPersistence(v[2], v[3], v[4], v[5], v[6], 0.0,
                v[8], v[9], v[10], v[11], v[12], v[7],
                v[13], v[14], v[15], v[16], v[17]);
        }
        for (String raw : props.all("state")) {
            String[] p = SimpleProperties.csv(raw);
            chunkStates(data).put(new ChunkPos(Integer.parseInt(p[0]), Integer.parseInt(p[1])),
                ChunkTensionData.ChunkState.valueOf(p[2]));
        }
        for (String raw : props.all("mining")) {
            String[] p = SimpleProperties.csv(raw);
            data.setRecentMiningRate(new ChunkPos(Integer.parseInt(p[0]), Integer.parseInt(p[1])),
                Double.parseDouble(p[2]));
        }
        for (String raw : props.all("contamination")) {
            String[] p = SimpleProperties.csv(raw);
            ChunkPos pos = new ChunkPos(Integer.parseInt(p[0]), Integer.parseInt(p[1]));
            contaminationPeak(data).put(pos, Double.parseDouble(p[2]));
            contaminationLevel(data).put(pos, Byte.parseByte(p[3]));
        }
        for (String raw : props.all("storm")) {
            String[] p = SimpleProperties.csv(raw);
            data.setStormActive(new ChunkPos(Integer.parseInt(p[0]), Integer.parseInt(p[1])), true);
        }
        return data;
    }

    private static void seedModal(SimpleProperties props, String key, ModalState modal) {
        for (String raw : props.all(key)) {
            String[] p = SimpleProperties.csv(raw);
            for (int i = 2; i + 1 < p.length; i += 2) {
                AspectType aspect = AspectType.valueOf(p[i]);
                double value = Double.parseDouble(p[i + 1]);
                if ("modal".equals(key)) {
                    modal.setIntensity(aspect, value);
                } else if ("modalInput".equals(key)) {
                    modal.setInputAccum(aspect, value);
                } else {
                    modal.setExposure(aspect, value);
                }
            }
        }
    }

    private static NbtCompound chunkList(NbtCompound nbt) {
        nbt.put("substrateChunks", new NbtList());
        return nbt;
    }

    private static void putMinimalSubstrate(NbtCompound chunk, double activation) {
        chunk.putDouble("sActivation", activation);
        chunk.putDouble("sMemory", 0.0);
        chunk.putDouble("sTransport", 0.0);
        chunk.putDouble("sFieldDepth", 0.0);
    }

    @SuppressWarnings("unchecked")
    private static Map<ChunkPos, ChunkTensionData.ChunkState> chunkStates(ChunkTensionData data)
        throws Exception {
        Field field = ChunkTensionData.class.getDeclaredField("chunkStates");
        field.setAccessible(true);
        return (Map<ChunkPos, ChunkTensionData.ChunkState>) field.get(data);
    }

    @SuppressWarnings("unchecked")
    private static Map<ChunkPos, Double> contaminationPeak(ChunkTensionData data) throws Exception {
        Field field = ChunkTensionData.class.getDeclaredField("contaminationPeak");
        field.setAccessible(true);
        return (Map<ChunkPos, Double>) field.get(data);
    }

    @SuppressWarnings("unchecked")
    private static Map<ChunkPos, Byte> contaminationLevel(ChunkTensionData data) throws Exception {
        Field field = ChunkTensionData.class.getDeclaredField("contaminationLevel");
        field.setAccessible(true);
        return (Map<ChunkPos, Byte>) field.get(data);
    }

    private static void check(Summary summary, StringBuilder csv, String c, String check,
                              double expected, double actual) {
        boolean pass = Double.compare(expected, actual) == 0;
        row(summary, csv, c, check, Double.toString(expected), Double.toString(actual), pass);
    }

    private static void equal(Summary summary, StringBuilder csv, String c, String check,
                              String expected, String actual) {
        row(summary, csv, c, check, expected, actual, expected.equals(actual));
    }

    private static void fail(Summary summary, StringBuilder csv, String c, String check,
                             String expected, String actual) {
        row(summary, csv, c, check, expected, actual, false);
    }

    private static void row(Summary summary, StringBuilder csv, String c, String check,
                            String expected, String actual, boolean pass) {
        summary.checks++;
        if (!pass) {
            summary.failures++;
            summary.failedChecks.add(c + "/" + check + " expected=" + expected
                + " actual=" + actual);
        }
        csv.append(c).append(',').append(check).append(',')
            .append(expected).append(',').append(actual).append(',')
            .append(pass).append('\n');
    }
}

package com.utdmod.marl.phase2;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.marl.MinecraftObservation;
import com.utdmod.marl.MinecraftObservationAdapter;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.SharedConstants;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;
import sun.misc.Unsafe;

import java.io.File;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

/**
 * Headless Java-authoritative substrate trace generator for Phase 2.
 *
 * <p>Uses the real Phase 1 {@link ChunkTensionData#integrateAllSubstrateStates} and
 * {@link MinecraftObservationAdapter} with a constructor-bypassed fake world. No Minecraft
 * client/server/world is launched. Output is deterministic Java substrate data consumed
 * read-only by the Python training environment; Python never evolves its own substrate.
 */
public final class Phase2SubstrateBridge {
    private static final int[][] CARDINAL = {{0, 0}, {0, -1}, {0, 1}, {-1, 0}, {1, 0}};
    private static boolean bootstrapped;

    private Phase2SubstrateBridge() {}

    public static void main(String[] args) throws Exception {
        Map<String, String> opts = parseArgs(args);
        if (opts.containsKey("--parity-out")) {
            generateParityFixtures(Path.of(opts.get("--parity-out")));
            return;
        }
        Path out = Path.of(opts.getOrDefault("--out", "substrate_traces.json"));
        int traces = Integer.parseInt(opts.getOrDefault("--traces", "8"));
        int steps = Integer.parseInt(opts.getOrDefault("--steps", "80"));
        long seed = Long.parseLong(opts.getOrDefault("--seed", "20262001"));
        boolean minimal = Boolean.parseBoolean(opts.getOrDefault("--minimal", "false"));
        generateTraces(out, traces, steps, seed, minimal);
    }

    private static Map<String, String> parseArgs(String[] args) {
        Map<String, String> m = new LinkedHashMap<>();
        for (int i = 0; i < args.length; i++) {
            if (args[i].startsWith("--")) {
                String key = args[i];
                String value = (i + 1 < args.length && !args[i + 1].startsWith("--"))
                    ? args[++i] : "true";
                m.put(key, value);
            }
        }
        return m;
    }

    private static synchronized void ensureBootstrap() throws Exception {
        if (bootstrapped) return;
        SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true);
        initialized.setBoolean(null, true);
        bootstrapped = true;
    }

    private static Unsafe unsafe() throws Exception {
        Field f = Unsafe.class.getDeclaredField("theUnsafe");
        f.setAccessible(true);
        return (Unsafe) f.get(null);
    }

    static final class HeadlessWorld extends ServerWorld {
        @SuppressWarnings("unused")
        HeadlessWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed");
        }
        private PersistentStateManager manager;
        static HeadlessWorld create(PersistentStateManager manager) throws Exception {
            HeadlessWorld w = (HeadlessWorld) unsafe().allocateInstance(HeadlessWorld.class);
            w.manager = manager;
            return w;
        }
        @Override public boolean isChunkLoaded(int x, int z) { return true; }
        @Override public PersistentStateManager getPersistentStateManager() { return manager; }
        @Override public net.minecraft.registry.RegistryKey<World> getRegistryKey() { return World.OVERWORLD; }
        @Override public long getTime() { return 0L; }
    }

    private static final class Harness {
        final HeadlessWorld world;
        final ChunkTensionData data;
        Harness(String label) throws Exception {
            data = new ChunkTensionData();
            File dir = new File(System.getProperty("java.io.tmpdir"),
                "utd-phase2-bridge-" + label + "-" + ProcessHandle.current().pid() + "-" + System.nanoTime());
            if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory()) {
                throw new IllegalStateException("cannot create temp dir " + dir);
            }
            PersistentStateManager mgr = new PersistentStateManager(dir, null);
            mgr.set("chunk_tension_data", data);
            world = HeadlessWorld.create(mgr);
        }
    }

    private static void generateTraces(Path out, int traceCount, int steps, long seed, boolean minimal)
        throws Exception {
        ensureBootstrap();
        boolean previousModal = UTDConfig.modalEnabled;
        boolean previousTelemetry = UTDConfig.semanticTelemetryEnabled;
        UTDConfig.modalEnabled = false;
        try {
            // Semantic telemetry is controlled via SemanticTelemetry, not UTDConfig alone.
            List<Map<String, Object>> traceList = new ArrayList<>();
            for (int ti = 0; ti < traceCount; ti++) {
                int[] present = new int[5];
                present[0] = 1;
                Random preset = new Random(seed + ti * 1000003L);
                for (int b = 1; b < 5; b++) {
                    present[b] = preset.nextDouble() < (minimal ? 0.0 : 0.72) ? 1 : 0;
                }
                Harness h = new Harness("trace" + ti);
                List<ChunkPos> candidates = new ArrayList<>();
                for (int b = 0; b < 5; b++) {
                    if (present[b] == 1) candidates.add(new ChunkPos(CARDINAL[b][0], CARDINAL[b][1]));
                }
                Random rng = new Random(seed * 31L + ti * 7919L + 17L);
                List<double[]> features30 = new ArrayList<>(steps);
                List<Integer> masks = new ArrayList<>(steps);
                List<Long> epochIds = new ArrayList<>(steps);
                List<Long> publishedTicks = new ArrayList<>(steps);
                int regimeRemaining = 0;
                boolean highRegime = false;
                for (int s = 0; s < steps; s++) {
                    if (regimeRemaining <= 0) {
                        highRegime = rng.nextDouble() < 0.55;
                        regimeRemaining = 8 + rng.nextInt(17);
                    }
                    regimeRemaining--;
                    double base = minimal ? 0.004 : (highRegime ? 0.050 : 0.006);
                    for (int b = 0; b < 5; b++) {
                        if (present[b] == 0) continue;
                        double scale = 0.45 + 0.9 * rng.nextDouble();
                        double impulse = base * scale;
                        if (b == 0 && rng.nextDouble() < 0.06) impulse += 0.10 * (0.5 + rng.nextDouble());
                        if (impulse > 0.0 && rng.nextDouble() < 0.85) {
                            h.data.addInstantaneousImpulse(
                                new ChunkPos(CARDINAL[b][0], CARDINAL[b][1]), impulse);
                        }
                    }
                    long tick = 1L + s * 5L;
                    TensionTraceClock.setServerTick(tick);
                    h.data.integrateAllSubstrateStates(h.world, candidates);
                    // Neutral entity coordinates for trace storage; Python fills local position
                    // from its simulated skeleton coordinates using the validated Phase 1 formula.
                    MinecraftObservation obs = MinecraftObservationAdapter.sample(
                        h.data, 0, 0, 8.0, 8.0, tick);
                    double[] f = obs.features();
                    double[] f30 = new double[30];
                    System.arraycopy(f, 0, f30, 0, 30);
                    features30.add(f30);
                    masks.add(obs.chunkPresenceMask());
                    epochIds.add(obs.publishedEpochId());
                    publishedTicks.add(obs.publishedTick());
                }
                Map<String, Object> tr = new LinkedHashMap<>();
                tr.put("trace_id", ti);
                tr.put("origin_seed", seed);
                tr.put("steps", steps);
                tr.put("features30", features30);
                tr.put("presence_mask", masks);
                tr.put("published_epoch_ids", epochIds);
                tr.put("published_ticks", publishedTicks);
                traceList.add(tr);
            }
            Map<String, Object> doc = new LinkedHashMap<>();
            doc.put("schema", "utd-phase2-substrate-traces-v1");
            doc.put("schema_version", 1);
            doc.put("generator", "com.utdmod.marl.phase2.Phase2SubstrateBridge");
            doc.put("authoritative_source", "ChunkTensionData.integrateAllSubstrateStates + MinecraftObservationAdapter");
            doc.put("seed", seed);
            doc.put("trace_count", traceCount);
            doc.put("steps", steps);
            doc.put("chunk_x", 0);
            doc.put("chunk_z", 0);
            doc.put("traces", traceList);
            writeJson(out, doc);
            System.out.println("Phase2 substrate bridge wrote " + traceCount + " traces x " + steps
                + " steps -> " + out);
        } finally {
            UTDConfig.modalEnabled = previousModal;
        }
    }

    private static void generateParityFixtures(Path out) throws Exception {
        ensureBootstrap();
        boolean previousModal = UTDConfig.modalEnabled;
        UTDConfig.modalEnabled = false;
        try {
            List<Map<String, Object>> fixtures = new ArrayList<>();
            // Fixture 1: only self chunk touched; cardinal chunks missing.
            Harness h1 = new Harness("parity1");
            ChunkPos self = new ChunkPos(0, 0);
            TensionTraceClock.setServerTick(1L);
            h1.data.addInstantaneousImpulse(self, 0.05);
            h1.data.integrateAllSubstrateStates(h1.world, List.of(self));
            addFixture(fixtures, "missing_cardinals", h1.data, 0, 0, 8.0, 8.0, 1L);
            addFixture(fixtures, "position_shifted", h1.data, 0, 0, 3.25, 12.5, 1L);
            addFixture(fixtures, "negative_chunk", h1.data, -1, 2, -13.0, 34.0, 1L);

            // Fixture 2: self + cardinal chunks present, multiple integrations.
            Harness h2 = new Harness("parity2");
            int[][] coords = {{0, 0}, {0, -1}, {0, 1}, {-1, 0}, {1, 0}};
            for (int step = 0; step < 3; step++) {
                TensionTraceClock.setServerTick(1L + step * 5L);
                for (int[] c : coords) {
                    h2.data.addInstantaneousImpulse(new ChunkPos(c[0], c[1]),
                        step == 0 ? 0.02 : 0.015);
                }
                List<ChunkPos> positions = new ArrayList<>();
                for (int[] c : coords) positions.add(new ChunkPos(c[0], c[1]));
                h2.data.integrateAllSubstrateStates(h2.world, positions);
            }
            addFixture(fixtures, "all_cardinals_present", h2.data, 0, 0, 4.0, 6.0, 11L);
            addFixture(fixtures, "all_cardinals_present_pos2", h2.data, 0, 0, 15.5, 0.5, 11L);

            // Fixture 3: startup fallback before any publication (simulated working state only).
            Harness h3 = new Harness("parity3");
            h3.data.getOrCreateSubstrateState(new ChunkPos(0, 0)).restoreFromPersistence(
                0.9, 0.8, 0.0, 0.7, 0.6, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
            addFixture(fixtures, "startup_fallback_working_state", h3.data, 0, 0, 4.0, 8.0, 3L);

            Map<String, Object> doc = new LinkedHashMap<>();
            doc.put("schema", "utd-phase2-substrate-parity-fixtures-v1");
            doc.put("schema_version", 1);
            doc.put("generator", "com.utdmod.marl.phase2.Phase2SubstrateBridge");
            doc.put("fixtures", fixtures);
            writeJson(out, doc);
            System.out.println("Phase2 substrate bridge wrote " + fixtures.size() + " parity fixtures -> " + out);
        } finally {
            UTDConfig.modalEnabled = previousModal;
        }
    }

    private static void addFixture(List<Map<String, Object>> fixtures, String name,
                                   ChunkTensionData data, int chunkX, int chunkZ,
                                   double entityX, double entityZ, long tick) {
        MinecraftObservation obs = MinecraftObservationAdapter.sample(
            data, chunkX, chunkZ, entityX, entityZ, tick);
        Map<String, Object> f = new LinkedHashMap<>();
        f.put("name", name);
        f.put("chunk_x", chunkX);
        f.put("chunk_z", chunkZ);
        f.put("entity_x", entityX);
        f.put("entity_z", entityZ);
        f.put("tick", tick);
        f.put("published_epoch_id", obs.publishedEpochId());
        f.put("published_tick", obs.publishedTick());
        f.put("chunk_presence_mask", obs.chunkPresenceMask());
        f.put("resource_supported", obs.resourceSupported());
        f.put("features", obs.features());
        fixtures.add(f);
    }

    private static void writeJson(Path out, Object doc) throws Exception {
        if (out.getParent() != null) Files.createDirectories(out.getParent());
        Gson gson = new GsonBuilder().setPrettyPrinting().create();
        Files.writeString(out, gson.toJson(doc) + "\n", StandardCharsets.UTF_8);
    }
}

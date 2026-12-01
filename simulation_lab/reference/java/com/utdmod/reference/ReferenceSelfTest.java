package com.utdmod.reference;

import com.utdmod.reference.contract.ContractSources;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.replay.OfflineFieldReplay;
import com.utdmod.replay.SemanticReplayEvent;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.FieldDerivative;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.SubstrateTransport;
import net.minecraft.util.math.ChunkPos;

import java.io.IOException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * Phase 1 verification harness.
 *
 * <p>Categories are deliberately separated:
 * independent arithmetic, production-class reuse, orchestration parity, determinism,
 * and (documented) absence of Minecraft runtime startup.
 */
public final class ReferenceSelfTest {
    private static int passed;
    private static int failed;
    private static final List<String> failures = new ArrayList<>();
    private static Path root;

    private ReferenceSelfTest() {}

    public static void main(String[] args) {
        root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path work = root.resolve("simulation_lab/reference/reports/phase1_selftest");
        try {
            Files.createDirectories(work);
        } catch (IOException e) {
            System.err.println("cannot create self-test directory: " + e);
            System.exit(1);
        }

        check("contract.accept", () -> {
            ContractVerifier.Check check = verify();
            assertTrue(check.summary(), check.ok);
        });

        check("contract.reject_on_mismatch", () -> {
            Path manifest = ContractVerifier.defaultManifest(root);
            String text = Files.readString(manifest, StandardCharsets.UTF_8);
            String mutated = text.replaceFirst("(?m)^[0-9a-f]{64}",
                "0000000000000000000000000000000000000000000000000000000000000000");
            Path temp = work.resolve("mutated_contract.txt");
            Files.writeString(temp, mutated, StandardCharsets.UTF_8);
            ContractVerifier.Check check = ContractVerifier.verify(root, temp);
            assertTrue("mutated manifest must be rejected", !check.ok);
            assertTrue("mismatch must identify a CHANGED source",
                check.problems.stream().anyMatch(p -> p.startsWith("CHANGED")));
        });

        check("zero_state_initialization", () -> {
            SubstrateState state = new SubstrateState();
            eq(state.getActivation(), 0.0, "A");
            eq(state.getMemory(), 0.0, "M");
            eq(state.getFieldDepth(), 0.0, "D");
            eq(state.getBaseline(), 0.0, "B");
            eq(state.getStructuralResistance(), 0.5, "S");
            eq(state.getMemoryTimerSeconds(), 0.0, "memory timer");
            eq(state.getStabilityTimerSeconds(), 0.0, "stability timer");
            eq(state.getBurstEwma(), 0.0, "burst ewma");
        });

        check("production_parameter_defaults", () -> {
            ParameterSet p = new ParameterSet();
            eq(ParameterSet.INTEGRATION_DT_SECONDS, 0.25, "dt");
            eq(p.sNeutral, 0.5, "sNeutral");
            eq(p.sBuildGain, 0.0015, "sBuildGain");
            eq(p.sImpulseGain, 12.0, "sImpulseGain");
            eq(p.sImpulseThreshold, 0.060, "sImpulseThreshold");
            eq(p.sBurstGain, 1.5, "sBurstGain");
            eq(p.sBurstRateThreshold, 0.04, "sBurstRateThreshold");
            eq(p.sBurstEwmaTauSeconds, 5.0, "sBurstEwmaTau");
            eq(p.sRecenterRate, 1.0 / (6.0 * 3600.0 / 0.25), "sRecenterRate");
            eq(p.sStabilityQualificationSeconds, 120.0, "stability qualify");
            eq(p.sStabilityRampSeconds, 180.0, "stability ramp");
            eq(p.memoryQualificationSeconds, 10.0, "memory qualify");
            eq(p.memoryFormationRampSeconds, 5.0, "memory ramp");
            eq(p.memoryFormationThreshold, 0.02, "memory threshold");
            eq(p.v2ClampMax, 4.0, "clamp");
            eq(p.baselineRegionalPullRate, 0.002, "regional pull");
            eq(p.tensionActivationWeight, 0.40, "wA");
            eq(p.tensionMemoryWeight, 0.25, "wM");
            eq(p.tensionDepthWeight, 0.20, "wD");
            eq(p.aspectSusceptibilityGain, 0.05, "aspect gain");
            eq(InputType.miningBase("stone"), 0.042, "stone base");
            eq(InputType.miningBase("deepslate_diamond_ore"), 0.11, "diamond base");
            eq(InputType.FORESTRY_NEIGHBOR_FRACTION, 0.42, "forestry neighbor");
        });

        check("five_tick_cadence_and_input_consumption", () -> {
            ReferenceConfig cfg = config(
                "experiment.id=selftest-cadence",
                "grid.width=1",
                "grid.height=1",
                "grid.loaded=all",
                "initial.materialize=loaded",
                "initial.default=0,0,0,0,0.5",
                "ticks=10",
                "integration.every=5",
                "input=1,0,0,CUSTOM,0.01",
                "input=6,0,0,CUSTOM,0.02");
            List<StepRecord> records = new ArrayList<>();
            ReferenceRunner.Summary summary = run(cfg, work.resolve("cadence"), records);
            eq((double) summary.integrationSteps, 2.0, "integration steps");
            Set<Long> ticks = new LinkedHashSet<>();
            for (StepRecord r : records) {
                if (r.integrationStep > 0) {
                    ticks.add(r.serverTick);
                }
            }
            assertEquals("integration ticks", Set.of(5L, 10L), ticks);
            eq(recordAt(records, 1, 5).externalInput, 0.01, "tick 1 impulse consumed at tick 5");
            eq(recordAt(records, 2, 10).externalInput, 0.02, "tick 6 impulse consumed at tick 10");
        });

        check("quarter_second_timer_increment", () -> {
            ReferenceConfig cfg = config(
                "experiment.id=selftest-timers",
                "grid.width=1",
                "grid.height=1",
                "grid.loaded=all",
                "initial.materialize=explicit",
                "initial.cell=0,0,0.1,0.1,0.1,0,0.5",
                "ticks=5",
                "integration.every=5");
            List<StepRecord> records = new ArrayList<>();
            run(cfg, work.resolve("timers"), records);
            StepRecord r = recordAt(records, 1, 5);
            eq(r.memoryTimerSeconds, 0.25, "memory timer increment");
            eq(r.stabilityTimerSeconds, 0.25, "stability timer increment");
            eq(r.memoryGate, 0.0, "memory gate before qualification");
            eq(r.stabilityGate, 0.0, "stability gate before qualification");
        });

        check("pre_step_double_buffer_ordering", () -> {
            ReferenceConfig cfg = config(
                "experiment.id=selftest-ordering",
                "grid.width=2",
                "grid.height=1",
                "grid.loaded=all",
                "initial.materialize=explicit",
                "initial.cell=0,0,1,0.1,0.1,0,0.5",
                "initial.cell=1,0,0,0,0,0,0.5",
                "ticks=5",
                "integration.every=5");
            List<StepRecord> records = new ArrayList<>();
            run(cfg, work.resolve("ordering"), records);
            StepRecord right = recordAt(records, 1, 5, 1, 0);
            assertTrue("right cell must receive transport from pre-step left cell",
                right.incomingTransport > 0.0);

            Map<ChunkPos, SubstrateState> pre = new LinkedHashMap<>();
            ChunkPos left = new ChunkPos(0, 0);
            ChunkPos rightPos = new ChunkPos(1, 0);
            pre.put(left, new SubstrateState(1.0, 0.1, 0.0, 0.1, 0.0));
            pre.put(rightPos, new SubstrateState());
            double expected = SubstrateTransport.computeIncoming(
                rightPos, pre.get(rightPos), new ParameterSet(), pre);
            eq(right.incomingTransport, expected, "incoming transport uses tick-start snapshot");
        });

        check("single_cell_hand_calculation", () -> {
            ReferenceConfig cfg = config(
                "experiment.id=selftest-handcalc",
                "grid.width=1",
                "grid.height=1",
                "grid.loaded=all",
                "initial.materialize=loaded",
                "initial.default=0,0,0,0,0.5",
                "ticks=5",
                "integration.every=5",
                "input=5,0,0,CUSTOM,0.042");
            List<StepRecord> records = new ArrayList<>();
            run(cfg, work.resolve("handcalc"), records);
            StepRecord r = recordAt(records, 1, 5);
            // effectiveExternal = 0.042 * (1 - 0.60*0.5) = 0.0294
            // susceptibility = 0.15; dA = 0.70 * 0.0294 * 0.15 = 0.003087
            eq(r.activation, 0.003087, "hand-calculated A");
            eq(r.memory, 0.0, "M");
            eq(r.depth, 0.0, "D");
            eq(r.baseline, 0.0, "B");
            eq(r.structuralResistance, 0.5, "S");
            eq(r.burstEwma, 0.0021, "burst EWMA");
            eq(r.dActivation, 0.003087, "dA");
            eq(r.dResistance, 0.0, "dS");
            eq(r.sImpulseLoss, 0.0, "impulse loss below threshold");
        });

        check("unloaded_neighbor_is_not_zero_state", () -> {
            ReferenceConfig isolated = config(
                "experiment.id=selftest-unloaded-a",
                "grid.width=3",
                "grid.height=1",
                "grid.loaded=1,0",
                "initial.materialize=explicit",
                "initial.cell=1,0,0,0,0,0,0.5",
                "ticks=5",
                "integration.every=5");
            List<StepRecord> a = new ArrayList<>();
            run(isolated, work.resolve("unloaded_a"), a);
            StepRecord centerA = recordAt(a, 1, 5, 1, 0);
            eq(centerA.incomingTransport, 0.0, "absent neighbour is omitted");
            eq((double) centerA.loadedNeighborCount, 0.0, "no loaded neighbour");

            ReferenceConfig persisted = config(
                "experiment.id=selftest-unloaded-b",
                "grid.width=3",
                "grid.height=1",
                "grid.loaded=1,0",
                "initial.materialize=explicit",
                "initial.cell=0,0,1,0,0,0,0.5",
                "initial.cell=1,0,0,0,0,0,0.5",
                "ticks=5",
                "integration.every=5");
            List<StepRecord> b = new ArrayList<>();
            run(persisted, work.resolve("unloaded_b"), b);
            StepRecord centerB = recordAt(b, 1, 5, 1, 0);
            assertTrue("persisted unloaded neighbour still contributes (production parity)",
                centerB.incomingTransport > 0.0);
            eq((double) centerB.loadedNeighborCount, 0.0, "unloaded neighbour is not counted loaded");

            ReferenceConfig loaded = config(
                "experiment.id=selftest-unloaded-c",
                "grid.width=3",
                "grid.height=1",
                "grid.loaded=all",
                "initial.materialize=explicit",
                "initial.cell=0,0,1,0,0,0,0.5",
                "initial.cell=1,0,0,0,0,0,0.5",
                "initial.cell=2,0,0,0,0,0,0.5",
                "ticks=5",
                "integration.every=5");
            List<StepRecord> c = new ArrayList<>();
            run(loaded, work.resolve("unloaded_c"), c);
            eq((double) recordAt(c, 1, 5, 1, 0).loadedNeighborCount, 2.0,
                "loaded neighbour count");
        });

        check("deterministic_output", () -> {
            ReferenceConfig cfg = config(
                "experiment.id=selftest-determinism",
                "grid.width=3",
                "grid.height=3",
                "grid.loaded=all",
                "initial.materialize=loaded",
                "initial.default=0,0,0,0,0.5",
                "ticks=30",
                "integration.every=5",
                "input.range=5,25,5,1,1,WALK",
                "input=10,2,2,MINING_DIAMOND",
                "input.series=15,3,5,0,0,FORESTRY_MATURE",
                "modal.enabled=true");
            String hashA = runToFile(cfg, work.resolve("det_a"));
            String hashB = runToFile(cfg, work.resolve("det_b"));
            assertEquals("byte-identical trajectory hashes", hashA, hashB);
        });

        check("no_minecraft_runtime_startup", () -> {
            List<String> forbidden = List.of(
                "net.minecraft.server.MinecraftServer",
                "net.minecraft.client.MinecraftClient",
                "net.fabricmc.loader",
                "net.minecraft.server.world.ServerWorld",
                "MinecraftClient.getInstance"
            );
            // The production oracle deliberately declares constructor-bypassed adapters that
            // *subclass* MinecraftServer/ServerWorld so it can invoke the real production
            // gather/apply pass. Those type names are therefore expected only in the documented
            // adapter files. They are scanned against a launch-oriented token list instead,
            // which still fails if any client/server is actually started or constructed.
            Path sourceRoot = root.resolve("simulation_lab/reference/java");
            List<Path> adapters = List.of(
                sourceRoot.resolve("com/utdmod/reference/ProductionOracle.java"),
                sourceRoot.resolve("com/utdmod/reference/ProductionParityHarness.java"),
                sourceRoot.resolve("com/utdmod/reference/region/RegionProductionOracle.java"),
                sourceRoot.resolve("com/utdmod/reference/path/PathProductionOracle.java"),
                sourceRoot.resolve("com/utdmod/reference/event/EventPathwayVerifier.java"),
                sourceRoot.resolve("com/utdmod/reference/environment/Awe3Evidence.java"),
                sourceRoot.resolve("com/utdmod/ecology/Awe4Evidence.java"),
                sourceRoot.resolve("com/utdmod/ecology/Awe5Evidence.java"),
                sourceRoot.resolve("com/utdmod/ecology/Awe7Evidence.java"));
            List<String> launchTokens = List.of(
                "net.minecraft.client.MinecraftClient",
                "net.fabricmc.loader",
                "MinecraftClient.getInstance",
                "startServer(",
                "new ServerWorld(",
                "new MinecraftServer(");
            List<Path> sources = new ArrayList<>();
            // Skip this harness itself: it necessarily contains the forbidden tokens as literals.
            Path self = sourceRoot.resolve("com/utdmod/reference/ReferenceSelfTest.java");
            Files.walk(sourceRoot)
                .filter(p -> p.toString().endsWith(".java"))
                .filter(p -> !p.equals(self))
                .forEach(sources::add);
            for (Path source : sources) {
                String text = Files.readString(source, StandardCharsets.UTF_8);
                boolean adapter = adapters.contains(source);
                for (String token : forbidden) {
                    if (adapter) {
                        continue;
                    }
                    assertTrue("forbidden Minecraft runtime token '" + token + "' in " + source,
                        !text.contains(token));
                }
                if (adapter) {
                    for (String token : launchTokens) {
                        assertTrue("forbidden runtime-launch token '" + token + "' in " + source,
                            !text.contains(token));
                    }
                }
            }
            for (Path adapter : adapters) {
                assertTrue("documented oracle adapter present: " + adapter, Files.isRegularFile(adapter));
            }
            assertEquals("fabric.dli.main", null, System.getProperty("fabric.dli.main"));
            assertEquals("fabric.gameJarPath", null, System.getProperty("fabric.gameJarPath"));
        });

        check("no_production_source_modification", () -> {
            ContractVerifier.Check check = verify();
            assertTrue(check.summary(), check.ok);
            for (String rel : ContractSources.ALL) {
                assertTrue("contract source exists: " + rel, Files.isRegularFile(root.resolve(rel)));
            }
        });

        check("observation_gate_mirrors_match_production", () -> {
            SpatialStencil stencil = new SpatialStencil();
            stencil.activationGradient = 0.13;
            stencil.memoryGradient = 0.07;
            stencil.depthGradient = 0.02;
            stencil.activationLaplacian = -0.09;
            stencil.memoryLaplacian = 0.04;
            stencil.depthLaplacian = -0.01;
            stencil.activationCurvature = 0.09;
            stencil.memoryCurvature = -0.04;
            stencil.depthCurvature = 0.01;
            Method erosion = FieldDerivative.class.getDeclaredMethod("computeFieldErosion",
                double.class, double.class, double.class, SpatialStencil.class,
                double.class, double.class);
            Method organization = FieldDerivative.class.getDeclaredMethod("computeFieldOrganization",
                double.class, double.class, double.class, SpatialStencil.class,
                double.class, double.class);
            erosion.setAccessible(true);
            organization.setAccessible(true);
            double prodErosion = (double) erosion.invoke(null, 0.2, 0.1, 0.3, stencil, 0.05, 0.02);
            double prodOrganization = (double) organization.invoke(null, 0.2, 0.1, 0.3,
                stencil, 0.05, 0.02);
            eq(Gates.erosion(stencil), prodErosion, "erosion mirror");
            eq(Gates.coherence(stencil), 1.0 / (1.0 + prodErosion), "coherence mirror");
            eq(Gates.organization(stencil, 0.02), prodOrganization, "organization mirror");
        });

        check("single_cell_parity_with_offline_replay", () -> {
            ReferenceConfig cfg = config(
                "experiment.id=selftest-offline-parity",
                "grid.width=1",
                "grid.height=1",
                "grid.loaded=all",
                "initial.materialize=loaded",
                "initial.default=0,0,0,0,0.5",
                "ticks=10",
                "integration.every=5",
                "input=5,0,0,CUSTOM,0.042");
            List<StepRecord> records = new ArrayList<>();
            ReferenceRunner.Summary summary = run(cfg, work.resolve("offline_parity"), records);
            SubstrateState ref = summary.finalStates.get(new ChunkPos(0, 0));

            OfflineFieldReplay.Config offlineConfig = new OfflineFieldReplay.Config(
                OfflineFieldReplay.Mode.SINGLE_CELL, false, 1, 5, new ParameterSet(), 0);
            OfflineFieldReplay.Result offline = OfflineFieldReplay.run(
                List.of(SemanticReplayEvent.impulse(5, 0.042)), 10, offlineConfig);

            eq(ref.getActivation(), offline.finalState.getActivation(), "A parity");
            eq(ref.getMemory(), offline.finalState.getMemory(), "M parity");
            eq(ref.getFieldDepth(), offline.finalState.getFieldDepth(), "D parity");
            eq(ref.getBaseline(), offline.finalState.getBaseline(), "B parity");
            eq(ref.getStructuralResistance(), offline.finalState.getStructuralResistance(), "S parity");
        });

        check("mining_rate_multiplier_and_aspects", () -> {
            SyntheticGrid grid = new SyntheticGrid(1, 1);
            grid.setLoaded(0, 0, true);
            ChunkPos pos = new ChunkPos(0, 0);
            grid.getOrCreateState(pos);
            ReferenceIntegrator integrator = new ReferenceIntegrator(new ParameterSet(), false);
            integrator.bind(grid);
            integrator.addMiningImpulse(pos, "stone");
            integrator.addMiningImpulse(pos, "stone");
            ReferenceIntegrator.StepResult result = integrator.step(grid, 5, 1);
            double expected = 0.042 + 0.042 * (1.0 + 1.0 * 0.12);
            eq(result.cells.get(0).externalInput, expected, "mining rate multiplier");

            double[] aspects = InputType.FORESTRY_MATURE.aspectVector();
            eq(aspects[AspectType.EXTRACTIVE.index], 0.05, "forestry extractive aspect");
            eq(aspects[AspectType.BIOLOGICAL.index], 0.03, "forestry biological aspect");
        });

        check("modal_integration_and_observation", () -> {
            ReferenceConfig cfg = config(
                "experiment.id=selftest-modal",
                "grid.width=1",
                "grid.height=1",
                "grid.loaded=all",
                "initial.materialize=loaded",
                "initial.default=0,0,0,0,0.5",
                "ticks=5",
                "integration.every=5",
                "modal.enabled=true",
                "input=5,0,0,MINING_STONE");
            List<StepRecord> records = new ArrayList<>();
            run(cfg, work.resolve("modal"), records);
            StepRecord r = recordAt(records, 1, 5);
            double expectedIntensity = 0.08 / 1.08;
            eq(r.aspectIntensityChannels[AspectType.EXTRACTIVE.index], expectedIntensity,
                "extractive intensity after one modal step");
            eq(r.aspectExposureChannels[AspectType.EXTRACTIVE.index], expectedIntensity * 0.01,
                "extractive exposure filter");
            eq(r.aspectIntensityChannels[AspectType.COMBATIVE.index], 0.0, "unused aspect stays zero");
        });

        System.out.println();
        System.out.println("SELF-TEST SUMMARY: passed=" + passed + " failed=" + failed);
        for (String failure : failures) {
            System.out.println("  FAIL " + failure);
        }
        if (failed > 0) {
            System.exit(1);
        }
    }

    // ---- helpers ----

    private static ContractVerifier.Check verify() throws IOException {
        return ContractVerifier.verify(root, ContractVerifier.defaultManifest(root));
    }

    private static ReferenceConfig config(String... lines) {
        return ReferenceConfig.parse(List.of(lines), root);
    }

    private static ReferenceRunner.Summary run(ReferenceConfig cfg, Path out,
                                               List<StepRecord> records) throws IOException {
        Files.createDirectories(out);
        try (StepCsvWriter writer = new StepCsvWriter(out.resolve("trajectory.csv"))) {
            return ReferenceRunner.run(cfg, "selftest-contract", "selftest-params", record -> {
                records.add(record);
                writer.accept(record);
            });
        }
    }

    private static String runToFile(ReferenceConfig cfg, Path out) throws IOException {
        Files.createDirectories(out);
        Path csv = out.resolve("trajectory.csv");
        try (StepCsvWriter writer = new StepCsvWriter(csv)) {
            ReferenceRunner.run(cfg, "selftest-contract", "selftest-params", writer);
        }
        return Hashing.sha256(csv);
    }

    private static StepRecord recordAt(List<StepRecord> records, long step, long tick) {
        for (StepRecord r : records) {
            if (r.integrationStep == step && r.serverTick == tick) {
                return r;
            }
        }
        throw new AssertionError("record not found: step=" + step + " tick=" + tick);
    }

    private static StepRecord recordAt(List<StepRecord> records, long step, long tick,
                                       int x, int z) {
        for (StepRecord r : records) {
            if (r.integrationStep == step && r.serverTick == tick
                && r.chunkX == x && r.chunkZ == z) {
                return r;
            }
        }
        throw new AssertionError("record not found: step=" + step + " tick=" + tick
            + " @" + x + "," + z);
    }

    private static void check(String name, Check body) {
        try {
            body.run();
            passed++;
            System.out.println("PASS " + name);
        } catch (Throwable t) {
            failed++;
            String message = name + ": " + t.getMessage();
            failures.add(message);
            System.out.println("FAIL " + message);
        }
    }

    @FunctionalInterface
    private interface Check {
        void run() throws Exception;
    }

    private static void assertTrue(String message, boolean condition) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    private static void assertEquals(String message, Object expected, Object actual) {
        if (expected == null ? actual != null : !expected.equals(actual)) {
            throw new AssertionError(message + " expected=" + expected + " actual=" + actual);
        }
    }

    private static void eq(double actual, double expected, String label) {
        double tolerance = 1e-12 * Math.max(1.0, Math.abs(expected));
        if (!Double.isFinite(actual) || Math.abs(actual - expected) > tolerance) {
            throw new AssertionError(String.format(Locale.ROOT,
                "%s expected=%.17g actual=%.17g", label, expected, actual));
        }
    }

    private static void eq(Double actual, double expected, String label) {
        if (actual == null) {
            throw new AssertionError(label + " expected=" + expected + " actual=null");
        }
        eq(actual.doubleValue(), expected, label);
    }
}

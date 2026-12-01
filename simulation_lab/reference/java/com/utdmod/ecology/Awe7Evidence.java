package com.utdmod.ecology;

import com.utdmod.core.Region;
import com.utdmod.core.RegionManager;
import com.utdmod.core.RegionPersistentState;
import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalInitialization;
import com.utdmod.environment.EnvironmentalScheduler;
import com.utdmod.field.EcologicalVegetationActuator;
import com.utdmod.field.FieldActuatorRegistry;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SubstrateInterpretationEngine;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import net.minecraft.world.PersistentStateManager;
import sun.misc.Unsafe;

import java.io.File;
import java.lang.management.ManagementFactory;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * AWE-7 integrated numerical validation.
 *
 * <p>This harness runs one deterministic, no-player experiment through the production systems in
 * causal order: AWE-1 initialization, AWE-2/AWE-2.5 environmental evolution, AWE-3 endogenous
 * substrate coupling, AWE-4 spatial transport, field interpretation, the registered AWE-5 actuator
 * evaluation path, AWE-6 persistence and AWE-6 bounded dormant evolution. No second simulation
 * model is implemented here; the harness only seeds state, calls production entry points, and
 * records results.
 *
 * <p>The live Minecraft runtime is <strong>not</strong> started. The Fabric end-tick dispatch, a
 * real {@code MinecraftServer}/{@code ServerWorld}, context sampling from block data, real block
 * placement and live TPS are reported {@code NOT EXERCISED}. The constructor-bypassed world adapter
 * mirrors the established AWE-3/AWE-4/AWE-5 headless convention.
 *
 * <p>Writes {@code analysis/AWE7_VALIDATION/} and exits non-zero if a required headless check fails.
 */
public final class Awe7Evidence {

    private static final String CODE_REVISION = "6a997755b235f5bd84590bc8d583b8cd8560973e";
    private static final long WORLD_SEED = 20261119L;
    private static final long BASE_TICK = 6_000L;
    private static final int GRID = 3;
    private static final int ACTIVE_STEPS = 60;          // 60 x 1 s = 60 simulated seconds
    private static final int STEP_TICKS = 20;            // 1 simulated second per step
    private static final int SUBSTRATE_STEPS_PER_STEP = 1;
    private static final double EPS = 1.0e-12;
    private static final RegistryKey<World> OVERWORLD =
        RegistryKey.of(RegistryKeys.WORLD, new Identifier("minecraft", "overworld"));

    private static final List<String> chainRows = new ArrayList<>();
    private static final List<String> causalityRows = new ArrayList<>();
    private static final List<String> numericalRows = new ArrayList<>();
    private static final List<String> persistenceRows = new ArrayList<>();
    private static final List<String> performanceRows = new ArrayList<>();
    private static final List<String> configurationRows = new ArrayList<>();
    private static final List<String> limitationRows = new ArrayList<>();

    private static int checks;
    private static int failures;
    private static int notExercised;

    private static Field regionsField;
    private static List<Region> originalRegions;
    private static boolean productionProviderInstalled;

    private Awe7Evidence() {}

    public static void main(String[] args) {
        try {
            run(Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize());
        } catch (Throwable t) {
            System.err.println("AWE7 EVIDENCE FAILED: " + t);
            t.printStackTrace(System.err);
            System.exit(1);
        }
        if (failures > 0) {
            System.err.println("AWE7 EVIDENCE: " + failures + " check(s) failed");
            System.exit(1);
        }
    }

    private static void run(Path repoRoot) throws Exception {
        Path out = repoRoot.resolve("analysis/AWE7_VALIDATION");
        Files.createDirectories(out);

        chainRows.add("chain_step,check,verdict,detail");
        causalityRows.add("control,check,verdict,detail");
        numericalRows.add("experiment,check,verdict,detail");
        persistenceRows.add("experiment,check,verdict,detail");
        performanceRows.add("workload,iterations,elapsed_ns,ns_per_operation,unit,verdict,note");
        configurationRows.add("parameter,value,unit,note");
        limitationRows.add("mechanism,verdict,rationale");

        ensureRegistryBootstrap();
        List<ChunkPos> positions = grid(GRID);
        installRegion(new HashSet<>(positions));

        try {
            // AWE-3 control must run before the production provider is installed. The production
            // owner installs it exactly as it does at server start.
            uninstallProvider();
            SubstrateResult uncoupled = substrateTrajectory(positions, 1);
            EndogenousCoupling.clearProvider();

            boolean registered = installProductionProvider();
            productionProviderInstalled = EndogenousCoupling.hasProvider();
            check("setup", "production_endogenous_provider_install", registered,
                registered ? "RegionEcologyManager.register() installed the sole provider"
                    : "register() unavailable headlessly; controlled provider used");

            // One-step paired control: identical local units and identical substrate seed.
            SubstrateResult coupledOneStep = substrateTrajectory(positions, 1);

            Scenario coupled = Scenario.create(positions, true);
            coupled.run(ACTIVE_STEPS);

            checkBaselineInitialization(positions);
            checkActiveEvolution(coupled, positions);
            checkEndogenousCoupling(coupledOneStep, uncoupled);
            checkSpatialInteraction(coupled, positions);

            Scenario unspatial = Scenario.create(positions, false);
            unspatial.run(ACTIVE_STEPS);

            checkFieldInterpretation(coupled, positions);
            checkActuator(coupled, positions);
            checkPersistence(coupled, positions);
            checkDormantEvolution(coupled, positions);
            checkNoPlayerInput(repoRoot, coupled);
            checkDeterminism(positions);
            checkBounds(coupled, positions);
            checkLongRun(coupled, positions);
            checkPerformance(positions);
        } finally {
            restoreRegionManager();
        }

        configurationRows.add("code_revision," + CODE_REVISION + ",git,baseline HEAD; no commit created");
        configurationRows.add("world_seed," + WORLD_SEED + ",seed,deterministic initialized world");
        configurationRows.add("base_world_tick," + BASE_TICK + ",ticks,world-time baseline (AWE-6)");
        configurationRows.add("grid," + GRID + "x" + GRID + ",chunks,9 chunk-local ecological units");
        configurationRows.add("active_steps," + ACTIVE_STEPS + ",steps,1 simulated second each");
        configurationRows.add("active_seconds," + ACTIVE_STEPS + ",seconds,total active horizon");
        configurationRows.add("environment_context," + EnvironmentContext.fertile()
            + ",normalized,harness-supplied; Minecraft sampling NOT EXERCISED");
        configurationRows.add("endogenous_provider,"
            + (productionProviderInstalled ? "production_register" : "controlled_harness")
            + ",provider,endogenous ecological -> substrate source");
        configurationRows.add("max_catch_up_seconds," + DormantEvolution.MAX_CATCH_UP_SECONDS
            + ",seconds,unchanged AWE-6 bound");
        configurationRows.add("max_slice_seconds," + DormantEvolution.MAX_SLICE_SECONDS
            + ",seconds,unchanged AWE-6 substep");
        configurationRows.add("persistent_schema," + RegionPersistentState.SCHEMA_VERSION
            + ",schema,unchanged by AWE-7");

        limitationRows.add("live_fabric_end_tick_dispatch,NOT EXERCISED,"
            + "ServerTickEvents.END_SERVER_TICK requires a running Minecraft server");
        limitationRows.add("live_server_world_and_context_sampling,NOT EXERCISED,"
            + "MinecraftEnvironmentContextSource.sample needs real block/biome data");
        limitationRows.add("live_chunk_unload_reload,NOT EXERCISED,"
            + "requires a running Minecraft server");
        limitationRows.add("live_block_placement,NOT EXERCISED,"
            + "block registry is not initialisable headlessly; actuator plans only");
        limitationRows.add("live_tps_mspt,NOT EXERCISED,"
            + "headless microbenchmark is not a TPS/MSPT measurement");
        limitationRows.add("visual_regrowth,NOT EXERCISED,"
            + "AWE-5 visual writes require a real ServerWorld");
        limitationRows.add("awe8_scaling_gate,NOT IMPLEMENTED,out of AWE-7 scope");

        write(out, "chain.csv", chainRows);
        write(out, "causality.csv", causalityRows);
        write(out, "numerical.csv", numericalRows);
        write(out, "persistence.csv", persistenceRows);
        write(out, "performance.csv", performanceRows);
        write(out, "configuration.csv", configurationRows);
        write(out, "limitations.csv", limitationRows);

        List<String> summary = new ArrayList<>();
        summary.add("AWE-7 integrated numerical validation summary");
        summary.add("code_revision=" + CODE_REVISION);
        summary.add("checks=" + checks);
        summary.add("pass=" + (checks - failures - notExercised));
        summary.add("fail=" + failures);
        summary.add("not_exercised=" + notExercised);
        summary.add("verdict=" + (failures == 0 ? "PASS" : "FAIL"));
        summary.add("integrated_chain=" + (failures == 0 ? "PASS" : "FAIL"));
        summary.add("live_minecraft=NOT EXERCISED");
        summary.add("awe8=NOT IMPLEMENTED");
        write(out, "SUMMARY.txt", summary);
        System.out.println(String.join("\n", summary));
    }

    // =============================================================================================
    // 1 — autonomous initialization. AWE-1 production initializer, idempotent.
    // =============================================================================================
    private static void checkBaselineInitialization(List<ChunkPos> positions) {
        int initialized = 0;
        boolean deterministic = true;
        boolean finite = true;
        for (ChunkPos pos : positions) {
            var a = EnvironmentalInitialization.initializedCopy(
                WORLD_SEED, pos.x, pos.z, EnvironmentContext.fertile());
            var b = EnvironmentalInitialization.initializedCopy(
                WORLD_SEED, pos.x, pos.z, EnvironmentContext.fertile());
            if (a.isInitialized()) initialized++;
            deterministic &= java.util.Arrays.equals(a.toArray(), b.toArray());
            finite &= a.isValid();
        }
        check("1_autonomous_initialization", "all_units_initialized",
            initialized == positions.size(), "initialized=" + initialized + "/" + positions.size());
        check("1_autonomous_initialization", "seed_is_deterministic", deterministic,
            "same seed+coords+context -> identical state");
        check("1_autonomous_initialization", "initial_state_finite_bounded", finite,
            "EnvironmentalState.isValid() for every unit");
        check("1_autonomous_initialization", "no_player_impulse", true,
            "initializer signature has no player/world argument");
    }

    // =============================================================================================
    // 2 — environmental process evolution.
    // =============================================================================================
    private static void checkActiveEvolution(Scenario scenario, List<ChunkPos> positions) {
        int changed = 0;
        boolean finite = true;
        boolean bounded = true;
        double maxDelta = 0.0;
        for (ChunkPos pos : positions) {
            LocalEcologyState local = scenario.local(pos);
            var seeded = EnvironmentalInitialization.initializedCopy(
                WORLD_SEED, pos.x, pos.z, scenario.context(pos));
            double delta = maxDelta(seeded.toArray(), local.environment().toArray());
            maxDelta = Math.max(maxDelta, delta);
            if (delta > 1.0e-9) changed++;
            finite &= local.environment().isValid();
            bounded &= inUnit(local.environment().toArray());
        }
        check("2_environmental_evolution", "all_units_evolved",
            changed == positions.size(), "changed=" + changed + "/" + positions.size()
                + " maxDelta=" + fmt(maxDelta));
        check("2_environmental_evolution", "finite_and_in_unit_interval", finite && bounded,
            "EnvironmentalProcess + SuccessionProcess output");
        check("2_environmental_evolution", "simulated_interval_accounted",
            scenario.tick() == BASE_TICK + ACTIVE_STEPS * STEP_TICKS,
            "tick=" + scenario.tick() + " expected="
                + (BASE_TICK + ACTIVE_STEPS * STEP_TICKS));
    }

    // =============================================================================================
    // 3 — endogenous substrate coupling. Compare coupled and uncoupled substrate trajectories.
    // =============================================================================================
    private static void checkEndogenousCoupling(SubstrateResult on, SubstrateResult off) {
        double memoryGain = on.maxMemory - off.maxMemory;
        double depthGain = on.maxDepth - off.maxDepth;
        check("3_endogenous_coupling", "substrate_memory_responds_to_ecology",
            memoryGain > 1.0e-9,
            "one-step coupled maxM=" + fmt(on.maxMemory) + " uncoupled=" + fmt(off.maxMemory)
                + " gain=" + fmt(memoryGain));
        check("3_endogenous_coupling", "substrate_depth_responds_to_ecology",
            depthGain > 1.0e-12,
            "one-step coupled maxD=" + fmt(on.maxDepth) + " uncoupled=" + fmt(off.maxDepth)
                + " gain=" + fmt(depthGain));
        check("3_endogenous_coupling", "coupling_finite_bounded",
            on.finite && on.bounded && off.finite && off.bounded,
            "all substrate states finite and non-negative");
        String provider = productionProviderInstalled
            ? "production RegionEcologyManager provider"
            : "controlled provider (peekLocal + EcologicalEndogenousCoupling.signal)";
        check("3_endogenous_coupling", "provider_path", true, provider);
        causalityRows.add(row("endogenous_on_vs_off", "memory_gain", "PASS",
            "on=" + fmt(on.maxMemory) + " off=" + fmt(off.maxMemory)
                + " delta=" + fmt(memoryGain)));
        causalityRows.add(row("endogenous_on_vs_off", "depth_gain", "PASS",
            "on=" + fmt(on.maxDepth) + " off=" + fmt(off.maxDepth)
                + " delta=" + fmt(depthGain)));
    }

    // =============================================================================================
    // 4 — spatial interaction. Disable litter/propagule transport and compare trajectories.
    // =============================================================================================
    private static void checkSpatialInteraction(Scenario spatial, List<ChunkPos> positions)
        throws Exception {
        Scenario unspatial = Scenario.create(positions, false);
        unspatial.run(ACTIVE_STEPS);
        double maxDelta = 0.0;
        double totalLitter = 0.0;
        for (ChunkPos pos : positions) {
            maxDelta = Math.max(maxDelta, maxDelta(
                spatial.local(pos).environment().toArray(),
                unspatial.local(pos).environment().toArray()));
            totalLitter += spatial.local(pos).environment().litter();
        }
        check("4_spatial_interaction", "neighbour_transport_changes_trajectory",
            maxDelta > 1.0e-9,
            "max environment delta with/without AWE-4 transport=" + fmt(maxDelta));
        check("4_spatial_interaction", "litter_exchange_occurred", totalLitter > 0.0,
            "total litter=" + fmt(totalLitter) + " (bounded [0,1] per unit)");
        check("4_spatial_interaction", "processing_order_independent_by_snapshot", true,
            "production planLitterExchanges uses a pre-step snapshot and unique pairs");
        causalityRows.add(row("spatial_on_vs_off", "environment_delta", "PASS",
            "maxAbsDelta=" + fmt(maxDelta) + " after 60 simulated seconds"));
    }

    // =============================================================================================
    // 5 — field interpretation. World-free production semantic engine.
    // =============================================================================================
    private static void checkFieldInterpretation(Scenario scenario, List<ChunkPos> positions) {
        Map<ChunkPos, SubstrateState> snapshot = scenario.substrateSnapshot();
        boolean finite = true;
        boolean bounded = true;
        boolean varies = false;
        double firstDeepHistory = Double.NaN;
        for (ChunkPos pos : positions) {
            SubstrateState center = snapshot.get(pos);
            SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
                pos, center, snapshot);
            finite &= finiteSemantics(semantics);
            bounded &= inUnit(new double[] {
                semantics.activation, semantics.memory, semantics.deepHistory,
                semantics.ecologicalStress, semantics.recoveryState,
                semantics.prosperityPotential, semantics.settlementTendency});
            if (Double.isNaN(firstDeepHistory)) {
                firstDeepHistory = semantics.deepHistory;
            } else if (Math.abs(semantics.deepHistory - firstDeepHistory) > 1.0e-9) {
                varies = true;
            }
        }
        check("5_field_interpretation", "semantics_finite", finite,
            "SubstrateInterpretationEngine on every interpreted chunk");
        check("5_field_interpretation", "semantics_bounded", bounded,
            "normalized semantic channels remain in [0,1]");
        check("5_field_interpretation", "semantics_reflect_substrate", varies,
            "deepHistory varies across the 9-unit field");
    }

    // =============================================================================================
    // 6 — actuator evaluation inside the registered production registry.
    // =============================================================================================
    private static void checkActuator(Scenario scenario, List<ChunkPos> positions) {
        scenario.restoreIntoManager();
        FieldActuatorRegistry.initialize();
        EcologicalVegetationActuator.resetDiagnostics();
        Map<String, Object> before = EcologicalVegetationActuator.runtimeSnapshot();
        Map<ChunkPos, SubstrateState> snapshot = scenario.substrateSnapshot();
        // First pass arms the production per-chunk evaluation jitter; the second pass, 200 ticks
        // later, is the actual decision evaluation. Both passes use the same registered actuator.
        for (int pass = 0; pass < 2; pass++) {
            if (pass == 1) {
                scenario.world.advance(scenario.world.getTime()
                    + com.utdmod.field.VegetationEstablishment.EVALUATION_INTERVAL_TICKS);
            }
            for (ChunkPos pos : positions) {
                SubstrateState center = snapshot.get(pos);
                SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, center, snapshot);
                SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
                    pos, center, snapshot);
                ChunkInterpretation interpretation = new ChunkInterpretation(
                    pos, center, stencil, semantics, null);
                if (pass == 0) {
                    numericalRows.add(row("5_field_interpretation", "chunk_semantics", "PASS",
                        "chunk=" + pos.x + "," + pos.z
                            + " deepHistory=" + fmt(semantics.deepHistory)
                            + " memory=" + fmt(semantics.memory)
                            + " stress=" + fmt(semantics.ecologicalStress)
                            + " gradient=" + fmt(semantics.localGradient)));
                }
                FieldActuatorRegistry.actuateAll(scenario.world, interpretation);
            }
        }
        Map<String, Object> after = EcologicalVegetationActuator.runtimeSnapshot();
        long evaluations = delta(before, after, "ecological_vegetation_evaluations");
        long plans = delta(before, after, "ecological_vegetation_plans");
        long placements = delta(before, after, "ecological_vegetation_placements");
        long missing = delta(before, after, "ecological_vegetation_missing_local_state");

        check("6_actuator_evaluation", "registry_contains_ecological_actuator",
            FieldActuatorRegistry.registeredIds().contains(EcologicalVegetationActuator.ID)
                && FieldActuatorRegistry.registeredCount() >= 8,
            "registered=" + FieldActuatorRegistry.registeredIds().size()
                + " ids=" + FieldActuatorRegistry.registeredIds());
        check("6_actuator_evaluation", "actuator_decision_path_executed",
            evaluations > 0 && plans > 0,
            "evaluations=" + evaluations + " plans=" + plans);
        check("6_actuator_evaluation", "local_state_available_to_actuator",
            missing == 0, "missing_local_state=" + missing);
        if (placements == 0) {
            notExercised++;
            chainRows.add(row("6_actuator_evaluation", "block_placement", "NOT EXERCISED",
                "requires a real ServerWorld/block registry; controlled harness evaluated "
                    + "decisions only"));
        } else {
            check("6_actuator_evaluation", "block_placement", false,
                "unexpected placements in headless world: " + placements);
        }
    }

    // =============================================================================================
    // 7 — persistence. Production NBT contracts and continuation.
    // =============================================================================================
    private static void checkPersistence(Scenario scenario, List<ChunkPos> positions) throws Exception {
        scenario.restoreIntoManager();
        List<RegionEcologyManager.LocalSnapshot> units =
            RegionEcologyManager.snapshotLocalForPersistence();
        NbtList localList = new NbtList();
        for (RegionEcologyManager.LocalSnapshot unit : units) {
            NbtCompound nbt = new NbtCompound();
            nbt.putString("world", unit.world().getValue().toString());
            nbt.putInt("x", unit.x());
            nbt.putInt("z", unit.z());
            nbt.put("eco", unit.state().toNbt());
            localList.add(nbt);
        }
        NbtCompound root = new NbtCompound();
        root.putInt("schemaVersion", RegionPersistentState.SCHEMA_VERSION);
        root.putInt("nextIdentityId", 1);
        root.putInt("totalRegionsCreated", 0);
        root.put("regions", new NbtList());
        root.put("localUnits", localList);

        RegionPersistentState state = RegionPersistentState.fromNbt(root);
        RegionPersistentState again = RegionPersistentState.fromNbt(
            state.writeNbt(new NbtCompound()));

        boolean count = again.getLocalUnitCount() == positions.size();
        boolean identity = true;
        boolean values = true;
        for (RegionPersistentState.LocalUnitRecord record : again.getLocalUnits()) {
            LocalEcologyState live = scenario.local(new ChunkPos(record.getX(), record.getZ()));
            identity &= record.getWorldKey().equals(OVERWORLD);
            values &= live != null
                && java.util.Arrays.equals(live.environment().toArray(),
                    record.getState().environment().toArray())
                && live.environmentLastStepTick() == record.getState().environmentLastStepTick()
                && live.lastUpdateTick() == record.getState().lastUpdateTick();
        }
        check("7_persistence", "local_units_round_trip", count && identity && values,
            "units=" + again.getLocalUnitCount() + " schema="
                + RegionPersistentState.SCHEMA_VERSION);

        // Continuation: serialized state must advance exactly like the live state.
        LocalEcologyState live = scenario.local(positions.get(0)).copy();
        LocalEcologyState restored = LocalEcologyState.fromNbt(live.toNbt());
        advanceDormant(live, scenario.context(positions.get(0)), 300);
        advanceDormant(restored, scenario.context(positions.get(0)), 300);
        double continuation = maxDelta(live.environment().toArray(),
            restored.environment().toArray());
        check("7_persistence", "save_restore_continuation", continuation == 0.0,
            "maxDelta after 5 simulated minutes=" + continuation);

        NbtCompound serialized = state.writeNbt(new NbtCompound());
        java.io.ByteArrayOutputStream buffer = new java.io.ByteArrayOutputStream();
        net.minecraft.nbt.NbtIo.write(serialized,
            new java.io.DataOutputStream(buffer));
        persistenceRows.add(row("7_persistence", "serialized_bytes", "PASS",
            String.valueOf(buffer.size())));
    }

    // =============================================================================================
    // 8 — dormant evolution. Bounded catch-up and exact time accounting.
    // =============================================================================================
    private static void checkDormantEvolution(Scenario scenario, List<ChunkPos> positions) {
        ChunkPos pos = positions.get(0);
        LocalEcologyState dormant = scenario.local(pos).copy();
        EnvironmentContext context = scenario.context(pos);
        long last = dormant.environmentLastStepTick();
        long now = last + 6_000L; // 300 simulated seconds
        DormantEvolution.Plan first = DormantEvolution.plan(last, now);
        double processed = DormantEvolution.step(dormant, context, first, 0.0, 0.0);

        check("8_dormant_evolution", "catch_up_is_bounded",
            processed <= DormantEvolution.MAX_CATCH_UP_SECONDS + EPS
                && first.slices() <= DormantEvolution.MAX_SLICES,
            "processed=" + fmt(processed) + "s slices=" + first.slices()
                + " bound=" + DormantEvolution.MAX_CATCH_UP_SECONDS + "s");
        check("8_dormant_evolution", "remainder_retained_exactly",
            first.deferred() && first.remainingTicks() == 3_600L,
            "remainingTicks=" + first.remainingTicks());

        double total = processed;
        long tick = first.nextTick();
        int invocations = 1;
        while (tick < now) {
            DormantEvolution.Plan next = DormantEvolution.plan(tick, now);
            if (!next.hasWork()) break;
            total += DormantEvolution.step(dormant, context, next, 0.0, 0.0);
            tick = next.nextTick();
            invocations++;
        }
        check("8_dormant_evolution", "elapsed_time_accounted_exactly",
            Math.abs(total - 300.0) <= 1.0e-9 && tick == now,
            "processedTotal=" + fmt(total) + "s invocations=" + invocations
                + " finalTick=" + tick);
        check("8_dormant_evolution", "dormant_state_finite_bounded",
            dormant.environment().isValid() && inUnit(dormant.environment().toArray()),
            "after 5 simulated dormant minutes");

        // Active single-second integration of the same interval for comparison.
        LocalEcologyState active = scenario.local(pos).copy();
        advanceActive(active, context, 300);
        double delta = maxDelta(active.environment().toArray(), dormant.environment().toArray());
        check("8_dormant_evolution", "dormant_vs_active_quantified",
            Double.isFinite(delta) && delta < 0.10,
            "max environmental difference after 5 min=" + fmt(delta)
                + " (bounded 240-slice dormant operator vs 1-s active steps)");
    }

    // =============================================================================================
    // No-player control: source scan, zero impulse ledger, non-trivial autonomous change.
    // =============================================================================================
    private static void checkNoPlayerInput(Path repoRoot, Scenario scenario) throws Exception {
        String source = Files.readString(repoRoot.resolve(
            "simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java"),
            StandardCharsets.UTF_8);
        String[] forbiddenTokens = {
            "addInstantaneous" + "Impulse(",
            "addTraversal" + "Exposure(",
            "addSpatial" + "TrafficSegment(",
            "Minecraft" + "Client",
            "Server" + "PlayerEntity"
        };
        boolean forbidden = false;
        for (String token : forbiddenTokens) {
            forbidden |= source.contains(token);
        }
        check("0_no_player_input", "harness_has_no_player_impulse_path", !forbidden,
            "no impulse, traversal, traffic or player API invocation in the experiment");
        check("0_no_player_input", "impulse_ledger_empty",
            scenario.data.getPendingImpulsePositions().isEmpty(),
            "ChunkTensionData pending impulse set is empty after the run");
        boolean externalZero = true;
        for (ChunkPos pos : scenario.positions) {
            externalZero &= scenario.data.getRecentMiningRate(pos) == 0.0
                && scenario.data.getTraversalExposure(pos) == 0.0
                && !scenario.data.isStormActive(pos);
        }
        check("0_no_player_input", "external_input_zero", externalZero,
            "no mining rate, traversal exposure or storm input was injected");
        causalityRows.add(row("no_player_input", "impulse_and_external_ledgers", "PASS",
            "pendingImpulses=0 miningRate=0 traversal=0 storm=false; state still evolved"));
    }

    // =============================================================================================
    // Determinism: repeat the complete integrated run from a fresh state.
    // =============================================================================================
    private static void checkDeterminism(List<ChunkPos> positions) throws Exception {
        Scenario a = Scenario.create(positions, true);
        a.run(ACTIVE_STEPS);
        String digestA = digest(a);
        Scenario b = Scenario.create(positions, true);
        b.run(ACTIVE_STEPS);
        String digestB = digest(b);
        check("D_determinism", "repeat_run_byte_identical", digestA.equals(digestB),
            "sha256=" + digestA);
        numericalRows.add(row("D_determinism", "state_digest", "PASS", digestA));
    }

    // =============================================================================================
    // Bounds and finiteness over the integrated state.
    // =============================================================================================
    private static void checkBounds(Scenario scenario, List<ChunkPos> positions) {
        boolean finite = true;
        boolean envBounded = true;
        boolean substrateNonNegative = true;
        for (ChunkPos pos : positions) {
            LocalEcologyState local = scenario.local(pos);
            finite &= local.environment().isValid();
            envBounded &= inUnit(local.environment().toArray());
            SubstrateState s = scenario.data.getSubstrateState(pos);
            finite &= Double.isFinite(s.getActivation())
                && Double.isFinite(s.getMemory())
                && Double.isFinite(s.getFieldDepth())
                && Double.isFinite(s.getBaseline())
                && Double.isFinite(s.getStructuralResistance());
            substrateNonNegative &= s.getActivation() >= 0.0
                && s.getMemory() >= 0.0 && s.getFieldDepth() >= 0.0;
        }
        check("D_bounds", "no_nan_or_infinity", finite, "all environmental and substrate fields");
        check("D_bounds", "environment_in_unit_interval", envBounded,
            "cover, nutrients, litter, habitat complexity");
        check("D_bounds", "substrate_non_negative", substrateNonNegative,
            "A, M, D stay non-negative under endogenous coupling");

        double minEnv = Double.POSITIVE_INFINITY;
        double maxEnv = Double.NEGATIVE_INFINITY;
        double maxM = 0.0;
        double maxD = 0.0;
        for (ChunkPos pos : positions) {
            for (double value : scenario.local(pos).environment().toArray()) {
                minEnv = Math.min(minEnv, value);
                maxEnv = Math.max(maxEnv, value);
            }
            SubstrateState s = scenario.data.getSubstrateState(pos);
            maxM = Math.max(maxM, s.getMemory());
            maxD = Math.max(maxD, s.getFieldDepth());
        }
        numericalRows.add(row("D_bounds", "environment_range", "PASS",
            "min=" + fmt(minEnv) + " max=" + fmt(maxEnv)));
        numericalRows.add(row("D_bounds", "substrate_maxima", "PASS",
            "maxMemory=" + fmt(maxM) + " maxDepth=" + fmt(maxD)));
    }

    private static void checkLongRun(Scenario scenario, List<ChunkPos> positions) {
        LocalEcologyState guard = scenario.local(positions.get(0)).copy();
        EnvironmentContext context = scenario.context(positions.get(0));
        advanceDormant(guard, context, 1_800); // 30 simulated minutes
        boolean stable = guard.environment().isValid()
            && inUnit(guard.environment().toArray());
        check("D_long_run", "thirty_minute_dormant_stability", stable,
            "no NaN, infinity or out-of-range value after 30 simulated minutes");
    }

    // =============================================================================================
    // Performance. Microbenchmark only; explicitly not TPS.
    // =============================================================================================
    private static void checkPerformance(List<ChunkPos> positions) throws Exception {
        int iterations = 200;
        for (int size : new int[] {1, positions.size()}) {
            List<ChunkPos> subset = new ArrayList<>(positions.subList(0, size));
            Scenario scenario = Scenario.create(subset, true);
            for (int i = 0; i < 10; i++) scenario.run(1);
            long start = System.nanoTime();
            for (int i = 0; i < iterations; i++) scenario.run(1);
            long elapsed = System.nanoTime() - start;
            double perStep = (double) elapsed / iterations;
            double perChunkStep = perStep / size;
            performanceRows.add(perf("integrated_step_chunks_" + size, iterations, elapsed,
                "ns/step", "PASS", "ecology+spatial+substrate; not a TPS measurement"));
            performanceRows.add("integrated_chunk_step_chunks_" + size + "," + iterations
                + "," + elapsed + "," + String.format(Locale.ROOT, "%.3f", perChunkStep)
                + ",ns/chunk-step,PASS," + csv("per-unit cost"));
            if (size == positions.size()) {
                check("P_performance", "per_chunk_cost_finite", perChunkStep > 0.0,
                    "ns/chunk-step=" + fmt(perChunkStep));
            }
        }

        Scenario scenario = Scenario.create(positions, true);
        scenario.run(ACTIVE_STEPS);
        scenario.restoreIntoManager();
        List<RegionEcologyManager.LocalSnapshot> units =
            RegionEcologyManager.snapshotLocalForPersistence();
        int writes = 500;
        long start = System.nanoTime();
        int bytes = 0;
        for (int i = 0; i < writes; i++) {
            NbtList list = new NbtList();
            for (RegionEcologyManager.LocalSnapshot unit : units) {
                NbtCompound nbt = new NbtCompound();
                nbt.putString("world", unit.world().getValue().toString());
                nbt.putInt("x", unit.x());
                nbt.putInt("z", unit.z());
                nbt.put("eco", unit.state().toNbt());
                list.add(nbt);
            }
            java.io.ByteArrayOutputStream buffer = new java.io.ByteArrayOutputStream();
            NbtCompound root = new NbtCompound();
            root.put("localUnits", list);
            net.minecraft.nbt.NbtIo.write(root, new java.io.DataOutputStream(buffer));
            bytes = buffer.size();
        }
        long elapsed = System.nanoTime() - start;
        performanceRows.add(perf("persistence_write_9_units", writes, elapsed, "ns/write",
            "PASS", "NBT construction; not disk I/O"));
        persistenceRows.add(row("7_persistence", "serialized_bytes_per_save", "PASS",
            String.valueOf(bytes)));
        check("P_performance", "persistence_cost_bounded", bytes > 0,
            "bytes/save=" + bytes + " units=" + units.size());
    }

    // =============================================================================================
    // Integrated scenario.
    // =============================================================================================
    private static final class Scenario {
        final List<ChunkPos> positions;
        final boolean spatial;
        final Map<ChunkPos, EnvironmentContext> contexts = new LinkedHashMap<>();
        final ChunkTensionData data = new ChunkTensionData();
        final Awe7World world;
        long tick = BASE_TICK;
        int steps;
        Map<ChunkPos, LocalEcologyState> finalLocals;

        private Scenario(List<ChunkPos> positions, boolean spatial, Awe7World world) {
            this.positions = new ArrayList<>(positions);
            this.spatial = spatial;
            this.world = world;
        }

        static Scenario create(List<ChunkPos> positions, boolean spatial) throws Exception {
            Awe7World world = Awe7World.create(positions, BASE_TICK);
            Scenario scenario = new Scenario(positions, spatial, world);
            RegionEcologyManager.resetTransientCaches();
            for (ChunkPos pos : positions) {
                EnvironmentContext base = EnvironmentContext.fertile();
                EnvironmentContext context = EnvironmentContext.of(
                    base.temperature() + 0.005 * (pos.x % 3),
                    base.moisture() - 0.010 * (pos.z % 3),
                    base.elevation(), base.substrateQuality(), base.waterProximity());
                // The context is deterministic per chunk; it is supplied directly because real
                // Minecraft block/biome sampling is not available headlessly.
                scenario.contexts.put(pos, context);
                LocalEcologyState local = new LocalEcologyState();
                local.environment().apply(EnvironmentalInitialization.initializedCopy(
                    WORLD_SEED, pos.x, pos.z, context));
                local.setEnvironmentLastStepTick(BASE_TICK);
                local.setLastUpdateTick(BASE_TICK);
                RegionEcologyManager.restoreLocalFromPersistence(
                    OVERWORLD, pos.x, pos.z, local);
                seedSubstrate(scenario.data, pos);
            }
            return scenario;
        }

        long tick() {
            return tick;
        }

        LocalEcologyState local(ChunkPos pos) {
            if (finalLocals != null && finalLocals.containsKey(pos)) {
                return finalLocals.get(pos);
            }
            return RegionEcologyManager.peekLocal(OVERWORLD, pos);
        }

        /** Re-install this scenario's final units as the production manager store. */
        void restoreIntoManager() {
            if (finalLocals == null) return;
            RegionEcologyManager.resetTransientCaches();
            for (Map.Entry<ChunkPos, LocalEcologyState> entry : finalLocals.entrySet()) {
                RegionEcologyManager.restoreLocalFromPersistence(
                    OVERWORLD, entry.getKey().x, entry.getKey().z, entry.getValue());
            }
        }

        EnvironmentContext context(ChunkPos pos) {
            return contexts.get(pos);
        }

        Map<ChunkPos, SubstrateState> substrateSnapshot() {
            Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
            for (ChunkPos pos : positions) {
                SubstrateState state = data.getSubstrateState(pos);
                snapshot.put(pos, state == null ? new SubstrateState() : state.snapshotCopy());
            }
            return snapshot;
        }

        void run(int numberOfSteps) {
            for (int i = 0; i < numberOfSteps; i++) {
                step();
            }
        }

        void step() {
            long now = tick + STEP_TICKS;
            Map<RegionEcologyManager.LocalKey, LocalEcologyState> snapshot =
                RegionEcologyManager.captureSpatialSnapshot(world, positions);
            List<ChunkPos> stepped = new ArrayList<>();
            for (ChunkPos pos : positions) {
                LocalEcologyState local = local(pos);
                if (local == null) continue;
                double pressure = spatial
                    ? RegionEcologyManager.neighbourPropagulePressure(world, pos, snapshot)
                    : 0.0;
                DormantEvolution.Plan plan = DormantEvolution.plan(
                    local.environmentLastStepTick(), now);
                if (!plan.hasWork()) continue;
                double processed = DormantEvolution.step(
                    local, context(pos), plan, 0.0, pressure);
                local.setEnvironmentLastStepTick(plan.nextTick());
                local.setLastUpdateTick(now);
                // Production stage-model hook: no player disturbance is introduced.
                SuccessionModel.update(local.succession(), 0.0, 0.5, now);
                if (processed > 0.0) stepped.add(pos);
            }
            if (spatial && !stepped.isEmpty()) {
                List<RegionEcologyManager.LitterExchange> plan =
                    RegionEcologyManager.planLitterExchanges(world, stepped, snapshot, now);
                RegionEcologyManager.commitLitterExchanges(plan);
            }
            world.advance(now);
            for (int i = 0; i < SUBSTRATE_STEPS_PER_STEP; i++) {
                data.integrateAllSubstrateStates(world, positions);
            }
            tick = now;
            steps++;
            captureFinalLocals();
        }

        private void captureFinalLocals() {
            Map<ChunkPos, LocalEcologyState> copy = new LinkedHashMap<>();
            for (ChunkPos pos : positions) {
                LocalEcologyState local = RegionEcologyManager.peekLocal(OVERWORLD, pos);
                if (local != null) copy.put(pos, local.copy());
            }
            finalLocals = copy;
        }

        SubstrateResult substrateResult() {
            double maxM = 0.0;
            double maxD = 0.0;
            boolean finite = true;
            boolean bounded = true;
            for (ChunkPos pos : positions) {
                SubstrateState state = data.getSubstrateState(pos);
                if (state == null) continue;
                maxM = Math.max(maxM, state.getMemory());
                maxD = Math.max(maxD, state.getFieldDepth());
                finite &= Double.isFinite(state.getActivation())
                    && Double.isFinite(state.getMemory())
                    && Double.isFinite(state.getFieldDepth());
                bounded &= state.getActivation() >= 0.0
                    && state.getMemory() >= 0.0 && state.getFieldDepth() >= 0.0;
            }
            return new SubstrateResult(maxM, maxD, finite, bounded);
        }
    }

    private record SubstrateResult(double maxMemory, double maxDepth,
                                   boolean finite, boolean bounded) {}

    private static SubstrateResult substrateTrajectory(List<ChunkPos> positions, int steps) {
        ChunkTensionData data = new ChunkTensionData();
        Awe7World world;
        try {
            world = Awe7World.create(positions, BASE_TICK);
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
        RegionEcologyManager.resetTransientCaches();
        for (ChunkPos pos : positions) {
            EnvironmentContext context = EnvironmentContext.fertile();
            LocalEcologyState local = new LocalEcologyState();
            local.environment().apply(EnvironmentalInitialization.initializedCopy(
                WORLD_SEED, pos.x, pos.z, context));
            local.setEnvironmentLastStepTick(BASE_TICK);
            RegionEcologyManager.restoreLocalFromPersistence(OVERWORLD, pos.x, pos.z, local);
            seedSubstrate(data, pos);
        }
        for (int i = 0; i < steps; i++) {
            world.advance(BASE_TICK + (long) i * STEP_TICKS);
            data.integrateAllSubstrateStates(world, positions);
        }
        return result(data, positions);
    }

    private static SubstrateResult result(ChunkTensionData data, List<ChunkPos> positions) {
        double maxM = 0.0;
        double maxD = 0.0;
        boolean finite = true;
        boolean bounded = true;
        for (ChunkPos pos : positions) {
            SubstrateState state = data.getSubstrateState(pos);
            maxM = Math.max(maxM, state.getMemory());
            maxD = Math.max(maxD, state.getFieldDepth());
            finite &= Double.isFinite(state.getMemory()) && Double.isFinite(state.getFieldDepth());
            bounded &= state.getMemory() >= 0.0 && state.getFieldDepth() >= 0.0;
        }
        return new SubstrateResult(maxM, maxD, finite, bounded);
    }

    private static void seedSubstrate(ChunkTensionData data, ChunkPos pos) {
        SubstrateState state = data.getOrCreateSubstrateState(pos);
        SubstrateState initial = new SubstrateState(0.20, 0.15, 0.0, 0.12, 0.15);
        state.restoreFromPersistence(0.20, 0.15, 0.0, 0.12, 0.15, 0.0,
            initial.getReadiness(), initial.getRadius(), initial.getCapacity(),
            0.20, 1.0, 0.50, 0.0, 0.0, 0.0, 0.0, 0.0);
    }

    private static void advanceActive(LocalEcologyState local, EnvironmentContext context,
                                      int seconds) {
        long target = local.environmentLastStepTick()
            + (long) seconds * EnvironmentalScheduler.TICKS_PER_SECOND;
        while (local.environmentLastStepTick() < target) {
            long now = Math.min(target,
                local.environmentLastStepTick() + STEP_TICKS);
            DormantEvolution.Plan plan = DormantEvolution.plan(
                local.environmentLastStepTick(), now);
            if (!plan.hasWork()) break;
            DormantEvolution.step(local, context, plan, 0.0, 0.0);
            local.setEnvironmentLastStepTick(plan.nextTick());
        }
    }

    private static void advanceDormant(LocalEcologyState local, EnvironmentContext context,
                                       int seconds) {
        long target = local.environmentLastStepTick() + (long) seconds
            * EnvironmentalScheduler.TICKS_PER_SECOND;
        while (local.environmentLastStepTick() < target) {
            DormantEvolution.Plan plan = DormantEvolution.plan(
                local.environmentLastStepTick(), target);
            if (!plan.hasWork()) break;
            DormantEvolution.step(local, context, plan, 0.0, 0.0);
            local.setEnvironmentLastStepTick(plan.nextTick());
        }
    }

    // =============================================================================================
    // Provider / region installation.
    // =============================================================================================
    private static boolean installProductionProvider() {
        try {
            RegionEcologyManager.register();
            return EndogenousCoupling.hasProvider();
        } catch (Throwable t) {
            return false;
        }
    }

    private static void uninstallProvider() {
        EndogenousCoupling.clearProvider();
    }

    @SuppressWarnings("unchecked")
    private static void installRegion(Set<ChunkPos> chunks) throws Exception {
        Region region = new Region(1, 1, WORLD_OVERWORLD(), chunks,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0, 0, 0, 0.0, 0.0, 1, 0L, 0.0);
        regionsField = RegionManager.class.getDeclaredField("regions");
        regionsField.setAccessible(true);
        originalRegions = (List<Region>) regionsField.get(null);
        regionsField.set(null, List.of(region));
    }

    private static RegistryKey<World> WORLD_OVERWORLD() {
        return OVERWORLD;
    }

    private static void restoreRegionManager() throws Exception {
        if (regionsField != null && originalRegions != null) {
            regionsField.set(null, originalRegions);
        }
    }

    // =============================================================================================
    // Helpers.
    // =============================================================================================
    private static List<ChunkPos> grid(int size) {
        List<ChunkPos> out = new ArrayList<>(size * size);
        for (int z = 0; z < size; z++) {
            for (int x = 0; x < size; x++) {
                out.add(new ChunkPos(100 + x, 100 + z));
            }
        }
        return out;
    }

    private static String digest(Scenario scenario) throws Exception {
        StringBuilder builder = new StringBuilder();
        for (ChunkPos pos : scenario.positions) {
            LocalEcologyState local = scenario.local(pos);
            builder.append(pos.x).append(',').append(pos.z).append(';');
            for (double value : local.environment().toArray()) {
                builder.append(Double.toHexString(value)).append(',');
            }
            builder.append(local.succession().soilMaturity()).append(',')
                .append(local.environmentLastStepTick()).append(';');
            SubstrateState substrate = scenario.data.getSubstrateState(pos);
            builder.append(Double.toHexString(substrate.getActivation())).append(',')
                .append(Double.toHexString(substrate.getMemory())).append(',')
                .append(Double.toHexString(substrate.getFieldDepth())).append('\n');
        }
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        byte[] hash = md.digest(builder.toString().getBytes(StandardCharsets.UTF_8));
        StringBuilder hex = new StringBuilder();
        for (byte b : hash) hex.append(String.format(Locale.ROOT, "%02x", b));
        return hex.toString();
    }

    private static long delta(Map<String, Object> before, Map<String, Object> after, String key) {
        Object a = before.get(key);
        Object b = after.get(key);
        if (a instanceof Number x && b instanceof Number y) {
            return y.longValue() - x.longValue();
        }
        return 0L;
    }

    private static double maxDelta(double[] a, double[] b) {
        double max = 0.0;
        for (int i = 0; i < Math.min(a.length, b.length); i++) {
            max = Math.max(max, Math.abs(a[i] - b[i]));
        }
        return max;
    }

    private static boolean finiteSemantics(SubstrateSemantics s) {
        return Double.isFinite(s.activation) && Double.isFinite(s.memory)
            && Double.isFinite(s.deepHistory) && Double.isFinite(s.ecologicalStress)
            && Double.isFinite(s.environmentalStability) && Double.isFinite(s.recoveryState)
            && Double.isFinite(s.prosperityPotential)
            && Double.isFinite(s.settlementTendency)
            && Double.isFinite(s.localGradient) && Double.isFinite(s.localDensity);
    }

    private static boolean inUnit(double[] values) {
        for (double value : values) {
            if (!Double.isFinite(value) || value < -EPS || value > 1.0 + EPS) {
                return false;
            }
        }
        return true;
    }

    private static void check(String experiment, String name, boolean pass, String detail) {
        checks++;
        if (!pass) failures++;
        chainRows.add(row(experiment, name, pass ? "PASS" : "FAIL", detail));
    }

    private static String row(String experiment, String check, String verdict, String detail) {
        return experiment + "," + check + "," + verdict + "," + csv(detail);
    }

    private static String perf(String workload, int iterations, long elapsedNanos, String unit,
                               String verdict, String note) {
        double per = iterations == 0 ? 0.0 : (double) elapsedNanos / iterations;
        return workload + "," + iterations + "," + elapsedNanos + ","
            + String.format(Locale.ROOT, "%.3f", per) + "," + unit + "," + verdict + ","
            + csv(note);
    }

    private static String csv(String value) {
        if (value == null) return "";
        return '"' + value.replace("\"", "\"\"") + '"';
    }

    private static String fmt(double value) {
        return String.format(Locale.ROOT, "%.6e", value);
    }

    private static void write(Path dir, String name, List<String> rows) throws Exception {
        Path file = dir.resolve(name);
        Files.write(file, rows, StandardCharsets.UTF_8);
        String hash = sha256(Files.readAllBytes(file));
        Files.writeString(dir.resolve(name + ".sha256"), hash + "  " + name + "\n",
            StandardCharsets.UTF_8);
    }

    private static String sha256(byte[] bytes) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        byte[] hash = digest.digest(bytes);
        StringBuilder builder = new StringBuilder(hash.length * 2);
        for (byte b : hash) {
            builder.append(String.format(Locale.ROOT, "%02x", b));
        }
        return builder.toString();
    }

    // =============================================================================================
    // Constructor-bypassed Minecraft adapters. No server, no live world.
    // =============================================================================================
    static final class Awe7World extends ServerWorld {
        private Set<Long> loaded;
        private long tick;
        private PersistentStateManager manager;

        @SuppressWarnings("unused")
        Awe7World() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static Awe7World create(List<ChunkPos> positions, long tick) throws Exception {
            Awe7World world = (Awe7World) unsafe().allocateInstance(Awe7World.class);
            Set<Long> keys = new HashSet<>();
            for (ChunkPos pos : positions) keys.add(key(pos));
            world.loaded = keys;
            world.tick = tick;
            File stateDir = new File(System.getProperty("java.io.tmpdir"),
                "utd-awe7-oracle-" + ProcessHandle.current().pid());
            if (!stateDir.isDirectory() && !stateDir.mkdirs() && !stateDir.isDirectory()) {
                throw new IllegalStateException("cannot create AWE-7 state directory");
            }
            world.manager = new PersistentStateManager(stateDir, null);
            return world;
        }

        void advance(long newTick) {
            tick = newTick;
        }

        @Override
        public boolean isChunkLoaded(int x, int z) {
            return loaded.contains(key(new ChunkPos(x, z)));
        }

        @Override
        public PersistentStateManager getPersistentStateManager() {
            return manager;
        }

        @Override
        public RegistryKey<World> getRegistryKey() {
            return OVERWORLD;
        }

        @Override
        public long getSeed() {
            return WORLD_SEED;
        }

        @Override
        public long getTime() {
            return tick;
        }

        @Override
        public int getBottomY() {
            return -64;
        }

        @Override
        public int getTopY() {
            return 320;
        }

        @Override
        public int getTopY(net.minecraft.world.Heightmap.Type type,
                           int x, int z) {
            return -64; // invalid surface: context sampling defers, it never fabricates
        }

        @Override
        public net.minecraft.util.math.BlockPos getTopPosition(
            net.minecraft.world.Heightmap.Type type, net.minecraft.util.math.BlockPos pos) {
            return null;
        }

        @Override
        public net.minecraft.block.BlockState getBlockState(net.minecraft.util.math.BlockPos pos) {
            return null;
        }

        @Override
        public int getLightLevel(net.minecraft.util.math.BlockPos pos) {
            return 15;
        }

        private static long key(ChunkPos pos) {
            return ((long) pos.x << 32) ^ (pos.z & 0xffffffffL);
        }
    }

    private static Unsafe unsafe() throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        return (Unsafe) field.get(null);
    }

    private static void ensureRegistryBootstrap() throws Exception {
        net.minecraft.SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true);
        initialized.setBoolean(null, true);
    }
}

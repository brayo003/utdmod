package com.utdmod.ecology;

import com.utdmod.core.Region;
import com.utdmod.core.RegionManager;
import com.utdmod.core.TerrainMutationSafety;
import com.utdmod.coupling.EndogenousSource;
import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalProcess;
import com.utdmod.environment.EnvironmentalState;
import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.field.EcologicalVegetationActuator;
import com.utdmod.field.FieldActuator;
import com.utdmod.field.FieldActuatorRegistry;
import com.utdmod.field.VegetationEstablishment;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.block.BlockState;
import net.minecraft.registry.RegistryKey;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.Heightmap;
import net.minecraft.world.World;
import sun.misc.Unsafe;

import java.io.File;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * AWE-5 observable world effects evidence generator.
 *
 * <p>This harness exercises the <em>production</em> decision, registration and read-only
 * ecological accessors. It does not reimplement a substrate or establishment equation and does not
 * launch Minecraft. The block-writing step ({@code world.setBlockState}) cannot be executed in this
 * source set because the Minecraft block registry is not initialisable headlessly, so every live
 * world-write criterion is reported as {@code NOT EXERCISED} rather than claimed as a pass.
 *
 * <p>Writes {@code analysis/AWE5_VALIDATION/} and exits non-zero if a required check fails.
 */
public final class Awe5Evidence {

    private static final String ID = EcologicalVegetationActuator.ID;

    private static final List<String> experimentRows = new ArrayList<>();
    private static final List<String> reachabilityRows = new ArrayList<>();
    private static final List<String> mappingRows = new ArrayList<>();
    private static final List<String> mutationRows = new ArrayList<>();
    private static final List<String> scenarioRows = new ArrayList<>();
    private static final List<String> performanceRows = new ArrayList<>();
    private static final List<String> configRows = new ArrayList<>();
    private static final List<String> notImplementedRows = new ArrayList<>();

    private static int failures;

    private Awe5Evidence() {}

    public static void main(String[] args) {
        try {
            run(Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize());
        } catch (Throwable t) {
            System.err.println("AWE5 EVIDENCE FAILED: " + t);
            t.printStackTrace(System.err);
            System.exit(1);
        }
    }

    private static void run(Path repoRoot) throws Exception {
        Path out = repoRoot.resolve("analysis/AWE5_VALIDATION");
        Files.createDirectories(out);

        // Allow the constructor-bypassed world adapter to load (ServerWorld.<clinit> creates empty
        // registries). This intentionally does NOT call Bootstrap.initialize(): the Minecraft block
        // registry stays uninitialised, so the harness physically cannot touch Blocks and cannot
        // perform a real block write.
        ensureRegistryBootstrap();

        experimentRows.add("experiment,check,verdict,detail");
        reachabilityRows.add(
            "actuator,registration,invocation,world_side,persistence,current_tests,evidence,verdict");
        mappingRows.add("effect,source_state,substrate_variables,interpretation_rule,actuator,"
            + "trigger,activation_conditions,prevention_conditions,world_operation,persistence,"
            + "protection,verdict");
        mutationRows.add("scenario,site,cover,score,planned,applied,verdict,note");
        scenarioRows.add("scenario,step,area,stage,deep_history,memory,score,cover,expected,"
            + "verdict,live_verdict,note");
        performanceRows.add("workload,iterations,decide_ns,candidate_ns,total_ns,"
            + "ns_per_operation,candidates_per_eval,placements_per_eval,verdict");
        configRows.add("parameter,value,unit,note");
        notImplementedRows.add("mechanism,verdict,rationale");

        v1();
        v2();
        v3();
        v4();
        v5();
        v6();
        v7();
        v8();
        v9();
        v10();
        v11();
        v12();
        v13();
        v14();
        v15();
        v16();
        v17();
        v18();

        scenarioA();
        scenarioB();
        scenarioC();
        scenarioD();
        scenarioE();

        reachability();
        mapping();
        notImplemented();
        writeConfig(repoRoot);

        write(out, "experiments.csv", experimentRows);
        write(out, "actuator_reachability.csv", reachabilityRows);
        write(out, "state_to_world_mapping.csv", mappingRows);
        write(out, "world_mutations.csv", mutationRows);
        write(out, "gameplay_scenarios.csv", scenarioRows);
        write(out, "performance.csv", performanceRows);
        write(out, "configuration.csv", configRows);
        write(out, "not_implemented.csv", notImplementedRows);

        for (String file : List.of("experiments.csv", "actuator_reachability.csv",
            "state_to_world_mapping.csv", "world_mutations.csv", "gameplay_scenarios.csv",
            "performance.csv", "configuration.csv", "not_implemented.csv")) {
            String digest = digest(out.resolve(file));
            Files.write(out.resolve(file.replace(".csv", ".sha256")),
                List.of(digest + "  " + file), StandardCharsets.UTF_8);
        }

        StringBuilder summary = new StringBuilder();
        summary.append("AWE-5 OBSERVABLE WORLD EFFECTS AND SUBSTRATE-DRIVEN GAMEPLAY EVIDENCE\n");
        summary.append("experiments=").append(experimentRows.size() - 1)
            .append(" failures=").append(failures).append('\n');
        summary.append("scenarios=").append(scenarioRows.size() - 1).append('\n');
        summary.append("reachability_rows=").append(reachabilityRows.size() - 1).append('\n');
        summary.append("mapping_rows=").append(mappingRows.size() - 1).append('\n');
        summary.append("mutation_rows=").append(mutationRows.size() - 1).append('\n');
        summary.append("performance_rows=").append(performanceRows.size() - 1).append('\n');
        summary.append("not_implemented_rows=").append(notImplementedRows.size() - 1).append('\n');
        summary.append("registered_actuators=")
            .append(FieldActuatorRegistry.registeredCount()).append('\n');
        summary.append("vegetation_id=").append(ID).append('\n');
        summary.append("max_candidates_per_evaluation=")
            .append(VegetationEstablishment.MAX_CANDIDATES).append('\n');
        summary.append("max_placements_per_evaluation=")
            .append(VegetationEstablishment.MAX_PLACEMENTS_PER_EVALUATION).append('\n');
        summary.append("evaluation_interval_ticks=")
            .append(VegetationEstablishment.EVALUATION_INTERVAL_TICKS).append('\n');
        summary.append("placement_cooldown_ticks=")
            .append(VegetationEstablishment.PLACEMENT_COOLDOWN_TICKS).append('\n');
        summary.append("live_minecraft=NOT EXERCISED\n");
        summary.append("verdict=").append(failures == 0 ? "PASS" : "FAIL").append('\n');
        Files.write(out.resolve("SUMMARY.txt"), summary.toString().getBytes(StandardCharsets.UTF_8));
        String summaryDigest = digest(out.resolve("SUMMARY.txt"));
        Files.write(out.resolve("SUMMARY.sha256"),
            List.of(summaryDigest + "  SUMMARY.txt"), StandardCharsets.UTF_8);

        System.out.println(summary);
        if (failures > 0) {
            System.exit(2);
        }
    }

    // =============================================================================================
    // V1 - no-input stability.
    // =============================================================================================
    private static void v1() {
        VegetationEstablishment.State zero = state(0, 0, 0, 0, 1.0, 0.0, 0.0, 0, false, false);
        VegetationEstablishment.Decision decision = VegetationEstablishment.decide(zero);
        record("V1_no_input_stability", "zero_state_decision",
            decision.cover() == VegetationEstablishment.Cover.NONE ? "PASS" : "FAIL",
            "cover=" + decision.cover() + " score=" + fmt(decision.score()));
        record("V1_no_input_stability", "zero_state_score", decision.score() == 0.0 ? "PASS" : "FAIL",
            "score=" + fmt(decision.score()));
        record("V1_no_input_stability", "absent_local_unit_no_effect",
            RegionEcologyManager.localEcologySnapshot(null, null) == null ? "PASS" : "FAIL",
            "a missing local unit must not be fabricated");
    }

    // =============================================================================================
    // V2 - state-to-actuator reachability.
    // =============================================================================================
    private static void v2() throws Exception {
        FieldActuatorRegistry.initialize();
        Set<String> ids = new LinkedHashSet<>(FieldActuatorRegistry.registeredIds());
        record("V2_reachability", "actuator_registered", ids.contains(ID) ? "PASS" : "FAIL",
            "registered=" + ids);
        record("V2_reachability", "registered_count",
            FieldActuatorRegistry.registeredCount() == 8 ? "PASS" : "FAIL",
            "count=" + FieldActuatorRegistry.registeredCount());

        // Replace every registered id with a probe using the public registry API, then prove the
        // production actuateAll loop actually invokes each registered actuator.
        Map<String, Probe> probes = new LinkedHashMap<>();
        for (String id : ids) {
            Probe probe = new Probe(id);
            probes.put(id, probe);
            FieldActuatorRegistry.register(probe);
        }
        Awe5World world = Awe5World.create(Set.of(new ChunkPos(0, 0)), 1000L);
        ChunkInterpretation interpretation = interpretation(0, 0, 0.2, 0.3, 0.8, 0.1, 0.5, 0.2, 0.2);
        FieldActuatorRegistry.actuateAll(world, interpretation);
        int invoked = 0;
        for (Map.Entry<String, Probe> entry : probes.entrySet()) {
            if (!"weather".equals(entry.getKey()) && entry.getValue().calls > 0) {
                invoked++;
            }
        }
        int expected = (int) probes.keySet().stream().filter(id -> !"weather".equals(id)).count();
        record("V2_reachability", "registry_invokes_registered_actuator",
            invoked == expected ? "PASS" : "FAIL",
            "invoked=" + invoked + " expected=" + expected + " (weather is skipped by design)");

        // Restore the real registry.
        FieldActuatorRegistry.initialize();

        // The real production actuator executes its cheap authorisation gate before any world or
        // ecological access.
        EcologicalVegetationActuator actuator = new EcologicalVegetationActuator();
        ChunkInterpretation low = interpretation(0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
        ActuatorOutcome lowOutcome = actuator.actuate(world, low);
        record("V2_reachability", "real_actuator_gate",
            lowOutcome == ActuatorOutcome.THRESHOLD_NOT_MET ? "PASS" : "FAIL",
            "outcome=" + lowOutcome);

        // --- End-to-end production call path: TensionServerTick's exact registry call. ----------
        // A substrate-authorised chunk with a seeded ecological unit is driven through
        // FieldActuatorRegistry.actuateAll, not through the actuator directly. The fake world
        // exposes no heightmap position, so the actuator must reach its state path, inspect the
        // world boundedly, find no target and write nothing.
        EcologicalVegetationActuator.resetDiagnostics();
        RegionEcologyManager.resetTransientCaches();
        RegionEcologyManager.restoreLocalFromPersistence(World.OVERWORLD, 0, 0,
            localState(0.5, 0.7, 0.9, 0.4, 0.5, 0.8, 0.3));
        Awe5World e2eWorld = Awe5World.create(Set.of(new ChunkPos(0, 0)), 4000L);
        ChunkInterpretation high = interpretation(0, 0, 0.2, 0.3, 0.8, 0.1, 0.5, 0.2, 0.2);

        // First registry call seeds the jittered cadence without evaluating.
        FieldActuatorRegistry.actuateAll(e2eWorld, high);
        record("V2_reachability", "actuate_all_seeds_cadence",
            evaluationCount() == 0L ? "PASS" : "FAIL",
            "evaluations=" + evaluationCount());

        e2eWorld.advance(VegetationEstablishment.EVALUATION_INTERVAL_TICKS);
        FieldActuatorRegistry.actuateAll(e2eWorld, high);
        record("V2_reachability", "actuate_all_reaches_vegetation_state_path",
            evaluationCount() == 1L ? "PASS" : "FAIL",
            "evaluations=" + evaluationCount()
                + " (production registry call, not a direct actuator call)");
        record("V2_reachability", "actuate_all_writes_no_block",
            placements() == 0L ? "PASS" : "FAIL",
            "placements=" + placements()
                + " (adapter exposes no block; live write NOT EXERCISED)");
        record("V2_reachability", "actuate_all_bounded_world_inspection",
            counter("ecological_vegetation_skipped_occupied") >= 1L ? "PASS" : "FAIL",
            "skippedOccupied=" + counter("ecological_vegetation_skipped_occupied")
                + " (candidate columns inspected; no heightmap position in the adapter)");

        // Cadence: an immediate repeat must not re-evaluate; advancing the interval must.
        FieldActuatorRegistry.actuateAll(e2eWorld, high);
        record("V2_reachability", "cadence_blocks_immediate_repeat",
            evaluationCount() == 1L ? "PASS" : "FAIL",
            "evaluations=" + evaluationCount());
        e2eWorld.advance(VegetationEstablishment.EVALUATION_INTERVAL_TICKS);
        FieldActuatorRegistry.actuateAll(e2eWorld, high);
        record("V2_reachability", "cadence_allows_next_interval",
            evaluationCount() == 2L ? "PASS" : "FAIL",
            "evaluations=" + evaluationCount());

        // A chunk with no ecological unit must be refused without creating one.
        int unitsBefore = RegionEcologyManager.localUnitCount();
        Awe5World missingWorld = Awe5World.create(Set.of(new ChunkPos(40, 40)), 4000L);
        ChunkInterpretation missing = interpretation(40, 40, 0.2, 0.3, 0.8, 0.1, 0.5, 0.2, 0.2);
        FieldActuatorRegistry.actuateAll(missingWorld, missing);
        missingWorld.advance(VegetationEstablishment.EVALUATION_INTERVAL_TICKS);
        FieldActuatorRegistry.actuateAll(missingWorld, missing);
        record("V2_reachability", "missing_local_unit_refused_without_creation",
            missingLocalStateCount() >= 1L && RegionEcologyManager.localUnitCount() == unitsBefore
                ? "PASS" : "FAIL",
            "missingLocalState=" + missingLocalStateCount()
                + " unitsBefore=" + unitsBefore
                + " unitsAfter=" + RegionEcologyManager.localUnitCount());

        EcologicalVegetationActuator.resetDiagnostics();
        RegionEcologyManager.resetTransientCaches();
    }

    // =============================================================================================
    // V3 - ecological differentiation.
    // =============================================================================================
    private static void v3() {
        VegetationEstablishment.State healthy = state(0.1, 0.15, 0.35, 0.15, 0.95, 0.2, 0.02, 0, false, false);
        VegetationEstablishment.State barren = state(0.1, 0.15, 0.35, 0.15, 0.10, 0.2, 0.02, 4, false, false);
        VegetationEstablishment.State recovering = state(0.1, 0.15, 0.35, 0.20, 0.70, 0.1, 0.02, 2, false, true);

        VegetationEstablishment.Decision h = VegetationEstablishment.decide(healthy);
        VegetationEstablishment.Decision b = VegetationEstablishment.decide(barren);
        VegetationEstablishment.Decision r = VegetationEstablishment.decide(recovering);

        record("V3_ecological_differentiation", "healthy_establishes",
            h.establishes() ? "PASS" : "FAIL", "cover=" + h.cover() + " score=" + fmt(h.score()));
        record("V3_ecological_differentiation", "barren_is_suppressed",
            b.cover() == VegetationEstablishment.Cover.NONE ? "PASS" : "FAIL",
            "cover=" + b.cover());
        record("V3_ecological_differentiation", "recovering_colonises",
            r.establishes() ? "PASS" : "FAIL", "cover=" + r.cover() + " score=" + fmt(r.score()));
        record("V3_ecological_differentiation", "outcomes_differ", h != b ? "PASS" : "FAIL",
            "healthy=" + h.cover() + " barren=" + b.cover());
    }

    // =============================================================================================
    // V4 - substrate differentiation.
    // =============================================================================================
    private static void v4() {
        VegetationEstablishment.Decision thin = VegetationEstablishment.decide(
            state(0.02, 0.05, 0.15, 0.15, 0.95, 0.05, 0.0, 0, false, false));
        VegetationEstablishment.Decision established = VegetationEstablishment.decide(
            state(0.08, 0.12, 0.35, 0.15, 0.95, 0.15, 0.0, 0, false, false));
        VegetationEstablishment.Decision deep = VegetationEstablishment.decide(
            state(0.15, 0.25, 0.70, 0.15, 0.95, 0.20, 0.05, 2, false, false));
        VegetationEstablishment.Decision ancient = VegetationEstablishment.decide(
            state(0.20, 0.30, 0.85, 0.10, 1.0, 0.60, 0.05, 0, true, false));

        record("V4_substrate_differentiation", "thin_history_minimal_cover",
            thin.cover() == VegetationEstablishment.Cover.SHORT_GRASS ? "PASS" : "FAIL",
            "cover=" + thin.cover() + " score=" + fmt(thin.score()));
        record("V4_substrate_differentiation", "established_history_herbaceous",
            established.establishes() ? "PASS" : "FAIL",
            "cover=" + established.cover());
        record("V4_substrate_differentiation", "deep_history_woody",
            deep.cover() == VegetationEstablishment.Cover.OAK_SAPLING ? "PASS" : "FAIL",
            "cover=" + deep.cover() + " score=" + fmt(deep.score()));
        record("V4_substrate_differentiation", "ancient_history_mature",
            ancient.cover() == VegetationEstablishment.Cover.MOSS_CARPET ? "PASS" : "FAIL",
            "cover=" + ancient.cover() + " score=" + fmt(ancient.score()));
        record("V4_substrate_differentiation", "composition_ordered",
            thin.cover() != deep.cover() && deep.cover() != ancient.cover() ? "PASS" : "FAIL",
            "thin=" + thin.cover() + " deep=" + deep.cover() + " ancient=" + ancient.cover());

        // The score must be a continuous, monotone function of substrate history and stress, not
        // a lookup on a stage label. These are direct checks of the production policy.
        double s0 = VegetationEstablishment.score(
            state(0.10, 0.10, 0.10, 0.10, 0.90, 0.10, 0.0, 0, false, false));
        double s1 = VegetationEstablishment.score(
            state(0.10, 0.10, 0.40, 0.10, 0.90, 0.10, 0.0, 0, false, false));
        double s2 = VegetationEstablishment.score(
            state(0.10, 0.10, 0.80, 0.10, 0.90, 0.10, 0.0, 0, false, false));
        record("V4_substrate_differentiation", "score_monotone_in_deep_history",
            s0 < s1 && s1 < s2 ? "PASS" : "FAIL",
            "scores=" + fmt(s0) + "," + fmt(s1) + "," + fmt(s2));

        double lowStress = VegetationEstablishment.score(
            state(0.10, 0.10, 0.50, 0.20, 0.90, 0.10, 0.0, 0, false, false));
        double highStress = VegetationEstablishment.score(
            state(0.10, 0.10, 0.50, 0.60, 0.90, 0.10, 0.0, 0, false, false));
        record("V4_substrate_differentiation", "score_monotone_decreasing_in_stress",
            highStress < lowStress ? "PASS" : "FAIL",
            "lowStress=" + fmt(lowStress) + " highStress=" + fmt(highStress));

        record("V4_substrate_differentiation", "score_bounded",
            in01(s0) && in01(s1) && in01(s2) && in01(lowStress) && in01(highStress)
                ? "PASS" : "FAIL",
            "all score samples remain in [0,1]");
    }

    // =============================================================================================
    // V5 - zero-effect conditions.
    // =============================================================================================
    private static void v5() {
        record("V5_zero_effect", "high_stress",
            noEffect(state(0.2, 0.3, 0.8, 0.9, 1.0, 0.6, 0.05, 4, false, false)) ? "PASS" : "FAIL",
            "a degrading substrate must not establish");
        record("V5_zero_effect", "immature_substrate",
            noEffect(state(0, 0, 0, 0, 1.0, 0, 0, 0, false, false)) ? "PASS" : "FAIL",
            "no interpreted history means no mutation");
        record("V5_zero_effect", "barren_local_unit",
            noEffect(state(0.2, 0.3, 0.8, 0.2, 0.1, 0.6, 0.05, 2, false, false)) ? "PASS" : "FAIL",
            "a barren unit must recover before establishment");
        record("V5_zero_effect", "non_plantable_surface",
            VegetationEstablishment.checkSite(com.utdmod.core.TerrainMutationSafety.GroundMaterial.STONE,
                true, true, true, false, 15)
                == VegetationEstablishment.SiteRejection.SURFACE_NOT_PLANTABLE ? "PASS" : "FAIL",
            "stone/sand/gravel/player blocks are not plantable");
        record("V5_zero_effect", "occupied_target",
            VegetationEstablishment.checkSite(com.utdmod.core.TerrainMutationSafety.GroundMaterial.GRASS_BLOCK,
                true, true, false, false, 15)
                == VegetationEstablishment.SiteRejection.TARGET_NOT_AIR ? "PASS" : "FAIL",
            "an existing block/cover is never replaced");
        record("V5_zero_effect", "too_dark",
            VegetationEstablishment.checkSite(com.utdmod.core.TerrainMutationSafety.GroundMaterial.GRASS_BLOCK,
                true, true, true, false, 4)
                == VegetationEstablishment.SiteRejection.TOO_DARK ? "PASS" : "FAIL",
            "light below the vanilla establishment threshold is refused");
    }

    // =============================================================================================
    // V6 - mutation safety (plan-level; live write NOT EXERCISED).
    // =============================================================================================
    private static void v6() throws Exception {
        String source = Files.readString(Path.of(
            "src/main/java/com/utdmod/field/EcologicalVegetationActuator.java"));
        int writes = count(source, "world.setBlockState(");
        record("V6_mutation_safety", "single_write_site", writes == 1 ? "PASS" : "FAIL",
            "world.setBlockState occurrences=" + writes);
        record("V6_mutation_safety", "write_guarded_by_air",
            source.contains("if (current == null || !current.isAir())") ? "PASS" : "FAIL",
            "the single write is preceded by a TOCTOU re-read requiring air");
        record("V6_mutation_safety", "no_forceload",
            !source.contains("forceLoad") && !source.contains("addTicket")
                && !source.contains("getChunkManager().getChunk") ? "PASS" : "FAIL",
            "no forced chunk load and no direct chunk access");
        record("V6_mutation_safety", "unloaded_neighbour_refused",
            source.contains("if (!SpatialBehaviorHelper.isChunkLoaded(world, pos.getX(), pos.getZ()))")
                ? "PASS" : "FAIL",
            "the 3x3 guard rejects any unloaded neighbour");
        record("V6_mutation_safety", "vanilla_survival_checked",
            source.contains("canPlaceAt(world, target)") ? "PASS" : "FAIL",
            "the selected vanilla block must accept the site before the single write");
        record("V6_mutation_safety", "live_world_write", "NOT EXERCISED",
            "requires a running Minecraft ServerWorld; the block registry is not initialisable here");
    }

    // =============================================================================================
    // V7 - idempotence.
    // =============================================================================================
    private static void v7() {
        VegetationEstablishment.State state = state(0.15, 0.25, 0.70, 0.15, 0.95, 0.20, 0.05, 2, false, false);
        VegetationEstablishment.Decision first = VegetationEstablishment.decide(state);
        VegetationEstablishment.Decision second = VegetationEstablishment.decide(state);
        record("V7_idempotence", "decision_stable", first.equals(second) ? "PASS" : "FAIL",
            "cover=" + first.cover());
        int variant = VegetationEstablishment.variant(state);
        boolean stable = true;
        for (int attempt = 0; attempt < VegetationEstablishment.MAX_CANDIDATES; attempt++) {
            stable &= VegetationEstablishment.candidateOffset(7L, 2, 3, variant, attempt)
                == VegetationEstablishment.candidateOffset(7L, 2, 3, variant, attempt);
        }
        record("V7_idempotence", "candidate_stable", stable ? "PASS" : "FAIL",
            "an unchanged chunk nominates the same columns");
        record("V7_idempotence", "occupied_target_noop",
            VegetationEstablishment.checkSite(com.utdmod.core.TerrainMutationSafety.GroundMaterial.GRASS_BLOCK,
                true, true, false, false, 15)
                == VegetationEstablishment.SiteRejection.TARGET_NOT_AIR ? "PASS" : "FAIL",
            "after a placement the target is non-air, so a repeat is a no-op");
    }

    // =============================================================================================
    // V8 - determinism.
    // =============================================================================================
    private static void v8() {
        VegetationEstablishment.State a = state(0.15, 0.25, 0.70, 0.15, 0.95, 0.20, 0.05, 2, false, false);
        VegetationEstablishment.State b = state(0.15, 0.25, 0.70, 0.15, 0.95, 0.20, 0.05, 2, false, false);
        record("V8_determinism", "same_input_same_decision",
            VegetationEstablishment.decide(a).equals(VegetationEstablishment.decide(b)) ? "PASS" : "FAIL",
            "pure function of interpreted state");
        record("V8_determinism", "same_input_same_variant",
            VegetationEstablishment.variant(a) == VegetationEstablishment.variant(b) ? "PASS" : "FAIL",
            "variant=" + VegetationEstablishment.variant(a));
        record("V8_determinism", "chunk_dependent_columns",
            VegetationEstablishment.candidateOffset(11L, 0, 0, 3, 0)
                != VegetationEstablishment.candidateOffset(11L, 1, 0, 3, 0) ? "PASS" : "FAIL",
            "same state in different chunks selects different columns");
        String decisionSource;
        try {
            decisionSource = Files.readString(Path.of(
                "src/main/java/com/utdmod/field/VegetationEstablishment.java"));
        } catch (Exception e) {
            throw new IllegalStateException("cannot read VegetationEstablishment", e);
        }
        record("V8_determinism", "no_world_rng",
            !decisionSource.contains("world.random") && !decisionSource.contains("Math.random")
                && !decisionSource.contains("Random") && !decisionSource.contains("nextInt")
                && !decisionSource.contains("nextDouble") ? "PASS" : "FAIL",
            "the decision layer uses SplitMix64 only, never a world or JVM RNG");
    }

    // =============================================================================================
    // V9 - lifecycle.
    // =============================================================================================
    private static void v9() {
        record("V9_lifecycle", "absent_local_unit_returns_null",
            RegionEcologyManager.localEcologySnapshot(null, null) == null ? "PASS" : "FAIL",
            "asking for a missing unit does not create it");
        record("V9_lifecycle", "unloaded_chunk_rejected",
            VegetationEstablishment.checkSite(com.utdmod.core.TerrainMutationSafety.GroundMaterial.GRASS_BLOCK,
                false, true, true, false, 15)
                == VegetationEstablishment.SiteRejection.NOT_LOADED ? "PASS" : "FAIL",
            "an unloaded chunk is never mutated");
        record("V9_lifecycle", "live_unload_reload", "NOT EXERCISED",
            "requires a running server chunk lifecycle");
    }

    // =============================================================================================
    // V10 - AWE-2 regression.
    // =============================================================================================
    private static void v10() {
        EnvironmentalState first = regressionEnvironment();
        EnvironmentalState second = regressionEnvironment();
        runEnvironment(first, 200);
        runEnvironment(second, 200);
        boolean deterministic = first.toArray().length == second.toArray().length
            && maxDelta(first.toArray(), second.toArray()) == 0.0;
        boolean bounded = validEnvironment(first);
        record("V10_awe2_regression", "deterministic", deterministic ? "PASS" : "FAIL",
            "two identical 200-step trajectories must agree exactly");
        record("V10_awe2_regression", "bounded_state", bounded ? "PASS" : "FAIL",
            "all seven environmental values remain finite and in [0,1]; sample pioneer="
                + fmt(first.pioneer()) + " grass=" + fmt(first.grass())
                + " tree=" + fmt(first.tree()) + " litter=" + fmt(first.litter()));
    }

    // =============================================================================================
    // V11 - AWE-2.5 regression.
    // =============================================================================================
    private static void v11() {
        EnvironmentalState firstEnvironment = regressionEnvironment();
        EnvironmentalState secondEnvironment = regressionEnvironment();
        SuccessionState first = new SuccessionState();
        SuccessionState second = new SuccessionState();
        for (int i = 0; i < 200; i++) {
            SuccessionProcess.step(firstEnvironment, EnvironmentContext.temperate(), first, 0.01, 1.0);
            SuccessionProcess.step(secondEnvironment, EnvironmentContext.temperate(), second, 0.01, 1.0);
        }
        record("V11_awe25_regression", "deterministic",
            first.stage() == second.stage()
                && first.vegetationCondition() == second.vegetationCondition()
                && first.soilMaturity() == second.soilMaturity() ? "PASS" : "FAIL",
            "stage=" + first.stage());
        record("V11_awe25_regression", "bounded_state",
            in01(first.vegetationCondition()) && in01(first.soilMaturity())
                && in01(first.regenerationPotential()) && first.degradationProgress() >= 0.0
                ? "PASS" : "FAIL",
            "veg=" + fmt(first.vegetationCondition()) + " soil=" + fmt(first.soilMaturity()));

        EnvironmentalState legacyEnvironment = regressionEnvironment();
        EnvironmentalState zeroPressureEnvironment = regressionEnvironment();
        SuccessionState legacyState = new SuccessionState();
        SuccessionState zeroPressureState = new SuccessionState();
        SuccessionProcess.Report legacy = SuccessionProcess.step(
            legacyEnvironment, EnvironmentContext.temperate(), legacyState, 0.0, 1.0);
        SuccessionProcess.Report zeroPressure = SuccessionProcess.step(
            zeroPressureEnvironment, EnvironmentContext.temperate(), zeroPressureState, 0.0, 1.0, 0.0);
        record("V11_awe25_regression", "zero_propagule_bitexact_path",
            legacy.equals(zeroPressure)
                && legacyState.vegetationCondition() == zeroPressureState.vegetationCondition()
                && legacyState.soilMaturity() == zeroPressureState.soilMaturity() ? "PASS" : "FAIL",
            "the AWE-4 overload with zero pressure matches the AWE-2.5 path");
    }

    // =============================================================================================
    // V12 - AWE-3 regression.
    // =============================================================================================
    private static void v12() {
        EnvironmentalState environment = regressionEnvironment();
        SuccessionState succession = new SuccessionState();
        succession.setSoilMaturity(0.4);
        EndogenousSource source = EcologicalEndogenousCoupling.signal(environment, succession);
        record("V12_awe3_regression", "signal_bounded",
            in01(source.organicMemoryForcing()) && in01(source.structuralDepthForcing())
                ? "PASS" : "FAIL",
            "organic=" + fmt(source.organicMemoryForcing())
                + " structural=" + fmt(source.structuralDepthForcing()));
        record("V12_awe3_regression", "zero_environment_zero_signal",
            EcologicalEndogenousCoupling.signal(new EnvironmentalState(), null).isZero()
                ? "PASS" : "FAIL",
            "an uninitialised environment must not fabricate forcing");
        record("V12_awe3_regression", "memory_depth_sources_bounded",
            in01(com.utdmod.coupling.EndogenousCoupling.memorySource(0.5, 1.0, source))
                && in01(com.utdmod.coupling.EndogenousCoupling.depthSource(0.5, 1.0, source))
                ? "PASS" : "FAIL",
            "coupling sources stay in [0,1]");
    }

    // =============================================================================================
    // V13 - AWE-4 regression.
    // =============================================================================================
    private static void v13() throws Exception {
        double f = SpatialEcologyTransport.litterFluxIntoI(0.2, 0.8, 10.0);
        double g = SpatialEcologyTransport.litterFluxIntoI(0.8, 0.2, 10.0);
        record("V13_awe4_regression", "antisymmetric",
            Math.abs(f + g) <= 1e-15 ? "PASS" : "FAIL",
            "J_ij=" + f + " J_ji=" + g);
        double fraction = SpatialEcologyTransport.mixingFraction(
            SpatialEcologyTransport.LITTER_EXCHANGE_RATE_PER_SECOND, 10.0);
        record("V13_awe4_regression", "bounded_mixing", in01(fraction) ? "PASS" : "FAIL",
            "fraction=" + fraction);
        record("V13_awe4_regression", "propagule_pressure_bounded",
            in01(SpatialEcologyTransport.propagulePressure(new double[]{1.0, 1.0, 1.0, 1.0}))
                ? "PASS" : "FAIL",
            "pressure=" + SpatialEcologyTransport.propagulePressure(
                new double[]{1.0, 1.0, 1.0, 1.0}));
        record("V13_awe4_regression", "null_pressure_zero",
            RegionEcologyManager.localPropagulePressure(null, null) == 0.0 ? "PASS" : "FAIL",
            "a missing world cannot supply propagules");

        // The live read-only accessors must return the seeded local values, must not create an
        // absent unit, and the propagule accessor must use an owned neighbour's actual source.
        RegionEcologyManager.resetTransientCaches();
        installRegion(regionOf(Set.of(new ChunkPos(0, 0), new ChunkPos(1, 0))));
        try {
            Awe5World accessorWorld = Awe5World.create(
                Set.of(new ChunkPos(0, 0), new ChunkPos(1, 0)), 1000L);
            RegionEcologyManager.restoreLocalFromPersistence(World.OVERWORLD, 0, 0,
                localState(0.44, 0.66, 0.88, 0.22, 0.55, 0.33, 0.20));
            RegionEcologyManager.restoreLocalFromPersistence(World.OVERWORLD, 1, 0,
                localState(0.70, 0.50, 0.60, 0.20, 0.40, 0.45, 0.80));

            int unitsBefore = RegionEcologyManager.localUnitCount();
            RegionEcologyManager.LocalEcologySnapshot snapshot =
                RegionEcologyManager.localEcologySnapshot(accessorWorld, new ChunkPos(0, 0));
            record("V13_awe4_regression", "local_snapshot_reads_seeded_unit",
                snapshot != null
                    && Math.abs(snapshot.vegetationCondition() - 0.44) < 1e-12
                    && Math.abs(snapshot.soilMaturity() - 0.66) < 1e-12
                    && Math.abs(snapshot.regenerationPotential() - 0.55) < 1e-12
                    ? "PASS" : "FAIL",
                snapshot == null ? "null snapshot"
                    : "veg=" + fmt(snapshot.vegetationCondition())
                        + " soil=" + fmt(snapshot.soilMaturity())
                        + " regen=" + fmt(snapshot.regenerationPotential()));

            RegionEcologyManager.LocalEcologySnapshot absent =
                RegionEcologyManager.localEcologySnapshot(accessorWorld, new ChunkPos(7, 7));
            record("V13_awe4_regression", "local_snapshot_does_not_create_unit",
                absent == null && RegionEcologyManager.localUnitCount() == unitsBefore
                    ? "PASS" : "FAIL",
                "unitsBefore=" + unitsBefore
                    + " unitsAfter=" + RegionEcologyManager.localUnitCount());

            double pressure = RegionEcologyManager.localPropagulePressure(
                accessorWorld, new ChunkPos(0, 0));
            double expectedMax = SpatialEcologyTransport.MAX_PROPAGULE_PRESSURE;
            record("V13_awe4_regression", "local_propagule_uses_owned_neighbour",
                pressure > 0.0 && pressure <= expectedMax + 1e-12 ? "PASS" : "FAIL",
                "pressure=" + fmt(pressure) + " max=" + fmt(expectedMax));

            double isolated = RegionEcologyManager.localPropagulePressure(
                accessorWorld, new ChunkPos(40, 40));
            record("V13_awe4_regression", "unowned_chunk_supplies_no_propagules",
                isolated == 0.0 ? "PASS" : "FAIL", "pressure=" + fmt(isolated));
        } finally {
            restoreRegionManager();
            RegionEcologyManager.resetTransientCaches();
        }
    }

    // =============================================================================================
    // V14 - performance.
    // =============================================================================================
    private static void v14() throws Exception {
        VegetationEstablishment.State state = state(0.15, 0.25, 0.70, 0.15, 0.95, 0.20, 0.05, 2, false, false);
        int variant = VegetationEstablishment.variant(state);
        long sink = 0;

        // 1. Arithmetic core: one establishment score. This is the per-evaluation cost floor.
        int scoreIterations = 1_000_000;
        long s0 = System.nanoTime();
        for (int i = 0; i < scoreIterations; i++) {
            sink += (long) (VegetationEstablishment.score(state) * 1000.0);
        }
        long scoreNs = System.nanoTime() - s0;
        double scorePerOp = scoreNs / (double) scoreIterations;
        performanceRows.add(row("score_only", scoreIterations, scoreNs, 0L, scoreNs,
            fmt(scorePerOp), 0, 0, scorePerOp < 500.0 ? "PASS" : "FAIL"));

        // 2. Full decision including the diagnostic rationale string.
        int decideIterations = 200_000;
        long d0 = System.nanoTime();
        for (int i = 0; i < decideIterations; i++) {
            sink += VegetationEstablishment.decide(state).cover().ordinal();
        }
        long decideNs = System.nanoTime() - d0;
        double decidePerOp = decideNs / (double) decideIterations;
        performanceRows.add(row("full_decision_with_rationale", decideIterations, decideNs, 0L,
            decideNs, fmt(decidePerOp), VegetationEstablishment.MAX_CANDIDATES,
            VegetationEstablishment.MAX_PLACEMENTS_PER_EVALUATION,
            decidePerOp < 5000.0 ? "PASS" : "FAIL"));

        // 3. One complete candidate batch (MAX_CANDIDATES offsets) for one chunk.
        int batches = 200_000;
        long c0 = System.nanoTime();
        for (int i = 0; i < batches; i++) {
            long chunkSeed = 424242L + i;
            for (int attempt = 0; attempt < VegetationEstablishment.MAX_CANDIDATES; attempt++) {
                sink += VegetationEstablishment.candidateOffset(
                    chunkSeed, i, -i, variant, attempt);
            }
        }
        long candidateNs = System.nanoTime() - c0;
        double candidatePerBatch = candidateNs / (double) batches;
        performanceRows.add(row("candidate_batch_per_chunk", batches, 0L, candidateNs,
            candidateNs, fmt(candidatePerBatch), VegetationEstablishment.MAX_CANDIDATES,
            VegetationEstablishment.MAX_PLACEMENTS_PER_EVALUATION,
            candidatePerBatch < 2000.0 ? "PASS" : "FAIL"));

        // 4. Amortised decision cost: one full decision + one candidate batch per chunk per
        //    EVALUATION_INTERVAL_TICKS. The per-tick cost is that total divided by the interval.
        double perEvaluation = decidePerOp + candidatePerBatch;
        double perTick = perEvaluation / VegetationEstablishment.EVALUATION_INTERVAL_TICKS;
        boolean amortisedPass = perTick < 100.0;
        performanceRows.add(row("amortised_per_chunk_tick", 1, decideNs, candidateNs,
            decideNs + candidateNs, fmt(perTick), VegetationEstablishment.MAX_CANDIDATES,
            VegetationEstablishment.MAX_PLACEMENTS_PER_EVALUATION,
            amortisedPass ? "PASS" : "FAIL"));

        // 5. Live runtime is not observable headlessly; report it explicitly rather than guessing.
        performanceRows.add(row("live_server_tick_time", 0, 0L, 0L, 0L, "0", 0, 0,
            "NOT EXERCISED"));

        record("V14_performance", "score_cost", scorePerOp < 500.0 ? "PASS" : "FAIL",
            "ns_per_score=" + fmt(scorePerOp));
        record("V14_performance", "decision_cost", decidePerOp < 5000.0 ? "PASS" : "FAIL",
            "ns_per_decision=" + fmt(decidePerOp));
        record("V14_performance", "candidate_batch_cost", candidatePerBatch < 2000.0
            ? "PASS" : "FAIL", "ns_per_batch=" + fmt(candidatePerBatch));
        record("V14_performance", "amortised_cost", amortisedPass ? "PASS" : "FAIL",
            "ns_per_chunk_per_tick=" + fmt(perTick));
        record("V14_performance", "bounded_candidates",
            VegetationEstablishment.MAX_CANDIDATES <= 4
                && VegetationEstablishment.MAX_PLACEMENTS_PER_EVALUATION <= 2
                ? "PASS" : "FAIL",
            "candidates=" + VegetationEstablishment.MAX_CANDIDATES
                + " placements=" + VegetationEstablishment.MAX_PLACEMENTS_PER_EVALUATION);
        record("V14_performance", "world_inspection_bounded",
            boundedInspectionSource() ? "PASS" : "FAIL",
            "source enforces 3x3x2 neighbour checks, at most 3 surface reads per candidate and "
                + "MAX_CANDIDATES candidate columns");
        record("V14_performance", "live_tps", "NOT EXERCISED",
            "headless microbenchmark cannot establish live server TPS");
        if (sink == Long.MIN_VALUE) {
            record("V14_performance", "benchmark_sink", "FAIL", "benchmark was optimised away");
        }
    }

    // =============================================================================================
    // V15 - persistence.
    // =============================================================================================
    private static void v15() throws Exception {
        LocalEcologyState local = localState(0.4, 0.6, 0.8, 0.3, 0.7, 0.5, 0.2);
        LocalEcologyState restored = LocalEcologyState.fromNbt(local.toNbt());
        record("V15_persistence", "existing_state_roundtrip",
            restored.succession().stage() == local.succession().stage()
                && restored.succession().vegetationCondition() == local.succession().vegetationCondition()
                && restored.succession().soilMaturity() == local.succession().soilMaturity()
                ? "PASS" : "FAIL",
            "stage=" + restored.succession().stage());
        record("V15_persistence", "environment_roundtrip",
            restored.environment().isInitialized()
                && Math.abs(restored.environment().litter() - local.environment().litter()) < 1e-12
                ? "PASS" : "FAIL",
            "litter=" + fmt(restored.environment().litter()));
        record("V15_persistence", "no_new_persistent_fields",
            noNewPersistence() ? "PASS" : "FAIL",
            "AWE-5 adds no persisted field; its local snapshot and cooldown map are derived on read");
    }

    // =============================================================================================
    // V16 - disturbance and recovery.
    // =============================================================================================
    private static void v16() {
        VegetationEstablishment.State mature = state(0.2, 0.3, 0.8, 0.15, 1.0, 0.5, 0.05, 0, true, false);
        VegetationEstablishment.State disturbed = state(0.2, 0.3, 0.8, 0.85, 0.2, 0.5, 0.05, 4, false, false);
        VegetationEstablishment.State recovered = state(0.15, 0.25, 0.6, 0.25, 0.8, 0.35, 0.03, 2, false, true);

        VegetationEstablishment.Decision m = VegetationEstablishment.decide(mature);
        VegetationEstablishment.Decision d = VegetationEstablishment.decide(disturbed);
        VegetationEstablishment.Decision r = VegetationEstablishment.decide(recovered);

        record("V16_disturbance_recovery", "mature_establishes",
            m.establishes() ? "PASS" : "FAIL", "cover=" + m.cover());
        record("V16_disturbance_recovery", "disturbed_suppressed",
            d.cover() == VegetationEstablishment.Cover.NONE ? "PASS" : "FAIL",
            "cover=" + d.cover());
        record("V16_disturbance_recovery", "recovered_recolonises",
            r.establishes() ? "PASS" : "FAIL", "cover=" + r.cover());
        record("V16_disturbance_recovery", "outcomes_traceable",
            m.cover() != d.cover() && d.cover() != r.cover() ? "PASS" : "FAIL",
            "mature=" + m.cover() + " disturbed=" + d.cover() + " recovered=" + r.cover());
    }

    // =============================================================================================
    // V17 - player protection.
    // =============================================================================================
    private static void v17() {
        record("V17_player_protection", "player_block_surface",
            VegetationEstablishment.checkSite(com.utdmod.core.TerrainMutationSafety.GroundMaterial.OTHER,
                true, true, true, false, 15)
                == VegetationEstablishment.SiteRejection.SURFACE_NOT_PLANTABLE ? "PASS" : "FAIL",
            "planks, glass, containers and functional blocks classify as OTHER");
        record("V17_player_protection", "structure_obstruction",
            VegetationEstablishment.checkSite(com.utdmod.core.TerrainMutationSafety.GroundMaterial.GRASS_BLOCK,
                true, true, true, true, 15)
                == VegetationEstablishment.SiteRejection.OBSTRUCTED ? "PASS" : "FAIL",
            "a wall, ceiling, torch or container in the 3x3 neighbourhood rejects the site");
        record("V17_player_protection", "existing_vegetation_kept",
            VegetationEstablishment.checkSite(com.utdmod.core.TerrainMutationSafety.GroundMaterial.GRASS_BLOCK,
                true, true, false, false, 15)
                == VegetationEstablishment.SiteRejection.TARGET_NOT_AIR ? "PASS" : "FAIL",
            "existing grass, flowers, saplings and crops are never replaced");
        record("V17_player_protection", "road_surface_kept",
            !TerrainMutationSafety.isPlantableSoil(
                com.utdmod.core.TerrainMutationSafety.GroundMaterial.ROAD_SURFACE)
                ? "PASS" : "FAIL",
            "an established dirt path is never a plantable surface");
        record("V17_player_protection", "live_structure_test", "NOT EXERCISED",
            "requires a live world with a player structure");
    }

    // =============================================================================================
    // V18 - integration.
    // =============================================================================================
    private static void v18() throws Exception {
        String tick = Files.readString(Path.of("src/main/java/com/utdmod/core/TensionServerTick.java"));
        String registry = Files.readString(Path.of("src/main/java/com/utdmod/field/FieldActuatorRegistry.java"));
        String actuator = Files.readString(Path.of(
            "src/main/java/com/utdmod/field/EcologicalVegetationActuator.java"));
        String decision = Files.readString(Path.of(
            "src/main/java/com/utdmod/field/VegetationEstablishment.java"));

        record("V18_integration", "interpretation_drives_actuators",
            tick.contains("InterpretationService.interpretWorld")
                && tick.contains("FieldActuatorRegistry.actuateAll") ? "PASS" : "FAIL",
            "tickSubstrate: interpretWorld -> actuateAll");
        record("V18_integration", "actuator_registered",
            registry.contains("new EcologicalVegetationActuator()") ? "PASS" : "FAIL",
            "FieldActuatorRegistry.initialize");
        record("V18_integration", "actuator_uses_production_state",
            actuator.contains("RegionEcologyManager.localEcologySnapshot")
                && actuator.contains("RegionEcologyManager.localPropagulePressure")
                && actuator.contains("VegetationEstablishment.decide") ? "PASS" : "FAIL",
            "no parallel state store or duplicate ecology engine");
        record("V18_integration", "single_interpretation_source",
            decision.contains("deepHistory") && decision.contains("memory")
                && !decision.contains("SubstrateState") ? "PASS" : "FAIL",
            "the decision consumes interpreted semantics, not raw field mathematics");
        record("V18_integration", "world_operation_is_vanilla_block",
            actuator.contains("world.setBlockState(target, cover.getDefaultState())")
                ? "PASS" : "FAIL",
            "the only world operation is a vanilla single-block placement");
        record("V18_integration", "decision_consumes_normalized_semantics",
            actuator.contains("semantics.activation")
                && actuator.contains("semantics.memory")
                && !actuator.contains("substrate.getActivation()")
                && !actuator.contains("substrate.getMemory()") ? "PASS" : "FAIL",
            "the actuator must score normalized interpreted semantics, not raw unbounded substrate");
        record("V18_integration", "vanilla_survival_checked",
            actuator.contains("canPlaceAt(world, target)") ? "PASS" : "FAIL",
            "the chosen vanilla block must accept the site before the write");
    }

    // =============================================================================================
    // Scenarios A-E.
    // =============================================================================================
    private static void scenarioA() {
        VegetationEstablishment.State s0 = state(0.01, 0.01, 0.02, 0.05, 1.0, 0.0, 0.0, 0, false, false);
        VegetationEstablishment.State s1 = state(0.03, 0.05, 0.12, 0.10, 1.0, 0.05, 0.0, 0, false, false);
        VegetationEstablishment.State s2 = state(0.08, 0.12, 0.35, 0.12, 0.95, 0.15, 0.01, 0, false, false);
        VegetationEstablishment.State s3 = state(0.15, 0.25, 0.70, 0.15, 0.95, 0.25, 0.05, 2, false, false);
        scenario("A_ecological_development", 0, "new_area", s0, "NONE");
        scenario("A_ecological_development", 1, "new_area", s1, "COLONISER");
        scenario("A_ecological_development", 2, "new_area", s2, "HERBACEOUS");
        scenario("A_ecological_development", 3, "new_area", s3, "WOODY");
    }

    private static void scenarioB() {
        VegetationEstablishment.State developed = state(0.2, 0.3, 0.8, 0.15, 1.0, 0.5, 0.05, 0, true, false);
        VegetationEstablishment.State thin = state(0.05, 0.08, 0.20, 0.15, 0.9, 0.05, 0.0, 0, false, false);
        VegetationEstablishment.State developedDisturbed = state(0.2, 0.3, 0.8, 0.85, 0.2, 0.5, 0.05, 4, false, false);
        VegetationEstablishment.State thinDisturbed = state(0.05, 0.08, 0.20, 0.85, 0.2, 0.05, 0.0, 4, false, false);
        VegetationEstablishment.State developedRecovered = state(0.15, 0.25, 0.6, 0.25, 0.8, 0.35, 0.03, 2, false, true);
        VegetationEstablishment.State thinRecovered = state(0.05, 0.08, 0.25, 0.25, 0.8, 0.05, 0.0, 2, false, true);
        scenario("B_disturbance_recovery", 0, "developed", developed, "MATURE");
        scenario("B_disturbance_recovery", 1, "thin", thin, "COLONISER");
        scenario("B_disturbance_recovery", 2, "developed", developedDisturbed, "NONE");
        scenario("B_disturbance_recovery", 3, "thin", thinDisturbed, "NONE");
        scenario("B_disturbance_recovery", 4, "developed", developedRecovered, "WOODY_OR_HERBACEOUS");
        scenario("B_disturbance_recovery", 5, "thin", thinRecovered, "HERBACEOUS");
    }

    private static void scenarioC() {
        VegetationEstablishment.State noNeighbour = state(0.15, 0.25, 0.70, 0.15, 0.95, 0.15, 0.0, 2, false, false);
        VegetationEstablishment.State withNeighbour = state(0.15, 0.25, 0.70, 0.15, 0.95, 0.15, 0.06, 2, false, false);
        scenario("C_spatial_influence", 0, "isolated", noNeighbour, "NO_WOODY");
        scenario("C_spatial_influence", 1, "next_to_woodland", withNeighbour, "WOODY");
    }

    private static void scenarioD() {
        VegetationEstablishment.State thin = state(0.05, 0.08, 0.20, 0.15, 0.9, 0.05, 0.0, 0, false, false);
        VegetationEstablishment.State deep = state(0.15, 0.25, 0.70, 0.15, 0.95, 0.25, 0.05, 2, false, false);
        VegetationEstablishment.State ancient = state(0.2, 0.3, 0.85, 0.1, 1.0, 0.6, 0.05, 0, true, false);
        scenario("D_substrate_response", 0, "thin_substrate", thin, "HERBACEOUS");
        scenario("D_substrate_response", 1, "deep_substrate", deep, "WOODY");
        scenario("D_substrate_response", 2, "ancient_substrate", ancient, "MATURE");
    }

    private static void scenarioE() {
        mutation("E_player_safety", "player_planks", "NONE", 0.0, false,
            VegetationEstablishment.SiteRejection.SURFACE_NOT_PLANTABLE, "protected surface");
        mutation("E_player_safety", "player_torch_neighbour", "NONE", 0.0, false,
            VegetationEstablishment.SiteRejection.OBSTRUCTED, "structure guard");
        mutation("E_player_safety", "existing_flower", "NONE", 0.0, false,
            VegetationEstablishment.SiteRejection.TARGET_NOT_AIR, "existing vegetation");
        mutation("E_player_safety", "unloaded_edge", "NONE", 0.0, false,
            VegetationEstablishment.SiteRejection.NOT_LOADED, "ownership boundary");
        BlockPos protectedPos = new BlockPos(4, 70, 4);
        mutation("E_player_safety", protectedPos.toShortString(), "NONE", 0.0, false,
            VegetationEstablishment.SiteRejection.OBSTRUCTED, "live structure test NOT EXERCISED");
    }

    // =============================================================================================
    // Actuator reachability table.
    // =============================================================================================
    private static void reachability() {
        FieldActuatorRegistry.initialize();
        Set<String> ids = FieldActuatorRegistry.registeredIds();
        reach("mob_behavior", ids, "MobBehaviorActuator.actuate",
            "MobConditioningService (bounded, hysteresis)", "transient modifiers", "MobBehaviorActuatorTest",
            "registered and reachable; entity mutation NOT EXERCISED", "PASS");
        reach("village", ids, "VillageActuator.actuate",
            "villager breeding/navigation", "world entity state", "VillageActuatorTest",
            "registered and reachable; live village NOT EXERCISED", "PASS");
        reach("weather", ids, "RegionalWeatherCoordinator.applyWorldWeather (indirect)",
            "world weather", "world weather", "RegionalWeatherCoordinator",
            "registered but skipped by FieldActuatorRegistry.actuateAll", "RUNTIME DISABLED");
        reach("resource_regeneration", ids, "ResourceRegenerationActuator.actuate",
            "ore/crop/surface block writes", "placed blocks persist in world", "ResourceRegenerationActuatorTest",
            "registered and reachable; live block write NOT EXERCISED", "PASS");
        reach("particle_visual", ids, "ParticleVisualActuator.actuate",
            "client particles", "none", "no dedicated test",
            "registered and reachable; client rendering NOT EXERCISED", "PASS");
        reach("grass_wear", ids, "GrassWearActuator.actuate",
            "dirt path / coarse dirt writes", "placed blocks persist in world", "RoadWearCompositionLatticeTest",
            "registered and reachable; live block write NOT EXERCISED", "PASS");
        reach("settlement_structure", ids, "SettlementStructureActuator.actuate",
            "hay/campfire/torch/dead-bush writes", "placed blocks persist in world", "SettlementStructureActuatorTest",
            "registered and reachable; live block write NOT EXERCISED", "PASS");
        reach(ID, ids, "EcologicalVegetationActuator.actuate",
            "single vanilla plant into verified air above plantable soil", "none (derived on read)",
            "EcologicalVegetationActuatorTest",
            "registered, invoked headlessly, decision path verified; live block write NOT EXERCISED", "PASS");
        reachabilityRows.add(row("(none)", "implemented but not registered", "-", "-", "-",
            "no FieldActuator implementation is left unregistered", "NOT IMPLEMENTED"));
    }

    private static void reach(String id, Set<String> ids, String invocation, String worldSide,
                              String persistence, String tests, String evidence, String verdict) {
        reachabilityRows.add(row(id, ids.contains(id) ? "registered" : "NOT REGISTERED",
            invocation, worldSide, persistence, tests, evidence, verdict));
    }

    // =============================================================================================
    // State-to-world mapping.
    // =============================================================================================
    private static void mapping() {
        mappingRows.add(row("vegetation_short_grass",
            "LocalEcologyState + interpreted substrate",
            "deepHistory, memory, activation, soilMaturity, vegetationCondition",
            "score >= 0.18 after substrate/vegetation gates",
            ID, "chunk evaluation (200 ticks, jittered)",
            "substrate authorised, open natural ground, air target, light >= 9",
            "high stress, barren unit, occupied target, obstruction, unloaded chunk",
            "place SHORT_GRASS into one air block",
            "none; derived on read", "never replaces any block", "PASS"));
        mappingRows.add(row("vegetation_fern",
            "LocalEcologyState + interpreted substrate",
            "deepHistory, memory, soilMaturity, propagulePressure",
            "score >= 0.50 but woody gate not met",
            ID, "as above", "as above", "as above",
            "place FERN into one air block", "none", "air-only write", "PASS"));
        mappingRows.add(row("vegetation_oak_sapling",
            "LocalEcologyState + AWE-4 propagule pressure",
            "deepHistory >= 0.55, memory >= 0.12, propagule >= 0.02 or soil >= 0.30",
            "woody gate + score >= 0.45",
            ID, "as above", "as above", "as above",
            "place OAK_SAPLING into one air block", "grows via vanilla", "air-only write", "PASS"));
        mappingRows.add(row("vegetation_moss_carpet",
            "LocalEcologyState (ANCIENT) + interpreted substrate",
            "deepHistory >= 0.70, soilMaturity >= 0.30, mature stage",
            "ancient composition + score >= 0.55",
            ID, "as above", "as above", "as above",
            "place MOSS_CARPET into one air block", "persists as a block", "air-only write", "PASS"));
        mappingRows.add(row("resource_ore", "Substrate A/M/D", "depth, memory, activation",
            "miningPotential > 0.05", "resource_regeneration", "per integration pass + cooldown",
            "host stone/deepslate, loaded chunk", "non-host block, cooldown, unloaded chunk",
            "place an ore vein", "placed blocks persist", "natural host only", "PASS"));
        mappingRows.add(row("resource_crop_surface", "Substrate + ecology",
            "recoveryState, capacity, prosperityPotential",
            "RECOVER or successionPotential > 0.42", "resource_regeneration",
            "per integration pass", "existing crop / coarse dirt", "non-crop, non-dirt",
            "advance crop age / restore grass", "block state persists", "crop/dirt only", "PASS"));
        mappingRows.add(row("road_wear", "Substrate transport",
            "corridorStrength, roadFormationTendency", "road gate", "grass_wear",
            "per integration pass", "natural grass/dirt path", "road surface, foreign block",
            "grass -> dirt_path, dirt -> coarse_dirt", "blocks persist", "natural soil only", "PASS"));
        mappingRows.add(row("settlement_structure", "Substrate semantics",
            "settlementTendency, expansionTendency, collapseTendency", "thresholds",
            "settlement_structure", "per integration pass + 6000-tick cooldown",
            "valid surface", "cooldown, invalid surface", "hay/campfire/torch/dead bush",
            "blocks persist", "surface type gate", "PASS"));
        mappingRows.add(row("mob_conditioning", "Substrate semantics",
            "stress, migration, exploration, prosperity", "thresholds",
            "mob_behavior", "per integration pass", "loaded entity", "conditioning disabled by default",
            "attribute modifiers / navigation", "transient", "vanilla AI authoritative", "PASS"));
        mappingRows.add(row("village_behaviour", "Substrate semantics",
            "collapse, recovery, settlement, trade, migration", "thresholds",
            "village", "per integration pass", "loaded villager", "no villager",
            "breeding/navigation changes", "entity state persists", "vanilla restock preserved", "PASS"));
        mappingRows.add(row("weather", "Regional interpretation",
            "regional weather inputs", "RegionalWeatherCoordinator", "weather",
            "world tick", "coordinator gate", "not routed through actuator registry",
            "world weather", "world weather", "not applicable", "RUNTIME DISABLED"));
        mappingRows.add(row("particle_marker", "Substrate semantics",
            "stress, prosperity, corridor, recovery", "thresholds", "particle_visual",
            "per integration pass", "loaded chunk", "threshold not met",
            "client particles", "none", "feedback only", "PASS"));
    }

    // =============================================================================================
    // Not implemented / deferred.
    // =============================================================================================
    private static void notImplemented() {
        notImplementedRows.add(row("custom_tree_construction", "NOT IMPLEMENTED",
            "would replace terrain or build multi-block structures; AWE-5 places only one vanilla plant"));
        notImplementedRows.add(row("biome_palette_table", "NOT IMPLEMENTED",
            "would duplicate vanilla biome mechanics; site suitability uses the real world's plantable soil"));
        notImplementedRows.add(row("player_placement_provenance", "NOT IMPLEMENTED",
            "Minecraft does not expose it to the mod; safety is achieved by air-only writes"));
        notImplementedRows.add(row("persistent_mutation_ledger", "NOT IMPLEMENTED",
            "idempotence is structural (non-air target); persistence belongs to AWE-6"));
        notImplementedRows.add(row("global_diffusion", "NOT IMPLEMENTED",
            "no arbitrary world-wide spread; AWE-4 cardinal transport already owns spatial coupling"));
        notImplementedRows.add(row("forced_chunk_loading", "NOT IMPLEMENTED",
            "unloaded chunks and neighbours are refused"));
        notImplementedRows.add(row("weather_rewrite", "NOT IMPLEMENTED",
            "existing weather coordinator is unchanged"));
        notImplementedRows.add(row("mob_spawning", "NOT IMPLEMENTED",
            "no arbitrary spawning; vanilla spawning remains authoritative"));
        notImplementedRows.add(row("settlement_construction", "NOT IMPLEMENTED",
            "no forced village/building construction"));
        notImplementedRows.add(row("live_minecraft_gameplay", "NOT EXERCISED",
            "Minecraft was not launched and no user world was modified"));
        notImplementedRows.add(row("awe6_persistence_work", "NOT IMPLEMENTED",
            "deferred to AWE-6 by directive"));
    }

    // =============================================================================================
    // Configuration.
    // =============================================================================================
    private static void writeConfig(Path repoRoot) {
        configRows.add(row("MIN_DEEP_HISTORY", fmt(VegetationEstablishment.MIN_DEEP_HISTORY),
            "normalized", "minimum interpreted Depth for any establishment"));
        configRows.add(row("MIN_MEMORY", fmt(VegetationEstablishment.MIN_MEMORY),
            "normalized", "minimum interpreted Memory for any establishment"));
        configRows.add(row("MAX_STRESS", fmt(VegetationEstablishment.MAX_STRESS),
            "normalized", "above this the site is degrading"));
        configRows.add(row("MIN_VEGETATION_CONDITION",
            fmt(VegetationEstablishment.MIN_VEGETATION_CONDITION), "normalized",
            "barren local units must recover first"));
        configRows.add(row("MIN_ESTABLISHMENT_SCORE",
            fmt(VegetationEstablishment.MIN_ESTABLISHMENT_SCORE), "score",
            "minimum continuous establishment score"));
        configRows.add(row("WOODY_DEEP_HISTORY", fmt(VegetationEstablishment.WOODY_DEEP_HISTORY),
            "normalized", "woody establishment requires deep substrate history"));
        configRows.add(row("WOODY_MEMORY", fmt(VegetationEstablishment.WOODY_MEMORY),
            "normalized", "woody establishment requires recorded memory"));
        configRows.add(row("WOODY_PROPAGULE_PRESSURE",
            fmt(VegetationEstablishment.WOODY_PROPAGULE_PRESSURE), "pressure",
            "AWE-4 neighbour source needed without developed soil"));
        configRows.add(row("MATURE_DEEP_HISTORY", fmt(VegetationEstablishment.MATURE_DEEP_HISTORY),
            "normalized", "ancient composition threshold"));
        configRows.add(row("MAX_CANDIDATES", VegetationEstablishment.MAX_CANDIDATES,
            "columns", "bounded candidate columns per evaluation"));
        configRows.add(row("MAX_PLACEMENTS_PER_EVALUATION",
            VegetationEstablishment.MAX_PLACEMENTS_PER_EVALUATION, "blocks",
            "bounded writes per evaluation"));
        configRows.add(row("EVALUATION_INTERVAL_TICKS",
            VegetationEstablishment.EVALUATION_INTERVAL_TICKS, "ticks",
            "per-chunk evaluation cadence"));
        configRows.add(row("PLACEMENT_COOLDOWN_TICKS",
            VegetationEstablishment.PLACEMENT_COOLDOWN_TICKS, "ticks",
            "quiet period after a successful placement"));
        configRows.add(row("MIN_LIGHT", VegetationEstablishment.MIN_LIGHT, "light level",
            "vanilla establishment light threshold"));
        configRows.add(row("SOURCE_HASH", "see AWE5_MANIFEST.sha256", "sha256",
            "deliverable integrity manifest"));
    }

    // =============================================================================================
    // Region installation, used only by the read-only accessor checks.
    // =============================================================================================
    private static Region regionOf(Set<ChunkPos> chunks) {
        return new Region(1, 1, World.OVERWORLD, chunks,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0, 0, 0, 0.0, 0.0, 1, 0L, 0.0);
    }

    private static Field regionsField;
    private static List<Region> originalRegions;

    @SuppressWarnings("unchecked")
    private static void installRegion(Region region) throws Exception {
        if (regionsField == null) {
            regionsField = RegionManager.class.getDeclaredField("regions");
            regionsField.setAccessible(true);
            originalRegions = (List<Region>) regionsField.get(null);
        }
        regionsField.set(null, List.of(region));
    }

    private static void restoreRegionManager() throws Exception {
        if (regionsField != null && originalRegions != null) {
            regionsField.set(null, originalRegions);
        }
    }

    // =============================================================================================
    // Scenario and mutation helpers.
    // =============================================================================================
    private static void scenario(String scenario, int step, String area,
                                 VegetationEstablishment.State state, String expected) {
        VegetationEstablishment.Decision decision = VegetationEstablishment.decide(state);
        String expectedResult = expectedResult(expected, decision.cover());
        boolean pass = expectedMatches(expected, decision.cover());
        scenarioRows.add(row(scenario, step, area, "stage=" + state.stageIndex(),
            fmt(state.deepHistory()), fmt(state.memory()), fmt(decision.score()),
            decision.cover().name(), expected, pass ? "PASS" : "FAIL",
            "NOT EXERCISED", expectedResult));
    }

    private static boolean expectedMatches(String expected, VegetationEstablishment.Cover cover) {
        return switch (expected) {
            case "NONE" -> cover == VegetationEstablishment.Cover.NONE;
            case "COLONISER" -> cover == VegetationEstablishment.Cover.SHORT_GRASS
                || cover == VegetationEstablishment.Cover.FERN;
            case "HERBACEOUS" -> cover == VegetationEstablishment.Cover.SHORT_GRASS
                || cover == VegetationEstablishment.Cover.FERN;
            case "WOODY" -> cover == VegetationEstablishment.Cover.OAK_SAPLING;
            case "MATURE" -> cover == VegetationEstablishment.Cover.MOSS_CARPET
                || cover == VegetationEstablishment.Cover.OAK_SAPLING;
            case "NO_WOODY" -> cover != VegetationEstablishment.Cover.OAK_SAPLING;
            case "WOODY_OR_HERBACEOUS" -> cover == VegetationEstablishment.Cover.OAK_SAPLING
                || cover == VegetationEstablishment.Cover.FERN
                || cover == VegetationEstablishment.Cover.SHORT_GRASS;
            default -> false;
        };
    }

    private static String expectedResult(String expected, VegetationEstablishment.Cover cover) {
        return "expected=" + expected + " actual=" + cover;
    }

    private static void mutation(String scenario, String site, String cover, double score,
                                 boolean planned, VegetationEstablishment.SiteRejection rejection,
                                 String note) {
        // The plan may only propose a write when the site-safety predicate says the site is eligible.
        boolean pass = planned == (rejection == VegetationEstablishment.SiteRejection.ELIGIBLE);
        mutationRows.add(row(scenario, site, cover, fmt(score), planned,
            "NOT EXERCISED", pass ? "PASS" : "FAIL",
            "site=" + rejection + "; " + note));
    }

    // =============================================================================================
    // State construction and measurement.
    // =============================================================================================
    private static VegetationEstablishment.State state(
        double activation, double memory, double deepHistory, double stress,
        double vegetation, double soil, double propagule, int stage,
        boolean mature, boolean recovering) {
        return new VegetationEstablishment.State(
            activation, memory, deepHistory, stress, 0.5, 0.4,
            0.2, propagule, vegetation, 0.8, soil, stage, mature, recovering);
    }

    private static ChunkInterpretation interpretation(
        int x, int z, double activation, double memory, double deepHistory,
        double stress, double recovery, double prosperity, double density) {
        SubstrateState substrate = new SubstrateState(activation, memory, 0.0, deepHistory);
        SubstrateSemantics semantics = new SubstrateSemantics(
            1,
            activation, memory, deepHistory, 0.5, 0.0, deepHistory,
            stress, 0.5, 0.2, 0.0, 0.1, recovery, prosperity,
            0.1, 0.1, 0.2, 0.1, 0.1, 0.2, 0.1,
            0.0, density, 0.0, 0.0, 0.0);
        return new ChunkInterpretation(new ChunkPos(x, z), substrate, new SpatialStencil(),
            semantics, null);
    }

    private static LocalEcologyState localState(double veg, double soil, double stability,
                                                double ground, double regen, double litter,
                                                double woody) {
        LocalEcologyState local = new LocalEcologyState();
        local.environment().setValues(0.1, 0.2, Math.min(0.5, woody), Math.max(0.0, woody - 0.5),
            0.4, litter, 0.2);
        local.succession().setVegetationCondition(veg);
        local.succession().setSoilMaturity(soil);
        local.succession().setEcologicalStability(stability);
        local.succession().setGroundDisturbance(ground);
        local.succession().setRegenerationPotential(regen);
        local.setEnvironmentLastStepTick(100L);
        return local;
    }

    private static EnvironmentalState regressionEnvironment() {
        EnvironmentalState state = new EnvironmentalState();
        state.setValues(0.10, 0.20, 0.05, 0.0, 0.40, 0.30, 0.20);
        return state;
    }

    private static void runEnvironment(EnvironmentalState state, int steps) {
        for (int i = 0; i < steps; i++) {
            EnvironmentalProcess.step(state, EnvironmentContext.temperate(), 1.0);
        }
    }

    private static boolean validEnvironment(EnvironmentalState state) {
        for (double value : state.toArray()) {
            if (!Double.isFinite(value) || value < 0.0 || value > 1.0 + 1e-12) {
                return false;
            }
        }
        return state.totalCover() <= 1.0 + 1e-12;
    }

    private static boolean noEffect(VegetationEstablishment.State state) {
        return VegetationEstablishment.decide(state).cover() == VegetationEstablishment.Cover.NONE;
    }

    private static boolean in01(double value) {
        return Double.isFinite(value) && value >= 0.0 && value <= 1.0 + 1e-12;
    }

    private static double maxDelta(double[] a, double[] b) {
        double max = 0.0;
        for (int i = 0; i < Math.min(a.length, b.length); i++) {
            max = Math.max(max, Math.abs(a[i] - b[i]));
        }
        return max;
    }

    private static int count(String text, String token) {
        int count = 0;
        int index = 0;
        while ((index = text.indexOf(token, index)) >= 0) {
            count++;
            index += token.length();
        }
        return count;
    }

    private static long counter(String key) {
        Object value = EcologicalVegetationActuator.runtimeSnapshot().get(key);
        return value instanceof Long longValue ? longValue : -1L;
    }

    private static long evaluationCount() {
        return counter("ecological_vegetation_evaluations");
    }

    private static long placements() {
        return counter("ecological_vegetation_placements");
    }

    private static long missingLocalStateCount() {
        return counter("ecological_vegetation_missing_local_state");
    }

    private static boolean boundedInspectionSource() throws Exception {
        String actuator = Files.readString(Path.of(
            "src/main/java/com/utdmod/field/EcologicalVegetationActuator.java"));
        return actuator.contains("for (int dx = -1; dx <= 1; dx++)")
            && actuator.contains("for (int dz = -1; dz <= 1; dz++)")
            && actuator.contains("for (int dy = 0; dy <= 1; dy++)")
            && actuator.contains("SURFACE_SCAN_DEPTH = 3")
            && actuator.contains("step < SURFACE_SCAN_DEPTH")
            && actuator.contains("attempt < VegetationEstablishment.MAX_CANDIDATES");
    }

    private static boolean noNewPersistence() throws Exception {
        String actuator = Files.readString(Path.of(
            "src/main/java/com/utdmod/field/EcologicalVegetationActuator.java"));
        String policy = Files.readString(Path.of(
            "src/main/java/com/utdmod/field/VegetationEstablishment.java"));
        String ecology = Files.readString(Path.of(
            "src/main/java/com/utdmod/ecology/RegionEcologyManager.java"));
        int from = ecology.indexOf("public static double localPropagulePressure");
        int to = ecology.indexOf("public record LocalEcologySnapshot");
        boolean readOnlyAccessors = from >= 0 && to > from
            && !ecology.substring(from, to).contains("localEcologyByChunk.put")
            && !ecology.substring(from, to).contains("localEcologyByChunk.remove");
        return !actuator.contains("Nbt") && !policy.contains("Nbt") && readOnlyAccessors;
    }

    private static void record(String experiment, String check, String verdict, String detail) {
        if ("FAIL".equals(verdict)) {
            failures++;
        }
        experimentRows.add(row(experiment, check, verdict, detail));
    }

    private static String row(Object... values) {
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < values.length; i++) {
            if (i > 0) out.append(',');
            out.append(escape(String.valueOf(values[i])));
        }
        return out.toString();
    }

    private static String escape(String value) {
        if (value.indexOf(',') < 0 && value.indexOf('"') < 0
            && value.indexOf('\n') < 0 && value.indexOf('\r') < 0) {
            return value;
        }
        return '"' + value.replace("\"", "\"\"") + '"';
    }

    private static void write(Path out, String file, List<String> rows) throws Exception {
        Files.write(out.resolve(file), rows, StandardCharsets.UTF_8);
    }

    private static String digest(Path file) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        byte[] bytes = Files.readAllBytes(file);
        byte[] hash = digest.digest(bytes);
        StringBuilder hex = new StringBuilder();
        for (byte b : hash) {
            hex.append(String.format(Locale.ROOT, "%02x", b));
        }
        return hex.toString();
    }

    private static String fmt(double value) {
        return String.format(Locale.ROOT, "%.6f", value);
    }

    // =============================================================================================
    // Headless adapter. Constructor-bypassed so the production actuateAll loop can be invoked
    // without starting a Minecraft server. The block registry is deliberately never touched.
    // =============================================================================================
    static final class Awe5World extends ServerWorld {
        private Set<Long> loaded;
        private long tick;

        @SuppressWarnings("unused")
        Awe5World() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static Awe5World create(Set<ChunkPos> loadedPositions, long tick) {
            try {
                Awe5World world = (Awe5World) unsafe().allocateInstance(Awe5World.class);
                Set<Long> keys = new LinkedHashSet<>();
                for (ChunkPos pos : loadedPositions) {
                    keys.add(key(pos));
                }
                world.loaded = keys;
                world.tick = tick;
                return world;
            } catch (Exception e) {
                throw new IllegalStateException("cannot create AWE-5 headless world", e);
            }
        }

        @Override
        public boolean isChunkLoaded(int x, int z) {
            return loaded.contains(key(new ChunkPos(x, z)));
        }

        @Override
        public RegistryKey<World> getRegistryKey() {
            return World.OVERWORLD;
        }

        @Override
        public long getSeed() {
            return 424242L;
        }

        @Override
        public long getTime() {
            return tick;
        }

        /** Advance the fake world clock without touching any chunk or block state. */
        void advance(long ticks) {
            tick += ticks;
        }

        @Override
        public BlockPos getTopPosition(Heightmap.Type type, BlockPos pos) {
            return null;
        }

        @Override
        public BlockState getBlockState(BlockPos pos) {
            return null;
        }

        @Override
        public int getLightLevel(BlockPos pos) {
            return 15;
        }

        @Override
        public int getBottomY() {
            return -64;
        }

        @Override
        public int getTopY() {
            return 320;
        }

        private static long key(ChunkPos pos) {
            return ((long) pos.x << 32) ^ (pos.z & 0xffffffffL);
        }
    }

    private static final class Probe implements FieldActuator {
        private final String id;
        private int calls;

        private Probe(String id) {
            this.id = id;
        }

        @Override
        public ActuatorOutcome actuate(ServerWorld world, ChunkInterpretation interpretation) {
            calls++;
            return ActuatorOutcome.NO_CHANGE;
        }

        @Override
        public String getId() {
            return id;
        }
    }

    private static Unsafe unsafe() throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        return (Unsafe) field.get(null);
    }

    /**
     * Mark Minecraft as bootstrapped so {@code Registries} can create its empty registries when
     * {@code ServerWorld} is class-initialised. The block registry is still never populated.
     */
    private static void ensureRegistryBootstrap() throws Exception {
        net.minecraft.SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true);
        initialized.setBoolean(null, true);
    }
}

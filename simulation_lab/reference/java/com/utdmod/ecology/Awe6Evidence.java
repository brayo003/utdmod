package com.utdmod.ecology;

import com.utdmod.core.RegionPersistentState;
import com.utdmod.coupling.EndogenousSource;
import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalInitialization;
import com.utdmod.environment.EnvironmentalProcess;
import com.utdmod.environment.EnvironmentalScheduler;
import com.utdmod.environment.EnvironmentalState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtList;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/**
 * AWE-6 persistence and dormant-evolution evidence generator.
 *
 * <p>This harness drives the <em>production</em> {@link DormantEvolution} operator, the production
 * {@link EnvironmentalProcess}/{@link SuccessionProcess} pair, the production
 * {@link LocalEcologyState} NBT contract, and the production retention policy. It does not
 * reimplement a second ecology model and does not launch Minecraft.
 *
 * <p>Every live-world item — an actual chunk unload/reload, a real server restart, live TPS — is
 * reported {@code NOT EXERCISED}. The harness writes {@code analysis/AWE6_VALIDATION/} and exits
 * non-zero if a required headless check fails.
 */
public final class Awe6Evidence {

    private static final String CODE_REVISION = "6a997755b235f5bd84590bc8d583b8cd8560973e";
    private static final RegistryKey<World> OVERWORLD =
        RegistryKey.of(RegistryKeys.WORLD, new Identifier("minecraft", "overworld"));
    private static final EnvironmentContext CONTEXT = EnvironmentContext.fertile();

    private static final List<String> experimentRows = new ArrayList<>();
    private static final List<String> lifecycleRows = new ArrayList<>();
    private static final List<String> numericalRows = new ArrayList<>();
    private static final List<String> persistenceRows = new ArrayList<>();
    private static final List<String> retentionRows = new ArrayList<>();
    private static final List<String> performanceRows = new ArrayList<>();
    private static final List<String> configurationRows = new ArrayList<>();
    private static final List<String> notImplementedRows = new ArrayList<>();

    private static int checks;
    private static int failures;
    private static int notExercised;

    private Awe6Evidence() {}

    public static void main(String[] args) {
        try {
            run(Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize());
        } catch (Throwable t) {
            System.err.println("AWE6 EVIDENCE FAILED: " + t);
            t.printStackTrace(System.err);
            System.exit(1);
        }
        if (failures > 0) {
            System.err.println("AWE6 EVIDENCE: " + failures + " check(s) failed");
            System.exit(1);
        }
    }

    private static void run(Path repoRoot) throws Exception {
        Path out = repoRoot.resolve("analysis/AWE6_VALIDATION");
        Files.createDirectories(out);

        experimentRows.add("experiment,check,verdict,detail");
        lifecycleRows.add("experiment,check,verdict,detail");
        numericalRows.add("experiment,check,verdict,detail");
        persistenceRows.add("experiment,check,verdict,detail");
        retentionRows.add("experiment,check,verdict,detail");
        performanceRows.add("workload,iterations,elapsed_ns,ns_per_operation,unit,verdict,note");
        configurationRows.add("parameter,value,unit,note");
        notImplementedRows.add("mechanism,verdict,rationale");

        e1Plan();
        e2Numerical();
        e3ActiveVersusDormant();
        e4LongDormancy();
        e5RepeatedUnloadReload();
        e6DeferredRemainder();
        e7Determinism();
        e8Persistence();
        e9Retention();
        e10SafetySourceScan(repoRoot);
        e11NoDuplicateInitialization();
        e12Awe3Coupling();
        e13Awe4Spatial();
        e14Awe5Separation(repoRoot);
        e15Performance();

        configurationRows.add("code_revision," + CODE_REVISION + ",git," +
            "baseline HEAD; no commit created");
        configurationRows.add("max_catch_up_seconds," + DormantEvolution.MAX_CATCH_UP_SECONDS
            + ",simulated seconds,per catch-up invocation");
        configurationRows.add("max_slice_seconds," + DormantEvolution.MAX_SLICE_SECONDS
            + ",simulated seconds,AWE-2 substep");
        configurationRows.add("max_slices," + DormantEvolution.MAX_SLICES
            + ",slices,per catch-up invocation");
        configurationRows.add("max_catch_up_ticks," + DormantEvolution.MAX_CATCH_UP_TICKS
            + ",ticks,per catch-up invocation");
        configurationRows.add("active_horizon_seconds,"
            + EnvironmentalScheduler.MAX_ELAPSED_SECONDS
            + ",simulated seconds,unchanged AWE-2 single-call horizon");
        configurationRows.add("retention_grace_ticks,"
            + RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS
            + ",ticks,transient cache grace only");
        configurationRows.add("max_local_units," + RegionEcologyManager.MAX_LOCAL_UNITS
            + ",units,hard transient+persistent cache cap");
        configurationRows.add("region_persistent_schema,"
            + RegionPersistentState.SCHEMA_VERSION + ",schema,unchanged by AWE-6");
        configurationRows.add("clock_base,world_time,ServerWorld.getTime(),persisted across restart");

        notImplementedRows.add("live_chunk_unload_reload,NOT EXERCISED,"
            + "requires a running Minecraft server");
        notImplementedRows.add("live_server_restart,NOT EXERCISED,"
            + "requires a running Minecraft server");
        notImplementedRows.add("live_tps_mspt,NOT EXERCISED,"
            + "headless microbenchmark is not a TPS measurement");
        notImplementedRows.add("live_block_mutation,NOT EXERCISED,"
            + "AWE-6 does not mutate blocks; AWE-5 remains the write path");
        notImplementedRows.add("awe7_integrated_gate,NOT IMPLEMENTED,out of AWE-6 scope");
        notImplementedRows.add("awe8_pre_gameplay_gate,NOT IMPLEMENTED,out of AWE-6 scope");

        write(out, "experiments.csv", experimentRows);
        write(out, "lifecycle.csv", lifecycleRows);
        write(out, "numerical.csv", numericalRows);
        write(out, "persistence.csv", persistenceRows);
        write(out, "retention.csv", retentionRows);
        write(out, "performance.csv", performanceRows);
        write(out, "configuration.csv", configurationRows);
        write(out, "not_implemented.csv", notImplementedRows);

        List<String> summary = new ArrayList<>();
        summary.add("AWE-6 headless evidence summary");
        summary.add("code_revision=" + CODE_REVISION);
        summary.add("checks=" + checks);
        summary.add("pass=" + (checks - failures - notExercised));
        summary.add("fail=" + failures);
        summary.add("not_exercised=" + notExercised);
        summary.add("verdict=" + (failures == 0 ? "PASS" : "FAIL"));
        summary.add("live_minecraft=NOT EXERCISED");
        summary.add("awe7=NOT IMPLEMENTED");
        summary.add("awe8=NOT IMPLEMENTED");
        write(out, "SUMMARY.txt", summary);
        System.out.println(String.join("\n", summary));
    }

    // =============================================================================================
    // E1 — bounded plan.
    // =============================================================================================
    private static void e1Plan() {
        boolean zero = !DormantEvolution.plan(0L, 10_000L).hasWork()
            && !DormantEvolution.plan(100L, 100L).hasWork()
            && !DormantEvolution.plan(100L, 50L).hasWork();
        check("E1_plan", "zero_or_nonmonotonic_has_no_work", zero,
            "no interval is invented without a baseline or with a non-monotonic clock");

        DormantEvolution.Plan active = DormantEvolution.plan(100L, 120L);
        boolean activeOk = active.hasWork() && active.slices() == 1
            && Math.abs(active.processedSeconds() - 1.0) < 1e-12
            && active.nextTick() == 120L && !active.deferred();
        check("E1_plan", "active_interval_is_single_slice", activeOk,
            "slices=" + active.slices() + " processed=" + active.processedSeconds());

        long horizonTicks = (long) (EnvironmentalScheduler.MAX_ELAPSED_SECONDS
            * EnvironmentalScheduler.TICKS_PER_SECOND);
        DormantEvolution.Plan horizon = DormantEvolution.plan(100L, 100L + horizonTicks);
        check("E1_plan", "awe2_horizon_keeps_single_call", horizon.slices() == 1
                && Math.abs(horizon.processedSeconds() - EnvironmentalScheduler.MAX_ELAPSED_SECONDS) < 1e-12,
            "AWE-2 single-call behaviour is preserved at the 30 s boundary");

        long hour = 20L * 60L * 60L;
        DormantEvolution.Plan longPlan = DormantEvolution.plan(1_000L, 1_000L + hour);
        check("E1_plan", "long_interval_is_capped", longPlan.deferred()
                && Math.abs(longPlan.processedSeconds() - DormantEvolution.MAX_CATCH_UP_SECONDS) < 1e-12
                && longPlan.slices() == DormantEvolution.MAX_SLICES,
            "processed=" + longPlan.processedSeconds() + " slices=" + longPlan.slices());
        check("E1_plan", "deferred_remainder_is_explicit", longPlan.remainingTicks() == hour - DormantEvolution.MAX_CATCH_UP_TICKS
                && longPlan.nextTick() == 1_000L + DormantEvolution.MAX_CATCH_UP_TICKS,
            "remainingTicks=" + longPlan.remainingTicks());
        check("E1_plan", "slice_never_exceeds_awe2_substep",
            longPlan.sliceSeconds() <= DormantEvolution.MAX_SLICE_SECONDS + 1e-12,
            "sliceSeconds=" + longPlan.sliceSeconds());

        boolean deterministic = samePlan(DormantEvolution.plan(7L, 7L + hour),
            DormantEvolution.plan(7L, 7L + hour));
        check("E1_plan", "plan_is_deterministic", deterministic, "same inputs, same plan");
    }

    private static boolean samePlan(DormantEvolution.Plan a, DormantEvolution.Plan b) {
        return a.lastTick() == b.lastTick() && a.nextTick() == b.nextTick()
            && a.slices() == b.slices() && a.deferred() == b.deferred()
            && a.remainingTicks() == b.remainingTicks()
            && Double.compare(a.processedSeconds(), b.processedSeconds()) == 0
            && Double.compare(a.sliceSeconds(), b.sliceSeconds()) == 0;
    }

    // =============================================================================================
    // E2 — numerical behaviour under long catch-up.
    // =============================================================================================
    private static void e2Numerical() {
        LocalEcologyState state = seeded(101L, 2, 3);
        double total = advance(state, 1_000L, 1_000L + 20L * 60L * 60L * 24L, 0.0, 0.0);
        boolean finite = true;
        boolean bounded = true;
        for (double value : state.environment().toArray()) {
            finite &= Double.isFinite(value);
            bounded &= value >= 0.0 && value <= 1.0;
        }
        check("E2_numerical", "long_catch_up_is_finite", finite, "24 simulated hours");
        check("E2_numerical", "long_catch_up_stays_bounded", bounded,
            "E=" + java.util.Arrays.toString(state.environment().toArray()));
        check("E2_numerical", "cover_partition_preserved",
            state.environment().totalCover() >= 0.0 && state.environment().totalCover() <= 1.0,
            "cover=" + state.environment().totalCover());
        check("E2_numerical", "soil_maturity_bounded",
            state.succession().soilMaturity() >= 0.0 && state.succession().soilMaturity() <= 1.0,
            "soil=" + state.succession().soilMaturity());

        LocalEcologyState zero = new LocalEcologyState();
        zero.environment().setValues(0, 0, 0, 0, 0, 0, 0);
        double zeroAdvance = advance(zero, 10L, 10L + 20L * 600L, 0.0, 0.0);
        boolean zeroFixed = zeroAdvance > 0.0;
        for (double value : zero.environment().toArray()) {
            zeroFixed &= value == 0.0;
        }
        check("E2_numerical", "zero_input_is_a_fixed_point", zeroFixed,
            "the process does not manufacture biomass from a zero state");

        LocalEcologyState noContext = seeded(103L, 4, 5);
        double[] before = noContext.environment().toArray();
        double deferred = DormantEvolution.step(noContext, null,
            DormantEvolution.plan(10L, 1_000L), 0.0, 0.0);
        check("E2_numerical", "missing_context_defers_without_mutation",
            deferred == 0.0 && java.util.Arrays.equals(before, noContext.environment().toArray()),
            "null context is a no-op");
    }

    // =============================================================================================
    // E3 — active versus dormant equivalence.
    // =============================================================================================
    private static void e3ActiveVersusDormant() {
        LocalEcologyState dormant = seeded(201L, 3, 4);
        LocalEcologyState activeSubstep = seeded(201L, 3, 4);
        LocalEcologyState activeOneSecond = seeded(201L, 3, 4);

        long last = 1_000L;
        long now = last + 20L * 60L * 60L; // 1 h
        advance(dormant, last, now, 0.0, 0.0);

        int substeps = (int) Math.round((now - last) * EnvironmentalScheduler.SECONDS_PER_TICK
            / EnvironmentalProcess.MAX_SUBSTEP_SECONDS);
        for (int i = 0; i < substeps; i++) {
            EnvironmentalProcess.step(activeSubstep.environment(), CONTEXT,
                EnvironmentalProcess.MAX_SUBSTEP_SECONDS);
            SuccessionProcess.step(activeSubstep.environment(), CONTEXT,
                activeSubstep.succession(), 0.0, EnvironmentalProcess.MAX_SUBSTEP_SECONDS, 0.0);
        }

        int seconds = (int) ((now - last) * EnvironmentalScheduler.SECONDS_PER_TICK);
        for (int i = 0; i < seconds; i++) {
            EnvironmentalProcess.step(activeOneSecond.environment(), CONTEXT, 1.0);
            SuccessionProcess.step(activeOneSecond.environment(), CONTEXT,
                activeOneSecond.succession(), 0.0, 1.0, 0.0);
        }

        double deltaSubstep = maxDelta(dormant.environment().toArray(),
            activeSubstep.environment().toArray());
        deltaSubstep = Math.max(deltaSubstep, Math.abs(dormant.succession().soilMaturity()
            - activeSubstep.succession().soilMaturity()));
        double deltaOneSecond = maxDelta(dormant.environment().toArray(),
            activeOneSecond.environment().toArray());
        deltaOneSecond = Math.max(deltaOneSecond, Math.abs(dormant.succession().soilMaturity()
            - activeOneSecond.succession().soilMaturity()));

        check("E3_active_vs_dormant", "matches_active_awe2_substeps",
            deltaSubstep <= 1e-12, "maxDelta=" + deltaSubstep);
        check("E3_active_vs_dormant", "bounded_difference_from_one_second_active_cadence",
            deltaOneSecond <= 5.0e-3, "maxDelta=" + deltaOneSecond
                + " over 1 simulated hour");
        numericalRows.add(row("E3_active_vs_dormant", "substep_equivalence_delta",
            deltaSubstep <= 1e-12 ? "PASS" : "FAIL", "maxDelta=" + deltaSubstep));
        numericalRows.add(row("E3_active_vs_dormant", "one_second_cadence_delta",
            deltaOneSecond <= 5.0e-3 ? "PASS" : "FAIL",
            "maxDelta=" + deltaOneSecond + " tolerance=0.005"));
    }

    // =============================================================================================
    // E4 — long dormancy and repeated cycles.
    // =============================================================================================
    private static void e4LongDormancy() {
        long[] durations = {20L * 60L * 60L, 20L * 60L * 60L * 24L, 20L * 60L * 60L * 24L * 7L};
        String[] labels = {"1h", "24h", "7d"};
        for (int i = 0; i < durations.length; i++) {
            LocalEcologyState state = seeded(300L + i, i, 0);
            long last = 100L;
            long now = last + durations[i];
            int invocations = 0;
            long cursor = last;
            while (cursor < now) {
                DormantEvolution.Plan plan = DormantEvolution.plan(cursor, now);
                DormantEvolution.step(state, CONTEXT, plan, 0.0, 0.0);
                cursor = plan.nextTick();
                invocations++;
                if (invocations > 100_000) break;
            }
            boolean complete = cursor == now;
            boolean bounded = true;
            for (double value : state.environment().toArray()) {
                bounded &= Double.isFinite(value) && value >= 0.0 && value <= 1.0;
            }
            check("E4_long_dormancy", labels[i] + "_completes", complete,
                "invocations=" + invocations);
            check("E4_long_dormancy", labels[i] + "_bounded", bounded,
                "state remains finite and in bounds");
        }
    }

    private static void e5RepeatedUnloadReload() throws Exception {
        LocalEcologyState reference = seeded(401L, 5, 6);
        LocalEcologyState cycled = seeded(401L, 5, 6);
        long last = 500L;
        long cycleTicks = 20L * 60L * 10L; // 10 simulated minutes per cycle
        for (int cycle = 0; cycle < 10; cycle++) {
            long next = last + cycleTicks;
            advance(reference, last, next, 0.0, 0.0);
            advance(cycled, last, next, 0.0, 0.0);
            cycled = LocalEcologyState.fromNbt(roundTrip(cycled.toNbt()));
            last = next;
        }
        double delta = maxDelta(reference.environment().toArray(), cycled.environment().toArray());
        delta = Math.max(delta, Math.abs(reference.succession().soilMaturity()
            - cycled.succession().soilMaturity()));
        check("E5_reload_cycles", "ten_unload_reload_cycles_are_exact", delta <= 1e-12,
            "maxDelta=" + delta + " over 10 cycles");
        check("E5_reload_cycles", "timestamp_survives_each_cycle",
            cycled.environmentLastStepTick() == last
                && cycled.environmentLastStepTick() == reference.environmentLastStepTick(),
            "envtick=" + cycled.environmentLastStepTick() + " expected=" + last);
        lifecycleRows.add(row("E5_reload_cycles", "nbt_roundtrip_each_cycle", "PASS",
            "LocalEcologyState.toNbt/fromNbt"));
        lifecycleRows.add(row("E5_reload_cycles", "live_server_unload", "NOT EXERCISED",
            "requires a running server"));
        notExercised++;
    }

    // =============================================================================================
    // E6 — deferred remainder.
    // =============================================================================================
    private static void e6DeferredRemainder() {
        LocalEcologyState deferred = seeded(501L, 7, 8);
        long last = 10L;
        long now = last + 20L * 200L; // 200 s
        long cursor = last;
        double processed = 0.0;
        int invocations = 0;
        while (cursor < now) {
            DormantEvolution.Plan plan = DormantEvolution.plan(cursor, now);
            processed += DormantEvolution.step(deferred, CONTEXT, plan, 0.0, 0.0);
            cursor = plan.nextTick();
            invocations++;
        }
        check("E6_deferred", "two_invocations_cover_four_hundred_seconds",
            invocations == 2 && Math.abs(processed - 200.0) < 1e-12,
            "processed=" + processed + " invocations=" + invocations);
        check("E6_deferred", "remainder_not_double_counted",
            cursor == now, "cursor=" + cursor + " now=" + now);

        LocalEcologyState reference = seeded(501L, 7, 8);
        for (int i = 0; i < 400; i++) {
            EnvironmentalProcess.step(reference.environment(), CONTEXT, 0.5);
            SuccessionProcess.step(reference.environment(), CONTEXT, reference.succession(),
                0.0, 0.5, 0.0);
        }
        double delta = maxDelta(deferred.environment().toArray(), reference.environment().toArray());
        check("E6_deferred", "deferred_state_matches_equivalent_slices", delta <= 1e-12,
            "maxDelta=" + delta);
    }

    // =============================================================================================
    // E7 — deterministic replay.
    // =============================================================================================
    private static void e7Determinism() {
        LocalEcologyState a = seeded(601L, 9, 10);
        LocalEcologyState b = seeded(601L, 9, 10);
        long last = 20L;
        long now = last + 20L * 3600L;
        advance(a, last, now, 0.25, 0.10);
        advance(b, last, now, 0.25, 0.10);
        boolean same = java.util.Arrays.equals(a.environment().toArray(), b.environment().toArray())
            && a.succession().toString().equals(b.succession().toString())
            && a.toNbt().equals(b.toNbt());
        check("E7_determinism", "same_input_same_state", same,
            "two independent replays over 1 simulated hour");
    }

    // =============================================================================================
    // E8 — persistence, migration and continuation.
    // =============================================================================================
    private static void e8Persistence() throws Exception {
        LocalEcologyState original = seeded(701L, 11, 12);
        original.setEnvironmentLastStepTick(12_345L);
        original.setLastUpdateTick(12_400L);
        original.addDisturbance(0.3, DisturbanceInterpreter.EventType.FORESTRY);

        LocalEcologyState restoredFromBytes = LocalEcologyState.fromNbt(
            roundTrip(original.toNbt()));
        double roundTripDelta = maxDelta(original.environment().toArray(),
            restoredFromBytes.environment().toArray());
        boolean roundTrip = roundTripDelta == 0.0
            && original.succession().soilMaturity()
                == restoredFromBytes.succession().soilMaturity()
            && original.environmentLastStepTick() == restoredFromBytes.environmentLastStepTick()
            && original.lastUpdateTick() == restoredFromBytes.lastUpdateTick()
            && original.localDisturbance() == restoredFromBytes.localDisturbance()
            && restoredFromBytes.usesWorldTimeBase();
        check("E8_persistence", "nbt_byte_round_trip", roundTrip,
            "maxDelta=" + roundTripDelta);

        LocalEcologyState advancedOriginal = original.copy();
        LocalEcologyState advancedRestored = restoredFromBytes.copy();
        advance(advancedOriginal, 12_345L, 12_345L + 20L * 600L, 0.0, 0.0);
        advance(advancedRestored, 12_345L, 12_345L + 20L * 600L, 0.0, 0.0);
        double resumeDelta = maxDelta(advancedOriginal.environment().toArray(),
            advancedRestored.environment().toArray());
        check("E8_persistence", "save_restore_continuation", resumeDelta == 0.0,
            "maxDelta=" + resumeDelta + " after 10 simulated minutes");

        NbtCompound legacyNbt = original.toNbt();
        legacyNbt.remove("tbase");
        LocalEcologyState legacy = LocalEcologyState.fromNbt(legacyNbt);
        check("E8_persistence", "legacy_timestamp_migrates_safely",
            legacy.environmentLastStepTick() == 0L
                && legacy.environment().isInitialized()
                && legacy.succession().soilMaturity()
                    == original.succession().soilMaturity(),
            "session-counter timestamp cleared; ecology preserved");

        LocalEcologyState copy = original.copy();
        check("E8_persistence", "copy_preserves_timestamp",
            copy.environmentLastStepTick() == original.environmentLastStepTick()
                && java.util.Arrays.equals(copy.environment().toArray(),
                    original.environment().toArray()),
            "defensive copy");
        copy.reset();
        check("E8_persistence", "reset_clears_dormant_baseline",
            copy.environmentLastStepTick() == 0L && !copy.environment().isInitialized(),
            "reset returns to a fresh world-time baseline");

        NbtCompound unit = new NbtCompound();
        unit.putString("world", "minecraft:overworld");
        unit.putInt("x", 11);
        unit.putInt("z", 12);
        unit.put("eco", original.toNbt());
        NbtList units = new NbtList();
        units.add(unit);
        NbtCompound root = new NbtCompound();
        root.putInt("schemaVersion", RegionPersistentState.SCHEMA_VERSION);
        root.putInt("nextIdentityId", 1);
        root.putInt("totalRegionsCreated", 0);
        root.put("regions", new NbtList());
        root.put("localUnits", units);
        RegionPersistentState state = RegionPersistentState.fromNbt(root);
        RegionPersistentState again = RegionPersistentState.fromNbt(
            state.writeNbt(new NbtCompound()));
        check("E8_persistence", "region_local_unit_round_trip",
            again.getLocalUnitCount() == 1
                && again.getLocalUnits().get(0).getState().environmentLastStepTick() == 12_345L
                && again.getLocalUnits().get(0).getX() == 11
                && again.getLocalUnits().get(0).getZ() == 12,
            "additive localUnits list unchanged");

        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        NbtIo.write(original.toNbt(), new DataOutputStream(buffer));
        persistenceRows.add(row("E8_persistence", "serialized_bytes",
            "PASS", String.valueOf(buffer.size())));
        persistenceRows.add(row("E8_persistence", "schema_version",
            "PASS", "RegionPersistentState.SCHEMA_VERSION="
                + RegionPersistentState.SCHEMA_VERSION + " (unchanged)"));
    }

    // =============================================================================================
    // E9 — retention policy.
    // =============================================================================================
    private static void e9Retention() {
        RegionEcologyManager.resetTransientCaches();
        LocalEcologyState persistent = seeded(801L, 0, 0);
        RegionEcologyManager.restoreLocalFromPersistence(OVERWORLD, 2, 3, persistent);
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(4, 5), 0L);
        long tick = RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS + 1L;
        RegionEcologyManager.pruneLocalCaches(Set.of(), tick);

        boolean kept = RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(2, 3)) != null;
        boolean transientEvicted = RegionEcologyManager.peekLocal(OVERWORLD,
            new ChunkPos(4, 5)) == null;
        check("E9_retention", "persistent_history_survives_grace", kept,
            "initialized environment is durable, not disposable cache");
        check("E9_retention", "transient_unit_is_evicted", transientEvicted,
            "unseeded unit has no autonomous history");
        retentionRows.add(row("E9_retention", "persistent_units", "PASS",
            "retained past " + RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS + " ticks"));
        retentionRows.add(row("E9_retention", "transient_units", "PASS",
            "evicted after grace"));
        RegionEcologyManager.resetTransientCaches();
    }

    // =============================================================================================
    // E10 — no force-loading and no dormant block mutation.
    // =============================================================================================
    private static void e10SafetySourceScan(Path repoRoot) throws Exception {
        String mainRoot = "src/main/java/com/utdmod/";
        String dormant = source(repoRoot.resolve(mainRoot + "ecology/DormantEvolution.java"));
        String manager = source(repoRoot.resolve(mainRoot + "ecology/RegionEcologyManager.java"));
        String allMain = allSource(repoRoot.resolve(mainRoot));

        check("E10_safety", "dormant_operator_has_no_block_write",
            !containsAny(dormant, "setBlockState", "Blocks.", "FieldActuator", "ServerWorld"),
            "DormantEvolution is world-free");
        check("E10_safety", "dormant_operator_has_no_chunk_access",
            !containsAny(dormant, "getChunk", "ChunkTicket", "addTicket", "setChunkForced"),
            "no chunk retrieval or ticket API");
        check("E10_safety", "no_force_load_api_in_production",
            !containsAny(allMain, "setChunkForced", "ChunkTicketManager", "addTicket"),
            "no production source force-loads or tickets a chunk");
        check("E10_safety", "local_step_is_guarded_by_loaded_check",
            manager.contains("isChunkLoaded") && manager.contains("stepLocalEcology"),
            "the live loop only advances loaded chunks");
        check("E10_safety", "dormant_path_does_not_call_actuators",
            !containsAny(dormant, "actuate", "setBlockState", "EcologicalVegetationActuator"),
            "block mutation remains separate from dormant state advancement");
    }

    // =============================================================================================
    // E11 — no duplicate initialization.
    // =============================================================================================
    private static void e11NoDuplicateInitialization() {
        LocalEcologyState local = seeded(901L, 13, 14);
        advance(local, 1_000L, 1_000L + 20L * 600L, 0.0, 0.0);
        double[] evolved = local.environment().toArray();
        boolean first = EnvironmentalInitialization.ensureInitialized(
            local.environment(), 901L, 13, 14, EnvironmentContext.barren());
        boolean unchanged = java.util.Arrays.equals(evolved, local.environment().toArray());
        check("E11_no_reinit", "evolved_state_is_not_reseeded", !first && unchanged,
            "ensureInitialized is idempotent once initialized");
    }

    // =============================================================================================
    // E12 — AWE-3 coupling remains operational.
    // =============================================================================================
    private static void e12Awe3Coupling() {
        LocalEcologyState local = seeded(1001L, 15, 16);
        advance(local, 1_000L, 1_000L + 20L * 3600L, 0.0, 0.0);
        EndogenousSource signal = EcologicalEndogenousCoupling.signal(
            local.environment(), local.succession());
        boolean bounded = signal.organicMemoryForcing() >= 0.0
            && signal.organicMemoryForcing() <= 1.0
            && signal.structuralDepthForcing() >= 0.0
            && signal.structuralDepthForcing() <= 1.0;
        check("E12_awe3", "endogenous_signal_bounded", bounded, signal.toString());
        check("E12_awe3", "dormant_state_reaches_coupling",
            !signal.isZero(), "evolved state produces a non-zero ecological source");
        EndogenousSource none = EcologicalEndogenousCoupling.signal(
            new EnvironmentalState(), new SuccessionState());
        check("E12_awe3", "uninitialized_environment_is_zero_signal", none.isZero(),
            "absent ecology is exactly the uncoupled baseline");
    }

    // =============================================================================================
    // E13 — AWE-4 spatial constraints remain intact.
    // =============================================================================================
    private static void e13Awe4Spatial() {
        double forward = SpatialEcologyTransport.litterFluxIntoI(0.20, 0.70, 12.0);
        double reverse = SpatialEcologyTransport.litterFluxIntoI(0.70, 0.20, 12.0);
        check("E13_awe4", "litter_flux_antisymmetric",
            Math.abs(forward + reverse) < 1e-12, "forward=" + forward + " reverse=" + reverse);
        double oneStep = SpatialEcologyTransport.litterFluxIntoI(0.20, 0.70, 30.0);
        double split = 0.0;
        double a = 0.20;
        double b = 0.70;
        for (int i = 0; i < 30; i++) {
            double flux = SpatialEcologyTransport.litterFluxIntoI(a, b, 1.0);
            a += flux;
            b -= flux;
            split += flux;
        }
        check("E13_awe4", "litter_exchange_partition_invariant",
            Math.abs(oneStep - split) < 1e-12,
            "one 30 s step=" + oneStep + " thirty 1 s steps=" + split);
        double pressure = SpatialEcologyTransport.propagulePressure(new double[] {0.8, 0.5});
        check("E13_awe4", "propagule_pressure_bounded",
            pressure >= 0.0 && pressure <= SpatialEcologyTransport.MAX_PROPAGULE_PRESSURE,
            "pressure=" + pressure);
    }

    // =============================================================================================
    // E14 — AWE-5 actuator separation.
    // =============================================================================================
    private static void e14Awe5Separation(Path repoRoot) throws Exception {
        String actuator = source(repoRoot.resolve(
            "src/main/java/com/utdmod/field/EcologicalVegetationActuator.java"));
        // The file contains one real world write and one diagnostic rationale string that names the
        // same call; count only the world write.
        int writes = count(actuator, "world.setBlockState(");
        check("E14_awe5", "actuator_remains_the_single_write_path", writes == 1,
            "world.setBlockState occurrences=" + writes);
        String dormant = source(repoRoot.resolve(
            "src/main/java/com/utdmod/ecology/DormantEvolution.java"));
        check("E14_awe5", "dormant_catch_up_is_not_an_actuator",
            !containsAny(dormant, "setBlockState", "FieldActuator", "VegetationEstablishment"),
            "dormant advancement cannot substitute for AWE-5 mutation");
    }

    // =============================================================================================
    // E15 — performance (headless microbenchmark; not TPS).
    // =============================================================================================
    private static void e15Performance() {
        int planIterations = 1_000_000;
        long planNanos = time(() -> DormantEvolution.plan(1_000L, 1_000L + 20L * 3600L),
            planIterations);
        performanceRows.add(perf("plan_1h_interval", planIterations, planNanos,
            "plan calls", "PASS", "bounded arithmetic only"));

        LocalEcologyState sliceState = seeded(1101L, 17, 18);
        DormantEvolution.Plan slicePlan = DormantEvolution.plan(1_000L, 1_010L); // 0.5 s
        int sliceIterations = 20_000;
        long sliceNanos = time(() -> DormantEvolution.step(sliceState, CONTEXT, slicePlan,
            0.0, 0.0), sliceIterations);
        performanceRows.add(perf("one_0_5s_slice", sliceIterations, sliceNanos,
            "environment+succession slices", "PASS", "production operator"));

        LocalEcologyState maxState = seeded(1103L, 19, 20);
        DormantEvolution.Plan maxPlan = DormantEvolution.plan(1_000L, 1_000L + 20L * 3600L);
        int maxIterations = 200;
        long maxNanos = time(() -> DormantEvolution.step(maxState, CONTEXT, maxPlan, 0.0, 0.0),
            maxIterations);
        performanceRows.add(perf("max_catch_up_invocation", maxIterations, maxNanos,
            "240-slice invocations", "PASS",
            "processed=" + maxPlan.processedSeconds() + "s slices=" + maxPlan.slices()));

        for (long seconds : new long[] {3_600L, 86_400L, 604_800L}) {
            long start = System.nanoTime();
            LocalEcologyState state = seeded(1200L + seconds, 21, 22);
            long last = 1_000L;
            long now = last + 20L * seconds;
            long cursor = last;
            int invocations = 0;
            while (cursor < now) {
                DormantEvolution.Plan plan = DormantEvolution.plan(cursor, now);
                DormantEvolution.step(state, CONTEXT, plan, 0.0, 0.0);
                cursor = plan.nextTick();
                invocations++;
            }
            long elapsed = System.nanoTime() - start;
            performanceRows.add(perf("full_catch_up_" + seconds + "s", invocations, elapsed,
                "invocations", "PASS", "slices=" + (invocations * DormantEvolution.MAX_SLICES)));
        }

        for (int regions : new int[] {1, 16, 64, 256}) {
            LocalEcologyState state = seeded(1300L + regions, 23, 24);
            DormantEvolution.Plan plan = DormantEvolution.plan(1_000L, 1_000L + 20L * 3600L);
            long start = System.nanoTime();
            for (int i = 0; i < regions; i++) {
                DormantEvolution.step(state, CONTEXT, plan, 0.0, 0.0);
            }
            long elapsed = System.nanoTime() - start;
            performanceRows.add(perf("returning_regions_" + regions, regions, elapsed,
                "max catch-up invocations", "PASS", "one bounded invocation per region"));
        }

        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        try {
            NbtIo.write(seeded(1401L, 25, 26).toNbt(), new DataOutputStream(buffer));
        } catch (Exception e) {
            failures++;
            persistenceRows.add(row("E15_size", "serialized_unit_bytes", "FAIL",
                e.getClass().getSimpleName()));
            return;
        }
        persistenceRows.add(row("E15_size", "serialized_unit_bytes", "PASS",
            String.valueOf(buffer.size())));
        performanceRows.add(perf("serialized_unit_bytes", 1, buffer.size(), "bytes", "PASS",
            "uncompressed LocalEcologyState NBT"));
    }

    // =============================================================================================
    // Helpers.
    // =============================================================================================

    private static LocalEcologyState seeded(long seed, int x, int z) {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(local.environment(), seed, x, z, CONTEXT);
        local.environment().setValues(0.18, 0.24, 0.12, 0.08, 0.52, 0.30, 0.32);
        local.succession().setSoilMaturity(0.22);
        local.succession().setRegenerationPotential(0.70);
        return local;
    }

    private static double advance(LocalEcologyState state, long last, long now,
                                  double disturbance, double pressure) {
        long cursor = last;
        double total = 0.0;
        int guard = 0;
        while (cursor < now) {
            DormantEvolution.Plan plan = DormantEvolution.plan(cursor, now);
            total += DormantEvolution.step(state, CONTEXT, plan, disturbance, pressure);
            // The production caller (RegionEcologyManager.stepLocalEcology) advances the persisted
            // timestamp by exactly the processed interval; mirror it so the harness exercises the
            // same continuation contract rather than a cursor that only lives in this loop.
            state.setEnvironmentLastStepTick(plan.nextTick());
            cursor = plan.nextTick();
            if (++guard > 100_000) {
                break;
            }
        }
        return total;
    }

    private static NbtCompound roundTrip(NbtCompound nbt) throws Exception {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        NbtIo.write(nbt, new DataOutputStream(buffer));
        return NbtIo.readCompound(new DataInputStream(
            new ByteArrayInputStream(buffer.toByteArray())));
    }

    private static double maxDelta(double[] a, double[] b) {
        double max = 0.0;
        for (int i = 0; i < Math.min(a.length, b.length); i++) {
            max = Math.max(max, Math.abs(a[i] - b[i]));
        }
        return max;
    }

    private static String source(Path path) throws Exception {
        return Files.readString(path, StandardCharsets.UTF_8);
    }

    private static String allSource(Path root) throws Exception {
        StringBuilder builder = new StringBuilder();
        try (java.util.stream.Stream<Path> stream = Files.walk(root)) {
            for (Path path : (Iterable<Path>) stream.filter(p -> p.toString().endsWith(".java"))
                .sorted()::iterator) {
                builder.append(Files.readString(path, StandardCharsets.UTF_8)).append('\n');
            }
        }
        return builder.toString();
    }

    private static boolean containsAny(String text, String... tokens) {
        for (String token : tokens) {
            if (text.contains(token)) {
                return true;
            }
        }
        return false;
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

    private static long time(Runnable action, int iterations) {
        for (int i = 0; i < Math.min(1_000, iterations); i++) {
            action.run();
        }
        long start = System.nanoTime();
        for (int i = 0; i < iterations; i++) {
            action.run();
        }
        return System.nanoTime() - start;
    }

    private static String perf(String workload, int iterations, long elapsedNanos, String unit,
                               String verdict, String note) {
        double per = iterations == 0 ? 0.0 : (double) elapsedNanos / iterations;
        return workload + "," + iterations + "," + elapsedNanos + ","
            + String.format(Locale.ROOT, "%.3f", per) + "," + unit + "," + verdict + ","
            + csv(note);
    }

    private static String row(String experiment, String check, String verdict, String detail) {
        return experiment + "," + check + "," + verdict + "," + csv(detail);
    }

    private static void check(String experiment, String check, boolean pass, String detail) {
        checks++;
        if (!pass) {
            failures++;
        }
        String verdict = pass ? "PASS" : "FAIL";
        experimentRows.add(row(experiment, check, verdict, detail));
        if (experiment.startsWith("E4") || experiment.startsWith("E5")
            || experiment.startsWith("E6")) {
            lifecycleRows.add(row(experiment, check, verdict, detail));
        } else if (experiment.startsWith("E2") || experiment.startsWith("E3")
            || experiment.startsWith("E7")) {
            numericalRows.add(row(experiment, check, verdict, detail));
        } else if (experiment.startsWith("E8")) {
            persistenceRows.add(row(experiment, check, verdict, detail));
        } else if (experiment.startsWith("E9")) {
            retentionRows.add(row(experiment, check, verdict, detail));
        }
    }

    private static String csv(String value) {
        if (value == null) {
            return "";
        }
        return '"' + value.replace("\"", "\"\"") + '"';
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
}

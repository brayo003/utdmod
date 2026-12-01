package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.core.Region;
import com.utdmod.core.RegionManager;
import com.utdmod.field.FieldActuatorRegistry;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SubstrateInterpretationEngine;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.interpretation.InterpretationService;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtList;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import java.io.ByteArrayOutputStream;
import java.io.DataOutputStream;
import java.lang.management.ManagementFactory;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.HashSet;
import java.util.Set;

/** AWE-8 scaling measurement driver. It reuses AWE-7's production-component scenario. */
public final class Awe9PerformanceEvidence {
    private static final int[] SCALES = {16, 64, 256, 1024};
    private static final int WARMUP_TICKS = 8;
    private static final int SAMPLES = 40;
    private static final RegistryKey<World> OVERWORLD = RegistryKey.of(
        RegistryKeys.WORLD, new Identifier("minecraft", "overworld"));
    private static final List<String> rows = new ArrayList<>();
    private static final List<String> detail = new ArrayList<>();
    private static final List<String> workload = new ArrayList<>();

    private Awe9PerformanceEvidence() {}

    public static void main(String[] args) throws Exception {
        if (args.length != 1) throw new IllegalArgumentException("output directory required");
        Path out = Path.of(args[0]).toAbsolutePath().normalize();
        Files.createDirectories(out);
        try {
            org.apache.logging.log4j.core.config.Configurator.setRootLevel(
                org.apache.logging.log4j.Level.OFF);
        } catch (Throwable ignored) {
            // Some stripped reference classpaths do not include Log4j Core.
        }
        rows.add("regions,metric,samples,median,p95,p99,max,variance,unit,notes");
        detail.add("regions,metric,sample,value,unit");
        workload.add("profile,regions,active_regions,dormant_regions,loaded_regions,unloaded_regions,active_chunks,dormant_chunks,environment_states,substrate_states,scheduler_region_steps_per_4_ticks,actuator_dispatches_per_pass,persistence_units");
        Method bootstrap = method("ensureRegistryBootstrap");
        bootstrap.invoke(null);
        method("installProductionProvider").invoke(null);

        Field publishedField = RegionManager.class.getDeclaredField("publishedRegions");
        publishedField.setAccessible(true);
        Object priorRegions = publishedField.get(null);
        Field legacyRegionsField = RegionManager.class.getDeclaredField("regions");
        legacyRegionsField.setAccessible(true);
        Object priorLegacyRegions = legacyRegionsField.get(null);
        try {
            for (int count : SCALES) measure(count, publishedField, legacyRegionsField);
        } finally {
            publishedField.set(null, priorRegions);
            legacyRegionsField.set(null, priorLegacyRegions);
        }
        Files.write(out.resolve("scaling.csv"), rows);
        Files.write(out.resolve("raw_samples.csv"), detail);
        Files.write(out.resolve("workload.csv"), workload);
        Files.writeString(out.resolve("harness_notes.txt"),
            "Harness creates N actual Region records in RegionManager, each owning two loaded "
            + "chunks with a spatial edge; it reuses Awe7Evidence$Scenario by reflection and "
            + "does not implement a second ecology engine. Integrated batch is the AWE-7 driver "
            + "(environment + succession + endogenous coupling + spatial exchange + substrate "
            + "integration). It excludes Fabric ServerTickEvents dispatch, real ServerWorld "
            + "sampling, RegionManager.refresh and the production region scheduler, disk I/O, "
            + "real block mutation, and live tick timing. It executes all N regions per batch, "
            + "whereas production dispatches one region every four ticks.\n"
            + "Interpretation timings call the production SubstrateInterpretationEngine for all "
            + "stored chunks; actuator timings call FieldActuatorRegistry.actuateAll against the "
            + "AWE-7 constructor-bypassed world adapter.\n"
            + "Runtime: " + System.getProperty("java.version") + " / "
            + ManagementFactory.getRuntimeMXBean().getInputArguments() + "\n"
            + "OS: " + System.getProperty("os.name") + " " + System.getProperty("os.version")
            + " / " + System.getProperty("os.arch") + "\n"
            + "Available processors: " + Runtime.getRuntime().availableProcessors()
            + "; JVM max heap bytes: " + Runtime.getRuntime().maxMemory() + "\n"
            + "Warm-up integrated batch calls per scale: " + WARMUP_TICKS + "\n"
            + "Steady-state integrated batch samples per scale: " + SAMPLES + "\n");
    }

    private static void measure(int count, Field publishedField, Field legacyRegionsField) throws Exception {
        List<ChunkPos> positions = new ArrayList<>(count * 2);
        List<Region> regions = new ArrayList<>(count);
        for (int i = 0; i < count; i++) {
            ChunkPos a = new ChunkPos(100 + i * 4, 100);
            ChunkPos b = new ChunkPos(a.x + 1, a.z);
            positions.add(a); positions.add(b);
            Set<ChunkPos> chunks = new HashSet<>(); chunks.add(a); chunks.add(b);
            regions.add(new Region(i + 1, i + 1, OVERWORLD, chunks,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
                0, 0, 0, a.x + 0.5, a.z, 1, 0L, 0.0));
        }
        publishRegions(publishedField, legacyRegionsField, regions);
        workload.add(String.format(Locale.ROOT,
            "all_active,%d,%d,0,%d,0,%d,0,%d,%d,1,%d,%d",
            count, count, count, positions.size(), positions.size(), positions.size(),
            positions.size() * 7, positions.size()));
        workload.add(String.format(Locale.ROOT,
            "half_dormant,%d,%d,%d,%d,%d,%d,%d,%d,%d,1,%d,%d",
            count, count / 2, count - count / 2, count / 2, count - count / 2,
            count, count, positions.size(), positions.size(), (count / 2) * 2 * 7,
            positions.size()));
        System.gc(); Thread.sleep(30);
        long heapBefore = Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory();
        Object scenario = createScenario(positions);
        Method run = scenario.getClass().getDeclaredMethod("run", int.class);
        run.setAccessible(true);
        for (int i = 0; i < WARMUP_TICKS; i++) run.invoke(scenario, 1);

        List<Double> integrated = new ArrayList<>(SAMPLES);
        List<Double> allocated = new ArrayList<>(SAMPLES);
        for (int i = 0; i < SAMPLES; i++) {
            long allocationStart = allocatedBytes();
            long t0 = System.nanoTime();
            run.invoke(scenario, 1);
            integrated.add((double) (System.nanoTime() - t0));
            long allocationEnd = allocatedBytes();
            if (allocationStart >= 0 && allocationEnd >= allocationStart) {
                allocated.add((double) (allocationEnd - allocationStart));
            }
        }
        add(count, "integrated_production_components_tick", integrated, "ns/tick",
            "batch all region-local units; live one-region/four-tick scheduler bypassed");
        add(count, "integrated_cost_per_region", integrated.stream().map(ns -> ns / count).toList(),
            "ns/region-step", "two-chunk region batch; not production scheduler cost");
        add(count, "integrated_regions_per_second", integrated.stream()
            .map(ns -> count * 1.0e9 / ns).toList(), "regions/s",
            "headless region batch throughput; not Minecraft server throughput");
        if (!allocated.isEmpty()) {
            add(count, "integrated_thread_allocation", allocated, "bytes/batch",
                "com.sun.management.ThreadMXBean; harness/reflection allocations included");
        }

        Object world = field(scenario.getClass(), "world").get(scenario);
        measureStages(count, scenario, positions, world);
        Method snapshotMethod = scenario.getClass().getDeclaredMethod("substrateSnapshot");
        snapshotMethod.setAccessible(true);
        @SuppressWarnings("unchecked")
        Map<ChunkPos, SubstrateState> state = (Map<ChunkPos, SubstrateState>) snapshotMethod.invoke(scenario);

        List<Double> interpretation = new ArrayList<>();
        for (int sample = 0; sample < 20; sample++) {
            long t0 = System.nanoTime();
            for (ChunkPos pos : positions) {
                SubstrateInterpretationEngine.computeSemantics(pos, state.get(pos), state);
            }
            interpretation.add((double) (System.nanoTime() - t0));
        }
        add(count, "interpretation_all_regions", interpretation, "ns/pass",
            "production semantic engine; world projection/telemetry excluded");

        FieldActuatorRegistry.initialize();
        List<Double> actuator = new ArrayList<>();
        Method worldTime = world.getClass().getMethod("getTime");
        Method advance = world.getClass().getDeclaredMethod("advance", long.class);
        advance.setAccessible(true);
        for (int sample = 0; sample < 5; sample++) {
            long now = (long) worldTime.invoke(world) + 200L;
            advance.invoke(world, now);
            long t0 = System.nanoTime();
            for (ChunkPos pos : positions) {
                SubstrateState center = state.get(pos);
                SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
                    pos, center, state);
                ChunkInterpretation ci = new ChunkInterpretation(pos, center,
                    SpatialStencil.fromChunkNeighbors(pos, center, state), semantics, null);
                FieldActuatorRegistry.actuateAll((net.minecraft.server.world.ServerWorld) world, ci);
            }
            actuator.add((double) (System.nanoTime() - t0));
        }
        add(count, "registered_actuator_dispatch_all_regions", actuator, "ns/pass",
            "fake-world actuator exceptions occurred; diagnostic only, not live actuator cost");

        persistence(count, positions, scenario);
        dormant(count, scenario, positions);
        memory(count, heapBefore);
    }

    private static void publishRegions(Field field, Field legacyField, List<Region> regions) throws Exception {
        Map<Object, Region> byChunk = new java.util.HashMap<>();
        Class<?> keyType = Class.forName("com.utdmod.core.RegionManager$ChunkKey");
        java.lang.reflect.Constructor<?> keyConstructor = keyType.getDeclaredConstructor(
            RegistryKey.class, ChunkPos.class);
        keyConstructor.setAccessible(true);
        for (Region region : regions) {
            for (ChunkPos pos : region.getChunks()) {
                byChunk.put(keyConstructor.newInstance(region.getWorldKey(), pos), region);
            }
        }
        java.lang.reflect.Constructor<?> constructor = field.getType().getDeclaredConstructors()[0];
        constructor.setAccessible(true);
        legacyField.set(null, List.copyOf(regions));
        field.set(null, constructor.newInstance(List.copyOf(regions), Map.copyOf(byChunk)));
    }

    private static void persistence(int count, List<ChunkPos> positions, Object scenario)
        throws Exception {
        List<RegionEcologyManager.LocalSnapshot> units =
            RegionEcologyManager.snapshotLocalForPersistence();
        List<Double> writes = new ArrayList<>(), reads = new ArrayList<>();
        long bytes = 0;
        NbtCompound last = null;
        for (int sample = 0; sample < 10; sample++) {
            long t0 = System.nanoTime();
            NbtList list = new NbtList();
            for (RegionEcologyManager.LocalSnapshot unit : units) {
                NbtCompound row = new NbtCompound();
                row.putString("world", unit.world().getValue().toString());
                row.putInt("x", unit.x()); row.putInt("z", unit.z());
                row.put("eco", unit.state().toNbt()); list.add(row);
            }
            NbtCompound root = new NbtCompound(); root.put("localUnits", list); last = root;
            ByteArrayOutputStream buffer = new ByteArrayOutputStream();
            NbtIo.write(root, new DataOutputStream(buffer)); bytes = buffer.size();
            writes.add((double) (System.nanoTime() - t0));
            t0 = System.nanoTime();
            for (int i = 0; i < list.size(); i++) {
                LocalEcologyState.fromNbt(list.getCompound(i).getCompound("eco"));
            }
            reads.add((double) (System.nanoTime() - t0));
        }
        add(count, "persistence_serialize_plus_nbt_encode", writes, "ns/save",
            "NBT encoding to memory; no filesystem flush");
        add(count, "persistence_deserialize_local_units", reads, "ns/load",
            "LocalEcologyState NBT decode; manager hydration excluded");
        add(count, "serialized_state_bytes", List.of((double) bytes), "bytes/save",
            "" + units.size() + " local units; ecology payload only");

        ChunkTensionData substrate = (ChunkTensionData) field(scenario.getClass(), "data")
            .get(scenario);
        List<Double> substrateWrites = new ArrayList<>(), substrateReads = new ArrayList<>();
        long substrateBytes = 0;
        for (int sample = 0; sample < 10; sample++) {
            long t0 = System.nanoTime();
            NbtCompound substrateNbt = substrate.writeNbt(new NbtCompound());
            ByteArrayOutputStream buffer = new ByteArrayOutputStream();
            NbtIo.write(substrateNbt, new DataOutputStream(buffer));
            substrateBytes = buffer.size();
            substrateWrites.add((double) (System.nanoTime() - t0));
            t0 = System.nanoTime();
            ChunkTensionData.fromNbt(substrateNbt);
            substrateReads.add((double) (System.nanoTime() - t0));
        }
        add(count, "substrate_persistence_serialize_plus_nbt_encode", substrateWrites,
            "ns/save", "production ChunkTensionData; NBT encoded in memory, no disk flush");
        add(count, "substrate_persistence_deserialize", substrateReads, "ns/load",
            "production ChunkTensionData.fromNbt; no world hydration");
        add(count, "substrate_serialized_bytes", List.of((double) substrateBytes), "bytes/save",
            substrate.getSubstrateStatesView().size() + " substrate states; substrate NBT only");
    }

    private static void measureStages(int count, Object scenario, List<ChunkPos> positions,
                                      Object rawWorld) throws Exception {
        net.minecraft.server.world.ServerWorld world =
            (net.minecraft.server.world.ServerWorld) rawWorld;
        Method localMethod = scenario.getClass().getDeclaredMethod("local", ChunkPos.class);
        Method contextMethod = scenario.getClass().getDeclaredMethod("context", ChunkPos.class);
        Method snapshotMethod = scenario.getClass().getDeclaredMethod("substrateSnapshot");
        localMethod.setAccessible(true); contextMethod.setAccessible(true); snapshotMethod.setAccessible(true);
        List<Double> environment = new ArrayList<>(), spatial = new ArrayList<>(),
            integration = new ArrayList<>(), interpretation = new ArrayList<>();
        ChunkTensionData data = (ChunkTensionData) field(scenario.getClass(), "data").get(scenario);
        for (int sample = 0; sample < 20; sample++) {
            long t0 = System.nanoTime();
            for (ChunkPos p : positions) {
                LocalEcologyState source = (LocalEcologyState) localMethod.invoke(scenario, p);
                LocalEcologyState copy = source.copy();
                EnvironmentContext context = (EnvironmentContext) contextMethod.invoke(scenario, p);
                long next = copy.environmentLastStepTick() + 20L;
                DormantEvolution.Plan plan = DormantEvolution.plan(copy.environmentLastStepTick(), next);
                DormantEvolution.step(copy, context, plan, 0.0, 0.0);
            }
            environment.add((double) (System.nanoTime() - t0));

            t0 = System.nanoTime();
            @SuppressWarnings("unchecked")
            Map<RegionEcologyManager.LocalKey, LocalEcologyState> snapshot =
                RegionEcologyManager.captureSpatialSnapshot(world, positions);
            for (ChunkPos p : positions) {
                RegionEcologyManager.neighbourPropagulePressure(world, p, snapshot);
            }
            List<RegionEcologyManager.LitterExchange> exchanges =
                RegionEcologyManager.planLitterExchanges(world, positions, snapshot,
                    20_000L + sample);
            RegionEcologyManager.commitLitterExchanges(exchanges);
            spatial.add((double) (System.nanoTime() - t0));

            t0 = System.nanoTime();
            data.integrateAllSubstrateStates(world, positions);
            integration.add((double) (System.nanoTime() - t0));

            t0 = System.nanoTime();
            InterpretationService.interpretWorld(world, positions);
            interpretation.add((double) (System.nanoTime() - t0));
        }
        add(count, "active_environment_succession_all_regions", environment, "ns/pass",
            "DormantEvolution with 1s active interval; production environmental+succession classes");
        add(count, "spatial_neighbour_and_litter_exchange", spatial, "ns/pass",
            "production RegionEcologyManager snapshot, neighbour pressure, plan and commit");
        add(count, "substrate_integration_all_regions", integration, "ns/pass",
            "production ChunkTensionData.integrateAllSubstrateStates; all listed chunks loaded");
        add(count, "production_interpretation_service", interpretation, "ns/pass",
            "production InterpretationService.interpretWorld; fake-world loaded checks only");
    }

    private static void dormant(int count, Object scenario, List<ChunkPos> positions)
        throws Exception {
        Method localMethod = scenario.getClass().getDeclaredMethod("local", ChunkPos.class);
        Method contextMethod = scenario.getClass().getDeclaredMethod("context", ChunkPos.class);
        localMethod.setAccessible(true); contextMethod.setAccessible(true);
        List<Double> samples = new ArrayList<>();
        long progressed = 0, deferred = 0;
        int dormantCount = Math.max(1, count / 2);
        for (int sample = 0; sample < 5; sample++) {
            long t0 = System.nanoTime();
            for (int i = 0; i < dormantCount * 2; i++) {
                ChunkPos p = positions.get(i);
                LocalEcologyState unit = ((LocalEcologyState) localMethod.invoke(scenario, p)).copy();
                EnvironmentContext context = (EnvironmentContext) contextMethod.invoke(scenario, p);
                long now = unit.environmentLastStepTick() + 72_000L;
                DormantEvolution.Plan plan = DormantEvolution.plan(unit.environmentLastStepTick(), now);
                double done = DormantEvolution.step(unit, context, plan, 0.0, 0.0);
                progressed += done > 0 ? plan.processedSeconds() == 0 ? 0 : 1 : 0;
                deferred += plan.remainingTicks();
            }
            samples.add((double) (System.nanoTime() - t0));
        }
        add(count, "dormant_catchup_half_population", samples, "ns/pass",
            dormantCount + " of " + count + " regions (two local chunks each); one-hour gap, one bounded invocation");
        add(count, "dormant_units_making_progress", List.of((double) progressed), "units/5passes",
            "expected " + (dormantCount * 2 * 5) + " local units processed");
        add(count, "dormant_deferred_ticks", List.of((double) deferred), "ticks/5passes",
            "remainder retained by timestamp plan; repeated drain not timed here");
    }

    private static void memory(int count, long before) throws InterruptedException {
        System.gc(); Thread.sleep(30);
        long used = Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory();
        add(count, "post_gc_used_heap", List.of((double) used), "bytes",
            "process heap snapshot; includes harness and class/runtime state");
        add(count, "post_gc_heap_delta_from_preload", List.of((double) (used - before)), "bytes",
            "scenario-lifecycle delta; noisy process-wide proxy, not object attribution");
    }

    private static Object createScenario(List<ChunkPos> positions) throws Exception {
        Class<?> scenarioClass = Class.forName("com.utdmod.ecology.Awe7Evidence$Scenario");
        Method create = scenarioClass.getDeclaredMethod("create", List.class, boolean.class);
        create.setAccessible(true);
        return create.invoke(null, positions, true);
    }

    private static Method method(String name) throws Exception {
        Method method = Awe7Evidence.class.getDeclaredMethod(name);
        method.setAccessible(true); return method;
    }

    private static Field field(Class<?> type, String name) throws Exception {
        Field field = type.getDeclaredField(name); field.setAccessible(true); return field;
    }

    private static long allocatedBytes() {
        java.lang.management.ThreadMXBean bean = ManagementFactory.getThreadMXBean();
        if (bean instanceof com.sun.management.ThreadMXBean mx && mx.isThreadAllocatedMemorySupported()) {
            if (!mx.isThreadAllocatedMemoryEnabled()) mx.setThreadAllocatedMemoryEnabled(true);
            return mx.getThreadAllocatedBytes(Thread.currentThread().getId());
        }
        return -1;
    }

    private static void add(int scale, String metric, List<Double> values, String unit,
                            String notes) {
        List<Double> sorted = new ArrayList<>(values); sorted.sort(Comparator.naturalOrder());
        double median = percentile(sorted, .50), p95 = percentile(sorted, .95), p99 = percentile(sorted, .99);
        double max = sorted.get(sorted.size() - 1);
        double mean = sorted.stream().mapToDouble(Double::doubleValue).average().orElse(0.0);
        double variance = sorted.stream().mapToDouble(v -> (v - mean) * (v - mean)).average().orElse(0.0);
        rows.add(String.format(Locale.ROOT, "%d,%s,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%s,%s",
            scale, metric, sorted.size(), median, p95, p99, max, variance, unit, quote(notes)));
        for (int i = 0; i < values.size(); i++) detail.add(String.format(Locale.ROOT,
            "%d,%s,%d,%.3f,%s", scale, metric, i + 1, values.get(i), unit));
    }

    private static double percentile(List<Double> sorted, double p) {
        return sorted.get(Math.max(0, (int) Math.ceil(p * sorted.size()) - 1));
    }

    private static String quote(String value) { return "\"" + value.replace("\"", "\"\"") + "\""; }
}

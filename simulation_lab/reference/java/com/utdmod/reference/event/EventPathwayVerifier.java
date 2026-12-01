package com.utdmod.reference.event;

import com.utdmod.api.SubstrateEvent;
import com.utdmod.api.SubstrateEventSink;
import com.utdmod.api.SubstrateEventValidator;
import com.utdmod.config.UTDConfig;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.reference.util.HeadlessBootstrap;
import com.utdmod.research.AspectContributionTable;
import com.utdmod.research.PerturbationType;
import com.utdmod.research.ResearchPerturbationBridge;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ChunkTensionManager;
import net.minecraft.registry.RegistryKey;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;

import java.io.File;
import java.io.IOException;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Phase 3E event-pathway verification.
 *
 * <p>What executes for real:
 * <ul>
 *   <li>{@link AspectContributionTable} aspect vectors;</li>
 *   <li>{@link ResearchPerturbationBridge#applyAspectContributions} modal inputs;</li>
 *   <li>{@link ChunkTensionManager#addForestryTension},
 *       {@link ChunkTensionManager#addSlaughterTension},
 *       {@link ChunkTensionManager#addMiningTension} impulse magnitudes against a
 *       constructor-bypassed {@link ServerWorld};</li>
 *   <li>{@link SubstrateEventValidator} accept/reject rules and
 *       {@link SubstrateEventSink#apply} modal/impulse writes.</li>
 * </ul>
 *
 * <p>What is only source-anchored: the live Fabric event registrations themselves (movement,
 * sleep, use-block, block-break, death, tick) and the inline movement literals. They require a
 * running Minecraft server. Constants declared as {@code private static final} in
 * {@code TensionEvents} are read by reflection so the catalogue cannot silently drift.
 */
public final class EventPathwayVerifier {
    private static final double TOLERANCE = 0.0;

    private EventPathwayVerifier() {}

    public static final class Summary {
        public int pathways;
        public long checks;
        public int failures;
        public final List<String> failedChecks = new ArrayList<>();
    }

    public static void main(String[] args) throws Exception {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path out = root.resolve("simulation_lab/reference/reports/phase3/events");
        Files.createDirectories(out);

        ContractVerifier.Check contract = ContractVerifier.verify(
            root, ContractVerifier.defaultManifest(root));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            System.err.println("Refusing event verification: production source contract changed.");
            System.exit(2);
        }

        Summary summary = run(root, out);
        System.out.printf(Locale.ROOT,
            "EVENT SUMMARY: pathways=%d checks=%d failures=%d%n",
            summary.pathways, summary.checks, summary.failures);
        for (String failure : summary.failedChecks) {
            System.out.println("  FAIL " + failure);
        }
        if (summary.failures > 0) {
            System.exit(1);
        }
    }

    public static Summary run(Path root, Path outputDir) throws Exception {
        Summary summary = new Summary();
        StringBuilder csv = new StringBuilder("pathway,check,expected,actual,pass\n");
        StringBuilder catalogCsv = new StringBuilder(
            "pathway,perturbation,entry_point,magnitude_fidelity,aspect_fidelity,"
                + "entry_fidelity,overall_fidelity\n");

        List<EventPathwayCatalog.Entry> entries = EventPathwayCatalog.entries();
        summary.pathways = entries.size();

        for (EventPathwayCatalog.Entry entry : entries) {
            present(summary, csv, entry.id(), "entry_point_present", entry.entryPoint());
            present(summary, csv, entry.id(), "trigger_present", entry.trigger());
            present(summary, csv, entry.id(), "magnitude_present", entry.magnitude());
            present(summary, csv, entry.id(), "aspect_present", entry.aspects());
            present(summary, csv, entry.id(), "spatial_present", entry.spatialDistribution());
            present(summary, csv, entry.id(), "cadence_present", entry.cadence());
            present(summary, csv, entry.id(), "gating_present", entry.gating());
            present(summary, csv, entry.id(), "persistence_present", entry.persistence());
            present(summary, csv, entry.id(), "feedback_present", entry.feedback());
            present(summary, csv, entry.id(), "fidelity_declared", entry.overallFidelity());
            catalogCsv.append(entry.id()).append(',')
                .append(entry.perturbation() == null ? "EXTERNAL" : entry.perturbation().name())
                .append(',').append(entry.entryPoint()).append(',')
                .append(entry.magnitudeFidelity()).append(',')
                .append(entry.aspectFidelity()).append(',')
                .append(entry.entryFidelity()).append(',')
                .append(entry.overallFidelity()).append('\n');
        }

        verifyAspectVectors(summary, csv);
        verifyModalApplication(summary, csv);
        verifyMagnitudes(summary, csv);
        verifyConstants(summary, csv);
        verifySourceAnchors(root, summary, csv);
        verifyApiBoundary(summary, csv);
        verifySink(summary, csv);

        Files.writeString(outputDir.resolve("event_results.csv"), csv.toString(),
            StandardCharsets.UTF_8);
        Files.writeString(outputDir.resolve("event_catalog.csv"), catalogCsv.toString(),
            StandardCharsets.UTF_8);
        return summary;
    }

    // ------------------------------------------------------------------
    // Aspect vectors
    // ------------------------------------------------------------------

    private static void verifyAspectVectors(Summary summary, StringBuilder csv) {
        checkVector(summary, csv, "movement", PerturbationType.MOVEMENT, null, Map.of());
        checkVector(summary, csv, "sleep", PerturbationType.SLEEP, "sleep_relief",
            Map.of(AspectType.BIOLOGICAL, 0.02));
        checkVector(summary, csv, "portal", PerturbationType.PORTAL, "nether_portal_ignite",
            Map.of(AspectType.COMBATIVE, 0.03, AspectType.ARCANE, 0.02));
        checkVector(summary, csv, "enchant", PerturbationType.ENCHANT, "enchanting_table_use",
            Map.of(AspectType.ARCANE, 0.08));
        checkVector(summary, csv, "ritual", PerturbationType.RITUAL, "ritual_block_activation",
            Map.of(AspectType.ARCANE, 0.08));
        checkVector(summary, csv, "bulk_build", PerturbationType.BULK_BUILD, "bulk_build_placement",
            Map.of(AspectType.EXTRACTIVE, 0.04));
        checkVector(summary, csv, "deep_mining", PerturbationType.DEEP_MINING, "deep_layer_y<20",
            Map.of(AspectType.EXTRACTIVE, 0.06));
        checkVector(summary, csv, "forestry", PerturbationType.FORESTRY, "mature_tree",
            Map.of(AspectType.EXTRACTIVE, 0.05, AspectType.BIOLOGICAL, 0.03));
        checkVector(summary, csv, "combat", PerturbationType.COMBAT, "zombie",
            Map.of(AspectType.COMBATIVE, 0.10));
        checkVector(summary, csv, "combat_villager", PerturbationType.COMBAT, "villager",
            Map.of(AspectType.COMBATIVE, 0.20));
        checkVector(summary, csv, "mining", PerturbationType.MINING, "stone",
            Map.of(AspectType.EXTRACTIVE, 0.08));
    }

    private static void checkVector(Summary summary, StringBuilder csv, String id,
                                    PerturbationType type, String detail,
                                    Map<AspectType, Double> expected) {
        double[] actual = AspectContributionTable.forPerturbationType(type, detail);
        for (AspectType aspect : AspectType.values()) {
            double e = expected.getOrDefault(aspect, 0.0);
            double a = actual[aspect.index];
            row(summary, csv, id, "aspect." + aspect.contractId,
                Double.toString(e), Double.toString(a), Math.abs(e - a) <= TOLERANCE);
        }
    }

    private static void verifyModalApplication(Summary summary, StringBuilder csv) throws Exception {
        boolean previous = UTDConfig.modalEnabled;
        try {
            UTDConfig.modalEnabled = true;
            checkModal(summary, csv, "movement", PerturbationType.MOVEMENT, null, Map.of());
            checkModal(summary, csv, "sleep", PerturbationType.SLEEP, "sleep_relief",
                Map.of(AspectType.BIOLOGICAL, 0.02));
            checkModal(summary, csv, "portal", PerturbationType.PORTAL, "nether_portal_ignite",
                Map.of(AspectType.COMBATIVE, 0.03, AspectType.ARCANE, 0.02));
            checkModal(summary, csv, "enchant", PerturbationType.ENCHANT, "enchanting_table_use",
                Map.of(AspectType.ARCANE, 0.08));
            checkModal(summary, csv, "ritual", PerturbationType.RITUAL, "ritual_block_activation",
                Map.of(AspectType.ARCANE, 0.08));
            checkModal(summary, csv, "bulk_build", PerturbationType.BULK_BUILD, "bulk_build_placement",
                Map.of(AspectType.EXTRACTIVE, 0.04));
            checkModal(summary, csv, "deep_mining", PerturbationType.DEEP_MINING, "deep_layer_y<20",
                Map.of(AspectType.EXTRACTIVE, 0.06));
            checkModal(summary, csv, "forestry", PerturbationType.FORESTRY, "mature_tree",
                Map.of(AspectType.EXTRACTIVE, 0.05, AspectType.BIOLOGICAL, 0.03));
            checkModal(summary, csv, "combat", PerturbationType.COMBAT, "zombie",
                Map.of(AspectType.COMBATIVE, 0.10));
            checkModal(summary, csv, "combat_villager", PerturbationType.COMBAT, "villager",
                Map.of(AspectType.COMBATIVE, 0.20));
            checkModal(summary, csv, "mining", PerturbationType.MINING, "stone",
                Map.of(AspectType.EXTRACTIVE, 0.08));

            // Modal-disabled: contributions must not create modal state.
            Harness h = harness();
            ChunkPos pos = new ChunkPos(0, 0);
            UTDConfig.modalEnabled = false;
            ResearchPerturbationBridge.applyAspectContributions(
                h.data, pos, PerturbationType.MINING, "stone");
            row(summary, csv, "modal_disabled", "mining_no_modal_state",
                "true", Boolean.toString(h.data.getModalState(pos) == null),
                h.data.getModalState(pos) == null);
        } finally {
            UTDConfig.modalEnabled = previous;
        }
    }

    private static void checkModal(Summary summary, StringBuilder csv, String id,
                                   PerturbationType type, String detail,
                                   Map<AspectType, Double> expected) throws Exception {
        Harness h = harness();
        ChunkPos pos = new ChunkPos(0, 0);
        ResearchPerturbationBridge.applyAspectContributions(h.data, pos, type, detail);
        if (expected.isEmpty()) {
            row(summary, csv, id, "modal_no_state_for_zero_vector",
                "true", Boolean.toString(h.data.getModalState(pos) == null),
                h.data.getModalState(pos) == null);
            return;
        }
        for (AspectType aspect : AspectType.values()) {
            double e = expected.getOrDefault(aspect, 0.0);
            double a = h.data.getModalState(pos).getInputAccum(aspect);
            row(summary, csv, id, "modal_input." + aspect.contractId,
                Double.toString(e), Double.toString(a), Math.abs(e - a) <= TOLERANCE);
        }
    }

    // ------------------------------------------------------------------
    // Impulse magnitudes
    // ------------------------------------------------------------------

    private static void verifyMagnitudes(Summary summary, StringBuilder csv) throws Exception {
        Harness forestry = harness();
        ChunkPos centre = new ChunkPos(10, 10);
        ChunkTensionManager.addForestryTension(forestry.world, centre, true);
        checkConsumed(summary, csv, "forestry", "mature_centre",
            0.025, forestry.data.consumeInstantaneousImpulse(centre));
        for (int[] dir : new int[][] {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) {
            ChunkPos neighbour = new ChunkPos(centre.x + dir[0], centre.z + dir[1]);
            checkConsumed(summary, csv, "forestry", "mature_neighbour(" + dir[0] + "," + dir[1] + ")",
                0.025 * 0.42, forestry.data.consumeInstantaneousImpulse(neighbour));
        }

        Harness sapling = harness();
        ChunkTensionManager.addForestryTension(sapling.world, centre, false);
        checkConsumed(summary, csv, "forestry", "sapling_centre",
            0.015, sapling.data.consumeInstantaneousImpulse(centre));
        for (int[] dir : new int[][] {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) {
            ChunkPos neighbour = new ChunkPos(centre.x + dir[0], centre.z + dir[1]);
            checkConsumed(summary, csv, "forestry", "sapling_neighbour(" + dir[0] + "," + dir[1] + ")",
                0.015 * 0.42, sapling.data.consumeInstantaneousImpulse(neighbour));
        }

        String[][] combat = {
            {"zombie", "0.015"},
            {"cow", "0.015"},
            {"villager", "0.06"},
            {"iron_golem", "0.08"},
            {"ender_dragon", "0.2"},
            {"wither", "0.2"}
        };
        for (String[] c : combat) {
            Harness h = harness();
            ChunkPos pos = new ChunkPos(20, 20);
            ChunkTensionManager.addSlaughterTension(h.world, pos, c[0]);
            checkConsumed(summary, csv, "combat", "kill_" + c[0],
                Double.parseDouble(c[1]), h.data.consumeInstantaneousImpulse(pos));
        }

        String[][] mining = {
            {"ancient_debris", "0.14"},
            {"diamond_ore", "0.11"},
            {"deepslate_diamond_ore", "0.11"},
            {"emerald_ore", "0.09"},
            {"deepslate_emerald_ore", "0.09"},
            {"deepslate_gold_ore", "0.078"},
            {"coal_ore", "0.056"},
            {"coal_block", "0.056"},
            {"iron_ore", "0.052"},
            {"deepslate", "0.048"},
            {"stone", "0.042"},
            {"dirt", "0.008"}
        };
        Harness miningHarness = harness();
        int index = 0;
        for (String[] m : mining) {
            ChunkPos pos = new ChunkPos(100 + index++, 0);
            ChunkTensionManager.AppliedImpulse impulse =
                ChunkTensionManager.addMiningTension(miningHarness.world, pos, m[0]);
            checkConsumed(summary, csv, "mining", "base_" + m[0],
                Double.parseDouble(m[1]), miningHarness.data.consumeInstantaneousImpulse(pos));
            row(summary, csv, "mining", "multiplier_" + m[0],
                "1.0", Double.toString(impulse.rateMultiplier()),
                impulse.rateMultiplier() == 1.0);
        }

        // Rate multiplier: second and third break of the same chunk.
        ChunkPos repeat = new ChunkPos(200, 0);
        double first = ChunkTensionManager.addMiningTension(miningHarness.world, repeat, "stone")
            .effectiveMagnitude();
        miningHarness.data.consumeInstantaneousImpulse(repeat);
        double second = ChunkTensionManager.addMiningTension(miningHarness.world, repeat, "stone")
            .effectiveMagnitude();
        miningHarness.data.consumeInstantaneousImpulse(repeat);
        double third = ChunkTensionManager.addMiningTension(miningHarness.world, repeat, "stone")
            .effectiveMagnitude();
        checkConsumed(summary, csv, "mining", "rate_first", 0.042, first);
        checkConsumed(summary, csv, "mining", "rate_second", 0.042 * 1.12, second);
        checkConsumed(summary, csv, "mining", "rate_third", 0.042 * 1.24, third);
    }

    private static void checkConsumed(Summary summary, StringBuilder csv, String id,
                                      String check, double expected, double actual) {
        row(summary, csv, id, check, Double.toString(expected), Double.toString(actual),
            Math.abs(expected - actual) <= TOLERANCE);
    }

    // ------------------------------------------------------------------
    // Reflected production constants
    // ------------------------------------------------------------------

    private static void verifyConstants(Summary summary, StringBuilder csv) throws Exception {
        checkConstant(summary, csv, "portal", "NETHER_PORTAL_TENSION", 0.05);
        checkConstant(summary, csv, "sleep", "SLEEP_LOCAL_RELIEF", 0.02);
        checkConstant(summary, csv, "bulk_build", "BULK_BUILD_TENSION", 0.01);
        checkConstant(summary, csv, "enchant", "ENCHANTING_TENSION", 0.01);
        checkConstant(summary, csv, "deep_mining", "DEEP_MINING_TENSION", 0.0015);
        checkConstant(summary, csv, "bulk_build", "PLACEMENT_WINDOW_MS", 5000.0);
        checkConstant(summary, csv, "bulk_build", "BULK_PLACEMENT_THRESHOLD", 30.0);
        // Phase 9 raised the same-tree window from 10 to 200 ticks after a live four-log
        // pillar was counted as four separate trees (ordinary sequential chopping).
        checkConstant(summary, csv, "forestry", "LOG_DEDUP_TICK_WINDOW", 200.0);
    }

    private static void checkConstant(Summary summary, StringBuilder csv, String id,
                                      String fieldName, double expected) throws Exception {
        Class<?> type = Class.forName("com.utdmod.event.TensionEvents");
        Field field = type.getDeclaredField(fieldName);
        field.setAccessible(true);
        double actual;
        Object value = field.get(null);
        if (value instanceof Long l) {
            actual = l.doubleValue();
        } else if (value instanceof Integer i) {
            actual = i.doubleValue();
        } else {
            actual = ((Number) value).doubleValue();
        }
        row(summary, csv, id, "constant." + fieldName,
            Double.toString(expected), Double.toString(actual),
            Math.abs(expected - actual) <= TOLERANCE);
    }

    // ------------------------------------------------------------------
    // Source anchors for inline literals
    // ------------------------------------------------------------------

    private static void verifySourceAnchors(Path root, Summary summary, StringBuilder csv)
        throws IOException {
        String tick = Files.readString(root.resolve(
            "src/main/java/com/utdmod/core/TensionServerTick.java"), StandardCharsets.UTF_8);
        anchor(summary, csv, "movement", "move.walk", tick, "amount = 0.0015");
        anchor(summary, csv, "movement", "move.sprint", tick, "amount = 0.0022");
        anchor(summary, csv, "movement", "move.swim", tick, "amount = 0.002;");
        anchor(summary, csv, "movement", "move.elytra", tick, "amount = 0.0035");
        anchor(summary, csv, "movement", "move.nether_multiplier", tick, "amount *= 1.25");
        anchor(summary, csv, "movement", "move.displacement_gate", tick,
            "dx * dx + dy * dy + dz * dz > 0.01");
        anchor(summary, csv, "movement", "move.creative_spectator_gate", tick,
            "player.isSpectator() || player.isCreative()");

        String events = Files.readString(root.resolve(
            "src/main/java/com/utdmod/event/TensionEvents.java"), StandardCharsets.UTF_8);
        anchor(summary, csv, "deep_mining", "cadence.200_ticks", events,
            "currentTime % 200 != 0");
        anchor(summary, csv, "deep_mining", "gate.y_below_20", events, "player.getY() < 20");
        anchor(summary, csv, "sleep", "gate.fractured_threshold", events,
            "effective > TensionThresholds.CHUNK_FRACTURED_THRESHOLD");
        anchor(summary, csv, "forestry", "dedup.chebyshev_2", events,
            "dx <= 2 && dy <= 2 && dz <= 2");
        anchor(summary, csv, "combat", "kill.villager_classification", events,
            "typeId.contains(\"villager\")");
    }

    private static void anchor(Summary summary, StringBuilder csv, String id, String check,
                               String source, String token) {
        row(summary, csv, id, "source_anchor." + check, "present",
            Boolean.toString(source.contains(token)), source.contains(token));
    }

    // ------------------------------------------------------------------
    // SubstrateEvent API boundary
    // ------------------------------------------------------------------

    private static void verifyApiBoundary(Summary summary, StringBuilder csv) {
        Identifier source = Identifier.of("utd", "test");
        Identifier type = Identifier.of("utd", "test_event");
        Identifier dim = Identifier.of("minecraft", "overworld");
        ChunkPos chunk = new ChunkPos(0, 0);

        checkReject(summary, csv, "null_event", null, SubstrateEventValidator.RejectReason.NULL_EVENT);
        checkReject(summary, csv, "missing_source",
            event(null, 1, type, dim, chunk, Map.of(), 0.1),
            SubstrateEventValidator.RejectReason.MISSING_SOURCE);
        checkReject(summary, csv, "missing_event_type",
            event(source, 1, null, dim, chunk, Map.of(), 0.1),
            SubstrateEventValidator.RejectReason.MISSING_EVENT_TYPE);
        checkReject(summary, csv, "missing_chunk",
            event(source, 1, type, dim, null, Map.of(), 0.1),
            SubstrateEventValidator.RejectReason.MISSING_CHUNK);
        checkReject(summary, csv, "bad_mapping_version",
            event(source, 0, type, dim, chunk, Map.of(), 0.1),
            SubstrateEventValidator.RejectReason.BAD_MAPPING_VERSION);
        checkReject(summary, csv, "non_finite",
            event(source, 1, type, dim, chunk, Map.of(), Double.NaN),
            SubstrateEventValidator.RejectReason.NON_FINITE_MAGNITUDE);
        checkReject(summary, csv, "negative",
            event(source, 1, type, dim, chunk, Map.of(), -0.1),
            SubstrateEventValidator.RejectReason.NEGATIVE_MAGNITUDE);
        checkReject(summary, csv, "over_cap",
            event(source, 1, type, dim, chunk, Map.of(), 2.1),
            SubstrateEventValidator.RejectReason.MAGNITUDE_OVER_CAP);
        checkReject(summary, csv, "aspect_over_cap",
            event(source, 1, type, dim, chunk, Map.of(AspectType.EXTRACTIVE, 1.5), 0.0),
            SubstrateEventValidator.RejectReason.BAD_ASPECT_VALUE);
        checkReject(summary, csv, "aspect_negative",
            event(source, 1, type, dim, chunk, Map.of(AspectType.EXTRACTIVE, -0.1), 0.0),
            SubstrateEventValidator.RejectReason.BAD_ASPECT_VALUE);
        Map<AspectType, Double> nullValue = new EnumMap<>(AspectType.class);
        nullValue.put(AspectType.EXTRACTIVE, null);
        checkReject(summary, csv, "aspect_null_value",
            event(source, 1, type, dim, chunk, nullValue, 0.0),
            SubstrateEventValidator.RejectReason.BAD_ASPECT_VALUE);

        SubstrateEvent valid = event(source, 1, type, dim, chunk,
            Map.of(AspectType.EXTRACTIVE, 0.5), 0.3);
        row(summary, csv, "external_api", "valid_accepted",
            "true", Boolean.toString(SubstrateEventValidator.validate(valid).accepted),
            SubstrateEventValidator.validate(valid).accepted);
    }

    private static void checkReject(Summary summary, StringBuilder csv, String check,
                                    SubstrateEvent event,
                                    SubstrateEventValidator.RejectReason expected) {
        SubstrateEventValidator.Result result = SubstrateEventValidator.validate(event);
        String actual = result.accepted ? "ACCEPTED"
            : (result.reason == null ? "null" : result.reason.name());
        row(summary, csv, "external_api", check, expected.name(), actual,
            !result.accepted && result.reason == expected);
    }

    private static SubstrateEvent event(Identifier source, int mappingVersion, Identifier type,
                                        Identifier dimension, ChunkPos chunk,
                                        Map<AspectType, Double> aspects,
                                        double disturbance) {
        return new SubstrateEvent(source, mappingVersion, type, dimension, chunk, 0L,
            aspects, disturbance);
    }

    private static void verifySink(Summary summary, StringBuilder csv) throws Exception {
        boolean previous = UTDConfig.modalEnabled;
        try {
            Identifier source = Identifier.of("utd", "test");
            Identifier type = Identifier.of("utd", "test_event");
            Identifier dim = Identifier.of("minecraft", "overworld");
            SubstrateEvent event = new SubstrateEvent(source, 1, type, dim, new ChunkPos(0, 0), 0L,
                Map.of(AspectType.EXTRACTIVE, 0.5, AspectType.ARCANE, 0.25), 0.3);

            UTDConfig.modalEnabled = true;
            Harness h = harness();
            SubstrateEventSink.ApplyResult applied = SubstrateEventSink.apply(h.world, event);
            row(summary, csv, "external_api", "sink_applied",
                "true", Boolean.toString(applied.applied), applied.applied);
            ChunkPos pos = event.chunk;
            row(summary, csv, "external_api", "sink_aspect_extractive",
                "0.5", Double.toString(h.data.getModalState(pos).getInputAccum(AspectType.EXTRACTIVE)),
                h.data.getModalState(pos).getInputAccum(AspectType.EXTRACTIVE) == 0.5);
            row(summary, csv, "external_api", "sink_aspect_arcane",
                "0.25", Double.toString(h.data.getModalState(pos).getInputAccum(AspectType.ARCANE)),
                h.data.getModalState(pos).getInputAccum(AspectType.ARCANE) == 0.25);
            checkConsumed(summary, csv, "external_api", "sink_disturbance",
                0.3, h.data.consumeInstantaneousImpulse(pos));

            UTDConfig.modalEnabled = false;
            Harness disabled = harness();
            SubstrateEventSink.apply(disabled.world, event);
            row(summary, csv, "external_api", "sink_modal_disabled_skips_aspects",
                "true", Boolean.toString(disabled.data.getModalState(pos) == null),
                disabled.data.getModalState(pos) == null);
            checkConsumed(summary, csv, "external_api", "sink_modal_disabled_keeps_disturbance",
                0.3, disabled.data.consumeInstantaneousImpulse(pos));

            SubstrateEvent invalid = event(null, 1, type, dim, pos, Map.of(), 0.1);
            SubstrateEventSink.ApplyResult rejected = SubstrateEventSink.apply(disabled.world, invalid);
            row(summary, csv, "external_api", "sink_rejected",
                "MISSING_SOURCE", rejected.rejectReason == null
                    ? "null" : rejected.rejectReason.name(),
                !rejected.applied
                    && rejected.rejectReason == SubstrateEventValidator.RejectReason.MISSING_SOURCE);

            SubstrateEventSink.ApplyResult skipped = SubstrateEventSink.apply(null, event);
            row(summary, csv, "external_api", "sink_null_world_skipped",
                "world is null", skipped.detail, !skipped.applied && "world is null".equals(skipped.detail));
        } finally {
            UTDConfig.modalEnabled = previous;
        }
    }

    // ------------------------------------------------------------------
    // Harness world
    // ------------------------------------------------------------------

    private record Harness(ServerWorld world, ChunkTensionData data) {}

    private static Harness harness() throws Exception {
        HeadlessBootstrap.ensure();
        ChunkTensionData data = new ChunkTensionData();
        File dir = new File(System.getProperty("java.io.tmpdir"),
            "utd-reference-event-" + ProcessHandle.current().pid() + "-" + System.nanoTime());
        if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory()) {
            throw new IllegalStateException("cannot create event oracle directory: " + dir);
        }
        PersistentStateManager manager = new PersistentStateManager(dir, null);
        manager.set("chunk_tension_data", data);
        return new Harness(EventWorld.create(manager), data);
    }

    /** Constructor-bypassed world: no chunks, no server, no block registry. */
    static final class EventWorld extends ServerWorld {
        @SuppressWarnings("unused")
        EventWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static EventWorld create(PersistentStateManager manager) throws Exception {
            EventWorld world = (EventWorld) HeadlessBootstrap.unsafe().allocateInstance(EventWorld.class);
            world.manager = manager;
            return world;
        }

        private PersistentStateManager manager;

        @Override
        public boolean isChunkLoaded(int x, int z) {
            return true;
        }

        @Override
        public PersistentStateManager getPersistentStateManager() {
            return manager;
        }

        @Override
        public RegistryKey<World> getRegistryKey() {
            return World.OVERWORLD;
        }

        @Override
        public long getTime() {
            return 0L;
        }
    }

    // ------------------------------------------------------------------
    // CSV helpers
    // ------------------------------------------------------------------

    private static boolean nonBlank(String value) {
        return value != null && !value.isBlank();
    }

    private static void present(Summary summary, StringBuilder csv, String id,
                                String check, String value) {
        boolean ok = nonBlank(value);
        row(summary, csv, id, check, "non-blank",
            ok ? "present" : "blank", ok);
    }

    private static void row(Summary summary, StringBuilder csv, String id, String check,
                            String expected, String actual, boolean pass) {
        summary.checks++;
        if (!pass) {
            summary.failures++;
            summary.failedChecks.add(id + "/" + check + " expected=" + expected + " actual=" + actual);
        }
        csv.append(id).append(',').append(check).append(',')
            .append(expected).append(',').append(actual).append(',')
            .append(pass).append('\n');
    }

    @SuppressWarnings("unused")
    private static Map<AspectType, Double> map(Object... pairs) {
        Map<AspectType, Double> out = new LinkedHashMap<>();
        for (int i = 0; i + 1 < pairs.length; i += 2) {
            out.put((AspectType) pairs[i], (Double) pairs[i + 1]);
        }
        return out;
    }
}

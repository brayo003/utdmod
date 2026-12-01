package com.utdmod.ecology;

import com.utdmod.config.UTDConfig;
import com.utdmod.replay.SemanticTelemetry;
import com.utdmod.replay.SemanticTelemetrySchema;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.List;

/**
 * S3-B observational telemetry smoke fixture (headless; does not launch Minecraft).
 *
 * <p>This is the §9.7 "isolated non-live test fixture" for the S3-B observational instrumentation
 * task. It exercises every one of the seven §6 telemetry builders through the production
 * {@link SuccessionTelemetry} host and the shared opt-in {@link SemanticTelemetry} persist path,
 * then writes the durable JSONL to a stable evidence file so §9.8 ("verify every required §6 event
 * type is emitted") and §8 test 14 ("logger shutdown preserves all records") can be verified
 * against a genuine artifact rather than a unit-test assertion alone.
 *
 * <p>It uses a private, disposable {@link SuccessionState} to obtain a real
 * {@link SuccessionModel.Transition} branch value and never touches any world, region, save or the
 * preserved {@code world_b}. It is observational: it only reads values the production path would
 * already compute, and it mutates nothing outside its own throwaway objects.
 *
 * <p>Output: {@code analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTATION_IMPLEMENTATION/S3B_TELEMETRY_SMOKE_TEST.jsonl}.
 */
public final class S3BTelemetrySmokeFixture {

    private static final String DIM = "minecraft:overworld";

    private S3BTelemetrySmokeFixture() {}

    public static void main(String[] args) throws Exception {
        Path repoRoot = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path outDir = repoRoot.resolve("analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTATION_COMPLIANCE_CORRECTION");
        Files.createDirectories(outDir);

        // Durable telemetry routed to a private temp directory so nothing is written under the
        // production utd_logs/ path; the fixture copies the artifact into the evidence directory.
        Path tempRoot = Files.createTempDirectory("s3b_telemetry_smoke_");

        UTDConfig.semanticTelemetryEnabled = true;
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.setPersistRootOverride(tempRoot);
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.clear();
        SemanticTelemetry.openSessionIfPersisting();
        String sessionId = SemanticTelemetry.currentSessionId();

        emitAllEventTypes();

        int accepted = SemanticTelemetry.size();
        SemanticTelemetry.flushAndClosePersist();
        Path produced = SemanticTelemetry.persistPath();
        if (produced == null || !Files.exists(produced)) {
            throw new IllegalStateException("persist path was not produced");
        }
        Path target = outDir.resolve("S3B_TELEMETRY_SMOKE_TEST.jsonl");
        Files.copy(produced, target, StandardCopyOption.REPLACE_EXISTING);

        List<String> lines = new ArrayList<>();
        try (var stream = Files.lines(target, StandardCharsets.UTF_8)) {
            stream.filter(l -> !l.isBlank()).forEach(lines::add);
        }

        System.out.println("S3B_SMOKE session_id=" + sessionId);
        System.out.println("S3B_SMOKE accepted_records=" + accepted);
        System.out.println("S3B_SMOKE durable_lines=" + lines.size());
        for (String event : List.of(
            SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION,
            SemanticTelemetrySchema.EVENT_DISTURBANCE_DECOMPOSITION,
            SemanticTelemetrySchema.EVENT_RECOVERY_SUPPORT,
            SemanticTelemetrySchema.EVENT_GROUND_RESTORATION,
            SemanticTelemetrySchema.EVENT_SCHEDULER_SELECTION,
            SemanticTelemetrySchema.EVENT_TERRAIN_PERSISTENCE,
            SemanticTelemetrySchema.EVENT_VEGETATION_ACTUATOR)) {
            boolean present = lines.stream().anyMatch(l -> l.contains("\"" + event + "\""));
            System.out.println("S3B_SMOKE event_present " + event + "=" + present);
        }
        System.out.println("S3B_SMOKE persist_io_failures=" + SemanticTelemetry.persistIoFailures());
        System.out.println("S3B_SMOKE output=" + target);

        // Restore the fixture seam and remove the private temp copy.
        SemanticTelemetry.setPersistRootOverride(null);
        deleteRecursively(tempRoot);

        if (accepted < 7) {
            throw new IllegalStateException("expected at least one record per §6 event type, got " + accepted);
        }
    }

    /** Emits at least one record for every §6 event type, including explicit rejection cases. */
    private static void emitAllEventTypes() {
        // §6.1 succession transitions: DEGRADE / RECOVER / HOLD / MATURE, branch from the model itself.
        SuccessionState degrading = new SuccessionState();
        degrading.setStage(SuccessionModel.degradationStageFor(1.0));
        degrading.setDegradationProgress(1.0);
        SuccessionTelemetry.StateView preDeg = SuccessionTelemetry.StateView.of(degrading);
        SuccessionModel.Transition degBranch = SuccessionModel.update(degrading, 0.5, 0.0, 10L);
        SuccessionTelemetry.recordSuccessionTransition(10L, "local", DIM, 1, 0, 0, degBranch, 0.5, 0.0,
            preDeg, SuccessionTelemetry.StateView.of(degrading));

        SuccessionState recovering = new SuccessionState();
        recovering.setStage(SuccessionModel.degradationStageFor(1.0));
        recovering.setDegradationProgress(1.0);
        SuccessionTelemetry.StateView preRec = SuccessionTelemetry.StateView.of(recovering);
        SuccessionModel.Transition recBranch = SuccessionModel.update(recovering, 0.0, 1.0, 20L);
        SuccessionTelemetry.recordSuccessionTransition(20L, "local", DIM, 1, 0, 0, recBranch, 0.0, 1.0,
            preRec, SuccessionTelemetry.StateView.of(recovering));

        SuccessionState holding = new SuccessionState();
        holding.setDegradationProgress(1.0);
        SuccessionTelemetry.StateView preHold = SuccessionTelemetry.StateView.of(holding);
        SuccessionModel.Transition holdBranch = SuccessionModel.update(holding, 0.0, 0.0, 30L);
        SuccessionTelemetry.recordSuccessionTransition(30L, "local", DIM, 1, 0, 0, holdBranch, 0.0, 0.0,
            preHold, SuccessionTelemetry.StateView.of(holding));

        SuccessionState mature = new SuccessionState();
        SuccessionModel.markMature(mature);
        SuccessionTelemetry.StateView preMat = SuccessionTelemetry.StateView.of(mature);
        SuccessionModel.Transition matBranch = SuccessionModel.update(mature, 1.0, 1.0, 40L);
        SuccessionTelemetry.recordSuccessionTransition(40L, "region", DIM, 1, null, null, matBranch, 1.0, 1.0,
            preMat, SuccessionTelemetry.StateView.of(mature));

        // §6.2 disturbance decomposition (contributions recorded separately; missing values stay null).
        SuccessionTelemetry.recordDisturbanceDecomposition(55L, DIM, 2, 1, 1,
            0.30, 0.70, 0.50, 0.20, 0.50, null, null, 1.0, 3.0, true);
        SuccessionTelemetry.recordDisturbanceDecomposition(56L, DIM, 2, 1, 1,
            null, null, null, null, null, null, null, null, null, false);

        // §6.3 recovery support / regeneration with explicit gate results and rejection reasons.
        SuccessionTelemetry.recordRecoverySupport(70L, DIM, 1, 0, 0,
            0.12, 40L, 40L, 0.6, 0.2, 0.8, 0.5, 0.35);
        SuccessionTelemetry.recordRecoverySupport(71L, DIM, 1, 0, 0,
            0.12, 3L, 40L, 0.0, 0.0, 0.0, 0.0, 0.35);
        SuccessionTelemetry.recordRecoverySupport(72L, DIM, 1, 0, 0,
            null, 0L, 40L, 0.0, 0.0, 0.0, 0.0, 0.35);

        // §6.4 ground restoration (eligible/accepted positive case and an explicit rejection).
        SuccessionTelemetry.GroundTrace eligible = new SuccessionTelemetry.GroundTrace();
        eligible.branch = "recovery_stage";
        eligible.evaluated = true;
        eligible.eligible = true;
        eligible.selectedAction = "restore_ground_to_grass";
        eligible.intendedBlock = "minecraft:grass_block";
        eligible.preBlock = "minecraft:dirt";
        eligible.attempted = true;
        eligible.accepted = true;
        eligible.resultingBlock = "minecraft:grass_block";
        SuccessionTelemetry.recordGroundRestoration(80L, DIM, 1, 5, 6, 81, 64, 97, eligible);

        SuccessionTelemetry.GroundTrace rejected = new SuccessionTelemetry.GroundTrace();
        rejected.branch = "growing";
        rejected.evaluated = true;
        rejected.eligible = false;
        rejected.rejectionReason = "surface_not_transitional_soil";
        SuccessionTelemetry.recordGroundRestoration(81L, DIM, 1, 5, 6, 81, 64, 97, rejected);

        // Req B negative branch: the ground-restoration branch was NOT evaluated, with an explicit
        // source-level reason (degradation route and ancient/mature route never reach restoration).
        SuccessionTelemetry.GroundTrace notEvaluatedDegradation = new SuccessionTelemetry.GroundTrace();
        notEvaluatedDegradation.branch = "degradation";
        notEvaluatedDegradation.evaluated = false;
        notEvaluatedDegradation.notEvaluatedReason = "degradation_route_restoration_not_evaluated";
        SuccessionTelemetry.recordGroundRestoration(82L, DIM, 1, 5, 6, 81, 64, 97, notEvaluatedDegradation);

        SuccessionTelemetry.GroundTrace notEvaluatedMature = new SuccessionTelemetry.GroundTrace();
        notEvaluatedMature.branch = "ancient_or_mature";
        notEvaluatedMature.evaluated = false;
        notEvaluatedMature.notEvaluatedReason = "mature_stage_route_restoration_not_evaluated";
        SuccessionTelemetry.recordGroundRestoration(83L, DIM, 1, 5, 6, 81, 64, 97, notEvaluatedMature);

        // §6.6 scheduler selection (selected+executed and selected+skipped with a reason), plus the
        // Req D negative-coverage outcomes: not selected this step, not in any candidate set, and a
        // decision the instrumentation could not observe.
        SuccessionTelemetry.recordSchedulerSelection(1000L, 4, DIM, 12, -8, 0,
            Boolean.TRUE, true, false, null,
            SuccessionTelemetry.SELECTION_SELECTED_EXECUTED, 5, 2);
        SuccessionTelemetry.recordSchedulerSelection(1001L, 4, DIM, 13, -8, 1,
            Boolean.TRUE, false, true, "chunk_not_loaded",
            SuccessionTelemetry.SELECTION_SELECTED_SKIPPED, 5, 2);
        SuccessionTelemetry.recordSchedulerSelection(1002L, 4, DIM, -20, -13, null,
            Boolean.FALSE, false, false, "not_selected_this_step_region_budget",
            SuccessionTelemetry.SELECTION_NOT_SELECTED, 5, 2);
        SuccessionTelemetry.recordSchedulerSelection(1003L, null, DIM, 999, 999, null,
            Boolean.FALSE, false, false, "not_in_any_processed_region_candidate_set",
            SuccessionTelemetry.SELECTION_NOT_IN_CANDIDATE_SET, null, null);
        SuccessionTelemetry.recordSchedulerSelection(1004L, null, DIM, 998, 998, null,
            null, false, false, "selection_decision_not_observable",
            SuccessionTelemetry.SELECTION_UNOBSERVABLE, null, null);

        // §6.7 terrain persistence (Req C: five distinct dimensions, never conflated). A state-layer
        // capture records succession state only; a mutation capture is followed by a later
        // re-observation that establishes same-session (never disk) persistence.
        SuccessionTelemetry.recordTerrainPersistenceCapture(90L, 1, DIM, 0, 0,
            "EARLY_RECOVERY", 0.0, 0.0, 0.5, Boolean.TRUE, Boolean.TRUE);
        SuccessionTelemetry.recordTerrainPersistenceCapture(91L, 1, DIM, 0, 0,
            null, null, null, null, null, null);
        SuccessionTelemetry.recordGroundMutationPersistence(92L, 1, DIM, 5, 64, 6,
            "EARLY_RECOVERY", Boolean.TRUE, "restore_ground_to_grass",
            Boolean.TRUE, "minecraft:dirt", "minecraft:grass_block");
        SuccessionTelemetry.observeTerrainAfterMutation(5, 64, 6, 120L, 1, DIM,
            "minecraft:grass_block");

        // §6.5 AWE-5 vegetation actuator with gate-by-gate pass/fail (rejecting gate false;
        // unreached gates null, so the failing gate is unambiguous).
        SuccessionTelemetry.Awe5Trace t = new SuccessionTelemetry.Awe5Trace();
        t.tick = 900L;
        t.dimension = DIM;
        t.chunkX = -20;
        t.chunkZ = -13;
        t.targetX = -320;
        t.targetY = 64;
        t.targetZ = -208;
        t.vegetationCondition = 0.0895;
        t.minVegetationCondition = 0.35;
        t.deepHistory = 0.30;
        t.memory = 0.10;
        t.ecologicalStress = 0.20;
        t.activation = 0.50;
        t.propagule = 0.05;
        t.regenerationPotential = 0.12;
        t.soilMaturity = 0.04;
        t.stageIndex = 1;
        t.lastLight = 15;
        t.gateArgsValid = Boolean.TRUE;
        t.gateChunkLoaded = Boolean.TRUE;
        t.gateSubstrateAuthorised = Boolean.FALSE;
        t.rejectionReason = "substrate_not_authorised";
        t.decisionRationale = "substrate gate rejected before vegetation threshold was tested";
        t.outcome = "THRESHOLD_NOT_MET";
        SuccessionTelemetry.recordVegetationActuator(t);

        // The historical live evidence reported THRESHOLD_NOT_MET for a below-threshold unit; that
        // is reproduced here through the vegetation gate explicitly rather than hardcoded anywhere
        // in production code. Kept as a second trace to show the gate path distinguished.
        SuccessionTelemetry.Awe5Trace t2 = new SuccessionTelemetry.Awe5Trace();
        t2.tick = 901L;
        t2.dimension = DIM;
        t2.chunkX = -20;
        t2.chunkZ = -13;
        t2.vegetationCondition = 0.0895;
        t2.minVegetationCondition = 0.35;
        t2.gateArgsValid = Boolean.TRUE;
        t2.gateChunkLoaded = Boolean.TRUE;
        t2.gateSubstrateAuthorised = Boolean.TRUE;
        t2.gateCooldown = Boolean.TRUE;
        t2.gateLocalState = Boolean.TRUE;
        t2.gateEstablishes = Boolean.FALSE;
        t2.rejectionReason = "vegetation_below_min";
        t2.decisionRationale = "vegetation condition below minimum establishment threshold";
        t2.outcome = "THRESHOLD_NOT_MET";
        SuccessionTelemetry.recordVegetationActuator(t2);
    }

    private static void deleteRecursively(Path root) {
        try (var walk = Files.walk(root)) {
            walk.sorted((a, b) -> b.getNameCount() - a.getNameCount()).forEach(p -> {
                try {
                    Files.deleteIfExists(p);
                } catch (Exception ignored) {
                    // best-effort cleanup of a private temp directory
                }
            });
        } catch (Exception ignored) {
            // best-effort cleanup
        }
    }
}

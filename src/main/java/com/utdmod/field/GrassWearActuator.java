package com.utdmod.field;

import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.IntentType;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.interpretation.SpatialBehaviorHelper.PathWearTrace;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SpatialTrafficLedger;
import com.utdmod.tension.SubstrateState;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Transport-aligned persistent travel corridors expressed as worn paths across loaded chunks.
 *
 * <p>The path is substrate-mediated: eligibility is derived from {@code corridorStrength} and
 * {@code roadFormationTendency} (both computed from the shared substrate by
 * {@code SubstrateInterpretationEngine}) and the resolved corridor direction follows transport
 * bias plus the strongest loaded neighbor corridor. No route counter, no predetermined line, no
 * Baritone dependency.
 */
public final class GrassWearActuator implements FieldActuator {

  /**
   * Minimum corridorStrength for a chunk to be eligible for path formation.
   *
   * <p><b>Calibration basis (verified numerically 2026-11-12):</b>
   * corridorStrength = (Σ |T_stored_neighbor − T_stored_center|) / 4, where
   * T_stored = max(0, incomingTransport).  For the actively-walked chunk, net
   * flux is outward so T_stored = 0; the inactive neighbor accumulates
   * T_stored = pairwiseFlux × transportGain × capacitySink.
   *
   * <p>At walking equilibrium (A ≈ 0.033–0.043, single inactive neighbor):
   * T_stored_inactive ≈ 7.8e-6 – 1.3e-5, so corridorStrength ≈ 1.9e-6 – 3.3e-6.
   *
   * <p>This threshold is set at 1.0e-6 so that:
   * <ul>
   *   <li>An isolated chunk (symmetric or no neighbors) has CS = 0 and cannot trigger.</li>
   *   <li>Symmetric activation (equal A both sides) has CS = 0 and cannot trigger.</li>
   *   <li>Brief walking (< ~30 integration steps, A < 0.025) stays below threshold.</li>
   *   <li>Sustained asymmetric walking (A ≥ ~0.028, reached after ~40–80 steps) crosses
   *       threshold and remains eligible while walking continues.</li>
   *   <li>Sprinting crosses threshold within ~17 s (68 steps).</li>
   *   <li>Stone mining (A ≈ 0.27) exceeds threshold by ~100×, as intended.</li>
   * </ul>
   *
   * <p>Root cause of the previous 0.0005 value: its Javadoc cited T_stored ≈ 0.0003–0.001
   * which is 50–100× larger than the actual production value.  0.0005 required A ≈ 0.70,
   * never reachable from walking (walking equilibrium A ≈ 0.033–0.043).
   *
   * <p>Change from 0.0005 (unreachable from walking) to 1e-6 (reachable after ~40–80 steps
   * of sustained asymmetric walking). Negative controls preserved: stationary = 0, symmetric
   * = 0, random noise below A = 0.025 = below threshold.
   * Logged in INTEGRATED_MECHANICS_READINESS/PARAMETER_CHANGE_REGISTER.md.
   */
  public static final double CORRIDOR_STRENGTH_THRESHOLD = 1e-6;
  /** Threshold at which road-formation tendency alone qualifies a chunk. */
  public static final double ROAD_FORMATION_THRESHOLD = 0.45;
  /**
   * Minimum persisted traversal exposure (block-distance units) for foot traffic to qualify.
   *
   * <p>Calibration: crossing a 16-block chunk once on foot deposits ~16 units. A live
   * two-pass run measured 31.55 units: the 30-minute half-life removes roughly 1% while
   * the player turns around, and per-tick position sampling removes a small amount at
   * chunk edges. A threshold of 32 therefore required a short third pass in practice.
   * The threshold is set to 31.0 so two complete passes within roughly half a minute
   * qualify, while a single pass (15.9-16.0) remains far below. This is a movement
   * calibration backed by the Phase 9 live trace, not a change to the field equations.
   */
  public static final double TRAVERSAL_WEAR_THRESHOLD = 31.0;

  /** Telemetry-only carrier for the eligibility decision. Never read by the decision path. */
  static final class PathWearResult {
    final double corridorStrength;
    final double roadFormationTendency;
    final double traversalExposure;
    final IntentType intent;
    final boolean corridorPass;
    final boolean roadPass;
    final boolean traversalPass;
    final boolean intentPass;
    final boolean eligible;

    PathWearResult(double corridorStrength, double roadFormationTendency, double traversalExposure,
                   IntentType intent, boolean corridorPass, boolean roadPass,
                   boolean traversalPass, boolean intentPass, boolean eligible) {
      this.corridorStrength = corridorStrength;
      this.roadFormationTendency = roadFormationTendency;
      this.traversalExposure = traversalExposure;
      this.intent = intent;
      this.corridorPass = corridorPass;
      this.roadPass = roadPass;
      this.traversalPass = traversalPass;
      this.intentPass = intentPass;
      this.eligible = eligible;
    }
  }

  private static final AtomicLong EVALUATION_SEQ = new AtomicLong();

  /**
   * Authoritative eligibility: CREATE_ROAD intent OR corridor OR road-formation threshold
   * OR sustained traversal exposure from repeated foot traffic.
   *
   * <p>Backward-compatible overload: callers without the traversal ledger behave exactly
   * as before (traversal branch contributes 0).
   */
  public static boolean isPathEligible(double corridorStrength, double roadFormationTendency, IntentType intent) {
    return isPathEligible(corridorStrength, roadFormationTendency, intent, 0.0);
  }

  public static boolean isPathEligible(double corridorStrength, double roadFormationTendency,
                                       IntentType intent, double traversalExposure) {
    return intent == IntentType.CREATE_ROAD
        || corridorStrength >= CORRIDOR_STRENGTH_THRESHOLD
        || roadFormationTendency >= ROAD_FORMATION_THRESHOLD
        || traversalExposure >= TRAVERSAL_WEAR_THRESHOLD;
  }

  static PathWearResult evaluatePathGate(double corridorStrength, double roadFormationTendency, IntentType intent) {
    return evaluatePathGate(corridorStrength, roadFormationTendency, intent, 0.0);
  }

  static PathWearResult evaluatePathGate(double corridorStrength, double roadFormationTendency,
                                         IntentType intent, double traversalExposure) {
    boolean corridorPass = corridorStrength >= CORRIDOR_STRENGTH_THRESHOLD;
    boolean roadPass = roadFormationTendency >= ROAD_FORMATION_THRESHOLD;
    boolean traversalPass = traversalExposure >= TRAVERSAL_WEAR_THRESHOLD;
    boolean intentPass = intent == IntentType.CREATE_ROAD;
    boolean eligible = corridorPass || roadPass || traversalPass || intentPass;
    return new PathWearResult(corridorStrength, roadFormationTendency, traversalExposure, intent,
        corridorPass, roadPass, traversalPass, intentPass, eligible);
  }

  static PathWearResult telemetryGateOrNull(boolean telemetryOn, double corridorStrength,
                                            double roadFormationTendency, IntentType intent) {
    return telemetryGateOrNull(telemetryOn, corridorStrength, roadFormationTendency, intent, 0.0);
  }

  static PathWearResult telemetryGateOrNull(boolean telemetryOn, double corridorStrength,
                                            double roadFormationTendency, IntentType intent,
                                            double traversalExposure) {
    return telemetryOn
        ? evaluatePathGate(corridorStrength, roadFormationTendency, intent, traversalExposure)
        : null;
  }

  static PathWearTrace telemetryTraceOrNull(boolean telemetryOn) {
    return telemetryOn ? new PathWearTrace() : null;
  }

  /**
   * Progressive spatial wear driver: applies {@link RoadWearModel} stages to the 4×4 cells that
   * actually received traffic, so geometry follows the real route rather than the chunk's
   * dominant axis. This is a pure read of the ledger; every mutation goes through
   * {@link SpatialBehaviorHelper#wearColumnTo}, which re-checks the surface block immediately
   * before writing and skips ineligible or already-worn blocks.
   *
   * <p>Bounded: at most {@link RoadWearModel#COLUMNS_PER_CELL} columns are touched per eligible
   * cell per pass, using the ledger's rotating cursor so coverage is eventually exhaustive but
   * each pass has a fixed cost.
   *
   * @return number of blocks actually worn
   */
  static int wearSpatialTraffic(ServerWorld world, ChunkPos chunkPos, SpatialTrafficLedger ledger,
                                PathWearTrace trace) {
    if (world == null || chunkPos == null || ledger == null) {
      return 0;
    }
    long startNs = System.nanoTime();
    int eligibleCells = 0;
    int placed = 0;
    int startX = chunkPos.getStartX();
    int startZ = chunkPos.getStartZ();
    for (int index = 0; index < SpatialTrafficLedger.CELLS; index++) {
      double cellValue = Math.max(ledger.getExposure(index), ledger.getDurableWear(index));
      double effective = RoadWearModel.effectiveValue(ledger, index);
      RoadWearModel.RoadStage stage = RoadWearModel.stageFor(effective);
      if (!RoadWearModel.isWearable(stage)) {
        continue;
      }
      eligibleCells++;
      // Ratchet durable wear to the cell's own traffic level (excluding the smoothing bonus) so
      // an established road survives the 30-minute movement-exposure decay; recovery is then
      // governed by the much longer spatial-wear half-life.
      ledger.raiseDurableWear(index, cellValue);
      int gx = SpatialTrafficLedger.cellGridX(index);
      int gz = SpatialTrafficLedger.cellGridZ(index);
      int cursor = ledger.nextSampleCursor(index, RoadWearModel.COLUMNS_PER_CELL);
      for (int c = 0; c < RoadWearModel.COLUMNS_PER_CELL; c++) {
        int slotSize = SpatialTrafficLedger.CELL_SIZE * SpatialTrafficLedger.CELL_SIZE;
        int slot = Math.floorMod(cursor + c, slotSize);
        int x = startX + gx * SpatialTrafficLedger.CELL_SIZE + (slot % SpatialTrafficLedger.CELL_SIZE);
        int z = startZ + gz * SpatialTrafficLedger.CELL_SIZE + (slot / SpatialTrafficLedger.CELL_SIZE);
        Block target = targetBlockFor(RoadWearModel.compositionFor(x, z, stage));
        if (target == null) {
          continue;
        }
        RoadWearMetrics.recordMutationAttempt();
        int wornY = SpatialBehaviorHelper.wearColumnTo(world, x, z, target);
        if (wornY >= 0) {
          placed++;
          RoadWearMetrics.recordMutationCompleted();
          if (trace != null) {
            trace.wornCoordinates.add(x + "," + wornY + "," + z);
          }
        } else {
          RoadWearMetrics.recordInvalidSurfaceSkipped();
        }
      }
    }
    RoadWearMetrics.recordChunkWearProcessed();
    RoadWearMetrics.recordCellsEligibleForWear(eligibleCells);
    RoadWearMetrics.recordUpdateDuration(System.nanoTime() - startNs);
    return placed;
  }

  /**
   * Maps a wear composition to a Minecraft block from the existing palette. Exposed ground at
   * the initial stage becomes plain dirt (not a finished path); later stages may produce dirt
   * path or coarse dirt for a mixed surface.
   */
  static Block targetBlockFor(RoadWearModel.Composition composition) {
    if (composition == null) {
      return null;
    }
    return switch (composition) {
      case EXPOSED_DIRT -> Blocks.DIRT;
      case DIRT_PATH -> Blocks.DIRT_PATH;
      case COARSE_DIRT -> Blocks.COARSE_DIRT;
      case NONE -> null;
    };
  }

  static Map<String, Object> buildActuatorEvaluationRecord(
      long tick, String dimension, int chunkX, int chunkZ,
      SubstrateState substrate, PathWearResult gate, PathWearTrace trace) {
    long seq = EVALUATION_SEQ.incrementAndGet();
    String evaluationId = dimension + ":" + chunkX + "," + chunkZ + "@" + tick + "#" + seq;

    Map<String, Object> m = new LinkedHashMap<>();
    m.put("event", com.utdmod.replay.SemanticTelemetrySchema.EVENT_ACTUATOR_EVALUATION);
    m.put("schema_version", com.utdmod.replay.SemanticTelemetrySchema.VERSION);
    m.put("session_id", com.utdmod.replay.SemanticTelemetry.currentSessionId());
    m.put("actuator_id", "grass_wear");
    m.put("evaluation_id", evaluationId);
    m.put("evaluation_seq", seq);
    m.put("tick", tick);
    m.put("dimension", dimension);
    m.put("chunk_x", chunkX);
    m.put("chunk_z", chunkZ);

    Map<String, Object> sub = new LinkedHashMap<>();
    sub.put("activation", substrate.getActivation());
    sub.put("memory", substrate.getMemory());
    sub.put("field_depth", substrate.getFieldDepth());
    sub.put("baseline", substrate.getBaseline());
    sub.put("structural_resistance", substrate.getStructuralResistance());
    sub.put("transport", substrate.getTransport());
    sub.put("capacity", substrate.getCapacity());
    m.put("substrate", sub);

    m.put("corridor_strength", gate.corridorStrength);
    m.put("road_formation_tendency", gate.roadFormationTendency);
    m.put("traversal_exposure", gate.traversalExposure);
    m.put("intent", gate.intent != null ? gate.intent.name() : null);
    m.put("corridor_pass", gate.corridorPass);
    m.put("road_pass", gate.roadPass);
    m.put("traversal_pass", gate.traversalPass);
    m.put("intent_pass", gate.intentPass);
    m.put("eligible", gate.eligible);

    boolean wearAttempted = gate.eligible;
    List<String> wornCoordinates = trace != null ? List.copyOf(trace.wornCoordinates) : List.of();
    int blocksWorn = wornCoordinates.size();
    boolean worldAccepted = blocksWorn > 0;

    Map<String, Object> wear = new LinkedHashMap<>();
    wear.put("attempted", wearAttempted);
    wear.put("attempt_id", wearAttempted ? evaluationId : null);
    wear.put("direction_step_x", trace != null ? trace.directionStepX : 0);
    wear.put("direction_step_z", trace != null ? trace.directionStepZ : 0);
    wear.put("corridor_strength_resolved", trace != null ? trace.corridorStrength : 0.0);
    wear.put("worn_coordinates", wornCoordinates);
    wear.put("blocks_worn", blocksWorn);
    wear.put("world_accepted", worldAccepted);
    wear.put("outcome_stage", deriveOutcomeStage(gate, trace));
    m.put("path_wear", wear);
    return m;
  }

  /** Distinguishes the outcome stages without collapsing them into a single boolean. */
  static String deriveOutcomeStage(PathWearResult gate, PathWearTrace trace) {
    if (!gate.eligible) {
      return "ELIGIBILITY_DENIED";
    }
    if (trace == null) {
      return "ELIGIBILITY_GRANTED";
    }
    if (trace.wornCoordinates.isEmpty()) {
      return "NO_VALID_SURFACE";
    }
    return "WEAR_SUCCEEDED";
  }

  @Override
  public com.utdmod.experiment.ActuatorOutcome actuate(ServerWorld world, ChunkInterpretation interpretation) {
    if (world == null || interpretation == null || interpretation.semantics == null
        || interpretation.substrate == null) {
      return com.utdmod.experiment.ActuatorOutcome.THRESHOLD_NOT_MET;
    }
    if (!SpatialBehaviorHelper.isChunkLoaded(world, interpretation.chunkPos)) {
      return com.utdmod.experiment.ActuatorOutcome.THRESHOLD_NOT_MET;
    }

    SubstrateSemantics semantics = interpretation.semantics;
    IntentType intent = interpretation.primaryIntent != null ? interpretation.primaryIntent.type : null;
    double corridorStrength = semantics.corridorStrength;
    double roadFormationTendency = semantics.roadFormationTendency;

    boolean telemetryOn = com.utdmod.replay.SemanticTelemetry.isEnabled();
    double traversalExposure = interpretation.traversalExposure;
    PathWearResult gate = telemetryGateOrNull(telemetryOn, corridorStrength, roadFormationTendency,
        intent, traversalExposure);
    boolean eligible;
    if (gate != null) {
      eligible = gate.eligible;
    } else {
      eligible = isPathEligible(corridorStrength, roadFormationTendency, intent, traversalExposure);
    }
    PathWearTrace trace = telemetryTraceOrNull(telemetryOn);

    if (!eligible) {
      if (telemetryOn) {
        com.utdmod.replay.SemanticTelemetry.openSessionIfPersisting();
        com.utdmod.replay.SemanticTelemetry.recordActuatorEvaluation(
            buildActuatorEvaluationRecord(world.getTime(),
                world.getRegistryKey().getValue().toString(),
                interpretation.chunkPos.x, interpretation.chunkPos.z,
                interpretation.substrate, gate, trace));
      }
      return com.utdmod.experiment.ActuatorOutcome.THRESHOLD_NOT_MET;
    }

    int steps = Math.max(1, (int) Math.ceil(roadFormationTendency * 8.0));
    if (intent == IntentType.INITIATE_TRADE || intent == IntentType.CREATE_ROAD) {
      steps = Math.max(steps, 4);
    }
    // A foot-traffic corridor should span the chunk rather than wear only its centre.
    if (traversalExposure >= TRAVERSAL_WEAR_THRESHOLD) {
      steps = Math.max(steps, 9);
    }

    int worn;
    SpatialTrafficLedger ledger = ChunkTensionData.getServerState(world)
        .getSpatialTraffic(interpretation.chunkPos);
    if (ledger != null && ledger.hasWearableCells(RoadWearModel.STAGE1_THRESHOLD)) {
      // Movement-attributed route: wear follows the actual traffic distribution, not the chunk's
      // dominant axis, so curved/branched/variable-width routes emerge from real movement.
      worn = wearSpatialTraffic(world, interpretation.chunkPos, ledger, trace);
    } else if (ledger != null) {
      // Movement was recorded here but has not yet accumulated to the initial-wear stage.
      // Wear nothing yet rather than drawing a premature straight line: below threshold the
      // route is still Stage 0 (natural terrain).
      worn = 0;
    } else {
      // No recorded movement (substrate-induced corridor from trade/road intent or corridor
      // strength): preserve the validated Phase 9 corridor-wear path unchanged.
      worn = SpatialBehaviorHelper.wearCorridorSegment(
          world, interpretation.chunkPos, interpretation, steps, trace);
    }

    if (telemetryOn) {
      com.utdmod.replay.SemanticTelemetry.openSessionIfPersisting();
      com.utdmod.replay.SemanticTelemetry.recordActuatorEvaluation(
          buildActuatorEvaluationRecord(world.getTime(),
              world.getRegistryKey().getValue().toString(),
              interpretation.chunkPos.x, interpretation.chunkPos.z,
              interpretation.substrate, gate, trace));
    }

    if (worn > 0) {
      return com.utdmod.experiment.ActuatorOutcome.SUCCESS;
    }
    return com.utdmod.experiment.ActuatorOutcome.NO_CHANGE;
  }

  @Override
  public String getId() {
    return "grass_wear";
  }
}

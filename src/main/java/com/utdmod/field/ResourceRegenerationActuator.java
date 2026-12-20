package com.utdmod.field;

import com.utdmod.core.TerrainMutationSafety;
import com.utdmod.experiment.WorldMutationAudit;
import com.utdmod.UTDMod;
import com.utdmod.diag.DiagnosticLogs;
import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.IntentType;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.SubstrateState;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.block.BlockState;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.state.property.Properties;
import net.minecraft.state.property.Property;
import net.minecraft.text.Text;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Resource succession from interpreted mining memory, recovery, and prosperity semantics.
 */
public final class ResourceRegenerationActuator implements FieldActuator {

  /** Tri-state result from regeneration sub-operations. */
  enum RegenResult {
    /** A block was found and changed. */
    CHANGED,
    /** A target block was found but was already in the desired state. */
    NO_CHANGE,
    /** No eligible target block was found. */
    NO_TARGET
  }

  /** Substrate mining potential above which ore is precipitated into a mined chunk. */
  static final double ORE_DEPOSIT_THRESHOLD = 0.05;
  /** Ticks between successive ore deposits in the same chunk (rate control / boundedness). */
  static final long ORE_DEPOSIT_COOLDOWN_TICKS = 600L;
  /** Ticks after which an idle chunk's cooldown entry is pruned. */
  static final long ORE_COOLDOWN_CLEANUP_TICKS = 1200L;

  /**
   * Bounded, deterministic chunk-local search offsets (dx, dz). The deposit searches this spread
   * for a {@code STONE}/{@code DEEPSLATE} host instead of writing to one fixed coordinate, which
   * silently produced NO_TARGET whenever that single block was already an ore or a cave.
   */
  private static final int[][] ORE_SEARCH_OFFSETS = {
      {0, 0}, {4, 0}, {0, 4}, {4, 4}, {8, 0}, {0, 8}, {8, 8},
      {-4, 0}, {0, -4}, {-4, -4}, {4, -4}, {-4, 4}, {-8, 0}, {0, -8}, {-8, -8},
      {8, -4}, {-4, 8}, {8, 4}, {4, 8}, {-8, 4}
  };

  static int[][] searchOffsets() {
    return ORE_SEARCH_OFFSETS;
  }

  private static final Map<String, Long> oreDepositCooldowns = new HashMap<>();
  private static long lastOreCleanupTick = -1L;

  /** Target depth for a deposit: substrate potential maps linearly from Y=-32 (high potential) to Y=-1 (threshold). */
  static int computeOreTargetY(double potential) {
    // At potential = ORE_DEPOSIT_THRESHOLD (0.05), Y = -1  (just below bedrock surface)
    // At potential = 0.42 (saturated), Y = -32 (deep formation zone)
    // Clamp to [-32, -1] so we never accidentally place above bedrock level.
    double t = Math.max(0.0, Math.min(1.0,
        (potential - ORE_DEPOSIT_THRESHOLD) / (0.42 - ORE_DEPOSIT_THRESHOLD)));
    return (int) Math.round(-1.0 - t * 31.0);   // -1 at threshold, -32 at saturation
  }

  /** Bounded ore vein size (1..4) that grows with mining potential. */
  static int oreVeinSize(double potential) {
    int size = 1 + (int) Math.floor((potential - ORE_DEPOSIT_THRESHOLD) / 0.05);
    return Math.max(1, Math.min(4, size));
  }

  static boolean canDepositOre(String key, long tick) {
    Long last = oreDepositCooldowns.get(key);
    return last == null || tick - last >= ORE_DEPOSIT_COOLDOWN_TICKS;
  }

  static void recordOreDeposit(String key, long tick) {
    oreDepositCooldowns.put(key, tick);
  }

  static int cleanupExpiredOreCooldowns(long tick) {
    int before = oreDepositCooldowns.size();
    oreDepositCooldowns.entrySet().removeIf(e -> tick - e.getValue() > ORE_COOLDOWN_CLEANUP_TICKS);
    return before - oreDepositCooldowns.size();
  }

  /** Test isolation helper: drops all per-chunk deposit cooldowns. */
  static void clearOreCooldowns() {
    oreDepositCooldowns.clear();
  }

  private static String cooldownKey(ServerWorld world, ChunkPos pos) {
    return world.getRegistryKey().getValue() + ":" + pos.x + "," + pos.z;
  }

  /** Ticks remaining before this chunk may deposit again; 0 when depositable or never deposited. */
  static long cooldownRemainingTicks(String key, long tick) {
    Long last = oreDepositCooldowns.get(key);
    if (last == null) {
      return 0L;
    }
    return Math.max(0L, ORE_DEPOSIT_COOLDOWN_TICKS - (tick - last));
  }

  // -----------------------------------------------------------------------
  // Stage 5.1 — observational actuator instrumentation (no decision changes)
  // -----------------------------------------------------------------------

  /**
   * Immutable result of the ore-eligibility gate. Holds the exact values consumed by the
   * decision (`depth`, `memory`, `activation`, `miningPotential`, bypass/potential flags and the
   * final `eligible` result) so telemetry reports the decision inputs rather than re-deriving them.
   */
  static final class OreGateResult {
    final double depth;
    final double memory;
    final double activation;
    final double miningPotential;
    final double contribDepth;
    final double contribMemory;
    final double contribActivation;
    final double threshold;
    final IntentType intent;
    final boolean continueMiningBypass;
    final boolean substratePotentialPass;
    final boolean eligible;

    OreGateResult(double depth, double memory, double activation, double miningPotential,
                  double contribDepth, double contribMemory, double contribActivation,
                  double threshold, IntentType intent, boolean continueMiningBypass,
                  boolean substratePotentialPass, boolean eligible) {
      this.depth = depth;
      this.memory = memory;
      this.activation = activation;
      this.miningPotential = miningPotential;
      this.contribDepth = contribDepth;
      this.contribMemory = contribMemory;
      this.contribActivation = contribActivation;
      this.threshold = threshold;
      this.intent = intent;
      this.continueMiningBypass = continueMiningBypass;
      this.substratePotentialPass = substratePotentialPass;
      this.eligible = eligible;
    }
  }

  /**
   * Telemetry-only capture of the ore placement sub-operation. Allocated only when telemetry is
   * enabled, and only written to; it is never read by the decision path, so it cannot influence
   * eligibility, cooldown, candidate selection, or placement.
   *
   * <p>{@code placedCoordinates} records <em>every</em> successfully placed block coordinate, in the
   * exact order the placements occurred (the first entry is the anchor). It is allocated lazily on
   * the first successful placement, so a telemetry-enabled evaluation that places nothing still
   * carries no coordinate list.
   */
  static final class OrePlacementTrace {
    boolean cooldownBlocked;
    long cooldownRemainingTicks = -1L;
    boolean attempted;
    boolean candidateFound;
    int targetVeinSize;
    String targetBlockType;
    /** First candidate host coordinate considered ({@code "x,y,z"}), or null. */
    String targetPosition;
    /**
     * Single source of truth for successful placements: every successfully placed block coordinate
     * ({@code "x,y,z"}), in the exact order the placements occurred. Null until the first place. The
     * record derives the anchor, the additional coordinates, and the count from this list, so
     * {@code blocks_placed} can never disagree with the number of recorded successful coordinates.
     */
    List<String> placedCoordinates;
    String result;
    String failureReason;
  }

  /** Monotonic per-JVM evaluation sequence; guarantees stable, unique evaluation ids. */
  private static final AtomicLong EVALUATION_SEQ = new AtomicLong();

  // Phase 9.1 (G-08): actual per-invocation timing for the regeneration operation. The Phase 9
  // evidence measured only the direct integration step (median 2.79 us) after removing the hot
  // vertical scan; these recorders make the actuator's own tail measurable in a live world.
  public static final com.utdmod.diag.InvocationProfiler ACTUATE_TIMING =
      new com.utdmod.diag.InvocationProfiler("resource_regeneration.actuate", 100_000);
  public static final com.utdmod.diag.InvocationProfiler ORE_TIMING =
      new com.utdmod.diag.InvocationProfiler("resource_regeneration.ore", 100_000);
  public static final com.utdmod.diag.InvocationProfiler CROP_TIMING =
      new com.utdmod.diag.InvocationProfiler("resource_regeneration.crop", 100_000);
  public static final com.utdmod.diag.InvocationProfiler SURFACE_TIMING =
      new com.utdmod.diag.InvocationProfiler("resource_regeneration.surface", 100_000);
  private static final AtomicLong ACTUATE_SEQ = new AtomicLong();

  /**
   * Authoritative substrate mining potential. This is the single expression used by both the
   * decision path and the telemetry carrier, so the value reported can never diverge from the value
   * decided on. The arithmetic order is preserved so the result is bit-identical to the historical
   * inline form {@code depth * 0.35 + memory * 0.40 + activation * 0.25}.
   */
  static double computeMiningPotential(double depth, double memory, double activation) {
    return depth * 0.35 + memory * 0.40 + activation * 0.25;
  }

  /**
   * Authoritative ore-eligibility rule: eligible only when the substrate mining potential
   * strictly exceeds {@link #ORE_DEPOSIT_THRESHOLD}.
   *
   * <p>The previous implementation also allowed {@code CONTINUE_MINING} intent to bypass the
   * threshold ({@code intent == CONTINUE_MINING || miningPotential > threshold}).  That bypass
   * was removed because CONTINUE_MINING fires when A ≥ 0.010 and M ≥ 0.100 for 3 ticks, at
   * which point the actual mining potential is only ~0.0425 — below the 0.05 threshold.  The
   * OR condition let categorical intent override the substrate's quantitative readiness, which
   * undermines the causal chain from substrate state to actuator decision.
   *
   * <p>Single source of truth for the eligibility decision; callers must not re-derive it.
   */
  static boolean isOreEligible(double miningPotential, IntentType intent) {
    return miningPotential > ORE_DEPOSIT_THRESHOLD;
  }

  /**
   * Telemetry-only carrier for the gate decision, built by delegating to the authoritative
   * {@link #computeMiningPotential} and {@link #isOreEligible} so the reported decision inputs and
   * result match the live decision exactly. Constructed <b>only</b> when telemetry is enabled; the
   * reported per-term contributions are derived reporting values, not a second decision path.
   */
  static OreGateResult evaluateOreGate(double depth, double memory, double activation, IntentType intent) {
    double miningPotential = computeMiningPotential(depth, memory, activation);
    boolean continueMiningBypass = false; // bypass removed — intent no longer overrides threshold
    boolean substratePotentialPass = miningPotential > ORE_DEPOSIT_THRESHOLD;
    boolean eligible = isOreEligible(miningPotential, intent);
    return new OreGateResult(depth, memory, activation, miningPotential,
        depth * 0.35, memory * 0.40, activation * 0.25, ORE_DEPOSIT_THRESHOLD, intent,
        continueMiningBypass, substratePotentialPass, eligible);
  }

  /**
   * Testable instrumentation boundary: returns the telemetry gate carrier <b>only</b> when telemetry
   * is enabled, and {@code null} otherwise. Returning null proves the disabled path constructs no
   * {@link OreGateResult}. The eligibility decision itself is computed from primitives and never
   * depends on this carrier.
   */
  static OreGateResult telemetryGateOrNull(boolean telemetryOn, double depth, double memory,
                                           double activation, IntentType intent) {
    return telemetryOn ? evaluateOreGate(depth, memory, activation, intent) : null;
  }

  /**
   * Testable instrumentation boundary: returns the telemetry placement trace <b>only</b> when
   * telemetry is enabled, and {@code null} otherwise. Returning null proves the disabled path
   * constructs no {@link OrePlacementTrace}.
   */
  static OrePlacementTrace telemetryTraceOrNull(boolean telemetryOn) {
    return telemetryOn ? new OrePlacementTrace() : null;
  }

  /** Number of successfully placed coordinates recorded on a trace (0 when none). */
  private static int placedCount(OrePlacementTrace trace) {
    if (trace == null || trace.placedCoordinates == null) {
      return 0;
    }
    return trace.placedCoordinates.size();
  }

  /**
   * Builds the single observational record for one actuator evaluation. Values are read from the
   * decision-path carriers ({@link OreGateResult}, {@link OrePlacementTrace}, {@link SubstrateState})
   * rather than recalculated, and the five outcome stages are exposed as distinct fields so callers
   * never have to collapse them into one boolean.
   */
  static Map<String, Object> buildActuatorEvaluationRecord(
      long tick, String dimension, int chunkX, int chunkZ,
      SubstrateState substrate, OreGateResult gate, OrePlacementTrace trace) {
    long seq = EVALUATION_SEQ.incrementAndGet();
    String evaluationId = dimension + ":" + chunkX + "," + chunkZ + "@" + tick + "#" + seq;

    Map<String, Object> m = new LinkedHashMap<>();
    m.put("event", com.utdmod.replay.SemanticTelemetrySchema.EVENT_ACTUATOR_EVALUATION);
    m.put("schema_version", com.utdmod.replay.SemanticTelemetrySchema.VERSION);
    m.put("session_id", com.utdmod.replay.SemanticTelemetry.currentSessionId());
    m.put("actuator_id", "resource_regeneration");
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

    m.put("mining_potential", gate.miningPotential);
    Map<String, Object> contrib = new LinkedHashMap<>();
    contrib.put("depth", gate.contribDepth);
    contrib.put("memory", gate.contribMemory);
    contrib.put("activation", gate.contribActivation);
    m.put("mining_potential_contributions", contrib);
    m.put("eligibility_threshold", gate.threshold);
    m.put("intent", gate.intent != null ? gate.intent.name() : null);
    m.put("continue_mining_bypass", gate.continueMiningBypass);
    m.put("substrate_potential_pass", gate.substratePotentialPass);
    m.put("eligible", gate.eligible);
    m.put("outcome_stage", deriveOutcomeStage(gate, trace));

    boolean cooldownBlocked = trace != null && trace.cooldownBlocked;
    boolean placementAttempted = trace != null && trace.attempted;
    boolean candidateFound = trace != null && trace.candidateFound;

    // Successful-placement representation. blocks_placed is derived from the recorded coordinate
    // list so the count can never disagree with the number of recorded successful coordinates:
    // placed_coordinates holds every successfully placed block in placement order, anchor_position
    // is the first of them, and additional_placed_coordinates are the rest.
    List<String> placedCoordinates = trace != null && trace.placedCoordinates != null
        ? List.copyOf(trace.placedCoordinates) : List.of();
    int blocksPlaced = placedCoordinates.size();
    String anchorPosition = placedCoordinates.isEmpty() ? null : placedCoordinates.get(0);
    List<String> additionalCoordinates = placedCoordinates.size() > 1
        ? placedCoordinates.subList(1, placedCoordinates.size()) : List.of();
    boolean worldAccepted = blocksPlaced > 0;

    Map<String, Object> cd = new LinkedHashMap<>();
    cd.put("evaluated", gate.eligible);
    cd.put("blocked", cooldownBlocked);
    cd.put("remaining_ticks", trace != null ? trace.cooldownRemainingTicks : -1L);
    cd.put("proceeds_to_placement", placementAttempted);
    m.put("cooldown", cd);

    Map<String, Object> pl = new LinkedHashMap<>();
    pl.put("attempted", placementAttempted);
    pl.put("attempt_id", placementAttempted ? evaluationId : null);
    pl.put("target_block_type", trace != null ? trace.targetBlockType : null);
    // target_position preserves its historical meaning (anchor on success, else first candidate host).
    pl.put("target_position", anchorPosition != null ? anchorPosition
        : (trace != null ? trace.targetPosition : null));
    pl.put("anchor_position", anchorPosition);
    pl.put("placed_coordinates", placedCoordinates);
    pl.put("additional_placed_coordinates", additionalCoordinates);
    pl.put("target_valid", candidateFound);
    pl.put("world_accepted", worldAccepted);
    pl.put("result", trace != null && trace.result != null ? trace.result : "NOT_ATTEMPTED");
    pl.put("failure_reason", trace != null ? trace.failureReason
        : (gate.eligible ? null : "eligibility_denied"));
    pl.put("blocks_placed", blocksPlaced);
    pl.put("target_vein_size", trace != null ? trace.targetVeinSize : 0);
    pl.put("final_vein_size", blocksPlaced);
    m.put("placement", pl);
    return m;
  }

  /**
   * Distinguishes the five evaluation stages without collapsing them into a single boolean.
   * One of: ELIGIBILITY_DENIED, COOLDOWN_BLOCKED, NO_VALID_CANDIDATE, PLACEMENT_FAILED,
   * PLACEMENT_SUCCEEDED (and ELIGIBILITY_GRANTED only for a trace-less defensive path).
   */
  static String deriveOutcomeStage(OreGateResult gate, OrePlacementTrace trace) {
    if (!gate.eligible) {
      return "ELIGIBILITY_DENIED";
    }
    if (trace == null) {
      return "ELIGIBILITY_GRANTED";
    }
    if (trace.cooldownBlocked) {
      return "COOLDOWN_BLOCKED";
    }
    if (placedCount(trace) > 0) {
      return "PLACEMENT_SUCCEEDED";
    }
    if (trace.candidateFound) {
      return "PLACEMENT_FAILED";
    }
    return "NO_VALID_CANDIDATE";
  }

  @Override
  public com.utdmod.experiment.ActuatorOutcome actuate(ServerWorld world, ChunkInterpretation interpretation) {
    long t0 = ACTUATE_TIMING.start();
    try {
      return doActuate(world, interpretation);
    } finally {
      ACTUATE_TIMING.record(System.nanoTime() - t0);
      long seq = ACTUATE_SEQ.incrementAndGet();
      if (seq % 5000L == 0L) {
        // Periodic, bounded evidence line for live experiments (G-08).
        System.out.println("[UTD-PERF] resource_regeneration " + ACTUATE_TIMING.snapshot().toLine());
        System.out.println("[UTD-PERF] resource_regeneration.ore " + ORE_TIMING.snapshot().toLine());
        System.out.println("[UTD-PERF] resource_regeneration.crop " + CROP_TIMING.snapshot().toLine());
        System.out.println("[UTD-PERF] resource_regeneration.surface " + SURFACE_TIMING.snapshot().toLine());
      }
    }
  }

  private com.utdmod.experiment.ActuatorOutcome doActuate(ServerWorld world, ChunkInterpretation interpretation) {
    if (world == null || interpretation == null || interpretation.semantics == null
        || interpretation.substrate == null) {
      return com.utdmod.experiment.ActuatorOutcome.THRESHOLD_NOT_MET;
    }
    if (!com.utdmod.interpretation.SpatialBehaviorHelper.isChunkLoaded(world, interpretation.chunkPos)) {
      return com.utdmod.experiment.ActuatorOutcome.THRESHOLD_NOT_MET;
    }

    ChunkPos chunkPos = interpretation.chunkPos;
    SubstrateState substrate = interpretation.substrate;
    SubstrateSemantics semantics = interpretation.semantics;
    IntentType intent = interpretation.primaryIntent != null ? interpretation.primaryIntent.type : null;

    long now = world.getTime();
    if (lastOreCleanupTick < 0L || now - lastOreCleanupTick >= ORE_COOLDOWN_CLEANUP_TICKS) {
      lastOreCleanupTick = now;
      cleanupExpiredOreCooldowns(now);
    }

    double depth = substrate.getFieldDepth();
    double memory = substrate.getMemory();
    double activation = substrate.getActivation();
    double capacity = substrate.getCapacity();

    // The eligibility decision is computed from primitives only, via the single authoritative gate
    // (computeMiningPotential + isOreEligible). Telemetry carriers are acquired separately, and only
    // when telemetry is enabled, so the disabled path constructs no telemetry-only object.
    boolean telemetryOn = com.utdmod.replay.SemanticTelemetry.isEnabled();
    OreGateResult gate = telemetryGateOrNull(telemetryOn, depth, memory, activation, intent);
    double miningPotential;
    boolean eligible;
    if (gate != null) {
      miningPotential = gate.miningPotential;
      eligible = gate.eligible;
    } else {
      miningPotential = computeMiningPotential(depth, memory, activation);
      eligible = isOreEligible(miningPotential, intent);
    }
    OrePlacementTrace trace = telemetryTraceOrNull(telemetryOn);
    double successionPotential = semantics.recoveryState * 0.45 + capacity * 0.35 + semantics.prosperityPotential * 0.20;

    // CAUSAL INSTRUMENTATION: log interpretation values and threshold evaluation
    DiagnosticLogs.causalInfo("[CAUSAL-CHAIN] Actuator evaluation tick={} chunk={},{} depth={} memory={} activation={} miningPotential={} threshold={} intent={}",
        world.getTime(), chunkPos.x, chunkPos.z, depth, memory, activation, miningPotential, ORE_DEPOSIT_THRESHOLD, intent);

    boolean acted = false;
    boolean targetFound = false;
    if (eligible) {
      DiagnosticLogs.causalInfo("[CAUSAL-CHAIN] Ore crystallization gate MET tick={} chunk={},{} miningPotential={}",
          world.getTime(), chunkPos.x, chunkPos.z, miningPotential);
      var oreResult = regenerateOres(world, chunkPos, miningPotential, substrate, semantics, interpretation, trace);
      if (oreResult == RegenResult.CHANGED) {
        acted = true;
      }
      if (oreResult != RegenResult.NO_TARGET) {
        targetFound = true;
      }
    } else {
      if (trace != null) {
        trace.result = "NOT_ATTEMPTED";
        trace.failureReason = "eligibility_denied";
      }
      DiagnosticLogs.causalInfo("[CAUSAL-CHAIN] Ore crystallization gate NOT MET tick={} chunk={},{} reason=miningPotential={} < threshold={}",
          world.getTime(), chunkPos.x, chunkPos.z, miningPotential, ORE_DEPOSIT_THRESHOLD);
    }
    if (intent == IntentType.RECOVER || successionPotential > 0.42) {
      var cropResult = regenerateCrops(world, chunkPos, successionPotential, substrate);
      if (cropResult == RegenResult.CHANGED) {
        acted = true;
      }
      if (cropResult != RegenResult.NO_TARGET) {
        targetFound = true;
      }
      var surfaceResult = regenerateSurfaceRecovery(world, chunkPos, semantics);
      if (surfaceResult == RegenResult.CHANGED) {
        acted = true;
      }
      if (surfaceResult != RegenResult.NO_TARGET) {
        targetFound = true;
      }
    }
    if (telemetryOn) {
      // Observational only: emitted after the decision path; never feeds back into it.
      // The durable session is initialized FIRST so the first persisted event of the session is
      // stamped with its real session id rather than a null one. openSessionIfPersisting() is
      // idempotent, so this never re-initializes an already-open session.
      com.utdmod.replay.SemanticTelemetry.openSessionIfPersisting();
      com.utdmod.replay.SemanticTelemetry.recordActuatorEvaluation(
          buildActuatorEvaluationRecord(now, world.getRegistryKey().getValue().toString(),
              chunkPos.x, chunkPos.z, substrate, gate, trace));
    }
    if (acted) {
      return com.utdmod.experiment.ActuatorOutcome.SUCCESS;
    }
    return targetFound ? com.utdmod.experiment.ActuatorOutcome.NO_CHANGE
                       : com.utdmod.experiment.ActuatorOutcome.NO_TARGET;
  }

  private RegenResult regenerateOres(ServerWorld world, ChunkPos chunkPos, double potential,
                              SubstrateState substrate, SubstrateSemantics semantics,
                              ChunkInterpretation interpretation, OrePlacementTrace trace) {
    long t0 = ORE_TIMING.start();
    try {
      return regenerateOresImpl(world, chunkPos, potential, substrate, semantics, interpretation, trace);
    } finally {
      ORE_TIMING.record(System.nanoTime() - t0);
    }
  }

  private RegenResult regenerateOresImpl(ServerWorld world, ChunkPos chunkPos, double potential,
                              SubstrateState substrate, SubstrateSemantics semantics,
                              ChunkInterpretation interpretation, OrePlacementTrace trace) {
    long now = world.getTime();
    String key = cooldownKey(world, chunkPos);
    if (!canDepositOre(key, now)) {
      // Gate is met but this chunk deposited recently — rate-limited, not a missing target.
      if (trace != null) {
        trace.cooldownBlocked = true;
        trace.cooldownRemainingTicks = cooldownRemainingTicks(key, now);
        trace.attempted = false;
        trace.result = "BLOCKED_COOLDOWN";
        trace.failureReason = "cooldown_active";
      }
      DiagnosticLogs.causalInfo("[CAUSAL-CHAIN] Ore crystallization BLOCKED by cooldown tick={} chunk={},{}",
          now, chunkPos.x, chunkPos.z);
      return RegenResult.NO_CHANGE;
    }

    int baseX = chunkPos.getStartX();
    int baseZ = chunkPos.getStartZ();
    var dir = SpatialBehaviorHelper.resolveCorridorDirection(world,
        com.utdmod.interpretation.InterpretationService.get(world, chunkPos));
    int biasX = dir != null ? dir.stepX() * 7 : (int) Math.round(semantics.transportBiasX * 7.0);
    int biasZ = dir != null ? dir.stepZ() * 7 : (int) Math.round(semantics.transportBiasZ * 7.0);
    int y = computeOreTargetY(potential);

    // Modal bias if extractive intensity is high
    double extractiveBias = (interpretation.modalSemantics != null
        && interpretation.modalSemantics.extractiveIntensity > 0.3) ? 0.1 : 0.0;
    Block ore = selectOreType(potential + extractiveBias);
    int targetVein = oreVeinSize(potential);

    if (trace != null) {
      trace.attempted = true;
      trace.cooldownBlocked = false;
      trace.cooldownRemainingTicks = 0L;
      trace.targetVeinSize = targetVein;
      trace.targetBlockType = ore.getTranslationKey();
    }

    int placed = 0;
    BlockPos firstPlaced = null;
    // Search a bounded spread of the chunk for an eligible host. A single fixed coordinate
    // returned NO_TARGET whenever that one block was an existing ore, a cave, or non-stone,
    // so a reachable gate never produced a deposit.
    for (int[] off : ORE_SEARCH_OFFSETS) {
      int x = baseX + Math.floorMod(8 + biasX + off[0], 16);
      int z = baseZ + Math.floorMod(8 + biasZ + off[1], 16);
      if (!SpatialBehaviorHelper.isChunkLoaded(world, x, z)) {
        continue;
      }
      BlockPos pos = new BlockPos(x, y, z);
      Block existing = world.getBlockState(pos).getBlock();
      if (existing != Blocks.STONE && existing != Blocks.DEEPSLATE) {
        continue;
      }
      if (trace != null && !trace.candidateFound) {
        trace.candidateFound = true;
        trace.targetPosition = pos.getX() + "," + pos.getY() + "," + pos.getZ();
      }
      BlockState oldState = world.getBlockState(pos);
      BlockState oreState = ore.getDefaultState();
      world.setBlockState(pos, oreState);
      WorldMutationAudit.mutation(world, "research", getClass().getName(), "ResourceRegenerationActuator.placeOre", pos,
          "ORE_PLACEMENT", oldState, oreState);
      if (!world.getBlockState(pos).equals(oldState)) {
        placed++;
        if (firstPlaced == null) {
          firstPlaced = pos;
        }
        if (trace != null) {
          // Record every successfully placed coordinate, in placement order. Allocated lazily so a
          // telemetry-enabled evaluation that places nothing carries no coordinate list.
          if (trace.placedCoordinates == null) {
            trace.placedCoordinates = new ArrayList<>();
          }
          trace.placedCoordinates.add(pos.getX() + "," + pos.getY() + "," + pos.getZ());
        }
        if (placed >= targetVein) {
          break;
        }
      }
    }

    if (placed > 0) {
      if (trace != null) {
        trace.result = "SUCCESS";
        trace.failureReason = null;
        // Historical target_position meaning: the successfully placed anchor coordinate.
        trace.targetPosition = firstPlaced.getX() + "," + firstPlaced.getY() + "," + firstPlaced.getZ();
      }
      recordOreDeposit(key, now);
      // CAUSAL INSTRUMENTATION: log successful world mutation with coordinate persistence
      String depositMessage = String.format(
          "[UTD ORE DEPOSIT] tick=%d chunk=%d,%d pos=%s ore=%s veinSize=%d potential=%.4f",
          now, chunkPos.x, chunkPos.z, firstPlaced, ore.getTranslationKey(), placed, potential);
      UTDMod.LOGGER.info(depositMessage);
      DiagnosticLogs.causalInfo("[CAUSAL-CHAIN] Ore crystallization SUCCESS tick={} chunk={},{} pos={} ore={} veinSize={}",
          now, chunkPos.x, chunkPos.z, firstPlaced, ore.getTranslationKey(), placed);
      ExperimentLogger.logActuatorDecision(world.getTime(), world, chunkPos, getId(), substrate,
          "ORE_CRYSTALLIZATION", "mining memory + depth along transport bias",
          "setBlockState(" + ore.getTranslationKey() + ")", ore.getTranslationKey(), firstPlaced, 0L,
          ActuatorOutcome.SUCCESS);
      notifyNearbyPlayers(world, chunkPos, ore, placed, y, firstPlaced);
      spawnVisualMarker(world, firstPlaced);
      return RegenResult.CHANGED;
    }
    if (trace != null) {
      trace.result = trace.candidateFound ? "PLACEMENT_NOT_ACCEPTED" : "NO_TARGET";
      trace.failureReason = trace.candidateFound ? "placement_not_accepted" : "no_valid_candidate_position";
    }
    // CAUSAL INSTRUMENTATION: log target search failure
    DiagnosticLogs.causalInfo("[CAUSAL-CHAIN] Ore crystallization NO_TARGET tick={} chunk={},{} (no STONE/DEEPSLATE host found in search offsets)",
        now, chunkPos.x, chunkPos.z);
    return RegenResult.NO_TARGET;
  }

  /** Minimal player-facing feedback so the deposit is observable without opening telemetry. */
  private void notifyNearbyPlayers(ServerWorld world, ChunkPos chunkPos, Block ore, int count, int y, BlockPos firstPos) {
    Text message = Text.literal("§6✦ Substrate crystallizes: §f" + ore.getName().getString()
        + (count > 1 ? " vein (" + count + ")" : "")
        + " §7at y=" + y
        + " (" + firstPos.getX() + "," + firstPos.getY() + "," + firstPos.getZ() + ")");
    long now = world.getTime();
    // 80 ticks = 4 seconds; ActionBarQueue re-sends every 10 ticks so it never fades.
    for (ServerPlayerEntity player : world.getPlayers()) {
      if (player.getChunkPos().equals(chunkPos)) {
        com.utdmod.core.ActionBarQueue.post(player, message, now, 80);
      }
    }
  }

  /** Visual marker for newly crystallized ore to distinguish from vanilla ore. */
  private void spawnVisualMarker(ServerWorld world, BlockPos pos) {
    world.spawnParticles(
        ParticleTypes.FLAME,
        pos.getX() + 0.5,
        pos.getY() + 0.5,
        pos.getZ() + 0.5,
        100,
        0.8,
        0.8,
        0.8,
        0.05
    );
  }

  /**
   * Ore-type ladder: substrate potential drives a progression from common to rare ore.
   * Thresholds are calibrated so that only a well-matured substrate (high D + M) reaches
   * diamond; fresh/thin substrate produces iron, lapis, or gold first.
   *
   * <pre>
   *   potential >= 0.35  →  diamond_ore
   *   potential >= 0.25  →  emerald_ore
   *   potential >= 0.18  →  gold_ore
   *   potential >= 0.11  →  lapis_ore
   *   otherwise          →  iron_ore
   * </pre>
   */
  private static Block selectOreType(double potential) {
    if (potential >= 0.35) return Blocks.DIAMOND_ORE;
    if (potential >= 0.25) return Blocks.EMERALD_ORE;
    if (potential >= 0.18) return Blocks.GOLD_ORE;
    if (potential >= 0.11) return Blocks.LAPIS_ORE;
    return Blocks.IRON_ORE;
  }

  private RegenResult regenerateCrops(ServerWorld world, ChunkPos chunkPos, double potential, SubstrateState substrate) {
    long t0 = CROP_TIMING.start();
    try {
      return regenerateCropsImpl(world, chunkPos, potential, substrate);
    } finally {
      CROP_TIMING.record(System.nanoTime() - t0);
    }
  }

  private RegenResult regenerateCropsImpl(ServerWorld world, ChunkPos chunkPos, double potential, SubstrateState substrate) {
    int baseX = chunkPos.getStartX();
    int baseZ = chunkPos.getStartZ();
    int growthSteps = Math.min(5, Math.max(1, (int) Math.floor(potential * 10)));
    boolean changed = false;
    boolean cropFound = false;
    for (int dx = 0; dx < 4; dx++) {
      for (int dz = 0; dz < 4; dz++) {
        int x = baseX + dx;
        int z = baseZ + dz;
        // Heightmap-bounded scan: the previous implementation walked every column from the world
        // ceiling (~Y=320) down to Y=48 for each of 16 columns. That is ~4,300 block-state reads
        // per eligible evaluation and was the single largest actuator cost in Phase 8. Crops can
        // only occupy the near-surface layers, so start at the surface height instead.
        int topY = world.getTopPosition(
            net.minecraft.world.Heightmap.Type.WORLD_SURFACE, new BlockPos(x, 0, z)).getY();
        for (int y = topY; y > 48; y--) {
          BlockPos below = new BlockPos(x, y, z);
          Block block = world.getBlockState(below).getBlock();
          if (block == Blocks.WHEAT || block == Blocks.CARROTS || block == Blocks.POTATOES) {
            cropFound = true;
            BlockState state = world.getBlockState(below);
            Property<Integer> ageProperty = findAgeProperty(state);
            if (ageProperty == null || !state.contains(ageProperty)) {
              break;
            }
            for (int step = 0; step < growthSteps; step++) {
              int age = state.get(ageProperty);
              if (age < 7) {
                BlockState oldState = state;
                state = state.with(ageProperty, Math.min(7, age + 1));
                world.setBlockState(below, state);
                WorldMutationAudit.mutation(world, "research", getClass().getName(),
                    "ResourceRegenerationActuator.regenerateCrops", below, "CROP_GROWTH", oldState, state);
                if (!state.equals(oldState)) {
                  changed = true;
                }
              }
            }
            break;
          }
        }
      }
    }
    if (changed) return RegenResult.CHANGED;
    return cropFound ? RegenResult.NO_CHANGE : RegenResult.NO_TARGET;
  }

  private RegenResult regenerateSurfaceRecovery(ServerWorld world, ChunkPos chunkPos, SubstrateSemantics semantics) {
    long t0 = SURFACE_TIMING.start();
    try {
      return regenerateSurfaceRecoveryImpl(world, chunkPos, semantics);
    } finally {
      SURFACE_TIMING.record(System.nanoTime() - t0);
    }
  }

  /**
   * Testable seam for the surface-recovery column scan. Production wraps the live
   * {@link ServerWorld}; tests wrap an in-memory target. Mutation itself is only reachable
   * through {@link TerrainMutationSafety#restoreGroundToGrass}, so the actuator cannot bypass
   * the central D1 durable-wear arbitration.
   */
  interface SurfaceRecoveryAccess {
    boolean isCoarseDirt(BlockPos pos);

    boolean restoreGroundToGrass(BlockPos pos);
  }

  private static final class ServerWorldSurfaceRecoveryAccess implements SurfaceRecoveryAccess {
    private final ServerWorld world;

    ServerWorldSurfaceRecoveryAccess(ServerWorld world) {
      this.world = world;
    }

    @Override
    public boolean isCoarseDirt(BlockPos pos) {
      return world.getBlockState(pos).getBlock() == Blocks.COARSE_DIRT;
    }

    @Override
    public boolean restoreGroundToGrass(BlockPos pos) {
      return TerrainMutationSafety.restoreGroundToGrass(world, pos);
    }
  }

  private RegenResult regenerateSurfaceRecoveryImpl(ServerWorld world, ChunkPos chunkPos, SubstrateSemantics semantics) {
    return regenerateSurfaceRecoveryImpl(
        new ServerWorldSurfaceRecoveryAccess(world), chunkPos, semantics.recoveryState);
  }

  static RegenResult regenerateSurfaceRecoveryImpl(SurfaceRecoveryAccess world, ChunkPos chunkPos,
                                                   double recoveryState) {
    if (recoveryState < 0.5) {
      return RegenResult.NO_TARGET;
    }
    int x = chunkPos.getStartX() + 4;
    int z = chunkPos.getStartZ() + 4;
    for (int y = 60; y < 100; y++) {
      BlockPos pos = new BlockPos(x, y, z);
      if (world.isCoarseDirt(pos)) {
        boolean accepted = world.restoreGroundToGrass(pos);
        return accepted ? RegenResult.CHANGED : RegenResult.NO_CHANGE;
      }
    }
    return RegenResult.NO_TARGET;
  }

  @SuppressWarnings("unchecked")
  private Property<Integer> findAgeProperty(BlockState state) {
    for (Property<?> property : state.getProperties()) {
      if ("age".equals(property.getName())) {
        return (Property<Integer>) property;
      }
    }
    return null;
  }

  @Override
  public String getId() {
    return "resource_regeneration";
  }
}

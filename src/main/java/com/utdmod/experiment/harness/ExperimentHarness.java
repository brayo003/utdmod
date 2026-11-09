package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Deterministic lifecycle state machine for a single controlled gameplay experiment.
 *
 * <p>Phases: INITIALIZING → BASELINE → INTERVENTION → OBSERVATION → RECOVERY → COMPLETED, with
 * FAILED and CANCELLED reachable from any non-terminal phase.
 *
 * <p>The harness only observes. It never writes to the substrate, never changes coefficients and
 * never treats a requested intervention as completed — completed actions come exclusively from the
 * {@link HarnessInterventionRunner}.
 *
 * <p>Observations are sampled on the substrate integration cadence, not every server tick, so the
 * recorded {@code integrationStep} is meaningful and matches real field updates.
 */
public final class ExperimentHarness {

  private static final Logger LOGGER = LoggerFactory.getLogger("UTDMod-harness");

  private final HarnessMetadata metadata;
  private final HarnessProtocol protocol;
  private final HarnessObservationSource source;
  private final HarnessInterventionRunner runner;
  private final HarnessRecord record;

  /** chunk → role, first-wins in priority order target > observation > control. */
  private final Map<ChunkPos, String> chunkRoles = new LinkedHashMap<>();

  private HarnessLifecycleState state = HarnessLifecycleState.INITIALIZING;
  private long phaseStartTick = -1L;
  private boolean cancelRequested;
  private boolean interventionStarted;
  private long interventionStartTick = -1L;
  private final Map<String, Integer> phaseValidCounts = new LinkedHashMap<>();
  private final Map<String, Integer> phaseTotalCounts = new LinkedHashMap<>();

  public ExperimentHarness(
      HarnessMetadata metadata,
      HarnessProtocol protocol,
      HarnessObservationSource source,
      HarnessInterventionRunner runner) {
    this.metadata = metadata;
    this.protocol = protocol;
    this.source = source;
    this.runner = runner == null ? NoOpHarnessInterventionRunner.INSTANCE : runner;
    this.record = new HarnessRecord(metadata, protocol);
    buildRoleMap();
    record.addTransition("NONE", HarnessLifecycleState.INITIALIZING.name(),
        metadata.startTick, "experiment created");
  }

  private void buildRoleMap() {
    for (ChunkPos p : metadata.targetChunks) {
      chunkRoles.putIfAbsent(p, "target");
    }
    for (ChunkPos p : metadata.observationChunks) {
      chunkRoles.putIfAbsent(p, "observation");
    }
    for (ChunkPos p : metadata.controlChunks) {
      chunkRoles.putIfAbsent(p, "control");
    }
  }

  public String id() {
    return metadata.experimentId;
  }

  public HarnessLifecycleState state() {
    return state;
  }

  public HarnessRecord record() {
    return record;
  }

  public HarnessMetadata metadata() {
    return metadata;
  }

  public HarnessProtocol protocol() {
    return protocol;
  }

  public boolean isTerminal() {
    return state.isTerminal();
  }

  /** Requests cancellation; takes effect on the next {@link #tick(long)}. */
  public void requestCancel() {
    this.cancelRequested = true;
  }

  /** Advances the state machine by one server tick. No-op once terminal. */
  public void tick(long tick) {
    int guard = 0;
    while (!state.isTerminal() && guard++ < 12) {
      if (cancelRequested) {
        if (state == HarnessLifecycleState.INTERVENTION) {
          runner.cancel(tick);
        }
        transitionTo(HarnessLifecycleState.CANCELLED, tick, "cancelled by operator");
        break;
      }
      if (!processCurrentPhase(tick)) {
        break;
      }
    }
  }

  private boolean processCurrentPhase(long tick) {
    return switch (state) {
      case INITIALIZING -> processInitializing(tick);
      case BASELINE -> processBaseline(tick);
      case INTERVENTION -> processIntervention(tick);
      case OBSERVATION -> processObservation(tick);
      case RECOVERY -> processRecovery(tick);
      default -> false;
    };
  }

  private boolean processInitializing(long tick) {
    if (!source.isReady()) {
      transitionTo(HarnessLifecycleState.FAILED, tick,
          "observation source unavailable: " + source.describe());
      return true;
    }
    transitionTo(HarnessLifecycleState.BASELINE, tick, "initialized");
    return true;
  }

  private boolean processBaseline(long tick) {
    capturePhase("BASELINE", tick);
    if (tick - phaseStartTick >= protocol.baselineTicks()) {
      if (validCount("BASELINE") == 0) {
        transitionTo(HarnessLifecycleState.FAILED, tick, "no valid baseline telemetry");
        return true;
      }
      transitionTo(HarnessLifecycleState.INTERVENTION, tick, "baseline complete");
      return true;
    }
    return false;
  }

  private boolean processIntervention(long tick) {
    if (!interventionStarted) {
      runner.start(protocol.spec(), tick);
      interventionStarted = true;
      interventionStartTick = tick;
    }
    capturePhase("INTERVENTION", tick);

    HarnessInterventionOutcome outcome = runner.poll(tick);
    if (outcome == null) {
      if (tick - interventionStartTick >= protocol.interventionTicks()) {
        String reason = "intervention exceeded " + protocol.interventionTicks()
            + " ticks without completion";
        // Ask the runner to terminalize so any independently observed evidence (the server-side
        // block ledger) is preserved. The timeout is recorded as the failure reason regardless of
        // how much physical activity the ledger proves: result status and observed activity are
        // separate facts, and a timeout must never be laundered into a fabricated zero count.
        HarnessInterventionOutcome timedOut = runner.abort(tick, reason);
        record.outcome = timedOut != null ? timedOut
            : new HarnessInterventionOutcome(
                HarnessInterventionOutcome.Status.FAILED, true, false, 0, 0, 0,
                interventionStartTick, tick, reason, List.of());
        LOGGER.warn(
            "harness intervention timeout exp={} intervention={} tick={} reason={} "
                + "observed_removals={} counts_available={}",
            metadata.experimentId, record.outcome.interventionId, tick, reason,
            record.outcome.blocksMined, record.outcome.countsAvailable);
        transitionTo(HarnessLifecycleState.FAILED, tick, "intervention timed out");
        return true;
      }
      return false;
    }

    record.outcome = outcome;
    switch (outcome.status) {
      case FAILED -> {
        transitionTo(HarnessLifecycleState.FAILED, tick,
            "intervention failed: " + safe(outcome.failureReason));
        return true;
      }
      case CANCELLED -> {
        transitionTo(HarnessLifecycleState.CANCELLED, tick, "intervention cancelled");
        return true;
      }
      default -> {
        // COMPLETED or NOT_EXECUTED: proceed to post-intervention observation. A NOT_EXECUTED
        // outcome (no operator) degrades gracefully — the record flags it rather than fabricating.
        transitionTo(HarnessLifecycleState.OBSERVATION, tick,
            "intervention " + outcome.status.name().toLowerCase());
        return true;
      }
    }
  }

  private boolean processObservation(long tick) {
    capturePhase("OBSERVATION", tick);
    if (tick - phaseStartTick >= protocol.observationTicks()) {
      transitionTo(HarnessLifecycleState.RECOVERY, tick, "observation complete");
      return true;
    }
    return false;
  }

  private boolean processRecovery(long tick) {
    capturePhase("RECOVERY", tick);
    if (tick - phaseStartTick >= protocol.recoveryTicks()) {
      transitionTo(HarnessLifecycleState.COMPLETED, tick, "recovery complete");
      return true;
    }
    return false;
  }

  private void capturePhase(String phase, long tick) {
    if ((tick - phaseStartTick) % HarnessProtocol.INTEGRATION_CADENCE_TICKS != 0) {
      return;
    }
    for (Map.Entry<ChunkPos, String> e : chunkRoles.entrySet()) {
      ChunkPos chunk = e.getKey();
      String role = e.getValue();
      HarnessObservation obs = source.observe(chunk, role, phase, tick);
      if (obs == null) {
        obs = HarnessObservation.missing(tick, chunk, role, phase,
            "observation source returned null");
      }
      record.addObservation(obs);
      phaseTotalCounts.merge(phase, 1, Integer::sum);
      if (obs.valid) {
        phaseValidCounts.merge(phase, 1, Integer::sum);
        if ("BASELINE".equals(phase)) {
          captureInitialState(obs);
        }
      }
    }
  }

  private void captureInitialState(HarnessObservation obs) {
    String key = HarnessControls.key(obs.chunk);
    if (metadata.initialSubstrateState.containsKey(key)) {
      return;
    }
    Map<String, Double> s = new LinkedHashMap<>();
    s.put("activation", obs.activation);
    s.put("memory", obs.memory);
    s.put("depth", obs.depth);
    s.put("baseline", obs.regionalBaseline);
    s.put("structural_resistance", obs.structuralResistance);
    metadata.initialSubstrateState.put(key, s);
  }

  private int validCount(String phase) {
    return phaseValidCounts.getOrDefault(phase, 0);
  }

  private void transitionTo(HarnessLifecycleState next, long tick, String reason) {
    HarnessLifecycleState prev = state;
    state = next;
    phaseStartTick = tick;
    record.addTransition(prev.name(), next.name(), tick, reason);
    record.finalState = next;

    if (next == HarnessLifecycleState.COMPLETED
        || next == HarnessLifecycleState.FAILED
        || next == HarnessLifecycleState.CANCELLED) {
      metadata.endTick = tick;
      metadata.completionReason = reason;
      finalizeMissingDataWarnings();
    }
  }

  private void finalizeMissingDataWarnings() {
    for (Map.Entry<String, Integer> e : phaseTotalCounts.entrySet()) {
      if (validCount(e.getKey()) == 0) {
        record.missingDataWarnings.add(
            e.getKey() + ": no valid telemetry captured (" + e.getValue() + " attempts)");
      }
    }
    HarnessControls.Validation v = HarnessControls.validate(
        metadata.targetChunks, metadata.observationChunks, metadata.controlChunks);
    for (String w : v.warnings()) {
      record.missingDataWarnings.add("control-isolation: " + w);
    }
  }

  private static String safe(String s) {
    return s == null ? "unknown" : s;
  }

  /** @return the roles assigned to each observed chunk (for diagnostics/tests). */
  public Map<ChunkPos, String> chunkRoles() {
    return new LinkedHashMap<>(chunkRoles);
  }

  /** @return distinct chunk count that will be observed. */
  public int observedChunkCount() {
    Set<ChunkPos> s = new LinkedHashSet<>(chunkRoles.keySet());
    return s.size();
  }

  public List<String> phaseNames() {
    return new ArrayList<>(phaseTotalCounts.keySet());
  }
}

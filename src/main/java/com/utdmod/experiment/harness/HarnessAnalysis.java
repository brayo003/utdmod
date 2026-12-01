package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Read-only analysis of a completed {@link HarnessRecord}.
 *
 * <p>Produces the Phase 5 metrics: initial/final state, peaks, time to peak, integrated response,
 * recovery trajectory, spatial response by distance from the intervention, intervention-vs-control
 * differences, actual intervention completion, missing/invalid observations and reproducibility
 * across repetitions.
 *
 * <p>All outputs are descriptive. Peak/integral differences between an intervention region and a
 * control region are reported as <em>observed differences</em>, not causal proof.
 */
public final class HarnessAnalysis {

  private HarnessAnalysis() {}

  /**
   * @param record the record to analyse
   * @param priorRuns previously completed runs (may include {@code record}'s own protocol); used
   *     only for reproducibility grouping. Pass an empty list for a standalone analysis.
   */
  public static Map<String, Object> analyze(HarnessRecord record, List<HarnessRecord> priorRuns) {
    Map<String, Object> out = new LinkedHashMap<>();
    out.put("experiment_id", record.experimentId());
    out.put("protocol_id", record.protocolId());
    out.put("final_state", record.finalState.name());
    out.put("completion_reason", record.metadata.completionReason);
    out.put("intervention_completion", interventionCompletion(record));
    out.put("missing_observations", missingObservations(record));
    // A5: explicit coverage classification before any comparison is reported.
    // A missing control or baseline must not silently produce a zero-valued comparison.
    ExperimentClassification classification = classify(record);
    out.put("experiment_classification", classification.label);
    out.put("classification_reasons", classification.reasons);
    out.put("intervention_vs_control", interventionVsControl(record, classification));
    out.put("spatial_response", spatialResponse(record));
    out.put("recovery", recovery(record));
    out.put("note", "Observed differences are descriptive only; they are not causal proof.");
    List<HarnessRecord> group = new ArrayList<>(priorRuns);
    group.add(record);
    out.put("reproducibility", reproducibility(group));
    return out;
  }

  // -----------------------------------------------------------------------
  // A5 — Experiment classification
  // -----------------------------------------------------------------------

  /**
   * Experiment classification labels. These distinguish the five outcomes that were previously
   * collapsed into a single boolean or left implicit.
   */
  public enum ClassificationLabel {
    /** Target and control both have valid baseline and intervention observations. */
    VALID_CONTROLLED,
    /** Intervention completed and target observed, but no valid control observations exist. */
    INCOMPLETE_MISSING_CONTROL,
    /** No valid baseline observations for the target chunk. */
    INCOMPLETE_MISSING_BASELINE,
    /** No valid target chunk observations at all. */
    INCOMPLETE_MISSING_TARGET,
    /**
     * Observations exist but are insufficient to draw a comparison (e.g. single phase only,
     * or chunk identity / timestamp inconsistency).
     */
    INCONCLUSIVE,
    /** The intervention itself did not complete (NOT_EXECUTED, FAILED, CANCELLED). */
    FAILED_INTERVENTION,
  }

  /** Immutable classification result with label and human-readable reasons. */
  public static final class ExperimentClassification {
    public final ClassificationLabel label;
    public final List<String> reasons;

    ExperimentClassification(ClassificationLabel label, List<String> reasons) {
      this.label = label;
      this.reasons = List.copyOf(reasons);
    }
  }

  /**
   * Classifies the experiment based on actual observation coverage.
   *
   * <p>A5-remediation: previously a missing control or baseline silently produced null values in
   * the comparison output with no gate preventing callers from treating those nulls as measured
   * zeros.  This method makes the coverage state explicit so downstream consumers can distinguish:
   * <ul>
   *   <li>Completed intervention.
   *   <li>Valid observation.
   *   <li>Valid controlled experiment (requires target + control baseline + intervention coverage).
   *   <li>Inconclusive experiment.
   *   <li>Failed intervention.
   * </ul>
   */
  public static ExperimentClassification classify(HarnessRecord record) {
    List<String> reasons = new ArrayList<>();

    // 1. Intervention outcome
    HarnessInterventionOutcome o = record.outcome;
    if (o != null && (o.status == HarnessInterventionOutcome.Status.NOT_EXECUTED
        || o.status == HarnessInterventionOutcome.Status.FAILED
        || o.status == HarnessInterventionOutcome.Status.CANCELLED)) {
      reasons.add("intervention status=" + o.status.name());
      return new ExperimentClassification(ClassificationLabel.FAILED_INTERVENTION, reasons);
    }

    // 2. Target chunk baseline coverage
    boolean hasTargetBaseline = hasValidObservations(record, "target", "BASELINE");
    if (!hasTargetBaseline) {
      reasons.add("no valid BASELINE observations for target chunk");
      // Check if there are any target observations at all
      boolean hasAnyTarget = hasValidObservations(record, "target", null);
      if (!hasAnyTarget) {
        return new ExperimentClassification(ClassificationLabel.INCOMPLETE_MISSING_TARGET, reasons);
      }
      return new ExperimentClassification(ClassificationLabel.INCOMPLETE_MISSING_BASELINE, reasons);
    }

    // 3. Target chunk intervention/observation coverage
    boolean hasTargetIntervention = hasValidObservations(record, "target", "INTERVENTION")
        || hasValidObservations(record, "target", "OBSERVATION");
    if (!hasTargetIntervention) {
      reasons.add("no valid INTERVENTION or OBSERVATION phase observations for target chunk");
      return new ExperimentClassification(ClassificationLabel.INCONCLUSIVE, reasons);
    }

    // 4. Control chunk coverage
    boolean hasControlChunks = !record.metadata.controlChunks.isEmpty();
    boolean hasControlBaseline = hasValidObservations(record, "control", "BASELINE");
    boolean hasControlIntervention = hasValidObservations(record, "control", "INTERVENTION")
        || hasValidObservations(record, "control", "OBSERVATION");

    if (!hasControlChunks) {
      reasons.add("no control chunks configured — experiment has no comparison design");
      return new ExperimentClassification(ClassificationLabel.INCOMPLETE_MISSING_CONTROL, reasons);
    }
    if (!hasControlBaseline) {
      reasons.add("no valid BASELINE observations for control chunk");
      return new ExperimentClassification(ClassificationLabel.INCOMPLETE_MISSING_CONTROL, reasons);
    }
    if (!hasControlIntervention) {
      reasons.add("no valid INTERVENTION/OBSERVATION observations for control chunk");
      return new ExperimentClassification(ClassificationLabel.INCOMPLETE_MISSING_CONTROL, reasons);
    }

    // 5. All coverage gates passed
    reasons.add("target and control have valid baseline and intervention observations");
    return new ExperimentClassification(ClassificationLabel.VALID_CONTROLLED, reasons);
  }

  /** Returns true if the record has at least one valid observation for the given role and phase.
   *  Pass {@code null} for phase to check any phase. */
  private static boolean hasValidObservations(HarnessRecord record, String role, String phase) {
    for (HarnessObservation obs : record.observations) {
      if (!obs.valid) continue;
      if (!obs.role.equals(role)) continue;
      if (phase != null && !obs.phase.equals(phase)) continue;
      return true;
    }
    return false;
  }

  private static Map<String, Object> interventionCompletion(HarnessRecord record) {
    Map<String, Object> m = new LinkedHashMap<>();
    HarnessInterventionOutcome o = record.outcome;
    if (o == null) {
      m.put("requested", true);
      m.put("executed", false);
      m.put("status", "UNKNOWN");
      m.put("blocks_mined", 0);
      m.put("blocks_placed", 0);
      m.put("chunks_traversed", 0);
      return m;
    }
    m.put("requested", true);
    m.put("executed", o.executed);
    m.put("status", o.status.name());
    m.put("counts_available", o.countsAvailable);
    m.put("blocks_mined", o.blocksMined);
    m.put("blocks_placed", o.blocksPlaced);
    m.put("chunks_traversed", o.chunksTraversed);
    if (o.interventionId != null) {
      m.put("intervention_id", o.interventionId);
    }
    if (o.failureReason != null) {
      m.put("failure_reason", o.failureReason);
    }
    // Preserve the independently observed evidence (e.g. measured removals) in the analysis and
    // report, so a timeout/failure is never reported simply as a bare zero.
    if (!o.verification.isEmpty()) {
      m.put("verification", new LinkedHashMap<>(o.verification));
    }
    return m;
  }

  private static Map<String, Object> missingObservations(HarnessRecord record) {
    Map<String, Object> m = new LinkedHashMap<>();
    Map<String, Integer> valid = new LinkedHashMap<>();
    Map<String, Integer> invalid = new LinkedHashMap<>();
    Map<String, Integer> reasons = new LinkedHashMap<>();
    for (HarnessObservation o : record.observations) {
      if (o.valid) {
        valid.merge(o.phase, 1, Integer::sum);
      } else {
        invalid.merge(o.phase, 1, Integer::sum);
        String r = o.invalidReason == null ? "unspecified" : o.invalidReason;
        reasons.merge(r, 1, Integer::sum);
      }
    }
    m.put("valid_by_phase", valid);
    m.put("invalid_by_phase", invalid);
    m.put("invalid_reasons", reasons);
    m.put("warnings", new ArrayList<>(record.missingDataWarnings));
    m.put("has_missing_data", !invalid.isEmpty() || !record.missingDataWarnings.isEmpty());
    return m;
  }

  private static Map<String, Object> interventionVsControl(HarnessRecord record,
                                                            ExperimentClassification classification) {
    Map<String, Object> m = new LinkedHashMap<>();
    // A5: only produce a comparison when coverage is sufficient.
    // A missing control or baseline must not produce a zero-valued comparison.
    if (classification.label != ClassificationLabel.VALID_CONTROLLED) {
      m.put("comparison_valid", false);
      m.put("comparison_suppressed_reason",
          "experiment_classification=" + classification.label.name()
              + ": " + String.join("; ", classification.reasons));
      m.put("target_mean_peak_activation", null);
      m.put("control_mean_peak_activation", null);
      m.put("target_mean_delta_activation", null);
      m.put("control_mean_delta_activation", null);
      m.put("observed_delta_difference", null);
      return m;
    }
    m.put("comparison_valid", true);
    Double targetPeak = meanPeakActivation(record, "target");
    Double controlPeak = meanPeakActivation(record, "control");
    Double targetDelta = meanDeltaActivation(record, "target");
    Double controlDelta = meanDeltaActivation(record, "control");
    m.put("target_mean_peak_activation", targetPeak);
    m.put("control_mean_peak_activation", controlPeak);
    m.put("target_mean_delta_activation", targetDelta);
    m.put("control_mean_delta_activation", controlDelta);
    if (targetDelta != null && controlDelta != null) {
      m.put("observed_delta_difference", targetDelta - controlDelta);
    } else {
      m.put("observed_delta_difference", null);
    }
    return m;
  }

  private static Map<String, Object> spatialResponse(HarnessRecord record) {
    Map<String, Object> m = new LinkedHashMap<>();
    List<Map<String, Object>> rows = new ArrayList<>();
    for (Map.Entry<String, List<HarnessObservation>> e : byChunk(record).entrySet()) {
      List<HarnessObservation> obs = e.getValue();
      List<HarnessObservation> valid = validOnly(obs);
      if (valid.isEmpty()) {
        continue;
      }
      ChunkPos chunk = valid.get(0).chunk;
      Map<String, Object> row = new LinkedHashMap<>();
      row.put("chunk_x", chunk.x);
      row.put("chunk_z", chunk.z);
      row.put("role", valid.get(0).role);
      row.put("distance_from_target_chunks", distanceFromTargets(record, chunk));
      Double base = meanActivation(valid, "BASELINE");
      Double peak = peakActivation(valid);
      row.put("baseline_activation", base);
      row.put("peak_activation", peak);
      row.put("delta_activation", (base != null && peak != null) ? peak - base : null);
      rows.add(row);
    }
    rows.sort((a, b) -> {
      double da = ((Number) a.get("distance_from_target_chunks")).doubleValue();
      double db = ((Number) b.get("distance_from_target_chunks")).doubleValue();
      return Double.compare(da, db);
    });
    m.put("by_chunk", rows);
    return m;
  }

  private static Map<String, Object> recovery(HarnessRecord record) {
    Map<String, Object> m = new LinkedHashMap<>();
    List<Double> peak = new ArrayList<>();
    List<Double> finalVal = new ArrayList<>();
    Long peakTick = null;
    Long recoveryStart = transitionTick(record, "RECOVERY");
    for (Map.Entry<String, List<HarnessObservation>> e : byChunk(record).entrySet()) {
      List<HarnessObservation> valid = validOnly(e.getValue());
      if (valid.isEmpty()) {
        continue;
      }
      HarnessObservation p = maxActivation(valid);
      HarnessObservation last = valid.get(valid.size() - 1);
      if (p != null) {
        peak.add(p.activation);
        if (peakTick == null || p.tick > peakTick) {
          peakTick = p.tick;
        }
      }
      finalVal.add(last.activation);
    }
    m.put("mean_peak_activation", mean(peak));
    m.put("mean_final_activation", mean(finalVal));
    m.put("peak_tick", peakTick);
    m.put("recovery_start_tick", recoveryStart);
    Long reference = transitionTick(record, "INTERVENTION");
    if (reference == null) {
      reference = record.metadata.startTick;
    }
    m.put("time_to_peak_ticks", peakTick == null ? null : (peakTick - reference));
    Double mp = mean(peak);
    Double mf = mean(finalVal);
    if (mp != null && mp != 0.0 && mf != null) {
      m.put("residual_fraction_of_peak", mf / mp);
    } else {
      m.put("residual_fraction_of_peak", null);
    }
    return m;
  }

  private static Map<String, Object> reproducibility(List<HarnessRecord> runs) {
    Map<String, List<HarnessRecord>> groups = new LinkedHashMap<>();
    for (HarnessRecord r : runs) {
      groups.computeIfAbsent(r.protocolId(), k -> new ArrayList<>()).add(r);
    }
    Map<String, Object> out = new LinkedHashMap<>();
    for (Map.Entry<String, List<HarnessRecord>> e : groups.entrySet()) {
      Map<String, Object> g = new LinkedHashMap<>();
      List<Double> peaks = new ArrayList<>();
      List<Double> integrals = new ArrayList<>();
      for (HarnessRecord r : e.getValue()) {
        Double pk = meanPeakActivation(r, "target");
        Double ig = meanIntegratedActivation(r, "target");
        if (pk != null) peaks.add(pk);
        if (ig != null) integrals.add(ig);
      }
      g.put("run_count", e.getValue().size());
      g.put("identifiers", identifiers(e.getValue()));
      g.put("mean_peak_activation", mean(peaks));
      g.put("stddev_peak_activation", stddev(peaks));
      g.put("mean_integrated_activation", mean(integrals));
      g.put("stddev_integrated_activation", stddev(integrals));
      out.put(e.getKey(), g);
    }
    return out;
  }

  private static List<String> identifiers(List<HarnessRecord> runs) {
    List<String> ids = new ArrayList<>();
    for (HarnessRecord r : runs) {
      ids.add(r.experimentId());
    }
    return ids;
  }

  // ---- helpers ----

  private static Double meanPeakActivation(HarnessRecord record, String role) {
    List<Double> peaks = new ArrayList<>();
    for (HarnessObservation o : record.observationsForRole(role, "INTERVENTION")) {
      if (o.valid) peaks.add(o.activation);
    }
    for (HarnessObservation o : record.observationsForRole(role, "OBSERVATION")) {
      if (o.valid) peaks.add(o.activation);
    }
    return peaks.isEmpty() ? null : max(peaks);
  }

  private static Double meanDeltaActivation(HarnessRecord record, String role) {
    List<Double> deltas = new ArrayList<>();
    for (Map.Entry<String, List<HarnessObservation>> e : byChunkAndRole(record, role).entrySet()) {
      List<HarnessObservation> valid = validOnly(e.getValue());
      if (valid.isEmpty()) continue;
      Double base = meanActivation(valid, "BASELINE");
      Double peak = peakActivation(valid);
      if (base != null && peak != null) {
        deltas.add(peak - base);
      }
    }
    return mean(deltas);
  }

  private static Double meanIntegratedActivation(HarnessRecord record, String role) {
    List<Double> integrals = new ArrayList<>();
    for (Map.Entry<String, List<HarnessObservation>> e : byChunkAndRole(record, role).entrySet()) {
      Double ig = integrateActivation(e.getValue());
      if (ig != null) integrals.add(ig);
    }
    return mean(integrals);
  }

  private static Double integrateActivation(List<HarnessObservation> obs) {
    List<HarnessObservation> valid = validOnly(obs);
    if (valid.size() < 2) return null;
    double integral = 0.0;
    for (int i = 1; i < valid.size(); i++) {
      HarnessObservation a = valid.get(i - 1);
      HarnessObservation b = valid.get(i);
      if (b.tick < a.tick) continue;
      integral += 0.5 * (a.activation + b.activation) * (b.tick - a.tick);
    }
    return integral;
  }

  private static Double meanActivation(List<HarnessObservation> obs, String phase) {
    List<Double> values = new ArrayList<>();
    for (HarnessObservation o : obs) {
      if (o.valid && o.phase.equals(phase)) {
        values.add(o.activation);
      }
    }
    return mean(values);
  }

  private static Double peakActivation(List<HarnessObservation> obs) {
    HarnessObservation p = maxActivation(validOnly(obs));
    return p == null ? null : p.activation;
  }

  private static HarnessObservation maxActivation(List<HarnessObservation> obs) {
    HarnessObservation best = null;
    for (HarnessObservation o : obs) {
      if (!o.valid) continue;
      if (best == null || o.activation > best.activation) {
        best = o;
      }
    }
    return best;
  }

  private static List<HarnessObservation> validOnly(List<HarnessObservation> obs) {
    List<HarnessObservation> out = new ArrayList<>();
    for (HarnessObservation o : obs) {
      if (o.valid) out.add(o);
    }
    return out;
  }

  private static Map<String, List<HarnessObservation>> byChunk(HarnessRecord record) {
    Map<String, List<HarnessObservation>> out = new LinkedHashMap<>();
    for (HarnessObservation o : record.observations) {
      out.computeIfAbsent(HarnessControls.key(o.chunk), k -> new ArrayList<>()).add(o);
    }
    return out;
  }

  private static Map<String, List<HarnessObservation>> byChunkAndRole(
      HarnessRecord record, String role) {
    Map<String, List<HarnessObservation>> out = new LinkedHashMap<>();
    for (HarnessObservation o : record.observations) {
      if (!o.role.equals(role)) continue;
      out.computeIfAbsent(HarnessControls.key(o.chunk), k -> new ArrayList<>()).add(o);
    }
    return out;
  }

  private static double distanceFromTargets(HarnessRecord record, ChunkPos chunk) {
    List<ChunkPos> targets = record.metadata.targetChunks;
    if (targets.isEmpty()) {
      return 0.0;
    }
    double best = Double.MAX_VALUE;
    for (ChunkPos t : targets) {
      double dx = t.x - chunk.x;
      double dz = t.z - chunk.z;
      best = Math.min(best, Math.sqrt(dx * dx + dz * dz));
    }
    return best;
  }

  private static Long transitionTick(HarnessRecord record, String toState) {
    for (Map<String, Object> t : record.transitions) {
      if (toState.equals(t.get("to"))) {
        Object tick = t.get("tick");
        if (tick instanceof Number n) {
          return n.longValue();
        }
      }
    }
    return null;
  }

  private static Double mean(List<Double> values) {
    if (values.isEmpty()) return null;
    double sum = 0.0;
    for (double v : values) sum += v;
    return sum / values.size();
  }

  private static Double stddev(List<Double> values) {
    if (values.size() < 2) return null;
    Double m = mean(values);
    if (m == null) return null;
    double acc = 0.0;
    for (double v : values) acc += (v - m) * (v - m);
    return Math.sqrt(acc / (values.size() - 1));
  }

  private static Double max(List<Double> values) {
    double best = Double.NEGATIVE_INFINITY;
    for (double v : values) best = Math.max(best, v);
    return best == Double.NEGATIVE_INFINITY ? null : best;
  }
}

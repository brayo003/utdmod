package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeRunner;
import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeSource;
import static com.utdmod.experiment.harness.HarnessTestFixtures.drive;
import static com.utdmod.experiment.harness.HarnessTestFixtures.metadata;
import static com.utdmod.experiment.harness.HarnessTestFixtures.shortMining;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Phase 5: analysis output — peaks, recovery, spatial response, control comparison, repro. */
class HarnessAnalysisTest {

  private static final ChunkPos TARGET = new ChunkPos(0, 0);
  private static final List<ChunkPos> OBSERVATION = List.of(
      new ChunkPos(1, 0), new ChunkPos(-1, 0), new ChunkPos(0, 1), new ChunkPos(0, -1));
  private static final List<ChunkPos> CONTROL = List.of(new ChunkPos(8, 8));

  private HarnessRecord completedRecord() {
    HarnessMetadata md = metadata("utd-analysis", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), new FakeRunner());
    drive(harness, 0, 80);
    assertEquals(HarnessLifecycleState.COMPLETED, harness.state());
    return harness.record();
  }

  @Test
  void reportsInterventionCompletion() {
    Map<String, Object> analysis = HarnessAnalysis.analyze(completedRecord(), List.of());
    @SuppressWarnings("unchecked")
    Map<String, Object> completion = (Map<String, Object>) analysis.get("intervention_completion");
    assertEquals("COMPLETED", completion.get("status"));
    assertEquals(Boolean.TRUE, completion.get("executed"));
    assertEquals(7, completion.get("blocks_mined"));
  }

  @Test
  void reportsRecoveryTrajectoryAndTimeToPeak() {
    Map<String, Object> analysis = HarnessAnalysis.analyze(completedRecord(), List.of());
    @SuppressWarnings("unchecked")
    Map<String, Object> recovery = (Map<String, Object>) analysis.get("recovery");
    assertEquals(0.60, (Double) recovery.get("mean_peak_activation"), 1e-9);
    assertEquals(0.30, (Double) recovery.get("mean_final_activation"), 1e-9);
    assertEquals(0L, recovery.get("time_to_peak_ticks"));
    assertEquals(25L, recovery.get("recovery_start_tick"));
    assertEquals(0.5, (Double) recovery.get("residual_fraction_of_peak"), 1e-9);
  }

  @Test
  void reportsSpatialResponseSortedByDistance() {
    Map<String, Object> analysis = HarnessAnalysis.analyze(completedRecord(), List.of());
    @SuppressWarnings("unchecked")
    Map<String, Object> spatial = (Map<String, Object>) analysis.get("spatial_response");
    @SuppressWarnings("unchecked")
    List<Map<String, Object>> rows = (List<Map<String, Object>>) spatial.get("by_chunk");
    assertFalse(rows.isEmpty());
    assertEquals(0.0, ((Number) rows.get(0).get("distance_from_target_chunks")).doubleValue(), 1e-9);
    double prev = -1;
    for (Map<String, Object> row : rows) {
      double d = ((Number) row.get("distance_from_target_chunks")).doubleValue();
      assertTrue(d >= prev, "spatial response must be sorted by distance from the target");
      prev = d;
      assertTrue(row.containsKey("peak_activation"));
      assertTrue(row.containsKey("delta_activation"));
    }
  }

  @Test
  void reportsInterventionVersusControlDescriptively() {
    Map<String, Object> analysis = HarnessAnalysis.analyze(completedRecord(), List.of());
    @SuppressWarnings("unchecked")
    Map<String, Object> vc = (Map<String, Object>) analysis.get("intervention_vs_control");
    assertTrue(vc.containsKey("target_mean_peak_activation"));
    assertTrue(vc.containsKey("control_mean_peak_activation"));
    assertTrue(vc.containsKey("observed_delta_difference"));
    assertTrue(analysis.get("note").toString().contains("not causal proof"));
  }

  @Test
  void reportsStandaloneReproducibilityGroup() {
    Map<String, Object> analysis = HarnessAnalysis.analyze(completedRecord(), List.of());
    @SuppressWarnings("unchecked")
    Map<String, Object> repro = (Map<String, Object>) analysis.get("reproducibility");
    @SuppressWarnings("unchecked")
    Map<String, Object> group = (Map<String, Object>) repro.get("mining:minecraft:stone:5");
    assertNotNull(group);
    assertEquals(1, group.get("run_count"));
    assertEquals(0.60, (Double) group.get("mean_peak_activation"), 1e-9);
  }

  @Test
  void reportsNoMissingDataForCleanRun() {
    Map<String, Object> analysis = HarnessAnalysis.analyze(completedRecord(), List.of());
    @SuppressWarnings("unchecked")
    Map<String, Object> missing = (Map<String, Object>) analysis.get("missing_observations");
    assertEquals(Boolean.FALSE, missing.get("has_missing_data"));
  }
}

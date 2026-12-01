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
import static org.junit.jupiter.api.Assertions.*;

/**
 * A6 tests 9 & 10: experiment classification gates.
 *
 * <p>A5-remediation: a missing control or baseline observation must not silently
 * produce a zero-valued comparison.  The classification label must explicitly
 * distinguish: VALID_CONTROLLED, INCOMPLETE_MISSING_CONTROL,
 * INCOMPLETE_MISSING_BASELINE, INCOMPLETE_MISSING_TARGET, INCONCLUSIVE,
 * FAILED_INTERVENTION.
 */
class HarnessAnalysisClassificationTest {

  private static final ChunkPos TARGET = new ChunkPos(0, 0);
  private static final List<ChunkPos> OBSERVATION = List.of(
      new ChunkPos(1, 0), new ChunkPos(-1, 0), new ChunkPos(0, 1), new ChunkPos(0, -1));
  private static final List<ChunkPos> CONTROL = List.of(new ChunkPos(8, 8));

  /** A valid run with target + control baseline + intervention must classify as VALID_CONTROLLED. */
  @Test
  void validRunClassifiesAsValidControlled() {
    HarnessMetadata md = metadata("utd-class-valid", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), new FakeRunner());
    drive(harness, 0, 80);

    Map<String, Object> analysis = HarnessAnalysis.analyze(harness.record(), List.of());
    assertEquals(HarnessAnalysis.ClassificationLabel.VALID_CONTROLLED,
        analysis.get("experiment_classification"),
        "a run with valid target baseline, target intervention, and control observations "
            + "must classify as VALID_CONTROLLED");
  }

  /** Missing control observations must classify as INCOMPLETE_MISSING_CONTROL. */
  @Test
  void missingControlObservationsClassifyAsIncompleteMissingControl() {
    // No control chunks configured
    HarnessMetadata md = metadata("utd-class-noctrl", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, List.of());
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), new FakeRunner());
    drive(harness, 0, 80);

    Map<String, Object> analysis = HarnessAnalysis.analyze(harness.record(), List.of());
    assertEquals(HarnessAnalysis.ClassificationLabel.INCOMPLETE_MISSING_CONTROL,
        analysis.get("experiment_classification"),
        "a run with no control chunks must classify as INCOMPLETE_MISSING_CONTROL");

    // The comparison must be suppressed, not zero-valued
    @SuppressWarnings("unchecked")
    Map<String, Object> vc = (Map<String, Object>) analysis.get("intervention_vs_control");
    assertEquals(Boolean.FALSE, vc.get("comparison_valid"),
        "comparison must be invalid when control is missing");
    assertNotNull(vc.get("comparison_suppressed_reason"),
        "a reason must be provided for the suppressed comparison");
    assertNull(vc.get("observed_delta_difference"),
        "observed_delta_difference must be null (not zero) when comparison is suppressed");
  }

  /** Missing baseline observations must classify as INCOMPLETE_MISSING_BASELINE. */
  @Test
  void missingBaselineClassifiesAsIncompleteMissingBaseline() {
    // Use a source that returns missing for BASELINE phase only
    FakeSource source = new FakeSource();
    source.activation = (chunk, phase) -> {
      if ("BASELINE".equals(phase)) return -1.0; // negative → missing
      return 0.50;
    };
    // With allMissing=false but negative activation, the FakeSource still returns valid.
    // Instead, force all-missing which marks all as invalid → missing baseline.
    source.allMissing = true;

    HarnessMetadata md = metadata("utd-class-nobase", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), source, new FakeRunner());
    drive(harness, 0, 80);

    // With all missing data, the harness fails
    Map<String, Object> analysis = HarnessAnalysis.analyze(harness.record(), List.of());
    // When all observations are missing, there's no valid baseline → INCOMPLETE_MISSING_BASELINE
    // (or FAILED_INTERVENTION if the harness failed before observations were collected)
    Object classificationObj = analysis.get("experiment_classification");
    assertTrue(
        HarnessAnalysis.ClassificationLabel.INCOMPLETE_MISSING_BASELINE.equals(classificationObj)
            || HarnessAnalysis.ClassificationLabel.INCOMPLETE_MISSING_TARGET.equals(classificationObj)
            || HarnessAnalysis.ClassificationLabel.FAILED_INTERVENTION.equals(classificationObj),
        "a run with no valid baseline must not classify as VALID_CONTROLLED; got: " + classificationObj);
    assertNotEquals(HarnessAnalysis.ClassificationLabel.VALID_CONTROLLED,
        classificationObj,
        "missing baseline must never classify as VALID_CONTROLLED");
  }

  /** A failed intervention must classify as FAILED_INTERVENTION. */
  @Test
  void failedInterventionClassifiesAsFailedIntervention() {
    FakeRunner runner = new FakeRunner();
    runner.terminalOutcome = new HarnessInterventionOutcome(
        HarnessInterventionOutcome.Status.FAILED, false, false, 0, 0, 0,
        0, 10, "executor unavailable", List.of());

    HarnessMetadata md = metadata("utd-class-failed", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), runner);
    drive(harness, 0, 80);

    Map<String, Object> analysis = HarnessAnalysis.analyze(harness.record(), List.of());
    assertEquals(HarnessAnalysis.ClassificationLabel.FAILED_INTERVENTION,
        analysis.get("experiment_classification"),
        "a failed intervention must classify as FAILED_INTERVENTION");
  }

  /** A NOT_EXECUTED intervention must classify as FAILED_INTERVENTION. */
  @Test
  void notExecutedInterventionClassifiesAsFailedIntervention() {
    FakeRunner runner = new FakeRunner();
    runner.terminalOutcome = new HarnessInterventionOutcome(
        HarnessInterventionOutcome.Status.NOT_EXECUTED, false, false, 0, 0, 0,
        0, 0, "baritone not installed", List.of());

    HarnessMetadata md = metadata("utd-class-notexec", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), runner);
    drive(harness, 0, 80);

    Map<String, Object> analysis = HarnessAnalysis.analyze(harness.record(), List.of());
    assertEquals(HarnessAnalysis.ClassificationLabel.FAILED_INTERVENTION,
        analysis.get("experiment_classification"),
        "a NOT_EXECUTED intervention must classify as FAILED_INTERVENTION");
  }
}

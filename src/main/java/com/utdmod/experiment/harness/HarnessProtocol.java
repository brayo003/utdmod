package com.utdmod.experiment.harness;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * A predefined, repeatable experimental protocol.
 *
 * <p>Protocols only describe phases, durations and the intervention request. They never execute
 * gameplay actions themselves — execution is delegated to a {@link HarnessInterventionRunner} so
 * the harness is never coupled to Baritone or any other operator.
 *
 * <p>Durations are expressed in <em>game ticks</em>. Observations are sampled on the substrate
 * integration cadence ({@link #INTEGRATION_CADENCE_TICKS}), which is distinct from the server tick.
 */
public interface HarnessProtocol {

  /** Substrate integration cadence: one integration step every 5 server ticks. */
  int INTEGRATION_CADENCE_TICKS = 5;

  /** Default 1 minute idle baseline. */
  int DEFAULT_BASELINE_TICKS = 20 * 60;
  /** Default 3 minute intervention. */
  int DEFAULT_INTERVENTION_TICKS = 20 * 180;
  /** Default 1 minute post-intervention observation. */
  int DEFAULT_OBSERVATION_TICKS = 20 * 60;
  /** Default 3 minute recovery. */
  int DEFAULT_RECOVERY_TICKS = 20 * 180;

  HarnessProtocolType type();

  /** Stable identifier used for reproducibility grouping across repetitions. */
  String protocolId();

  int baselineTicks();
  int interventionTicks();
  int observationTicks();
  int recoveryTicks();

  /** The intervention request (what the operator is asked to do). */
  HarnessInterventionSpec spec();

  default Map<String, Object> toMap() {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("protocol_id", protocolId());
    m.put("type", type().name());
    m.put("baseline_ticks", baselineTicks());
    m.put("intervention_ticks", interventionTicks());
    m.put("observation_ticks", observationTicks());
    m.put("recovery_ticks", recoveryTicks());
    m.put("intervention", spec().toMap());
    return m;
  }
}

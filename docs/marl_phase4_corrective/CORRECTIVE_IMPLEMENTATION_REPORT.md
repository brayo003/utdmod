# Corrective Implementation Report

**Implementation version:** `utd-marl-phase4-corrective-v1`  
**Protocol ID:** `utd-marl-phase4-corrective-protocol-v1`  
**Frozen protocol SHA-256:** `93b528098505c757afc01b4e5d0b07e9bd808eda57cd75650a66fb94f5094603`  
**Status labels:** the corrective environment, controls, geometry and tooling are **Implemented / Tested / Headless-validated**. Live Minecraft behaviour, live mobs and external validity remain **Requires live Minecraft validation** / **Not established**.

## 1. Scope and preservation

The corrective extension is additive and lives only in new paths:

- Java test-source package: `src/test/java/com/utdmod/marl/phase4corrective/`
- Python tooling/tests: `simulation_lab/marl_phase4_corrective/scripts/` and `tests/`
- Configs/evidence/results: `simulation_lab/marl_phase4_corrective/configs/`, `geometry/`, `fixtures/`, `results/`
- Reports: `docs/marl_phase4_corrective/`

No original Phase 4 class, checkpoint, evaluation output, protocol, analysis, provenance, or
report was modified, deleted, renamed or retrained in place. Original Phase 4 Task D B_SHARED
checkpoints were reused read-only for evaluation with hashes verified against the original
manifest. Phase 1/2/3 and Stage 5E artifacts remain untouched. No production `src/main` file
was edited by this extension; the only existing file edited is `build.gradle`, receiving two
additive tasks (`writePhase4CorrectiveClasspath`, `phase4CorrectiveBridge`). No production UTD
equation/coefficient/integration order/default was changed. No Minecraft process was launched,
no live-world/mob claim is made, and there is no Python UTD evolution, synthetic exposure,
direct observation injection, inter-agent messaging or shared private memory.

## 2. Java components

| File | Purpose |
|---|---|
| `CorrectiveContracts.java` | Versioned implementation/telemetry contracts; unchanged observation/action schema IDs; corrective Task D/E condition lists and semantics; geometry descriptor. |
| `CorrectiveSubstrateHarness.java` | Wraps real production `ChunkTensionData.integrateAllSubstrateStates` / publication, `ZombieSubstrateContributionService.applyCounts` (single and multi-target), and `MinecraftObservationAdapter.sample` for compact SELF/W/E activation+memory. Supports multi-target equal-total impulse for irrelevant relay. |
| `CorrectiveTaskEnvironment.java` | Deterministic Task D/E episode mechanics, independent `sourceWrong`/`relayWrong` booleans, isolated `C_RELAY_CLEARED`/`C_RELAY_DELAYED`/`C_RELAY_IRRELEVANT`, mirrored Task E geometry with registered d0 degeneracy, full per-episode telemetry. |
| `CorrectivePolicyInference.java` | Deterministic Java tanh-MLP inference matching the NumPy policy contract. |
| `CorrectiveBridgeCli.java` | Fail-closed JSON-lines CLI (`hello`, `reset_batch`, `step_batch`, `infer`, `shutdown`) used by training/evaluation/analysis; validates task/condition families. |
| `CorrectiveCausalPathwayTest.java` | Five corrective Java tests covering Task D isolation, isolated controls, Task E mirrored geometry, Task E control semantics/leak-freedom and deterministic replay. |

The corrective harness reuses the same authoritative production classes as Phase 4. No UTD
update rule is reimplemented in Java or Python; the bridge returns Java-published observations
only.

## 3. Python components

| File | Purpose |
|---|---|
| `scripts/phase4c_core.py` | Bridge client, observation/model validation, NumPy policy forward/normalization, legacy Phase 4 model schema acceptance for read-only Task D reuse. |
| `scripts/verify_geometry.py` | Dev/validation geometry and isolation verification against actual Java substrate behaviour; writes `geometry/geometry_verification_{dev,validation,summary}.json`. |
| `scripts/train_phase4c.py` | Corrective Task E B_SHARED PPO/Actor-Critic training, 10 independent seeds, fixed budget, new schema, calibration-only normalization, frozen manifest. |
| `scripts/eval_phase4c.py` | Frozen-model hash verification and held-out evaluation over all Task D/E conditions, greedy + stochastic diagnostics, full per-episode telemetry. |
| `scripts/analyze_phase4c.py` | Paired seed-level contrasts, 95% CIs, Cohen's dz, Holm secondary p-values, substrate-only ridge probes, action-change rates, held-out telemetry integrity. |
| `scripts/generate_phase4c_fixtures.py` | Generates `fixtures/corrective_parity_fixtures.json` from the Java bridge and actual frozen models. |
| `scripts/reuse_diagnostic.py` | Separate labelled diagnostic of original frozen Phase 4 Task E policies on corrective validation geometry (not confirmatory). |
| `tests/test_phase4c.py` | 12 Python tests: contracts, schema, frozen hashes, geometry evidence, bridge parity, inference/export parity, Task D isolation, Task E geometry/controls, replay/invalid actions/rejections. |

## 4. Contracts and data separation

- Observation schema remains `utd-phase4-agent-obs-v1` (4 ordinary + 6 substrate features);
  action schema remains `utd-phase4-action-v1` (3 actions). Dimension/feature/action meanings
  were not changed.
- Corrective telemetry schema is `utd-phase4-corrective-telemetry-v1`; corrective models use
  `utd-marl-phase4-corrective-model-v1`. Original Phase 4 models keep their original schema and
  files; the legacy schema is accepted read-only for Task D reuse.
- Observation contains no hidden bit, event label, source/site identity, producer action,
  private agent state or evaluation-only variable. Telemetry is post-hoc and never policy
  input.
- Task D A2 raw receiver substrate and Task E decision-time raw receiver substrate are recorded
  separately from the possibly zeroed/constant observation slice, allowing cleared/irrelevant
  and production-path checks.
- Contribution reports record tick, enabled flag, requested targets/counts, impulses by chunk,
  published epoch before/after, pre-contribution and post-integration published states.

## 5. Implementation verification summary

- Java compile and targeted tests passed.
- Geometry verification on disjoint dev (base 1,800,000; 64 scenarios) and validation (base
  1,900,000; 64 scenarios) cohorts passed all Task D isolation checks 64/64 each and Task E
  mirror comparisons 102/102 each (event-present 34 per cohort; d0 co-located identical 34/34).
- Corrective Python test suite: 12/12 passed (see validation report for commands/exits).
- Full offline Gradle build: 217 suites, 1746 tests, 0 failures/errors/skips.

## 6. Known limitations

- Task E d0 has no distinct zero-distance sham location; `E_WRONG_MATCHED` at d0 is co-located
  and degenerate, registered before evaluation and excluded from correct-vs-sham claims.
- Task E retrieval probes classify the presence vs absence of any nonzero published substrate.
  They do not establish practical utility at large attenuation, nor semantic decoding of a
  location-independent hidden bit from a signal whose only difference is presence.
- All experiments remain synthetic headless constructs around the real substrate path;
  external/live validity is **Not established**.

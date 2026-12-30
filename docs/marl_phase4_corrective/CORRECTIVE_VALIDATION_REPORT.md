# Corrective Validation Report

**Implementation version:** `utd-marl-phase4-corrective-v1`  
**Validation scope:** original Phase 4 validation suite preserved and rerun, new corrective
Java/Python tests, parity fixtures, deterministic replay, policy export/inference parity,
full offline build, frozen Phase 1/2/3/4 hash checks, and corrective provenance validation.
All validation is headless JVM; no Minecraft client/server was launched.

## 1. Commands actually executed, exits and counts

Logs are stored in `/tmp/opencode/p4c_val/` for this run (not part of the repository) and the
commands/report hashes are captured in corrective provenance. Exact outcomes:

| Command | Exit | Result / count |
|---|---:|---|
| `./gradlew testClasses writePhase4CorrectiveClasspath --offline --console=plain` | 0 | Compiled corrective Java test sources; wrote `build/phase4-corrective-classpath.txt` |
| `PYTHONPATH=simulation_lab/marl_phase4_corrective/scripts python3 simulation_lab/marl_phase4_corrective/scripts/verify_geometry.py` | 0 | Dev and validation 64-scenario geometry evidence; all Task D isolation checks 64/64 per cohort; Task E mirror 102/102 per cohort, max SELF diff 0.0, max W/E swap diff 0.0; d0 co-located identical 34/34 per cohort |
| `PYTHONPATH=simulation_lab/marl_phase4_corrective/scripts python3 simulation_lab/marl_phase4_corrective/scripts/generate_phase4c_fixtures.py` | 0 | Wrote `fixtures/corrective_parity_fixtures.json` SHA-256 `9871c4981ca3bdd2a2eb41bfc326b95d94d8cf086cc0d2e32cb50e8bee02ef3f` |
| `python3 -m pytest simulation_lab/marl_phase2/tests simulation_lab/marl_phase4/tests -q` | 0 | **15 passed** (original Phase 2 + Phase 4 suite unchanged) |
| `PYTHONPATH=simulation_lab/marl_phase4_corrective/scripts python3 -m unittest simulation_lab/marl_phase4_corrective/tests/test_phase4c.py -v` | 0 | **12 tests passed** (0 failures/errors/skips) |
| `./gradlew test --tests 'com.utdmod.marl.phase4corrective.CorrectiveCausalPathwayTest' --offline --console=plain` | 0 | **5 tests passed**, 0 failures/errors/skips |
| `./gradlew test --tests 'com.utdmod.marl.phase2.*' --tests 'com.utdmod.marl.phase4.Phase4CausalPathwayTest' --tests 'com.utdmod.marl.phase4corrective.CorrectiveCausalPathwayTest' --offline --console=plain` | 0 | **5 suites, 25 tests**, 0 failures/errors/skips (Phase 2: 5+4+1=10; Phase 4: 10; corrective: 5) |
| `./gradlew build --offline --console=plain` | 0 | **217 suites, 1746 tests, 0 failures/errors/skips** (previous Phase 4 full build: 216 suites/1741 tests; +5 corrective tests) |
| `PYTHONPATH=simulation_lab/marl_phase4_corrective/scripts python3 simulation_lab/marl_phase4_corrective/scripts/train_phase4c.py` | 0 | 10 checkpoints frozen; `results/frozen_models.json` SHA-256 `f6405088b27b2af959b60e5c618ed0654874c06d6097140a3ce8d8ab5a01fa74` |
| `PYTHONPATH=simulation_lab/marl_phase4_corrective/scripts python3 simulation_lab/marl_phase4_corrective/scripts/eval_phase4c.py` | 0 | Held-out Task D/E evaluation complete; 104.33 s; manifest written |
| `PYTHONPATH=simulation_lab/marl_phase4_corrective/scripts python3 simulation_lab/marl_phase4_corrective/scripts/analyze_phase4c.py` | 0 | Wrote `results/analysis_summary.json` (1,383,752 bytes) |
| `PYTHONPATH=simulation_lab/marl_phase4_corrective/scripts python3 simulation_lab/marl_phase4_corrective/scripts/reuse_diagnostic.py` | 0 | Separate labelled Phase 4 Task E reuse diagnostic on validation cohort |

No step failed; there were no test failures/errors/skips.

## 2. Requirement-to-test coverage map

| Required validation property | Executed test/evidence | Path exercised |
|---|---|---|
| Task D source/relay/both independent manipulation | Java `CorrectiveCausalPathwayTest.taskDSourceAndRelayManipulationsAreIndependentAndIsolated`; Python `test_task_d_isolation_through_bridge`; dev/validation `verify_geometry.py` 64/64 | Real contribution targets recorded; `B_SHARED` vs relay-wrong identical A1 obs; source-wrong flips source only; both flips both; mirrors in A2 obs |
| Task D correct vs wrong relay location | Same tests + `verify_geometry.py`; held-out telemetry | `RELAY_SITE_0(10,0)` vs `(12,0)`; receiver `(11,0)` W/E mirror swap through production publication |
| Task D equal magnitude/timing | Java test asserts equal source impulse/calls/tick; Python asserts relay total impulse and tick equality; geometry checks 64/64 | Production `applyCounts` bounded impulse and integration ticks matched |
| Task D isolated controls | Java `taskDIsolatedControlsHaveCorrectIsolationSemantics`; Python bridge test; geometry | Ablation `enabled=false` impulse 0; cleared zero A2 slice with positive raw published signal; delayed relay executes after decision; irrelevant symmetric split equal total |
| Task D downstream receiver substrate + no private state | Java tests + parity fixture parity; schema tests; observation leakage audit | Observation is only 4 ordinary + 6 production compact substrate; telemetry separate; no hidden bit/private state in obs |
| Task E mirrored geometry under Java behaviour | Java `taskEMirroredGeometryIsSpatiallyMatchedUnderJavaBehaviour`; Python `test_task_e_mirrored_geometry_and_controls_through_bridge`; dev/validation evidence | Source `(0,0)`, receiver `(d,0)`, sham `(2d,0)`, symmetric window; equal SELF activation, W/E mirror swap, equal impulse/tick/epoch; d0 co-located degenerate |
| Task E equal receiver config/magnitude/integration duration | Same tests + geometry evidence | Identical receiver coords/init/timing/count/magnitude/integration; 102/102 mirror comparisons per cohort |
| Task E correct source vs matched sham + published receiver signal | `verify_geometry.py`; held-out eval/analysis telemetry; Java/Python tests | Published `decision_time_receiver_substrate` recorded and checked; mirror-swapped W/E; d0 identical |
| Task E d0–d3 retrieval and decision utility separation | Analysis probes + held-out evaluation; Java tests control semantics | Probe accuracy vs policy reward/success separately reported; d2/d3 probe 1.0 with no policy utility |
| Task E controls/no leakage | Java `taskEControlsClearedDelayedIrrelevantAblationAbsentAndLeakFree`; Python bridge test; held-out telemetry | Cleared zero obs but raw positive; delayed zero before decision and impulse after; irrelevant constant; ablation calls enabled=false; absent no calls; obs finite 10-D |
| Control isolation of other tasks/conditions | Bridge rejects cross-task conditions (`test_condition_family_rejects_cross_task_conditions`, Python test rejection) | Fail-closed task/condition validation |
| Java/Python environment parity | Fixture replay over bridge (all corrective D/E conditions) | Obs within 1e-12; rewards, done, telemetry fields exact; deterministic |
| Java/Python inference + policy export/inference parity | `test_python_inference_matches_java_infer_fixtures`, `test_policy_export_inference_parity_on_actual_frozen_checkpoints` | Synthetic model + actual reused Phase 4 D A1/A2 and corrective Task E seed 6101 checkpoint: logits/probs/greedy within 1e-10 |
| Deterministic replay | Java `deterministicReplayAcrossCorrectiveConditions`; Python `test_deterministic_replay_invalid_action_and_rejections` | Independent envs replay identical obs/reward across all conditions/types and d2 Task E |
| Invalid/blocked action handling | Java test; Python bridge test | Action 99/−1 → valid=false, reason `ACTION_OUT_OF_RANGE`, effective 0, reward −1; no crash |
| Model schema/version separation | `test_model_schema_corrective_and_legacy`; manifest test | New corrective schema accepted; legacy accepted read-only; bad shapes/schema rejected; 10 corrective checkpoints schema verified |
| Frozen protocol/model hashes | `test_protocol_frozen_hash_and_manifest_hashes`; eval pre-verification | Protocol SHA `93b528…`; 10 corrective checkpoint hashes; 20 reused Phase 4 Task D hashes verified against original manifest |
| Geometry evidence integrity | `test_geometry_verification_evidence_checks` | Dev/validation files parse; 64/64 checks; 102/102 mirror; d0 counts |
| Original Phase 4 validation suite preserved | Original pytest 15 passed; Java Phase 2+4 targeted 20 tests; full build includes all prior tests | No original test modified/disabled |

## 3. Frozen artifact preservation checks (verified after corrective work)

| Artifact | Verified SHA-256 | Matches baseline |
|---|---|---|
| Phase 4 frozen protocol | `38a1a8277b0fa165d0dbb5d96aa380c0b1b37434bbcbf44c4fdb7a635e417d08` | yes |
| Phase 4 frozen models manifest | `dfc535c6f8306e23bd97d3b0fa161e47f2b6582790f465e22978ec0129acf186` | yes |
| Phase 4 analysis summary | `26f0ad8d823f1099f25c37473af06f603b5f97ea930235e3d520b9b36fdb3f01` | yes |
| Phase 4 provenance | `76006e4bbe516326e06d47bd9cfffb6a6622e0a8a848abc9c342c30d3e32e586` | yes |
| Phase 4 parity fixtures | `c4b6f009627d44ba0a94014245ebea32fc28271a915340b6015be21b30d7f05c` | yes |
| Phase 4 normalization | `8a184cb294929903a66a71393bcdda7ffa889e85ab2096f2bfcc774d685bbe1b` | yes |
| Phase 2 model / packaged copy | `cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e` | yes |
| Phase 2 provenance | `10a3cb5f229a3387c6590d7d3a521d4a539be490d75f04b2da648afa0b8a6e90` | yes |
| Phase 2 corpus | `f06037b166673322018faa57622f505547f881b584352533593937fc11762673` | yes |
| Phase 1 resource / packaged copy | `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a` | yes |
| Stage 5E NPZ | `0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc` | yes |

Original Phase 4 documentation hashes from the baseline audit were also verified unchanged by
the corrective provenance script (all 10 original Phase 4 reports). Original working-tree
pre-existing modifications were not reverted, deleted or committed.

## 4. Corrective provenance

`simulation_lab/marl_phase4_corrective/scripts/generate_provenance.py` writes
`simulation_lab/marl_phase4_corrective/results/provenance.json` (never touching original Phase 4
provenance). It records git branch/HEAD/status, protocol/config hashes, corrective Java source
and test hashes, Python script/test hashes, fixture hash, geometry evidence hashes, frozen model
manifest and all 10 corrective checkpoint hashes, normalization hash, evaluation run manifest,
per-condition/distance evaluation file counts and aggregate hash summary, analysis summary hash,
reuse diagnostic hash, validation command records, all 10 corrective report hashes, and
frozen-artifact verification outcomes. Validation of the manifest checks that every listed file
exists and matches its recorded SHA-256 and that frozen Phase 1/2/3/4 hashes equal expected
values. See the generated file for exact hashes and verification result.

## 5. Validation limitations

- **Headless only:** no live Minecraft client/server, live mobs, chunk loading, NBT/server
  restart persistence, network/multiplayer, or real production zombie defaults were tested;
  those remain **Requires live Minecraft validation**.
- **Synthetic tasks:** task mechanics/rewards/observations are constructed around the real
  production substrate pathway; external validity is **Not established**.
- **d0 Task E:** no distinct spatially matched zero-distance sham exists; the registered
  co-located degenerate comparison cannot be a confirmatory specificity test.
- **No production changes were needed or made** for this corrective extension.

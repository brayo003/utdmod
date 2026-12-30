# Phase 3 Implementation Plan

**Status:** Architecture and implementation plan only. **No Phase 3 code has been created**
in this task. The plan is the prerequisite design before building any new headless
environment, per the Phase 3 implementation boundary. No production UTD equations,
coefficients, integration order, state semantics, production substrate implementation, or
Phase 1/2 contracts/models may be changed by this plan.

**Goal:** Build a versioned, Java-authoritative headless multi-agent/substrate environment and
experiment harness sufficient to run pre-registered Experiments A–D under
`PHASE3_EXPERIMENT_PROTOCOL.md`, while preserving the Phase 2 baseline and keeping all
historical evidence intact.

## 1. Design principles and boundaries

1. **Java is authoritative for all UTD state.** Python may read serialized published
   observations and send agent actions/requests over a versioned protocol, but must never
   integrate or mutate UTD substrate equations/state itself. There is no second Python UTD
   implementation.
2. **Production substrate untouched.** Use existing production `ChunkTensionData` integration
   (`integrateAllSubstrateStates`), publication API, `MinecraftObservationAdapter`, and
   production contribution seam (`ZombieSubstrateContributionService.applyCounts`, which calls
   `ChunkTensionData.addInstantaneousImpulse` under its documented bounds/cooldown), without
   changing those implementations.
3. **Additive, versioned Phase 3 namespace.** New Java headless lab classes and Python
   namespace are separate from Phase 1/2. New schemas/contracts are versioned; Phase 1/2
   schemas, action validation, frozen model/checkpoints, docs, traces, and tests remain
   byte-identical. Production live integration (`MarlSkeletonService`, controller defaults,
   config) is not modified for Phase 3 without separate justification/authorization.
4. **No tuning to expected outcome.** Synthetic task mechanics are fixed and justified before
   training, pre-registered in a frozen config, calibrated for non-degenerate distributions,
   and validated with counterfactual unit tests—not adjusted after seeing policy outcomes.
5. **No hidden communication/state sharing.** Independent agents have separate models and
   observations; interaction occurs only through the shared authoritative substrate and
   shared task environment. Controls are explicit and distinguishable.
6. **Reproducibility and provenance.** Deterministic seeds, frozen configs, recorded hashes,
   separate train/development/held-out cohorts, models frozen before held-out evaluation, and
   raw results retained.

## 2. Planned architecture

```
Java authoritative headless substrate service (test/lab harness)
  ├─ real ChunkTensionData + production contribution seam
  ├─ real integrateAllSubstrateStates -> publish
  ├─ MinecraftObservationAdapter (Phase 1 32-D) + Phase-3 versioned contract
  └─ Phase-3 synthetic headless task mechanics / rewards / multi-agent controls
            ▲                                             │
            │ versioned JSON-lines / batch protocol       │ published observations
            │ (actions/contributions, reset/step/query)  ▼
Python simulation_lab/marl_phase3
  ├─ phase3_core.py: contracts, validation, client, transforms, inference
  ├─ phase3_env.py: single/multi-agent rollout, controls, diagnostics
  ├─ train_phase3_policy.py: deterministic PPO trainer + greedy dev logging
  ├─ run_experiment_{a,b,c,d}.py: frozen protocols, seeds, freeze, held-out eval
  ├─ analyze_phase3.py: paired seed CIs/effect sizes/permutation/multiplicity
  └─ export_phase3_artifacts.py: versioned model/metadata/provenance/hashes
```

## 3. Exact code and artifact changes (when authorized)

### 3.1 New Java headless lab harness (no production changes)

Suggested location: `src/test/java/com/utdmod/marl/phase3/` so the production runtime source
set is not altered. If a later live integration is desired, it must be a separate additive
namespace/opt-in with its own authorization.

| File | Responsibility |
|---|---|
| `Phase3Contracts.java` | Versioned Phase 3 schema IDs/dimensions/validation helpers, JSON serialization of observations/ticks/masks/blocked reasons/metadata; reuses Phase 1 substrate layout and Phase 2 combat feature layout without changing them. |
| `Phase3HeadlessWorld.java` / `Phase3SubstrateService.java` | Owns deterministic `ChunkTensionData` harness adapted from the existing `Phase2SubstrateBridge` pattern; calls real `integrateAllSubstrateStates`, production contribution seam (`ZombieSubstrateContributionService.applyCounts` with explicit config bounds/cooldown/reset), and `MinecraftObservationAdapter.sample`/`sampleFromView`; exposes reset/step/advance-time/no-contribution/cleared-observation controls; records published epoch/tick/seed/provenance. Must not mutate production state semantics or integrate equations in new code. |
| `Phase3TaskMechanics.java` | New documented **synthetic headless task mechanics** for single-agent, cross-agent, history/retention, and coordination scenarios. Maps published substrate observations (through fixed pre-registered equations/config) to consequences/opportunities/rewards; supports multi-agent contributions, time gaps/retention intervals, collective objectives, and controls. Clearly labeled synthetic, not Minecraft physics. No UTD integration here. |
| `Phase3BridgeCli.java` | Deterministic CLI/JSON-lines server for Python: `generate-trace-bank`, `reset`, `step`, `advance`, `observe`, `set-control`, `shutdown`, with schema/config validation and fail-closed errors. Supports batch generation and online closed-loop evaluation. |
| `Phase3SubstrateEquivalenceTest.java` | Proves observations/integration from the Phase 3 service match the existing Phase 2 Java bridge/production path for identical seeds/inputs, and that production contribution disabled/enabled controls behave as expected. |
| `Phase3ControlSemanticsTest.java` | Unit tests distinguishing shared/absent/disabled/cleared/shuffled/irrelevant/decoupled controls; no hidden agent state; deterministic reset/step; time-gap retention advancement; production config/cooldown restored after tests. |
| `Phase3SchemaTest.java` | Schema/dimension/finiteness/round-trip/fail-closed validation; Phase 1/2 schema IDs unchanged. |

Do **not** edit `ChunkTensionData`, substrate state classes, `ZombieSubstrateContribution*`,
`MinecraftObservationAdapter`, Phase 2 classes, or production controller/service defaults.
If any production seam proves insufficient, stop and document a minimal justified proposal
before modifying production code.

### 3.2 New Python namespace `simulation_lab/marl_phase3/`

| File | Responsibility |
|---|---|
| `scripts/phase3_core.py` | Versioned Phase 3 observation/action/experiment contract IDs; Java bridge client (subprocess JSON-lines with protocol/version/seed checks); validation; training-only normalization; deterministic NumPy MLP inference compatible with existing deterministic architecture; transforms/controls (absent/cleared/shuffled/irrelevant/disabled/decoupled) with explicit labels; hashing/provenance helpers. Never evolves UTD. |
| `scripts/phase3_env.py` | Single- and multi-agent episode API over the Java service; matched scenario/seed sets; retention intervals; collective reward aggregation; separate stochastic/greedy tracking; blocked/invalid/LOS/catastrophic telemetry; anti-exploit baselines; deterministic episode summaries. |
| `scripts/train_phase3_policy.py` | New trainer with pre-registered config/seeds, optional versioned valid-action masking control (identical across compared conditions), separate greedy development evaluation, invalid-action diagnostics, checkpoint/log output; no changes to Phase 2 trainer/checkpoints. |
| `scripts/run_experiment_a.py` | Experiment A conditions/controls, 10 seeds, matched train/dev/held-out banks, checkpoint freeze/hashes, held-out evaluation and interventions. |
| `scripts/run_experiment_b.py` | Experiment B independent A/B agents/pairs, production contribution controls, decoding/behavior/collective outcome evaluation. |
| `scripts/run_experiment_c.py` | Experiment C A-produces → leaves → retention interval → B-decides sequences, retention curve and cleared/shuffled/ordinary/irrelevant/decoupled controls. |
| `scripts/run_experiment_d.py` | Experiment D N≥3 independent agents, shared/absent/disabled/cleared/shuffled/irrelevant/private/common-external controls, coordinated-outcome and contingency metrics. |
| `scripts/analyze_phase3.py` | Pre-registered paired seed-level CIs/effect sizes, scenario-paired descriptive stats, multiplicity control, decoding/permutation/coordination analyses, machine-readable summaries and tables; refuses missing-as-zero. |
| `scripts/export_phase3_artifacts.py` | Exports versioned Phase 3 models/metadata/schemas/provenance with SHA-256, checks Phase 1/2/Stage 5E hashes unchanged, records Java/Python hashes/seeds/configs. |
| `configs/phase3_protocol_frozen.json` | Pre-registered seeds, budgets, split seeds, conditions, controls, thresholds, retention intervals, task-mechanics parameter IDs/values, analysis plan; immutable after freeze (hash recorded). |
| `tests/test_phase3_contracts.py` | Contract/schema/bridge/round-trip tests. |
| `tests/test_phase3_bridge_parity.py` | Cross-language parity vs Java fixtures/Phase 2 trace generation; controls; determinism; no Python UTD state evolution. |
| `tests/test_phase3_environment.py` | Multi-agent/reset/time-gap/control semantics, validation mirroring, anti-exploit baselines, collective objective, no hidden communication. |
| `tests/test_phase3_reproducibility.py` | Seed-deterministic training/rollout and checkpoint provenance. |
| `tests/test_phase3_provenance.py` | Hash preservation of Phase 1/2 artifacts/Stage 5E and versioned artifact integrity. |

### 3.3 Build/test wiring

Add explicit Gradle tasks in `build.gradle` for the test-source lab harness (for example
`phase3Bridge`/`generatePhase3Traces` using `JavaExec` on test runtime classpath, and a
`phase3Test` filter or existing `test` inclusion) without changing Phase 1/2 test tasks or
production dependencies. Any `build.gradle` change must be minimal, documented, and part of a
future authorized implementation.

## 4. Environment mechanics specification before coding

Before implementing training, write and freeze a Phase 3 environment specification
(`docs/marl_phase3/PHASE3_ENVIRONMENT_SPEC.md` in the future implementation task) covering:

1. **Versioned observation contract:** explicit schema ID, dimension/order, Phase 1
   substrate layout retained, versioned combat/agent metadata if needed, presence/missing
   semantics (never silently zero except explicit sentinel/cleared control), normalization
   procedure. Phase 1/2 contracts unchanged; Python/Java parity fixtures generated.
2. **Causal substrate-to-task mapping:** at least one persistent/history-relevant channel
   (e.g., memory/field-depth/baseline/structural resistance, in addition to non-saturated
   activation) must have a fixed, documented causal pathway to future task opportunities/
   consequences/reward so that Experiments B–D can test history/shared information. Define
   equations/constants in a frozen config and justify as synthetic headless approximation, not
   Minecraft physics. No channel may be tuned against policy outcomes.
3. **Calibration gates (pre-registered):** exposure/feature distributions on train/dev/held-out
   must not be majority-saturated (target: no single value >25% of decision steps; report
   exact histograms); histories must be distinguishable after retention intervals; controls
   must verify pathway necessity/sufficiency before training. If calibration fails, stop and
   revise the spec before any training—do not train on saturated/degenerate data.
4. **Multi-agent/retention tasks:** separate agent roles/private observations, shared
   production substrate only, A→leave→wait→B sequence, N≥3 coordination task, collective
   reward definition, and matched external-state controls; no direct messaging/private-state
   sharing. Retention intervals `{0,5,10,20,40,80,160}` pre-registered with primary interval.
5. **Reward/validation interaction:** document reward terms and blocked/invalid penalties;
   include policy-side action masking control and/or robustness protocol; preserve Java
   validation order and fallback semantics. Pre-register greedy deployment evaluation and
   catastrophic-episode diagnostics.

## 5. Implementation sequence and stop gates

| Step | Work | Acceptance / stop gate |
|---:|---|---|
| 0 | Freeze baseline hashes (Phase 1/2/Stage 5E), branch/HEAD, and protocol config draft; write Phase 3 environment spec | No baseline file changed; hashes recorded; spec approved before code |
| 1 | Implement Java `Phase3HeadlessWorld`/substrate service + CLI using real production paths | Java unit/equivalence tests pass; no production files changed; deterministic reset/step; disabled/cleared/shuffled/irrelevant controls distinguishable |
| 2 | Implement task mechanics + calibration generator + trace/scenario banks | Counterfactual tests show claimed causal channels and calibrated non-saturated distributions; train/dev/held-out seeds distinct; hashes recorded |
| 3 | Implement Python contracts/client/env + parity tests | Python/Java observation/action parity passes at pre-registered tolerance; no Python UTD evolution; schema tests pass; Phase 2 artifact hashes unchanged |
| 4 | Implement trainer/eval/analysis/export scripts + tests | Reproducibility/provenance tests pass; greedy/stochastic logging separated; anti-exploit tests pass; smoke run only (no held-out) |
| 5 | Freeze configs/protocol/hyperparameters/seeds/thresholds and record hashes | Protocol frozen before any training/held-out evaluation |
| 6 | Train/freeze Experiment A models; run held-out A + controls; analyze | All 10 seeds/conditions complete; models frozen before held-out; primary contrast/threshold decision recorded |
| 7 | Implement/verify/run Experiments B, C, D with their agents/tasks; analyze | Each protocol/control/seed complete; raw results/provenance saved; explicit support/falsification per experiment |
| 8 | Final Phase 3 reports and live-readiness decision | Explicit classifications; no live Minecraft launch or code changes without separate authorization |

No step may skip a gate or use held-out data for tuning. If a gate fails, document the
failure and revise the spec/plan before proceeding.

## 6. Dependencies, risks, and mitigations

| Risk / dependency | Impact | Mitigation |
|---|---|---|
| Production contribution service uses static global config/cooldown maps | Cross-test state leakage or unintended production behavior | Use test-scoped reset/lifecycle; snapshot/restore config; run scenarios serially or isolate JVM; never modify production semantics |
| Java harness requires Minecraft classes/headless bootstrap (Unsafe/fake world as in Phase 2 bridge) | Fragile test harness, classpath/launch complexity | Reuse proven `Phase2SubstrateBridge` pattern; deterministic `--seed`; Gradle task with recorded classpath/version; equivalence tests |
| Python/Java contract drift | Silent observation mismatch invalidates experiments | Single versioned schema/spec, generated parity fixtures, round-trip/parity tests in both directions, exact tolerance and rejection tests |
| Synthetic task mechanics still too simplistic or tuned to UTD | Positive/negative result not credible | Pre-register mechanics/parameters before training; calibration gates; multiple controls/ablations; independent counterfactual causal tests; report limitations and do not claim Minecraft validity |
| Exposure/history still saturates or memory unused | Experiments B–D unidentifiable | Calibration gate before training; feature/subset ablations; check future-event predictive/information metrics and decoding; stop/revise if degenerate |
| Greedy invalid-action collapse repeats Phase 2 | Catastrophic outliers confound comparison | Separate greedy dev logging, blocked/LOS telemetry, versioned action-masking control, pre-registered catastrophic-episode analysis; preserve validation semantics |
| Training compute/time with 10 seeds × conditions × agents × retention intervals | Runtime blowup | Fixed budgets and pre-registered conditions; parallelise independent seeds safely with isolated bridge processes; freeze sample estimates before scaling; do not reduce seeds below protocol minimum |
| Multiplicity/selection leakage | False positives/overclaiming | Pre-register primary contrast/thresholds; separate train/dev/held-out; freeze models; Holm/Bonferroni for secondary; report all seeds/results; no held-out model selection |
| Task/control implementation conflates cleared/shuffled/irrelevant/decoupled | Misinterpretation of interventions | Explicit control enums/labels and unit tests; distinct state vs observation manipulations; document exactly what each changes |
| No live Minecraft mechanisms in headless harness | Over-extrapolation to live game | Keep `REQUIRES LIVE VALIDATION` classification; never present headless evidence as Minecraft evidence; separate future live protocol/authorization |
| Baseline preservation risk | Loss of Phase 2 evidence/reproducibility | Hash checks in `export_phase3_artifacts.py`/tests; no overwrites; separate namespace; no commits/resets; keep docs/marl_phase2 untouched |

## 7. Test strategy

Future implementation must run, record, and preserve results for:

1. **Java unit/equivalence/control tests:** `Phase3SubstrateEquivalenceTest` (production path
   equivalence with Phase 2 bridge/fixtures), `Phase3ControlSemanticsTest` (shared/absent/
   disabled/cleared/shuffled/irrelevant/decoupled, reset/time advance, no hidden state),
   `Phase3SchemaTest` (versioned contract/fail-closed).
2. **Python tests:** contracts, Java-bridge client/parity, environment controls/validation
   mirror/anti-exploit/collective objective/determinism, training reproducibility,
   provenance/preservation (Phase 1/2/Stage 5E hashes unchanged).
3. **Existing regression tests:** rerun all Phase 2 Python tests and
   `./gradlew test --tests 'com.utdmod.marl.phase2.*' --offline --console=plain`; full
   `./gradlew build --offline --console=plain` (expected Phase 2 baseline 215 suites / 1731
   tests before new Phase 3 tests; new counts recorded after addition).
4. **Pre-training calibration/anti-exploit checks:** feature/exposure histograms per bank,
   causal-channel counterfactual tests (perturb one substrate channel and verify intended
   dynamics/task response; disable pathway and verify disappearance), hidden-information
   tests (no direct A→B state/messages), no-NaN/finite checks, deterministic replay hashes.
5. **Experiment verification:** all seeds complete, models frozen before held-out with hashes,
   raw per-seed outputs retained, analysis recomputation independent of tuning scripts,
   exact commands/exits/counts/failures/skips/hashes recorded.

No tests are claimed run for the planned Phase 3 implementation because no implementation
has been built yet. The only tests actually executed in this task are the existing baseline
tests recorded in `PHASE3_STATE_AUDIT.md`.

## 8. Deliverables of a future authorized Phase 3 implementation

- New Java headless lab harness + tests, new Python `simulation_lab/marl_phase3/` + tests,
  environment spec, frozen protocol/config, trace/scenario banks with hashes, 10-seed models/
  checkpoints/logs, raw per-seed held-out/intervention outputs, analysis summaries, updated
  Phase 3 reports with explicit evidence classifications, and a separate live-readiness
  recommendation. No production substrate changes, no Phase 2 overwrites, no Minecraft
  launch/live testing, and no commit/push/merge/reset/publish without explicit authorization.

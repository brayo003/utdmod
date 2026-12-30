# Headless Validation Gap Analysis

**Question:** Can the current `simulation_lab/marl_phase2` environment adequately test the
intended UTD-MARL benefits—whether shared UTD substrate information enables independently
acting agents to make measurably better decisions and achieve consequential collective
benefits?

**Verdict:** **No for the full intended claim.** The current environment is adequate only for
narrow diagnostic tests: policy sensitivity to the current substrate slice, immediate
activation-modulated combat outcomes, frozen-artifact parity, and offline Java integration
plumbing. It is **inadequate** for cross-agent transfer, environmental history, temporal
retention, multi-agent coordination, and consequential utility of shared information, and its
single-agent construct is weakened by synthetic exposure saturation and the absence of
independent causal pathways for most substrate features.

## 1. Capability matrix

| Intended hypothesis / capability | Current Phase 2 environment | Gap / why inadequate | Status |
|---|---|---|---|
| Single-agent combat benefit from UTD conditioning | Partially testable: B vs A/C on 80 held-out 2-D combat scenarios | Only activation-derived `exposure` affects dynamics/reward; exposure saturates at 1 (57.5% train, 58.9% held-out), lag-1 autocorr 0.996; memory/depth/baseline/structural resistance/presence/positions have no independent causal pathway; synthetic coupling is not Minecraft physics; invalid-action greedy collapse confounds comparison | **Limited / construct-invalid for a general UTD-benefit claim** |
| Policy uses substrate information | Testable: fixed-state zero/shuffle/ablation interventions | Already demonstrated for substrate slice, but dominated by structural resistance/presence/activation and not memory/history; sensitivity ≠ useful extraction | **Adequate for input-sensitivity diagnostic only** |
| Cross-agent information transfer (Agent A changes shared Java substrate; Agent B independently observes and decides) | **Not supported** | Only one skeleton vs target; substrate observations come from pre-generated static trace banks. There is no runtime Agent A action→production substrate→Agent B observation loop, no shared objective, no private-information separation; Python never evolves UTD state | **Not testable** |
| Environmental history / temporal retention | **Not supported** | Trace banks are exogenous fixed sequences; memory/field-depth/baseline carry negligible policy use and near-zero incremental predictive value for future exposure; no agent-leaves-inactive/time-gap sequence, no cleared/shuffled history controls, no causal outcome dependence on earlier events beyond current exposure | **Not testable** |
| Multi-agent coordination without explicit communication | **Not supported** | Single agent only; no multiple independent agents, no shared substrate coupling between agents' observations/actions, no collective reward, no coordination/non-coordination controls | **Not testable** |
| Consequential utility of shared information | **Not supported** | No shared information is produced by another agent and consumed for a consequential collective decision; current interventions only remove/shuffle a static trace feature for a single agent | **Not testable** |
| Java-authoritative integration and parity | Supported headlessly | `Phase2CausalIntegrationTest` proves one production-path causal chain and controller validation; this is subsystem integration, not policy benefit or live gameplay | **Adequate for integration/plumbing tests** |
| Minecraft live behavior / transfer | **Not supported by design** | No Minecraft client/server/world/entity/projectile/vanilla AI/terrain/save-load; headless 2-D approximation omits Minecraft mechanics and samples vanilla arbitration probabilistically | **Requires live validation** |

## 2. What the current environment can test

1. **Immediate substrate-conditioned behavior:** fixed-state counterfactuals, action changes
   under zeroed/shuffled substrate, and response to activation-defined exposure regimes.
2. **Limited single-agent combat performance:** holding scenarios/seeds matched, one can
   compare A/B/C/D in the 2-D headless curriculum, with the explicit caveat that the result is
   about this synthetic environment, not Minecraft or general UTD value.
3. **Java-to-Python contract fidelity:** schema/dimension/normalization/masking, reference
   inference parity, Java parity, and deterministic trace generation through the real Java
   `ChunkTensionData.integrateAllSubstrateStates` + `MinecraftObservationAdapter` path.
4. **Java subsystem causal integration:** headless test showing zombie contribution through the
   production impulse seam changes published substrate, observation, policy request, controller
   validation/telemetry, and subsequent observed state.
5. **Deployment pathology detection:** greedy-vs-stochastic mismatch, invalid-action/blocked
   rates, LOS violations, catastrophic episodes, and feature-ablation sensitivity.

It cannot test whether UTD information provides useful history, transferable information from
another agent, or coordination value, because none of those mechanisms exist in Phase 2.

## 3. Missing environmental mechanisms required for Experiments B–D

All of the following must preserve the Java production substrate as authoritative. No Python
parallel UTD implementation is permitted. New trace/observation generation must go through
the existing production integration/publication path and be equivalence-tested.

### 3.1 Runtime Java-authoritative multi-agent substrate loop

Current trace banks are pre-generated before training/evaluation and do not respond to agent
actions. Required mechanism:

- A headless Java harness that owns real `ChunkTensionData` instances and, per decision/tick,
  applies each agent's substrate contribution through an **existing production seam**
  (e.g., `ZombieSubstrateContributionService.applyCounts(...)` or the documented production
  contribution/actuator path that calls `ChunkTensionData.addInstantaneousImpulse`), then
  calls real `ChunkTensionData.integrateAllSubstrateStates(...)` and publishes the snapshot.
- Observation extraction via the real `MinecraftObservationAdapter.sample(...)` (or a new
  versioned adapter contract that wraps it); Python must receive serialized published
  observations only, never compute UTD state.
- Deterministic reset/step/seed semantics and a versioned JSON-lines or batch protocol so
  Python policies can run multiple independent agents against the same Java state without
  sharing hidden agent state directly.
- Explicit distinction between: (a) environment/substrate state **absent** (no A
  contribution), (b) observation **cleared** (B sees zeroed/masked substrate), (c)
  observation **shuffled/mismatched**, (d) observation **irrelevant** (constant/orthogonal
  features), and (e) dynamic **decoupled** controls. These must be implemented and labeled
  rather than conflated.

### 3.2 Multiple causal substrate channels and non-saturating exposure

Current environment couples only activation-derived `exposure` to dynamics. Required:

- A pre-registered, documented synthetic-to-combat/history mapping in which at least one
  persistent substrate quantity relevant to the task (e.g., memory/field-depth/baseline or
  structural resistance via an explicitly stated headless mechanic) has a causal pathway to
  future opportunities, consequences, or reward—not merely an input feature.
- Calibration so exposure/features are not pinned at bounds for the majority of steps.
  Pre-registered target: no single regime/feature value exceeds, for example, 25% of
  decision steps in train or held-out banks where the mapping expects graded values; verify
  distribution in train/dev/held-out and report any deviation before training.
- Ensure the causal mechanism is fixed by design before any policy training and is not
  tuned to make UTD-conditioned policies look better. Include unit tests that counterfactually
  perturb each claimed causal channel and verify the intended effect on dynamics/outcome.
- Preserve current Phase 2 trace banks/environment byte-identically; create a new versioned
  Phase 3 environment contract rather than changing Phase 2 semantics.

### 3.3 Shared-info / cross-agent task structure

Required for Experiment B and D:

- Two or more independently parameterized agents (separate models/checkpoints, separate
  observation histories, no direct message passing or private-state sharing). Agent A's
  actions must change the shared Java substrate through the actual production pathway;
  Agent B/others independently observe the resulting published substrate plus their own
  ordinary observations.
- A **collective objective** that depends on both/ all agents' outcomes (e.g., shared
  episode reward/team success with a defined aggregation), and matched scenarios where
  Agent A's contribution is consequential for B's task.
- Controls that isolate the UTD-mediated pathway while holding external conditions fixed:
  shared UTD; ordinary/no-substrate observations; A contribution disabled; B observation
  cleared; B observation shuffled; B observation irrelevant; and (for D) a common-external-
  state/no-UTD baseline to separate genuine coordination from coincidental simultaneous
  responses.
- No hidden communication: evaluate/log whether Agent B's behavior depends on Agent A's
  contribution through the shared substrate, not through shared tensors, IDs, or direct
  action feeds.

### 3.4 History/retention task structure

Required for Experiment C:

- Explicit sequence: Agent A produces an environmental trace/contribution → A leaves or
  becomes inactive → defined time passes (real Java integration/tick advancement, no A
  action) → Agent B independently observes published substrate → B makes a consequential
  decision whose outcome depends on the retained information.
- Retention intervals pre-registered (e.g., 0, 5, 10, 20, 40, 80, 160 steps/ticks), plus
  cleared, shuffled, ordinary-observation, and irrelevant-history controls; measure whether
  longer retention is actually better or worse (do not assume monotonic improvement).
- Need mechanisms where the past state is not fully encoded by the current combat
  observation, so retrieval/retention is distinguishable from reacting to current activation.

### 3.5 Anti-pathology and evaluation instrumentation

Required in the new environment/training harness to avoid repeating Phase 2 defects:

- Log stochastic training and deterministic greedy development metrics separately; never
  use stochastic training return as the only progress/deployment metric.
- Track requested vs effective actions, blocked reasons, FIRE-without-LOS rate, catastrophic
  negative episodes, timeout/death rates per condition and seed.
- Pre-register valid-action masking/action shielding as a policy-side, versioned control or
  primary safeguard (contract validation itself remains unchanged) so comparison tests
  information use rather than invalid-action traps; report both masked and unmasked results
  if both are run.
- Keep training, development, and held-out trace/scenario banks separate with hashes and
  seeds; freeze models before held-out evaluation.

## 4. What ultimately requires live Minecraft

Headless simulation—even with the improved Phase 3 mechanisms—cannot establish:

- Actual Minecraft skeleton/target/player behavior, real arrow/projectile physics, hit
  timing, damage, knockback, armor/enchantments/difficulty, bow charge, and cooldowns.
- Real vanilla AI/goal arbitration, navigation/pathfinding, terrain/chunk loading, line-of-
  sight occlusion by real blocks, entity lifecycle, and save/load behavior.
- Live multi-agent interactions among actual mobs/players and real production systems
  (other mobs/players contributing to shared substrate, server tick timing, chunk unloading/
  reloading, concurrency, stale observations, network latency in multiplayer).
- Consequential in-game collective outcomes, safety/fail-closed behavior under live load,
  and external validity/transfer to real gameplay.

Therefore any claim of Minecraft benefit or readiness must remain **`REQUIRES LIVE
VALIDATION`** until a separately authorized live protocol is run. Headless Phase 3 results
can only be **`HEADLESS-VALIDATED`** / **`EMPIRICALLY SUPPORTED`** for the headless research
environment and must never be presented as live Minecraft evidence.

## 5. Required additional mechanisms summary

| Area | Current Phase 2 | Needed before Phase 3 experiments |
|---|---|---|
| Substrate state ownership | Java pre-generated static traces | Java-authoritative runtime loop with deterministic reset/step and production contribution seam |
| Causal feature pathways | Activation only → exposure | Pre-registered multi-channel causal pathways including persistent/history-relevant substrate state; calibrated non-saturated distributions |
| Agents | One skeleton vs target | ≥2 independent agents with separate policies/observations and shared Java substrate; collective objective |
| History/retention | None | Agent A produce → leave → wait → Agent B decide; retention intervals + cleared/shuffled/irrelevant controls |
| Coordination | None | Multi-agent task and coordination dependency controls separate from common external state |
| Action safety | Validation fallback only | Greedy dev logging + optional versioned action masking/robustness controls; blocked/invalid telemetry |
| Evidence separation | Phase 2 docs partly separate claims | Explicit classifications `IMPLEMENTED`, `TESTED`, `HEADLESS-VALIDATED`, `EMPIRICALLY SUPPORTED`, `NOT ESTABLISHED`, `REQUIRES LIVE VALIDATION` in all Phase 3 reports |

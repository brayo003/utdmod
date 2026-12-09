# PHASE_AGENT_INVESTIGATION_SPEC.md

**Project:** SXC-IGC / UTD
**Workstream:** UTD Agent Investigation — Stage C (Behavioural Effect)
**Status:** DRAFT — NOT AUTHORIZED
**Execution authorization:** NOT AUTHORIZED
**Prerequisite:** Stage B ([PHASE_AGENT_INTEGRATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INTEGRATION_SPEC.md), FROZEN Rev 2.1) must be executed and passed first.
**Target milestone:** Stage C — a controlled investigation of whether UTD substrate exposure changes learned agent behaviour.

> **This document designs an experiment; it runs nothing.** No PPO training, no agent execution, no
> substrate trajectory, and no observation-contract change is authorized by this draft. Stage C training
> requires its own separate, explicit authorization after this specification is frozen.

**Revision log**

- **Rev 1** — initial draft. Defines the Stage C scientific objective, conditions A/B/C, observation
  contracts, PPO configuration, budgets, measurements, ablations, statistics, reproducibility, and the
  behavioural-vs-causal separation. All numeric proposals are marked provisional until freeze.
- **Rev 2** — resolves **D-1** (Condition A realised via `resource_only`) and **D-4** (Condition C's
  observation contract authored in parallel as `PHASE_AGENT_CONDITION_C_OBSERVATION_SPEC.md`; C execution
  deferred until the A↔B investigation completes and is separately authorized). Also corrects the §3.1
  description of Condition A: `resource_only` retains the normalised resource for the agent's own cell
  **and its 4 von Neumann neighbours**, not the own cell alone. D-2, D-3 and D-5 remain open.
- **Rev 3** — resolves **D-2** (statistical design), **D-3** (experimental configuration) and **D-5**
  (evaluation protocol). These resolutions are **proposed, not frozen**. Condition C's decisions C-1…C-5
  remain open and are owned by the separate Condition C design track.
- **Rev 4** — applies the owner's review corrections to Rev 3. **D-2:** run-level bootstrap for the
  seed-noise floor; added a paired permutation test; evaluation variability estimated, not assumed to
  cancel; `m_TV = 0.05` retained provisionally; a prospective power-analysis requirement added.
  **D-3:** primary grid `(32,32)` (`(16,16)` secondary); 8 feasible / 10 preferred / power-based final;
  explicit numeric parameter pinning (values + source hashes). **D-5:** marginal TV primary with
  state-conditioned behaviour secondary. **Ablations:** `M`-ablation scoped to `M`; sham permutation
  defined; sealed channel reclassified as a dynamical intervention.
- **Rev 5** — corrects a **mathematically invalid inferential procedure** and completes the statistical
  design. **Critical correction A:** the Rev 4 §8.4 permutation test was **degenerate** — it permuted A/B
  labels but the statistic `TV(P_s^A, P_s^B)` is **symmetric** (`TV(P_s^A,P_s^B) = TV(P_s^B,P_s^A)`), so it
  was invariant under every swap. It is **removed**. The primary estimand is now an explicit, documented
  choice: the **systematic condition-level action-distribution shift** `T_shift = ½·Σ_a |Δ̄(a)|`,
  `Δ̄(a) = (1/N)Σ_s (P_s^B(a) − P_s^A(a))`, tested by a **paired sign-flip permutation test** (which is
  *not* invariant). The **mean per-run displacement** `D_mean = (1/N)Σ_s TV(P_s^A,P_s^B)` is retained as a
  **secondary magnitude** measurement, with a directional-cancellation caveat. **Critical correction B:**
  H3 is rebuilt as an explicit **equivalence** framework with **separate hypotheses H3a** (`M`-field),
  **H3b** (spatial-organization/sham), and **H3c** (the A-vs-B primary exposure contrast, *not* a collapse);
  "failure to reject" is no longer treated as equivalence. **Critical correction C:** H1 verdict rules are
  separated from secondary learning-curve diagnostics, with four explicit reporting states. **Critical
  correction D:** `m_TV` remains provisional and is now an explicit **freeze blocker**. **Critical
  correction E:** a complete prospective **power-analysis procedure** is added. **Critical correction F:**
  the **sham permutation** is fully specified. **Critical correction G:** the **state-conditioned analysis**
  is fully specified with a cross-condition-shared discretisation. The confirmatory family, cross-references,
  and open-item register are reconciled.

---

## 0. Position in the roadmap

| Stage | Question | Status |
|---|---|---|
| **B** — Integration | Can the Python agent environment reproducibly initialize the frozen substrate, receive observations, submit actions, trigger transitions, receive rewards, and reproduce a trajectory? | Spec **FROZEN** (Rev 2.1); execution unauthorized |
| **C** — Behavioural effect *(this document)* | Does UTD substrate exposure change **learned behaviour**? | DRAFT — not authorized |
| **D** — Causal utility | Do any behavioural differences produce a **causal performance benefit**? | Not yet specified |

Stage C establishes behavioural evidence only. It does **not** establish utility, which is Stage D. This
separation is mandatory and is restated in §10.

---

## 1. Scientific objective and hypotheses

### 1.1 Research question

Does the information carried by the UTD substrate, when exposed to a learning agent through its
observation, change the agent's **learned behaviour** relative to a conventional-task baseline — under
matched task, action space, reward, network, and training budget?

This question is about **behaviour**, not performance. Performance is deferred to Stage D.

### 1.2 Behavioural estimands (definitional)

Two scientifically distinct behavioural quantities are used; they must not be conflated.

- **Quantity 1 — systematic condition-level action-distribution shift.** For each independent training
  seed `s`, define the six-dimensional signed difference `Δ_s(a) = P_s^B(a) − P_s^A(a)`, its mean
  `Δ̄(a) = (1/N) Σ_s Δ_s(a)`, and

  ```text
  T_shift = ½ · Σ_a | Δ̄(a) |
  ```

  i.e. the total-variation distance between the two conditions' **mean** action distributions. `T_shift`
  measures a **reproducible, directional** shift of behaviour at the condition level.

- **Quantity 2 — mean per-run behavioural displacement.** With `d_s = TV(P_s^A, P_s^B)` the per-seed
  displacement, define

  ```text
  D_mean = (1/N) Σ_s d_s
  ```

  the average **magnitude** of behavioural displacement across paired runs, irrespective of direction.

These differ materially. Large per-run displacements can **cancel directionally** in `Δ̄` (so `T_shift` may
be small while `D_mean` is large); conversely a small but **consistent directional** shift can make
`T_shift` detectable while `D_mean` is unremarkable. `T_shift` and `D_mean` answer different questions.

### 1.3 Primary estimand selection (explicit and justified)

**The confirmatory primary estimand is `T_shift` (Quantity 1).** Justification: the research question and
H1 ask whether exposure produces a **change in the learned action distribution** — a systematic,
reproducible condition-level effect. `T_shift` is exactly that quantity, and it admits a **mathematically
valid** paired inferential test (the sign-flip permutation, §8.4), which is **not invariant** under the
permutation because `|Σ_s ε_s Δ_s(a)| ≠ |Σ_s Δ_s(a)|` in general.

`D_mean` (Quantity 2) is retained as a **secondary magnitude measurement** (exploratory), reported with a
directional-cancellation caveat. It is **not** tested by A/B label swapping. If a future revision promotes
`D_mean` to primary, it must supply a valid nonnegative paired-distance inference procedure of its own and
must not reuse the sign-flip test as if it tested a magnitude.

The **same quantity (`T_shift`)** is used consistently in the hypothesis definitions, the inferential test,
the effect-size reporting, the confidence intervals, the minimum meaningful effect, the power analysis, and
the acceptance criteria.

### 1.4 Hypotheses and falsifiable predictions

- **H1 — primary exposure contrast (confirmatory).** Exposing the 32-dimensional UTD fields (Condition B)
  changes the learned action distribution relative to the baseline (Condition A).
  - *Primary statistic:* `T_shift(A, B)`.
  - *Prediction:* `T_shift` is significant under the paired sign-flip permutation (§8.4) after multiplicity
    correction, **and** the point estimate meets the minimum meaningful effect (§8.6).
  - *Falsified if:* the permutation test does not reject.
- **H2 — extended-channel effect (Condition C; disabled).** An independently justified extended
  observation (Condition C, §3.3) changes learned behaviour beyond Condition B.
  - *Prediction:* `T_shift(B, C)` exceeds the floor by the margin `m_TV`.
  - *Note:* **contingent on Condition C's contract being frozen and separately authorized.** H2 is **never**
    part of the primary A/B confirmatory family (§8.1) and is disabled until then.
- **H3 — ablation-specific contributions (confirmatory; equivalence).** See §7.2. `H3` is **not** a single
  vague "collapse" claim; it is decomposed into:
  - **H3a** — `M`-field-specific contribution: equivalence of {B, M-ablation}.
  - **H3b** — spatial-organization contribution: equivalence of {B, sham}.
  - **H3c** — the A-versus-B **primary exposure contrast**. H3c **is** H1 and is **not** an ablation
    collapse; "collapse" language is not applied to B-versus-A.

### 1.5 Explicit non-claims

Stage C does **not** claim, and must not be reported as claiming: improved task performance; causal
utility; that UTD carries exploit-able historical information; N2 non-separability; N3 historical
exploitation; or superiority over a conventional environment. It does **not** test agent-level
reconstruction of hidden accumulators. A **"not detected"** H1 verdict is **not** proof that UTD carries no
usable information (§1.6).

### 1.6 Known structural caveat (must be stated in any result)

Per the **Readout-Redundancy Theorem** (Phase-9 audit), the current **local, Markov** 32-dimensional
observation is aligned with exactly the class that **cannot** express the substrate's non-local/history
structure. A **null result for H1 is therefore a valid and expected possible outcome** and does **not**
evidence "UTD has no usable information"; it **localises** the question to the extended channel
(Condition C). *Scope note:* this caveat asserts an **alignment/expressiveness** limitation of the local
observation class; it does **not** assert that any specific substrate quantity is or is not exploitable, and
it is stated no more strongly than the cited audit establishes.

---

## 2. Experimental conditions and boundaries

Three conditions; only the **observation** differs. Task, action space, reward, transition dynamics,
network, optimizer, and budget are held identical.

| Condition | Agent information | Realised via | Research purpose |
|---|---|---|---|
| **A — Baseline** | Conventional task information only | Existing masking mode `resource_only` (normalised resource for self + 4 neighbours + position; all substrate field entries zeroed) — **D-1 resolved** | Establish baseline learning |
| **B — UTD local** | Existing 32-dimensional UTD observation | Existing masking mode `full` | Primary exposure condition |
| **C — Extended UTD** | Additional, separately specified substrate information | Parallel draft spec `PHASE_AGENT_CONDITION_C_OBSERVATION_SPEC.md` — **D-4 resolved: spec now, execution deferred** | Test whether extra field/historical information changes behaviour |

### 2.1 Explicit boundaries

- The **frozen substrate is not modified** in any condition. Conditions differ only in **observation masking**.
- Condition **B** uses the **existing 32-dimensional observation** unchanged
  ([faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py), `obs_mode="full"`).
- The **reward function is identical** across all conditions (the env masks the observation only, never
  the reward) so that any behavioural difference is attributable to **information**, not a changed objective.
- **Condition A** uses `resource_only` as the conventional-information baseline. *(**D-1 resolved:** reuse
  `resource_only`; a no-substrate variant is rejected because it would break the matched-dimension control —
  A and B differ only in the five substrate fields.)*
- **Condition C** is not authorized and is not defined in this document (§3.3).

---

## 3. Observation contracts

### 3.1 Condition A — conventional task information

- 32-dimensional vector with all substrate field entries (`A,M,D,B,S`) zeroed **in every block** (the
  agent's own cell and all 4 von Neumann neighbours); retains the normalised harness `resource` in each
  block plus the 2 positional entries. (Verified against `resource_only` in
  [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py).)
- Recorded precisely in the execution manifest (field order per the frozen Stage B contract).
- No substrate present-state field and no accumulator is exposed.

### 3.2 Condition B — existing UTD local observation

- The **frozen 32-dimensional observation** exactly as specified in Stage B §3.1:
  `[A, M, D, B, S, Resource]` + 4 von-Neumann neighbours × 6 + 2 positional.
- Boundary neighbour blocks are **structural zero padding** (Stage B §3.3, M-4).
- The six hidden accumulators remain **excluded**.

### 3.3 Condition C — extended UTD observation *(requires its own contract; not authorized here)*

Condition C **must not** be implemented by casually exposing all six hidden accumulators. Its observation
contract, dimensionality, encoding, and experimental justification require a **separate, independently
reviewed specification** ([PHASE_AGENT_CONDITION_C_OBSERVATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_CONDITION_C_OBSERVATION_SPEC.md))
before any Stage C run uses it. Candidate channels, each requiring explicit justification and a declared
dimensionality:

1. **Extended-radius (non-local) spatial readout** — neighbourhood information within a declared radius
   `r > 1`, encoded deterministically.
2. **A single justified historical accumulator** — e.g. `stabilityTimerSeconds`, justified by the N1-D
   line of work; if used, it must be a *single* named accumulator with a stated information hypothesis,
   not a bundle.
3. **A structured joint-field readout** — an N2-like non-separable readout of ≥2 fields.

Requirements for the C contract: declared dimensionality; declared encoding; an information hypothesis
that predicts a *different* receiver response for identical aggregate conditions but different
spatial/temporal structure (the project's Non-Redundant Acceptance Criterion); and a matching ablation.
Until that contract is frozen, **Condition C is disabled** and the Stage C core is the A↔B contrast only.

**[D-4 resolved — parallel specification, deferred execution.]** Per owner decision, the Condition C
observation contract is developed in parallel as the linked draft, under these constraints: developed
**independently**; **explicit justification required under the NRAC**; the six hidden accumulators must
**not** be exposed ad hoc; the **frozen substrate must not be modified**; the **A/B investigation completes
first** and its results establish the training and measurement pipeline and the seed-noise-floor
infrastructure; Condition C is **evaluated only after reviewing those results**; and Condition C
**execution requires separate authorization**.

---

## 4. PPO architecture, hyperparameters, training configuration

Reuse the existing custom PPO stack, unmodified:
[ppo_architecture.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/MARL_LEARNING/ppo_architecture.py)
(`PPODiscreteActor`, `PPOCritic`, `PPOAgent`, `RolloutBuffer`).

| Item | Value *(provisional)* | Note |
|---|---|---|
| Policy/critic | `PPODiscreteActor` / `PPOCritic` | Reuse as-is |
| `observation_dim` | `32` (A, B); C = per its frozen contract | **Must equal the observation dimension** so no lossy `Linear(32,·)` projection is engaged |
| `hidden_dim` | `64` (library default) | Pinned: the critic's second layer is hard-wired to `64`, so `hidden_dim = 64` is required for shape compatibility |
| `n_actions` | `6` | HARVEST/REST/MOVE_N/S/E/W |
| Optimizer | Adam, `lr = 3e-4` | Separate actor/critic optimizers |
| `gamma` | `0.99` | Discount (must match the value set in `RolloutBuffer`) |
| `lam` | `0.95` | GAE |
| `clip_epsilon` | `0.2` | PPO clip |
| `entropy_coeff` | `0.01` | Exploration |
| `value_coeff` | `0.5` | Critic weight |
| `grad_clip` | `0.5` | Gradient norm clip |
| Advantage estimator | `gae` | `RolloutBuffer(estimator="gae")` |
| Update epochs / minibatch | `4 / 128` | Per update |
| Advantage normalization | enabled | Standard PPO stabilization |
| Device | CPU | 4 logical CPUs / 7.6 GiB RAM (audit §4) |

**Verified interface facts.** `PPODiscreteActor(observation_dim=6, hidden_dim=64, n_actions=6)` and
`PPOCritic(observation_dim=6, hidden_dim=64)` apply `self.input_projection = nn.Linear(32, observation_dim)`
**only when** `observation_dim < 32`; therefore setting `observation_dim = 32` reads all 32 features without
a lossy projection. `PPOAgent.select_action(observation, deterministic=False)` samples unless
`deterministic=True`; §5.2 requires the two modes to be reported separately.

Agent integration must call the frozen interfaces; no new action semantics, no reward change, no
observation-contract expansion beyond Condition C's separately frozen contract. These PPO hyperparameters
are **held identical across A and B** (§5).

---

## 5. Training configuration, budgets, seeds, repetitions  (D-3)

All Stage C A/B runs share one configuration; **only `obs_mode` differs** (`full` for B, `resource_only`
for A). The following are **pinned**:

| Item | Value |
|---|---|
| Grid size | **`(32, 32)` primary.** `(16, 16)` is retained only as a **secondary comparability condition** and must not replace the primary grid. |
| Agent count `n_agents` | `2` |
| Episode length `max_steps` | `500` |
| Observation dimension | `32` (A and B) |
| Training budget | `100,000` environment steps (= 200 episodes × 500) — **fixed, identical across A and B** |
| Stopping criterion | none other than the fixed budget — **no early stopping and no performance-based selection** (avoids selective bias) |
| Training seed set `S` | `{0,1,2,3,4,5,6,7}` (8 runs per arm), **paired across A/B by seed** — feasibility minimum (see below) |
| Device | CPU |

**Grid rationale.** The primary grid is `(32, 32)`, not `(16, 16)`, to reduce the proportion of the domain
directly influenced by boundary conditions and to provide a larger spatial domain for investigating
field-dependent behaviour. This is a **proposed experimental choice, not a validated claim**; `(16, 16)`
remains a secondary comparability condition.

- **Identical-configuration requirement.** Every row above (except `obs_mode`) must be byte-identical
  between A and B; the manifest records both. A difference in any row invalidates the contrast.
- **Independent repetitions (power-based sample size).** The **independent experimental unit is a trained
  run (seed)**. Steps, episodes, cells, and repeated observations within a trajectory are **not**
  independent and must never be counted as replications.
  - `8` independent paired seeds is the **minimum feasibility threshold** and `10` the **preferred initial
    target**; both are **planning references only** and **neither is statistically sufficient** without the
    power analysis (§8.7).
  - The **final confirmatory sample size `N` is fixed by the prospective power analysis** (§8.7) **before**
    confirmatory data generation.
  - **No silent expansion:** `N` must **not** be enlarged after observing the confirmatory result.
- **Determinism controls.** Record `torch`/`numpy` versions and seeds; the environment has no internal RNG
  (Stage B §6).

### 5.1 Pinned numeric parameter values  (D-3, reproducibility)

"Frozen defaults" is an insufficient record. The actual numeric values and source hashes are pinned below;
every value is **identical across A and B**.

**Substrate** — [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py),
sha256 `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5`. `JParams` values:

| Group | Parameters |
|---|---|
| Transport / activation | `v2TransportGain=0.08`, `v2MemoryInfluence=2.0`, `v2MemoryEffectK=0.1`, `v3DepthTransportGain=0.20`, `v3DistanceDecay=1.0`, `v3FieldDepthRadius=0.0`, `v3FieldDepthEffectK=0.1`, `v3DepthGradientGain=0.12` |
| Memory | `memoryFormationGain=0.02`, `memoryMaximum=2.0`, `memoryFormationThreshold=0.012`, `memoryDiffusionGain=0.002`, `memoryDepthRetentionGain=0.8`, `memoryDecayRate=0.0002`, `memoryQualificationSeconds=10.0`, `memoryFormationRampSeconds=5.0` |
| Depth | `depthMaximum=2.0`, `depthCapacityFromMemory=1.0`, `depthErosionGain=0.03`, `v3FieldDepthDecay=0.00002`, `v3FieldDepthDiffusionGain=0.0002`, `depthSelfDamping=0.0001` |
| Clamp | `v2ClampMax=4.0` |
| Structural resistance | `sResistanceRho=0.60`, `sNeutral=0.5`, `sBuildGain=0.0015`, `sImpulseGain=12.0`, `sImpulseThreshold=0.060`, `sBurstGain=1.5`, `sBurstRateThreshold=0.04`, `sBurstEwmaTauSeconds=5.0`, `sStabilityQualificationSeconds=120.0`, `sStabilityRampSeconds=180.0`, `sStableActivationMin=0.08`, `sStableActivationMax=1.0`, `sStableMemoryMin=0.03`, `sStableDepthMin=0.05` |
| Integration cadence | `INTEGRATION_DT_SECONDS=0.25`; derived `sRecenterRate = 1/(6·3600/0.25) ≈ 1.157407e-05` |
| Exposures | `activationExposureTauSeconds=30.0`, `flowExposureTauSeconds=20.0` |
| Depth ledger | `depthLedgerActivationGain=0.00020`, `depthLedgerMemoryGain=0.00005`, `depthLedgerFlowGain=0.00010`, `depthLedgerOrganizationGain=0.0020`, `depthLedgerBaselineGain=0.00005`, `depthLedgerAspectGain=0.00008`, `depthLedgerExtentGain=1.5e-4`, `extentK=10000.0` |
| Aspect | `aspectSusceptibilityGain=0.05`, `baselineAspectHistoryWeight=0.15` |
| Baseline local / regional | `baselineLocalDriveGain=0.02`, `baselineLocalActivationWeight=0.25`, `baselineLocalMemoryWeight=0.45`, `baselineLocalDepthWeight=0.30`, `baselineRegionalPullRate=0.002`, `baselineSelfDamping=0.01`, `v2BaselineRelaxation=0.0005`, `baselineRegionRadius=1` |
| AWE-3 | `substrateEcologicalStructuralResistanceEnabled=False` |

**Harness** — [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py),
sha256 `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377`. Constructor defaults:

| Parameter | Value |
|---|---|
| `impulse_magnitude` | `0.037` |
| `reward_resource` | `1.0` |
| `reward_degradation` | `-0.5` |
| `reward_recovery` | `0.3` |
| `reward_survival` | `0.01` |
| `initial_resource` | `100.0` |
| `resource_regen_rate` | `0.02` |
| `harvest_yield` | `10.0` |

**Agent** — [ppo_architecture.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/MARL_LEARNING/ppo_architecture.py),
sha256 `24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9`.

> These source hashes are the **frozen reference identities**; the execution manifest must re-verify them
> before any run, and a mismatch halts the run (Stage B §8). They were **re-verified during Rev 5
> preparation and matched**; no discrepancy was found.

### 5.2 Evaluation protocol  (D-5)

Evaluation is **frozen-policy**: after training, the policy is evaluated with **no further updates**.

- **Held-out evaluation seeds.** A fixed evaluation seed set `E = {1000,…,1049}` (≥ 50 episodes),
  **disjoint from the training seeds `S`**. The same `E` is used for every run in both conditions.
- **Modes.** Report **greedy** (deterministic argmax) and **sampled** (fixed evaluation seed) action
  selection **separately**; do not mix them into one distribution.
- **Per-run behavioural distribution.** For each run, aggregate the frozen policy's action frequency over
  the evaluation episodes into `P_run(a)` (6 categories). The **run**, not the step, is the unit.
- **Nested structure.** The evaluation data are nested: `training run → evaluation episode → time-step
  observations`. The **independent inferential unit is the training run**. Evaluation episodes may be
  **resampled within their own training run** to estimate within-run evaluation uncertainty, but they must
  **never** be counted as additional independent runs.
- **Separation of variability (estimated, not assumed to cancel).** Report **three separate estimates**:
  (i) **between-training-run variability** (spread across independent runs, bootstrapped over runs);
  (ii) **within-run evaluation variability** (spread due to finitely many evaluation episodes for a fixed
  run, bootstrapped over evaluation episodes within that run); and (iii) **paired A/B differences**
  (seed-matched). Sharing the evaluation seed set `E` can **reduce** the variance of the paired contrast
  through conditioning on common initial conditions, but it does **not guarantee cancellation**, because
  sampled policy actions, diverging trajectories, and different state-visitation can still introduce
  evaluation variance. The seed-noise floor (§8.3) is therefore interpreted with the evaluation component
  **measured and reported**, not assumed away.

---

## 6. Behavioural estimands, decision rules, and diagnostics  (D-5)

### 6.1 Primary estimand

The **primary confirmatory estimand is `T_shift`** (§1.2, Quantity 1): the total-variation distance between
the two conditions' **mean** six-category action distributions. It is reported with its full per-action
signed vector `Δ̄(a)` and a run-level confidence interval (§8.2). The primary metric is **not** return
(return is a Stage D object).

### 6.2 Secondary magnitude measurement

`D_mean` (§1.2, Quantity 2), the mean per-run displacement, is reported as a **secondary (exploratory)**
magnitude. Rationale for the caution: `D_mean` aggregates the **absolute** per-run displacement, so
**directional cancellation** is possible — large per-run differences in opposite directions can yield a
small `T_shift` while `D_mean` stays large, and vice-versa. `D_mean` therefore **cannot** substitute for
`T_shift` as the confirmatory quantity, and no confirmatory claim rests on it.

### 6.3 H1 decision rules (four explicit reporting states)

H1's verdict is determined **solely** by its preregistered primary estimand `T_shift` and the paired
sign-flip permutation (§8.4), after multiplicity correction (§8.1). The verdict is one of:

1. **Detected** — the permutation test rejects at the Holm-adjusted level **and** the `T_shift` point
   estimate is **≥** the minimum meaningful effect (§8.6).
2. **Detected but below meaningful threshold** — the permutation test rejects, but the estimate is
   **<** the minimum meaningful effect.
3. **Not detected** — the permutation test does not reject.
4. **Inconclusive** — a design requirement failed (e.g. `N < 8`, integrity check failed, or the power
   target was not met), so **no** verdict is asserted.

Secondary diagnostics (§6.5) are reported **in addition** and must **not** be used as additional
requirements that could reverse the primary H1 verdict. "Not detected" is **not** described as proof that
UTD carries no usable information (§1.6).

### 6.4 State-conditioned behavioural analysis  (Option A — fully specified, secondary)

The **marginal** action distribution `P(a)` measures action frequency across evaluation trajectories; it
does **not** fully characterise the **conditional** policy `P(a|s)`. The following fully specified,
**exploratory** analysis is added; **no confirmatory claim depends on it**.

- **State representation.** The agent's own-cell `resource_norm` and `(x, y)` position — the only
  observation dimensions that are **non-degenerate in both A and B** (Condition A zeroes all substrate
  fields, so a substrate-based state is undefined in A and would make A/B incomparable).
- **Included dimensions.** `resource_norm` (own cell) and `(x, y)` position only.
- **Discretisation (fixed, shared across conditions).** `resource_norm` into 5 fixed equal-width bins over
  `[0,1]`; `(x, y)` into a coarse `4×4` spatial grid. Bin edges/assignment are **fixed constants**, not
  fitted, and are **identical across A and B**.
- **Sparse / unobserved states.** Bins with fewer than a pre-registered minimum number of visits are
  reported as sparse and excluded from contrast; their fraction is reported.
- **Estimator.** Per run, per state-bin, the empirical action distribution over evaluation episodes.
- **Uncertainty.** Run-level bootstrap over runs (bins resampled within each run are **not** treated as
  independent runs).
- **Scope limitation.** Because substrate dimensions are zeroed in A, a **substrate-conditioned** analysis
  cannot be compared across A and B. Any within-B substrate-conditioned analysis is a **separate
  exploratory** item and is explicitly **not** part of this A/B contrast.
- The marginal and the state-conditioned analyses must be reported **separately** and **never conflated**.

### 6.5 Secondary diagnostics (do not affect the H1 verdict)

- Learning curves (return vs steps) per condition, with per-seed spread.
- Value-loss / actor-loss / approx-KL trajectories.
- Divergence onset (first step at which curves separate beyond the seed-noise band).

These are diagnostic only. They cannot convert a "not detected" primary result into "detected", nor the
reverse.

---

## 7. Ablations, equivalence hypotheses, and interventions

### 7.1 Intervention matrix

| Arm | Observation | Dynamics | Purpose | Status |
|---|---|---|---|---|
| **A** | `resource_only` | Frozen | Conventional baseline | Primary contrast |
| **B** | `full` local UTD (32-dim) | Frozen | Primary exposure condition | Primary contrast |
| **M-ablation** | `full` with the `M` entry zeroed in every block | Frozen | `M`-field-specific contribution | Observation ablation — confirmatory (H3a) |
| **Sham** | Precisely defined permuted UTD readout (§7.3) | Frozen | Spatial-organization contribution | Observation ablation — confirmatory (H3b) |
| **Sealed channel** | `full` | **Succession coupling disabled (modified)** | Separate dynamical intervention | **Separate experiment — not an observation ablation** |

- The **primary A/B contrast differs only in `obs_mode`**. No dynamical intervention is permitted inside it.
- Arms that cannot satisfy the same task, reward, dynamics, and training-budget constraints are classified
  as **separate experiments** (the sealed channel qualifies).
- A claimed ablation effect must not be attributed to an intervention that changes multiple unrelated
  aspects of the environment.

### 7.2 Ablation hypotheses and the equivalence framework

**Equivalence, not "failure to reject."** Rev 4 treated a non-significant difference, or a distance below
the descriptive seed-noise floor, as evidence of collapse. That is invalid: **failure to reject is not
equivalence.** Each ablation claim is therefore stated as an **equivalence** hypothesis with a
**pre-justified margin**.

**H3a — `M`-field-specific contribution.**
- *Arms:* B (`full`) vs M-ablation.
- *Estimand:* `T_shift(B, M-ablation)` (§1.2, applied to the two arms).
- *Equivalence null / alternative:* `H0: T_shift ≥ δ_a` (M contributes non-negligibly) vs
  `H1: T_shift < δ_a` (M's contribution is negligible).
- *Interpretation:* rejecting `H0` establishes that removing `M` does not change behaviour beyond `δ_a` —
  i.e. `M` is not the specific driver of the effect. `M`-ablation **cannot** establish anything about the
  joint five-field effect (`A,M,D,B,S`).

**H3b — Spatial-organization contribution.**
- *Arms:* B (`full`) vs Sham (§7.3).
- *Estimand:* `T_shift(B, Sham)`.
- *Equivalence null / alternative:* `H0: T_shift ≥ δ_b` vs `H1: T_shift < δ_b`.
- *Interpretation:* rejecting `H0` establishes that the **spatial organization** of the exposed fields does
  not change behaviour beyond `δ_b` beyond their marginals.

**H3c — Overall substrate-exposure contrast.**
- *Arms:* A vs B. This is the **primary exposure contrast** and is identical to **H1**; it is **not** an
  ablation and is **not** called a "collapse".

**Equivalence procedure (H3a, H3b).**
- Confirm equivalence iff the two-sided `(1 − 2α)` confidence interval for the estimand lies **entirely
  within** `(−δ, δ)` (equivalently, two one-sided tests, TOST, both reject at level `α`). The permutation
  machinery of §8.4 provides the p-values; a run-level bootstrap (§8.2) provides the interval.
- **Margins `δ_a, δ_b`** must be **scientifically justified and frozen before execution**. They are
  **not** automatically equal to the seed-noise floor (the floor is descriptive between-run variability,
  not a negligible-difference threshold). **Current status: δ_a and δ_b are unresolved freeze blockers**
  (§12); a candidate default is `δ = m_TV` (§8.6), pending justification.
- **Unit:** paired training seed. **Multiplicity:** within the confirmatory family (§8.1).
- **Outcomes.** Report **Equivalent / Not equivalent / Inconclusive**. An **Inconclusive** result (e.g. the
  interval contains `δ` while also containing 0) must **not** be reported as collapse. An underpowered or
  imprecise result is **Inconclusive**, never "collapse".

### 7.3 Sham permutation — reproducible construction

Objective (Rev 4): preserve field marginals while disrupting spatial relationships. Construction (Rev 5):
- **Fields permuted:** the five substrate fields `A, M, D, B, S` — **jointly**, with **one shared** cell
  permutation `π`, so each cell's joint field vector is moved intact. This preserves each field's marginal
  value multiset (exactly) **and** the cross-field joint distribution at the map level.
- **Domain:** the `w×h` grid of **in-grid** cells. The harness `resource` field is **not** permuted (it is
  the conventional-task quantity and must stay identical across arms).
- **Central vs neighbour cells:** the permutation is applied to the **field maps** before the observation is
  assembled, so the agent's own block and its neighbours all read **permuted** locations. Local
  neighbourhood structure is therefore disrupted by design.
- **Boundaries / zero padding:** `π` acts only on in-grid cells; out-of-bounds neighbours remain
  **structural zero padding** (Stage B §3.3). Padding is never permuted into a measurement.
- **Fixed across time:** one `π` per run, applied identically at **every** time-step and to **every** agent,
  for both training and evaluation.
- **Seed / recording:** `π` is generated from a single pre-registered integer seed and recorded; the same
  `π` is used for **all** sham-arm runs (a single fixed transform).
- **Marginals preserved / verified:** the per-field value multisets are preserved **exactly** by
  construction; verify by comparing per-field histograms (must match pre/post).
- **Disruption verified:** report spatial statistics (e.g. Moran's I / neighbour autocorrelation) of each
  field before and after `π`; they must show the spatial autocorrelation is destroyed.
- **OOD assessment:** because marginals and value ranges are preserved, no out-of-range values are
  introduced; assess by confirming per-field histograms match and the observation dimension/range is
  unchanged. Report any residual joint-structure OOD risk explicitly.
- **Dimension/range:** the `32`-dim layout and all value ranges are preserved.
- If this construction cannot be defended as an observation-only transform of the frozen dynamics, the
  sham arm is retained as an **unresolved design item** and H3b is not run.

### 7.4 Sealed channel (separate experiment)

Disabling succession coupling at the harness level potentially **changes the underlying dynamics**, so it
is **not** a pure observation-masking contrast. It is **removed from the primary A/B comparison** and from
the confirmatory family, classified as a **dynamical intervention requiring its own dedicated controls**,
and must not be used to attribute an A↔B effect. Any sealed-channel question is a **separate experiment**.

---

## 8. Statistical methodology, uncertainty, equivalence, power, acceptance

### 8.1 Unit, pairing, multiplicity

- **Unit = independent training run (seed).** Conditions are **paired by seed**. No step/cell/record/episode
  pseudo-replication.
- **Confirmatory family = {H1, H3a, H3b}.** Each member is a hypothesis with its own estimand, test, and
  acceptance rule:

  | Hypothesis | Estimand | Test | Alternative | Accept if | Adjustment |
  |---|---|---|---|---|---|
  | **H1** | `T_shift(A,B)` | paired sign-flip permutation | two-sided | p < Holm-adj α **and** ≥ min. effect | Holm–Bonferroni |
  | **H3a** | `T_shift(B, M-ablation)` | equivalence (TOST / CI-in-region) | two-sided | CI ⊂ `(−δ_a, δ_a)` | Holm–Bonferroni |
  | **H3b** | `T_shift(B, sham)` | equivalence (TOST / CI-in-region) | two-sided | CI ⊂ `(−δ_b, δ_b)` | Holm–Bonferroni |

  Apply **Holm–Bonferroni** across this family at family-wise `α = 0.05`. The family contains **every**
  confirmatory hypothesis; **no** family-wise error control is claimed over anything omitted from it.
- **H2 (Condition C) is excluded** from the A/B family and remains disabled (§3.3).
- **Exploratory results** (all secondary metrics, per-action breakdowns, `D_mean`, state-conditioned,
  learning diagnostics, the sealed channel) are reported with effect sizes and CIs but with **no**
  confirmatory claim and no correction.

### 8.2 Estimation and confidence intervals

- **Minimum independent runs:** `8` per arm is the **minimum feasibility threshold**; `10` is the
  **preferred initial target**; the **final confirmatory `N` is fixed by the prospective power analysis**
  (§8.7) **before** data generation. With `N < 8`, report as **Inconclusive** and assert **no** verdict.
  Do **not** enlarge `N` after observing an unfavourable result.
- **Bootstrap CIs over runs** (not records): `≥ 10,000` resamples of the **run index**; report percentile
  95% CIs on every effect statistic and on the seed-noise floor.

### 8.3 Seed-noise floor (descriptive, not a test or margin)

- **Definition.** A **descriptive** measure of within-condition behavioural variability: the distribution of
  the metric between two **independent runs of the same condition**. For each condition, compute
  `TV(P_i, P_j)` over all within-condition run pairs `i < j`, pooled across A and B **only if** pooling is
  justified (§ below).
- **Estimator (run-level bootstrap).** `floor = Q_{0.95}` of that distribution. Because run pairs are
  **not independent** (one run contributes to many pairwise distances), bootstrap the **independent runs
  first**, then **recompute the pairwise distances** within each bootstrap sample — **never** treat the
  pairwise distances as independent bootstrap units. Report the **uncertainty** of the floor estimate.
- **Pooling assessment.** A and B may have **different** variabilities; pooling is used **only** if a
  pre-registered variability comparison supports it. Otherwise report **condition-specific** floors.
  Never select whichever floor makes a result look more favourable.
- **Role.** The floor is an **effect-size reference only**. It is **not** a formal null distribution and
  **not** an equivalence margin. The formal tests are §8.4 (H1) and §8.5 (H3a/H3b). The paired A/B effect is
  reported **separately** from the floor.

### 8.4 Primary inferential test — paired sign-flip permutation (H1)

> **The Rev 4 A/B label-swap permutation is removed.** It was degenerate: the statistic
> `d_s = TV(P_s^A, P_s^B)` is **symmetric** in its arguments, so `TV(P_s^A,P_s^B) = TV(P_s^B,P_s^A)` under
> every swap, and the permutation distribution collapsed to the observed value. It is not preserved here in
> any form.

- **Statistic.** `T_shift = ½·Σ_a |Δ̄(a)|`, `Δ̄(a) = (1/N) Σ_s Δ_s(a)`, `Δ_s(a) = P_s^B(a) − P_s^A(a)`.
- **Unit.** The paired training seed `s`.
- **Null hypothesis.** `H0`: the per-seed signed difference vector `Δ_s` is symmetrically distributed about
  `0` — i.e. there is no **systematic** condition-level difference.
- **Exchangeability / sign-symmetry assumption.** Under `H0`, the sign of each `Δ_s` may be independently
  flipped (`Δ_s ↔ −Δ_s`) with equal probability. This holds when the paired A/B assignment is exchangeable
  within seed; it is weaker than a normality assumption. State explicitly in any result.
- **Permutation construction.** For `b = 1…M`, draw `ε_s ∈ {−1,+1}` i.i.d., set
  `Δ̄*_b(a) = (1/N) Σ_s ε_s Δ_s(a)`, and recompute `T*_b = ½·Σ_a |Δ̄*_b(a)|`.
- **Enumeration vs Monte Carlo.** For `N ≤ 15`, **enumerate all `2^N` sign vectors exactly**; otherwise use
  `≥ 10,000` Monte Carlo permutations with a **recorded RNG seed**.
- **p-value convention.** Two-sided via the symmetric `|·|` statistic; `p = (1 + #{b : T*_b ≥ T_obs}) /
  (1 + M)` (add-one finite-permutation correction).
- **Ties.** Use the `≥` convention (conservative) when `T*_b = T_obs`.
- **Alternative.** **Two-sided**, because the scientific question is whether behaviour **differs**, not the
  direction of any shift.
- **Non-invariance (why the null is non-degenerate).** Under a sign flip, `|Σ_s ε_s Δ_s(a)|` differs from
  `|Σ_s Δ_s(a)|` in general (the flipped mean changes whenever the per-seed differences are heterogeneous),
  so `T_shift` is **not invariant** and the permutation distribution is non-degenerate.
- **Multiplicity.** H1 belongs to the family of §8.1 and is multiplicity-corrected with it.

### 8.5 Equivalence test (H3a, H3b)

Uses the same unit and permutation machinery. For each ablation pair `(X,Y)`:
- **Estimand:** `T_shift(X,Y)`.
- **Margin:** `δ` (pre-justified, frozen) — `δ_a` for H3a, `δ_b` for H3b (§7.2).
- **H0:** `T_shift(X,Y) ≥ δ` (not equivalent). **H1:** `T_shift(X,Y) < δ` (equivalent).
- **Decision:** TOST via the sign-flip permutation at level `α`, equivalently the two-sided `(1−2α)` CI for
  `T_shift(X,Y)` lying entirely within `(−δ, δ)`.
- **Inconclusive:** if the interval overlaps both `0` and the boundary `δ`, report **Inconclusive** (not
  equivalence, not difference).

### 8.6 Minimum meaningful effect

- **`m_TV = 0.05`** — the provisional minimum meaningful `T_shift`, representing a five-percentage-point
  redistribution of action-probability mass on a 6-action distribution. It is **retained provisionally and
  is not validated**.
- **Justification requirement (freeze blocker).** Before freeze the document must **demonstrate why this
  magnitude is the appropriate minimum meaningful behavioural change for the primary estimand `T_shift`**,
  considering: the metric's interpretation; the six-action distribution; whether a 5-pp redistribution is
  behaviourally meaningful; the relationship of the threshold to (a) expected training-run variability and
  (b) the power analysis (§8.7). A threshold defined for one estimand **must not** be transferred to another
  (`D_mean`, if ever thresholded, needs its own justification).
- **No fabrication.** If existing evidence is insufficient (it currently is — no comparable pilot exists),
  the value stays **provisional** and is recorded as a **freeze blocker** (§12). The protocol must **not**
  authorize confirmatory data generation with an unapproved minimum meaningful effect.

### 8.7 Prospective power analysis and sample-size determination

A reproducible sample-size protocol, specified by the following elements (all **required** before
confirmatory execution):

1. **Final primary estimand.** `T_shift` (§1.2/§8.4).
2. **Valid inferential test.** Paired sign-flip permutation (§8.4).
3. **Family-wise level / multiplicity.** `α = 0.05` (two-sided), Holm–Bonferroni over `{H1, H3a, H3b}` (§8.1).
4. **Target power.** `0.80` (proposed).
5. **Minimum meaningful effect.** `m_TV` (§8.6) — **provisional / blocker**.
6. **Variability parameter.** The dispersion of the per-seed signed vector `Δ_s`, which governs the null
   scale of `T_shift` under sign-flips.
7. **Source / justification of the variability.** Must be **independent of the confirmatory result**.
   Permissible sources: (i) genuinely comparable existing pilot data; (ii) existing run-level data shown to
   represent the proposed design; (iii) a **separately authorized** feasibility study. **No such source
   currently exists → blocker.** Do not invent a pilot.
8. **Method.** Simulation-based power for the sign-flip test: hypothesize an effect of size `m_TV` and a
   `Δ_s` distribution from (6)/(7); Monte-Carlo the sign-flip test at candidate `N`; estimate the rejection
   rate; iterate `N`. An analytic approximation may be used as a cross-check.
9. **Resulting `N`.** The smallest `N` reaching the target power at `m_TV` under (6)/(7) — **unresolved**
   pending (6)/(7) (**blocker**).
10. **Feasibility.** `100,000` steps/run × 2 arms × `N` runs on CPU; the 8/10 figures are planning
    references only. If the required `N` exceeds feasible compute, the study is left **not ready for
    confirmatory execution**; power must **not** be quietly reduced nor the threshold changed.

The final confirmatory `N` is **fixed before** data generation, with **no** post-hoc expansion.

### 8.8 Acceptance criteria (Stage C)

- **SC-1** — A and B are byte-identical in every configuration row of §5 except `obs_mode`.
- **SC-2** — The seed-noise floor (§8.3) is estimated (run-level bootstrap) and reported **before** any
  effect claim, with its uncertainty and the pooling decision.
- **SC-3** — H1's verdict uses the **`T_shift`** primary estimand and the **paired sign-flip permutation**
  (§8.4), is multiplicity-corrected, and is reported in one of the four states of §6.3, with a run-level CI.
- **SC-4** — H3a and H3b are reported as **equivalence** outcomes (Equivalent / Not equivalent /
  Inconclusive) against pre-justified margins `δ_a, δ_b` (§7.2, §8.5); "failure to reject" is **never**
  reported as equivalence, and "collapse" is **never** claimed from a non-significant difference.
- **SC-5** — H2 (A/B↔C) is reported **only** if the Condition C contract is frozen and separately authorized.
- **SC-6** — **No causal-utility claim** is made (§10).
- **SC-7** — The confirmatory family `{H1, H3a, H3b}` and `m_TV` are **pre-registered** before data
  generation; Holm–Bonferroni is applied to the complete family; no post-hoc threshold tuning.
- **SC-8** — Confirmatory and exploratory results are reported **separately**; `D_mean` is reported with the
  directional-cancellation caveat; learning diagnostics do not alter the H1 verdict.
- **SC-9** — The **final confirmatory `N`** is justified by the prospective power analysis (§8.7), with a
  variability source independent of the confirmatory result; no post-hoc sample-size expansion.
- **SC-10** — The floor bootstrap is **run-level**; pairwise distances are **not** treated as independent
  observations (§8.3).
- **SC-11** — Evaluation variability is **estimated and reported**, not assumed to cancel (§5.2); greedy and
  sampled policies are analysed **separately**; the **state-conditioned** analysis (§6.4) is reported
  distinctly from the **marginal** `T_shift`.
- **SC-12** — The **sham permutation** is specified exactly as in §7.3 and its marginal-preservation and
  spatial-disruption are **verified** and reported.
- **SC-13** — The **sealed channel** is executed, if at all, only as a **separate** dynamical experiment
  with its own controls (§7.4), never inside the primary A/B contrast.
- **SC-14** — No confirmatory data generation occurs while `m_TV` (§8.6), the equivalence margins
  (§7.2), or the power analysis (§8.7) remain unresolved freeze blockers.

---

## 9. Reproducibility and artifact requirements

Each Stage C execution must produce a record containing:

1. Substrate SHA-256 (frozen reference) **and** the env/agent implementation identities.
2. Environment and agent implementation identity (path + SHA-256) and `torch`/`numpy` versions.
3. Condition definitions and the exact observation contract per condition (incl. C's frozen contract and
   the sham permutation's `π` seed).
4. Full training configuration (§4) and budgets/seeds (§5).
5. Per-run trajectories: returns, action frequencies, entropies, and relevant substrate state.
6. The **run-level** seed-noise floor computation (with uncertainty and pooling decision), the **paired
   sign-flip permutation** null distribution and **RNG seed**, the **equivalence** tests, and all distance
   metrics (`T_shift` primary; `D_mean` and state-conditioned secondary, reported separately).
7. Ablation configurations and results (including sham `π` and its preservation/disruption checks).
8. Statistical results: effect sizes, CIs, multiplicity-adjusted p-values, acceptance pass/fail.
9. The power-analysis inputs, assumptions, and resulting `N`.
10. Determinism checks and any deviations.

No missing value is silently treated as zero; structural padding is distinguished from measurements
(Stage B §3.3, M-4). Results must be reproducible from the recorded configuration and artifacts; two
independent implementations must reproduce the same inferential procedure from this document alone.

---

## 10. Separation of Stage C behavioural evidence and Stage D causal utility

- **Stage C** answers *"does behaviour change?"* Its sole acceptance object is the `T_shift` contrast vs its
  inferential test, with ablation equivalence. It is **silent on performance**.
- **Stage D** answers *"does the behavioural change produce a causal performance benefit?"* It requires
  baselines, controlled ablations, matched training, predefined performance metrics, replicated
  evaluations, and statistical evidence of benefit.
- A positive Stage C result is a **necessary but not sufficient** condition for Stage D. A positive
  Stage C result must **never** be reported as, or promoted to, a utility claim.

---

## 11. Governance and authorization boundaries

- **Stage B is the prerequisite.** Stage B's specification is **frozen**, but its execution is **not**
  authorized and **not** recorded as passed. Stage C training is not authorized until the frozen Stage B
  integration smoke test has been **executed and passed**.
- **This document does not authorize execution.** Stage C requires its own explicit authorization after
  this specification is frozen (mirroring Stage B §12).
- **Condition B uses the existing 32-dimensional observation**, unchanged.
- **Condition C requires an independently justified and documented observation contract** (§3.3) before
  any run uses it; casually exposing the six hidden accumulators is prohibited. Condition C remains a
  **separate design and authorization track**.
- **N1/N2/N3 are not prerequisites** for Stage C. N1-D remains inconclusive and does not block this
  transition. N3, if pursued, builds on the agent capability Stage C develops.
- **Minecraft / live-game integration** is out of scope.

### 11.1 Freeze sequence (proposed)

1. Review this specification.
2. Resolve the declared **freeze blockers** (§12): justify/freeze `m_TV`; justify/freeze `δ_a, δ_b`;
   complete the power analysis with a defensible variability source; confirm/close the sham construction.
3. Freeze the specification.
4. Obtain separate explicit authorization for Stage C training and execution.
5. Execute; review evidence; decide a Stage C verdict.

---

## 12. Open-item register and freeze blockers

**Resolved design decisions**

- **D-1 — RESOLVED.** Condition A realised via `resource_only` (§2, §3.1).
- **D-4 — RESOLVED (parallel specification, deferred execution).** (§3.3)

**Statistical/experimental items carried from D-2/D-3/D-5 (Rev 5 revisions)**

- **D-2 — REVISED (Rev 5).** Primary estimand `T_shift` with a **paired sign-flip permutation** (§8.4);
  the invalid Rev 4 label-swap permutation is **removed**; seed-noise floor is descriptive with a run-level
  bootstrap (§8.3); H3 rebuilt as equivalence (§7.2); the confirmatory family is `{H1, H3a, H3b}` with
  Holm–Bonferroni (§8.1); power analysis procedure added (§8.7).
- **D-3 — PRESERVED (Rev 4).** Grid `(32,32)` primary (`(16,16)` secondary), `n_agents = 2`,
  `max_steps = 500`, budget `100,000` fixed, no early stopping, seed set `{0..7}` (8 feasible / 10 preferred
  / power-based final), explicit numeric parameter pinning + source hashes (§5, §5.1). `hidden_dim = 64`
  pinned (§4).
- **D-5 — PRESERVED (Rev 4).** Held-out seeds `E = {1000..1049}`, frozen-policy evaluation, greedy/sampled
  separated, `T_shift` primary with state-conditioned behaviour secondary (§5.2, §6).

**Open freeze blockers (must be resolved before freeze)**

- **FB-1 — Minimum meaningful effect `m_TV`.** Value `0.05` is **provisional and unvalidated**. Required:
  a scientific justification for the primary estimand `T_shift` (§8.6). *Resolution owner: owner decision /
  evidence.*
- **FB-2 — Equivalence margins `δ_a`, `δ_b`.** **Undefined.** Required: justified, frozen margins for H3a
  and H3b (§7.2). *Resolution owner: owner decision / evidence.*
- **FB-3 — Power-analysis variability source.** **Unavailable.** Required: a defensible, confirmatory-
  independent variability estimate (or a separately authorized feasibility study) to fix `N` (§8.7).
- **FB-4 — Sham construction confirmation.** §7.3 specifies a construction; it must be confirmed defensible
  as an observation-only transform (else H3b is withheld).

**Condition C track (independent, unfrozen):** C-1…C-5 remain open in
[PHASE_AGENT_CONDITION_C_OBSERVATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_CONDITION_C_OBSERVATION_SPEC.md).

---

**End of specification draft (Rev 5).**

**Current status:** DRAFT — NOT AUTHORIZED. Rev 5 corrects the invalid Rev 4 permutation test and completes
the statistical design, but the specification is **not frozen**: freeze blockers **FB-1…FB-4** (§12)
remain open and require owner decisions and/or unavailable evidence. Condition C's C-1…C-5 remain open in
the separate design track. Stage B is frozen but **not passed**; Stage C training and execution are **not**
authorized.

# UTD-MARL Research Resumption — Findings Report

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Protocol:** the prompt in `/home/lenovo/Git/new_world/check.txt`, re-scoped by the owner to serve as the
**core protocol for handling anything that hinders the research** (not a divergence-hunting checklist).
**Authority:** the Java production substrate (`src/main/java/com/utdmod/tension/`) is the sole source of truth.
No Java production code was modified. No substrate coefficient, gate, threshold or equation was changed.

---

## Part 1 — "Replicate everything that is in Java, with zero divergence"  ✅ DONE

### What was built

- **[java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py)** — a line-by-line Python port of the Java production core:
  `ParameterSet → JParams`, `FieldDerivative → compute_unified`, `SubstrateState → State.apply_unified_field_step`,
  `SubstrateTransport → compute_incoming / compute_absolute_throughput`, `SpatialStencil → Stencil.from_neighbors`,
  `RegionalBaseline → moore_neighborhood_target`, `FieldStepContext → Ctx`, `ProductionEpochScheduler → Grid.integrate`.
- **[java_ref/](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_ref/src)** — the actual Java classes **copied verbatim** (not edited) into an isolated reference directory, together with a `Harness.java` that replays the production integration path and three tiny Minecraft stubs (`ChunkPos`, `UTDConfig`, `EndogenousCoupling`).
- **[compare_parity.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/compare_parity.py)** — the differential test keyed by `(epoch,x,z)`.

### Proof of zero divergence (differential test, real Java vs Python)

| Scenario | epochs × grid | cells compared | overall max \|Δ\| | verdict |
|---|---|---|---|---|
| mining | 200 × 3×3 | 19,899 | **0.000e+00** | PARITY CONFIRMED |
| sparse | 200 × 3×3 | 19,899 | **0.000e+00** | PARITY CONFIRMED |
| stress | 400 × 6×6 | 158,796 | **0.000e+00** | PARITY CONFIRMED |
| stable | 1,500 × 5×5 | 412,775 | **0.000e+00** | PARITY CONFIRMED |

All 11 state fields (A, M, D, B, S, memTimer, stabTimer, burstEwma, aExp, fExp, extent) matched **exactly** — bit-for-bit, `0 / 412,775` cells with any nonzero Δ. Evidence class: **UNIT-TESTED / NUMERICALLY PROVEN**.

There is therefore **no divergence to dream of**: the Python substrate is the Java substrate.

---

## Part 2 — "Run the literal experiment"

### Experiment: Causal Environmental Memory (check.txt Phase 3)

Script: **[run_causal_memory_experiment.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_causal_memory_experiment.py)** ·
Raw output: **[causal_memory_results.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/causal_memory_results.json)**.

**Hypothesis.** A substrate trace left by Agent A causally changes Agent B's subsequent
*environmental interaction* with the same chunk, after ordinary transient effects have decayed.

**Design (deterministic → one exact run per condition, no stochastic replicates).**
5×5 grid, target (2,2). Agent A conditions the target with a sustained harvest impulse
(0.037/step, 800 steps = 200 s). The target then rests for a recovery gap. Agent B then applies
an **identical** probe impulse (0.037). Response metric = Δ-A over the probe.

### Result 1 — Conditioning leaves a persistent trace and it changes B's response

| rest gap (epochs) | pre-probe M | pre-probe A | B response ΔA | fresh control ΔA | causal effect | ratio |
|---|---|---|---|---|---|---|
| 0 | 0.2808 | 0.0760 | 0.000028 | 0.002719 | **−0.002692** | 0.01 |
| 40 | 0.2781 | 0.0117 | 0.004569 | 0.002719 | **+0.001849** | 1.68 |
| 200 | 0.2435 | 0.0005 | 0.004691 | 0.002719 | **+0.001971** | 1.73 |
| 800 | 0.1488 | 0.0000 | 0.004024 | 0.002719 | **+0.001304** | 1.48 |
| 1600 | 0.0797 | 0.0000 | 0.003469 | 0.002719 | **+0.000749** | 1.28 |

- **Sign flips with the transient.** At gap 0 the conditioned chunk is *already near steady state*
  (A = 0.076), so an extra impulse adds almost nothing (ΔA ≈ 0) — a **negative** effect. Once the
  transient A decays (gap ≥ 40, A ≤ 0.012) the **memory effect dominates** and B's identical probe
  produces a **larger** substrate response than on a fresh chunk.
- **The effect follows M's decay.** Over 400 s of rest the ratio falls 1.73 → 1.28 as M falls
  0.243 → 0.080 — the causal effect is not a constant offset, it tracks the environmental trace.
- **Ordinary resource depletion is controlled by construction.** In this codebase `resource` is a
  chunk scalar **fully decoupled** from the substrate fields (harvest yield = `min(10, resource)`).
  A fresh chunk and a conditioned chunk can hold **identical** resource, yet respond differently,
  so the measured difference **cannot** be resource depletion.

### Result 2 — Ablation: the memory field M carries most of the effect (gap = 200)

| ablated field(s) | B response ΔA | effect vs fresh | share of full effect |
|---|---|---|---|
| none (treatment) | 0.004691 | +0.001971 | 100% |
| **M (memory)** | 0.003202 | +0.000482 | **24%** ← removing M removes ~76% |
| A (activation) | 0.004226 | +0.001507 | 76% |
| D (depth) | 0.004685 | +0.001966 | 100% |
| B (baseline) | 0.004181 | +0.001462 | 74% |
| SUBSTRATE (all target fields) | 0.003413 | +0.000693 | 35% |

- **M is the dominant carrier** (ablating it removes ~76% of the target-local effect).
- B (baseline) contributes ~26%; D and A contribute ≈ nothing (their pre-probe magnitudes are ~0).
- **A neighbour/transport residual survives even a full target reset** (effect +0.000693 with the
  target fully neutralised), because the target's *neighbours* still hold a conditioned state.
  Part of the causal memory is therefore **spatial**, not merely local.

### Evidence classification (Part 2)

| Claim | Class |
|---|---|
| Agent A creates a persistent substrate trace (M) | **DEMONSTRATED** |
| The trace causally changes B's substrate response, net of resource depletion | **DEMONSTRATED** |
| M is the dominant carrier of that causal effect | **DEMONSTRATED** (ablation) |
| The effect translates into a difference in B's *resource yield* | **CONTRADICTED** — resource is decoupled; yield is unaffected |
| The effect reflects *learned* stigmergic coordination | **NOT TESTED** (Phase 4 / not in scope of "the literal experiment") |

---

## Part 3 — Blocker handling (check.txt protocol applied)

**Blocker found: S (structural resistance) can never form — the field-depth gate is unreachable.**

Using the same zero-divergence substrate, the stability gate requires
`prevA∈[0.08,1.0] ∧ prevM≥0.03 ∧ prevD≥0.05 ∧ burstEwma<0.04` sustained for 120 s.
- The 0.04 burst ceiling caps usable sustained impulse at ≈ 0.037.
- At impulse 0.037, A and M clear their minima, but **D saturates at ≈ 0.004 even after 20,000 steps
  (≈ 83 min)** — an order of magnitude below the 0.05 requirement (see `probe_longhorizon.py`,
  `scan_regimes.py`). `stabTimer` never leaves 0 s; S stays pinned at 0.5.

**Handling (protocol applied — isolate, don't hack):**
1. **Do not** tune coefficients/thresholds to make S easier (non-negotiable constraint #2). ✅ respected.
2. **Isolated and documented** the blocker with reproducible offline probes rather than forcing a result.
3. **Completed the independent workstream that remains possible**: the M/A/D/B-mediated causal
   memory experiment above is fully feasible *without* S and is therefore unaffected by this blocker.
4. **Precise negative conclusion** (per the "impossible vs not-triggered" distinction): S-formation is
   **structurally unreachable** under the production parameterisation on this substrate, not merely
   "not yet triggered." S is consequently **inert** in Part 2 (S = 0.500000 throughout).

---

## Part 4 — Bottom line

1. **Replication:** the Python substrate is bit-identical to the Java production core (max |Δ| = 0). ✅
2. **The literal experiment (causal environmental memory):** conditioning causally and persistently
   alters how a second agent's identical action interacts with the substrate; **M carries ~76%** of the
   effect; the effect decays with M and survives resource matching. **DEMONSTRATED** at the substrate level.
3. **What is *not* shown:** that this trace is *learned* (Phase 4) or that it changes *resource yield*
   (it cannot — resource is decoupled). S-mediated coordination is **blocked** by the reachable-depth gate.

### Next scientifically justified experiment (unchanged from the protocol)
Wire this proven substrate into the MARL env and run the Phase-4 learner with an **M-ablation /
resource-only-observation** contrast to test whether PPO *learns* to exploit the demonstrated M trace —
while leaving the S sub-hypothesis suspended until its depth-gate blocker is separately adjudicated.

---

## Part 5 — Phase 4 (learned stigmergy): verdict

Script: **[run_phase4_learned_stigmergy.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase4_learned_stigmergy.py)** ·
Raw output: **[phase4_results.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase4_results.json)**.
4×4 grid, 2 agents, 150 episodes, identical seeds/budget. Observation contrast: `full` / `m_ablation` / `resource_only`.

| condition | obs | eval return | M-sensitivity (TV) | ΔP(rest) hi−lo |
|---|---|---|---|---|
| full | full | 869.86 | 0.172 | +0.0095 |
| m_ablation | M hidden | 867.07 | 0.157 | +0.0048 |
| resource_only | no substrate | **870.58** | **0.174** | +0.0157 |
| full_solo | 1 agent | 1677.68 | — | — |
| random | — | 700.51 | — | — |

**Verdict: NEGATIVE ground for *learned* stigmergy under the existing reward architecture.**
- The **blind** `resource_only` agent (which cannot see the substrate at all) **ties/beats** both sighted agents
  → substrate observation confers **no** performance advantage.
- `M_sensitivity ≈ 0.17` is **present even when M is not observed** (`resource_only` = 0.174) → the metric is a
  **spatial/resource confound**, not evidence of M-use. (Underlying M at a mobile agent's cell has median ≈ 1e-6.)
- Positive control: the single-agent run learns to expert level (1678 vs random 700), so the learner itself is sound.

---

## Part 6 — Phase 5: Incentive Alignment and Causal Learning of Stigmergic Coordination

**Central question.** *Can two independently acting agents learn to use persistent modifications of a shared
UTD substrate to improve their joint performance, without direct communication?*

Protocol: the endorsed Phase-5 plan (Stage-A decomposition → 3 reachable reward conditions → matched
multi-seed training → frozen-policy causal evaluation). **Substrate dynamics were not touched** — the
zero-divergence port is inherited verbatim; only the **reward channel** and the **observation transform** vary.

### 6.1 Stage A — reward decomposition (why the original coupling is dead)

Script: **[run_phase5_stageA_reward_decomposition.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase5_stageA_reward_decomposition.py)** ·
Raw output: **[phase5_stageA_reward_decomposition.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase5_stageA_reward_decomposition.json)**.

The **only** production reward coupling to the substrate is `reward_recovery·M` guarded by `[A<0.01 ∧ M>0.1]`.

| policy | harvest share | recovery share | recovery-eligible steps | mean M at agent cell |
|---|---|---|---|---|
| random | 99.30% | **0.000%** | **0** | 0.000 |
| scripted_harvest | 95.63% | **0.000%** | **0** | ≈0.083 |
| scripted_m_rest | 95.63% | **0.000%** | **0** | ≈0.083 |
| ppo_full | 99.30% | **0.000%** | **0** | ≈0.083 |

**Finding (a second dead gate).** Even an agent that harvests a single cell 500× drives M only to **≈0.083 —
below the 0.1 recovery gate** — so the gate **never opens** for any policy. The scripted "rest-on-memory"
agent collapses to byte-identical pure harvesting. `reward_recovery` is therefore **structurally unreachable**
(exactly like the S depth-gate in Part 3). Consequence: any Phase-5 design that merely *scales the dead gate*
would return 0. This drove a redesign to a **reachable, cross-agent** channel (§6.2).

### 6.2 Design — three reachable reward conditions (substrate untouched)

Implementation: **[phase5_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase5_env.py)**
(driver **[run_phase5_incentive_alignment.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase5_incentive_alignment.py)**).

- `baseline` — production reward, dead recovery gate included. **Control.**
- `mem_incentive` — `+ BETA · M_here · [trace deposited by ANOTHER agent]`. Reachable (no dead gate),
  cross-agent, **cannot be self-farmed** (`last_producer` bookkeeping).
- `coord` — `mem_incentive` **plus** a producer-side credit: when j exploits i's trace, i is rewarded too
  (the counterfactual coordination term; zero in an M-ablated twin).

Observation variants: `full`; `scaled` (M ×20 in the *observation only* — an **observability** probe, not a
change to M formation); `m_ablation` (M hidden). Frozen-policy evals run on **intact / m_ablation / sham_M**
(sham = deterministic position-decoupled M-shaped input, to test whether a policy tracks *genuine* M).
`BETA=80`, `PRODUCER_BONUS=40`; 3 seeds; 70 episodes; 500 steps.

### 6.3 Results (mean over 3 seeds) — **[phase5_results.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase5_results.json)**

| condition | intact | m_abl | sham | Δmabl | Δsham | M_sens | ΔPrest | TV(i,mabl) | TV(i,sham) | mem$ | prod$ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 866.5 | 867.3 | 865.9 | −0.8 | +0.6 | 0.142 | +0.014 | 0.010 | 0.028 | 0 | 0 |
| mem_incentive | 868.6 | 869.5 | 868.6 | −0.9 | +0.0 | 0.146 | +0.017 | 0.010 | 0.029 | 34 | 0 |
| coord | 872.1 | 872.8 | 870.3 | −0.7 | +1.8 | 0.139 | +0.019 | 0.008 | 0.024 | 79 | 39 |
| coord_scaled | 870.8 | 871.0 | 870.8 | −0.2 | −0.1 | 0.155 | +0.023 | 0.006 | 0.027 | 42 | 21 |
| coord_mablate | 873.0 | 872.6 | 873.8 | +0.4 | −0.8 | 0.109 | +0.012 | 0.010 | 0.046 | 90 | 45 |

(per-condition std of `intact_return` ≈ 0.9–1.8.)

### 6.4 Evidence-hierarchy adjudication (the plan's Levels 1–5)

| Level | Required result | Observed | Verdict |
|---|---|---|---|
| 1 | B responds to A's trace | collapse of action distribution when M removed is **<1%** (TV ≈ 0.006–0.010) | **NOT ACHIEVED** |
| 2 | Response disappears under M ablation | no response to remove; **Δmabl ≤ 0** in 4/5 conditions (M-removal *never* hurts) | **NOT ACHIEVED** |
| 3 | Response improves joint outcome | all conditions within noise (~866–873); no separation | **NOT ACHIEVED** |
| 4 | Survives multi-seed + randomized conditions | no effect to survive | **NOT ACHIEVED** |
| 5 | Distinct emergent strategies | none observed | **NOT ACHIEVED** |

### 6.5 Bottleneck localisation

- **Not a dead gate:** Stage A removed the only dead coupling (§6.1); the new channel is live (mem$ > 0).
- **Not observability:** amplifying M ×20 in the observation (`coord_scaled`) did **not** raise exploitation
  (mem$ 42 ≈ `coord` 79), while **hiding** M during training (`coord_mablate`) yielded the **most** accidental
  trace contact (mem$ = 90) — the opposite of a stigmergic signature. Policies are **M-agnostic**.
- **Utility / discoverability is the binding constraint:** at a mobile agent's cell the trace is
  **M ≈ 1e-5**, so `BETA·M` ≈ 8e-4 against an opportunity cost of **forfeiting a harvest (≈ +10)**.
  To make occupancy competitive you would need `BETA ~ 1e6` — i.e. precisely the *arbitrary reward shaping*
  the protocol forbids. **There is no non-arbitrary incentive magnitude that makes the existing trace
  economically worthwhile at mobile-agent scales.**
- The `M_sens ≈ 0.11–0.16` seen in **every** condition (including the M-blind `coord_mablate`) reconfirms the
  Part-5 confound: the metric tracks resource/spatial correlations, not M use.

### 6.6 Verdict (Phase 5)

**NEGATIVE, with causal controls.** Under a *reachable, cross-agent, reward-shaped* incentive the agents still
fail to learn stigmergic coordination, and the failure is **not** attributable to observability or to the dead
reward gate. It is attributable to the **magnitude/timing of the trace** in normal multi-agent play: the
deposited M is ~5 orders of magnitude below the harvest reward and decays before a mobile partner can exploit
it. This **strengthens** the Part-5 conclusion: the bottleneck is the *behavioural utility* of the existing
trace, not the learner and not the reward plumbing.

**This is consistent with (not a contradiction of) Phase 3.** Phase 3's ~1.7× amplification was measured on a
**sustained single-cell conditioner** (M peaked ≈0.28/0.08). Two mobile agents that do not camp a cell never
reach that regime, so the *exploitable* signal is ≈0 in ordinary play.

### 6.7 Precise negative finding (protocol §"impossible vs not-triggered")

The UTD substrate **does** carry causal environmental memory (Part 2) but, on the **unmodified** production
dynamics, that memory is **not behaviourally exploitable by independently learning agents** — because its
magnitude at reachable agent positions is negligible relative to the dominant resource reward. Per the
governing constraint, **no coefficient, decay rate, or formation threshold was altered** to force a result.

### 6.8 What remains genuinely open (not blocked, just unexercised)

- Whether a **putatively stronger / longer-lived** trace (a *substrate* change — out of scope without explicit
  authorization) would be exploitable. Untested here **by design**.
- `check.txt` **Phase 5 (shared-commons stewardship)** is a *distinct* objective from this incentive-alignment
  work and was **not** exercised by these conditions.
- S-mediated coordination remains suspended behind the unreachable depth-gate (Part 3).

All Phase-3/4/5 artifacts are preserved; nothing was overwritten. Evidence for Part 6 is
**SIMULATION-OBSERVED** (3 seeds, frozen-policy intact/M-ablation/sham controls); it does not constitute a
claim about any other substrate parameterisation.

---

## Part 7 — Phase 6: Mobile-Agent Environmental Memory Accessibility & Causal Utility  ✅ DONE

**Question under test:** *Is the failure of learned stigmergy caused by insufficient environmental-memory
accessibility under realistic mobile-agent interactions, or does useful M-mediated information remain
available but fail to translate into receiver behaviour?*

**Frozen substrate.** All work used the zero-divergence Python port from Part 1 (parity max |Δ| = 0.0). **No
equation, coefficient, coupling, formation threshold, decay rate, transport coefficient, spatial stencil,
integration ordering, stability/qualification gate, or production Java code was changed.** No M amplification,
no reduced decay, no altered thresholds. No Minecraft launch. No commit/push. All artifacts additive.

New reports: **[PHASE6_ACCESSIBILITY_BASELINE.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE6_ACCESSIBILITY_BASELINE.md)** (Stage A) ·
**[PHASE6_TRACE_PRODUCTION_REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE6_TRACE_PRODUCTION_REPORT.md)** (Stage B) ·
**[PHASE6_RECEIVER_ACCESSIBILITY_REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE6_RECEIVER_ACCESSIBILITY_REPORT.md)** (Stage C) ·
**[PHASE6_CAUSAL_UTILITY_REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE6_CAUSAL_UTILITY_REPORT.md)** (Stage D) ·
**[PHASE6_FINAL_VERDICT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE6_FINAL_VERDICT.md)** (Stage E).
Raw outputs: `phase6_stage{A,B,C,D}*.json`. Scripts: `run_phase6_stage{A,B,C,D}*.py`.

### 7.1 Stage A — mobile-agent M accessibility baseline (the exact diff)

The difference between Phase 3's sustained conditioning and ordinary mobile play is the **memory-formation
gate** in [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py)
(`_memory_formation` / `State.apply_unified_field_step`): `memoryTimerSeconds` accrues by `dt` **only** while the
cell's previous-A ≥ `memoryFormationThreshold` (0.012), and **resets to 0** the instant A drops below it.
Formation stays gated until the timer reaches `memoryQualificationSeconds` (10.0 s), then ramps over 5.0 s.

| fact | value | implication |
|---|---|---|
| First nonzero M under **continuous** harvest | ~epoch 40–80 (10–20 s) | needs ≥10 s of *uninterrupted* single-cell activation |
| M accumulation (continuous harvest) | 0.0075@80 · 0.0206@120 · 0.0485@200 · **0.1235@400** · 0.2808@800 | trace is a slow integrator of sustained occupancy |
| Inter-harvest cadence | K=1→0.1235 · K=2→0.0331 · K=3→0.0104 · **K≥5→exactly 0.0** | any gap ≥ ~1.25 s (5 epochs) **zeroes the timer** |
| Spatial ring around a formed trace | d=0 full · d=1 ≈**1.48%** · d=2 ≈5e-6 | single-cell dominant; anti-diffusion suppresses spread |
| Decay after 200-epoch conditioning (rest) | 0.0485→0.044@200→0.026@800→0.0137@1600→0.0024@4000 | slow (half-life ≈200 s early) — persistence is **not** the limiter |
| Burst EWMA | always < 0.04 ceiling at 0.037/step | Burst/S-gate not reachable here |

Mobile HARVEST deposits `impulse_magnitude = 0.037` at the agent's **own** cell (`faithful_marl_env.step`), so a
*moving* agent leaves one weak impulse per cell and never satisfies the 10 s gate.

### 7.2 Stage B — realistic trace production

Peak M per controlled sender trajectory (deterministic substrate → exact runs; `random` averaged over 8 seeds):

| scenario | peak M | class |
|---|---|---|
| camp (stationary harvesting) | **0.18261** | real trace |
| intermittent2 | 0.05103 | real trace |
| patrol_dwell_dwell10 | 0.03007 | real trace |
| patrol_dwell_dwell3 | 0.01862 | weak trace |
| move_harvest_alt | 0.00215 | ≈none |
| resource_greedy | **1.00e-5** | ≈none |
| random (seeds 1–8) | **0.0 exactly** | none |

The distribution is **bimodal** — stationary/dwelling policies form real traces; moving/greedy/random policies
form ≈0. The previously reported M ≈ 1e-5 is the **upper end of the moving-policy class**, not a universal value.

### 7.3 Stage C — receiver-accessibility window (physical vs usable)

Using the **actual** observation transform (`_obs_single` = own cell + 4 von-Neumann neighbours):

- `camp`: accessible footprint **5 cells ≥ 0.03**, persisting to **~400 s** of rest, falling below 0.03 at
  **~800 s** → encounter is generous **when a trace forms**.
- `patrol_dwell10`: peaks **0.0225** — never reaches the ≥0.03 band.
- `move_harvest_alt`: peaks **0.0013**; `resource_greedy`: **8.45e-6** — never reaches even 1e-5.

⇒ A receiver one cell away (adjacency) sees only ≈1.5% of the centre M, but a receiver **visiting** the trace
cell sees full M. **Persistence/encounter is not the limiter** (Outcome B ruled out as primary).

### 7.4 Stage D — causal utility (the decisive experiment)

[run_phase6_stageD_causal_utility.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase6_stageD_causal_utility.py) ·
[phase6_stageD_causal_utility.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase6_stageD_causal_utility.json).
Sender trajectory → snapshot → six conditions (intact / m_ablation / sham / fresh / resource_matched /
position_matched) → (a) substrate response to an identical 0.037 impulse, (b) a **frozen** PPO receiver's action
distribution (3 seeds × 40 episodes; trained then frozen; `PPODiscreteActor` 32→64→64→6).

| quantity | intact | m_ablation | sham | fresh | resource_matched | position_matched |
|---|---|---|---|---|---|---|
| **substrate** `dA_end` (camp) | **+0.000367** | **−0.003641** | — | — | — | — |
| Δ(intact − m_ablation) | — | **0.004008** | — | — | — | — |
| **behaviour** TV one-shot (camp) | — | **0.00635** | 0.042 | 0.0101 | 0.0101 | — |
| behaviour TV one-shot (greedy) | — | **4.64e-7** | — | — | 0.00042 | — |
| behaviour TV closed-loop | — | **exactly 0** | — | — | — | — |

- **Substrate causal memory CONFIRMED** for a camping trace (M-ablation flips the response sign; Δ = 0.004).
  For the mobile (`resource_greedy`) trace Δ = 3.7e-7 → undetectable.
- **Behavioural response NOT OBSERVED:** the frozen receiver's TV is **smaller than its own cross-seed std
  (≈0.034)** — it is **behaviourally M-blind**. TV from a *sham* pattern (0.042) exceeds the genuine M-ablation
  effect (0.006), reconfirming the Part-5 metric confound.
- The fresh-vs-conditioned difference is **resource-driven**: `resource_matched` removes most of it.
- `R_trace − R_control` ≈ 0 by gate-unreachability; **joint-outcome return: NOT EXERCISED** (protocol bans a
  campaign; no Phase-5 `.pt` checkpoints exist). *Exact missing capability recorded: a frozen multi-agent
  checkpoint + permitted joint-outcome harness.*

### 7.5 Stage E — bottleneck classification

| Outcome | Verdict | Basis |
|---|---|---|
| **A — trace production failure** | **CONFIRMED** (mobile regime) | 10 s continuous A ≥ 0.012 gate; moving/greedy/random never hold a cell long enough. |
| **B — persistence / encounter failure** | **NOT the bottleneck** | `camp` traces persist + stay accessible ≥0.03 for ~400 s. |
| **C — receiver observability failure** | **CONFIRMED** (realistic mobile traces only) | a mobile trace M ≈ 1e-5 is invisible in the 32-dim observation; `camp` M = 0.138 is well-represented. |
| **D — behavioural utility failure** | **CONFIRMED (dominant)** | even a strong, observable, long-lived trace shifts frozen behaviour <1% (below noise); only M reward coupling is gate-dead. |

**Outcomes coexist**; the decisive finding is **D**; **A** (+ its derived **C**) explains why D never gets a
chance for ordinary mobile trajectories; **B** is explicitly not supported.

### 7.6 Verdict (Phase 6)

The causal chain is intact from *impulse → substrate memory* (Phase 3 replicated: ΔdA = 0.004) and **breaks in
two places**: the **production** step (only stationary agents satisfy the 10 s gate → Outcome A) and the
**consumption** step (the receiver's policy objective gives no gradient toward M → Outcome D, dominant). This
**resolves the central question**: for realistic mobile trajectories the bottleneck is **insufficient trace
production** (A), and **even when production + observability succeed** the information **fails to translate
into receiver behaviour** (D) — it is *both*, not one.

### 7.7 Research decision

Per the protocol's conditional branches — *"If the trace-production mechanism is inaccessible → determine
whether the mobile interaction model is mismatched"* (**yes; A**) and *"If receivers observe useful traces but
do not respond → return to the learning architecture"* (**yes; D**) — the next direction is to investigate
(i) the **policy-learning objective** (why the production reward gives no gradient toward M without arbitrary
shaping) and (ii) the **interaction model** (whether realistic mobile behaviour can ever satisfy the 10 s
stationary memory gate). **No substrate coefficient change and no automatic PPO campaign are recommended.**

### 7.8 Integrity

Substrate frozen; parity baseline preserved; no Java modified; no Minecraft launch; nothing committed. All new
experiments/reports are **additive**; Phase-3/4/5 artifacts preserved and unmodified. Missing measurements were
**not** treated as zero (joint-outcome return reported as NOT EXERCISED). Statistical honesty: the M-ablation
behavioural effect (TV ≈ 0.006) is explicitly stated as **below cross-seed noise (≈0.034)**. Evidence class for
Part 7 is **SIMULATION-OBSERVED**.

---

## Part 8 — Phase 7: Mobile-Agent Interaction-Model & Memory-Utility Diagnostics  ✅ DONE

Two training-free, controlled experiments opened in Part 7's "research decision". **Substrate FROZEN; production
reward unchanged; no PPO training; no Minecraft; additive.** Reports:
**[PHASE7_DWELL_AUDIT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE7_DWELL_AUDIT.md)** ·
**[PHASE7_MEMORY_INFORMATIVENESS.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE7_MEMORY_INFORMATIVENESS.md)**.
Raw: `phase7_stage{Q1,Q2a}*.json`. Scripts: `run_phase7_stage{Q1_dwell,Q2a_informativeness}.py`.

### 8.1 Q1 — dwell-time / gate satisfiability (the interaction-model mismatch)

Measured the per-agent dwell-time distribution (consecutive epochs at one cell) versus the substrate's fixed
**40-epoch (10.0 s)** continuous-occupancy requirement.

| policy | max dwell (s) | gate-hit rate | peak M |
|---|---|---|---|
| camp | 125.00 | **1.00** | 0.18261 |
| intermittent2 | 125.00 | **1.00** | 0.05103 |
| patrol_dwell10 | 2.75 | **0.00** | 0.03007 |
| patrol_dwell3 | 1.00 | **0.00** | 0.01862 |
| move_harvest_alt | 0.50 | **0.00** | 0.00215 |
| resource_greedy | 2.75 | **0.00** | **1.0e-5** |
| random (8 seeds) | 4.25 | **0.00** | **0.0** |

The gate is **binary in "moves vs does-not-move"**: only the two non-relocating policies satisfy it. **No mobile
policy exceeds 17 epochs (4.25 s) — 27.5 %–42.5 % of the required 40 epochs** (gap ≥ 2.4×; ≈3.6× for a realistic
forager). Outcome A is now a **quantified behavioural fact**: the interaction model is structurally mismatched to
the substrate's memory-formation dynamics.

### 8.2 Q2a — is M informative about anything the agent values? (causal, matched)

3,200 (snapshot, probe-cell) samples; three branches identical except M (**intact / m_ablation / sham**);
fixed `HARVEST` probe for 8 epochs. Paired causal effect = `Y_intact − Y_abl`.

| outcome | mean (intact − abl) |
|---|---|
| Δresource | −1.04e-06 |
| ΔA | +4.81e-05 |
| ΔD | −1.11e-05 |
| **Δreward** | **+3.09e-06** (max 8.2e-05 at M≈0.11) |
| **Δreward (intact − sham)** | **−5.82e-02** |

Incremental R² of M beyond `[A,D,B,resource]`: **ΔR² = +0.00002** for reward (**+0.00000** among M>0 cells).
Recovery-gate firing steps: **intact = 0, ablated = 0**.

**M's causal reward effect is ~3e-6 — ~6 orders of magnitude below the harvest reward (≈+10); M is
observationally redundant (ΔR² ≈ 0); and an information-void sham perturbs reward far MORE than the real M.**
M's reward reach is structurally bounded by the degradation term (its only live coupling). **M is not informative
about anything the agent values → no principled objective can make it useful → Outcome D is fundamental, not a
reward-design defect.**

### 8.3 The Q2b decision (made from the evidence)

Q2b (a tiny learnability ceiling-probe) was **conditional** on Q2a finding that M carries usable unique
information. **Q2a found the opposite** (ΔR² ≈ 0 for reward; causal reward effect ~3e-6). A probe that rewards M
directly would therefore only confirm the trivial — that a network can copy a feature that carries no utility —
and could not change the conclusion. **Decision: Q2b is NOT indicated by the evidence and is not run.**

### 8.4 Verdict (Phase 7)

Both Part-7 hypotheses are now resolved against the *reward/objective* side:
1. **Interaction model (Outcome A):** confirmed and quantified — a foraging agent must dwell ~2.4×–3.6× longer
   than it ever does to trip the unchanged gate.
2. **Learning objective (Outcome D):** the memory is not merely *ignored* by the policy — it carries **no unique,
   reward-relevant information** for the policy to learn from. The failure is therefore **fundamental to the
   frozen substrate's memory field under this interaction regime**, not fixable by reward design.

**Per the governing constraint — no substrate-coefficient change and no automatic PPO campaign.** The causal
chain from *environmental modification → learned coordination* breaks at the same two links identified in Part 7,
now with the reward side proven empty: (i) mobile agents cannot produce the trace, and (ii) even a produced trace
provides nothing an agent could be rewarded for. A genuinely new research direction therefore requires changing
the **interaction model** or the **substrate's memory role** — both outside the current frozen scope and requiring
explicit owner authorization.

Evidence class for Part 8: **SIMULATION-OBSERVED** (Q1: deterministic policies + 8 random seeds; Q2a: 3,200
matched samples, paired causal branches, sham + redundancy controls, 4 random seeds). No significance is
manufactured from correlated samples.

---

## Part 9 — Phase 8, Stage 2: trace-production accessibility under alternative interaction models

**Authorization.** Owner approved the Stage-1 architecture provisionally and authorized Stage 2 with the explicit
matrix **Baseline / A1 (travel cost) / B1 (yield-proportional impulse) / A1+B1 / A2 (renewable site)**,
**memory coupling `off` everywhere**, "no substrate equation changes, no Minecraft, no training, no reward
modifications, and no implementation of W2." This part records the executed Stage 2 exactly as authorized.

**Full report:** [PHASE8_STAGE2_INTERACTION_REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE8_STAGE2_INTERACTION_REPORT.md) ·
**Driver:** [run_phase8_stage2_interaction.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase8_stage2_interaction.py) ·
**Raw:** [stage2_interaction_models.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/stage2_interaction_models.json) ·
**Interaction layer:** [phase8_interaction_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase8_interaction_env.py).

### 9.1 Validity (established before any result is read)
- **AC-V:** with all knobs off, `Phase8Env.step` == `FaithfulMARLEnv.step` **bit-for-bit** (`max_field_diff = max_reward_diff = max_resource_diff = 0.000e+00`, compared across all five fields and all six auxiliary accumulators).
- **Regression:** the `Baseline` row reproduces the frozen Phase-6 Stage-B numbers **exactly** (camp 0.182609, intermittent2 0.051032, patrol_dwell10 0.031024, patrol_dwell3 0.018701, move_harvest_alt 0.002188, resource_greedy 0.000008).

### 9.2 Result (trace = peak M ≥ 0.01; realistic forager = `resource_greedy`)

| config | forager peak M | forager trace? | patrol_dwell10 peak M | camp peak M |
|---|---|---|---|---|
| Baseline | 1.02e-5 | no | 0.03102 | 0.18261 |
| A1 | 1.02e-5 | no | 0.03102 | 0.18261 |
| B1 | 1.02e-5 | no | **0.0** | **0.0** |
| A1+B1 | 1.02e-5 | no | 0.0 | 0.0 |
| A2 | 1.06e-5 | no | 0.03102 | 0.18261 |

- **A1** is byte-identical to Baseline (reward-only; fixed policies never read reward). The Dwell-vs-roam check shows dwelling is **not** reward-optimal at `move_cost = 0.5` (roam reward 1668.7 > dwell reward 1596.0). No hidden dwell bonus was added.
- **B1** *destroys* conditioning: camp `0.183 → 0.0`, patrol `0.031 → 0.0`. Yield-proportional impulse collapses as a patch depletes, so `A` falls and the qualification timer resets (camp timer 123.5 s → 3.25 s). The impulse mapping **cannot** maintain the A-floor; the timer/thresholds were **not** relaxed.
- **A2** leaves M production identical to Baseline at the registered `rate = 0.5`. Its frontier shows trace formation only at `rate ≥ 5` (M 0.0116) and `rate = 10` (M 0.183), requiring **2.1–3.1× total-resource amplification** — the disallowed amplification regime.
- **A1+B1** is B1-dominated (production collapsed); reported separately, not used to conceal either failure.

### 9.3 Verdict (Stage 2)

Acceptance criterion — *"at least one alternative interaction model must demonstrate repeatable trace formation under realistic mobile-agent task behaviour, without changing the substrate's qualification rules"* — is **NOT MET**. The realistic forager forms **no** trace (peak M ≈ 1e-5) under **any** of A1/B1/A1+B1/A2; no alternative enables a trace the Baseline lacked (`enabling_alternative_policy_pairs = []`). This is a valid reported negative; no parameter was tuned to force a pass.

### 9.4 Capability refined (additive to Part 7/8)
The qualification gate is **per-cell**, and its timer can accrue at cells the agent has **left** (held above `A ≥ 0.012` by diffusion). A **semi-stationary** patrol (`dwell = 10` then step) therefore *does* form traces (peak M ≈ 0.031 across ≥ 4 cells) even though it relocates — whereas the fast forager (agent-cell timer 2.0 s) does not. The operative requirement is **"keep each cell's A above 0.012 for ~10 s"** (slow, dense, repeated working of a neighbourhood), not literal camping. Baseline's **constant** per-harvest impulse is what makes this reachable; B1 removes precisely that.

Evidence class for Part 9: **SIMULATION-OBSERVED** (AC-V bit-identical; Baseline regression-exact; deterministic policies + 8 random seeds; two parameter-frontier sweeps). No training, no substrate change, no W2.

---

## Part 10 — Phase 8, Stage 3: W2 successional fertility (the *role* test)

**Authorization.** Owner decision: *"proceed to Stage 3 … narrowly scoped … investigate W2 successional fertility independently of the failed W1 alternatives. Do not change the impulse model. Preserve the baseline impulse because it demonstrably supports trace formation."* Stage 3 additionally required controlled producer→receiver experiments, six conditions, five measurement levels, resource accounting (no faucet), and the crucial test that the **receiver** benefits from **another** agent's trace. No substrate equation/coefficient/threshold/gate change, no impulse-model change, no Minecraft, no training (Stage 5 remains gated).

**Full report:** [PHASE8_STAGE3_MEMORY_ROLE_REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE8_STAGE3_MEMORY_ROLE_REPORT.md) ·
**Driver:** [run_phase8_stage3_memory_role.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase8_stage3_memory_role.py) ·
**Env extension:** [phase8_stage3_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase8_stage3_env.py) ·
**Raw:** [stage3_memory_role.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/stage3_memory_role.json).

### 10.1 The W2 mechanism (the only new thing, and it is not substrate)

Rather than continue tuning the *interaction* model (W1) that Stage 2 showed cannot make a realistic forager write a trace, Stage 3 gave M a **functional ecological role** and asked whether an *independent* receiver can benefit. The coupling is applied to the **harness resource step only** (NOT the substrate):

```
g(M_eff)          = M_eff / (M_eff + M_ref)          # saturating, g(0)=0, bounded by 1
resource_capacity = initial_resource · (1 + κ_M · g(M_eff))
regen             = resource_regen_rate · inh · (1 + κ_R · g(M_eff)),   inh = 1/(1 + A + D)
```

Pre-registered operating point `κ_M = κ_R = 1.0`, `M_ref = 0.05`. Because `g` **saturates**, standing resource per cell is bounded by `initial·(1+κ_M) = 200/cell` and regen by `rate·(1+κ_R)` — the coupling is **bounded, not a faucet**. A κ-sweep {0, 0.5, 1, 2, 5} characterises effect size without best-κ cherry-picking. The impulse model is untouched.

### 10.2 Validity (established before any result is read)

- **AC-V bit-identical:** `verify_baseline_equivalence_stage3()` — with all extensions OFF, and with the coupling ON at κ = 0, `max |Δ| = 0.0` on all 11 state fields, reward and resource. The W2 hook is inert unless explicitly enabled.
- **Producer regression-exact:** the producer segment (`patrol_dwell10`, 500 epochs, coupling OFF) reproduces the frozen Phase-6/Stage-2 trace — **peak M = 0.03102** (Phase-6 reference `max_cell_M` = 0.031024). One deep hand-off snapshot is reused by **every** receiver run, so producer footprint, depletion and M are **identical across all six conditions**; the *only* controlled variable is the ecological coupling the receiver experiences.

### 10.3 Design — six conditions × five measurement levels

**Producer** leaves a real trace (peak M 0.031, hot-spot cell (0,2)) and depletes its worked cells (pristine total 1600 → hand-off **1201.1**). **Receiver** = frozen scripted policy (no training), `RECEIVER_STEPS = 250`, started from **each of the 16 grid cells** (16 deterministic replicates/condition); primary receiver `resource_greedy` (the realistic mobile forager), secondary `myopic_dwell`. The coupling is switched on **during the receiver segment only** — so any measured benefit is a purely **delayed, receiver-side** effect.

Conditions (single controlled variable = the coupling input `M_eff`): **intact** (real M pattern) / **m_ablation** (`0`) / **sham_m** (spatial permutation, same multiset) / **fresh** (no producer) / **resource_matched** (`uniform(mean M)`) / **position_matched** (receiver starts at the hot-spot). Five levels never conflated: **production / persistence / detection / behaviour / reward**.

### 10.4 Result — a real causal channel exists, but it is *amount-driven*, not *content-driven*

**Primary receiver (`resource_greedy`), mean over 16 start cells:**

| Condition | receiver reward | window resource | end M |
|---|---|---|---|
| intact | **1268.23** | 23.03 | 0.02840 |
| m_ablation | 1257.72 | 22.90 | 0.02834 |
| sham_m | **1270.08** | 23.93 | 0.02837 |
| fresh | 1648.25 | 34.71 | 0.00001 |
| resource_matched | **1282.81** | 24.77 | 0.02834 |
| position_matched | 1265.83 | 23.50 | 0.02875 |

**Paired contrasts (16 matched start cells):** intact − ablation **+10.51** (std 1.82, **16/16 positive**); intact − sham **−1.86** (4/16); intact − resource_matched **−14.58** (0/16); intact − fresh −380.02.

**Advantage over M-ablation** (the causal effect of the coupling, per surrogate of M): intact **+10.51** · sham +12.36 · resource_matched **+25.09**.

A genuine causal pathway **M → fertility → receiver outcome** now exists — it is repeatable (**+10.51**, 16/16 for the realistic forager) and it vanishes exactly when M is removed from the coupling (m-ablation). **But** the advantage is **not specific to M's information content**: a pattern-free permutation (sham) reproduces it slightly larger, and a uniform mean-M surrogate (resource-matched) reproduces it much larger. This is structural, not noise: `g` is **concave**, so *concentrating* the same M on a few cells (the real spatial pattern) yields **less** aggregate fertility than *spreading* it (uniform). The real pattern is not merely redundant — it is **sub-optimal** for aggregate fertility on this grid.

**κ sweep (primary receiver):** gap scales monotonically with the added amount — κ=0 → +0.00; 0.5 → +6.07; 1.0 → **+10.51**; 2.0 → +17.49; 5.0 → **+40.27** (all 16/16). The mechanism is a **magnitude** effect at every strength tested, never a pattern effect.

**Detection / persistence / behaviour (for completeness):** M survives the hand-off (end `M_max ≈ 0.0284`); the receiver does detect a slightly altered opportunity (window resource intact 23.03 vs ablation 22.90 vs resource_matched 24.77 vs fresh 34.71); behaviour changes are small and policy-dependent (`TV(intact, ablation) = 0.0335`; `TV(intact, fresh) = 0.107`). **Policy dependence of the sign:** for the secondary `myopic_dwell` receiver the intact−ablation gap is **negative** (727.5 vs 1077.5 = **−350.0**) — the altered ecology can harm a dwelling forager as easily as help a roaming one.

**Anti-faucet check:** the capacity cap (`200/cell`) was never approached (highest per-condition end-total ≈ 13); the mechanism added ~10.5 reward units ≈ **2.7 % of the producer's 398.9-unit depletion**. It behaves like **succession** (slow refill of worked ground), not an unbounded faucet.

### 10.5 Verdict (Stage 3)

| Criterion | Result | Evidence |
|---|---|---|
| AC-2 (role vs ablation, sized, repeatable) | **MET** | +10.51, 16/16 positive |
| AC-3 (advantage requires M's *content*) | **NOT MET** | sham +12.36 ≥ intact +10.51 |
| AC-4 (survives resource-matched) | **NOT MET** | uniform-mean +25.09 > intact +10.51 |
| AC-5 (behaviour change) | MET (small, policy-dependent) | TV = 0.0335 |
| **OVERALL role established** | **NOT MET** | AC-3 ∧ AC-4 both fail |

**Honest negative (precise).** W2 successional fertility *does* create a real causal `M → fertility → receiver-reward` channel absent under M-ablation, but the benefit is driven **entirely by the aggregate amount of M** used as coupling input, **not by M's spatial content**. A permuted surrogate matches it and a uniform mean beats it (concave saturation), so **M still has no non-redundant functional role**; a constant fertility term would reproduce the whole effect. Answering the owner's two asks directly: *"M-ablation removes the ecological effect"* → **partially** (some M magnitude is required, but non-M surrogates reproduce it); *"sham-M does not reproduce it"* → **NOT established** (sham-M does reproduce, and slightly exceeds it). No parameter was tuned to force a pass.

### 10.6 Capability refined (additive to Parts 7/8/9)

The programme's earlier picture — (i) mobile agents cannot *write* the trace, (ii) even a produced trace carries nothing an agent could be rewarded for — is now extended: even when M is **given a resource function**, a receiver's benefit is **amount-driven, not information-driven**. The barrier is therefore not "M does too little" but **non-redundancy**: M must do something the other four fields (and any M-independent surrogate) **cannot**. Per the owner's plan, Stage 4 (integrate interaction + memory) and Stage 5 (train to exploit traces) are **conditional**; the Stage-3 precondition (a causal, *beneficial-to-an-independent-receiver* ecological effect) is only weakly and non-specifically satisfied, so **training should not be started on this basis**. The next scientifically justified step is a **non-redundancy design**, not a larger κ and not training.

### 10.7 Integrity

Substrate frozen and unchanged; AC-V bit-identical (0.0) proven in-run; impulse model unchanged (no Stage-2 dwell/impulse knob present in Stage 3); one frozen producer hand-off reused by all receiver runs; deterministic receivers over 16 start cells; κ-sweep without best-κ selection. No Minecraft launch; nothing committed. All Stage-3 artifacts are **additive**; Parts 1–9 preserved unmodified. Missing measurements were **not** treated as zero. Evidence class for Part 10 is **SIMULATION-OBSERVED** (bit-identical AC-V; frozen hand-off; deterministic policies over 16 positions; κ sweep).

---

# Part 11 — Phase 8, Stage 3B: Spatial information specificity and receiver causality (the *specificity* test)

> Full detail: `PHASE8_STAGE3B_SPATIAL_INFORMATION_REPORT.md`; raw output: `scripts/stage3b_spatial_information.json`; driver: `scripts/run_phase8_stage3b_spatial_information.py`; isolated harness: `scripts/phase8_stage3b_env.py`.
> **Evidence class: SIMULATION-OBSERVED.** This part is **additive**; Parts 1–10 are preserved unmodified.

### 11.1 Question

Stage 3 (Part 10) found a real causal `M → fertility → receiver-reward` channel, but the benefit was **amount-driven, not content-driven**: a permutation (sham) and a uniform-mean surrogate reproduced or exceeded the intact trace. Stage 3B resolves that ambiguity directly: does the **spatial arrangement / informational content** of the M trace give an **independent receiver** an advantage that magnitude-matched, spatially-uniform, and information-destroying surrogates **cannot** reproduce? The hypothesis was **not** assumed true; a negative result is acceptable.

### 11.2 What is new (and isolated)

The substrate, the impulse model, M formation/qualification/decay/transport/diffusion/coupling, the memory thresholds/gates, and the reward architecture are **all unchanged** (no training, no Minecraft, no commit). The **only** new mechanism is a **read-time spatial transform of the coupling input `M_eff`** in the isolated `Stage3BEnv` (default OFF). Because any permutation/rotation/reflection is a **bijection on cells**, it preserves the **exact M multiset**, hence `sum(M_eff)` and `sum(g(M_eff))` **exactly** — so spatial information is isolated from magnitude. A `uniform` fill does **not** preserve `sum(g)` (concave `g`, Jensen) and is treated as a magnitude control.

### 11.3 Validity before reading any result

- **Reproduction:** regenerating the Stage-3 JSON in a temp dir with the **unchanged** Stage-3 driver gives **max \|Δ\| = 0.0 over 3513 numeric leaves**; the archived reference was **never overwritten**.
- **AC-V bit-identical** (`max |Δ| = 0.0`) with all extensions OFF and with coupling ON at κ = 0, for **every** mode.
- **Substrate invariance:** identical fixed actions under every mode (κ=1) leave all **five substrate fields + six integration-state accumulators byte-identical**.
- **Producer regression-exact:** peak M **0.031024**, hand-off total **1201.06**, 4 trace cells (≥0.01), hot-spot (0,2). One frozen hand-off reused by all receivers.
- **F vs G source-level check:** `uniform_magnitude` and `resource_matched` are the **same object** (`max|Δ M_eff| = 0.0`, `max|Δ cap_boost| = 0.0`, `max|Δ regen_factor| = 0.0`, `sum_g = 1.967930` for both).

### 11.4 Design and replication

19 conditions (6 original + 8 permutation seeds + 5 dihedral), each run for 2 frozen scripted receivers × 16 start cells (608 receiver runs), coupling ON during the receiver segment only. Substrate+producer are **deterministic**, so **no substrate-noise realization axis exists**; independence rests on the **8 recorded permutation seeds** (primary unit) and receiver policy (secondary); the 16 cells are **paired subsamples**, not 16 environment replications. Primary comparison (**pre-registered**): intact vs spatial permutation.

### 11.5 Result — a negative for spatial-information specificity

**PRIMARY (seed-level, n=8):** intact − permute = **−3.0426** (std 1.7602, t −4.889, **CI95 [−4.225, −1.915]**, **0/8 seeds positive**). **The permuted controls modestly but consistently exceed the intact trace.**

**Secondary / cell-level contrasts (intact − condition):**

| Contrast | mean | sign | CI95 |
|---|---|---|---|
| intact − permute (pooled, cell) | −3.0426 | 1/16 pos | [−4.293, −1.816] |
| intact − dihedral (seed, n=5) | −2.7103 | 0/5 pos | [−3.821, −1.543] |
| intact − sham_m | −2.0337 | 3/16 pos | [−3.730, −0.186] |
| intact − uniform_magnitude | **−14.5784** | 0/16 pos | [−16.189, −12.807] |
| intact − resource_matched | **−14.5784** | 0/16 pos | [−16.189, −12.807] |
| intact − fresh | −380.019 | 0/16 pos | [−381.139, −378.877] |
| intact − m_ablation | **+10.5080** | **16/16 pos** | [+9.653, +11.392] |

**Structural driver:** `sum_g(intact) = 1.509073` vs `sum_g(uniform mean M) = 1.967930` (mean M 0.007012). Because `g` is **concave**, concentrating the same M on a few cells yields **less** aggregate fertility than spreading it — the intact spatial pattern is *sub-optimal* by construction.

### 11.6 Resource accounting (AC-5 PASS)

Mass balance `regenerated = end − start + harvested` holds per condition; capacity cap (200/cell) is **never approached** (max any ≈ 104). Permutation/rotation/reflection preserve total M and total injected fertility **exactly** (`sum_g` identical to within 1 ULP of summation order; max |Δ| = 2.22e-16). `uniform`/`resource_matched` change `sum_g` (magnitude, not space). The intact-vs-permute gap is **not** a resource-mass artifact (identical start total 1201.062; regeneration slightly favours the permuted side). Fresh-control advantage is a transparent pristine-mass difference (1600 vs 1201), never normalized away. Resource-**mass** matching is distinguished from spatial-**distribution** matching.

### 11.7 Verdict (Stage 3B)

| Criterion | Result |
|---|---|
| AC-V reference validity | **PASS** (max \|Δ\| = 0.0) |
| AC-1 M-dependent ecological effect | **PASS** (intact − ablation +10.508, 16/16) |
| AC-2 spatial information specificity | **FAIL** (−3.043, 0/8 seeds favour intact) |
| AC-3 magnitude control | **FAIL** (−14.578 vs uniform, 0/16) |
| AC-4 surrogate discrimination vs sham | **FAIL** (−2.034 vs sham, 3/16) |
| AC-5 resource accounting | **PASS** (permutation `sum_g` ≡ intact; F ≡ G) |
| AC-6 receiver causality | **PASS** (benefit during receiver segment only) |
| AC-7 reproducibility | **FAIL** (0/8 seeds, 0/5 dihedral favour intact) |
| **OVERALL spatial-information established** | **FAIL** |

**Honest negative (precise).** A spatial permutation that preserves M's exact multiset, total M, and total injected fertility — the cleanest information-destroying control — **matches or slightly exceeds** the intact trace; a uniform-mean surrogate **strongly exceeds** it (concave `g`); sham-M reproduces it. Using the registered interpretation ladder, the highest level supported is **magnitude-dependent environmental benefit** (level 2). Stage 3B does **not** support spatially-structured (level 3) or information-specific (level 4) receiver benefit in this configuration. A first-pass AC-5 "False" was traced to a **1-ULP summation-order artifact** (isometric transforms preserve the `g`-multiset exactly), not a mass difference; the comparison was corrected to `≤ 1e-12` and no result value changed. No parameter was tuned after observing outcomes.

### 11.8 Capability refined (additive to Parts 7/8/9/10)

Parts 7–10 established: (i) realistic mobile agents cannot *write* the trace; and (ii) even a produced trace carries nothing an agent is rewarded for — the benefit is amount-driven. Part 11 adds the **specificity** closure: even the trace's **spatial arrangement** is not exploited — a permuted, uniform, or absent pattern delivers as much (or more) fertility. The barrier is therefore **non-redundancy**, confirmed rather than removed: M must do something the other four fields (and any M-independent surrogate) **cannot**, with the effect carried by the **arrangement**, not merely the aggregate. Training (Stage 5) should **not** be started on this basis; the next justified step remains a **non-redundancy design**.

### 11.9 Boundaries (what this does NOT claim)

This does **not** disprove Phase-3 substrate memory and does **not** prove stigmergy is impossible in UTD. It is a precise negative about the **specificity** of the benefit produced by **this** trace under **this** coupling (single 4×4 grid, single operating point κ=1, no training). There is **no learning** here, so *learned stigmergic coordination* is explicitly out of scope. The negative is partly structural (`g` concave over a bimodal M field) and could differ for a trace whose support better matches the receiver's trajectory — a hypothesis for future work, not a rescue of this result.

**Integrity:** substrate frozen; AC-V bit-identical (0.0) proven in-run across all modes; impulse model unchanged; one frozen producer hand-off reused by all receivers; deterministic receivers over 16 cells; recorded permutation seeds; no best-seed selection. No Minecraft launch; no commit/push; no Git history change. All Stage-3B artifacts are **additive**; Parts 1–10 preserved unmodified. Missing measurements were **not** treated as zero.

---

# Part 12 — Phase 9: Environmental Information Non-Redundancy Audit (theory)

> Full detail: `PHASE9_ENVIRONMENTAL_INFORMATION_NON_REDUNDANCY_AUDIT.md`.
> **Evidence class: ANALYTICAL** (source-level derivations) cross-checked against the frozen empirical record (Parts 1–11). **Additive**; Parts 1–11 preserved unmodified. **No simulation / no training / no Minecraft / no commit.**

## 12.1 Freeze (Step 1) — the M pathway is a completed branch

Declared frozen, not retroactively reinterpreted:

| # | Frozen finding | Verdict |
|---|---|---|
| 1 | Phase 3 — causal substrate memory | CONFIRMED |
| 2 | Phase 4 — learned stigmergy | NEGATIVE |
| 3 | Phase 5 — incentive alignment / causal learning | NEGATIVE |
| 4 | Phase 6 — mobile-agent accessibility + causal utility | NEGATIVE |
| 5 | Phase 7 — dwell audit + informativeness | NEGATIVE |
| 6 | Phase 8 Stage 2 — trace production under alternative interaction models | NEGATIVE |
| 7 | Phase 8 Stage 3 — W2 ecological benefit | PARTIAL (causal, but amount-driven) |
| 8 | Phase 8 Stage 3B — spatial specificity | NEGATIVE |

The substrate **persists** modification and that modification has **causal influence**; **information specificity** has never been established. No frozen equation, threshold, gate, or reward term was changed.

## 12.2 Step 2 — what the substrate can carry

- **Persistence:** YES (M survives the hand-off; `memoryDecayRate = 0.0002`).
- **Causal influence:** YES (Phase 3; Stage 3 `intact − ablation = +10.51`, 16/16).
- **Information specificity:** NOT ESTABLISHED (Stage 3B).

Three objects are distinguished that had been conflated: the **substrate state** (5 fields + 6 hidden accumulators + resource), the **observation** ([A,M,D,B,S,resource]× local+4 neighbours + pos — the 6 accumulators are **not** observed), and the **readout** (rewards + resource regen).

## 12.3 Step 3 — audit result (the Readout-Redundancy Theorem)

Every receiver-visible readout term in the frozen environment is **local, Markov, and (summed) symmetric**:

```
reward    = survival + yield·[HARVEST] + (−0.5)·max(0,ΔD) + 0.3·M·[A<0.01 ∧ M>0.1]
resource' = clip( r + rate·1/(1+A+D), …, cap )
```

The W2 coupling injects `φ(M_c)=κ·g(M_c)` **per cell with no cross-cell term**. **Theorem:** the aggregate fertility `Σ_c φ(M_c)` is a symmetric function of the M-multiset and is therefore **exactly invariant** under any permutation/rotation/reflection; the receiver reward is invariant to first order, with only a policy-mediated second-order residual. Stage 3B confirmed this: permutation preserves `Σg(M)` to 1 ULP and the residual is `−3.04 / 1268 = 0.24 %`, sign *against* intact. **The Stage-3B negative was structurally guaranteed, not an accident of one grid.**

Consequently a non-redundant readout must include ≥1 of: **N1** non-locality (gradient/Laplacian/transport flux), **N2** multi-field non-separability (`1/(1+A+D)`, `min(M/(1+M),D/(1+D))`), **N3** history (hidden accumulators), **N4** a slow field ≠ M (ΔD, regional B, S). **None is wired into reward for the M signal.**

**Distinguishability:** the *state* is non-redundant — aggregate-equal configurations diverge via transport, erosion, Moore pull, and hidden `h` — but the *readout* is not (all local/Markov/symmetric; M term per-cell scalar). So the gap is the **readout**, not the substrate.

## 12.4 Step 4 — mathematical acceptance criterion (NRAC)

A candidate passes iff `E_intact` vs `E_surrogate` satisfy: (1) **exact aggregate equality** (ΣM, ΣD, ΣA, Σresource, mean B, mean S — `≤ 1e-12`); (2) a **witnessed structural difference** in `P`; (3) a **response difference** (95% CI excluding zero, stable sign over ≥8 structure realizations and ≥2 policies) that **vanishes under the `P`-ablation**; (4) **no side-channel** (receiver sees only the shared substrate); (5) **resource neutrality** (explicit accounting). This removes the Stage-3B flaw where the "control" secretly changed the aggregate (`uniform` changed `Σg` via concavity).

## 12.5 Step 5 — Outcome decision

> **OUTCOME B — the existing architecture needs a justified readout extension.**

- **Not C:** the state space provably contains non-redundant degrees of freedom (transport/diffusion/erosion/Moore-pull/hidden accumulators ⇒ aggregate-equal states diverge). The architecture is not fundamentally incapable.
- **Not A:** **no existing receiver-visible readout** satisfies N1–N4 for M; every term is local, Markov, symmetric, and the M term is per-cell scalar. By the Readout-Redundancy Theorem, M's arrangement is **provably invisible to reward** under the current wiring — a **structural** result, not a tuning gap.
- **B — the missing property** is a **non-separable (non-local and/or history-dependent) receiver-utility readout**. The substrate already computes the needed operators; they are simply not connected to reward.

**Proposed extension (derived, not invented) — Structure-Coupled Fertility Readout (SCFR):**

```
φ_SCFR(c) = κ · g(M_c) · ( 1 + λ · min(1, |∇M|_c) )     # |∇M|_c already computed in Stencil.memoryGradient
```

At `λ = 0` this reduces **exactly** to the frozen Stage-3 coupling (baseline equivalence preserved). **Pre-registered falsifiable predictions:** (1) multiset-equal M fields with different `Σ|∇M|` give different reward, sign stable over ≥8 arrangements; (2) effect **vanishes** under the `|∇M|`→mean ablation; (3) **not** reproduced by any magnitude-matched separable surrogate; (4) uniform M sits at the minimum, monotone in `Σ|∇M|`; (5) resource accounting stays neutral. **If 1–3 fail, the M-information pathway closes honestly (Outcome C for M) — no mechanism is to be manufactured.**

## 12.6 Boundaries

No simulation was built or run; no training; the substrate/impulse/thresholds/gates/reward are untouched. This audit does **not** disprove Phase-3 substrate memory and does **not** prove stigmergy impossible in UTD — it localises the gap to the **readout**, which is currently a separable, local, Markov functional. The hidden-accumulator channel (N3) requires a memory-bearing receiver and is reserved for any future trained phase. Effect-size practicality of SCFR is untested here (the substrate is diffusive and may homogenise structure quickly).

---

# Part 13 — Phase 10: Structure-Coupled Readout Validation (SCFR-B, empirical)

> Full detail: [PHASE10_STRUCTURE_COUPLED_READOUT_REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE10_STRUCTURE_COUPLED_READOUT_REPORT.md).
> Registered spec: [PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md).
> **Evidence class: LIVE OBSERVED** (one deterministic run per condition; frozen substrate; byte-identical producer hand-off across all receiver conditions). **Additive**; Parts 1–12 preserved unmodified. No substrate equation, coefficient, gate, threshold, reward term, or observation interface was changed. No Minecraft, no PPO, no commit/push.

## 13.1 Objective and design

Phase 9 (Part 12) proved the Stage-3B negative was **structural**: every receiver-visible readout was local, Markov, and symmetric, so M's arrangement was provably invisible to reward. It proposed a **derived** fix — the **Structure-Coupled Fertility Readout (SCFR)** — and left outcome **B** (a justified readout extension) open. Phase 10 builds the minimal isolated harness that tests whether **one** such extension, the **aggregate-neutral gradient variant SCFR-B**, produces a receiver-detectable effect.

```
G_B(c) = g(M_c) · ( 1 + λ · (h_c − h̄_g) )      h_c = min(1, |∇M|_c)      h̄_g = Σ g·h / Σ g
```

`λ = 0` reduces **exactly** to the frozen Stage-3 coupling. `Σ_c G_B(c) = Σ_c g(M_c)` **exactly** (mass-conserving / aggregate-neutral). `h_c` reproduces `Stencil.memoryGradient`. The readout is applied inside the HARNESS regen step only (`cap_boost = 1 + κ_cap·G`, `regen_boost = 1 + κ_regen·G`); `κ_cap = κ_regen = 1.0`, `M_ref = 0.05`, `λ = 1.0`.

- **Grid:** 16×16 (primary resolution; 4×4 preserved as reference, not compared as interchangeable).
- **Producer:** `patrol_dwell10`, coupling **OFF**, 500 steps → one deep hand-off snapshot, **identical byte-for-byte across every receiver condition**.
- **Receiver:** frozen scripted memoryless policy, 250 steps, from a fixed pre-registered **16-cell** start lattice; **paired by start cell**, `np.random.seed(0)` reset per episode.
- **Conditions/policy:** `intact_B`, `pablation_B` (structure term removed ⇒ `G = g(M)`, same M, same locations), `pnull_s1…s8` (fixed spatial permutation of the same M multiset).
- **Registered but NOT run:** λ-sweep `{0.25,0.5,1.0}`, auxiliary controls (`uniform_B`, `zero_B`, `intact_A`, `lam0_B`, `fresh`), PPO training.

## 13.2 Preconditions — all PASS

| Check | Result |
|---|---|
| AC-0 `scfr_active=False` ≡ `FaithfulMARLEnv` (bit-identical) | **PASS** (Δfield=Δreward=Δresource=0.0) |
| AC-0 `λ=0, B` ≡ frozen Stage-3 (bit-identical) | **PASS** (0.0) |
| AC-0 `λ=0, A` ≡ frozen Stage-3 (bit-identical) | **PASS** (0.0) |
| AC-1 aggregate neutrality of B (incl. `pnull`) | **PASS** (`max|ΣG − Σg| = 4.44e-16`) |
| AC-1 SCFR-A carries aggregate change (reported only) | `ΣG_A − Σg = +0.024161` |
| AC-2 readout does not perturb the substrate | **PASS** (`max|Δfield| = 0.0`) |
| AC-3 structural witness present at hand-off | **PASS** (`Σg_h = 0.024161`, `n_h>0 = 70`) |
| Completeness | **PASS** (30/30 condition-passes = 10 × 3 policies) |

Producer at hand-off: `peak_M = 0.02546`, hotspot `(0,8)`, `n_M>0 = 54`, `Σg = 1.184449`, `h̄_g = 0.020398`, `h_max = 0.024737`, `n_h>0 = 70`. All three AC-0 reductions are **bit-identical to the frozen substrate** (`0.0`) — no parity regression.

## 13.3 Primary contrast — `intact_B − pablation_B` (paired, n = 16/policy)

| policy | mean | std | 95% CI | n_pos/n_neg/n_zero | excludes 0 | scope |
|---|---:|---:|---|---:|---|---|
| **random** | **+0.000046** | 0.000235 | [−0.000069, +0.000161] | 1 / 1 / 14 | **No** | **primary** |
| **resource_greedy** | **−0.000198** | 0.002433 | [−0.001390, +0.000994] | 6 / 2 / 8 | **No** | **primary** |
| myopic_dwell | +0.000000 | 0.000000 | [0, 0] | 0 / 0 / 16 | No | supplementary |
| pooled (48) | −0.000051 | 0.001385 | [−0.000443, +0.000341] | — | **No** | 2 primary + dwell |

The effect is at the **1e-4–1e-3** level against per-start noise of **1e-3–1e-2**; every CI straddles zero. Under `myopic_dwell` the readout difference is **exactly zero at all 16 start cells** (`std = 0`) — the gradient modulation never altered a receiver action. `AC-4 structure_effect_present_pooled = False`. **VERIFIED (negative).**

> **Scope qualification (do not over-read).** This is a result about **SCFR-B at λ=1.0** under **`random` and `resource_greedy`** (with `myopic_dwell` supplementary evidence). It is **not** a verdict on N1 in general: one operator on one trace geometry was tested. The register is: **SCFR-B** — no detectable receiver benefit in the two tested policies; **local-gradient interpretation of N1** — currently unsupported at the tested setting; **N1 spatial information generally** — unresolved; **N2 (joint-field) / N3 (history)** — not tested by this experiment.

## 13.4 Arrangement control — `intact_B − pnull_sX` (reported, NOT interpreted as information)

| policy | per-seed paired means (s1…s8) | sign-stable |
|---|---|---|
| random | +0.0324 ×8 | Yes |
| resource_greedy | +11.64, +7.67, +1.27, +5.12, +5.99, +4.33, +19.62, +3.23 | Yes |
| myopic_dwell | +191.25, +1.88, +1.88, +80.00, +5.63, +81.25, +33.13, +18.75 | Yes |

The arrangement contrast is **large and sign-stable** while the gradient ablation (§13.3) is **null**. This is **not** evidence of spatial information: the permutation control is **confounded by the resource-cap**. The regen step `min(cap, r + rate·inh·boost)` is nonlinear, so relocating the same `ΣG` shifts cap-saturation and hence **total regeneration inflow** (pilot: 32.07 → 43.36, ~35%). The `intact − pnull` differences therefore reflect **amount/location effects on aggregate resource dynamics**, not a recovered spatial-information channel. Recorded for completeness only.

## 13.5 Mechanistic explanation — why the null was structurally expected

Computed on the final hand-off M field:

| quantity | value |
|---|---:|
| `Spearman(M, h)` | **0.9996** |
| `R²` of `h ~ rank(M)` | **0.9993** |
| `Pearson(M, h)` | 0.6753 |

`h_c = |∇M|_c` is a **near-perfect monotone function of the local `M_c`** (99.93% of rank-variance explained by `M` alone). Since `g(M)` is also monotone in `M`, the readout collapses to **a monotone function of `M_c` — a separable per-cell readout** — the exact class the **Readout-Redundancy Theorem** (Part 12.3) excludes. On a single smooth monotone trace, non-locality **degenerates into a relabeling of locality**.

The modulation is also tiny: `h_max = 0.0247`, `h̄_g = 0.0204` ⇒ positive factor ≤ **+0.43 %**, negative ≤ **−2.04 %**, confined to ≤70/256 cells, entering only `regen_rate = 0.02` ⇒ a **sub-1e-4** behavioural lever. `G_max` intact `0.33886` vs pablation `0.33740` (Δ `0.00146`, 0.43%).

## 13.6 Replication and coverage

- **30/30** condition-passes present and verified (10 × 3).
- `random`, `resource_greedy`: complete; **primary decision set**. `myopic_dwell`: complete; **supplementary** (the runner writes JSON exactly once at end-of-`main()` — there is no partial checkpoint — so terminating early would have discarded the entire structured artifact).
- The **eight permutation seeds** are **transformations of one frozen hand-off** (`RandomState(s).permutation` of the same `M`), **not independent environmental realizations**. Their spread is a *transformation* variance, **not** replication variance and **not** a valid estimate of run-to-run variability.

## 13.7 Pre-registered decision gate — outcome

The anticipated branch **"Null effect"** was met (pooled CI straddles zero; both primary policies fail to exclude zero):

- **Do not** proceed to the full matrix (λ-sweep, auxiliary controls) to accumulate more nulls.
- **Do not** tune λ to reverse the sign.
- Record the **local-gradient (SCFR-B) interpretation as unsupported at the tested primary setting**; the negative stands as a valid result.
- **N1 spatial information as a class remains open.** Any future probe would require a producer emitting **non-monotone / multi-source** structure so that `|∇M|` is no longer a function of local `M` before a spatial operator can be non-redundant.

Not launched (per instruction): λ-sweep, auxiliary controls, PPO training.

## 13.8 Verdict and boundaries

| Claim | Class |
|---|---|
| SCFR-B (λ=1.0) shows no detectable receiver benefit under `random` & `resource_greedy` | **VERIFIED (negative)** |
| `myopic_dwell` shows the same null (16/16 exact-zero per-start) | **VERIFIED (supplementary)** |
| Local-gradient interpretation of N1 unsupported at the tested setting | **SUPPORTED** |
| N1 spatial information *generally* unsupported | **NOT ESTABLISHED** (one operator, one trace geometry) |
| N2 (joint-field) / N3 (history) channels ineffective | **NOT TESTED** |
| `pnull` differences demonstrate usable spatial information | **NOT ESTABLISHED — confounded** (resource-cap) |
| Reduction to frozen substrate / aggregate neutrality / substrate invariance | **VERIFIED** |

This does **not** disprove Phase-3 substrate memory and does **not** prove stigmergy impossible in UTD. It is a precise negative about **SCFR-B**, the aggregate-neutral gradient readout, at `λ = 1.0` under two scripted policies — with a mechanistic explanation (the gradient of a single smooth trace is a monotone function of local M, hence separable) that makes the null **structurally expected**, not accidental.

**Integrity:** substrate frozen; AC-0 reductions bit-identical (`0.0`) proven in-run across all three modes; impulse model unchanged; one frozen producer hand-off reused by all receivers; deterministic receivers over 16 cells; recorded permutation seeds; no best-seed selection; **no λ tuning after observing outcomes**. The registered Phase-10 process (`PID 551057`) ran to **natural completion** and was neither signalled nor modified; `phase10_scfr.json` and `phase10_primary.log` are preserved unmodified. No Minecraft launch; no commit/push; no Git history change. All Phase-10 artifacts are **additive**; Parts 1–12 preserved unmodified. Missing measurements were **not** treated as zero.

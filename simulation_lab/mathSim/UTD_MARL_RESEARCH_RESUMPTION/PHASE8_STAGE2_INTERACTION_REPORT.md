# PHASE 8 — Stage 2: Trace-Production Accessibility under Alternative Interaction Models

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Substrate:** FROZEN zero-divergence port ([java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py)) == Java production (`max |Δ| = 0.0`). **No substrate equation, coefficient, formation threshold, decay rate, transport coefficient, spatial stencil, integration ordering, gate, or production Java was changed.**
**Interaction layer:** [phase8_interaction_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase8_interaction_env.py) (`Phase8Env`, subclass of the frozen `FaithfulMARLEnv`; only touches the harness, never the field dynamics).
**Driver:** [run_phase8_stage2_interaction.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase8_stage2_interaction.py) · **Raw:** [stage2_interaction_models.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/stage2_interaction_models.json)
**No training. No Minecraft. No reward modification beyond the authorized travel-cost term. No W2 fertility. No commit/push. Additive artifact.**

---

## 0. Authorized scope (what was tested)

Exactly the matrix authorized for Stage 2 — **memory coupling `off` in every row; W2 not introduced**:

| row | dwell model | impulse model | memory coupling |
|---|---|---|---|
| **Baseline** | off | off | off |
| **A1** | travel cost (`move_cost = 0.5`) | off | off |
| **B1** | off | yield-proportional | off |
| **A1+B1** | travel cost | yield-proportional | off |
| **A2** | renewable site (`fraction = 0.25`, `rate = 0.5`) | off | off |

The substrate qualification rule is **untouched**: `memoryTimerSeconds` accrues `dt = 0.25 s` only while the cell's `prevA ≥ memoryFormationThreshold (0.012)`, resets to `0.0` on any drop, and formation is gated by `ramp_gate(timer, memoryQualificationSeconds=10.0, memoryFormationRampSeconds=5.0)`. **No timer or threshold was relaxed.**

---

## 1. Validity (must hold before any number is trusted)

**AC-V — all-off equivalence.** With every knob at its default, `Phase8Env.step` was run against `FaithfulMARLEnv.step` on an identical 300-step random action sequence:

```
bit_identical = True   max_field_diff = 0.000e+00   max_reward_diff = 0.000e+00   max_resource_diff = 0.000e+00
```
(compared across all five fields **and** `memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE`.)

**Cross-check against the frozen Phase-6 Stage-B baseline.** The `Baseline` row reproduces the Phase-6 Stage-B numbers **exactly** (final max cell M):

| policy | Phase-6 Stage-B `max_cell_M` | Stage-2 `Baseline` `final_M_max` | match |
|---|---|---|---|
| camp | 0.182609 | 0.182609 | ✅ |
| intermittent2 | 0.051032 | 0.051032 | ✅ |
| patrol_dwell10 | 0.031024 | 0.031024 | ✅ |
| patrol_dwell3 | 0.018701 | 0.018701 | ✅ |
| move_harvest_alt | 0.002188 | 0.002188 | ✅ |
| resource_greedy | 0.000008 | 0.000008 | ✅ |

---

## 2. Metric definitions (one correction worth stating)

- **Trace formed** = a cell reaches `peak M ≥ 0.01` (AC-1). This is the **actual** trace indicator.
- **`agent_cell_timer`** = `memoryTimerSeconds` at the cell the agent **occupies** (its own qualification).
- **`any_cell_timer`** = max timer over **all** cells — a *loose upper bound only*.
  > **Caveat (measured, not assumed):** a cell's timer can reach 10 s while `A` sits barely above threshold, producing almost no M (`resource_greedy`: `any_cell_timer = 12.25 s` yet `peak M ≈ 1e-5`). The timer is **necessary but not sufficient** for a trace. All verdicts below use **peak M**, never the raw timer.

---

## 3. Matrix results (500 steps, `4×4`, seed = 0; `random` = 8 seeds)

| config | policy | max dwell (ep) | agent-cell timer (s) | peak M | trace? | #traces | yield | moves | reward |
|---|---|---|---|---|---|---|---|---|---|
| Baseline | resource_greedy | 11 | 2.00 | 1.02e-5 | no | 0 | 1724 | 121 | 1729.2 |
| Baseline | move_harvest_alt | 2 | 74.00 | 0.00219 | no | 0 | 439 | 250 | 443.8 |
| Baseline | patrol_dwell10 | 11 | 112.00 | **0.03102** | **YES** | 4 | 437 | 45 | 441.6 |
| Baseline | patrol_dwell3 | 4 | 112.50 | **0.01870** | **YES** | 4 | 438 | 125 | 443.0 |
| Baseline | random | 14 | 0.50 | 0.0 | no | 0 | 800 | 252 | 804.7 |
| Baseline | camp (ctrl) | 500 | 123.50 | 0.18261 | YES | 4 | 109 | 0 | 114.4 |
| Baseline | intermittent2 (ctrl) | 500 | 121.75 | 0.05103 | YES | 1 | 110 | 0 | 114.6 |
| **A1** | resource_greedy | 11 | 2.00 | 1.02e-5 | no | 0 | 1724 | 121 | 1668.7 |
| **A1** | patrol_dwell10 | 11 | 112.00 | 0.03102 | YES | 4 | 437 | 45 | 419.1 |
| **A1** | camp | 500 | 123.50 | 0.18261 | YES | 4 | 109 | 0 | 114.4 |
| **B1** | resource_greedy | 11 | 2.00 | 1.02e-5 | no | 0 | 1724 | 121 | 1729.5 |
| **B1** | patrol_dwell10 | 11 | 1.50 | **0.0** | no | 0 | 437 | 45 | 442.4 |
| **B1** | camp | 500 | 3.25 | **0.0** | no | 0 | 110 | 0 | 115.0 |
| **A1+B1** | patrol_dwell10 | 11 | 1.50 | 0.0 | no | 0 | 437 | 45 | 419.9 |
| **A1+B1** | camp | 500 | 3.25 | 0.0 | no | 0 | 110 | 0 | 115.0 |
| **A2** | resource_greedy | 12 | 2.00 | 1.06e-5 | no | 0 | 1769 | 119 | 1773.9 |
| **A2** | patrol_dwell10 | 11 | 112.00 | 0.03102 | YES | 4 | 564 | 45 | 569.1 |
| **A2** | camp | 500 | 123.50 | 0.18261 | YES | 4 | 359 | 0 | 363.9 |

*(move_harvest_alt / patrol_dwell3 / random / intermittent2 rows omitted for brevity; full grid in the JSON.)*

---

## 4. Required per-experiment metrics

**Reference for "realistic mobile behaviour":** `resource_greedy` — the forager that mirrors what a PPO / harvest-seeking agent actually does (Phase-6 Stage-B docstring).

### 4.1 Residence-time distribution
- Realistic forager: max dwell **11 epochs (2.75 s)** at baseline; **12** under A2. Never reaches 40.
- `random`: max dwell 8–14 epochs across 8 seeds.
- `move_harvest_alt`: **2 epochs**. `patrol_dwell10`: 11; `patrol_dwell3`: 4.
- Controls: `camp` / `intermittent2` = 500 epochs (never relocate) — used only to prove the measurement reaches the gate.

### 4.2 Percentage of agents reaching the 40-epoch / true gate
- By the **true trace indicator** (peak M ≥ 0.01): `resource_greedy` **0 %** under **every** config; `random` 0 %; `move_harvest_alt` 0 %. Traces form **only** for `camp` (100 %), `intermittent2` (100 %), `patrol_dwell10` (100 %), `patrol_dwell3` (100 %).
- By **agent-cell timer ≥ 10 s**: `resource_greedy` **0 %** (timer peaks at 2.0 s); `random` 0 % (0.5 s). (The loose `any_cell_timer` wrongly reads ≈100 % for movers — see §2.)

### 4.3 Peak M and time-integrated M (Σ M over all cells and steps)
- Forager `peak M`: Baseline **1.02e-5**, A1 **1.02e-5**, B1 **1.02e-5**, A1+B1 **1.02e-5**, A2 **1.06e-5** — i.e. **≈0, unchanged**.
- Forager M-integral: Baseline 3.6806e-3, A1 3.6806e-3, B1 3.6482e-3, A1+B1 3.6482e-3, A2 3.8700e-3.

### 4.4 Number and duration of formed traces (cells with peak M ≥ 0.01)
- Forager / random / move_harvest_alt: **0 traces** in all configs.
- `patrol_dwell10` (Baseline): **4** trace cells, durations **[260, 186, 269, 199]** epochs above 0.01.
- `camp` (Baseline): **4** trace cells, durations **[195, 415, 108, 291]**.

### 4.5 Trace persistence after the producer leaves (steps until M < 0.01)
- `patrol_dwell10` (Baseline): **[1, 29, 7, 18]** steps — i.e. persistence is short (≤ ~0.5–7 s).
- `camp` (Baseline): **[1]** (the single producing cell is still held at end-of-run).

### 4.6 Production differences across seeds
- Only `random` uses env RNG. Across **8 seeds**, `random` peak M = **0.0 for every seed** (max dwell 8–14). All deterministic policies are seed-invariant (env reset is deterministic). **No seed produces a mobile-forager trace.**

### 4.7 Resource consumption and travel economics
- Forager yield: Baseline/A1/B1 **1724**; A2 **1769** (moves 121 → 119).
- Forager travel: **121 moves**; under A1 this costs **−60.5** reward.
- A1 economics probe (dwell-seeking forager vs roamer, `myopic_dwell`):

| move_cost | policy | reward | moves | yield | travel paid |
|---|---|---|---|---|---|
| 0.0 | myopic_dwell (dwell) | 1605.0 | 18 | 1600 | 0.0 |
| 0.0 | resource_greedy (roam) | 1729.2 | 121 | 1724 | 0.0 |
| 0.5 | myopic_dwell (dwell) | **1596.0** | 18 | 1600 | 9.0 |
| 0.5 | resource_greedy (roam) | **1668.7** | 121 | 1724 | 60.5 |

→ At the registered `move_cost = 0.5`, **roaming still out-earns dwelling** (1668.7 > 1596.0). The travel cost penalises the roamer 6.7× more than the dweller, but it does **not** flip the optimum.

---

## 5. Mechanism-by-mechanism assessment

### A1 — travel-cost foraging (`move_cost = 0.5`)
- **Production is byte-identical to Baseline** for every policy (peak M, M-integral, yields, moves all unchanged). A1 is a **reward-only** lever; the fixed policies do not read reward, so no behaviour changes.
- **MVT / dwell-vs-roam check:** dwell emerges only if staying becomes reward-optimal. It does **not** at `move_cost = 0.5` (1668.7 roam vs 1596.0 dwell).
- **No hidden dwell bonus was added** — the only reward change is `−move_cost` on actual movement (a cost, not a bonus). ✔ per authorization.
- **Verdict:** *inert in Stage 2; dwelling is not yet reward-optimal.* A1's dwell-emergence can only be evaluated after learning (Stage 6) **and** would require a larger travel cost than 0.5.

### B1 — yield-proportional impulse
- **Production is destroyed**, including for stationary controls: `camp` peak M **0.183 → 0.0**, `patrol_dwell10` **0.031 → 0.0**, `intermittent2` **0.051 → 0.0**.
- **Mechanism:** `impulse = impulse_per_yield · yield`. At full yield this equals the baseline impulse; but as a patch depletes, `yield → 0 ⇒ impulse → 0`, so `A` collapses and the qualification timer **resets** (camp `any_cell_timer` 123.5 s → 3.25 s). The baseline's *constant* impulse (even on a depleted cell) is precisely what sustained conditioning.
- **Per the authorization ("can the new mapping maintain the A-floor during realistic short interruptions without changing the timer?")**: **No.** B1 does not maintain the A-floor; it removes the only propagation mechanism. The qualification timer/thresholds were **not** relaxed.
- **Verdict:** *B1 fails in isolation and is actively harmful.* A pre-registered negative (§9.1 of the design spec), now measured.

### A1 + B1
- B1-dominated: identical to B1 (production collapsed). Reported separately; **not** used to conceal either independent failure.

### A2 — renewable-site foraging (`fraction = 0.25`, `rate = 0.5`)
- **M production is identical to Baseline** for every policy; behaviour is nearly unchanged (forager moves 121 → 119, yield 1724 → 1769).
- Resource dynamics *did* change (camp yield 109 → 359) but the added flow is too weak to alter dwell/gate behaviour.
- **Accessibility frontier** (dwell-seeking forager, the environment's ceiling) — reaching the gate needs a strong flow:

| renewable_rate | peak M | trace? | total yield (amplification) |
|---|---|---|---|
| 0.0 | 1.8e-12 | no | 1600 (1.00×) |
| 0.5 | 1.2e-8 | no | 1630 (1.02×) |
| 2.0 | 1.8e-6 | no | 1790 (1.12×) |
| 5.0 | **0.0116** | **YES** | 3410 (**2.13×**) |
| 10.0 | **0.1826** | **YES** | 5000 (**3.13×**) |

- **Verdict:** *A2 is null at the registered rate.* It enables trace formation only at `rate ≥ 5`, and only at the cost of **2.1–3.1× total-resource amplification** — the "uncontrolled resource amplification" the programme warns against.

### B1 impulse multiplier frontier (context)
With the dwell-seeking forager, B1 needs grossly inflated impulse to form any trace: `×1 → M ≈ 1e-12`, `×2 → 4.9e-4`, `×5 → 0.0244`, `×10 → 0.0695`. Reaching a trace under B1 therefore reduces to *making the existing M numerically larger* — explicitly not the programme's goal.

---

## 6. Verdict against the Stage-2 acceptance criterion

> **Criterion:** *At least one alternative interaction model must demonstrate repeatable trace formation (peak M ≥ 0.01) under realistic mobile-agent task behaviour, without changing the substrate's qualification rules.*

**NOT MET.**
- Realistic forager (`resource_greedy`): **no trace** under **any** model — peak M ≈ 1e-5, unchanged from Baseline (`forager_enabling_configs = []`).
- Comparative read (does an alternative enable a trace where Baseline does not?): **`enabling_alternative_policy_pairs = []` → not met.**
- The only trace-forming policies (`camp`, `intermittent2`, `patrol_dwell10/3`) **already formed traces at Baseline**; the alternatives neither extend trace formation to a realistic forager nor create it where Baseline lacked it. A1/A2 leave production identical; B1 removes it.

This is a **valid negative result** and is reported as such — no parameters were tuned to force a pass, and the qualification rules were kept frozen.

---

## 7. Interpretation (what the evidence supports)

1. **Trace production for a genuinely mobile forager is blocked at the interaction-model level, and none of the three authorized levers unblocks it at the registered parameters.** A1 is a reward incentive that cannot act without learning (and is not yet reward-optimal at cost 0.5); A2 needs resource amplification to bite; B1 removes conditioning.
2. **A previously under-stated capability is now precise:** the gate is *per-cell* and its timer can accrue at cells the agent has **left** (held above `A ≥ 0.012` by diffusion). This is why a **semi-stationary** patrol (`dwell = 10` then step) *does* form traces (`peak M ≈ 0.031`, ≥ 4 cells) even though it relocates — whereas the fast forager (agent-cell timer 2.0 s) does not. The operative requirement is therefore not "camp forever" but **"keep each cell's A above 0.012 for ~10 s"**, i.e. slow, dense, repeated working of a neighbourhood.
3. **The baseline's *constant* per-harvest impulse is load-bearing.** Yield-proportional mapping (B1) breaks exactly the property (steady impulse on partially-depleted ground) that makes the gate reachable at all.
4. **Per the standing rule**, "an agent standing over a trace is not evidence of stigmergy"; Stage 2 is only about **production**. Even the patrol traces are produced by a single scripted agent and are **short-lived** (persistence ≤ ~0.5–7 s), so they are not yet coordination evidence.

---

## 8. Bearing on the workstreams (no action taken; for the record)

- **W1-A (A1):** a reward-only dwell incentive is inert without learning and is not yet reward-optimal at `move_cost = 0.5`. If A1 is to be pursued, it must be evaluated under learning (Stage 6) and/or at a higher travel cost — neither was done here (Stage 2 forbids training and did not tune).
- **W1-B (B1):** fails in isolation; the impulse interface cannot repair the temporal gate (as pre-registered). Do **not** relax the timer to rescue it.
- **A2:** not selected at the registered parameters; its frontier shows the only working regime is resource amplification, which is disallowed.
- **W2:** untouched (Stage 2 forbids it).

**Next operation is unchanged from the authorization:** Stage 2 is complete as a **reported result**; the decision on whether/how to proceed to Stages 3–5 rests with the owner.

---

## 9. Provenance

- Driver: [run_phase8_stage2_interaction.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase8_stage2_interaction.py)
- Raw: [stage2_interaction_models.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/stage2_interaction_models.json)
- Interaction layer: [phase8_interaction_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase8_interaction_env.py)
- Spec: [PHASE8_TWO_WORKSTREAM_DESIGN_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE8_TWO_WORKSTREAM_DESIGN_SPEC.md)
- Frozen reference: [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py), [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py)
- Reused policies (no drift): [run_phase6_stageB_production.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase6_stageB_production.py)

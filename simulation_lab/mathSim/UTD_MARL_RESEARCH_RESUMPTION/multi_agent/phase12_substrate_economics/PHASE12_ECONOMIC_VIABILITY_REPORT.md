# Phase 12 — Substrate Interaction Economics and Viability Report

**Deliverable 1 of `phase12_substrate_economics/`.**
**Verdict: `CONDITIONALLY_VIABLE`.**
An independent, read-only audit of the frozen UTD environment. No production equation, coefficient,
reward, observation, action, or historical artifact was modified; no MARL campaign and no Minecraft
session was launched; nothing was committed.

---

## 0. Executive findings (short version)

1. **The reward model is exactly reconstructed and verified** (`max_abs_residual = 0.0`, 120 records).
   Harvest (`0.1`/step) and recovery (`0.3·M`/step) are **mutually exclusive** at a cell/step.
2. **Break-even is a per-step condition: `M > 1/3`.** (The prior audit's "horizon too short" framing
   was wrong; it wrongly assumed the receiver could not harvest during non-rest steps.)
3. **`M > 1/3` is reachable with unchanged coefficients** (single sender at dwell ≥ 200; saturation ≈ 2.0).
   The earlier short-dwell TRACE strategy was inferior **because its dwell (150) left `M = 0.2649 < 1/3`** —
   a dwell artefact, not an economic ceiling.
4. **The sender's influence is real but mostly self-substitutable.** When the receiver merely rest
   *next to* a sender's separate trace, the sender-attributable gain is only **+4.76** (88.7 % of the
   receiver's `+42.27` is self-conditioning at its own cell).
5. **Co-located joint deposition is the one regime with a material inter-agent increment.** When both
   agents deposit on the **same** cell, the shared memory roughly doubles the receiver's recovery
   (`+37.97` sender-attributable vs suppress; combined `+73.07` over both-local at R = 100).
6. **The interaction is one-sided.** The sender's own return is **≈ 0** (or slightly negative); there
   is **no mutually beneficial** regime. The reward is creator-agnostic and cell-local, so the sender
   cannot appropriate any value it creates.
7. **The dominant limiter is spatial (co-location of deposition).** Temporal (dwell / activation
   latency) is secondary but controllable; the W2 resource-coupling channel is inert (coupling-on ≡ off).

---

## 1. Exact research question

> Does the existing UTD environment contain naturally occurring spatial, temporal, resource, and
> substrate conditions under which **exploiting another agent's substrate modification is economically
> competitive with independent resource harvesting**?

Tested without assuming "yes" and without altering the production equations or forcing coordination
through new channels.

---

## 2. Source inventory (evidence integrity)

| item | value |
|---|---|
| repo / subtree | `/home/lenovo/Git/new_world`, `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION` |
| branch / commit | `defect-correction-baseline` / `e85124f4f4a00077bba9a9f4eee0b6326952835c` |
| working tree | clean except two **untracked** audit dirs; no tracked file modified |
| frozen sources | 10 files, `all_ok = true` (see `evidence_manifest.json`) |
| previous audit dir | `multi_agent/self_conditioning_experiment/` |
| this audit dir | `multi_agent/phase12_substrate_economics/` |

Prior report claims were re-checked against source and recorded data, not accepted at face value.

---

## 3. Verified equations

```
reward:      r_i = 0.01·survival + 1.0·min(0.1,res)·[HARVEST] − 0.5·max(0,ΔD)
                  + 0.3·M_here·[A_here < 0.01 ∧ M_here > 0.1]
harvest:     0.1 / step  (full cell)
recovery:    0.3·M_here / step   (eligible)
break-even:  0.3·M > 0.1  ⟺  M > 1/3            (per step, per cell)
```

Empirical verification: `phase_A.empirical_verification` — `n_records = 120`,
`max_abs_residual = 0.0`, all sub-checks `true`. Details: `reward_model_reconstruction.md`.

---

## 4. Experimental design

Read-only instrumented episodes on the frozen env (`p12_common.run_episode`), scripted deterministic
policies, matched initial conditions, matched horizons, explicit `sender present` /
`sender suppressed` controls. Because the env is deterministic, treat each **(geometry, schedule,
resource)** tuple as one experimental unit (see `statistical_methodology.md`).

Arms used across phases:

| arm | description |
|---|---|
| `local_stat` | receiver harvests its own cell the full horizon (independent baseline) |
| `local_rot` | receiver harvests, rotating every 20 steps |
| `trace_idle` | receiver rests from t=0 then relocates (the ORIGINAL wasteful arm) |
| `trace_hrest` | receiver harvests locally until `t_move`, then relocates to the trace cell and rests |
| `trace_hrest_suppress` | as `trace_hrest` but **agent-0 impulse withheld** (attribution) |
| `self_own` | receiver harvests its own cell, then rests there (**self-conditioning control**) |
| joint regimes | both agents co-harvest one cell for `D` steps; one vacates, one rests on the co-built cell |

---

## 5. Complete configuration results

### 5.1 Spatial accessibility (`phase_B`)

Trace peak `M` by distance from the deposition cell (single sender, dwell 150):

| d | 0 | 1 | 2 | 3 | 4 | 7 |
|---|---|---|---|---|---|---|
| peak M | 0.2648646601 | 0.031695885 | 0.0023598334 | 0.0001038995 | 3.1085e-06 | 6.811e-07 |

Only **d = 0** exceeds `gate_M = 0.1`. Trace at d=0 never drops below the gate within 800 steps
(`center_steps_to_drop_below_gate_M = null`); eligibility window after departure = **570** steps,
first-eligible latency = **80** steps (activation decay). Full analysis: `spatial_accessibility_analysis.md`.

### 5.2 Break-even (`phase_C`)

- `M_break-even = 0.33333333333333337` (= 1/3); best achievable `M = 2.0926286875`; bound ≈ 2.0.
- single-sender dwell crossing break-even = **200** (peak `M = 0.4015636729`).
- `question_7_competitive_without_coefficient_change = true`.
- Crux sweep `trace_hrest − local`: R=100 `+42.27201240555961`, R=10 `+44.46689960385213`,
  R=1 `+53.00298673330337` (all `viable: true` under the *uncorrected* estimand).

### 5.3 Self-conditioning control (decisive; `phase12_selfcondition_control.json`)

| R | trace − local | self_own − local | **trace − self_own** |
|---|---|---|---|
| 100 | +42.272008768270055 | +37.51296613823956 | **+4.759042630030493** |
| 10 | +64.71809513445973 | +59.95905250442939 | **+4.7590426300303506** |
| 1 | +64.71809513445976 | +59.9590525044294 | **+4.759042630030365** |

The naive `trace − local` margin is a **false positive** for inter-agent value: ~88.7 % is reproduced
by the receiver at its own cell; the sender's *separate* trace adds only **+4.76**.

### 5.4 Joint co-located regime (`phase12_joint_deposition.json`)

| R | arm | receiver total | receiver recovery | eligible steps |
|---|---|---|---|---|
| 100 | `both_local_baseline` | 87.99534730625949 | 0 | 0 |
| 100 | `C_suppress` (no sender impulse) | 123.49585271088026 | 75.50029672807236 | 316 |
| 100 | `S_self_conditions` (own separate cell) | 122.84428749187775 | 74.84873595171348 | 313 |
| 100 | `A_joint` (co-built cell) | 161.46841952085245 | 113.47305846048776 | 301 |

Derived (R = 100): `receiver_joint−suppress = +37.97256680997219`,
`receiver_joint−self = +38.6241320289747`, `receiver_joint−local = +73.47307221459296`,
`combined_jointA−both_local = +73.06923283578016`.
At R = 1: `receiver_joint−suppress = +37.97256680997221`, `receiver_joint−self = +27.518527703718533`,
`combined_jointA−both_local = +89.6462515743315`.

### 5.5 Sender/receiver accounting (`phase12_sender_accounting.json`, R = 100)

`receiver_gain_vs_local = +42.272008768270055`; `sender_gain_vs_local = +4.986087205338663e-07 ≈ 0`;
`combined_gain_vs_both_local = +2.2719593530970315` (sender rests) / `+41.89830090126378`
(sender continues). Details: `sender_receiver_accounting.md`.

### 5.6 Causal / coupling integrity (`phase_F`)

`trace_recovery_delta` identical with coupling on and off (`35.245020629045335` both) → the W2
succession-fertility channel is inert for this result.

---

## 6. Break-even derivation (summary)

```
recovery > harvest   ⟺   0.3·M > 0.1   ⟺   M > 1/3   (per step, per cell)
```
Viability of a *receiver* requires only that the cell it rests on carries `M > 1/3`. That is reachable
with a single sender at dwell ≥ 200 and trivially reachable when two agents co-deposit on one cell.
The full 8-question derivation and the break-even table are in `break_even_analysis.md`.

---

## 7. Causal limitations

- The estimand is **"the sender-impulse-attributable difference in receiver recovery reward under the
  tested matched-action conditions"** — a *total contrast under matched conditions*, **not** a claim
  that "memory alone caused the effect".
- `suppress_agents=(0,)` withholds **only** agent-0's impulse while preserving occupancy, movement,
  collisions, resource depletion, and timing.
- Counterfactual shadow-field differences are **configuration-specific**, not universally additive.
- The reward is **creator-agnostic**: a receiver's resting reward does not depend on *who* deposited
  the `M`. This is why self-conditioning dominates the sequential case and why the sender captures no value.

---

## 8. Statistical limitations

- The eight geometries and all schedules are **fixed deterministic configurations**, not a random
  sample. No population inference is made; no t-/bootstrap interval is reused.
- The true experimental unit is a **configuration**; timesteps within an episode are not independent.
- No p-value is reported because no defensible inferential population exists. Results are
  **descriptive** (min/max/mean/median/sd over the tested configurations). See `statistical_methodology.md`.

---

## 9. Final scientific assessment (Phase H)

1. **Does the existing substrate support measurable sender-to-receiver influence?**
   **Yes** — a measurable sender-impulse-attributable difference in receiver recovery reward exists
   (+4.76 separate-cell-line; +37.97 co-located).
2. **Under what spatial/temporal conditions?** Only when the receiver **rests on the deposition cell**.
   Material inter-agent value requires **both agents to deposit on that same cell**. Temporally: single-sender
   onset at dwell ≥ 200; an 80-step activation-decay latency before the gate opens.
3. **Mediated by M, activation eligibility, or other fields?** Dominantly **memory magnitude `M`**.
   Activation eligibility contributes the start-latency and the harvest/recovery mutual exclusion.
   The W2 resource channel is **inert** (coupling-on ≡ off).
4. **Why was the receiver's TRACE strategy economically inferior?** At the prior audit's dwell of 150,
   `M = 0.2649 < 1/3` ⇒ recovery `0.0795`/step < harvest `0.1`/step; and the *idle* trace arm wasted the
   horizon resting (43.24). It was a **dwell/timing artefact**, not a structural impossibility.
5. **Analytical break-even?** **`M > 1/3`** per step.
6. **Does any existing-parameter regime reach break-even?** **Yes** — for the criterion `M>1/3` in
   general, and for *material inter-agent* advantage specifically in the **co-located joint-deposition**
   subset. Not in the sequential/single-cell case.
7. **Can sender and receiver both benefit?** **No** — sender benefit ≈ 0/negative; the interaction is a
   one-sided externality (receiver-positive, sender-neutral).
8. **Is the limitation primarily spatial, temporal, economic, or combined?** **Spatial is dominant**
   (deposition co-location), **temporal secondary but controllable** (dwell ≥ 200; 80-step latency),
   **economic structural** (creator-agnostic, cell-local reward ⇒ no sender payoff).
9. **Does the evidence justify a new learned MARL experiment?** **Not yet.** Learning agents would not
   change the reward economics: with no sender payoff and creator-agnostic recovery, a learned policy
   has no gradient toward creating traces for others. A campaign would test a mechanism with no
   economic incentive to exploit it.
10. **Next scientifically justified intervention?** Establish whether **co-location arises naturally**
    from the resource geometry (e.g. a localized/scarce resource that forces convergence) in a **small,
    controlled, no-scripted-communication** test. Only if co-location is natural, and only to make the
    interaction *mutually* beneficial, consider a sender-side incentive — an **architectural** change,
    not a coefficient tweak.

---

## 10. Final verdict

### `CONDITIONALLY_VIABLE`

**Justification (from evidence, not desire):**

- A positive net economic advantage **does exist** under a **clearly identified subset** of existing
  operating conditions: **two agents co-located on the same cell, jointly depositing for an extended
  dwell (≥ ~200 steps)**, after which one rests on the co-built cell.
  - Receiver beats its own **self-conditioned** alternative by **+38.62** (R = 100) and its **LOCAL**
    alternative by **+73.47**; combined output beats the both-local baseline by **+73.07**.
  - This holds with **unchanged** equations and coefficients; no channel was added.
- It does **not** hold in the general/sequential case, where the receiver's own deposition substitutes
  for the sender's (sender-attributable margin `+4.76`, 88.7 % self-generated).
- The advantage is **one-sided**: the sender's own return is ≈ 0, so the interaction is **not mutually
  beneficial** and requires an exogenous reason to co-locate.

Why not `VIABLE`: the advantage is not general (sequential case is self-conditioned) and not mutually
beneficial. Why not `MECHANISTICALLY_VALID_BUT_ECONOMICALLY_UNVIABLE`: the joint regime **does**
produce competitive economic returns for the receiver (it beats both LOCAL and self baselines), so the
"no regime produces competitive returns" premise is false. Why not `INCONCLUSIVE`: the mechanism and
its economics are both established by direct measurement.

---

## 11. Next-phase recommendation

1. **Do not change the UTD field equations, memory persistence, transport channel, sender identity,
   observation radius, or recovery coefficients** — the audit gives no justification.
2. **Test whether co-location is naturally occurring** under existing physics: a small, controlled,
   no-communication experiment with a **localized / scarce resource geometry** that might force
   convergence, reporting every configuration (including negatives). This directly answers whether the
   `CONDITIONALLY_VIABLE` subset is reachable in practice.
3. **If (and only if) co-location is natural**, the scientifically justified extension is an
   **architectural** sender-side payoff coupling (making the interaction mutually beneficial), followed
   by a pre-registered MARL campaign — not before.
4. Preserve the distinction between **physical substrate interaction → receiver access → measurable
   causal influence → economic viability → learned coordination**; Phase 12 establishes the first four
   for the identified subset and **neither claims nor establishes** the fifth.

---

## 12. Deliverables index

| # | file |
|---|---|
| 1 | `PHASE12_ECONOMIC_VIABILITY_REPORT.md` (this file) |
| 2 | `reward_model_reconstruction.md` |
| 3 | `spatial_accessibility_analysis.md` |
| 4 | `break_even_analysis.md` |
| 5 | `sender_receiver_accounting.md` |
| 6 | `statistical_methodology.md` |
| 7 | `evidence_manifest.json` |
| 8 | `results/phase12_results.json` (+ 3 supplementary result files) |
| 9 | analysis scripts `p12_common.py`, `p12_experiments.py`, `p12_sender_accounting.py`, `p12_selfcondition_control.py`, `p12_joint_deposition.py`, `p12_smoke.py` |
| 10 | `test_phase12_analysis.py` (67 checks, all passing) |

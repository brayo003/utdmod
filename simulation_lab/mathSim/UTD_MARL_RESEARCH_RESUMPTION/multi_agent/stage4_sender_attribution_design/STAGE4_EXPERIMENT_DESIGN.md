# UTD-MARL — Stage 4: Sender Attribution Feasibility Experiment Design (RG-2)

**Kind:** experiment-design & preregistration task. **Not** an execution task.
**Date:** 2026-12-13. **Preregistration status:** NOT binding (see §13 / `STAGE4_DECISION.json`).
**Directory:** `multi_agent/stage4_sender_attribution_design/` (pure additive; nothing else touched).
**Predecessor:** Stage 3 audit — `multi_agent/stage3_feasibility_audit/STAGE3_FEASIBILITY_AUDIT.{md,json}`.

Evidence vocabulary: **OBSERVED** / **RECOMPUTED** / **MODEL-BASED** / **HYPOTHESIS** / **UNKNOWN**.
Design vocabulary: **REGISTERED** (frozen input) / **PROPOSED** (this design) / **UNRESOLVED**.

---

## 0. Executive summary

A **causally identifiable** RG-2 experiment *can* be designed without changing the production
environment, because the production environment already exposes the exact lever needed: a per-agent
**impulse-suppression** switch (`MATwoAgentEnv._suppress`, used by the registered Arm-D control) that
withholds a chosen agent's *substrate* contribution while leaving that agent's **movement, collision
occupancy and resource depletion identical**. This yields the matched counterfactual the Stage 3 audit
demanded: *the same receiver, the same trajectory, the same resource history, but no sender-created
substrate.*

The central problem remains **structural**: the recovery reward is **creator-agnostic**
(`reward_recovery · M · [A<0.01 ∧ M>0.1]`) and deposition is added **even at zero yield**, so the
receiver can self-build the very trace it is meant to read. The design therefore makes the **matched
self-trace counterfactual (Arm B)** — not total recovery — the primary comparator, and holds the
receiver's action sequence fixed so that the primary estimand is a **pure sender-attributable reward
decomposition**.

**Design verdict: DESIGN_READY_FOR_HUMAN_REVIEW**, with one registered residual confound
(the estimand is confined to **single-cell** exploitation; multi-cell propagation is out of scope, per
the Oracle V2 constraint).

---

## 1. Scientific rationale

The Stage 3 audit established (OBSERVED):

1. The recovery reward is creator-agnostic.
2. Any agent can deposit via `HARVEST` even at zero yield (`ext[(x,y)] += impulse_magnitude`,
   unconditional on `yield`).
3. A receiver can therefore build and exploit **its own** trace.
4. B6 measured a sender-attributable advantage of **+0.002826** against a practical margin of **5.0**.
5. Oracle V2 showed useful memory is spatially concentrated at the deposition cell (≤1 eligible cell at
   T_dwell 300/400; widening governed by diffusion/decay).
6. The valuable deposition cell was **collision-blocked** while the sender rested on it.
7. Accessible neighbouring trace cells were economically dominated by harvesting.

RG-2 (dwell-then-**leave**) is the minimal coefficient-free candidate that removes item 6 (the sender
vacates the target) without touching any UTD equation, coefficient, reward or observation dimension.
The question this design must answer, causally:

> **When a sender creates a UTD trace and vacates its deposition cell, can a separate receiver obtain
> a meaningful *productive* advantage from the sender-created trace over a matched receiver that
> creates and exploits its own trace?**

---

## 2. Repository & provenance state (initial checks)

| Item | Value | Source |
|---|---|---|
| Repository root | `/home/lenovo/Git/new_world` | `git rev-parse --show-toplevel` |
| Branch | `defect-correction-baseline` | OBSERVED |
| HEAD | `8dc40b65f242367f932354527c5ffe42bb971521` | OBSERVED (== B6 archival commit) |
| Working tree | clean; only untracked audit directories | `git status --short` |
| B6 archival commit | `8dc40b6` present (`commit`) | `git cat-file -t 8dc40b6` |
| Stage 3 artifacts | `multi_agent/stage3_feasibility_audit/STAGE3_FEASIBILITY_AUDIT.{md,json}` | OBSERVED |
| Oracle V2 artifacts | `multi_agent/pre_b6_oracle_v2/ORACLE_V2_{DECISION,REPORT,EXPERIMENT_SPEC,CALIBRATION}.*` | OBSERVED |

Expected HEAD == B6 archival commit is satisfied. **No discrepancy to report.**

---

## 3. RG-2 reconstruction (from actual implementation)

### 3.1 Sender protocol (agent 0), built on the production `ScriptedSender`

Reuse the registered production navigation (`ma_sender.ScriptedSender.act`: axis-first — x first, then
y). Define a new, additive `DwellThenLeaveSender` (design-only; to be implemented in the registered
stage, **not now**), analogous to the existing `DwellThenRestSender`:

1. **Approach** — `ScriptedSender.act` until the sender reaches `target` (bit-identical approach).
2. **Dwell/deposit** — emit `HARVEST` for exactly `T_dwell` steps counted from arrival (builds A, then
   M at the target).
3. **Leave** — navigate axis-first from `target` to the registered `park` cell (moves only; movement
   does **not** deposit — deposition is `HARVEST`-only).
4. **Park** — `REST` at `park` for the remainder (no deposition; no further substrate change).

### 3.2 Registered configurations (reused from the frozen Oracle V2 spec)

Unit of analysis = `(target, receiver_start, park)` triple. Targets & receiver starts are the **8 frozen
Oracle V2 configs** (C1–C8, all Manhattan 7). `park` is derived deterministically as
`park = target − 12·unit(offset)` (the direction opposite the receiver's approach), giving Manhattan
distance exactly **12** from the target and lying inside the 32×32 grid:

| id | target | receiver_start | offset | park (derived) | \|park−target\|₁ |
|---|---|---|---|---|---|
| C1 | (16,16) | (16,23) | (0,+7)  | (16, 4) | 12 |
| C2 | (12,13) | (5,13)  | (−7,0)  | (24,13) | 12 |
| C3 | (20,14) | (27,14) | (+7,0)  | (8,14)  | 12 |
| C4 | (13,20) | (13,27) | (0,+7)  | (13, 8) | 12 |
| C5 | (19,19) | (19,12) | (0,−7)  | (19,31) | 12 |
| C6 | (16,20) | (23,20) | (+7,0)  | (4,20)  | 12 |
| C7 | (12,20) | (5,20)  | (−7,0)  | (24,20) | 12 |
| C8 | (20,19) | (27,19) | (+7,0)  | (8,19)  | 12 |

### 3.3 Park-distance sufficiency (verified against the actual mechanics)

- **Observation isolation.** The receiver's observation is **radius-1 von-Neumann** (self + N,S,W,E);
  no sender coordinates/state are ever encoded (`b51_obs_adapter.obs_layout(): sender_state_present =
  False`). The parked sender emits only `REST` → **no deposition at `park`**, so its substrate
  footprint is null regardless of distance. Distance ≥12 is therefore *more than sufficient* for
  observation isolation.
- **Collision isolation.** A destination proposed by >1 agent is entered by none
  (`ma_env.step` lines 202–207). With the sender ≥12 cells away from the receiver's route to the
  target, no co-location is possible. The **binding** requirement is only that the sender no longer
  occupies `target` at the receiver's arrival — achieved the moment the sender steps off `target`.
- **Departure does not contaminate.** Movement deposits nothing; the trailing `REST` deposits nothing.
  Verified against `ma_env.step` (deposition is inside `if a == HARVEST`).

### 3.4 Target state at receiver arrival (RECOMPUTED from parameters)

- **A (activation)** at the target is no longer driven after departure; it relaxes below the recovery
  threshold (`A < 0.01`) over a bounded interval (Oracle V2 / B6: target A_final ≈ 2.8e-5; eligibility
  window ~217–316 steps). → a **readiness wait** exists.
- **M (memory)** at the target persists (decay `0.0002·1/(1+0.8D)`; half-life ≈ 3.5e3 epochs ≫ 800-step
  horizon). → a **wide exploitation window** (M ≫ 0.1).
- Therefore the exploitable window = `[t: A<0.01 ∧ M>0.1]`, which the design must measure, not assume.

---

## 4. Experimental arms

All arms share: horizon **800**, receiver action budget **800**, IC-0 (blank substrate, resource 100.0
everywhere), sender movement schedule, receiver start, reward accounting, and the same per-config RNG
schedule. Arms differ **only** in the single factor named.

| Arm | Sender substrate | Receiver policy | Single factor vs Arm A |
|---|---|---|---|
| **A** — sender trace, sender departed | deposited at `target`, then vacated | registered π | (reference) |
| **B** — matched self-trace baseline | **suppressed** (`_suppress=(0,)`); sender still moves & depletes resource identically | **same π, same action sequence (replay)** | sender substrate removed |
| **C** — no-trace productivity floor | none (sender fully absent) | local-harvest `R0` | no trace, no self-conditioning exploit |
| **D** — scrambled/relocated control | deposited at `target` | same π but **M-observation scrambled** (`scramble_m_obs=True`) | spatial correspondence of M destroyed; M multiset + temporal stats preserved |
| **E** — privileged sender-trace oracle | deposited at `target`, then vacated | oracle: knows `target` + raw A,M; navigates there and **RESTs; never HARVESTs** | receiver privilege + no self-deposition |

**Arm B is the decisive control.** `_suppress` withholds only the substrate impulse
(`ma_env.step` lines 219–221: resource depletion is *outside* the suppression guard), so in Arm B the
sender still depletes resource at the target exactly as in Arm A. Thus Arm A − Arm B differs **only**
by the presence of sender-created substrate — no resource, collision, timing or movement difference.

**Arm D** is an **interface-level** control: the production substrate is untouched; only the M channel
*reported inside the receiver's observation blocks* is permuted (`b51_obs_adapter.B51DirectMEnv._block_on`).
It preserves the M multiset and per-step temporal statistics but destroys spatial correspondence.
*Limitation (declared):* it is an observation-path control, not a substrate-relocation control; the
relocated-trace variant (deposit at a non-target cell) is offered as a registered alternative in §6.

**Arm E** declares its privileges explicitly (§10) and, by construction, **cannot** claim self-generated
recovery as sender-attributable (it issues no `HARVEST`).

---

## 5. Primary estimand and reward accounting

### 5.1 The comparability problem (must be resolved before the expression is used)

The naive `Δ_sender = R_A − R_B` is only valid if the two terms are genuinely comparable. The design
**fixes the receiver's action sequence** so the receiver's **trajectory, collisions and self-trace are
bit-identical** across arms; the *only* difference is the sender's substrate contribution.

### 5.2 Primary estimand (sender attribution, fixed behavior)

**REGISTERED primary estimand**

```
Δ_sender(c) = R_rec^A(c) − R_replay^B(c)
```

- Run Arm A with receiver policy π on config `c`; **record** the receiver's action sequence
  `a_1..a_800` and positions.
- Run Arm B on config `c` with the sender's substrate suppressed, and **force** the receiver to
  **replay** the recorded `a_1..a_800`.
- Because sender movement and receiver actions are identical and the park is ≥12 away (no collision
  difference), the receiver's positions are identical; hence `Δ_sender(c)` isolates the **reward
  contribution of the sender-created substrate**.

**Reward accounting (identical in both terms):**

| Component | Included? | Notes |
|---|---|---|
| `r_survival` (0.01/step) | Yes | identical window |
| `r_harvest` (1.0·yield·[HARVEST]) | Yes | identical actions → identical depletion |
| `r_degrade` (−0.5·max(0,ΔD)) | Yes | identical actions/positions |
| `r_recovery` (0.3·M·[gate]) | Yes | **the channel under test** |
| sender reward | **No** | sender and receiver accounted separately; analysis keyed on the receiver agent |

- **Window:** identical `[1, 800]` in both terms.
- **Self-deposition:** identical and present in both terms (the receiver's own impulses are *not*
  suppressed — only agent 0's are).
- **Sender actions → receiver reward:** the only permitted influence is **through the substrate /
  resource state**, which is exactly what `Δ_sender` measures.

### 5.3 Secondary estimand (behavioral response)

`Δ_adaptive(c) = R_rec^A(c) − R_rec^B'(c)` with π run **adaptively** in both arms (no replay). This
captures the *total effect* including any behavioral change caused by seeing the sender's M. It is
**secondary** because, once π reads M, the two trajectories diverge and the contrast no longer isolates
a fixed-behavior decomposition.

### 5.4 Secondary outcomes (reported, never used to infer the primary)

sender-trace recovery; receiver self-trace recovery; harvest; total receiver reward; time-to-discover;
time-to-reach; M at arrival; #accessible eligible cells; deposition↔receiver distance; **fraction of
recovery attributable to sender-created substrate** (from the §5.2 replay decomposition).

---

## 6. Resolving the self-conditioning confound

| Approach | Effect estimated | Controls | Fails to control | New intervention? | Preserves production |
|---|---|---|---|---|---|
| **Matched suppressed-sender counterfactual (Arm B)** | sender-attributable total effect | resource, movement, collision, timing, self-trace opportunity | adaptive behavioral divergence (unless replayed) | yes — withhold impulse (an existing env feature, Arm-D2) | yes |
| **Fixed-trajectory replay (§5.2)** | sender-attributable **reward component**, behavior held fixed | everything except the sender substrate | generalization to adaptive policies | yes — replay is a driver-level control | yes |
| **Independent seeds / paired configs** | sampling variability of Δ | configuration randomness | within-config trajectory noise (env is deterministic) | no | yes |
| **Receiver observation controls (Arm D scramble; Arm C R0)** | behavioral dependence on M / floor | spatial correspondence / propagation | substrate-level attribution | yes — obs post-processing | yes |
| **Counterfactual replay (B6-style privileged)** | upper bound on sender-attributable value | timing privilege | optimality (not proven) | yes | yes |

**Honest statement (required).** The creator-agnostic reward means **no contrast can be a pure
within-receiver counterfactual without the impulse-suppression intervention**. Suppression is the
**minimal** such intervention: it is an existing production feature, it changes **only** the sender's
substrate write, and it leaves movement, collision and resource depletion untouched. Simple
before/after reward comparison is **explicitly rejected** as identification.

*Relocated-trace alternative to Arm D (registered option):* deposit at a `target'` unrelated to the
receiver's goal, preserving deposition magnitude/timing but removing goal correspondence; chosen over
the observation scramble if the reviewer prefers a **substrate-side** control.

---

## 7. Occupancy & spatial-accessibility criteria

**Gate-B accessibility conditions (measured per config, per arm):**

1. Sender no longer occupies `target` at receiver arrival (sender at `park`, `REST`).
2. Receiver reaches `target` (no collision block; sender ≥12 away).
3. Receiver observes the relevant state: M at `target` visible from within radius 1.
4. `target` is recovery-eligible at arrival: `A < 0.01 ∧ M > 0.1`.
5. Receiver exploits without overwriting: **Arm E RESTs on arrival (no `HARVEST`)**; in adaptive arms,
   any receiver self-deposit at `target` is decomposed away via §5.2.
6. A measurable sender-attributable recovery component exists (from §5.2).

**Single-cell vs multi-cell (REGISTERED separation).**
- **Single-cell accessibility criterion (this experiment):** `target` reachable, `A<0.01 ∧ M>0.1` at
  arrival, receiver can stand and REST, and the sender-attributable recovery over the window is
  measurable.
- The **Oracle V2 four-cell criterion is NOT imposed** as an automatic requirement here (the spec
  forbids it). The multi-cell result (number of cells satisfying thresholds within radius 3) is reported
  as a **separate structural outcome only**.
- The experiment **must report** the number of cells satisfying the registered memory/activation
  thresholds at the arrival and exploitation windows.

---

## 8. Preservation of the Oracle V2 constraint

Oracle V2 (OBSERVED): dwell 100/200/300/400 → eligible cells 0/0/1/1; four-cell criterion FAILED;
widening limited by **diffusion and decay**, not established to be dwell-limited.

The design therefore treats as **five separate layers** and never infers a later layer from an earlier
one:

1. Physical memory formation (A→M at the deposition cell)
2. Spatial footprint (≈1 cell)
3. Temporal persistence (long)
4. Occupancy accessibility (**RG-2's only lever**)
5. Economic exploitability (the Gate-A test)

**REGISTERED scope statement:** RG-2 changes *occupancy/accessibility only*. A successful RG-2
single-cell result establishes **only single-cell sender-trace exploitability** — **not** multi-cell
information propagation or spatially distributed coordination.

---

## 9. Statistical design

### 9.1 Experimental unit and independence

- **REGISTERED unit:** one **configuration block** `c ∈ {C1…C8}` — i.e. one `(target, receiver_start,
  park)` realization with its own registered RNG schedule.
- **Seed-degeneracy disclosure.** Under IC-0 (blank substrate, resource = 100.0 everywhere) the env
  RNG seed is **inert** (`faithful_marl_env.reset` fills resource deterministically; `self.seed` is
  stored but unused by `reset`). Repeated time steps of a deterministic trajectory are **not**
  independent observations. Independence therefore comes from the **8 distinct configurations**
  (distinct target/receiver/park realizations), not from re-running one config with different seeds.
- **Registered seeds:** dedicated RNG base `STAGE4_NP_BASE = 940000` (disjoint from B5's
  `{500..505, 1000..1005}` and B5.1's `{700..705, 800..802, 1100..1105, 900000, 910000, 920000,
  930000}`), used for any registered randomization (e.g. the relocated-trace Arm-D variant).

### 9.2 Pairing, randomization, assignment

- **Paired design:** each config `c` yields a paired `(Arm A, Arm B)` contrast → `Δ_sender(c)`. Pairing
  removes config-level nuisance variation.
- **Treatment assignment:** fixed and registered (every config runs both arms); no post hoc selection.

### 9.3 Primary test, CI, multiplicity

- **Primary test:** one-sided **exact paired sign-flip permutation test** on `{Δ_sender(c)}` (H0:
  E[Δ] ≤ 0), `α = 0.05`, `N = 8` → minimum attainable `p = 1/2^8 = 0.0039`.
- **CI:** exact sign-flip CI for the paired mean (report alongside the arithmetic mean).
- **Multiplicity:** fixed-sequence over the registered family `{Gate A, Gate B}` (Gate A tested first;
  stop on failure), equivalent FWER ≤ 0.05 for the 2-member family.

### 9.4 Threshold (a NEW registration decision)

The B6 margin **5.0** was registered for a **total-reward** contrast. The estimand here is
**sender-attributable** and includes recovery, so 5.0 is **not** automatically appropriate.

**PROPOSED replacement (flagged as a new registration decision, to be frozen before execution):**

```
Gate A practical margin:  Δ_sender ≥ 2.0
```

Justification (pre-outcome): (a) it **exceeds the worst-case navigation opportunity cost**
`0.1 × 12 = 1.2`, so following the trace is strictly better than the harvest forgone; (b) it is ≈2.5%
of the 800-step harvest ceiling (80.0), a non-negligible productive gain; (c) it demands the new causal
channel actually open (≈700× the historically-observed +0.0028 non-effect). A **complementary
economic-rationality sub-criterion** is registered: the exploited cell's **sender-attributable marginal
recovery rate** must exceed the harvest rate → `0.3·M_target ≥ 0.1` ⇒ `M_target ≥ 1/3`.

*Conservative alternative (also registrable, reviewer's choice):* retain `Δ_sender ≥ 5.0`. **Either
value must be frozen before execution; neither may be chosen after seeing results.**

### 9.5 Exclusions & missing data

- **Pre-registered exclusion** of a config `c` if: (i) the sender fails to vacate `target` by the
  registered departure deadline; (ii) the receiver cannot reach `target` in either arm; (iii) `target`
  is not recovery-eligible at arrival in **both** arms (no exploitable window). Excluded configs are
  reported with reason; exclusions are **not** replaced.
- **Missing data:** none expected (fully deterministic driver); **no imputation**.

---

## 10. Oracle validity (Arm E)

| Privilege axis | Arm-E oracle | Declared |
|---|---|---|
| Information | knows `target`; reads raw A,M fields | **privileged** |
| Action | navigate + REST | same action set as receiver |
| Starting state | registered `receiver_start` | **not** privileged |
| Environmental access | same collision/substrate | **not** privileged |
| Create own trace | **forbidden** (no `HARVEST`) | prevents self-attribution |
| Exploit sender trace | yes | the capability under test |

The oracle is labeled a **privileged benchmark / approximate oracle**, **not** a proven optimum
(its optimality is not established). It must execute the **same registered task** as the receiver.

---

## 11. Preregistered gate criteria

### Gate A — Sender-attributable economic advantage
`Δ_sender` (primary, §5.2) exceeds the registered margin (§9.4) with exact one-sided sign-flip
`p ≤ 0.05`, in the registered majority of configs. **Total recovery caused by self-conditioning does
not count.**

### Gate B — Physical accessibility & exploitation
Receiver reaches the sender-vacated `target`, observes `M` (`M>0.1`), encounters it at `A<0.01`,
exploits without collision, and yields a measurable sender-attributable recovery component.

### Decision table

| Gate A | Gate B | Decision |
|---|---|---|
| PASS | PASS | Feasibility passes → receiver training may be considered in a **separate** authorization |
| PASS | FAIL | Economic potential exists but physical exploitation fails |
| FAIL | PASS | Trace accessible but sender-attributable value insufficient |
| FAIL | FAIL | RG-2 rejected under registered conditions |
| UNKNOWN | Any | INCONCLUSIVE |
| Any | UNKNOWN | INCONCLUSIVE |

Passing does **not** authorize receiver training.

---

## 12. Limitations (carried into the preregistration)

1. **Single-cell scope** (§8): multi-cell propagation/coordination is not tested.
2. **Adaptive identification:** the primary estimand holds behavior fixed; the adaptive total effect is
   secondary and cannot be a pure counterfactual without suppression.
3. **Config, not random, unit:** `N = 8` fixed configs → exact-test floor 1/256; the unit is a *fixed*
   configuration, so inference is over these configurations (a larger randomized target distribution
   is a possible future registration).
4. **W2 secondary channel:** production coupling is ON; a high-M cell also boosts resource
   regeneration, so part of the sender-attributable effect may flow through **harvest** (via regen),
   not recovery. This is legitimately sender-attributable and is captured by the §5.2 decomposition
   but must be reported as a **distinct channel**.
5. **Departure side-effects:** the sender's dwell depletes target resource (identically in both arms);
   depart only changes (i) target occupancy and (ii) presence of the substrate — both intended.
6. **No multi-agent competition:** `n_agents = 2` only.

---

## 13. Deliverables, binding status, stop conditions

- This design is **advisory**; the preregistration (`STAGE4_PREREGISTRATION.json`) is **NOT binding**.
- It becomes binding **only** after a separate, explicitly authorized registration commit **before**
  execution.
- **Stop conditions for the (future, separately authorized) execution:** stop before any receiver
  training; abort if source hashes drift from `STAGE4_SOURCE_MANIFEST.json`; abort if `target` is not
  vacated in a config (record the exclusion).

**No experiment was executed. No policy was trained. No Git history was changed.**

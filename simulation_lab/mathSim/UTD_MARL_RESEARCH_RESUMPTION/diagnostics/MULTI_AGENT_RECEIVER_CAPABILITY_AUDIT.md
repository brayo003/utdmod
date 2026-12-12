# MULTI_AGENT_RECEIVER_CAPABILITY_AUDIT.md

**Stage B — receiver-capability audit and correction (pre-B5).**
**Status: AUDIT COMPLETE · CORRECTION SPECIFIED · CAMPAIGN NOT AUTHORIZED.**

Companion documents:
[MULTI_AGENT_B5_PREREGISTRATION.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/MULTI_AGENT_B5_PREREGISTRATION.md) ·
[MULTI_AGENT_STAGE_B4_REVIEW.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/MULTI_AGENT_STAGE_B4_REVIEW.md) ·
[MULTI_AGENT_DESIGN.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/MULTI_AGENT_DESIGN.md) ·
machine artifacts
[stage_b4_pilot.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/stage_b4_pilot.json),
[stage_b5_preflight.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/stage_b5_preflight.json).

This document responds to the review decision that **B5 preparation is complete but the campaign is not
authorized**, because the **receiver exploitation capability is unresolved** (frozen-receiver preflight
**P4**: the receiver never harvests). It performs the review's requested next task — **a receiver-capability
audit and correction**, not the campaign — and it does **not** run, train, or modify any frozen source.

> **Evidence tags.** Numbers quoted from artifacts are marked `[LIVE OBSERVED]` (read from the emitted
> JSON) or `[CODE FACT]` (read from the frozen/module source). Interpretation is marked `[INTERPRETATION]`.

---

## 1. The structural fact: the receiver's action space excludes HARVEST

**Environment action space** `[CODE FACT]` (`faithful_marl_env.py:39`, `ma_env.py`):

```
HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W = 0, 1, 2, 3, 4, 5     # N_ACTIONS = 6
```

**Frozen Gate-2 harness head** `[CODE FACT]` (`stage2b_b_ppo.py:82`):

```python
ACT_MAP = [REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W]  # 5 actions, HARVEST excluded
```

The frozen policy is a **5-action** head; index `i ∈ [0,5)` maps to env action `ACT_MAP[i]`. Env action
`HARVEST (0)` is **never emitted** — it is unreachable by construction.

**B4 measurement** `[LIVE OBSERVED]` (`stage_b4_pilot.json → sections.frozen_policy`):

| Field | Value |
|---|---|
| `frozen_n_actions` | 5 |
| `loads_into_5_action_head` | true |
| `loads_into_6_action_head` | **false** (`size mismatch [5,64] vs [6,64]`) |
| `harvest_reachable` | **false** |
| `usable_as_receiver` | true |
| `usable_as_sender` | false |

**B5 preflight P4** `[LIVE OBSERVED]` (`stage_b5_preflight.json → P4_frozen_receiver`): receiver action
counts `[0, 37, 1, 0, 0, 2]` → HARVEST count = **0**; `receiver_never_harvests = true`.

Two distinct structural consequences follow:

1. **Cannot deposit (sender).** Already resolved in B5 by the **scripted sender** (`ma_sender.ScriptedSender`).
2. **Cannot harvest (receiver exploitation).** **This is the unresolved issue** and the subject of this audit.

---

## 2. Two distinct claims: *reception* vs *exploitation*

The brief's evidence chain is `substrate modification → cross-agent reception → behavioural response →
collective utility`. The review requires these two claims to be separated:

- **R1 — Reception (behavioural).** The receiver **changes its action distribution** in response to the
  sender's environmental footprint. Estimator (registered in B5 §6):
  `T_recv = ½ · Σ_a | p̂_recv^{with}(a) − p̂_recv^{without}(a) |`.
- **R2 — Exploitation (resource acquisition).** The receiver **converts the received information into
  improved task performance by acquiring resource** — i.e. harvesting productively.

### 2.1 The reward decomposition (why R2 is structurally impossible here)

`[CODE FACT]` (`faithful_marl_env.py:142-160`, `ma_env.py:271-290`):

```
R = r_survival + r_harvest + r_degrade + r_recovery
  r_survival = 0.01
  r_harvest  = 1.0 · min(harvest_yield, resource)     if a == HARVEST else 0
  r_degrade  = −0.5 · max(0, ΔfieldDepth)
  r_recovery = 0.3 · M                                 if (A < 0.01 ∧ M > 0.1) else 0
```

with `harvest_yield = 0.1` in the multi-agent env `[CODE FACT]` (`ma_env.make_ma_env`). The side-channel
`records["recovery"]` equals `r_recovery`; `records["recovery_eligible"] = (A<0.01 ∧ M>0.1)`.

- **`r_harvest` requires the HARVEST action.** The frozen receiver cannot emit HARVEST ⇒ it can **never**
  earn `r_harvest` and can **never** deplete/acquire resource. **R2 is unreachable for the frozen receiver.**
  `[INTERPRETATION]` This confirms the review's core point: *a policy that cannot harvest cannot demonstrate
  improved harvesting or resource acquisition.*

### 2.2 An honest nuance: a *non-harvest* utility channel exists

`[INTERPRETATION]` The frozen reward also contains **`r_recovery = 0.3·M`**, earned by **presence** in a
recovered patch (`A<0.01 ∧ M>0.1`) — it does **not** require HARVEST. The sender's deposit builds local `M`
(preflight P1: `ΔM_target = 0.188`, `M_target_after = 0.490`), which raises `r_recovery` at that cell.

Consequences that must be reported alongside the review's framing:

- A **non-harvesting** receiver **can** in principle raise `r_recovery` by **navigating** to the deposited
  cell. So a *partial, navigation/presence-based* exploitation signal is measurable **even with the frozen
  receiver**.
- In this configuration `r_harvest` (0.1 per harvest) and `r_recovery` (≤ 0.3·M ≈ 0.15/step) are of
  **comparable magnitude**. Therefore a frozen-receiver "success" would be **ambiguous**: it could accrue
  utility without ever harvesting — which is exactly why R2 must be measured with a receiver that can harvest.

**Audit verdict (§1–§2).** The frozen 5-action receiver supports **R1 (reception)** and a **recovery-reward
proxy**, but **structurally cannot demonstrate R2 (harvest-based resource acquisition)**. The review's
distinction is accepted; the recovery-channel nuance is added so the two are never conflated.

---

## 3. Estimator reconciliation: P5 effect `89.3` vs B4 effect `4.45`

The review flagged: *"P5 reports W2 effect 89.3, whereas B4 reported approximately 4.45 … definitions and
units should be reconciled."* They are **different estimators on different horizons and different spatial
aggregations**, not contradictory magnitudes.

| Quantity | Source | Spatial aggregation | Horizon (steps) | Coupling contrast | Value | Units |
|---|---|---|---|---|---|---|
| `coupling_effect_total` (P5) | `ma_b5_preflight.p_registered_w2_effect` | **whole-grid Σ** over 32×32 = 1024 cells | **120** (deposit only, no relax) | `coupling_input = real − zero` | **89.31** `[LIVE OBSERVED]` | resource units, **grid-summed** |
| `effect_patch` (B4, the "≈4.45") | `ma_pilot._deposit_relax` / `calibrate_coupling` | **single cell** (`CENTER=(16,16)`) | **120 + 160 = 280** (deposit + relax) | `coupling_input = real − zero` | **4.449** `[LIVE OBSERVED]` | resource units, **single cell** |
| `effect_total` (B4, same row) | `ma_pilot.calibrate_coupling` | whole-grid Σ | 280 | `real − zero` | **189.42** `[LIVE OBSERVED]` | resource units, **grid-summed** |

All three use the **same registered pair** `κM=0.5, κR=1.0, M_ref=0.05` and the **same control** (M ablated
at the W2 coupling, `coupling_input="zero"`). `[LIVE OBSERVED]` confirmed by matching rows in
`stage_b4_pilot.json → coupling_calibration.rows`.

**Reconciliation:**

- The review's `4.45` is B4's **`effect_patch`**: a **single-cell** resource difference at the patch centre
  over a **280-step** horizon.
- P5's `89.3` is a **whole-grid sum** over **1024 cells** at a **120-step** horizon.
- They differ in **both** aggregation (cell vs grid) and horizon (280 vs 120) ⇒ **not comparable.**
- The **like-for-like** counterpart to P5 is B4's **`effect_total = 189.42`** (same grid-sum aggregation,
  but 280-step). Ratio `189.42 / 89.31 = 2.12`, consistent with the longer horizon plus the relax phase in
  which the fertility-cap difference compounds. `[INTERPRETATION]`
- Per-cell average of P5: `89.31 / 1024 = 0.0872` resource units/cell — i.e. P5's grid total is dominated by
  the patch, whose single-cell effect (B4 `4.449`) is ~51× the grid average. `[INTERPRETATION]`

**Registered reporting rule (added):** any B5 report of a W2 effect must state **(a)** spatial aggregation
(single-cell patch vs whole-grid sum), **(b)** horizon, and **(c)** coupling contrast, and should report the
**single-cell patch effect and the grid-summed effect side by side**. Magnitudes are not to be compared
across different aggregations/horizons.

---

## 4. The correction: a separately identified six-action receiver

**Principle (from the review).** *"Use a separately identified six-action receiver variant, with its own
training or initialization protocol and appropriate controls. Keep the frozen receiver as a reference if
useful. Do not silently treat the two receiver configurations as equivalent."* Implemented **without
modifying the frozen Gate-2 checkpoint.**

### 4.1 Required properties (non-negotiable)

1. **Six-action head** (`n_actions = 6`; HARVEST reachable) — `PPODiscreteActor` already supports any
   `n_actions` `[CODE FACT]` (`ppo_architecture.py:29`), and `ma_runner.make_shared_policy(seed, n_actions=6)`
   already exists `[CODE FACT]`. The scripted-sender driver already accepts a native 6-action receiver:
   `run_episode_scripted(..., receiver_action_map=None)` `[CODE FACT]` (`ma_sender.py:134-171`).
2. **Separate identity** — its own checkpoint id, `obs_mode`, seeds, and provenance, distinct from the frozen
   Gate-2 checkpoint (which is **not** modified, re-saved, or overwritten).
3. **Own production protocol** — a defined initialisation/training procedure (see §4.3) recorded before use.
4. **Own controls** — matched to the frozen-receiver arms (same snapshot, seeds, starts, target, rewards,
   role reversal); the two receivers are **never** pooled or treated as equivalent.
5. **Exploitation estimator** — a harvest-based measure added alongside `T_recv`, so R2 is actually testable:
   `D_recv_harvest = Ĥ_recv(A_with) − Ĥ_recv(A_without)`, where `Ĥ` = cumulative `r_harvest`
   (equivalently harvested resource) over the episode; report `r_recovery` (R-proxy) separately so the two
   utility channels are never conflated.

### 4.2 Candidate production protocols — **a decision is required**

| ID | Protocol | Establishes | Requires |
|---|---|---|---|
| **P-A** | **Fresh six-action training** under a Gate-2-mirrored protocol (own seeds/budget). | A *learned* receiver that can harvest and (if the coupling is consequential) exploit the deposit. | A new **training campaign** → explicit authorization. |
| **P-B** | **Transfer + extend**: copy the frozen 5-action actor rows into a 6-action head (**navigation actions preserved**), **separately initialise** the HARVEST row + bias, optional brief fine-tune. Frozen checkpoint untouched. | A 6-action receiver with a *controlled initialisation* relative to the frozen actor; isolates the effect of adding harvest capability. | An **initialization protocol** (+ optional short training). |
| **P-C** | **Design/registration + scaffolding only** — add the 6-action variant wiring and a preflight check; no training, no init run. | Nothing empirical yet; prepares B5 so the receiver-production step is a single authorized action. | Engineering only (no compute campaign). |

`[INTERPRETATION]` P-B is the cleanest *causal* control for "is the frozen receiver's limitation the missing
action, or the missing policy?"; P-A is the strongest *scientific* test of R2 but reintroduces training
variance; P-C is the most conservative and defers the compute decision.

### 4.3 Controls (to be registered with the chosen protocol)

- Identical initial state across arms per `(seed, direction)`, hash-verified.
- **Same sender** (scripted) and matched starts/target across receiver variants.
- **Role reversal** (both directions) preserved.
- Report **sampled** and **greedy** policies; action entropy; `T_recv`, `D_recv_harvest`, `r_recovery`
  **separately**.
- The frozen receiver, if retained, is an **optional reference arm** — **not** an equivalence class.

---

## 5. Impact on B5 (enacted in the B5 preregistration Rev 2)

1. **Primary receiver → the six-action variant** (§4). The frozen receiver is **demoted to an optional
   reference**, never treated as equivalent.
2. **New exploitation estimator** (`D_recv_harvest`) added to §6; gate **G2/G3/G5** re-expressed to include
   harvest-based acquisition.
3. **Registered reporting rule** from §3 (aggregation + horizon + contrast labelling) added to §6/§9.
4. Recorded as a **registered deviation** (e.g. `D-B5-1`) in the B5 evidence ledger, per the project's
   deviation discipline.

---

## 6. Status and authorization

| Item | Status |
|---|---|
| Receiver-capability audit | **Complete** (§1–§2) |
| Estimator reconciliation (P5 vs B4) | **Complete** (§3) |
| Correction specification (6-action receiver) | **Complete** (§4) |
| Receiver-production protocol | **P-C selected** (design-only scaffold); **P-A vs P-B** deferred — the single blocking pre-execution decision (§4.2) |
| Correction wired (scaffold + preflight) | **Done** — `ma_sender.make_six_action_receiver`, preflight **P7** `pass=true` |
| B5 preregistration amendment | **Done** — Rev 2 (§D5-6, §6, §9, §12 D-B5-1/D-B5-2, §14) |
| **B5 campaign** | **NOT AUTHORIZED** |

**No campaign was run. No policy was trained. No frozen source or Gate-2 checkpoint was modified.**
The correction is wired as a design-only scaffold (protocol **P-C**) and the B5 preregistration is amended
(Rev 2). The **single remaining blocking decision** before execution is the six-action receiver's
**production protocol** (§4.2: **P-A** fresh training vs **P-B** transfer + extend). B5 still requires its
own separate, explicit campaign authorization (B5 §13).

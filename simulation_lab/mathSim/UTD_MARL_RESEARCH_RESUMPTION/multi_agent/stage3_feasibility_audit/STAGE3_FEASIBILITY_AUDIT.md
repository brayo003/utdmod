# UTD-MARL — Stage 3: Candidate-Regime Economic and Spatial-Temporal Feasibility Audit

**Kind:** strictly read-only feasibility audit (no training, no code change, no env/reward/coefficient
change, no Minecraft, no Git history change).
**Date:** 2026-12-13.
**Isolation:** this report and its JSON companion live in `multi_agent/stage3_feasibility_audit/`.
No production file, experiment configuration, or existing artifact was modified.

Evidence vocabulary (per project standard): **OBSERVED** (read from raw artifacts / code),
**RECOMPUTED** (derived in this audit from constants), **MODEL-BASED** (a reasoned estimate),
**HYPOTHESIS**, **UNKNOWN**.

---

## 1. Executive finding

**No candidate environmental regime, expressible with the existing implementation and the unchanged
production reward, passes both feasibility gates. Receiver training remains UNAUTHORIZED.**

The blocker is **structural and economic, not spatial alone**:

1. **The recovery reward is creator-agnostic.** The only M-linked reward is
   `reward_recovery · M · [A<0.01 ∧ M>0.1]` (`reward_recovery = 0.3`) and it pays whenever *any* agent
   stands on a high-M cell — regardless of who created the M. A lone agent can therefore build its own
   high-M cell and harvest the recovery reward itself.
2. **Self-trace construction is resource-free.** The deposition impulse is added unconditionally on a
   `HARVEST` action, even when the harvest yield is zero
   (`ext[(x,y)] += impulse_magnitude`, independent of `yield`). So no scarcity regime can remove the
   receiver's ability to self-build a trace.
3. **Consequence:** the correct "best non-reading" baseline already captures the recovery headroom by
   self-exploiting its own trace. Adding the sender's trace changes the receiver's return by
   **+0.002826** (8/8 configs) — statistically and practically indistinguishable from zero, against a
   registered practical margin of **5.0** (`B6_TRACE_TRANSFER_DECISION.json`).

**Gate A (economic headroom): FAIL for the sender-attributable contrast in every evaluated candidate.**
**Gate B (spatial-temporal accessibility): FAIL for the valuable fraction** (the single high-M cell is
occupied by the resting sender under the collision rule; the accessible neighbour cells are economically
dominated). Persistence alone is *high* — that is not the limiting factor.

This is a bounded statement: it says *under the current reward and M dynamics, no environmental scarcity
regime can make a sender's trace productive*. It is **not** a proof that UTD cannot support coordination;
it identifies that a **new registration (interface/reward redesign or a non-self-reproducible trace)** is
required before any receiver-training experiment is scientifically defensible.

---

## 2. Repository and provenance state (initial checks)

| Item | Value | Source |
|---|---|---|
| Repository root | `/home/lenovo/Git/new_world` | `git rev-parse --show-toplevel` |
| Branch | `defect-correction-baseline` | OBSERVED |
| HEAD | `8dc40b65f242367f932354527c5ffe42bb971521` | OBSERVED |
| Working tree | clean (no modifications) | `git status --short` empty |
| B6 archival commit | `8dc40b6` present (`commit`) | `git cat-file -t 8dc40b6` |
| Oracle V2 artifacts | present and tracked (`pre_b6_oracle_v2/…) | `git ls-files` |
| Scarcity spec section | `check.txt` lines 161–178 ("ORACLE V2 CONSTRAINT …") | OBSERVED |

Working tree is **not** unexpectedly dirty; repository state matches expectation. No discrepancy to
report.

---

## 3. Economic model reconstruction (from implementation)

Source: `scripts/faithful_marl_env.py` and `multi_agent/ma_env.py`.

Production per-step, per-agent reward (identical in both files; `ma_env.py:275-281`):

```
r = reward_survival
  + reward_resource · yield_i · [action == HARVEST]
  + reward_degradation · max(0, D_after − D_before)
  + reward_recovery · M_cell · [A_cell < 0.01  ∧  M_cell > 0.1]
```

| Quantity | Value | Type | Source |
|---|---|---|---|
| `reward_survival` | 0.01 /step | literal | `faithful_marl_env.py:49` |
| `reward_resource` | 1.0 | literal | `faithful_marl_env.py:48` |
| `reward_degradation` | −0.5 | literal | `faithful_marl_env.py:48` |
| `reward_recovery` | 0.3 | literal | `faithful_marl_env.py:49` |
| Recovery gate | `A < 0.01 ∧ M > 0.1` | expression | `ma_env.py:279` |
| `harvest_yield` (multi-agent) | **0.1** | literal | `ma_env.py:326` |
| `harvest_yield` (single-agent base) | 10.0 | literal | `faithful_marl_env.py:50` |
| `initial_resource` | 100.0 /cell | literal | `faithful_marl_env.py:50` |
| `resource_regen_rate` | 0.02 /step/cell | literal | `faithful_marl_env.py:50` |
| Regen inhibition | `1/(1 + A + D)` | expression | `faithful_marl_env.py:134` |
| Resource cap | `initial_resource` (×1.5 = 150 under W2) | literal | `faithful_marl_env.py:136`; `b51_common.py:54` |
| W2 coupling | `{kappa_cap:0.5, kappa_regen:1.0, M_ref:0.05}` | literals | `b51_common.py:54` |
| Grid | `(32, 32)` | literal | `b51_common.py:46` |
| Agents | 2 | literal | `ma_env.py:324` |
| Horizon | 800 steps | literal | `b51_common.py:48` |
| Actions | `HARVEST,REST,MOVE_N/S/E/W` (Discrete(6)) | literal | `faithful_marl_env.py:39` |
| Movement cost | none (no energy/penalty) | literal | code inspection |
| Harvest depletion | `yield = min(harvest_yield, resource)`; `resource −= yield` | expression | `faithful_marl_env.py:113-115` |
| **Harvest ceiling** | `800 × 0.1 = 80.0` (RECOMPUTED) | derived | consistent with V1 baseline R² = 80.0 |
| Survival ceiling | `800 × 0.01 = 8.0` (RECOMPUTED) | derived | — |
| "Beat harvest" M threshold | `0.3·M > 0.1 ⇒ M > 1/3 ≈ 0.3333` (RECOMPUTED) | derived | — |

**Key economic facts.**
- A trivial local policy harvests in place every step and attains the **hard ceiling 80.0**
  (OBSERVED: Oracle V1 `baseline` R² = 80.00; Oracle V2 `R0` = 80.0).
- Resource is **not limiting** under production: at `initial_resource = 100` and
  `harvest_yield = 0.1`, a single cell stays above the yield-relevant level for the whole episode
  (net −0.08/step), so harvest yield never falls below 0.1.
- There is **no movement cost**, so dwelling/harvesting is free.

---

## 4. UTD substrate mechanics reconstruction

Source: `scripts/java_faithful_substrate.py` (`JParams`, `compute_unified`, `_memory_formation`,
`_memory_decay_rate`); integration step `INTEGRATION_DT_SECONDS = 0.25 s`.

| Quantity | Value | Source |
|---|---|---|
| Agent deposition on HARVEST | `impulse_magnitude = 0.12` added to activation **A** at the agent's cell | `ma_env.py:325`; `faithful_marl_env.py:113-117` |
| Deposition vs yield | **unconditional** (added even when `yield = 0`) | `faithful_marl_env.py:113-117` |
| M formation gain | `memoryFormationGain = 0.02` | `JParams` |
| M formation threshold | `A ≥ memoryFormationThreshold = 0.012` | `JParams` |
| M maximum / clamp | `memoryMaximum = 2.0`; global clamp `v2ClampMax = 4.0` | `JParams` |
| **M decay rate** | `memoryDecayRate = 0.0002` × retention `1/(1 + 0.8·D)` | `_memory_decay_rate` |
| Activation transport | `v2TransportGain = 0.08` (von-Neumann Laplacian) | `JParams` |
| **Memory diffusion** | `memoryDiffusionGain = 0.002` (≈40× smaller than activation) | `JParams` |
| Depth diffusion | `v3FieldDepthDiffusionGain = 0.0002` | `JParams` |
| S resistance | attenuates external drive: `(1 − 0.60·S)` | `compute_unified` |

**Structural reading (matches Oracle V2 §2):** deposition concentrates A at the deposit cell; M forms
there and spreads only via a very small memory-diffusion gain while decaying slowly. The **M footprint is
therefore narrow and spatially pinned to the deposition cell**, whereas the *persistence* is long.

**Observation interface** (`ma_env.py:76-154`, `b51_obs_adapter.py:69-81`): 32-D vector = self block +
4 von-Neumann neighbour blocks (radius **1**, no diagonals) + normalised (x,y). Each 6-vector block is
`[A, M, D, B, S, res_norm]`. All five substrate variables are observable; the receiver sees M only within
a 1-cell radius. **No sender coordinates/state are ever encoded** (`sender_state_present = False`).

**Occupancy / collision** (`ma_env.py:190-207`): simultaneous moves resolved by destination count; a cell
proposed by >1 agent is **not entered by any** of them. Critically, a `REST` action proposes the agent's
own cell, so **two agents cannot co-occupy a cell via movement** — a receiver *cannot move onto the
cell a resting sender occupies*. There is no separate harvest-blocking rule.

---

## 5. Oracle V2 constraint analysis (binding empirical input)

Source: `pre_b6_oracle_v2/ORACLE_V2_CALIBRATION.json`, `ORACLE_V2_DECISION.json`, `ORACLE_V2_REPORT.md`.

- Criterion: `t_ready ≤ 500`, **≥ 4** radius-3 cells (`n_radius3_cells = 25`) with `A<0.01 ∧ M≥0.5`, in
  ≥ 7/8 configs.
- Result (OBSERVED):

| T_dwell | max eligible cells (any config) | viable configs | M at target (final) |
|---|---|---|---|
| 100 | 0 | 0/8 | 0.079924 |
| 200 | 0 | 0/8 | 0.256118 |
| 300 | 1 | 0/8 | 0.469773 |
| 400 | 1 | 0/8 | 0.703999 |

- `t_ready = null` for all dwells; `max_eligible_count` = 0/0/1/1; `T_dwell_star = None`; **Outcome O0**.

**Interpretation (binding):** the useful M footprint is capped at ≈1 cell (the deposition cell); widening
is governed by diffusion/decay, **not** by dwell duration. Increasing dwell raises the peak M (0.08 → 0.70)
but cannot widen the footprint to the required 4 cells. Therefore dwell alone is not a solution, and a high
M at the deposition cell must **not** be read as a multi-cell accessible footprint.

**Reconciliation with B6 (this is the decisive economic step).** B6 re-ran the V2 sender with a matched
privileged oracle (`gate_e_corrected.json`):

| Arm | r_harvest | r_recovery | r_total | receiver final cell M |
|---|---|---|---|---|
| A (sender trace present) | 50.0 | 66.8709 | **116.8709** | 0.9477 (**its own** cell) |
| B (no sender footprint) | 50.0 | 66.8681 | **116.8681** | 0.9476 (**its own** cell) |
| Δ (sender-caused) | — | +0.0028 | **+0.002826** | ≈0 |

The oracle's entire recovery reward comes from the cell it builds **itself** (M ≈ 0.948), in *both* arms.
The sender's trace contributes **+0.0028**. The collectable sender-trace cells (target neighbours,
M ≈ 0.136) yield `0.3 × 0.136 = 0.0409/step` < 0.1/step harvest. The single high-rate cell
(target, M ≈ 0.704 → 0.2112/step) is the sender's own resting cell and is **collision-blocked**.

---

## 6. Candidate scarcity-regime inventory

Grounded in the existing implementation; no coefficient changes proposed.

| ID | Regime (environmental condition only) | Status |
|---|---|---|
| **RG-0** | Production: 32×32, 2 agents, IC-0 blank, dwell-then-**rest** sender (T_dwell=400), reward unchanged | Tested (V2 + B6) |
| **RG-1** | Extended dwell / extended horizon | Tested (V2 O0) |
| **RG-2** | Dwell-then-**leave** sender (vacates the deposition cell to a park cell ≥12 away) — the *registered secondary variant*, never executed | UNTESTED |
| **RG-3** | Resource scarcity class (reduced availability / intensified competition); reward unchanged | Not directly tested; structural analysis below |
| **RG-4** | W2 successor-fertility active **under** scarcity (M-rich cell boosts resource cap/regen) | UNTESTED |

---

## 7. Economic headroom calculations (Gate A)

**Definition of Gate A.** Does the receiver's return from exploiting the *sender's* trace exceed the
**best non-reading policy** (which, per §5, includes self-trace exploitation)?

- Best non-reading baseline (self-exploit): **116.868** (OBSERVED, `oracle_B`).
- Sender-trace oracle: **116.871** (OBSERVED, `oracle_A`).
- Sender-attributable headroom: **+0.002826** (OBSERVED, 8/8 configs) vs registered practical margin
  **5.0**. → **FAIL.**
- Collectable sender-trace value: **0.040938/step** (OBSERVED) < harvest **0.1/step** → strictly
  dominated.

**Why scarcity cannot repair Gate A (structural argument).**
1. Recovery reward `0.3·M` is **independent of resources** — lowering resource availability does not
   change `0.3·M`.
2. Any agent can self-build M because the deposition impulse is added **even at zero yield**; scarcity of
   *resource* does not deny the deposition channel.
3. Scarcity lowers the harvest ceiling, which lowers **both** the sender-trace return and the self-trace
   return by the same mechanism; it does not create an asymmetry in favour of the sender's trace.

Therefore resource scarcity changes the *level* of reward but not the *sender-attributable difference*.
This matches the project's standing reward-economics lesson.

---

## 8. Spatial-temporal accessibility calculations (Gate B)

| Dimension | Finding | Evidence |
|---|---|---|
| Spatial footprint | ≈1 high-value cell (deposition) within a radius-3 (25-cell) window; neighbours M ≈ 0.136 | OBSERVED (V2; B6) |
| Footprint vs background | Distinguishable (Moran's I 0.50–0.66) | OBSERVED (V1) |
| Persistence | Very high — M half-life ≈ 3.5e3 epochs ≫ 800-step horizon; target recovery-eligible ≈ 217–316 steps | OBSERVED (V1; B6) |
| Receiver travel | Manhattan 7 (configs C1–C8); ~7 steps, trivial vs 800 | OBSERVED (V2 spec) |
| Occupancy blocker | High-M cell occupied by resting sender; receiver **cannot move onto it** (collision) | OBSERVED (`ma_env.py:190-207`; B6 H2) |
| Accessible-but-dominated | Neighbour cells accessible but 0.0409/step < 0.1/step | OBSERVED |
| Observation reach | Receiver sees M only at radius 1 | OBSERVED (`ma_env.py`) |

**Gate B verdict:** the trace is **temporally accessible** (persists long enough) but the **valuable**
portion is **spatially inaccessible** under occupancy; the accessible portion is economically worthless.
→ **FAIL for the valuable fraction.**

---

## 9. Two-gate candidate comparison

| ID | Environment | Indep. baseline | Potential trace reward | Econ. headroom | Persistence | Spatial footprint | Travel/access | Occupancy | Gate A | Gate B |
|---|---|---|---|---|---|---|---|---|---|---|
| RG-0 | dwell-then-rest, T=400, IC-0 | 80.0 / self 116.87 | neighbours 0.0409/step; target 0.2112/step | **+0.0028** | High | 1 cell (of 25) | Δ7 | target **blocked** | **FAIL** | **FAIL** |
| RG-1 | extended dwell/horizon | 80.0 | footprint never ≥4 | **FAIL** | High | capped ≈1 cell | Δ7 | blocked | **FAIL** | **FAIL** |
| RG-2 | dwell-then-leave | 80.0 / self 116.87 | freed target 0.2112/step | **UNKNOWN** (self-trace dominance predicts ≈0) | High | ≈1 cell | Δ7 | freed | **LIKELY FAIL** (UNKNOWN) | **PARTIAL PASS** |
| RG-3 | resource scarcity | < 80.0 | 0.3·M unchanged | **FAIL** (structural) | High | ≈1 cell | Δ7 | blocked | **FAIL** | **FAIL** |
| RG-4 | scarcity + W2 active | UNKNOWN | resource-regeneration channel | **UNKNOWN** | High | ≈1 cell | Δ7 | blocked | **UNKNOWN** | **UNKNOWN** |

Confidence: RG-0/RG-1/RG-3 = **HIGH** (direct artifacts + code); RG-2 = **LOW** (untested; self-trace
confound); RG-4 = **LOW** (no isolation of the W2 channel; V1's full-info oracle was run under abundant
resource where W2 is inert).

**Ranking by evidence-supported feasibility: none passes both gates.** RG-2 is the only environmental
lever that could improve Gate B without changing any coefficient; RG-4 is the only pathway with an
*untested* economic channel, but it is not currently isolable and is bound by the same creator-agnostic
self-trace argument at the recovery level.

---

## 10. Recommended candidate

**None is recommended for authorization.** No evaluated candidate passes both gates.

If a single next step must be registered, the *minimal, coefficient-free* candidate is **RG-2
(dwell-then-leave)**, tested with a **matched self-trace baseline** to falsify the hypothesis that
occupancy — rather than self-trace dominance — is the blocker. Predicted outcome on current evidence:
Gate A still FAIL (+0.0028-class), because the receiver can reproduce the trace value at its own cell.

---

## 11. Rejected candidates and reasons

- **RG-0 / RG-1 — rejected.** Gate A fails (+0.0028 ≪ 5.0); Gate B fails (valuable cell blocked).
- **RG-3 (scarcity) — rejected.** Gate A cannot pass: recovery reward is resource-independent and
  self-buildable at zero yield; scarcity lowers both sender-trace and self-trace returns symmetrically.
  Gate B unchanged.
- **RG-4 (scarcity + W2) — not rejected outright but not supported.** No existing artifact isolates the
  W2 channel under scarcity; V1's privileged full-info oracle (which sees resource) was *worse* than the
  local baseline under abundant resource. Marked UNKNOWN; requires a new registration.
- **RG-2 — deferred, not rejected.** Only untested environmental lever for Gate B; blocked by the Gate A
  self-trace confound pending a matched baseline.

---

## 12. Missing evidence and uncertainties

- **UNKNOWN:** whether dwell-then-leave (RG-2) changes the sender-attributable contrast once a proper
  self-trace baseline is used.
- **UNKNOWN:** the W2 regeneration channel under a genuinely resource-limited regime (never isolated).
- **UNKNOWN:** behaviour with `n_agents > 2` (competition/occupancy) — not covered by any artifact.
- **Seed-independence limitation (carried from V1/V2):** all scripted arms are deterministic and IC-0 is
  seed-independent, so existing "8-config" contrasts are **degenerate** for seed-level inference; they
  are exact point estimates of a single deterministic trajectory. Any future registered experiment must
  use independent seeds as experimental units.
- **Not available:** any raw per-step trace for the original B6 Gate E run (recorded only as a handover
  narrative; non-material, as it was superseded and also FAILED).

---

## 13. Proposed next feasibility experiment (requires a NEW registration)

Because the blocker is the **creator-agnostic recovery reward**, the scientifically decisive experiment is
not a scarcity sweep but an **attribution experiment**. Two independent, registrable options:

- **Option E1 (interface, preferred):** register **RG-2 dwell-then-leave** with (i) a privileged oracle
  that *only* exploits the sender's vacated cell, and (ii) a matched self-trace baseline. Gate A passes
  only if the sender-cell oracle strictly beats the self-trace baseline by the registered margin.
- **Option E2 (reward redesign, out of current scope):** a separately registered environment variant in
  which the recovery reward is **attributable** (e.g., pays on M the acting agent did not create, or on
  M present before the agent arrived). This is a reward-interface change and must not be introduced under
  this audit's constraints.

Both must be frozen and committed **before** execution, with independent seeds.

---

## 14. Explicit authorization status

**Receiver training is UNAUTHORIZED.** No candidate regime passes both gates under the current
implementation and reward. No production code, configuration, or existing evidence was modified; no
policy was trained; no Minecraft session was launched; no Git history was altered.

---

## Final accepted-criteria checklist

- [x] Economic model reconstructed from implementation (not reports).
- [x] Five-variable UTD substrate (A,M,D,B,S) + transport accounted for.
- [x] Oracle V2 diffusion/decay limitation explicitly incorporated.
- [x] Candidates assessed on economic headroom **and** spatial-temporal accessibility.
- [x] Reward saturation (80.0 ceiling) and occupancy constraints addressed.
- [x] Missing evidence explicitly identified (incl. seed degeneracy).
- [x] No production code / config / evidence modified; no training; no Minecraft.
- [x] Report does not overstate feasibility.

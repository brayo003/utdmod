# MULTI_AGENT_STAGE_B4_REVIEW.md

**Stage B deliverable B4 — runtime pilot, W2 calibration, arm validation, threshold calibration.**
Review gate **#2** of the multi-agent milestone (see `MULTI_AGENT_DESIGN.md` §12).
Authored: 2026-12-12. Companion machine artifact: `multi_agent/stage_b4_pilot.json`.

> **Status: B4 COMPLETE. STOPPED as instructed.** No B5 campaign was launched and no policy was
> retrained. Two design decisions surfaced by B4 require your input before a clean B5 can be
> pre-registered.

---

## 0. Authorization & scope actually executed

Executed against the six conditions and four restrictions you authorized:

| # | Condition | Status |
|---|---|---|
| 1 | Runtime pilot (throughput, feasible episode counts) | DONE |
| 2 | W2 calibration of κM, κR, M_ref | DONE (2 open sub-questions) |
| 3 | Arm validation (B private, C scramble, D1/D2 removal) | DONE (all runnable) |
| 4 | Threshold calibration for G1–G7 from pilot variability, pre-outcome | DONE (G1–G3 anchored; G4–G7 INCONCLUSIVE) |
| 5 | Frozen-policy evaluation (existing Gate-2 weights first) | DONE → **blocked finding** (§4) |
| 6 | Fidelity preservation (no frozen edits) | DONE (§1) |

Restrictions honoured: no B5 campaign · no extended retraining · no post-result threshold adjustment ·
stop after B4 with this report.

All measurements were produced by `multi_agent/ma_pilot.py` under the **accelerated** backend
(`accel_sha256=3a6033ec…`, `torch_threads=1`). No frozen source was imported for math or modified.

---

## 1. Fidelity preservation (condition 6)

**VERIFIED.** B4 is purely additive:

- `ma_env.py`, `ma_runner.py`, `ma_verify.py`, `ma_pilot.py` live under `multi_agent/` only.
- Imported **read-only, unmodified**: `stage2b_b_ppo`, `phase8_stage3_env`, `stagec_env`,
  `stage2b_d_ckpt`, `faithful_marl_env`, `accelerated_substrate`, `java_faithful_substrate`.
- Substrate equations, numerical parameters, Numba configuration (`parallel=True`, threads pinned to 1)
  and every Gate-2 artifact are byte-for-byte unchanged. The substrate was exercised only through its
  public `integrate(...)` interface.
- Backend activation line confirms the pinned accelerated SHA
  (`3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13`).

Evidence: `LIVE OBSERVED` (process stdout) + `TELEMETRY CORROBORATED` (`stage_b4_pilot.json`).

---

## 2. Runtime pilot (condition 1)

`LIVE OBSERVED`, accelerator on, single worker. Two-agent env, `STEPS=800`, `GRID=(32,32)`.

| Driver | steps/s | episodes/s (800 steps) | eps / 600 s | eps / 1800 s | eps / 3600 s |
|---|---|---|---|---|---|
| Scripted (no torch) | 160.9 | 0.2011 | 120 | 361 | 723 |
| Policy-driven (shared 6-action actor) | 153.7 | 0.1921 | **115** | **345** | **691** |

**Interpretation.** The policy-driven rate (the realistic driver cost) supports ~115 full episodes
inside the 600 s engineering budget and ~691 inside 3600 s. A four-arm × small-seed campaign at
matched conditions therefore fits the "~1 hour" engineering target with margin **provided** the
per-episode count and seed count are fixed from these numbers (design §8). The scripted rate confirms
the env step itself is not the bottleneck (policy adds only ~5 % overhead).

---

## 3. W2 calibration — κM, κR, M_ref (condition 2)

`TELEMETRY CORROBORATED`. Probe: sender harvests at `CENTER` for 120 steps, both agents REST for
160 steps; effect = (resource with `coupling_input="real"`) − (with `"zero"`). Grid: κM ∈ {0.5, 1.0,
2.0}, κR ∈ {0.5, 1.0}, M_ref ∈ {0.05, 0.10}.

**Deposit magnitude (coupling-independent):** ΔM = 0.1882, M_after = 0.4904 at `CENTER`.

**Patch-level effect (effect_patch = res_patch_real − res_patch_zero):**

| κM | κR | M_ref | effect_patch | frac_cells_at_cap |
|---|---|---|---|---|
| 0.5 | 0.5 | 0.05 | 2.225 | 0.0 |
| 0.5 | 0.5 | 0.10 | **2.016** | 0.0 |
| any | 1.0 | 0.05 | 4.449 | 0.0 |
| any | 1.0 | 0.10 | 4.032 | 0.0 |

Two structural facts worth registering:

1. **`effect_patch` is invariant to κM over this probe horizon.** κM scales the resource *capacity*
   (`cap_boost = 1 + κM·g`), but the patch never reaches capacity here (`frac_cells_at_cap = 0.0`
   for every row), so the κM channel is non-binding at the patch across a 280-step probe. κR and
   M_ref are the binding knobs. (A full 800-step episode could still bind the cap; this probe cannot
   rule that out.)
2. **No saturation** in any row → the coupling never flattens the gradient it is meant to create.

**Pilot rule output (pre-outcome, mechanical):** "smallest detectable & unsaturated" →
**κM = 0.5, κR = 0.5, M_ref = 0.10** (effect_patch = 2.016).

**⚠ Decision for you.** The pilot's rule deliberately chose the *gentlest adequate* coupling (minimal
intervention). The brief warns the opposite risk: "*a design that does not make the sender's trace
consequential will reproduce that null.*" A consequential-but-unsaturated alternative is
**κR = 1.0, M_ref = 0.05** (effect_patch = 4.449, still `frac_cells_at_cap = 0.0`). The κM value
(0.5 vs 1.0 vs 2.0) is not discriminated by this probe. Please confirm the coupling objective
(minimal-adequate vs. consequential) so the pair can be registered.

---

## 4. Frozen-policy evaluation (condition 5) — **BLOCKED FINDING**

`TELEMETRY CORROBORATED`. First attempt used the existing Gate-2 weights as required.

- Checkpoint: `diagnostics/stage2b_d_gate2_runs/armA_seed0/latest.ckpt.pt`, schema
  `stage2b_d-ckpt-1`, identity `{arm: A, seed: 0, obs_mode: resource_only}`.
- `frozen_n_actions = 5`.
- `loads_into_5_action_head = True`; `loads_into_6_action_head = False` — strict load fails with
  `size mismatch for action_head.weight: [5, 64] vs [6, 64]`.
- Runs inside the two-agent env (`runs_in_two_agent_env = True`), but the emitted **env actions were
  only `{4, 5}` = MOVE_E / MOVE_W**; `harvest_reachable = False`.

**Root cause.** The frozen Gate-2 harness defines `ACT_MAP = [REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W]`
— **HARVEST is structurally excluded from the 5-action head** (`stage2b_b_ppo.make_policy`). A policy
that cannot issue HARVEST **cannot deposit to the substrate**, hence **cannot act as a sender**. It
can only navigate/exploit, i.e. act as a **receiver**.

**Verdict.** `usable_as_receiver = True`, `usable_as_sender = False`. The frozen weights satisfy the
"reuse first" requirement **for the receiver role only**. The sender role must be supplied by one of:

- **(a) a scripted sender** — deterministic deposit trajectory driving the substrate (cheapest; keeps
  all frozen artifacts intact; the receiver policy can still be the frozen one), or
- **(b) a brief 6-action retrain** — a new head on the multi-agent task (explicitly allowed by design
  §11.4 "pilot a short retrain only if the frozen policy cannot operate in the 2-agent task"), or
- **(c) a hand-initialised 6-action head** — seed the extra HARVEST logit, not recommended (no
  principled initialisation).

This is the **single most important B4 result** and it directly gates H1 (a sender must exist before
"substrate modification" can be established).

---

## 5. Arm validation (condition 3) — structural

These paths are **not** bit-identity-verified (only the shared, coupling-off path is — B3); B4
verifies each arm **runs** and its invariants hold (`ma_env.py` header).

### 5.1 Arm B — private substrates — **PASS**
`two_independent_grids = True` (no shared memory); `owner_impulse_writes_own_grid = True`;
`peer_grid_unaffected = True` (peer grid hash unchanged when the owner harvests); `peer_obs_isolated
= True` (peer observation bit-identical across owner-harvest vs owner-idle). Private-grid bookkeeping
is therefore correctly isolated.

### 5.2 Arm C — spatial scrambling — **PASS (structural) ⚠ scope note**
Implemented scramble preserves the exact M value multiset (`multiset_preserved = True`) while
destroying spatial structure: **Moran's I 0.6615 (real) → −0.0083 (scrambled)**, against a null of
−0.00098. **⚠ Scope:** the implemented Arm C permutes only the **M delivered to the W2 task coupling**
(`coupling_input="shuffle"`), i.e. the design's *"pending matched-magnitude / permuted-M sub-arm"*
(§4). The §4 arm table's nominal Arm C is a `ShamMARLEnv` **observation-level** joint permutation of
(A, M, D, B, S). These are different interventions with different interpretations (task-level
content-vs-amount vs. full observation-channel scrambling). **Decision required** (see §7).

### 5.3 Arm D1 — shadow substrate — **PASS (provisional)**
Sender-only shadow residual is localised: 1.331e-3 at the sender cell vs 5.17e-50 far away.
`localised_to_sender = True`. Caveat recorded: the shadow is snapshotted after the shared integrate
and re-integrates the sender impulse, so the residual is an **approximate** counterfactual. **D2 is
the clean primary** (design §11.3).

### 5.4 Arm D2 — replay counterfactual — **PASS**
Identical scripted sender trajectory with the sender's impulse withheld (`suppress_agents=(0,)`):
`substrate_diff = 12.25`, `receiver_obs_diff = 0.283`. Both manipulation checks hold:
`sender_contribution_present = True`, `receiver_sees_sender_trace = True`.

**Reported limitation (per brief: report, do not fabricate).** `resource_diff = 0.178 ≠ 0`. This is
**expected, not a defect**: resource regeneration is inhibited by the shared substrate's
activation/fieldDepth through the **always-on** term `inh = 1/(1 + A + D)`
(`ma_env._regeneration_state`). Removing the sender's impulse therefore removes its *full*
environmental footprint — both the substrate trace **and** the resource-side inhibition that trace
drives. Consequence: **Arm D's counterfactual removes the sender's substrate channel and its
resource consequence together**; it cannot isolate the substrate channel alone. This is inherent to
the substrate→resource inhibition coupling and applies equally to the frozen reference task.

---

## 6. Threshold calibration (condition 4) — pre-outcome

`TELEMETRY CORROBORATED`. All values derived from pilot variability only; **no campaign outcome was
examined**. 60-step observables.

| Gate | Observable | Pilot anchor | Proposed threshold |
|---|---|---|---|
| G1 Deposition | ΔM at CENTER (60 steps) | 2.112e-2 (control cell 1.79e-48) | `G1_deposit_M_min = 1e-9` |
| G2 Reception | receiver-obs effect (D2) | 2.895e-1 | `G2_receiver_obs_min = 5.15e-6` (= 3 × M_center_sd) |
| G3 Causal dependence | substrate effect (D2) | 1.475e1 | scale with G2 (see note) |
| G4 Spatial dependence | Arm A vs C | — | **INCONCLUSIVE (needs campaign)** |
| G5 Collective utility | Arm A vs B | — | **INCONCLUSIVE (needs campaign)** |
| G6 Directional transfer | both directions | — | **INCONCLUSIVE (needs campaign)** |
| G7 Persistence | ≥1 non-zero delay | — | **INCONCLUSIVE (needs campaign)** |

**Noise floor (seed-to-seed SD over 6 seeds, random policy, 60 steps):** recovery 0.477,
resource_total 0.104, M_center 1.72e-6.

**Notes.** (i) G1/G2 thresholds are anchored to measured pilot noise floors and are orders of
magnitude below the observed effects — the signals are comfortably detectable. (ii) The recovery
noise floor here is a **60-step random-policy** proxy; the campaign's 800-step trained-policy
observable must be re-measured before G4/G5/G6 thresholds are registered — hence their
`INCONCLUSIVE` status. (iii) No threshold was adjusted after seeing any result.

---

## 7. Open decisions required before B5 (blocking)

1. **Sender capability (G1-critical).** The frozen policy cannot deposit (§4). Choose:
   scripted sender / brief 6-action retrain / other. *Everything downstream of G1 depends on this.*
2. **Arm C intervention level.** Implemented = task-coupling M_eff scramble (multiset-preserving,
   Moran's I destroyed). Nominal design = `ShamMARLEnv` observation-level (A,M,D,B,S) permutation.
   Pick one and register it; they test different hypotheses.
3. **Coupling objective.** Confirm κR/M_ref (and κM) selection: minimal-adequate
   (κM 0.5, κR 0.5, M_ref 0.10) vs consequential-unsaturated (κR 1.0, M_ref 0.05). κM is not
   discriminated by the pilot probe.

---

## 8. Verdict

- Stage B4 objective **achieved**: throughput measured, coupling calibrated (2 open sub-questions),
  all four arms structurally validated, G1–G3 thresholds anchored pre-outcome, frozen weights trialled.
- **Fidelity preserved**; no frozen artifact touched; no B5 campaign run; no retraining performed.
- **Not yet ready for a clean B5** until the three decisions in §7 are resolved — chiefly the sender
  capability, which is a genuine design blocker rather than a tuning question.
- **Recommended action: STOP.** Return to you for the §7 decisions and explicit B5 authorization.

---

## 9. Evidence & deviation ledger

**Evidence classes used:** runtime/arm/calibration/frozen-policy numbers are `TELEMETRY CORROBORATED`
(`stage_b4_pilot.json`, reproduced from a clean run); the backend activation and the SHA line are
`LIVE OBSERVED`. No claim here is `UNIT TESTED` for bit-identity of the B4-provisional paths (those
are structural only).

**Deviations (registered, non-destructive):**

| ID | Deviation | Rationale |
|---|---|---|
| D-B4-1 | Fixed a `KeyError: 'frac_cells_at_cap'` typo in `ma_pilot.calibrate_coupling` (referenced `frac_cells_at_cap`; row key is `frac_cells_at_cap_real`). | Pilot bug; aborted the first calibration assembly. No frozen code involved. |
| D-B4-2 | Corrected the Arm-D2 **pass criterion**: dropped the `resource_diff == 0` invariant. | It was a mis-specified invariant — resource is legitimately non-invariant under substrate-mediated regen inhibition (§5.4). Pass now rests on the two manipulation checks only. |
| D-B4-3 | Re-ran the full pilot after D-B4-1/D-B4-2 (first run exit 0 but with a `coupling_calibration` error and a false D2 failure). | Produce a single clean, error-free artifact. Second run: 8/8 sections pass, `errors = {}`, wall 256.66 s. |

No threshold was set or changed after any campaign outcome (none was examined).

# Stage 2b-D — Gate-2 Final Read-Only Pre-Launch Audit

**Status:** COMPLETE — read-only.
**Scope:** conformance check. Establishes whether the experiment about to be executed is exactly the
registered experiment.
**Date:** 2026-12-10
**Authority:** requested by the user ("authorize and execute the final read-only Gate-2 pre-launch audit").

> **Boundary statement (read-only).** This audit changed **no** source file, **no** parameter, **no**
> preregistration text, and ran **no** training, eval, or campaign. Every claim below is derived by
> *reading* artifacts already on disk. No frozen source, registered artifact, or prior ledger revision
> was modified. The only file written by this audit is this report.
>
> **Seed-separation declaration.** All seed-6 material is **non-registered diagnostic** evidence. It is
> audited here for consistency only and must **never** be merged into the registered dataset
> (registered seeds are `[0,1,2,3,4,5]`).

---

## 0. Artifacts inspected (read-only)

| # | Artifact | Role |
|---|---|---|
| 1 | `STAGE2B_D_PREREGISTRATION.md` (incl. Rev-4 §10) | registered design |
| 2 | `stage2b_d_gate2_campaign.py` | 24-run campaign driver |
| 3 | `stage2b_d_gate2_runner.py` | randomized-centre block driver |
| 4 | `stage2b_d_gate2_common.py` | geometry, eval sets, episode runner, summarize |
| 5 | `stage2b_d_gate2_eval.py` | two-tier eval, curve, initial baseline |
| 6 | `stage2b_d_gate2_stats.py` | registered statistics + tiers |
| 7 | `stage2b_d_ckpt.py` | checkpoint schema / atomic save / resume |
| 8 | `stage2b_b_ppo.py` | frozen registered harness (config + integrity) |
| 9 | `faithful_marl_env.py`, `stagec_env.py` | frozen env + sham env |
| 10 | `stage2b_d_gate2_selftest.py`, `stage2b_d_gate2_preflight.json` | verification evidence |
| 11 | `STAGE2B_D_CHECKPOINT_RESUME_VALIDATION.md` | checkpoint validation report |
| 12 | `stage2b_d_gate2_pilot_seed6/` (arms A/B/C/D, three reports, logs) | seed-6 diagnostic |
| 13 | `UTD_MASTER_EVIDENCE_AND_EXECUTION_LEDGER.md` | evidence ledger (Rev 8 / X12) |

Finding labels follow the project standard: **VERIFIED**, **SUPPORTED BUT INCOMPLETE**, **GAP**.

---

## 1. Preregistration vs the campaign harness — **VERIFIED**

The driver `stage2b_d_gate2_campaign.py` instantiates the Rev-4 §10 registered design with no drift:

| Registered item | Preregistration | Harness | Match |
|---|---|---|---|
| Arms | A, B, C, D | `ARMS = ["A","B","C","D"]` | ✅ |
| Seeds (n=6) | `[0..5]` | `G2.SEEDS = [0,1,2,3,4,5]` | ✅ |
| Episodes/run | 500 | `G2.TARGET_EPS = 500` | ✅ |
| Runs / total | 24 / 12,000 | `4 arms × 6 seeds`, `500` each | ✅ |
| Centre schedule | `CENTRE_BASE = 700000` | `common.geometry_for` | ✅ |
| Consistency rule | 5 of 6 (§10.7) | `SEED_CONSISTENCY_MIN = 5` | ✅ |
| Execution | block-scheduled, one worker | `--block-secs 570.0`, sequential `run_one` | ✅ |

- **Default guard:** `main()` warns if `--seeds` ≠ registered. Default seed set excludes 6.
- **Bundle:** `compute_decision(...)` → `gate2_decision.json` + `gate2_per_seed_final.json`.
- **No drift found** between §10 text and the harness constants.

---

## 2. Four-arm implementation A/B/C/D — **VERIFIED**

Observation = 32-d (`6 local + 4×6 neighbours + 2 position`); action head = `Discrete(6)`, training head
`ACT_MAP=[REST,N,S,E,W]`, **HARVEST structurally disabled**. `make_kind_env` routes:

| Arm | Env | Substrate channel |
|---|---|---|
| A | `FaithfulMARLEnv(obs_mode="resource_only")` | `b[0..4]` zeroed; `res_norm` + position retained |
| B | `FaithfulMARLEnv(obs_mode="full")` | all fields resident |
| C | `ShamMARLEnv` | per-episode marginal-preserving **joint cell permutation of A/M/D/B/S**; res + position unpermuted |
| D | `FaithfulMARLEnv(obs_mode="m_ablation")` | `b[1]` (M) zeroed **only**; A/D/B/S resident |

Independent corroboration from `stage2b_d_gate2_preflight.json` `P0_design_preflight`:
`initial_state_identical_across_arms: true`, `physics_action_invariant: true`,
`reward_arm_independent: true`, `harvest_actions_used: 0`, and `position_present: true` for **all four**
arms ⇒ **arms differ only in the observation channel**. `observation_integrity` asserts
`substrate_fields_zero` (A) / `memory_fields_zero` = `blocks[:,1]==0` (D) / `full_observation` (B, C).
D's `blocks/block_0000.json` records `"integrity": {"arm": "D", "memory_fields_zero": true}`.

---

## 3. Seed-6 diagnostic and its artifacts — **SUPPORTED BUT INCOMPLETE (N = 1, non-registered)**

All four arms ran at seed 6, 250 episodes each. Reports: `pilot_report.json` (A/B),
`pilot_report_shamC.json` (C), `pilot_report_ablationD.json` (D).

`E_prim` **sampled** recovery (registered primary mode):

| Arm | E_prim sampled | E_prim greedy | Δ(B−X) sampled |
|---|---|---|---|
| A | 2.2852 | — | **48.61** |
| B | 50.8996 | 26.8502 | — |
| C | 1.4483 | — | **49.52** |
| D | 49.9988 | 4.3933 | **0.90** |

Interpretation is **descriptive at N=1** and is already recorded (ledger Rev 8 / X12). It supports —
does not establish — that B's advantage *requires spatially organised substrate structure* (C ⇒
collapse) but is *not carried by the M field alone* (D ≈ B, sampled). Greedy decoding diverges for D
(4.39 vs 26.85); the registered primary estimator is sampled, so this divergence is a noted caveat, not
a contradiction. **This arm is excluded from the registered dataset.**

---

## 4. Primary sampled-recovery estimator — **VERIFIED**

- `build_diff_tables` reads `E_prim["sampled"]["recovery_mean"]`.
- Registered contrast: `Δ_X = recovery_sampled(B) − recovery_sampled(X)`, `X ∈ {A, C, D}`
  (`STATS.CONTROLS = ("A","C","D")`).
- Matches Preregistration §10 and project memory (`Δ_X` on `E_prim`, sampled).
- Note: the estimator is computed from the **final checkpoint eval** (`final_eval`, ep-key 3000 for
  `E_prim` / 4000 for `E_gen`), **not** from curve artifacts ⇒ robust to any missing intermediate curve
  point (§8).

---

## 5. Directional paired sign-flip + Holm–Bonferroni — **VERIFIED**

- `sign_flip_pvalue(diffs, alternative="greater", tol=1e-9)`: full `2^n` sign-flip enumeration of the
  paired seed differences; p = P(flipped mean ≥ observed).
- `n = 6` ⇒ **minimum attainable p = 2⁻⁶ = 0.015625**.
- `holm_bonferroni(pvals, α=0.05)`: ranked, threshold `α/(m−i)`; `m = 3` (A, C, D) ⇒ thresholds
  **0.016667 / 0.025 / 0.05**.
- Smallest p `0.015625 ≤ 0.016667` ⇒ the family is **not** dead by construction; the §10.10 power fix
  (`3·2⁻⁶ = 0.046875 ≤ 0.05`) holds.
- Decision follows `evaluate_tiers(...)` (Tier 1/2/3), **not** visual inspection.

---

## 6. Tier-2 / Tier-3 evaluation geometry — **VERIFIED**

- **Tier-2 set** `E_prim = TRAIN_CENTRES × D4_ODD = 4 × 8 = 32` novel offsets around the **training**
  centres (`D4_ODD` offsets are novel; training used `D4_EVEN`).
- **Tier-3 set** `E_gen = HOLDOUT_CENTRE (19,19) × D4_EVEN = 8` held-out centre.
- Tier-2 rule: per control `n_pos ≥ 5` of 6 and `median > 0`.
  Tier-3 rule: Tier-2 ∧ **all** Holm rejections ∧ `E_gen` generalization (≥ 5/6 per X).
- Matches §10.8 and the user's statement of Tier 2 / Tier 3.

---

## 7. Checkpoint / resume integrity — **VERIFIED**

`stage2b_d_ckpt.py` — schema `stage2b_d-ckpt-1`; `save_atomic` (tmp → fsync → `os.replace` → dir fsync);
`config_fingerprint()` over registered config + source hashes; full numpy + torch RNG capture; typed
integrity errors. `STAGE2B_D_CHECKPOINT_RESUME_VALIDATION.md` verdict **CHECKPOINT/RESUME VALIDATED**:
tests A/B/C bit-identical (arm A; arm C `_episode_index=3`), Test D 1+1+1+1 chain bit-identical, Test E
13/13 failure cases, Test F accounting (no-skip / no-duplicate / ordered / final=target /
updates=episodes / contiguous boundaries).

- Config fingerprint `937f907e…` and snapshot hash `5889ebc7…` in arm-D block records **match** the
  frozen values ⇒ identity binding intact.

---

## 8. The missing arm-D episode-64 artifact and its documentation — **GAP (documentation); mechanism SUPPORTED**

**Precise finding (important distinction).** The arm-D episode-64 **checkpoint is present** — it is in
the checkpoint chain, not lost. `blocks/block_0001.json` records `resumed_from_checkpoint: true` with
`restore.episodes_done: 64`. What is **absent** is the episode-64 **curve artifact**
`armD_seed6/curve/curve_ep0064.json`. Present: `curve_ep0016.json`, `curve_ep0128.json`,
`curve_ep0250.json`. Arms A/B/C each retain **all four** curve points (e.g. `armB_seed6/curve/` has
`0016 / 0064 / 0128 / 0250`).

**Observable evidence:**
- Arm-D block 0: `start 0 → end 43`, `stop_reason: "ceiling"` (573.8 s).
- Arm-D block 1: `start 64 → end 117`, `resumed_from_checkpoint: true`, `restore.episodes_done: 64`.
- ⇒ episodes 43→63 advanced inside an interrupted run; the ep-64 boundary was crossed there and its
  checkpoint persisted, but the ep-64 **curve-point write did not**.

**Mechanism (SUPPORTED, inference).** The arm-D run was interrupted by a session/terminal reset after
block 0. A detached resume then continued from the checkpoint at `episodes_done = 64`; the ep-64
boundary was processed inside the interrupted process (checkpoint saved) but the curve-point artifact
was not persisted before termination. The training trajectory itself is intact — resume is the validated
atomic episode-boundary resume, operating exactly as designed. This is the same event already diagnosed
in the prior session ("apparent episode gap 43→64 is not a gap").

**Impact:** purely diagnostic. `curve_ep0064` is a secondary descriptive artifact; the **registered
primary estimator is computed from the final checkpoint eval, not the curve** (§4). Seed 6 is excluded
from the registered dataset. No registered result is affected.

**Documentation status:** **ABSENT.** A search of
`UTD_MASTER_EVIDENCE_AND_EXECUTION_LEDGER.md` for `ep 64 / episode 64 / curve_ep0064 / ep0064`
returns **no matches**. The ledger records the arm-D result (Rev 8 / X12) but does **not** record the
missing ep-64 curve point nor the interrupted-resume cause. This is the documentation gap the user
asked the audit to surface.

**Residual operational risk to the registered campaign (flagged, not a blocker).** The registered
campaign writes curve artifacts at `CURVE_EPS = (16, 64, 128, 256, 500)` through the same callback. If a
registered block is interrupted at a curve boundary, the same missing-curve-point could recur. This does
**not** threaten the registered primary/secondary estimators (`gate2_seed.json` final eval) and does not
threaten checkpoint/resume (validated bit-identical); it is a descriptive-artifact completeness caveat
only.

---

## 9. Findings summary

| ID | Check | Label |
|---|---|---|
| F1 | Preregistration ↔ campaign harness (24 runs, seeds 0–5, 500 eps) | **VERIFIED** |
| F2 | Four-arm implementation A/B/C/D (obs masks, sham, physics invariance) | **VERIFIED** |
| F3 | Seed-6 diagnostic + artifacts (A/B/C/D, 250 eps, three reports) | **SUPPORTED BUT INCOMPLETE (N=1)** |
| F4 | Primary sampled-recovery estimator (`Δ_X` on `E_prim.sampled`) | **VERIFIED** |
| F5 | Paired sign-flip + Holm–Bonferroni (n=6, m=3) | **VERIFIED** |
| F6 | Tier-2 (`E_prim`, 32) / Tier-3 (`E_gen`, 8) geometry | **VERIFIED** |
| F7 | Checkpoint/resume integrity (schema, atomic, RNG, validation tests) | **VERIFIED** |
| F8 | Missing arm-D ep-64 artifact + documentation | **GAP** (curve point missing; ledger silent) |

**No blocking discrepancy was found between the registered design and the executable harness.** The
single open item is a **documentation gap** (F8): the arm-D missing ep-64 **curve point** (not checkpoint)
and its interrupted-resume cause are not recorded in the evidence ledger. This is diagnostic-only and
does not affect the registered campaign.

---

## 10. Disposition

- The experiment about to be executed is **the registered experiment**: 4 arms × 6 seeds × 500 episodes
  = **24 runs / 12,000 episodes**, block-scheduled, one worker, seed 6 excluded.
- **Gate-2 campaign is cleared to launch** on the user's explicit authorization.
- Recommended (non-blocking) follow-up, on authorization: record the F8 finding in the ledger as a
  diagnostic note (additive revision only; no prior class/result altered).

**Awaiting the user's explicit authorization to launch the registered Gate-2 campaign.**

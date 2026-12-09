# Stage C — Calibration Report (Consolidated)

**Status:** NON-CONFIRMATORY CALIBRATION (planning input only)
**Date:** 2026-12-09
**Backend:** `accelerated_substrate.AccelGrid` (adopted) via the non-frozen runtime activation switch
**Frozen reference:** `java_faithful_substrate.py` retained byte-identical; frozen gate passed before every session

> This document reports a **calibration** study. It does **not** test the confirmatory hypotheses.
> All hypothesis statistics below are explicitly non-confirmatory and must not be cited as results.

---

## 1. Execution summary

| Item | Value |
|---|---|
| Sessions | 4 (`session1`…`session4`) |
| Seeds | 0–7 (2 per session) |
| Arms | `A_resource_only`, `B_full`, `M_ablation`, `S_sham` |
| Runs | **32 / 32 complete** |
| Workers | 3 |
| Start → finish | 13:47:34Z → ~17:47Z (≈ **4.0 h wall**) |
| CPU | **10.99 CPU-h** (Σ `wall_s`) |
| Per-run wall | mean 20.6 min (range 14.3–27.8 min); ≈ 11–13 ms/step full training step |
| Config | 32×32 grid, n_agents=2, max_steps=500, budget_steps=100,000 (200 episodes) |
| Frozen hashes | substrate `52bacdac…`, env `e06d3878…`, PPO `24b6b1c2…`, stagec_env `6b795dbe…`, stagec_harness `30b6960a…` (unchanged) |

Per-arm mean wall: A 22.1 min, B 22.1 min, M 19.4 min, S 18.7 min.

---

## 2. Merge and validation

`merge_sessions.py --inputs session1..4 --merged-out … --analyze`

- `n_present_combos: 32`, `n_complete_seeds: 8`, `missing_combos: []`, `duplicates_or_mismatches: []`
- `ready_for_estimator: true`
- Outputs: `stagec_calibration/merged/` — 32 record copies (byte-for-byte), `merge_manifest.json`, `analysis.json`, `calibration_estimate.json`, `variability.json`

---

## 3. FB-3 variability (planning inputs)

Source: `merged/variability.json` (flavour `P_sampled`, `n_calib_seeds=8`).

- **ΣΔ** (6×6 covariance of paired B−A deltas), diagonal:
  `[1.046e-3, 4.879e-6, 2.557e-4, 1.537e-4, 2.844e-4, 3.645e-4]`
  `Σ` rank **5**, condition number **7.58e16** — singular *by construction* (action probabilities sum to 1 ⇒ one zero eigenvalue); treat the full 6×6 covariance as regularized/low-precision.
- **σ_d (M-ablation):** **0.01602**  (mean_d 0.0403)
- **σ_d (sham):** **0.02433**  (mean_d 0.03654)

---

## 4. Calibration effect readout (descriptive, non-confirmatory)

- **T_shift (B−A) = 0.03007** — *below* the meaningful-effect threshold `m_TV = 0.05`.
- Per-action mean delta (B−A): `[+0.02925, +0.00083, −0.01029, −0.01649, −0.00290, −0.00040]`
  (HARVEST↑, MOVE-2/MOVE-3↓).
- Per-seed TV displacement, M-ablation (vs A): `[0.0337, 0.0414, 0.0120, 0.0464, 0.0385, 0.0512, 0.0672, 0.0320]`
- Per-seed TV displacement, sham (vs B): `[0.0332, 0.0904, 0.0399, 0.0166, 0.0401, 0.0127, 0.0383, 0.0211]`

---

## 5. Non-confirmatory hypothesis readout

Source: `merged/analysis.json` → `confirmatory_stats`. **Calibration seeds; NOT confirmatory.**

| Hyp. | Estimate | p | Holm | Verdict |
|---|---|---|---|---|
| H1 (B≠A) | T_shift 0.0301 | 0.0506 (256 perm) | reject=false | **Not detected** |
| H3a (M-ablation ≈ null, δ=0.05) | D_mean 0.0403, ub 0.049 | 0.0333 | thr 0.0167, reject=false | **Not equivalent** |
| H3b (sham ≈ full, δ=0.05) | D_mean 0.0365, ub 0.051 | 0.0470 | thr 0.025, reject=false | **Not equivalent** |

`detected_statistical=false`, `practical_significant=false`. Nothing is confirmed or rejected by this study.

---

## 6. Power analysis (FB-3) — CORRECTED

> **Supersedes the earlier §6.** The prior figure (N=10, power 0.935, "binding = H1") was
> not internally consistent. Corrected planning below (pure planning math; no substrate runs).

### 6.1 What the original N=10 figure actually represents

In [stagec_power.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/UTD_STAGE_C_CALIBRATION/scripts/stagec_power.py#L89-L102),
`power_h1` builds the alternative mean as `mu = mu * (2.0*m_tv / |mu|.sum())`, i.e.
**½·Σ|μ| = m_TV = 0.05 exactly**. So the reported "N=10 → 0.935" is the power to
**reject the sharp null when the TRUE effect equals the threshold (0.05)** — *not* the
observed 0.0301 effect, and *not* the protocol's actual practical-significance gate.
The calculation models **rejection only**; it does **not** model the `T_shift ≥ 0.05`
point-estimate requirement in the H1 verdict.

### 6.2 Two objectives — explicit decision gate (must be stated)

| Objective | Question | Decision rule (existing code) |
|---|---|---|
| **A — detection** | Do B and A differ at all? | `detected_statistical` = sign-flip p < Holm α |
| **B — practical** | Is the difference ≥ 0.05? | `practical_significant` = `T_shift ≥ m_TV` |

[stagec_analysis.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/UTD_STAGE_C_CALIBRATION/scripts/stagec_analysis.py#L166-L190)
already computes these **separately** and combines them in `verdict`. The planning must
fix **which is primary**; they are not interchangeable and require different N.

### 6.3 Corrected H1 power (N ≥ 10 floor; Holm α/3 = 0.0167)

| True effect τ | Obj A power @N=10 | N for 0.80 (A) | Obj B power @N=10 | N for 0.80 (B) |
|---|---|---|---|---|
| 0.0301 (calibration) | 0.48 | **16** | 0.04 | **none** |
| 0.040 | 0.76 | 11 | 0.20 | none |
| **0.050 (threshold)** | **0.93** | **10** | 0.58 | none |
| 0.060 | 0.99 | ≤10 | 0.89 | 10 |
| 0.070 | 1.00 | ≤10 | 0.98 | 10 |

**Key results**
- Objective A at the threshold: N=10 (0.93) — the original number is *only* correct here.
- Objective A at the calibration effect (0.0301): N=10 → **0.48**; **N=16** needed.
- Objective B (point estimate ≥ 0.05) **cannot reach 80% at any N** when the true effect
  sits at the threshold: as N→∞ the estimate concentrates on 0.05, so power → **0.50**.
  A "point-estimate ≥ threshold" gate is **not a validly powered decision rule**; it must
  be replaced by a one-sided **lower confidence bound** (`T_shift` LCB > 0.05), and even
  then the design is powered only when the *true* effect exceeds 0.05 by a real margin.

### 6.4 Corrected H3a / H3b equivalence power (δ = 0.05)

The earlier "N=1 / N=3" used planning `true_mean = 0` (best case). With a realistic true
displacement the requirement collapses toward the margin (δ − true mean):

| Hyp. | true mean | N (Bonf α/3) | N (unadj α) | sim. power @N=10 |
|---|---|---|---|---|
| H3a (ablation) | 0 (optimistic) | 1 | 1 | 1.00 |
| H3a (ablation) | 0.0403 (calibration) | **25** | 17 | 0.64 |
| H3b (sham) | 0 (optimistic) | 3 | 2 | 1.00 |
| H3b (sham) | 0.0365 (calibration) | **29** | 21 | 0.58 |

Calibration 95% CIs for the true displacement already **exceed δ**: ablation
0.0403 ± 2.365·0.00567 → upper **0.0537**; sham 0.0365 ± 2.365·0.00860 → upper **0.0569**.
So equivalence is **not decidable at 95% confidence** from 8 seeds — a larger N (or a
sharper margin) is required, and the result is sensitive to whether the true displacement
is nearer 0 or nearer the observed value.

### 6.5 Covariance handling (rank-5, 5-D simplex)

ΣΔ is **rank 5** (Δ_s sums to 0 ⇒ one zero eigenvalue; 6×6 cond 7.58e16 — singular by
construction). It is handled on the **5-D zero-sum simplex**, not by inverting the 6×6:
project onto an orthonormal basis B (6×5, Bᵀ1 = 0) → Σ₅ = Bᵀ ΣΔ B (5×5, **full rank**,
cond 1093). PC1 is taken in Σ₅ and mapped back; noise is generated as `z₅ @ L₅ᵀ @ Bᵀ`.
The 6×6 matrix is **never inverted**; a Moore–Penrose pseudo-inverse on the 5 non-zero
eigenvalues is the correct inverse if one is ever needed.

### 6.6 Internal consistency

| Objective set | Binding requirement | Seeds/arm | 4-arm runs |
|---|---|---|---|
| Obj A @ threshold 0.05 | H1 | 10 | 40 |
| Obj A @ calibration 0.0301 | H1 | 16 | 64 |
| Obj A + Obj B @ threshold | — | infeasible | — |
| + H3 @ calibration displacement | H3a/H3b | 25–29 | 100–116 |

**The design is NOT internally consistent at 40 runs.** Under realistic assumptions the
binding hypothesis is **H3a/H3b (≈25–29/arm)**, not H1, and the practical-significance
gate is unpowerable as currently specified.

---

## 7. Provisional per-arm returns (descriptive)

`eval_return_mean`, 8 seeds/arm (hold-out seed 1000):

| Arm | n | mean | sd |
|---|---|---|---|
| A_resource_only | 8 | 3393.5 | 106.1 |
| B_full | 8 | 3536.9 | 150.1 |
| M_ablation | 8 | **3616.4** | 159.6 |
| S_sham | 8 | 3544.6 | 173.2 |

Ordering **M > S > B > A**. Differences (~140–220) are within ~1σ at n=8 — not resolvable here.

---

## 8. Limitations

- **Non-confirmatory** by design; not evidence for H1/H3a/H3b.
- n=8 independent runs: a 21-parameter covariance is low-precision.
- Σ is rank-deficient (structural); the 6×6 matrix should not be inverted directly.
- Thresholds `m_TV/δ_a/δ_b` are fixed a priori, not tuned to these data.
- Calibration seeds are **disjoint** from the confirmatory allocation.
- Effect (T_shift 0.030) sits below `m_TV`; equivalence upper bounds (0.049, 0.051) sit at δ → the H1/H3 tension is unresolved at n=8.

---

## 9. Implications and next step

- **Corrected planning (§6):** at the measured variability the binding requirement is
  **not** H1 at N=10. Depending on the chosen primary objective:
  - Objective A (detect) at the *threshold* 0.05 → N=10 / 40 runs (the only case matching the old figure);
  - Objective A at the *calibration* effect 0.0301 → **N=16 / 64 runs**;
  - Objective B (practical ≥ 0.05) → **not powerable** at any N when truth ≈ threshold;
  - H3a/H3b at the *calibration* displacement → **N≈25–29 / 100–116 runs**.
- **Practical significance is a separate gate.** Because the calibration effect (0.030) sits
  below `m_TV`, and equivalence CIs straddle δ, the H1-vs-equivalence outcome is close to the
  decision boundary. The protocol must state (i) whether the primary objective is detection
  or practical significance, and (ii) how the `T_shift ≥ 0.05` gate is operationalised
  (point estimate vs lower confidence bound).
- **The 40-run plan is not internally consistent** and should not be frozen as-is.
- **Plan inputs are low-precision** (8 calibration seeds; 21-parameter covariance). The
  N=16 / 25–29 estimates are **conditional** on the calibration effect and displacement
  being representative.
- **The confirmatory experiment is NOT authorized.** This report is the calibration
  deliverable; the statistical design should be frozen only once the objective gate and
  planning assumptions above are settled.

---

## 10. Frozen statistical design (Rev 6 — internal-consistency target, NOT authorized)

Decision: **primary = Objective A (detection); practical significance = separate secondary
LCB gate**; planning values = **realistic calibration estimates** (effect 0.0301;
displacement 0.0403 / 0.0365).

### 10.1 Decision gates

| Order | Gate | Rule |
|---|---|---|
| 1 | **H1 — detection (primary)** | one-sided upper-tail sign-flip on `T_shift`; reject sharp null at Holm-adjusted α |
| 2 | **H3a/H3b — equivalence** | one-sided upper-bound ≤ δ (percentile bootstrap); Holm-adjusted |
| 3 | **Practical significance (secondary)** | one-sided **lower** bound on `T_shift`; reject `H0: T_shift ≤ 0.05` iff `LCB > 0.05` |

Objective B is **reported separately** and is **not** the powered primary; it is documented
a priori as **not powerable at the calibration effect** (see §10.3).

### 10.2 Sample size (N ≥ 10 floor; conservative Bonferroni α/3)

| Requirement | N / arm |
|---|---|
| H1 Obj A @ τ=0.0301 | 16 |
| H3a @ displacement 0.0403 | 25 |
| H3b @ displacement 0.0365 | **29** |
| **binding → frozen N** | **29** (116 runs four-arm) |
| (Holm-optimistic, α unadjusted) | 21 (84 runs) |

### 10.3 Practical-gate feasibility (LCB > 0.05, one-sided α/3)

| True effect τ | LCB-gate power @N=29 | N for 0.80 |
|---|---|---|
| 0.0301 (calibration) | ≈0.00 (infeasible) | — |
| 0.050 (threshold) | 0.02 | infeasible |
| 0.060 | 0.31 | 97 |
| 0.070 | 0.87 | 25 |
| 0.080 | 1.00 | 11 |

⇒ practical significance is demonstrable only if the **true** effect ≥ ≈0.07; at the
calibration effect it is not. This is stated as a pre-registered expectation, not a failure.

### 10.4 Preserved constraints

- **Threshold:** `m_TV = δ_a = δ_b = 0.05` unchanged.
- **Covariance:** ΣΔ handled on the **5-D zero-sum simplex**; the 6×6 matrix is never inverted.
- **Evaluation seeds:** independent hold-out eval set `{1000..1049}`; greedy and sampled
  policies reported separately.
- **Confirmatory training seeds:** disjoint from the calibration set `{0..7}`.
- **Backend/spec frozen:** substrate, PPO, arms, reward, acceptance criteria unchanged.

### 10.5 Conditional inputs (caveat)

Frozen N is **conditional** on 8-seed calibration estimates. The displacement CIs already
straddle δ (§6.4); if the true displacement is nearer 0, N falls; if nearer the observed
value, N=29 is required. Confirmatory remains **NOT authorized** pending explicit sign-off.

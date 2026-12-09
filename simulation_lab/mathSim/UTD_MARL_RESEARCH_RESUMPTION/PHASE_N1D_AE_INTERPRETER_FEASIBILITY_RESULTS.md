# PHASE N1-D — Existing-Data Joint Qualification and Exploratory AE Interpreter Test
## Does `activationExposure` carry extractable history information beyond the present-state fields `P`? — RESULTS

> ## STATUS: **EXPLORATORY INTERPRETER FEASIBILITY COMPLETE — NO EXTRACTABLE AE ADVANTAGE DEMONSTRATED**
> This is a **new, additive artifact**. It records the results of the narrowly scoped, existing-data
> **exploratory AE interpreter test** defined by the owner's task spec
> ("N1-D — Existing-Data Joint Qualification and Exploratory AE Interpreter Test").
>
> It is an **exploratory feasibility experiment on existing raw records** — it is **not** a read-only
> audit alone, and it is **NOT** the confirmatory D2. It **generated no trajectory**, ran **no**
> substrate simulation, **modified no source**, changed **no** Git state, and **overwrote nothing**.
> The frozen substrate and matcher were imported **unmodified**.
>
> It **preserves unchanged**: `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2),
> `PHASE_N1D_REDESIGN_REPORT.md` (v1), `PHASE_N1D_REDESIGN_REPORT_v2.md`,
> `PHASE_N1D_PART14_DECISION_REVIEW.md`, `PHASE_N1D_PART14_DECISION_SIGNOFF.md`,
> `PHASE_N1D_PILOT_RESULTS.md`, `PHASE_N1D_F1_REFINEMENT_RESULTS.md`,
> `PHASE_N1D_D2_DESIGN_FEASIBILITY_REVIEW.md`, `PHASE_N1D_D2_FEASIBILITY_PREREGISTRATION.md`, and
> `PHASE_N1D_D2_FEASIBILITY_RESULTS.md`.
>
> **This report authorizes and implies NO** D1 / confirmatory D2 / D3, **NO** N2 / N3, **NO** receiver,
> **NO** PPO/MARL, **NO** Stage-2 freeze, **NO** production change, and **NO** new substrate simulation.

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Date:** 2026-12-09
**Artifact type:** EXPLORATORY INTERPRETER FEASIBILITY RESULTS (existing-data only). No new simulation.
**Basis:** `PHASE_N1D_D2_DESIGN_FEASIBILITY_REVIEW.md`, `PHASE_N1D_D2_FEASIBILITY_PREREGISTRATION.md`,
`PHASE_N1D_D2_FEASIBILITY_RESULTS.md`, `PHASE_N1D_PART14_DECISION_SIGNOFF.md`,
`PHASE_N1D_REDESIGN_REPORT_v2.md` (permitted interpreter family §6.1; representation/partitions Part 7;
decision rules Part 11).
**Evidence classes:** `OBSERVED` (read from stored artifact) · `DERIVED` (computed from existing records) ·
`INTERPRETATION` (reasoned) · `LIMITATION` (design bound).

---

## 1. Executive verdict

**Question tested.** *Does `activationExposure` (AE) help identify which history produced a substrate
state when the present-state fields `P` are already matched?*

**Primary quantity.** `Δ_AE = Accuracy(P ∪ AE) − Accuracy(P)`, on the eligible jointly-qualifying
existing D2-feasibility records, grouped by independent `(h_frac, amp)` schedule identity, with history
labels fixed before fitting and no leakage between pair members or repeated tails.

**Verdict.**

> ### `NO EXTRACTABLE AE ADVANTAGE DEMONSTRATED UNDER THIS EXPLORATORY DESIGN`
>
> Across every permitted interpreter and every eligible tail, adding `activationExposure` to `P` did
> **not** improve held-out history classification. The primary `Δ_AE` was **exactly 0.0000**. The
> P-only representation already separates the two history classes at or near ceiling
> (0.7782 → 1.0000 depending on interpreter; 0.9979–1.0000 under the primary protocol), leaving no
> headroom for AE to contribute.

**Why this is a valid negative (not an inconclusive one).** Per `PHASE_N1D_REDESIGN_REPORT_v2.md`
Part 11: when `P`-only _already separates_ the classes, `X` is **redundant for this task** and the
outcome is a **valid negative** rather than an inconclusive one. Here the joint qualification was
**non-degenerate** (94 jointly-qualifying pairs, 17 independent schedule groups, balanced classes), so
the test had a real opportunity to detect an AE advantage and did not.

**Scope of this conclusion.** The tested F1 recency schedules (`h_frac ∈ {0.2,…,0.8}`, `amp ∈
{0.75,1.0,1.25}`), the single canonical source `(8,8)`, the frozen 400-step horizon, the eligible tail
lengths, and the N1-D v2 permitted interpreter family — and **only** those.

**What this does NOT say.** A zero `Δ_AE` does **not** prove `I(X; history | P) = 0`. It means the
permitted interpreters, on the tested schedules and design, extracted no **additional usable** history
signal from AE beyond what `P` already provided. Existence of non-zero conditional mutual information
is neither established nor excluded here.

**Final gate** (§8): **`NO AE ADVANTAGE DEMONSTRATED`**. See §11 for the confirmatory-D2 recommendation.

---

## 2. Integrity audit and artifact hashes

Phase A is a strictly read-only audit of the existing D2 feasibility artifacts. **No source or original
data was modified.** Reconstruction used the frozen matcher (`run_n1d_pilot.p_only_match` /
`provisional_pass`) and the frozen retention constants, imported verbatim.

**Structural facts (`OBSERVED`).**

| Property | Value |
|---|---|
| Pair records | `168` (expected `168`) |
| Unique ids | `168` |
| `(L, h_frac, amp)` id grid complete | `True` |
| Members per pair available (PA, PB, XA, XB) | `True` for every pair |
| P fields stored vs frozen | identical: `activation, memory, fieldDepth, baseline, structuralResistance, transport` |
| X fields stored vs frozen | identical: `memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE` |
| `meta` example (first/last) | `280\|0.2\|0.75 … 350\|0.8\|1.25` |
| History labels recoverable | by construction: PA→A (early intake `[0,h)`), PB→B (late intake `[D−h,D)`) |

**Reconstruction of stored decisions from stored arrays (`DERIVED`, tolerance shown).**

| Quantity | max\|Δ\| | Result |
|---|---|---|
| `provisional_pass` | 0.000e+00 | MATCH |
| `activation_cell_norm` | 0.000e+00 | MATCH |
| `dP_activation` | 0.000e+00 | MATCH |
| `X_abs_diff[AE]` | 0.000e+00 | MATCH |
| `X_rel_diff[AE]` | 0.000e+00 | MATCH |
| `X_retained[AE]` | 0.000e+00 | MATCH |
| `X_retained_any` | 0.000e+00 | MATCH |

All seven reconstructions match the stored JSON rows. The stored data were **not** silently transformed
or selectively filtered (`records_consistent = True`).

**Frozen thresholds unchanged (`OBSERVED`).**
`tau_cell = 0.10`, `tau_peak = 1.0`, `r_min = 0.95`, `tau_joint = 0.10`, `eps_q = 1e-06`,
`eps_abs = 1e-09`, `x_mag_floor = 1e-06`, `x_rel_floor = 0.20`. The stored `provisional_unchanged`
flag is `True` and the pilot-derived `s_f` scales match `n1d_pilot.json:pilot_scales_sf`.

**Matcher blindness guard (`OBSERVED`).** `{"matcher_blind_to_X": True, "x_fields_permuted_no_effect": True}`
— the matcher reads `P` only.

**Artifact hashes (SHA-256), recorded at audit time.**

Frozen substrate and pilot artifacts (unchanged):

| Artifact | SHA-256 |
|---|---|
| `scripts/java_faithful_substrate.py` | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `scripts/n1d_pilot.json` | `819aa7a508f9b6e3bf30b38a1e347c2be17200a9f6888c40f2bc5211cd805069` |
| `scripts/n1d_pilot.log` | `d2b3410558732d98089f86dd84e2ca7994ad8d563cbc977292c44ab58a21b62a` |
| `scripts/n1d_pilot_pairs.npz` | `9d98739e3edf2ea8f0ab4e6cdb451d5cb5346dd607d1ca842352c6400f3af1d1` |

Existing D2 feasibility artifacts inspected (hashes match the prior report
`PHASE_N1D_D2_FEASIBILITY_RESULTS.md`):

| Artifact | SHA-256 |
|---|---|
| `scripts/n1d_d2_feasibility.json` | `f887487c2269faee31bba08db037d3c45ca2accd7e5608f7cd9af29a2d0731a9` |
| `scripts/n1d_d2_feasibility.log` | `6fa423686494ce7d045493c10ef6f2d2af0620bc4c57b99dc5d9745aa1b61685` |
| `scripts/n1d_d2_feasibility_console.txt` | `6fa423686494ce7d045493c10ef6f2d2af0620bc4c57b99dc5d9745aa1b61685` |
| `scripts/n1d_d2_feasibility_pairs.npz` | `92b1923465eabb53a03912b05f418bdfdac4b7f0be68c33f4537576d7f41a283` |

**Integrity conclusion.** All Phase-A checks PASS: the 168 records exist, identities encode
`(L, h_frac, amp)`, history labels are unambiguously recoverable, both members of every pair are
available, P fields and AE values are available for both members, matcher decisions are independently
reconstructible from stored data, the frozen matcher/thresholds are unchanged, and the data were not
silently transformed.

---

## 3. Joint qualification results by tail

This is the first priority of the task. The prior report presented P-matching counts and AE-retention
counts **separately**; those counts do **not** establish that the same pairs satisfy both criteria.
Here:

```
jointly_qualified = provisional_P_match AND AE_retention
```

using the **exact** frozen definitions (`provisional_pass` from the frozen matcher;
AE retention = `mag > 1e-6 AND rel > 0.20`), **without relaxing any threshold**. The tighter subset
uses the already-reported criterion `activation cell_norm ≤ 0.05`, applied to the pair's activation
mismatch under the original pairwise definition (no new definition invented).

**Per-tail joint qualification (`DERIVED`).**

| L | generated | P-match | AE-ret | **joint** | joint frac | joint ≤ 0.05 | med act-mismatch | med \|dAE\| | distinct \|dAE\| | schedules |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 280 | 21 | 5 | 18 | **4** | 0.19 | 0 | 0.0899 | 5.99e-04 | 4 | 4 |
| 290 | 21 | 10 | 18 | **9** | 0.43 | 0 | 0.0747 | 5.43e-04 | 9 | 9 |
| 300 | 21 | 18 | 18 | **16** | 0.76 | 3 | 0.0632 | 4.87e-04 | 16 | 16 |
| 310 | 21 | 19 | 18 | **17** | 0.81 | 10 | 0.0463 | 3.85e-04 | 17 | 17 |
| 320 | 21 | 20 | 15 | **14** | 0.67 | 14 | 0.0330 | 2.88e-04 | 14 | 14 |
| 330 | 21 | 20 | 15 | **14** | 0.67 | 14 | 0.0228 | 2.11e-04 | 14 | 14 |
| 340 | 21 | 20 | 12 | **11** | 0.52 | 11 | 0.0148 | 1.45e-04 | 11 | 11 |
| 350 | 21 | 21 | 9 | **9** | 0.43 | 9 | 0.0093 | 9.69e-05 | 9 | 9 |

**Totals.** generated = **168**, P-match = **133**, AE-retaining = **123**, **jointly qualifying = 94**,
joint (tight ≤ 0.05) = **61**.

**Distribution of AE differences.** Every tail's number of **distinct** `|dAE|` values equals its joint
count (e.g. L310: 17 distinct among 17 joint; L280: 4 distinct among 4 joint) → the joint AE signal is
**non-degenerate**; it is not one repeated value. Median relative AE difference declines monotonically
with tail length (0.525 → 0.252), and median activation mismatch declines monotonically (0.0899 → 0.0093)
— i.e. longer common tails both converge `P` further and shrink `|dAE|`, consistent with the prior
report's convergence-vs-retention trade-off.

**Six-tail window.** The prior report's convergence-vs-retention window `{290,…,340}` **survives** the
joint intersection: joint counts `290→9, 300→16, 310→17, 320→14, 330→14, 340→11` (all non-zero,
all non-degenerate). **`six_tail_window_survives = True`.**

**Largest usable joint sample.** **L310** (17 jointly-qualifying pairs), followed by L300 (16) and
{320, 330} (14 each).

**Sufficiency for an exploratory comparison.** YES — 94 jointly-qualifying pairs → 188 records across
**17 independent schedule groups**, balanced classes. This is a non-degenerate set and satisfies the
Phase-C entry condition. **But: pairs are not independent units.** The 94 pairs collapse to **17
independent `(h_frac, amp)` schedule units** (§4); all downstream accuracy is grouped by that unit.

---

## 4. Independent schedule representation

**Unit definition (critical).** The experimental unit is the **independent `(h_frac, amp)` schedule**,
not the pair. Pairs sharing a schedule (across different tails) are **not** independent replications and
are never split across partitions.

**Coverage of the 21 total schedules (`DERIVED`).**

- Total independent schedules: **21** (`h_frac ∈ {0.2,…,0.8}` × `amp ∈ {0.75,1.0,1.25}`).
- Schedules contributing ≥1 jointly-qualifying pair: **17**.
- Schedules absent from the joint set: `(0.7, 1.25)`, `(0.8, 0.75)`, `(0.8, 1.0)`, `(0.8, 1.25)`.

**Contribution per schedule (jointually-qualifying pairs).**

| schedule | pairs | schedule | pairs | schedule | pairs |
|---|---:|---|---:|---|---:|
| h=0.2,a=0.75 | 8 | h=0.4,a=1.25 | 5 | h=0.6,a=0.75 | 5 |
| h=0.2,a=1.0 | 8 | h=0.5,a=0.75 | 6 | h=0.6,a=1.0 | 4 |
| h=0.2,a=1.25 | 7 | h=0.5,a=1.0 | 5 | h=0.6,a=1.25 | 3 |
| h=0.3,a=0.75 | 7 | h=0.5,a=1.25 | 5 | h=0.7,a=0.75 | 3 |
| h=0.3,a=1.0 | 7 | h=0.4,a=1.0 | 6 | h=0.7,a=1.0 | 2 |
| h=0.3,a=1.25 | 5 | h=0.4,a=0.75 | 8 | | |

- **All 21 schedule conditions represented?** NO — 17 of 21. The four absent schedules are the most
  extreme recency-known ones (`h=0.7/0.8` at higher amplitude), i.e. the schedules whose members are
  most distinguishable by `P` and therefore least likely to yield valid matches / retained AE.
- **Disproportionate contribution?** Mild. Contribution ranges 2–8 pairs per schedule; no single
  schedule dominates (max share ≈ 8.5% of the 94 joint pairs). The imbalance is a tail-count effect
  (schedules that qualify at more tails contribute more pairs), not a single-schedule artifact.
- These 17 independent units — not 94, not 188 — are the true sample size for any inference.

---

## 5. Exploratory interpreter methodology

**Target label.** Pre-registered history distinction encoded by the schedule pair: member role within
a matched pair — **A = early intake** over `[0, h)`, **B = late intake** over `[D−h, D)`. Labels are
fixed by construction **before** any fitting and were not changed after inspecting results.

**Data representation (frozen field order).** Each record → its fields' values over the interior mask
(rows/cols 1..14 = **196 cells/field**) flattened in frozen order.

| Model | Contents | Dim |
|---|---|---:|
| `P` | `activation, memory, fieldDepth, baseline, structuralResistance, transport` | 1176 |
| `P_AE` | `P` + `activationExposure` | 1372 |
| `P_res` | `P` + activation-residual (member − pair midpoint) | 1372 |
| `P_AE_res` | `P` + `activationExposure` + activation-residual | 1568 |

**Only** `activationExposure` is added to Model B in the **primary** comparison. The other five
accumulators are **excluded** from this exploratory test. No manually engineered features, no nonlinear
transformations, no post-hoc feature selection.

**Interpreter family (N1-D v2 §6.1 only).** Closed-form statistical; linear least-squares /
discriminant; **logistic regression (binary only)**; **nearest centroid**; **kNN k=3**. No neural
networks, deep learning, arbitrary classifiers, or hyperparameter searches were introduced.

**Selection.** Any interpreter is selected using **training/validation data only**; both models use the
same selected method and the same evaluation partitions wherever a fair paired comparison is supported.
- **Primary protocol:** repeated **grouped 5-fold CV** (10 repeats). In each fold, interpreter selection
  is done by an **inner grouped CV on the training split only**, choosing by the neutral mean
  balanced-accuracy of (`P`, `P_AE`) so the choice cannot favour Model B.
- **Robustness protocol:** each interpreter **fixed**, evaluated on pooled held-out predictions across
  repeats — this removes selection variance and exposes per-interpreter behaviour.
- Additionally, a per-tail nearest-centroid `Δ_AE` is reported.

**Why both protocols.** The primary protocol is the pre-specified, leakage-safe comparison; the
robustness protocol guards against the possibility that a single pooled number hides interpreter-specific
behaviour (it does — see §7/§8).

---

## 6. Leakage-prevention and partition details

- **Both members of a pair remain in the same partition.** Feature vectors are the two members of each
  pair; a pair is never split.
- **Repeated-tail records from the same schedule do not leak.** Grouping key = independent schedule
  identity `(round(h_frac,3), round(amp,3))`. All folds are **grouped**: an entire schedule's records
  (across all its tails) go to exactly one side.
- **Preprocessing fitted on training only.** A **per-model** `StandardScaler` is fitted on the training
  fold and applied to validation/held-out folds; no scaling statistic touches held-out data.
- **No feature/threshold selection on held-out.** Interpreter selection uses inner grouped CV on train
  only; `Δ_AE` is computed on held-out predictions never used for any selection.

**Partition identities & group counts (`DERIVED`).**

- Records: **188** (94 pairs × 2 members). Independent groups: **17**.
- Classes: `{A(early): 94, B(late): 94}` → **balanced** (no class-imbalance weighting needed).
- Primary repeated grouped 5-fold, repeat 0 fold report:

| fold | interpreter | train recs | test recs | train groups | test groups |
|---:|---|---:|---:|---:|---:|
| 0 | logistic | 158 | 30 | 13 | 4 |
| 1 | logistic | 140 | 48 | 13 | 4 |
| 2 | logistic | 156 | 32 | 14 | 3 |
| 3 | logistic | 152 | 36 | 14 | 3 |
| 4 | logistic | 146 | 42 | 14 | 3 |

- **Held-out independent-group count** per fold: 3–4. Total independent schedule groups: 17.
- **Limitation flagged explicitly:** 17 independent groups is a **small** unit count. The held-out
  group counts (3–4) are sufficient for **exploratory** feasibility only and are **not** adequate for a
  powered inferential test. Multiple tail records are **never** treated as independent schedules.

---

## 7. `P`-only versus `P+AE` results

### 7.1 Primary — repeated grouped 5-fold CV (train-only interpreter selection)

| Model | Accuracy mean | [min, max] | n |
|---|---:|---|---:|
| `P` | 0.9979 | [0.9787, 1.0000] | 10 |
| `P_AE` | 0.9979 | [0.9787, 1.0000] | 10 |
| `P_res` | 0.9995 | [0.9947, 1.0000] | 10 |
| `P_AE_res` | 0.9989 | [0.9947, 1.0000] | 10 |

- **`Δ_AE = Accuracy(P+AE) − Accuracy(P) = +0.0000`** (identical in all 10 repeats).
- `Δ_res = +0.0016`, `Δ_AE+res = +0.0011` (both within run-to-run noise of a near-ceiling baseline).
- Interpreter selection counts over 50 folds: `{logistic: 49, knn3: 1}`.

### 7.2 Robustness — fixed interpreter, pooled held-out

| interpreter | acc(P) | acc(P+AE) | **Δ_AE** | acc(P+res) | Δ_res | acc(P+AE+res) | Δ_AE+res |
|---|---:|---:|---:|---:|---:|---:|---:|
| nearest_centroid | 0.7782 | 0.7085 | **−0.0697** | 0.8926 | +0.1144 | 0.8697 | +0.0915 |
| knn3 | 0.9915 | 0.9904 | **−0.0011** | 1.0000 | +0.0085 | 0.9989 | +0.0074 |
| logistic | 1.0000 | 1.0000 | **+0.0000** | 0.9995 | −0.0005 | 0.9995 | −0.0005 |

**Per-class accuracy & confusion (repeat 0).**

- `logistic`, `P`: accuracy 1.0000; A-early = 1.0000, B-late = 1.0000; confusion TN=94 FP=0 FN=0 TP=94.
  `P+AE`: identical (1.0000). → **ceiling, zero headroom.**
- `nearest_centroid`, `P`: accuracy 0.7819; A-early = 0.9574, B-late = 0.6064; TN=90 FP=4 FN=37 TP=57.
  `P+AE`: accuracy 0.7074; A-early = 0.8191, B-late = 0.5957; TN=77 FP=17 FN=38 TP=56. → AE **degrades**
  the separable class.
- `knn3`, `P`: accuracy 0.9947; A-early = 1.0000, B-late = 0.9894; TN=94 FP=0 FN=1 TP=93.
  `P+AE`: identical 0.9947. → no change.

**Per-tail `Δ_AE` (nearest centroid).**

| L | 280 | 290 | 300 | 310 | 320 | 330 | 340 | 350 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| acc(P) | 1.000 | 0.944 | 0.906 | 0.882 | 0.786 | 0.714 | 0.545 | 0.500 |
| acc(P+AE) | 1.000 | 0.833 | 0.781 | 0.735 | 0.714 | 0.679 | 0.545 | 0.500 |
| **Δ_AE** | 0.000 | −0.111 | −0.125 | −0.147 | −0.071 | −0.036 | 0.000 | 0.000 |

**Reading.** Where `P`-only is not at ceiling (nearest-centroid, mid tails), AE **hurts**; where `P`-only
is at ceiling (logistic; short tails), AE does **nothing**. AE improves classification over `P` in
**no** tail and under **no** interpreter. The `Δ_AE = 0` primary result is not an artifact of a single
fold: it held in all 10 repeats.

---

## 8. Residual-activation control results

Per the task: **do not assume correlation proves redundancy**, and **do not silently replace** the
primary `P` vs `P+AE` comparison with a residual-adjusted one. The primary comparison stands in §7. Here
we add the pre-specified 4-way decomposition: (1) `P` only; (2) `P`+AE; (3) `P`+activation-residual;
(4) `P`+AE+residual. The residual = `member_activation − pair_midpoint_activation`, computed from the
existing matched-pair records using the frozen matching definition; it is fitted on training data only.

| Quantity (primary protocol) | Value |
|---|---:|
| `Δ_AE` (AE improves over P?) | **+0.0000** → NO |
| `Δ_res` (does activation-residual alone produce comparable improvement?) | +0.0016 |
| `Δ_AE` after including residual (`P_AE_res` vs `P_res`) | 0.9989 − 0.9995 = **−0.0005** → NO |

| Quantity (nearest-centroid robustness) | Value |
|---|---:|
| `Δ_AE` | −0.0697 (AE hurts) |
| `Δ_res` | +0.1144 (residual helps) |
| `Δ_AE` given residual (`P_AE_res` − `P_res`) | 0.8697 − 0.8926 = **−0.0229** (AE still hurts) |

**Findings.**

1. **Does AE improve classification over P?** **NO** — in the primary protocol `Δ_AE = +0.0000`; in the
   robustness protocol `Δ_AE ∈ {0.0000, −0.0011, −0.0697}` (never positive).
2. **Does activation-residual alone produce comparable improvement?** The residual channel produces a
   **small, interpreter-dependent** gain (`Δ_res = +0.0016` primary; `+0.1144` nearest-centroid;
   `+0.0085` knn3; `−0.0005` logistic). Where there is headroom to gain (nearest-centroid), the
   **residual**, not AE, is the term that carries it.
3. **Does AE retain incremental improvement after the residual control?** **NO.** Adding AE on top of
   the residual never helps (`P_AE_res` ≤ `P_res` in both informative configurations). AE carries no
   incremental information beyond `P` **and** beyond the activation-residual channel.
4. **Stability across eligible tails.** `Δ_AE ≤ 0` in **every** tail (max = 0.0000 at L280/340/350,
   min = −0.147 at L310). No tail shows a positive AE gain — the pattern is stable, not a single-tail fluke.
5. **Dependence on a few schedule groups.** No — the zero/negative result holds across the 17
   contributing schedules and 8 tails; it is not driven by one group.

**Interpretation (`INTERPRETATION`).** The residual-activation association reported earlier
(Pearson ≈ 0.995, Spearman ≈ 0.997) is consistent with — and here is behaviourally corroborated by —
the residual term, **not** AE, being the channel through which any small separable signal appears. AE
adds nothing on top of `P`; the small remaining separability is a **residual-P (activation) channel**,
which by construction is not the non-redundant historical information the central hypothesis concerns.
This is exactly the ambiguity that limited the prior feasibility report, now resolved against a
non-redundant AE role on these schedules.

---

## 9. Limitations

1. **Interpreters may fail to extract, not only information may be absent.** A zero `Δ_AE` is a
   **non-detection** under the permitted family; it does not establish `I(X; history | P) = 0`.
2. **Small independent sample.** 17 independent schedule groups (3–4 held-out groups/fold). Adequate for
   *exploratory feasibility*; **not** adequate for a powered inferential claim. **No statistical
   significance is claimed** — no valid pre-specified inference procedure is justified by this unit count.
3. **Ceiling effect.** Under the primary protocol `P`-only reaches 0.9979–1.0000, so there is almost no
   headroom for AE to demonstrate a gain even if a tiny signal existed. The informative (non-ceiling)
   case is nearest-centroid, where AE is **negative**.
4. **Coverage gap.** 4 of 21 schedules (`h=0.7/0.8` at higher amplitude) contribute no jointly-qualifying
   pairs — precisely the most `P`-separable schedules. The conclusion does not extend to them.
5. **Single source & horizon.** Canonical source `(8,8)`, frozen 400-step horizon, F1 recency schedules
   only. No claim about other locations, horizons, or schedule families.
6. **Activation-residual control is a proxy.** The residual is a within-pair activation contrast, not an
   exhaustive model of "residual activation"; it is defensible here only because it was pre-specified and
   fitted train-only.
7. **No significance, no confidence intervals.** Exploratory point estimates only; no p-values asserted.

---

## 10. Feasibility evidence vs confirmatory D2 — explicit distinction

| Aspect | This exploratory test | Confirmatory D2 (NOT run) |
|---|---|---|
| Data | Existing 168-pair D2-feasibility records, reused | Newly generated, pre-registered |
| Endpoint | `Δ_AE = Acc(P∪AE) − Acc(P)` on eligible records | Full `Δ_D2 = Acc(P∪X) − Acc(P)`, `X` = all accumulators |
| Unit count | 17 independent schedules (exploratory) | Powered per D-12 (≥8 held-out/class minimum) |
| Inference | None claimed; feasibility signal only | Pre-specified inference supported by design |
| Scope | F1 schedules, single source, frozen horizon | Per Stage-2 specification (not written) |
| Verdict authority | **Exploratory — no scientific head-line** | Would test the central hypothesis |

This report **does not** compute the confirmatory `Δ_D2`, **does not** test the full accumulator set, and
**reaches no** scientific verdict on `H: I(X; history | P) > 0`. It provides a single, bounded,
existing-data exploratory probe of AE specifically.

---

## 11. Recommendation for the next research decision

**Finding.** On the existing D2-feasibility data, `activationExposure` provides **no extractable history
advantage beyond `P`** under every permitted interpreter and every eligible tail (`Δ_AE ≤ 0` throughout;
primary `Δ_AE = +0.0000`). The small remaining separability that does exist is carried by the
**activation-residual channel**, not by AE, confirming the confound flagged in the prior report rather
than clearing it in AE's favour.

**Recommendation.**

1. **Do NOT advance `activationExposure` as a candidate non-redundant historical signal** on the tested
   F1 schedules. AE is redundant with `P` (and with the activation-residual) for the history-classification
   task as operationalized here.
2. **Do NOT prepare a confirmatory D2 specification on the strength of these results.** The decisive
   reason is the ceiling in §7/§9: `P`-only already separates the two histories near-perfectly, so the
   `Δ_D2` design cannot exhibit an AE/X advantage on this exact schedule/baseline pairing regardless of
   whether one exists. A confirmatory D2 here would be **under-powered by construction**, not merely
   by sample size.
3. **If any further substrate work is contemplated**, it should first establish a **schedule/baseline
   regime in which `P`-only is materially below ceiling** (i.e. present-state fields do *not* already
   reveal history), otherwise no accumulator can demonstrate a `Δ` advantage. That is a **design
   pre-condition**, not a request to relax thresholds.
4. **Do not treat this as a negative result for `H`.** It is a valid negative **for AE on these
   schedules**; conditional mutual information is neither established nor excluded.

**Final gate.**

> ### `NO AE ADVANTAGE DEMONSTRATED`
>
> **Does the evidence justify preparing a confirmatory D2 specification?** **NO** — not on this
> schedule/baseline regime. `P`-only already separates the histories near ceiling, so a confirmatory D2
> on this exact configuration would be structurally unable to detect an accumulator advantage. Prepare a
> confirmatory D2 only if a future feasibility stage first identifies a regime where `P`-only separation
> is materially below ceiling.

Per the task's stop rule: **confirmatory D2 is not executed, Stage 2 is not frozen, and D3 / N2 / N3 /
receiver / PPO / MARL are not started.** The task ends here.

---

## 12. Exact list of files inspected and files created

**Files inspected (read-only).**

Governing review / pre-registration / prior results:
- `PHASE_N1D_D2_DESIGN_FEASIBILITY_REVIEW.md`
- `PHASE_N1D_D2_FEASIBILITY_PREREGISTRATION.md`
- `PHASE_N1D_D2_FEASIBILITY_RESULTS.md`
- `PHASE_N1D_REDESIGN_REPORT_v2.md` (permitted interpreter family §6.1; representation/partitions Part 7; decision rules Part 11)
- `PHASE_N1D_PART14_DECISION_REVIEW.md`, `PHASE_N1D_PART14_DECISION_SIGNOFF.md`
- `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2)
- `PHASE_N1D_PILOT_RESULTS.md`, `PHASE_N1D_F1_REFINEMENT_RESULTS.md`

Frozen source / matcher:
- `scripts/java_faithful_substrate.py` (imported unmodified)
- `scripts/run_n1d_pilot.py` (frozen matcher / generator / thresholds; imported unmodified)
- `scripts/run_n1d_d2_feasibility.py` (generator of the existing dataset)

Existing data artifacts:
- `scripts/n1d_d2_feasibility.json`
- `scripts/n1d_d2_feasibility_pairs.npz`
- `scripts/n1d_d2_feasibility.log`
- `scripts/n1d_d2_feasibility_console.txt`
- `scripts/n1d_pilot.json`, `scripts/n1d_pilot.log`, `scripts/n1d_pilot_pairs.npz`

**Files created (additive, no overwrite).**

- `scripts/analyze_n1d_ae_interpreter.py` — read-only analysis script (Phases A–D); imports the frozen
  matcher; regenerates no trajectories.
- `scripts/n1d_ae_interpreter_results.json` — raw evidence backing this report.
- `scripts/n1d_ae_interpreter_console.txt` — full console log.
- `PHASE_N1D_AE_INTERPRETER_FEASIBILITY_RESULTS.md` — this report.

**No existing artifact was overwritten or deleted. No Git state was changed.**

---

### Evidence-class summary

- **OBSERVED:** record counts/ids/grid; stored field lists; frozen thresholds; blindness guard;
  artifact hashes; per-tail joint counts; class balance; confusion matrices; selected interpreters.
- **DERIVED:** the seven Phase-A reconstructions (all MATCH); joint fractions; schedule coverage;
  `Δ_AE`/`Δ_res`/`Δ_AE+res`; per-tail `Δ_AE`; held-out group counts.
- **INTERPRETATION:** AE redundant with `P` and with the activation-residual on the tested schedules;
  the residual (not AE) is the channel through which small residual separability appears; a
  confirmatory D2 on this regime would be under-powered by construction.
- **LIMITATION:** small independent-unit count (17); ceiling effect; interpreter non-detection ≠ zero
  information; coverage gap; single source/horizon.

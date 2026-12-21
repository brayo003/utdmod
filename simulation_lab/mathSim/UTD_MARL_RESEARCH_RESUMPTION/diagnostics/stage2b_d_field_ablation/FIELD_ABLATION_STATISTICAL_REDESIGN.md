# Stage 2b-D Per-Field Observation Ablation — Statistical Redesign

**Date:** 2026-12-21
**Branch / HEAD:** `defect-correction-baseline` @ `bc5075f938be6c08142aa390a388cd81bc448405`
**Status:** DESIGN ONLY — no training, evaluation, or code modification performed.
**Scope:** Follow-up to the completed Gate-2 campaign (`diagnostics/stage2b_d_gate2_runs/`), not a re-decision of Gate 2. The registered Gate-2 verdict remains `NO EVIDENCE`.

---

## 1. What the existing procedure registered

From `field_ablation_lib.py`, `field_ablation_stats.py`, and the pre-flight artifact:

* **Policies evaluated:** frozen arm-B (full-substrate) Gate-2 checkpoints `armB_seed{0..5}/latest.ckpt.pt`.
* **Primary endpoint:** per-seed sampled-policy recovery on `E_prim` (`E_prim.sampled.recovery_mean`, 32 geometries = 4 training centres × 8 held-out `D4_ODD` offsets).
* **Primary contrasts:** `Δ_f = BASE − f_ZERO` for the five single-field conditions `f ∈ {A, M, D, B, S}`.
* **Test:** exact one-sided paired sign-flip permutation over `n` policy seeds (enumeration of all `2^n` sign patterns in `stage2b_d_gate2_stats.sign_flip_pvalue`).
* **Multiplicity:** Holm–Bonferroni over the family of five single-field recovery contrasts at `α = 0.05`.
* **Contextual:** `BASE − RESOURCE_ONLY` and `BASE − SPATIAL_SHAM` reported outside the Holm family.
* **Seeds:** `G2.SEEDS = [0,1,2,3,4,5]` (n = 6). These are independent **training** seeds, not evaluation geometries.

### 1.1 The resolution defect (verified, not new)

For exact sign-flip tests the one-sided p-value is an integer multiple of `2^-n`, so the minimum attainable p at n = 6 is:

```
p_min(6) = 2^-6 = 1/64 = 0.015625
```

The first Holm threshold for a family of m = 5 is:

```
α / m = 0.05 / 5 = 0.01
```

Since `0.015625 > 0.01`, the first ordered comparison can never be rejected, and Holm's step-down chain stops there: the registered five-field procedure cannot reject any field at n = 6, even with 6/6 identical signs. Existing `field_ablation_stats.py` already computes and reports this via `resolution_limit()` and states it in the docstring. The defect is therefore known and documented; what was missing was a corrected design.

---

## 2. Attainable p-value resolution for candidate sample sizes

Holm thresholds at α = 0.05 over m = 5 ranked tests are:

| Rank | Threshold α/(5−r+1) |
|---|---|
| 1 | 0.0100000 |
| 2 | 0.0125000 |
| 3 | 0.0166667 |
| 4 | 0.0250000 |
| 5 | 0.0500000 |

Because Holm is step-down, the binding requirement for any rejection at all is `p_min ≤ 0.01`. All five ranks are attainable iff `p_min ≤ 0.01` (the smallest threshold dominates).

| n | p_min = 2^-n | First Holm threshold attainable? | All five Holm ranks attainable? | Independent policy seeds required |
|---|---|---|---|---|
| 6 | 0.0156250 | **No** | **No** | 6 (existing) |
| 7 | 0.0078125 | **Yes** | **Yes** | 7 |
| 8 | 0.0039063 | Yes | Yes | 8 |
| 9 | 0.0019531 | Yes | Yes | 9 |
| 10 | 0.0009766 | Yes | Yes | 10 |
| 12 | 0.0002441 | Yes | Yes | 12 |

**Minimum for any confirmatory rejection:** n = 7. At n = 7 the only p-value that clears the first threshold is the all-same-sign tail (typically 7/7 consistent). At n = 9 the resolution is fine enough to accommodate a single discordant seed at the first threshold (approximately p ≈ 2/512 ≈ 0.0039 under comparable magnitudes), but power remains the separate binding constraint (§5).

**Attainability is not power.** The table says only which p-values exist arithmetically. It says nothing about the probability of observing a low p-value if a field truly matters; that is addressed in §5.

---

## 3. Two redesign strategies

### Strategy A — Expand independent policy seeds (same five-field Holm family)

Add fresh, independently trained arm-B Gate-2 policies and evaluate all eight conditions on every seed, preserving the paired design `(condition, seed)` and the five-field Holm family.

* Attainability achieved at n = 7; resolution and power improve monotonically with n.
* Preserves the original scientific question without imposing a hypothesis order.
* Directly comparable with the 6 registered Gate-2 seeds; all conditions for every seed use the same analysis families.
* Cost: new full Gate-2 arm-B training runs at 500 episodes each (not extra evaluation geometries). Candidate new seeds cannot reuse seed 6, which was consumed by the non-registered 250-episode pilot (`stage2b_d_gate2_pilot_seed6/`).

### Strategy B — Pre-registered fixed-sequence (or hierarchical) testing

Order the five field hypotheses `H1 → H2 → … → H5` before execution; test each at α = 0.05 only if all earlier hypotheses were rejected, stop at the first non-rejection.

* **FWER control:** strong control of family-wise error at α = 0.05 without multiplicity adjustment, provided the order is fixed independently of the data.
* **Stopping rule:** stop at first failure; later hypotheses are untested and unsupported (not negative).
* **Power advantage:** if the largest / most theoretically motivated effect is placed first, the first test is effectively a single α = 0.05 sign-flip test. Under simulation at n = 9, a single test at `dz = 1.0` has power ≈ 0.86 versus ≈ 0.55 for the same contrast under five-field Holm.
* **Serious drawback for this question:** the scientific question is *which* of A, M, D, B, S carries the information; there is no defensible data-independent priority order. The three existing `A_ZERO` seeds already show a near-zero recovery change (mean Δ ≈ 0.08), which makes an order placing A early likely to stop immediately; choosing the order after inspecting those seeds would be data-dependent ordering (selection bias) and is not acceptable. If a later-listed field mattered while an earlier one did not, the design would return "no evidence" for the later field despite a real effect.
* At n = 6, fixed-sequence would technically allow rejecting H1 (p_min = 0.0156 ≤ 0.05), but it would still have poor resolution/power and would answer only one pre-ordered field.

### 3.1 Recommendation

**Adopt Strategy A with n = 9 independent policy seeds (existing seeds 0–5 plus fresh seeds 7, 8, 9) and the five-field Holm–Bonferroni family at α = 0.05.**

Rationale:

1. The question ("which fields does the learned policy use?") is a family-wise discovery question; Holm controls FWER across all five fields without requiring a defensible prior ordering.
2. n = 9 exceeds the n = 7 attainability floor and gives materially better power than n = 7 for the large effects this design can realistically detect (e.g. at `dz = 1.25`, power ≈ 0.75 vs ≈ 0.46 at n = 7, §5). n = 12 would raise power further (≈ 0.92 at `dz = 1.25`, ≈ 0.75 at `dz = 1.0`) but requires three additional expensive training runs; it can be considered only if the resource budget supports 6 new arm-B runs instead of 3.
3. A fixed-sequence is retained only as an optional **secondary descriptive** ordering analysis, never as the primary confirmatory rule.

Because n = 9 still has modest power for moderate effects, the design must report non-significant fields as "not demonstrated under this design", never as "irrelevant".

---

## 4. Power analysis — assumptions and simulation

### 4.1 Stated assumptions (not measured field effects)

* Paired per-seed differences `d_i = BASE_recovery_i − f_ZERO_recovery_i` are modelled as i.i.d. `N(δ, σ_d²)`.
* Standardized effect `dz = δ / σ_d`.
* **σ_d is not reliably estimated for field ablations.** As a reference scale only, the registered Gate-2 contrasts had SD across 6 seeds of ≈ 10.30 (`B−A`) and ≈ 10.18 (`B−C`) recovery units on E_prim; arm-B E_prim recovery itself had between-seed SD ≈ 10.47 (mean 50.96). These are *plausible-scale anchors*, not estimates of field-ablation variance. Sensitivity is run at σ_d ∈ {5, 10, 15} recovery units.
* Mapping: at σ_d = 10, a mean drop of 5 / 10 / 15 / 20 recovery units corresponds to dz = 0.5 / 1.0 / 1.5 / 2.0. These are sensitivity scenarios, not claims about true effects.
* The three existing `A_ZERO` units (seeds 0–2) are not used to set effect or variance assumptions. Descriptively, their paired differences are [0.0, +0.250, 0.0] recovery units (entropy differences ≤ 0.003); that is a 3-seed observation and cannot establish that A is irrelevant.

### 4.2 Simulation

Exact sign-flip p-values were computed by sign enumeration; Holm step-down was applied to each simulated replicate. `R = 3000` Monte Carlo replicates per cell, seed 20261221. Primary simulation scenario: one truly active field and four null fields (the realistic sparse case for a discovery family). Probability of rejecting the active field:

| dz | n=6 | n=7 | n=8 | n=9 | n=10 | n=12 |
|---|---|---|---|---|---|---|
| 0.5 | 0.000 | 0.075 | 0.100 | 0.136 | 0.176 | 0.198 |
| 0.8 | 0.000 | 0.205 | 0.245 | 0.363 | 0.423 | 0.526 |
| 1.0 | 0.000 | 0.304 | 0.418 | 0.545 | 0.627 | 0.748 |
| 1.25 | 0.000 | 0.456 | 0.594 | 0.755 | 0.839 | 0.919 |
| 1.5 | 0.000 | 0.614 | 0.768 | 0.887 | 0.949 | 0.982 |
| 2.0 | 0.000 | 0.848 | 0.957 | 0.992 | 0.997 | 1.000 |

For comparison, a single pre-specified test at α = 0.05 (fixed-sequence with the active field first) has power at n = 9 of 0.381 / 0.708 / 0.862 / 0.957 / 0.991 / 1.000 for dz = 0.5 / 0.8 / 1.0 / 1.25 / 1.5 / 2.0 — higher per contrast because no multiplicity correction is paid, but only for the first ordered hypothesis.

Scenario where all five fields are truly active at the same dz, probability that Holm rejects **all five** (and any rejection):

| dz | n=7 (all / any) | n=9 (all / any) | n=12 (all / any) |
|---|---|---|---|
| 1.0 | 0.108 / 0.813 | 0.379 / 0.981 | 0.725 / 0.999 |
| 1.5 | 0.721 / 0.990 | 0.958 / 1.000 | 0.997 / 1.000 |
| 2.0 | 0.985 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 |

### 4.3 Power interpretation for n = 9

* **Large effects** (dz ≥ 1.25, i.e. mean drop ≥ ~12.5 units at σ_d = 10): power for a single active field ≈ 0.76–0.99.
* **Moderate effects** (dz ≈ 1.0, drop ≈ 10 units at σ_d = 10): power ≈ 0.55. A non-significant result is genuinely inconclusive.
* **Small effects** (dz ≤ 0.5, drop ≤ ~5 units): power ≤ 0.14 even at n = 9; such effects are effectively untestable at this sample size and should be reported as underpowered.
* **Sensitivity:** if true σ_d is 15 rather than 10, a 10-unit drop is dz = 0.67 (power ≈ 0.22 at n = 9); if σ_d is 5, a 10-unit drop is dz = 2.0 (power ≈ 0.99). Power is therefore critically dependent on between-policy variability, which is unmeasured for field ablations; this is an unresolved design uncertainty.
* Normal-distribution simulation is an approximation; the exact sign-flip test assumes symmetry under H0 but power under alternative depends on the actual difference distribution. Heavy tails or one outlier seed would reduce realized power relative to these numbers.

---

## 5. Decision rules (must be fixed before new execution)

Notation: `Δ_f = BASE − f_ZERO` per seed on `E_prim.sampled.recovery_mean`; positive Δ means hiding field f reduces recovery (field contributes). All rules require complete coverage and passing integrity checks; otherwise the result is `INCONCLUSIVE` regardless of apparent effects.

### 5.1 Evidence that a specific field contributes to learned performance

A field `f` is supported as contributing in the tested configuration iff:

1. its one-sided sign-flip p-value rejects under the pre-registered five-field Holm–Bonferroni procedure at α = 0.05 (computed on the full n = 9 paired seed set), **and**
2. the mean paired difference is positive (`mean Δ_f > 0`) and at least 7/9 seeds have positive differences (consistency floor declared here; a Holm rejection with contradictory direction/sign pattern is reported as anomalous, not as support);
3. supporting secondary endpoints (discovery rate, recovery-eligible occupancy, etc.) are directionally consistent where available, but cannot substitute for the primary endpoint.

Effect size, per-seed differences, median, exact p, Holm threshold, and descriptive bootstrap CI are always reported.

### 5.2 Evidence that a field is "not necessary" under the tested configuration

**Non-rejection of H0 is NOT evidence of irrelevance.** A field that fails to reject is reported as:

> "No statistically detectable dependence on field f at n = 9 under this design (mean Δ = …, 95% CI = …, power at assumed effect size = …); this is not evidence that f is unnecessary."

A claim of "not necessary" would require a formal equivalence test against a pre-specified negligibility margin, which is not part of this design. If such a claim is wanted later, it must be separately pre-registered with a margin and adequate n.

### 5.3 Evidence that spatial organisation matters

Contextual (outside the Holm family) comparisons `BASE − RESOURCE_ONLY` and `BASE − SPATIAL_SHAM`. Spatial organisation is supported if both mean contrasts are positive, both show at least 7/9 positive seeds, and both nominal one-sided sign-flip p-values are ≤ 0.05, with the caveat that these are contextual (unadjusted) statements. If single-field effects are absent while `RESOURCE_ONLY` or `SPATIAL_SHAM` effects are large, this pattern is interpreted as evidence that information is distributed across fields/spatial arrangement rather than carried by one observed field. It is not attributed to a single field.

### 5.4 Evidence that performance depends on multiple fields

Supported if either (a) at least two single fields are individually Holm-rejected under §5.1, or (b) `RESOURCE_ONLY` shows a larger drop than the largest single-field drop with a pre-specified paired contrast `(BASE − RESOURCE_ONLY) − (BASE − best_single_ZERO)` (equivalently `best_single_ZERO − RESOURCE_ONLY`) positive with nominal one-sided p ≤ 0.05 and consistency ≥ 7/9. Otherwise report the observed field-level pattern as unresolved between "one dominant field" and "distributed/redundant fields".

### 5.5 Inconclusive

Declared if any of: missing/failed evaluation unit, integrity or checkpoint/protocol mismatch, non-complete condition × seed coverage, any evaluated condition fails observation/substrate/reward integrity assertions, or the primary family produces no rejection while the confidence region spans both negligible and large effects (which is expected for moderate/small true effects). `INCONCLUSIVE` is not converted into a negative claim.

### 5.6 Historical boundary

This experiment does not alter Gate 2. The registered Gate-2 verdict remains `NO EVIDENCE`; the correct historical statement remains that B−A and B−C passed their registered Holm-adjusted contrasts, B−D failed, and the conjunctive registered gate therefore failed. The redesign investigates the unresolved field-attribution question only.

---

## 6. Summary of recommendation

| Item | Recommendation |
|---|---|
| Strategy | A — expand independent policy seeds, keep five-field Holm family |
| Sample size | n = 9 total: existing seeds 0–5 + fresh seeds 7, 8, 9 (seed 6 excluded: prior diagnostic pilot) |
| New training required | 3 fresh arm-B Gate-2 policies (500 episodes, identical config/protocol) |
| New evaluation units | 63 (of 72 total = 8 conditions × 9 seeds; 9 legacy units reusable after compatibility verification) |
| Primary test | exact one-sided paired sign-flip on `BASE − f_ZERO`, E_prim sampled recovery, Holm m = 5, α = 0.05 |
| Power caveat | adequate only for large effects (dz ≥ ~1.25); moderate/small effects remain inconclusive |
| Fixed-sequence | not primary; optional descriptive secondary only |

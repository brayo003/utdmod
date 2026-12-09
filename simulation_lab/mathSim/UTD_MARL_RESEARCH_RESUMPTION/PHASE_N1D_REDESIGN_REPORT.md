# PHASE N1-D — Redesign Proposal
## Historical Information Retention and Predictive Utility

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Document type:** **PROPOSAL — READ-ONLY REDESIGN.** This document designs an experiment; it executes nothing, changes no code, and alters no existing artifact. Status: **NOT EXECUTED / NOT AUTHORIZED.**
**Governing predecessor:** `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2) and its execution report `PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md`.
**Task source:** `/home/lenovo/Git/new_world/check.txt` (redesign N1-D; return a report; do not execute).
**Evidence classes used below:** `ARTIFACT` (directly read from existing files), `DERIVED` (follows from the frozen equations), `PROPOSAL` (a design choice that needs approval), `UNKNOWN` (not determinable from existing evidence).

> **Operating constraints honoured (per check.txt).** Read-only. No substrate equation, coefficient, threshold, update-ordering or production change; no change to the formal meaning of any variable; no assumption of semantics for A, M, D, B, S beyond their formal definitions; no modification or overwrite of any existing N1 artifact; no new substrate experiments; no parameter sweeps; no N2/N3/receiver/PPO/MARL; no Git state change. Python↔Java parity is **not** live-Minecraft validation.

---

## Part 0 — What was inspected, and the evidence/claim separation

**Inspected (all read-only, `ARTIFACT`):**
`PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2: §4.3, §4.4, §5-N1-D, Part 6.1, Part 8) · `PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md` · `scripts/run_n1_observer.py` · `scripts/run_n1_estimator.py` · `scripts/n1_conditions.json` · corrected `scripts/n1_observer.npz` + `n1_observer.log` · frozen substrate `scripts/java_faithful_substrate.py` (accumulator update path, `State.apply_unified_field_step`, lines 505–590) · `PHASE11B/11C` reports for conventions.

| Item | Directly established (`ARTIFACT`) | Suggested (`DERIVED`) | Unknown (`UNKNOWN`) |
|---|---|---|---|
| Old N1-D verdict | `INCONCLUSIVE`; `n_valid = 0` | — | — |
| H01–H04 matching | all 4 pairs fail `tol_field = 0.10`; activation δ `0.842–0.973`, fieldDepth δ `0.182–0.407`, memory δ `0.034–0.221`, baseline δ `0.015–0.231`, S δ `0.0` | the dominant failure is **activation**, because the contrast schedules end at different times | whether *any* admissible contrast can converge |
| Timing classifier | `val 0.857 → held-out 0.0`; held-out classes `{τ_Q,τ_G}` (tC absent) | calibration/partition defect + distribution shift | whether it is a genuine scientific failure |
| Accumulator witnesses | same-M / different-accumulator pairs exist (0.503 at w8, 0.693 at w16) | the accumulators are **not** a function of present M | whether the difference is *recoverable* history |
| Accumulator dynamics | `extentE` monotone; `burstEwma`/`aExp`/`fExp` are EWMA (τ = *,30,20 s); `memTimer`/`stabTimer` reset on violation | EWMA accumulators **forget** over a convergence tail longer than ~3τ | which accumulators survive at any specific tail length |

**What the new protocol must test:** whether, at endpoints that are **matched in the present non-accumulator state**, the accumulator vector (a) distinguishes controlled histories, (b) adds information beyond the present state, and (c) improves prediction of a subsequent standardized probe.

---

## Part 1 — Existing N1-D failure analysis

**1.1 The matching gate was never satisfiable by the chosen contrasts.** The §4.4 endpoint is `T = 400` and similarity is `δ_f = max_c|f_a−f_b| / max(max_c f_a, max_c f_b) ≤ 0.10` for every `f ∈ {A,M,D,B,S}` ([spec §4.4.2](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md#L253-L258)). The realised `δ_activation` was **0.84–0.97** on all four pairs. This is structural, not unlucky: activation is fast/transient, and every contrast deliberately ends its members at *different* moments (recency `[0,300)` vs `[100,400)`; interruption `[0,300)` vs `[0,150)∪[250,400)`; order swap; concurrent-vs-sequential). At `T=400` the late- or still-active member carries a large `A` while the settled member does not, so the present state **cannot** be close. **The H-set asked the present state to converge while the histories dictated that it not.**

**1.2 Zero valid pairs ⇒ no test.** With `n_valid = 0`, the four required §4.4.3 comparisons were never run (`comparisons` arrays empty). Per the registered rule (`≥ 3` valid pairs), the outcome is **INCONCLUSIVE**, and — as the spec itself insists — this is **not** evidence that the accumulators lack historical information.

**1.3 The timing-class test had a calibration/partition defect.** The estimator scored `val 0.857 → held-out 0.0` (`knn3`, selected on the calibration slice). Two concrete problems are visible in the code and data (`ARTIFACT`):
- **Class composition mismatch.** `split_timing` holds out `{C22–C25} ∪ {T01–T12}`, giving held-out per-class counts **`{τ_C: 0, τ_Q: 8, τ_G: 8}`**. The chosen model's validation slice is carved from the *calibration* set, which contains all three classes; the held-out set contains only two. A model that leans to `τ_C` scores exactly `0.0` on a `{τ_Q,τ_G}` test — the observed value. This is a **prior-shift / partition-construction artifact**, aggravated by (a) `knn3` on 6 raw accumulator features with no scaling and (b) the "≥ 8 held-out per class" rule being violated for `τ_C` (0) without forcing `INCONCLUSIVE`.
- **Conclusion.** The 0.0 is **not** a clean scientific negative. Per check.txt §8, the timing test should be **demoted to a secondary objective** and must **not** be the primary definition of historical information. The original result stays recorded unchanged.

**1.4 A ceiling insight ignored by the old design.** The six accumulators are dynamically heterogeneous (`ARTIFACT`, [substrate lines 528–570](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L528-L570)):
- `burstEwma` (EWMA of impulse), `activationExposure` (EWMA of `prevA`, τ = 30 s), `flowExposure` (EWMA of throughput, τ = 20 s) have a **finite memory horizon ≈ 3τ**;
- `memoryTimerSeconds`, `stabilityTimerSeconds` are **reset-on-violation contiguous timers** (they encode recent *contiguity*, not cumulative history; `stabilityTimerSeconds ≡ 0` in this regime);
- `extentE` is a **bounded monotone** stamp: `extentE ← 1−(1−extentE)·e^{−Δ/k}`, non-decreasing, never reset.

⇒ **`extentE` is the only accumulator that can retain arbitrary-length history; the EWMA accumulators decay, and the timers reset.** Any matched-endpoint design must confront this, and must **not** tune the tail to manufacture a survivor.

---

## Part 2 — Formal operational definition of historical information

*(Definitions only; no semantics assumed for A, M, D, B, S.)*

- **Trajectory** — one deterministic run of the frozen substrate under a documented input schedule over `[0, T]`.
- **History `H`** — the **controlled input schedule** (source set, active step-sets, and `impulse_magnitude = 0.037`) applied before the endpoint. It is the ground-truth label to be recovered.
- **Endpoint `w\*** — the pre-registered observation window (default `T = 400`, final window).
- **Present non-accumulator state `P`** — the six non-accumulator present fields `{activation, memory, fieldDepth, baseline, structuralResistance, transport}` at `w*`, on a predeclared interior mask.
- **Accumulator state `X`** — the six accumulators `{memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE}` at `w*`.
- **Matched trajectory pair** — two trajectories with **different** `H` but `P` within the pre-registered tolerance (Part 4). Matching uses **`P` only** — never `X`.
- **Historical information (operational)** — information about `H` carried by `X` **conditional on `P`**. Formally the estimand is the conditional mutual information `I(H ; X | P)`; **in practice it is estimated by the held-out incremental predictive improvement** of a classifier for `H` using `P ∪ X` over one using `P` alone, **on matched pairs**. *We do not claim to measure exact mutual information.*

**Boundary (mirrors check.txt).** This defines a **question**, not the meaning of the accumulator variables. Their equations and definitions are frozen and are **not** redefined here.

---

## Part 3 — Matched-trajectory experimental architecture

**Core construction (the fix for §1.1).** Each history contrast is built in **two segments**:
1. a **divergent segment** `[0, T−L)` in which the two members differ in a pre-registered way (recency / interruption / order / concurrency), sharing the **same source set, per-source effort `E_s` and total input**;
2. a **common convergence tail** `[T−L, T)` applied **identically** to both members, so that the fast present fields `{A,D,B,S,transport}` are driven toward the same trajectory while the slower `{M}` and the accumulators may retain the earlier difference.

**The central trade-off (stated, not hidden).** `L` controls whether the design is *testable*: `L` too short ⇒ `P` does not converge (the old failure); `L` too long ⇒ the EWMA accumulators (`τ = 20–30 s`; a window is 25 steps = 6.25 s) have decayed and only `extentE` can carry history. **`L` is pre-registered before any accumulator is inspected**, and the design reports *which* accumulators survive at that `L`. If the frozen equations make convergence hard, that is reported (§1.4) — **the equations are not modified to force convergence.**

**Experimental unit.** The **matched pair** (equivalently, the trajectory). Cells are **never** independent samples (pseudoreplication is forbidden). Inference is at pair/trajectory level.

**Per-pair loop.** Generate `H1,H2` → integrate to `T` → compare `P` (blind to `X`) → accept iff all matching criteria pass → only then inspect `X`.

**Counting rule.** A contrast set yields a number of **valid matched pairs**; the analysis requires `n_valid ≥ N_min` (Part 7). Failed pairs are reported individually with their full mismatch vector.

---

## Part 4 — Endpoint-matching algorithm and pre-registered tolerances (to be frozen before runs)

| Element | Proposal (`PROPOSAL` — requires approval) |
|---|---|
| Fields matched | `P = {A, M, D, B, S, transport}` (the old spec used 5; `transport` is added) |
| Matching level | **Cellwise** over a fixed interior mask (exclude the 1-cell boundary ring) **and** a spatially-aggregated check (per-field mean, p95, and peak location) |
| Normalization | Per field by a **fixed reference scale `s_f`** derived from a **pilot** set and frozen before confirmatory runs; **not** per-pair-relative (avoids conditioning the scale on the tested pair) |
| Per-field distance | `δ_f = max_c |f_a(c) − f_b(c)| / s_f` (normalized Chebyshev) |
| Joint distance | `D_joint = ‖(μ_a − μ_b) / s‖₂` over aggregated field means |
| Per-field tolerance | `τ_f` pre-registered per field (activation is expected to be the binding constraint) |
| Joint tolerance | `τ_joint` pre-registered |
| Accept rule | pair valid ⇔ (∀f: `δ_f ≤ τ_f`) ∧ (`D_joint ≤ τ_joint`) |
| Spatial alignment | fixed coordinates (no shift/rotation) |
| Invalid cells | interior mask; boundary ring excluded and reported |
| Order of operations | matching computed on a **`P`-only view** (the matching code cannot read `X`) |
| Post-hoc change | **none** — `τ_f`, `τ_joint`, `s_f`, mask are frozen; never loosened after seeing `X` |

**No-widening / no-replacement rule.** A failed pair is reported and **not** replaced based on whether `X` separates the histories. This is the specific flaw that made the old design's outcome uninterpretable.

---

## Part 5 — History-generation strategy

**Design goal.** Produce contrasts that (i) are documented, balanced, equal-effort, and (ii) are *expected* — but not *assumed* — to converge in `P` under the common tail.

**Contrast families (`PROPOSAL`; each instantiated with a common tail):**
| Family | Divergent segment (both members: same sources, same `E_s`, same total input) |
|---|---|
| F1 recency | early vs late intake, then common tail |
| F2 interruption | continuous vs split occupancy, then common tail |
| F3 source-order | identical input multiset, differing only in *which* site received each slot, then common tail |
| F4 concurrency | simultaneous vs sequential source activation, then common tail |

**Requirements.**
1. **Principled convergence:** a common tail of length `L` (Part 3) — justified by the fast-field time constants vs the EWMA τ's, and **pre-registered**.
2. **Non-adaptive selection:** histories are fixed before any accumulator is inspected; no contrast is dropped/re-added based on `X`.
3. **Pilot/confirmatory separation:** a **pilot** set fixes `s_f`, `τ_f`, `Lτ` and powers `N_min`; the **confirmatory** set is disjoint and never used for tuning.
4. **Multiplicity:** several matched pairs per family for pair-level inference.
5. **Immutable history:** the original H01–H04 runs and results remain a frozen historical record.

**Explicit statement (§7 of check.txt).** If the frozen equations make `P`-convergence difficult for a family, that family is reported **inconclusive/omitted with reason**, not rescued by schedule tuning.

---

## Part 6 — D1, D2, D3 estimands and evaluation methods

All three use the §6.1 permitted interpreter family (closed-form; linear LS; logistic (binary); nearest-centroid; kNN `k=3`), **one model selected per objective** on a validation slice **disjoint** from held-out, **no feature engineering**, unit = **matched pair**.

### N1-D1 — Historical distinguishability
- **Estimands:** held-out history-classification accuracy of `H` using three boundaries: **`X`-only**, **`P`-only**, and **`P ∪ X`** (leave-one-pair-out).
- **Chance:** `1/n_history_classes` (balanced). **Partition:** machine-checked **identical class composition** in validation and held-out (fixes §1.3).
- **Verdict:** PASS ⇔ `X`-only (or `P∪X`) exceeds chance with a pair-level 95% CI whose lower bound exceeds chance **and** survives the value/label shuffle. FAIL ⇔ at chance. INCONCLUSIVE ⇔ `n_valid < N_min`.

### N1-D2 — Incremental historical information *(carries the main claim)*
- **Estimands:** paired per-pair improvement `Δ = acc(P ∪ X) − acc(P)` on held-out pairs, as a surrogate for `I(H;X | P)`.
- **Primary statistic:** paired pair-level `Δ` with a **pair-level 95% CI** and a **permutation/randomization test** (labels exchangeable across pairs).
- **Must vanish** under **accumulator ablation** (drop `X`) and **accumulator-shuffle** (permute `X` across pairs).
- **Verdict:** PASS ⇔ `Δ` CI excludes zero and collapses under ablation/shuffle. FAIL ⇔ CI includes zero **given adequate power and valid matching**. INCONCLUSIVE ⇔ `n_valid < N_min`.

### N1-D3 — Functional predictive utility
- **Probe:** an identical **standardized probe** (documented, e.g. a fixed impulse burst at the matched site(s) for a fixed number of steps) applied to both members **after** matching.
- **Target:** the subsequent substrate response at a pre-registered horizon (e.g. `ΔA`, `ΔM` at the probe site over `h` steps).
- **Estimands:** held-out prediction error (or `R²`) of the probe response using `P` alone vs `P ∪ X`; paired per-pair difference.
- **Verdict:** PASS ⇔ `P ∪ X` improves held-out prediction with a pair-level CI excluding zero; FAIL ⇔ no improvement at adequate power; INCONCLUSIVE ⇔ `n_valid < N_min`.

**Separation rule.** Successful D1 does **not** imply D2; successful D2 does **not** imply D3. Each is reported independently (Part 9).

---

## Part 7 — Statistical design and power/precision justification

- **Unit:** matched pair / trajectory. Bootstrap and permutation resample **pairs**, never cells.
- **Fix for the N1-C CI problem (check.txt §9).** The previous N1-C `boot_ci` ([estimator lines 135–144](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1_estimator.py#L135-L144)) resampled **14 near-identical per-condition δ values**, giving an artificially narrow CI (`[0.2415, 0.2428]`) because the conditions are **deterministic, structurally-related configurations, not i.i.d. draws** (spec §4.3 Scrutiny 1). The redesign must **not** repeat this: (a) pre-register `N_min` from a **power/precision analysis** (target CI half-width `h*` on the paired effect at a stated confidence); (b) report CI width **as a function of pair count**; (c) forbid quoting a narrow CI computed from `< N_min` pairs; (d) prefer a **paired permutation test** over a percentile bootstrap when `n` is small and values are near-degenerate.
- **Class balance:** equal classes; report per-class performance and uncertainty.
- **Multiplicity:** D1/D2/D3 are three pre-registered hypotheses; if combined, apply a family-wise correction (e.g. Holm). Report both raw and corrected.
- **Minimum effect size of scientific interest:** pre-registered per objective.
- **Precision target (`PROPOSAL`):** choose `N_min` so the paired-effect CI half-width is `≤ h*` *a priori*; if the pilot cannot support `N_min`, the redesign returns INCONCLUSIVE rather than a wide-CI claim.

---

## Part 8 — Controls and leakage prevention

| Control | Purpose |
|---|---|
| `P`-only baseline (mandatory) | Guards against mistaking present-state correlation for history |
| Accumulator ablation (`X` removed) | Increment must collapse to the `P`-only level |
| Accumulator-shuffle null | Permute `X` across pairs |
| History-label shuffle | Recovery must collapse to chance |
| `extentE`-specific check | Distinguish "monotone stamp retained" from "decaying EWMA retained" |
| Single-accumulator ablation | Attribute any effect (descriptively) |

**Leakage rules:** matching computed on a `P`-only view; **matching never reads `X`**; held-out pairs disjoint from calibration; model selection disjoint from held-out; no ground-truth label, coordinate set, or seed supplied to any interpreter; identical validation/held-out class composition.

---

## Part 9 — Expected failure modes and decision rules

| Condition | N1-D outcome |
|---|---|
| `n_valid < N_min` (matching fails) | **INCONCLUSIVE** (never a negative finding) |
| D1 fails | No demonstrated historical distinguishability |
| D1 passes, D2 fails | History-linked differences exist, but **no incremental information** beyond `P` |
| D2 passes, D3 fails | Historical information retained/recoverable, but **predictive utility not shown** |
| D2 & D3 pass | Historical information is **recoverable and functionally useful** |
| `P`-only already separates (both-good) | `X` **redundant** for this task (valid negative) |

**Rule.** A **FAIL** is admissible only with a valid experiment (sufficient power **and** successful matching). Insufficient pairs, failed calibration, or invalid held-out evaluation ⇒ **INCONCLUSIVE**.

---

## Part 10 — Compatibility with the existing N1 v1.2 protocol

- **Additive only.** The redesign is a **new sub-spec / dated amendment**. The frozen v1.2 spec, the N1 execution report, and all archives remain **immutable**; H01–H04 results are preserved as a historical record.
- **Reuses frozen machinery:** permitted interpreter family (§6.1), condition/pair-level inference (§4.3), leakage controls (§6.2), amplitude-band conventions (N1-C), and the frozen substrate (unmodified).
- **Does not disturb** N1-A/B/C verdicts.
- **Still inside the measurement boundary:** no receiver, no learning, no MARL (Part 12 of the spec); a positive D-verdict is information about the substrate, not authorization for downstream phases.

---

## Part 11 — Exact changes required to the N1-D specification

| # | Change |
|---|---|
| 1 | Replace §4.4's H01–H04 fixed-endpoint pairs with the **common-convergence-tail matched-trajectory** design (Part 3). |
| 2 | Extend matching fields from `{A,M,D,B,S}` to `{A,M,D,B,S,transport}`; specify mask, normalization, per-field and joint tolerances (Part 4). |
| 3 | Change normalization from **per-pair-relative** to **fixed pilot-derived scale `s_f`**. |
| 4 | Add explicit **`N_min`**, **blind (`P`-only) matching**, **failed-pair reporting**, and the no-loosening/no-replacement rules. |
| 5 | Replace the single §5-N1-D verdict with **three independent verdicts D1/D2/D3** (Parts 6 & 9). |
| 6 | **Demote** timing-class recovery to a secondary objective; fix its validation/held-out class-composition defect before any reuse. |
| 7 | Add the **power/precision** requirement and the **no-narrow-CI-from-few-pairs** rule (Part 7). |
| 8 | Add the **standardized-probe** utility test (D3). |
| 9 | Add the **`extentE`-vs-EWMA** retention analysis (Part 1.4, Part 8). |

---

## Part 12 — Unresolved design decisions requiring human approval

**A. Justified by existing evidence (recommended, still seek sign-off):**
1. Matching must be blind to `X` and must not be loosened post-hoc (fixes the old `n_valid = 0` defect).
2. Matching fields should include `transport` (it was the only non-accumulator field carrying N1-B signal).
3. Timing-class recovery should be demoted (calibration/partition defect; §1.3).
4. The N1-C narrow-CI resampling must not be repeated (Part 7).

**B. Proposed design choices requiring explicit approval:**
5. `n_history_classes` and the exact contrast families/instantiations (Part 5).
6. The **common-tail length `L`** and its input — the crux trade-off; must be frozen pre-pilot.
7. The per-field tolerances `τ_f`, joint `τ_joint`, and the reference scale source `s_f`.
8. `N_min` from the power analysis (and the target half-width `h*`).
9. The D3 **probe** definition (site, magnitude, duration) and prediction horizon.
10. The primary D2 metric (accuracy gain vs AUC vs a rank statistic) and the multiplicity policy.
11. Whether any timing-class reuse remains as a **secondary** objective, and its corrected partition.

**Status.** No item above has been executed or implemented. Any implementation, new runs, file creation beyond this report, or move toward N2/N3/receiver/MARL requires separate, explicit authorization.

---

*End of redesign proposal. No code, artifact, or Git state was modified in producing this document.*

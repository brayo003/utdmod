# PHASE N1-D — Redesign Proposal (v2)
## Historical Information Retention and Predictive Utility

> ## STATUS: **REVISED PROPOSAL — NOT APPROVED — NOT EXECUTED**
> This document is a **complete** corrected protocol. It supersedes `PHASE_N1D_REDESIGN_REPORT.md` (v1) as the
> candidate for approval. V1 remains on disk as an **intact historical record** of the original proposal and its
> review state; v1 is **not** an active protocol. Nothing in this document has been executed: no experiment was
> run, no source code was changed, no artifact was written or overwritten, and no Git state was altered.
> Approval must be granted explicitly, in two stages (Part 13).

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Document type:** PROPOSAL — READ-ONLY REDESIGN. Designs an experiment; executes nothing.
**Governing predecessors:** `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2) and its report `PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md`.
**Predecessor proposal:** `PHASE_N1D_REDESIGN_REPORT.md` (v1).
**Task source:** `/home/lenovo/Git/new_world/check.txt` (redesign N1-D; return a report; do not execute).
**Evidence classes:** `ARTIFACT` (read from existing files) · `DERIVED` (follows from the frozen equations) · `PROPOSAL` (design choice needing approval) · `UNKNOWN` (not determinable from existing evidence).

---

## Revision history

| Version | Date | Status | Summary |
|---|---|---|---|
| v1 | (current) | proposal, reviewed | Initial additive redesign: common convergence tail, blind matching, D1/D2/D3 split, preserved N1 evidence. |
| **v2** | this document | **revised, not approved** | Corrects five methodological issues and three under-specified details raised in review (Issues 1–5, Details A–C). Full protocol restated; v1 preserved. |

**Review response (what v2 changes):** (1) the `extentE` "arbitrary-length history" claim is corrected to *cumulative retention **with saturation***, and the EWMA "3τ horizon" is corrected to *exponentially decaying sensitivity with no strict cutoff*; (2) the convergence-tail selection is now an explicit **P-only** procedure that **never inspects `X`**, admits a four-way outcome table, and concedes that **no suitable `L` may exist**; (3) the matching metric is fully operationalized (mask, per-field normalization, cellwise + distributional + aggregate + peak distances, joint rule, anti-concealment); (4) **D1 is demoted to descriptive decoding** and **D2 alone carries the conditional claim**, evaluated on identical held-out pairs with identical model-selection; (5) the power analysis is made **operational** (Δ_min, σ_pair, α, 1−β, multiplicity, matching yield `q`, `N_min`, generation budget). Details A/B/C add pair-level data representation, D3 probe controls, and analytical family justification.

---

## Change log (correction → original part → review finding)

| # | Correction made in v2 | v1 location | Review finding |
|---|---|---|---|
| C1 | `extentE` described as *cumulative, monotonic retention with saturation* (a potentially-persistent indicator, **not** unlimited/arbitrary-length); EWMA described as *exponentially decaying sensitivity, no strict finite horizon* | Part 1.4 (§1.4) | Issue 1 |
| C2 | Tail selection formalized as **P-only** (never inspects `X`); four-way tail-outcome table added; explicit admission that **no admissible `L` may exist**; accumulator-heterogeneity of the tail stated | Part 3 / Part 5 | Issue 2 |
| C3 | Matching metric fully specified (exact mask, per-field normalization, cellwise, distributional, spatial-aggregate, peak-location, joint acceptance, no-concealment rule) | Part 4 | Issue 3 |
| C4 | **D1** redefined as *descriptive accumulator decoding* (`X`-only vs chance); **D2** redefined as the sole conditional-information claim (`P∪X` vs `P` on identical held-out pairs, identical model-selection, grouped partitions) | Part 6 / Part 9 | Issue 4 |
| C5 | Operational power analysis: Δ_min, σ_pair, α, power, Holm multiplicity, matching yield `q`, `N_min`, generation budget `N_gen` | Part 7 | Issue 5 |
| C6 | Pair-level data representation, labels, pair identity, grouped partitions, pair-level evaluation rule | (new) Part 7 | Detail A |
| C7 | D3 probe control design (identical probe conditions/location/magnitude/duration, both members, horizon, target type, unseen pairs; "improves prediction" not "differs") | Part 6-D3 | Detail B |
| C8 | Analytical plausibility justification and feasibility gate for the history families F1–F4 | Part 5 | Detail C |
| C9 | Two-stage approval process (Stage 1 correction / Stage 2 approval) | Part 12 | Review §4 |
| C10 | Versioned delivery (v2 as corrected candidate; v1 historical) | front matter | delivery decision |

---

## Operating constraints honoured (per check.txt)

Read-only. **No** substrate equation, coefficient, threshold, update-ordering or production change; **no** change to the formal meaning of any variable; **no** assumption of semantics for `A, M, D, B, S` beyond their formal definitions; **no** modification or overwrite of any existing N1 artifact; **no** new substrate experiments; **no** parameter sweeps; **no** N2/N3/receiver/PPO/MARL; **no** Git state change. Python↔Java parity is **not** live-Minecraft validation. This document **stops at delivery**.

---

## Part 0 — Scope, evidence/claim separation, and the single question to be tested

**Inspected (all read-only, `ARTIFACT`):** `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2: §4.3, §4.4, §5-N1-D, §6.1, §6.2, Part 8) · `PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md` · `PHASE_N1D_REDESIGN_REPORT.md` (v1) · `scripts/run_n1_observer.py` (grid `W,H = 16,16`; `DW=25`; 16 windows) · `scripts/run_n1_estimator.py` (`boot_ci`, `select_and_score`, `split_*`, `track_C`) · `scripts/n1_conditions.json` · corrected `scripts/n1_observer.npz` + `n1_observer.log` · frozen substrate `scripts/java_faithful_substrate.py` (accumulator path, `State.apply_unified_field_step`, lines 505–590).

| Item | Directly established (`ARTIFACT`) | Suggested (`DERIVED`) | Unknown (`UNKNOWN`) |
|---|---|---|---|
| Old N1-D verdict | `INCONCLUSIVE`; `n_valid = 0` | — | — |
| H01–H04 matching | all 4 pairs fail `tol_field = 0.10`; activation δ `0.842–0.973`, fieldDepth δ `0.182–0.407`, memory δ `0.034–0.221`, baseline δ `0.015–0.231`, S δ `0.0` | the dominant failure is **activation**, because the contrasts end their members at different times | whether *any* admissible contrast can converge in `P` |
| Timing classifier | `val 0.857 → held-out 0.0`; held-out classes `{τ_Q, τ_G}` (τ_C absent) | calibration/partition-construction defect + distribution shift | whether it is a genuine scientific failure |
| Accumulator witnesses | same-`P` / different-accumulator pairs exist (0.503 at w8, 0.693 at w16) | the accumulators are not a function of present `M` | whether the difference is *recoverable history* |
| Accumulator dynamics | `extentE` monotone saturating; `burstEwma`/`activationExposure`/`flowExposure` are EWMA (τ = 5/30/20 s); `memoryTimerSeconds`/`stabilityTimerSeconds` reset on violation | the accumulators are dynamically **heterogeneous**, so a given tail produces a *pattern* of survival, not a scalar | which accumulators survive at any specific tail length |

**The single question this protocol may test.** At endpoints **matched in the present non-accumulator state `P`**, does the accumulator vector `X` (a) *decode* controlled histories (D1, descriptive), (b) *add information beyond `P`* (D2, the primary conditional claim), and (c) *improve prediction of a subsequent standardized probe* (D3, functional utility)?

---

## Part 1 — Existing N1-D failure analysis

**1.1 The matching gate was never satisfiable by the chosen contrasts.** The §4.4 endpoint is `T = 400`; similarity is `δ_f = max_c|f_a−f_b| / max(max_c f_a, max_c f_b) ≤ 0.10` for every `f ∈ {A,M,D,B,S}` ([spec §4.4.2](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md#L253-L258)). Realised `δ_activation` was **0.84–0.97** on all four pairs. This is structural: activation is fast/transient and every contrast deliberately ends its members at *different* moments (recency `[0,300)` vs `[100,400)`; interruption `[0,300)` vs `[0,150)∪[250,400)`; order swap; concurrent-vs-sequential). At `T = 400` the late/still-active member carries a large `A` while the settled member does not, so the present state **cannot** be close. **The H-set asked the present state to converge while the histories dictated that it not.**

**1.2 Zero valid pairs ⇒ no test.** With `n_valid = 0`, the four required §4.4.3 comparisons were never run. Per the registered rule (`≥ 3` valid pairs), the outcome is **INCONCLUSIVE** — and, as the spec insists, this is **not** evidence that the accumulators lack historical information.

**1.3 The timing-class test had a calibration/partition defect.** `val 0.857 → held-out 0.0` (`knn3`, selected on the calibration slice). Visible problems (`ARTIFACT`):
- **Class-composition mismatch.** `split_timing` holds out `{C22–C25} ∪ {T01–T12}` ⇒ held-out per-class counts **`{τ_C: 0, τ_Q: 8, τ_G: 8}`**. The validation slice is carved from the *calibration* set (all three classes); the held-out set has only two. A model leaning to `τ_C` scores exactly `0.0` — the observed value. This is a **prior-shift / partition-construction artifact**, aggravated by `knn3` on 6 unscaled raw accumulator features and by violating the "≥ 8 held-out per class" rule for `τ_C` without forcing INCONCLUSIVE.
- **Conclusion.** The 0.0 is **not** a clean scientific negative. Timing-class recovery is **demoted to a secondary objective** and must **not** define historical information. The original result stays recorded unchanged.

**1.4 The accumulator-heterogeneity insight (corrected).** The six accumulators are dynamically heterogeneous (`ARTIFACT`, [substrate lines 528–570](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L528-L570)). The three retention classes are:

| Class | Accumulators | Retention character |
|---|---|---|
| **EWMA (exponentially decaying sensitivity)** | `burstEwma` (impulse), `activationExposure` (`prevA`, τ=30 s), `flowExposure` (throughput, τ=20 s) | The influence of an earlier event **decays exponentially**; there is **no strict finite memory horizon**. `≈3τ` is a practical effective horizon for *reporting*, not a cutoff after which information "disappears". |
| **Reset-on-violation timers** | `memoryTimerSeconds`, `stabilityTimerSeconds` (`≡0` in this regime) | Retain the **length of the current uninterrupted interval**; any violation resets to 0 ⇒ they retain information about *contiguity*, not cumulative history. |
| **Cumulative monotone (with saturation)** | `extentE`: `extentE ← 1−(1−extentE)·e^{−Δ/k}`, non-decreasing, never reset | **Bounded and monotone.** It accumulates prior activity, but **as it approaches its upper bound, differences between distinct histories shrink**. Distinct histories can therefore yield **nearly identical** values. |

⇒ The correct statement is: **`extentE` is a *potentially persistent cumulative-history indicator*, not an unlimited or arbitrary-length historical record; the EWMA accumulators have exponentially decaying historical sensitivity (no strict horizon); the timers encode recent contiguity.** Any matched-endpoint design must confront this heterogeneity and must **not** tune the tail to manufacture a survivor.

---

## Part 2 — Formal operational definition of historical information

*(Definitions only; no semantics assumed for `A, M, D, B, S`.)*

- **Trajectory** — one deterministic run of the frozen substrate under a documented input schedule over `[0, T]`.
- **History `H`** — the **controlled input schedule** (source set, active step-sets, cumulative `impulse_magnitude × steps`), applied before the endpoint. It is the ground-truth label to be recovered.
- **Endpoint `w\*** — the pre-registered final observation window (default `T = 400`).
- **Present non-accumulator state `P`** — the six non-accumulator fields `{activation, memory, fieldDepth, baseline, structuralResistance, transport}` at `w*`, on the pre-declared interior mask (Part 4).
- **Accumulator state `X`** — the six accumulators `{memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE}` at `w*`.
- **Matched trajectory pair** — two trajectories with **different** `H` whose `P` satisfy the full matching metric (Part 4). Matching uses **`P` only** — never `X`.
- **Historical information (operational)** — information about `H` carried by `X` **conditional on `P`**. The estimand is the conditional mutual information `I(H ; X | P)`; **in practice it is estimated by the held-out incremental predictive improvement** of a history-classifier using `P ∪ X` over one using `P` alone, **on matched pairs**. *Exact mutual information is not claimed to be measured.*

**Boundary.** This defines a **question**, not the meaning of the accumulator variables. Their equations and definitions are frozen and are **not** redefined here.

---

## Part 3 — Matched-trajectory architecture and the tail-selection procedure

**Core construction.** Each history contrast is built in **two segments**:
1. a **divergent segment** `[0, T−L)` in which the two members differ in a pre-registered way (recency / interruption / order / concurrency), sharing the **same source set, per-source effort `E_s`, and total input**;
2. a **common convergence tail** `[T−L, T)` applied **byte-identically** to both members, driving the fast present fields `{A, D, B, S, transport}` toward a common trajectory while the slower `{M}` and the accumulators may retain the earlier difference.

**The central trade-off (stated, not hidden).** `L` controls whether the design is *testable*: `L` too short ⇒ `P` does not converge (the old failure); `L` too long ⇒ the EWMA accumulators (τ = 20–30 s; one window = 25 steps = 6.25 s) have decayed (and `extentE` may have saturated, contracting its historical contrasts). Because the accumulators are **heterogeneous** (Part 1.4), a single `L` yields a **pattern** of survival across the six accumulators, not a scalar — some may decay, some reset, one may continue accumulating.

### 3.1 Tail selection is a P-only pilot procedure (never inspects X)

> **Rule (non-negotiable).** The tail length `L` is chosen using **`P`-convergence only**. The pilot matcher **cannot read `X`** (enforced by an interface boundary *and* a unit test asserting the matcher receives no `X` array). `L` is frozen **before** any accumulator is inspected.

Procedure (**PROPOSAL**):
1. Fix a pre-registered grid of candidate tails `L ∈ {L_1 < L_2 < …}` (e.g., integer multiples of `DW = 25` steps).
2. Generate a **pilot** candidate-pair set from the intended contrast families (Part 5).
3. For each `L`, compute the **P-convergence yield** = fraction of generated pairs that pass the full matching metric (Part 4), using `P` only.
4. Set `L\* =` the **smallest** grid value whose P-convergence yield `≥ q_target` (a pre-registered threshold). *Smallest* is chosen deliberately: the shortest tail that achieves convergence best preserves accumulator differences.
5. **Freeze `L\*`.** Only then does the confirmatory stage measure whether `X` retains distinguishable (D1) and incremental (D2) information.

### 3.2 The four-way tail outcome (what a single frozen L can yield)

| # | Endpoint matching (P-only) | Accumulator distinguishability (X-only) | Interpretation |
|---|---|---|---|
| 1 | valid | **absent** | Matching succeeds but accumulators carry no recoverable history at this `L` ⇒ a **valid negative** at `L*` (report as such; not an error). |
| 2 | **invalid** | present | No admissible matched pairs ⇒ **INCONCLUSIVE** (matching failure is never a negative). |
| 3 | valid | present | **The only outcome that permits the intended historical-information test** ⇒ proceed to D1/D2/D3. |
| 4 | invalid | absent | Nothing to test ⇒ **INCONCLUSIVE**. |

### 3.3 Explicit concession: no suitable `L` may exist

> If, for **every** grid `L`, outcomes 3 is not achieved (i.e., P-convergence and `X`-retention cannot co-occur under the frozen equations), then the redesign reports **"no admissible common-tail design exists under the frozen substrate"** as a **scientifically meaningful limitation** — its own result. **The substrate equations are never modified to force convergence.**

**Experimental unit.** The **matched pair** (equivalently, the trajectory pair). Cells are **never** independent samples (pseudoreplication forbidden). Inference is at pair/trajectory level (Part 7).

**Per-pair loop.** Generate `H1, H2` → integrate to `T` → compare `P` (blind to `X`) → accept iff **all** matching criteria pass → only then inspect `X`.

---

## Part 4 — Complete endpoint-matching metric (frozen before any run)

Let `M_int` = the **interior mask** = all cells with Chebyshev distance `≥ 1` from the grid boundary. For the frozen observer grid `16×16`, `|M_int| = 14×14 = 196` cells. The boundary ring is excluded and reported. Design matrix of the metric:

| Element | Definition (**PROPOSAL** — requires approval) |
|---|---|
| **Interior mask** | `M_int = {(x,y) : 1 ≤ x ≤ 14, 1 ≤ y ≤ 14}` (14×14); boundary ring excluded; `|M_int|` reported. |
| **Fields matched** | `P = {A, M, D, B, S, transport}` (the old spec used 5; `transport` added). |
| **Per-field normalization** | Fixed reference scale `s_f > 0`, **pilot-derived and frozen before confirmatory runs**, **independent of the tested pair and of confirmatory observations**. Pilot rule: `s_f = max(ε_floor, median over pilot pairs of max_{c∈M_int}|f_a(c) − f_b(c)|)`. `ε_floor` documented; **`s_f = 0` is forbidden.** Never loosened post-hoc. |
| **Cellwise distance** | `d_f^cell = ( max_{c∈M_int} |f_a(c) − f_b(c)| ) / s_f` (normalized Chebyshev); also record the argmax cell. |
| **Distributional distance** | Over the multisets `{f_a(c)}`, `{f_b(c)}`, `c ∈ M_int`: `d_f^dist = max( KS(f_a,f_b), max_{q∈Q} |Q_a(q) − Q_b(q)| / s_f )`, with `Q = {0.05, 0.25, 0.50, 0.75, 0.95}` pre-registered; `KS` = two-sample Kolmogorov–Smirnov statistic (scale-free). |
| **Spatial-aggregate distance** | Area mean: `d_f^agg = |μ_a − μ_b| / s_f`; plus spatial-correlation requirement `ρ_f = corr_{c∈M_int}(f_a, f_b) ≥ r_min`. |
| **Peak-location distance** | `p_a = argmax_{c∈M_int} f_a(c)`, `p_b` likewise; `d_f^peak =` Chebyshev cell distance `|p_a − p_b|`. For multi-peak fields, a pre-registered top-`K` (`K=3`) peak set is matched and the max matched displacement used. |
| **Per-field tolerances** | `τ_f^cell, τ_f^dist, τ_f^agg` pre-registered per field (activation expected to bind); `τ_peak` (cells); `r_min`. |
| **Joint (aggregate) distance** | `D_joint = ‖(μ_a − μ_b)/s‖₂` over the six per-field area means; tolerance `τ_joint`. |
| **Accept rule (no-concealment)** | pair valid ⇔ **for every `f ∈ P`**: `d_f^cell ≤ τ_f^cell` **and** `d_f^dist ≤ τ_f^dist` **and** `d_f^agg ≤ τ_f^agg` **and** `d_f^peak ≤ τ_peak` **and** `ρ_f ≥ r_min`; **and** `D_joint ≤ τ_joint`. **A failure of any per-field inequality makes the pair INVALID irrespective of `D_joint`/`ρ`. Passing the joint/aggregate scores can only make matching stricter — it can never rescue a per-field failure.** (This is the anti-concealment rule.) |
| **Spatial alignment** | Fixed coordinates; no shift/rotation. |
| **Order of operations** | Matching is computed on a **`P`-only view**; the matcher code cannot read `X` (interface boundary + unit test). |
| **Post-hoc change** | **None.** `τ_*`, `s_f`, `mask`, `r_min`, `K`, `Q` are frozen; never loosened after seeing `X` or confirmatory results. |

**No-widening / no-replacement rule.** A failed pair is reported (with its full mismatch vector) and **not** replaced based on whether `X` separates the histories. This is the specific flaw that made the old outcome uninterpretable.

---

## Part 5 — History-generation families, with analytical justification

**Design goal.** Produce contrasts that are documented, balanced, equal-total-input, and *expected* — but not *assumed* — to converge in `P` under the common tail. **Candidate families (each instantiated with a common tail):**

| Family | Divergent segment (both members: same source set, same `E_s`, same total input) | Analytical plausibility under the frozen equations |
|---|---|---|
| **F1 recency** | early vs late intake at the **same** source(s), then common tail | **Highest.** Same source set ⇒ the spatial *pattern* is shared; only timing differs, and the fast fields relax on their fast time constants ⇒ a common tail plausibly erases `P`-differences. |
| **F2 interruption** | continuous vs split occupancy of the **same** source(s), then common tail | **Moderate.** Same source set, but `burstEwma` and the timers see different *impulse/contiguity* histories; a long tail drives the EWMA toward the common tail input and resets timers, so retention (if any) concentrates in `extentE`. Feasibility must be checked, not assumed. |
| **F3 source-order** | **identical input multiset**, differing only in *which site* received each slot, then common tail | **Low.** The **set of occupied sites differs**, so `M`/`D` are deposited at *different locations*; a common tail erases *timing*, not a *spatial redistribution* of deposited structure. Valid `P`-convergence is unlikely within a reasonable `L`. |
| **F4 concurrency** | simultaneous vs sequential activation of the **same** sites, then common tail | **Questionable.** Same final site set, but temporal overlap changes `transport`/`fieldDepth` spatial patterns during the divergent segment; convergence depends on whether a tail can re-equilibrate those patterns. Feasibility must be checked, not assumed. |

**Required analytical step before confirming any family (Detail C).** Using analytical reasoning over the frozen equations and existing evidence (`ARTIFACT`), state for each family whether its **divergent segment can plausibly be erased in `P`** by a common tail, *a priori*. The pilot (Part 3.1) then provides the empirical P-convergence yield. A family that fails the analytical test or the pilot is **omitted with reason**, never rescued by schedule tuning.

**Requirements.**
1. Common tail of length `L\*` (Part 3), P-only-selected, pre-registered.
2. Non-adaptive selection: histories fixed before `X` is inspected; no contrast dropped/added based on `X`.
3. Pilot/confirmatory separation: a **pilot** fixes `s_f`, `τ_*`, `L\*`, `q`, `σ_pair` and powers `N_min`; the **confirmatory** set is disjoint and never used for tuning.
4. Multiplicity: several matched pairs per family for pair-level inference.
5. Immutable history: the original H01–H04 runs and results remain a frozen historical record.

**Explicit statement.** If the frozen equations make `P`-convergence difficult for a family, that family is reported **inconclusive/omitted with reason**, not rescued.

---

## Part 6 — D1, D2, D3 estimands and evaluation methods

All three use the §6.1 permitted interpreter family (closed-form; linear LS incl. dual/Gram when `p>n`; logistic (binary); nearest-centroid; kNN `k=3`), **one model selected per objective** on a validation slice **disjoint** from held-out, **no feature engineering**, unit = **matched pair** (Part 7). All three use the **same** pair representation and the **same** grouped partitions.

**Terminology (the explicit separation required by review Issue 4):**

| Test | What it establishes | Epistemic role |
|---|---|---|
| **D1** | Can the history classes be distinguished **from the accumulator observations (`X`-only)?** | **Descriptive** — evidence of accumulator-based *decoding*. |
| **D2** | Do accumulators add historical information **beyond the present-state fields (`P∪X` vs `P`)?** | **Primary** — the conditional-information claim. |
| **D3** | Does that additional information **improve prediction of subsequent behaviour (probe)?** | **Functional utility**. |

### N1-D1 — Accumulator-based decoding (descriptive)
- **Estimand:** held-out history-classification accuracy of `H` from **`X`-only**, versus chance `= 1/n_history_classes`.
- **Partition:** machine-checked **identical class composition** in validation and held-out (fixes §1.3); grouped by pair (Part 7).
- **Verdict:** PASS ⇔ `X`-only accuracy's pair-level 95% CI lower bound exceeds chance **and** survives the value/label shuffle. FAIL ⇔ at chance. INCONCLUSIVE ⇔ `n_valid < N_min`.
- **Explicitly not a conditional claim.** D1 passing does **not** mean `X` carries information beyond `P`; that is D2.

### N1-D2 — Incremental historical information *(carries the primary claim)*
- **Estimand:** paired per-pair improvement `Δ = acc(P ∪ X) − acc(P)` on **the same held-out matched pairs**, with **identical model-selection rules** and **grouped (by-pair) partitions** for both boundaries — a surrogate for `I(H; X | P)`.
- **Why the separation matters:** if `P` alone already predicts the classes, `P∪X` may still exceed chance while `X` contributes nothing. D2 is defined as the **paired increment**, so a `P`-only signal cancels.
- **Primary statistic:** paired pair-level `Δ` with a pair-level 95% CI and a permutation/randomization test (labels exchangeable across pairs).
- **Must vanish** under **accumulator ablation** (drop `X`) and **accumulator-shuffle** (permute `X` across pairs).
- **Verdict:** PASS ⇔ `Δ` CI excludes zero **and** collapses under ablation/shuffle. FAIL ⇔ CI includes zero **given adequate power and valid matching**. INCONCLUSIVE ⇔ `n_valid < N_min`.

### N1-D3 — Functional predictive utility
- **Probe:** an identical **standardized probe** applied independently to both members **after** matching, under the control design of Part 8.
- **Estimands:** held-out prediction error (or `R²`) of the **probe response** using `P` alone vs `P ∪ X`; paired per-pair difference.
- **Verdict:** PASS ⇔ `P ∪ X` improves held-out prediction with a pair-level CI excluding zero, on pairs **not used** for model fitting. FAIL ⇔ no improvement at adequate power. INCONCLUSIVE ⇔ `n_valid < N_min`.

**Separation rule.** D1 does **not** imply D2; D2 does **not** imply D3. Each is reported independently (Part 11).

---

## Part 7 — Pair-level data representation and inference (Detail A)

**Representation (fixed, identical across D1/D2/D3; no feature engineering).**
- Each **trajectory** → a vector of its fields' values over `M_int`, flattened, in a **frozen field order**.
  - `P`-vector = concatenation of the six non-accumulator fields' interior cells (`6 × 196`).
  - `X`-vector = concatenation of the six accumulator fields' interior cells (`6 × 196`).
  - `P∪X` = concatenation of both.
- No derived features, no scaling beyond the model-internal standardization already used by §6.1 models. High dimension is handled by the permitted dual/Gram LS form (`p > n`).

**History labels.** Each trajectory carries the **history class label** = its pre-registered contrast identity (e.g., family + instantiation + member role). Classes are balanced by construction.

**Pair identity.** Every matched pair has a **pair id**; its two members share the id with member index `{a, b}`. Pair id is preserved through all processing.

**Grouped partitions (anti-leakage).** All splits are **by pair**: both trajectories of a pair always fall on the **same** side. Training/validation/held-out sets contain **whole pairs**; a pair's two members never appear on opposite sides. Model selection uses a validation slice of **whole held-out-disjoint pairs**.

**Pair-level evaluation rule (one scalar per pair per metric).**
- **D1:** each trajectory yields a per-trajectory correctness `∈ {0,1}` (predicted class == true class); the **pair-level value** = the mean of its two members' correctess `∈ {0, 0.5, 1}`.
- **D2:** **pair-level `Δ`** = (mean of the pair's two member accuracies under `P∪X`) − (mean under `P`) `∈ [−1, 1]`.
- **D3:** the pair**-level** contribution is the improved **prediction score** of the pair's probe response under `P∪X` minus under `P`.
- Inference resamples **pairs**, never trajectories or cells (Part 9).

---

## Part 8 — D3 probe control design (Detail B)

**Requirement.** D3 must test whether `X` **improves prediction**, not merely whether the two trajectories *respond differently*. The probe is therefore a **controlled, identical** perturbation whose response is used as a prediction target.

| Element | Definition (**PROPOSAL**) |
|---|---|
| **Initial conditions** | Both members are at the **matched endpoint** (Part 4). The probe is applied after matching, from that endpoint. |
| **Probe location** | A **pre-registered site set** — the **same** sites for both members (e.g., the shared source centroid(s) of the contrast). Never chosen per-member. |
| **Probe magnitude** | A fixed impulse magnitude (documented; may equal `impulse_magnitude = 0.037` or another frozen value). |
| **Probe duration** | A fixed number of steps `n_probe` (pre-registered). |
| **Application** | Applied **independently** to each member (each continues its own deterministic integration), with **byte-identical** probe inputs across the two members (machine-checked). |
| **Observation horizon** | A pre-registered horizon `h` steps after probe onset. |
| **Prediction target** | A pre-registered **field response**: the state change `Δ` over `[t_probe, t_probe+h]` for a pre-registered field set (e.g., `ΔA`, `ΔM`), summarized by the **same frozen spatial aggregation** used for representation (Part 7) — i.e., a **spatial-field** target reduced to a fixed summary; a purely local or purely aggregate target is a permitted alternative, frozen in advance. |
| **Evaluation split** | The probe response is predicted on **previously unseen matched pairs** (never fitted). |
| **Control probe (determinism)** | A **probe-only** control (no history divergence) establishes that the probe is deterministic and that identical inputs give identical responses; any residual member difference at matched `P` is attributable to `X`, not to probe variability. |
| **Claim tested** | `P∪X` **improves prediction of the probe response** over `P` alone; "the two trajectories differ" is **not** sufficient. |

---

## Part 9 — Statistical design, power, and matching-yield budget

**Unit:** matched pair / trajectory. Bootstrap and permutation resample **pairs**, never cells.

**9.1 Fix for the N1-C narrow-CI problem.** The previous N1-C `boot_ci` ([estimator lines 135–144](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1_estimator.py#L135-L144)) resampled **14 near-identical per-condition δ values**, giving an artificially narrow CI (`[0.2415, 0.2428]`), because the conditions are **deterministic, structurally-related configurations, not i.i.d. draws** (spec §4.3 Scrutiny 1). The redesign must not repeat this: (a) pre-register `N_min` from the power analysis below; (b) report CI width **as a function of pair count**; (c) **forbid quoting a narrow CI computed from `< N_min` pairs**; (d) prefer a **paired permutation test** over a percentile bootstrap when `n` is small and values are near-degenerate.

**9.2 Operational power quantities (all fixed in the pilot, before confirmatory runs).**

| Symbol | Meaning | How obtained |
|---|---|---|
| `Δ_min` | **Minimum scientifically meaningful improvement** (on the D2/D3 effect scale) | Pre-registered by the analyst (a scientific judgement, stated in advance). |
| `σ_pair` | **Expected between-pair standard deviation** of the paired effect | Estimated from the **pilot** effect distribution (using `X`, but **only** after `L\*` is frozen; the pilot is disjoint from confirmatory). |
| `α` | Significance level | Pre-registered (e.g., 0.05). |
| `1 − β` | Desired statistical power | Pre-registered (e.g., 0.80). |
| `m` | Number of confirmatory hypotheses (D1, D2, D3) | Pre-registered; **Holm** family-wise correction ⇒ per-hypothesis `α′`. |
| `q` | **Expected matching yield** = fraction of generated pairs passing the P-only matcher | Estimated in the pilot using **`P` only** (never `X`). |
| `N_min` | **Independent pairs required after matching** | From the power formula below. |
| `N_gen` | **Generation budget** (pairs to generate) | `N_gen = ceil(N_min / q)`. |

**9.3 Planning formula (paired design).** For a paired effect detected at per-hypothesis level `α′` with power `1−β`:
`N_min ≈ ceil( (z_{1−α′/2} + z_{1−β})² · σ_pair² / Δ_min² )`.
This (normal-approximation) value is a **planning estimate**; the pilot must **confirm `N_min` by simulation** of the actual nonparametric (permutation) procedure, because the estimator is nonparametric.

**9.4 Generation-budget rule.** The decisive operational consequence of `q`:
> If `N_min` valid pairs are required and only a fraction `q` of generated pairs pass matching, then **`N_gen = ceil(N_min / q)`**. A `q` of 20% requires a generation budget **five times** `N_min`. The pilot estimates `q` **using `P` only**, and `N_gen` is planned from it.

**9.5 Additional rules.**
- Class balance: equal classes; report per-class performance and uncertainty.
- Multiplicity: apply Holm across D1/D2/D3; report both raw and corrected.
- No-effect-without-power: a **FAIL** is admissible only with adequate power **and** valid matching (Part 11).
- Degenerate-`σ_pair` guard: if the pilot yields `σ_pair ≈ 0` (near-deterministic pairs), report this and treat the design as precision-limited (INCONCLUSIVE) rather than quoting a spuriously tight CI.

---

## Part 10 — Controls and leakage prevention

| Control | Purpose |
|---|---|
| `P`-only baseline (mandatory) | Guards against mistaking present-state correlation for history (feeds D2's paired increment). |
| Accumulator ablation (`X` removed) | D2 increment must collapse to the `P`-only level. |
| Accumulator-shuffle null | Permute `X` across pairs. |
| History-label shuffle | D1/D2 recovery must collapse to chance. |
| `extentE`-specific check | Distinguish "cumulative (saturating) retention" from "decaying EWMA retention". |
| Single-accumulator ablation | Descriptive attribution only (never a primary claim). |
| Probe-identity check (D3) | Byte-identical probe inputs to both members; probe-only determinism control. |

**Leakage rules:** matching computed on a `P`-only view; **matching never reads `X`** (interface boundary + unit test); splits grouped **by pair**; held-out pairs disjoint from calibration; model selection disjoint from held-out; no ground-truth label, coordinate set, or seed supplied to any interpreter; identical validation/held-out class composition.

---

## Part 11 — Expected failure modes and decision rules

| Condition | N1-D outcome |
|---|---|
| `n_valid < N_min` (matching fails) | **INCONCLUSIVE** (never a negative) |
| No admissible `L` (P-convergence & `X`-retention cannot co-occur; Part 3.3) | **LIMITATION recorded** — a meaningful negative *about the design space*, not about the substrate's semantics |
| D1 fails (`X`-only at chance) | No demonstrated accumulator-based decoding |
| D1 passes, D2 fails | Accumulator-linked differences exist, but **no incremental information beyond `P`** |
| D2 passes, D3 fails | Historical information retained/recoverable, but **functional utility not shown** |
| D2 & D3 pass | Historical information is **recoverable and functionally useful** |
| `P`-only already separates (both-good) | `X` **redundant** for this task (valid negative) |

**Rule.** A **FAIL** is admissible only with a valid experiment (adequate power **and** successful matching). Insufficient pairs, failed calibration, invalid held-out evaluation, or a degenerate `σ_pair` ⇒ **INCONCLUSIVE**.

---

## Part 12 — Compatibility and exact specification changes

**Compatibility.** Additive only. The frozen v1.2 spec, the N1 execution report, and all archives remain **immutable**; H01–H04 results are preserved. Reuses frozen machinery (permitted interpreter family §6.1, condition/pair-level inference §4.3, leakage controls §6.2, amplitude-band conventions, unmodified substrate). Does not disturb N1-A/B/C verdicts. Still inside the measurement boundary: no receiver, no learning, no MARL.

| # | Change required to the N1-D specification |
|---|---|
| 1 | Replace §4.4's fixed-endpoint H01–H04 pairs with the **common-convergence-tail** design (Part 3). |
| 2 | Add the **P-only tail-selection procedure** (Part 3.1), the **four-way outcome table** (3.2), and the **no-admissible-`L`** concession (3.3). |
| 3 | Replace matching with the **complete metric** of Part 4 (mask, per-field normalization, cellwise/distributional/aggregate/peak, joint rule, no-concealment). |
| 4 | Change normalization from per-pair-relative to **fixed pilot-derived `s_f`**. |
| 5 | Replace the single §5-N1-D verdict with **three independent verdicts D1/D2/D3**, with **D1 descriptive** and **D2 conditional** (Part 6). |
| 6 | Add **pair-level representation, labels, identity, grouped partitions, and the pair-level evaluation rule** (Part 7). |
| 7 | Add the **D3 probe control design** (Part 8). |
| 8 | Add the **analytical family justification + pilot feasibility gate** (Part 5). |
| 9 | Replace Part 7's precision-only power statement with the **operational power + matching-yield budget** (Part 9). |
| 10 | Demote timing-class recovery to a **secondary** objective; fix its class-composition defect before any reuse. |
| 11 | Add the **`extentE`-vs-EWMA** retention analysis and the corrected retention language (Part 1.4, Part 10). |

---

## Part 13 — Approval process (two stages)

**Stage 1 — Protocol correction (THIS document; required before approval).**
- [x] Correct the `extentE` retention claim (Part 1.4).
- [x] Formalize the matching metric (Part 4).
- [x] Establish the P-only pilot procedure for selecting `L` (Part 3.1), incl. the four-way outcome and the no-admissible-`L` concession.
- [x] Separate D1 decoding from D2 conditional information (Part 6).
- [x] Define pair-level classification and inference (Part 7).
- [x] Complete the power and matching-yield calculations (Part 9).
- [x] Strengthen the D3 probe controls (Part 8).
- [x] Justify each proposed history family (Part 5).
- [ ] **Human review of this v2 and resolution of Part 14.**

**Stage 2 — Protocol approval (NOT yet authorized).**
- [ ] Review the corrected specification.
- [ ] Freeze all experimental parameters.
- [ ] Freeze the matching and statistical procedures.
- [ ] Authorize implementation separately.
- [ ] Authorize confirmatory execution separately.

---

## Part 14 — Unresolved design decisions requiring human approval

**A. Justified by existing evidence (recommended; still seek sign-off).**
1. Matching must be blind to `X` and never loosened post-hoc (fixes the old `n_valid = 0` defect).
2. Matching fields should include `transport` (the only non-accumulator field carrying N1-B signal).
3. Timing-class recovery should be demoted (§1.3).
4. The N1-C narrow-CI resampling must not be repeated (Part 9.1).
5. `extentE` should be described as *cumulative/saturating*, and EWMA as *exponentially decaying with no strict horizon* (Part 1.4).

**B. Proposed design choices requiring explicit approval.**
6. `n_history_classes` and the exact contrast families/instantiations — **and which of F1–F4 survive the analytical + pilot feasibility gate** (Part 5). *(Recommendation: F1 primary; F2 conditional; F3/F4 only if the pilot establishes P-convergence.)*
7. The **common-tail length `L\*`**: the candidate grid, `q_target`, and the pilot-generation set (Part 3.1).
8. Per-field tolerances `τ_f^cell, τ_f^dist, τ_f^agg, τ_peak`, joint `τ_joint`, `r_min`, and the reference-scale source/floor `s_f` (Part 4).
9. `Δ_min`, `σ_pair` source, `α`, power `1−β`, `m`, multiplicity policy (Holm), and derived `N_min`, `N_gen` (Part 9).
10. The D3 **probe** definition — site set, magnitude, duration `n_probe`, horizon `h`, target field(s) and aggregation, and the unseen-pair evaluation split (Part 8).
11. The primary D2 metric (accuracy gain vs AUC vs a rank statistic) and the **pair-level evaluation rule** for D1 (Part 7).
12. Whether any timing-class reuse remains a **secondary** objective, and its corrected partition.

**Status.** No item above has been executed or implemented. Any implementation, new runs, file creation beyond this report, or move toward N2/N3/receiver/MARL requires separate, explicit authorization.

---

## Final execution boundary

This document **stops at delivery**. It executes nothing, modifies no source code, writes or overwrites no artifact other than this new v2 file, and changes no Git state. V1 (`PHASE_N1D_REDESIGN_REPORT.md`) is preserved unchanged as the historical record. Implementation and confirmatory execution each require a **separate, explicit authorization** under Stage 2.

*End of revised proposal (v2).*

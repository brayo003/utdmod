# PHASE N1-D — D2 Design and Feasibility Review
## Read-only design review for the proposed N1-D D2 experiment

> ## STATUS: **READ-ONLY DESIGN REVIEW — NOTHING EXECUTED — D2 NOT AUTHORIZED**
> This is a **new, additive artifact**. It records a **strictly read-only** design and feasibility review
> of the proposed N1-D **D2** experiment, performed under the authorization boundary of
> `/home/lenovo/Git/new_world/check.txt` ("UTD N1-D Stage-2 — D2 Design and Feasibility Review").
> It **executes nothing**, generates **no** trajectory, runs **no** matching experiment, runs **no**
> D1/D2/D3, modifies **no** script, source, equation, coefficient, threshold, update order, artifact or
> Git state, and begins **no** N2/N3, receiver, PPO or MARL work.
> It **preserves unchanged**: `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2),
> `PHASE_N1D_REDESIGN_REPORT.md` (v1), `PHASE_N1D_REDESIGN_REPORT_v2.md`,
> `PHASE_N1D_PART14_DECISION_REVIEW.md` (register), `PHASE_N1D_PART14_DECISION_SIGNOFF.md` (sign-off),
> `PHASE_N1D_PILOT_RESULTS.md` (pilot), and `PHASE_N1D_F1_REFINEMENT_RESULTS.md` (F1 refinement).
>
> **This review does not authorize D2, a Stage-2 freeze, a receiver, or any training.**

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Date:** 2026-12-09
**Artifact type:** DESIGN / FEASIBILITY REVIEW (read-only). No experiment.
**Governing task:** `/home/lenovo/Git/new_world/check.txt`, Part 2 ("Codex Task: UTD N1-D Stage-2 — D2 Design and Feasibility Review").
**Evidence classes:** `OBSERVED` (read directly from source/artifact) · `DERIVED` (computed from observed evidence, in memory) · `INTERPRETATION` (reasoned) · `PROPOSAL` (design choice requiring approval) · `OPEN` (undecided) · `LIMITATION` (design bound).

---

## 1. Executive conclusion

**Central question.** *Do the historical accumulators $X$ contain information about prior substrate history that cannot already be recovered from the matched present-state representation $P$?*

> **Refined research question (post-review):** *Can UTD preserve **distinguishable** historical information **after its present-state representation has converged**?* This is the question the next feasibility stage must resolve before any confirmatory D2 investment.

**Central hypothesis (remains OPEN).**

$$ H:\; I\!\left(X;\ \text{history}\ \middle|\ P\right) > 0 $$

In plain terms: *does the accumulator state retain information about history that cannot be inferred from the present-state representation?* This review has established **neither** that $H$ is true **nor** that it is false.

> **Hypothesis vs. endpoint — a distinction that must remain explicit in the eventual results report.** The formal hypothesis $I(X;\text{history}\mid P)>0$ is an **information-theoretic** claim. The approved primary endpoint $\Delta_{\mathrm{D2}}=\operatorname{Accuracy}(P\cup X)-\operatorname{Accuracy}(P)$ measures improvement under a **specific permitted interpreter family and evaluation design**. They are **related but not identical**:
> - a **positive** $\Delta_{\mathrm{D2}}$ **supports** the hypothesis **within the tested conditions** (and only within them);
> - a **zero (or negative)** $\Delta_{\mathrm{D2}}$ does **not**, by itself, establish that the conditional mutual information is zero — the permitted classifiers may simply **fail to extract** it.
>
> The results report must state this distinction and use language calibrated to it (no "proof of absence").

**Answer of this review.** **Yes in principle, but not with the D2 design as currently specified.** The experiment is scientifically well-posed and all the required machinery exists (frozen substrate, P-only blind matcher, interpreter family, pair-level statistics). However, on the **existing evidence** the design has **three coupled obstructions** that would make a confirmatory D2 as-now-specified **unpowered and/or confounded**:

1. **Structural opposition (design constraint).** Present-state convergence and accumulator retention **do not co-occur except on a single grid point** (`L = 300`). For F1 the whole admissible region is one tail.
2. **Degeneracy (replication obstruction).** The current condition generator makes **24 spatial copies of one schedule**; the `X` differences are numerically identical across sites (`|dAE|` spread 0.2%). There are therefore **~2 independent condition-level observations**, not 42 — the design cannot supply the independent condition-level units that D2's statistic requires.
3. **Residual-present-state confound (identification obstruction).** In the only window where an accumulator survives, `activationExposure` is **strongly coupled to the residual present-state activation mismatch** (Pearson 0.997) and vanishes exactly when the present state converges (`L = 350`). This is the pattern expected of **residual present-state information**, not of historical information beyond `P`.

**Final classification (see §13):**

> ## **CONDITIONALLY FEASIBLE — ADDITIONAL DESIGN WORK REQUIRED**

D2 is **worth designing further**, but is **not ready for a specification freeze** and **must not be executed in its present form**. Before a confirmatory D2 the design requires (a) a **condition generator that produces genuinely independent history designs** (not spatial replicas), (b) an **explicit residual-present-state control** for the `activation`/`activationExposure` channel, and (c) a **separate, small feasibility stage** that demonstrates a tail length at which matching-valid pairs **and** mutually-consistent, non-degenerate `X` differences co-occur. As designed today D2 would most likely return the *inconclusive* signature of the proposed outcome table ("too few independent matched pairs"), not a scientific verdict.

This review **does not** conclude that historical information is absent, and **does not** conclude that `activationExposure` carries independent historical information. Both remain `UNRESOLVED`.

---

## 2. Sources inspected and evidence inventory

All sources were read directly (not from summaries). `OBSERVED`.

### 2.1 Documents

| # | Document | Role | Found |
|---|---|---|---|
| 1 | `PHASE_N1D_PART14_DECISION_SIGNOFF.md` | Approved settle-now rules; gate status; OPEN list | yes |
| 2 | `PHASE_N1D_REDESIGN_REPORT_v2.md` | Latest N1-D v2 design specification (proposal, not approved) | yes |
| 3 | `PHASE_N1D_REDESIGN_REPORT.md` (v1) | Original redesign (historical) | yes |
| 4 | `PHASE_N1D_PART14_DECISION_REVIEW.md` | Decision register | yes |
| 5 | `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2) | Governing frozen spec (interpreter family §6.1; statistical design §4.3; §5-N1-D scope) | yes |
| 6 | `PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md` | N1 execution report | yes (presol) |
| 7 | `PHASE_N1D_PILOT_RESULTS.md` | P-only pilot results | yes |
| 8 | `PHASE_N1D_F1_REFINEMENT_RESULTS.md` | F1 targeted refinement results | yes |

No named document was missing; none was substituted.

### 2.2 Raw artifacts

| Artifact | Used for |
|---|---|
| `scripts/n1d_pilot.json`, `n1d_pilot.log`, `n1d_pilot_pairs.npz` | pilot yields, `L*`, `s_f`, runtime |
| `scripts/n1d_f1_refinement.json`, `.log`, `_pairs.npz` | canonical pool-24 yields, `X`-retention, degeneracy, association, jackknife, runtime |
| `scripts/n1d_f1_detcheck.json`, `.log`, `_pairs.npz` | determinism subset |

Both raw artifact sets carry the substrate digest `52bacdac…a9a5`; the pilot artifacts retain their pilot-recorded digests (unmodified).

### 2.3 Implementation traced

| Source | Traced for |
|---|---|
| `scripts/java_faithful_substrate.py` (`State.apply_unified_field_step`, lines ~528–590) | accumulator equations/semantics (`X`), `P` field updates |
| `scripts/run_n1d_pilot.py` | frozen apparatus (`W,H=16,16`; `T=400`; `DW=25`; `impulse=0.037`), history generator `gen_members`, integrator, `p_only_match`, `provisional_pass`, blindness guard |
| `scripts/run_n1d_f1_refinement.py` | pool expansion, P-only matching + post-hoc `X` readout, association/jackknife, CLI `--out-prefix` |
| `scripts/run_n1_observer.py` | 16×16 grid / `DW=25` apparatus origin |
| `scripts/run_n1_estimator.py` | the N1-C `boot_ci` narrow-CI defect the v2 design corrects |

### 2.4 Environment (`OBSERVED`)

- **Host:** 4 logical CPUs, 7.8 GiB RAM; ~5.3 GiB already in use, **~1.4 GiB available** at inspection time.
- Prior runs (`n1d_pilot`, `n1d_f1_refinement`) both used **`jobs=4`**, i.e. **already all 4 cores**. The standing "use all CPU cores" instruction is therefore already satisfied by the 4-worker pattern; the practical limit is the 4-core / ~1.4 GiB-free envelope.

---

## 3. Approved design constraints (preserved)

This review **preserves** the Part-14 sign-off decisions and the v2 protocol. `OBSERVED`.

### 3.1 Representations (unchanged)

- **Present state $P$** — six non-accumulator fields, `transport` **included** (D-02):
  `activation`, `memory`, `fieldDepth`, `baseline`, `structuralResistance`, `transport`.
- **Historical state $X$** — six approved accumulators (equations frozen, **not** redefined):
  `memoryTimerSeconds`, `stabilityTimerSeconds`, `burstEwma`, `activationExposure`, `flowExposure`, `extentE`.

### 3.2 Matching blindness (non-negotiable)

- Matching uses $P$ **only**; the matcher cannot read $X$ (interface boundary + `test_matcher_blindness` unit test). Tolerances are never loosened post-hoc.

### 3.3 Primary endpoint (unchanged)

$$ \Delta_{\mathrm{D2}} = \operatorname{Accuracy}(P\cup X) - \operatorname{Accuracy}(P) $$
AUC secondary. The primary endpoint is **not** replaced.

### 3.4 Statistical framework (unchanged)

Condition-level inference; **no** cell-level pseudoreplication; grouped train/validation/held-out partitions (whole pairs); no related-pair leakage; pre-registered model selection; paired inference; `α = 0.05`; power `1−β = 0.80`; three planned comparisons (D1/D2/D3) with **Holm** multiplicity; planning relation `N_min ≈ ⌈(z_{1−α′/2}+z_{1−β})² σ_pair²/Δ_min²⌉`, `N_gen = ⌈N_min/q⌉`.

### 3.5 Interpreter family (permitted, pre-registered — N1 spec §6.1)

Closed-form statistics; **linear** LS/discriminant (no polynomial/interactions); **logistic** (binary only); **nearest-centroid**; **k-NN with k = 3**. No hidden layers, **no feature engineering**, no ground-truth-derived feature.

### 3.6 Still-OPEN numerical / judgement values (from the sign-off §3) — **not invented here**

`τ_f^cell, τ_f^dist, τ_f^agg, τ_peak, τ_joint, r_min`; reference scale `s_f` / `ε_floor`; `Δ_min`; `n_probe`/`h`; `L*`; pilot size; `q`; `σ_pair`; `N_min`; `N_gen`; whether timing-class recovery is retained; which of F2/F3/F4 survive.

---

## 4. F1-derived feasibility limitations

The F1 refinement is the load-bearing evidence. All figures below are `OBSERVED`/`DERIVED` from `n1d_f1_refinement.json` / `.log`.

### 4.1 Matching-yield table (canonical, pool-24, F1)

| `L` | body `D` | generated | valid | yield | primary reject criterion |
|---|---|---|---|---|---|
| 50 | 350 | 24 | 0 | 0.00 | cell (activation) + ρ + joint |
| 100 | 300 | 24 | 0 | 0.00 | cell (activation) + joint |
| 150 | 250 | 24 | 0 | 0.00 | cell (activation) + joint |
| 200 | 200 | 24 | 0 | 0.00 | cell (activation) + joint |
| 250 | 150 | 24 | 0 | 0.00 | (joint at bound) |
| **300** | **100** | 24 | **18** | **0.75** | cell (activation); 6 boundary-column failures |
| **350** | **50** | 24 | **24** | **1.00** | none |

`L* = 300` (smallest `L` with yield ≥ `q_target = 0.30`). The whole yield curve is governed by the **cellwise normalized Chebyshev criterion on `activation`**.

### 4.2 Accumulator retention on valid pairs

- `memoryTimerSeconds`, `stabilityTimerSeconds`, `extentE`: **exactly 0** at every `L` (shared tail = pure rest ⇒ timers reset, `extentE` saturates equally).
- `burstEwma`: `6.5e-9` at `L=300` → **below the 1e-6 magnitude floor** → not retained.
- `flowExposure`: `2.3e-7` → **below floor** → not retained.
- **`activationExposure` (`AE`)**: `5.9e-4` at `L=300` → **the only accumulator clearing the floor**; retained **18/18** at `L=300` (**rel 0.3395**) but **0/24** at `L=350` (**rel 0.1876 < 0.20**).

### 4.3 The three limitations this imposes on D2

**(i) Structural opposition.** P-convergence rises only with `L`; `X`-retention dies with `L`. They co-occur at **exactly one grid point** (`L=300`). At the very next grid point the accumulator window closes. A one-grid-point window is not a robust basis for a confirmatory test.

**(ii) Degeneracy — the decisive replication failure.** Across **all 18** valid pairs at `L=300` the differences `burstEwma`, `AE`, and `flowExposure` are **numerically identical to ~3 significant figures** (e.g. `burstEwma = 6.542e-9` for every site; `AE` between `5.910e-4` and `5.920e-4`). The `max/min` spread of `|dAE|` across the 24 sites is **0.2%**. The 24 sites are therefore **spatially-replicated copies of one schedule** — the history designs are identical; only the location changes, and the local dynamics are translation-invariant. **The F1 pool supplies ≈ 2 independent `X`-difference values (one per tail), not 42.** The "42 valid pairs" is a **sample-size inflation by spatial aliasing**.

**(iii) Residual-present-state confound.** `AE` is an EWMA of `activation` (`AE ← AE + (prevA − AE)·α`, `α = dt/30s`). It clears the relative threshold only while the present state is **least converged** (`L=300`, activation `cell_norm = 0.078`), and it **vanishes when the present state converges** (`L=350`, `cell_norm = 0.012` ⇒ `AE` rel 0.188). The observed association is **Pearson(`dP_activation`, `|dAE|`) = 0.997**, **Spearman = 0.960**. The correct reading is that the surviving `AE` difference is consistent with a **residual present-state echo**; whether any part is historical-beyond-`P` is **not established**.

> **Caveat on the association statistic (`LIMITATION`).** The 42 pairs collapse to ~2 distinct `(dP, dAE)` clusters (one per tail). The 0.997/0.960 correlations are therefore dominated by the **between-tail** structure and should not be over-read as a within-condition coupling. This does not weaken limitation (ii): the degeneracy makes an independent per-condition association **uncomputable**.

### 4.4 What F1 does **not** show

- It does **not** show historical information is absent.
- It does **not** show `AE` carries independent historical information.
- It is **not** a confirmatory result: no `N_min`, power, α, or multiplicity control; the rule and `q_target` are explicitly unfrozen.

---

## 5. F1–F4 family-by-family assessment

The families are defined in `run_n1d_pilot.gen_members` (`OBSERVED`). A family is scored on D2 feasibility; a family with **insufficient valid matched pairs is INCONCLUSIVE, never a negative**.

Recall the frozen mechanics: during the common tail `[D,T)` **both members rest** (no input). Therefore every accumulator **decays toward its relaxed value, saturates, or resets** during the tail; only the slowest survivor (`AE`, τ = 30 s) can persist.

| Family | Historical distinction (what is tested) | Accumulators that could retain it | Expected to decay/reset/saturate | Common-tail need | P-matching difficulty | Pilot evidence | Independent-condition diversity needed | Realistic matched pairs? |
|---|---|---|---|---|---|---|---|---|
| **F1 recency** | Same single source, same total input; early vs late intake | `AE` (only) | `burstEwma` (decays), timers (reset), `extentE` (saturates-equal), `flowExposure` (decays) | Must be long enough to converge `activation` (`L≥300`) | **Binding on `activation`**; boundary columns fail | Pilot 1/2; refinement **18/24 = 0.75**, but **degenerate** | **High** — vary the recency split `h`, amplitude, horizon; site copies are not independent | **No, as implemented** (≈2 independent values) |
| **F2 interruption** | Same source; continuous vs split occupancy | `burstEwma` (impulse pattern), timers (contiguity) | Both decay/reset in a pure-rest tail; `extentE` equalizes (same total) | Needs a tail; longer tail kills `burstEwma`/timers faster than P converges | Medium (binding field `memory`/`fieldDepth`, per pilot) | Pilot: valid only at `L=350`, **X-retention 0/2**; not refined at scale | **High** — vary split geometry/period | **Not demonstrated** |
| **F3 source-order** | Same input **multiset**, different **which site** gets which slot | `M`/`fieldDepth` spatial redistribution; timers via occupancy order | A tail erases timing but **not** a spatial redistribution of deposited structure | In principle needs `P` (incl. `M`) convergence after a *spatial* re-allocation | **High** — occupied-site **set differs**; `activation` ρ = 0.79/0.81 (<0.95), peak 9–13 cells | Pilot: **no valid pair at any tested `L`** | Very high (structural, not schedule) | **Not demonstrated — likely structural** |
| **F4 concurrency** | Same **final** site set; simultaneous vs sequential overlap | `transport`/`fieldDepth` overlap patterns; `AE` | Overlap pattern must re-equilibrate in the tail | Needs `P` re-equilibration of the overlap pattern | Medium; pilot ρ = 0.950/0.954 (marginal) | Pilot: valid only at `L=350`, **X-retention 0/2**; not refined at scale | **High** — vary overlap fraction/sites | **Not demonstrated** |

**Family-level D2 status on present evidence:**

- **F1 — INCONCLUSIVE (as implemented).** A real but single-tail, degenerate, residual-coupled window. The only family with a surviving `X`; the only family a first D2 could even notionally address — but not with the current generator.
- **F2 — INCONCLUSIVE / candidate valid-negative.** Its discriminative accumulators (`burstEwma`, timers) decay/reset in a rest tail; at the only valid tail (`L=350`) retention is zero. A valid negative would require a *different* design that preserves impulse/contiguity contrast while converging `P` — not yet demonstrated.
- **F3 — INCONCLUSIVE.** No admissible `L` under the tested grid; the obstruction is **spatial** (different occupied-site sets), so it is the *least* likely to be rescued by schedule tuning. **Do not drop it**; classify it inconclusive with reason.
- **F4 — INCONCLUSIVE.** No `X` retention at the only valid tail; feasibility not established.

**Recommendation.** Treat **family-specific D2 tests as primary** and **do not pool F1–F4** into one classifier initially (pooling would inflate `n` with degenerate/heterogeneous units and violate the independence assumption). F3 should be reported **inconclusive**, not as a negative, and not silently removed.

---

## 6. Matching validity assessment

**Question (check.txt §7): is the Part-14 matching specification precise enough to prevent the confounds, and are the six per-field criteria sufficient — or are joint spatial/distributional criteria needed?** `INTERPRETATION`.

### 6.1 What the current structure already does well (`OBSERVED`, v2 Part 4)

The v2 metric is already strong: interior mask; fixed per-field normalization `s_f`; **cellwise** Chebyshev; **distributional** (KS + quantiles); **aggregate** (area mean); **spatial correlation** ρ; **peak-location** (top-K); a **joint** aggregate distance; and a **no-concealment** rule ("a per-field failure makes the pair invalid; passing joint/aggregate can never rescue it"). Post-hoc loosening is forbidden. This structure, if applied, blocks the crudest concealments.

### 6.2 Confounds that remain, and whether the current metric is sufficient

| Confound (check.txt §7) | Covered? | Assessment |
|---|---|---|
| Residual **cellwise** `P` differences | Partly | Cellwise Chebyshev **bounds** residuals but **does not remove** the `activation` residual; at `L=300` the binding `activation` residual is exactly what `AE` echoes |
| Differences **hidden by aggregate** metrics | Yes (no-concealment) | Per-field fails override joint/aggregate |
| Spatial alignment / source position | Partly | Fixed alignment; but **translation-invariance** means site choice does not create independent conditions while inflating apparent `n` |
| **Boundary** effects | **Acknowledged, not corrected** | 6/24 `L=300` failures are the `x=2`/`x=14` columns — a **systematic boundary-mask effect**, not a substrate property |
| Different **source configurations** | Only per family | F3/F4 use two-site configs; the metric matches per-field spatial structure, so this is partly covered |
| **Total-input** differences | Yes by construction | Family members share source set and per-source total input |
| **History-class imbalance** | By construction | Classes balanced (one member per role) |
| **Accumulator saturation / decay** | Not a matching issue | A **retention** property (§4.2), not a matching one |
| **Dependence among pairs from one schedule** | **No** | The gravest gap: spatial replicas are **not** independent; no rule prevents counting them |
| **Repeated spatial patterns → n inflation** | **No** | Same gap as above |

### 6.3 Conclusion on matching sufficiency

- **Per-field criteria alone are NOT sufficient** to prevent the decisive confound, because the confound is **not a matching failure** — it is a **legitimate, toleranced** residual `activation` mismatch that `AE` mirrors.
- **Joint/distributional criteria are necessary but not sufficient**: they guard against hidden *concealment*, but they cannot separate "history beyond `P`" from "tolerated residual `P`" — no purely geometric matching criterion can, because the two are entangled through the `AE` recursion.
- **Additional requirement (PROPOSAL — needs approval; not approved here):** a **residual-present-state control** for the `activation`/`AE` channel. This control needs careful treatment and the following constraints are **binding**:
  - **Pre-registered, not post-hoc.** The control must be **specified before any new data are generated**. Regressing `AE` against `activation` *after* inspecting results would be a post-hoc analytical choice and is **forbidden** (it is the analysis-side analogue of loosening matching tolerances).
  - **Redundancy caveat.** `activation` is **already part of `P`**. An `activation`-residual **covariate** added to Model B (or to both models) can therefore be **redundant** with the `P` channel and must not be assumed to add a nuisance correction for free. The defensible forms are (a) a **matched-on-`activation` design tightening** (a *generation/matching* choice fixed in advance), and/or (b) a **pre-registered diagnostic** that `AE`'s difference **vanishes under `activation`-convergence** (the `L=350` observation is exactly this and *does* suggest vanishing) — **not** a post-hoc regression of `AE` on `activation`.
  - **Interpretation must be explicit and must not replace the primary comparison.** The control is a **sensitivity/diagnostic** on the approved primary endpoint `Δ_D2 = acc(P∪X) − acc(P)`. It **must not silently replace** that endpoint, and any redefinition (e.g. a conditional-residual `Δ`) must be a **separately labelled secondary analysis** with its own pre-registered estimand.
  - The control must obey the no-post-hoc-loosening rule and the group-by-condition partition rule.

> **Do not invent final tolerances.** The numeric thresholds, `s_f`, `Δ_min`, and `σ_pair` remain **OPEN**. This review identifies what evidence is needed to freeze them (§11), and does not set values.

---

## 7. Statistical power and sample-size scenarios

**All values below are clearly-labelled PLANNING SCENARIOS, not measured properties.** `DERIVED`.

### 7.1 Planning constant

With `α = 0.05`, power `0.80`, and **Holm** across `m = 3` (D1/D2/D3), the most conservative per-hypothesis level is `α′ = 0.05/3 = 0.01667`:

`z_{1−α′/2} = 2.394`, `z_{0.80} = 0.842` ⇒ `(2.394+0.842)² = 10.47`.

So `N_min ≈ ⌈10.47 · σ_pair² / Δ_min²⌉`. (An optimistic no-correction variant would use 7.85; the Holm value 10.47 is used throughout.)

### 7.2 `N_min` grid (independent matched pairs) — planning scenarios

| `Δ_min` \ `σ_pair` | 0.15 | 0.20 | 0.25 | 0.30 | 0.40 | 0.50 |
|---|---:|---:|---:|---:|---:|---:|
| **0.05** | 95 | 168 | 262 | 377 | 670 | 1047 |
| **0.10** | 24 | 42 | **66** | 95 | 168 | 262 |
| **0.15** | 11 | 19 | 30 | 42 | 75 | 117 |
| **0.20** | 6 | 11 | 17 | 24 | 42 | 66 |

A **central planning scenario** is `Δ_min = 0.10`, `σ_pair = 0.25` ⇒ **`N_min = 66` independent matched pairs**. Note neither `σ_pair` nor `Δ_min` is measured; the small-`Δ`/high-`σ` cells show how quickly the requirement explodes.

### 7.3 `N_gen = ⌈N_min/q⌉` (generated pairs) for the central scenario (`N_min = 66`)

| `q` (matching yield) | basis | `N_gen` |
|---|---:|---:|
| 0.75 | F1 `L=300` observed yield | 88 |
| 0.50 | conservative F1 | 132 |
| 0.30 | `q_target` provisional default | 220 |
| 0.10 | pessimistic | 660 |

**These are *pairs*, not *independent conditions*.** Applying the F1 degeneracy result, F1-style spatial replication would deliver these counts as **non-independent aliases**; the **independent** condition count for F1-as-implemented is ≈ 2. Therefore `N_gen` above is a **necessary but grossly insufficient** budget: it must be counted in **distinct schedules**, not site replicas.

### 7.4 Independent condition-generation designs and grouping

- The **experimental unit is the condition/run** (the schedule design), **not** a spatial site.
- **Pairs generated from the same schedule must be grouped** and may not be counted as independent samples; D2's held-out partition is **by condition/pair group**.
- To reach `N_min` **independent** units the generator must vary the *history design itself* — e.g. the recency split `h`, the tail/integration horizon, amplitude/rate, the number/spacing of sources, the interruption geometry — **not** the source location.
- **A feasibility stage is still needed** before confirmatory D2, to measure (i) the **independent** matching yield `q` (per *distinct schedule*), (ii) the **within-condition** `X`-difference variance `σ_pair`, and (iii) whether any schedule region gives **non-degenerate** `X` differences with matching-valid `P`.

### 7.5 No definitive sample requirement is stated

Per check.txt, no definitive `N_min`/`N_gen` is computed without defensible `σ_pair`, `Δ_min`, and `q`. The grid is a **planning aid** for the Stage-2 freeze, not a measurement.

---

## 8. Interpreter comparison design

Design for the **Model A (`P` only)** vs **Model B (`P∪X`)** comparison, using only the §3.5 permitted family. `PROPOSAL`.

1. **Input representation.** Each trajectory → a fixed-order flattened vector on the interior mask: `P`-vector = concat of the six `P` fields' 196 interior cells (1176); `X`-vector = concat of the six `X` fields' 196 cells (1176); `P∪X` = concat (2352). **No feature engineering.** Fixed field order; identical mask for both models.
2. **Model fitting.** One model selected per objective from the pre-registered list (linear LS/discriminant with dual/Gram for `p>n`; logistic for binary; nearest-centroid; kNN k=3; closed-form descriptive). **Model A and Model B draw from the identical candidate list.**
3. **Validation-based selection.** Selection on a validation slice of **whole pairs**, **disjoint** from held-out; the **same** selection rule, folds, and hyperparameter grid are applied to A and B.
4. **Grouped held-out evaluation.** Splits are **by pair**: a pair's two members always fall on the same side. Per D-12, ≥8 held-out pairs per class required, else **INCONCLUSIVE**.
5. **Identical partitions.** A and B share the **exact same** train/validation/held-out partitions and folds (critical: Model B must not get more data, different folds, or more selection attempts than A).
6. **Pair membership and labels.** Each trajectory carries a history-class label (family + role); a `pair id` and member index `{a,b}` are preserved through all processing. No coordinate/seed/label is supplied as a feature.
7. **>2 classes.** If classes > 2, use the mean-of-members rule for pair-level scoring (D-11); report per-class accuracy and pairwise separations.
8. **Paired accuracy difference.** Per pair: `Δ_pair = mean(member accuracies under B) − mean(member accuracies under A) ∈ [−1,1]`; primary statistic = the mean `Δ_pair` over held-out pairs.
9. **Uncertainty and significance.** Pair-level bootstrap CI (resampling **pairs/conditions**, never cells); **paired permutation** of the primary statistic.
10. **Permutation / controls.**
    - **Label shuffle** (D1 null): permute history labels across pairs → recovery must collapse to chance.
    - **Accumulator shuffle** (D2 null): permute `X` across pairs → `Δ` must collapse.
    - **Accumulator ablation**: drop `X` → `Δ` must return to the P-only level.
    - **Residual-present-state control (PROPOSAL, §6.3 — pre-registered, sensitivity-only)**: a control fixed **before** new data are generated — preferably a **matched-on-`activation` design tightening** and/or a **pre-registered "vanish-under-convergence" diagnostic**. It must **not** be a post-hoc regression of `AE` on `activation`, must **not** silently replace the primary endpoint, and must acknowledge that `activation` is already in `P` (redundancy caveat).

**Combined vs family-specific — recommendation.** **Family-specific D2 is primary**; a pooled multi-family classifier is **secondary and gated** on each family independently having adequate, non-degenerate `n`. Trade-off: pooling raises `n` but conflates four different retention mechanisms and re-introduces the exactly the non-independence the degeneracy exposes; family-specific tests keep the estimand clean and let F3 be reported inconclusive without contaminating a pooled verdict.

---

## 9. Positive, null and inconclusive result interpretation

`INTERPRETATION`. Boundaries apply **only** to the tested families, matching precision, and model family.

### 9.1 A positive result would establish (and would NOT establish)

**Would establish:** historical-accumulator information **beyond matched present-state information**, generalizing to **held-out** matched histories within the tested families; a **conditional** historical-information claim under the tested framework.

**Would NOT automatically establish:** general-purpose memory; causal historical reconstruction; agent utility; improved MARL performance; human-like memory; universal historical information across all trajectories.

### 9.2 A null result (`Δ ≈ 0`) could mean — these must be distinguished

- No detectable additional information under the tested conditions;
- accumulators **converge too quickly** (`L=350` signature);
- the chosen histories **do not exercise** the retention mechanisms;
- **matching removes** the very differences needed for discrimination;
- **statistical power insufficient** (or **no independent units** — the F1 degeneracy).

### 9.3 An insufficient number of matched pairs is INCONCLUSIVE

Not a negative scientific result. Per §7.3, this is the **most likely** outcome of D2 as-now-specified, and it must be reported as **inconclusive**, never as evidence of absence.

### 9.4 Outcome map (from check.txt §3 / v2 Part 11)

| Observed | Classification |
|---|---|
| Strong positive `Δ`, collapses under ablation/shuffle | independent historical information established (tested scope) |
| Small positive `Δ` | some additional historical information; weak/restricted |
| `Δ ≈ 0` with adequate power & valid matching | valid negative (tested scope) |
| Negative `Δ` | noise/overfitting; not evidence of absence |
| Too few **independent** matched pairs | **INCONCLUSIVE** (feasibility limitation) |

---

## 10. Runtime estimates

**Measured** (`OBSERVED` from logs) vs **projected** (`DERIVED`). Nothing was executed to obtain these.

### 10.1 Measured substrate cost

| Run | pairs | workers | generation | total wall | peak RSS |
|---|---:|---:|---:|---:|---:|
| P-only pilot | 56 | 4 (all cores) | 714.0 s | **727.6 s** | 45 MB |
| F1 refinement | 168 | 4 (all cores) | 2212.6 s | **2240.7 s** | 61 MB |

⇒ **≈ 13.0–13.3 s wall per pair** at 4 workers ⇒ **≈ 52–53 CPU-seconds per pair** (a pair = two 400-step trajectories). Matching is negligible; the cost is substrate integration.

### 10.2 Projected D2 compute (substrate generation only)

`wall ≈ N_gen × 52 CPU-s / 4 cores`:

| Scenario | `N_gen` | projected generation wall |
|---|---:|---:|
| Low (`N_min=24`, `q=0.75`) | 32 | ~7 min |
| Central (`N_min=66`, `q=0.30`) | 220 | ~48 min |
| High (`N_min=262`, `q=0.10`) | 2620 | ~9.5 h |

### 10.3 Non-generation components

- **Interpreter fitting/validation/held-out:** linear LS via dual/Gram ≠ CPU-bound at these `n`/dimensions (seconds–minutes).
- **Permutation/bootstrap (pair-level):** thousands of resamples on a small per-pair effect vector — seconds to a few minutes.
- **Integrity/determinism checks:** re-run a subset (e.g. 10 pairs → ~130 s) + digest comparisons.
- **RAM caution (`LIMITATION`):** ~1.4 GiB free at inspection; 4 workers × ~60 MB = ~240 MB is safe, but the ~5.3 GiB already in use leaves little headroom. Keep worker count ≤ 4 and avoid keeping large arrays resident.

### 10.4 Effort separation (per check.txt §11)

| Category | Estimate |
|---|---|
| Design/review effort | this artifact |
| Implementation effort | new **independent** condition generator; D2 harness on the frozen substrate; **not** yet authorized |
| Actual compute runtime | table 10.2 (projected) |
| Full execution + audit wall-clock | compute **+** interpreter **+** permutation **+** integrity/determinism **+** report |

**Measured vs projected:** §10.1 measured; §10.2–10.4 projected (no run performed).

---

## 11. Outstanding decisions (requiring approval)

### 11.1 Carried from the sign-off §3 (still OPEN)

`τ_f^cell, τ_f^dist, τ_f^agg, τ_peak, τ_joint, r_min`; `s_f` / `ε_floor`; `Δ_min`; `n_probe`/`h`; `L*`; pilot size; `q`; `σ_pair`; `N_min`; `N_gen`; timing-class inclusion; which of F2/F3/F4 survive.

### 11.2 New decisions this review raises

| # | Decision | Why it matters |
|---|---|---|
| N-1 | **Independent condition generator**: count conditions by **distinct schedule**, not site | Without this, D2 cannot reach `N_min` with independent units (degeneracy, §4.3-ii) |
| N-2 | **Residual-P control** for the `activation`/`AE` channel — **pre-registered**, sensitivity/diagnostic only; prefer matched-on-`activation` tightening and/or a pre-registered vanish-under-convergence test; **not** a post-hoc `AE`-on-`activation` regression; must not replace the primary endpoint; `activation`-residual covariate may be redundant with `P` | Targets the 0.997 confound (§6.3) without post-hoc analytical choice |
| N-3 | **Tail grid adequacy**: is a one-point window acceptable, or must the grid be refined around `L=300`? | A single admissible `L` is not robust (§4.3-i) |
| N-4 | **Family policy**: F1 primary; F2/F4 conditional; **F3 reported inconclusive** | Prevents silently dropping a hard family (§5) |
| N-5 | **Feasibility stage first?** | The independent `q`, within-condition `σ_pair`, and non-degeneracy must be measured before a freeze (§7.4) |
| N-6 | **Matching on `activation` tightened?** or residual treated as nuisance | The confound is tolerated-residual, not a matching failure (§6.3) |
| N-7 | **Frozen substrate confirmation** | No equation/coefficient/threshold/order change is permitted (§3) |

---

## 12. Recommended D2 experimental architecture

`PROPOSAL` — requires approval; nothing here is authorized.

**Three distinct problems to solve before confirmatory D2** (must be treated separately; solving one does not solve the others):

1. **Independent experimental units** — replace spatial replicas with **genuinely different history schedules**. More sites **alone do not** increase the independent sample size (§4.3-ii, §7.3).
2. **Present-state convergence versus accumulator retention** — find conditions where `P` converges **while meaningful differences in `X` remain** (§4.3-i).
3. **Residual-activation confounding** — establish **in advance** how to distinguish genuine historical information from `activationExposure` merely reflecting residual `activation` (§4.3-iii, §6.3).

**Recommended next stage — a D2 feasibility refinement (NOT the large confirmatory experiment).** It should produce a **new, separate feasibility-results artifact** and answer, at minimum:

- **F-1** Can **independent** history schedules generate **valid matched pairs**?
- **F-2** Can **accumulator differences survive after present-state convergence**?
- **F-3** Can the surviving differences be **distinguished from residual activation** (via the pre-registered control)?
- **F-4** Is there **sufficient independent-condition yield** to justify confirmatory D2?

**Gate:** only a **positive feasibility result** on F-1…F-4 should lead to a **Stage-2 specification freeze**. The feasibility refinement remains **separate** from the confirmatory D2 experiment, and neither is authorized by this review. **Terminology (`OBSERVED`):** the feasibility refinement **is itself an experiment** — it generates trajectories and runs matching — so it requires **explicit execution authorization**; a limited scope does **not** make it a read-only task.

1. **Pre-register the numerical values** (§11.1) after a feasibility stage measures `q`, `σ_pair`, and `Δ_min`.
2. **Replace the condition generator** with one that produces **distinct history designs**, not spatial replicas: vary the recency split `h`, the horizon, amplitude/rate, source count/spacing, and interruption/concurrency geometry. Treat each **schedule** as the experimental unit; spatial sites within a schedule are a single grouped unit.
3. **Family-specific D2 tests** (F1 primary; F2/F4 conditional on feasibility; F3 inconclusive-with-reason). No pooled classifier until each family is independently adequate.
4. **Add the residual-present-state control** (N-2) — **pre-registered before any new data**, run as a **sensitivity/diagnostic** alongside the unchanged primary endpoint `Δ_D2`; require `Δ_D2` to **vanish** under accumulator ablation **and** under the pre-registered residual-`activation` control before crediting history. The control must not silently replace the approved primary comparison.
5. **Blind, frozen matching** on $P$ only, with the v2 structure + no-concealment, `s_f` frozen from the pilot, and **no post-hoc loosening**; report boundary-column failures explicitly.
6. **Grouped-by-condition partitions**; identical partitions for A and B; ≥8 held-out per class (D-12) else inconclusive.
7. **Primary endpoint** `Δ_D2 = acc(P∪X) − acc(P)`; AUC secondary; **paired permutation** + pair-level bootstrap; **Holm** across D1/D2/D3.
8. **Integrity/determinism**: frozen-substrate digest; separate-process reproduction of a subset; blindness unit test; preserve all prior artifacts.
9. **Reporting**: family × tail yield; independent-condition counts (not pair counts); degeneracy diagnostics (spread of `|dX|` across sites); the residual-`activation` association **with the between-tail caveat**; single-tail/jackknife fragility; explicit inconclusive-vs-negative separation.

---

## 13. Explicit go/no-go recommendation

> ## **CONDITIONALLY FEASIBLE — ADDITIONAL DESIGN WORK REQUIRED**

**Rationale.** D2 is the correct decisive test and is not proven infeasible — the substrate has not been exhausted (only F1 was refined at scale; F2/F4 were pilot-scale; schedule geometry, horizon, amplitude and the slow-accumulator channel were not explored). But D2 **cannot be frozen or run now** because, on the existing evidence, it would be **unpowered and confounded**:

- the admissible region is a **single tail point** (structural opposition);
- the current generator supplies **≈2 independent units** (degeneracy), so D2 could not reach `N_min`;
- the one surviving accumulator is **residual-`P`-coupled** (0.997) and **vanishes on `P`-convergence**, so a "positive" would be uninterpretable without a residual control.

**Conditions to lift the classification to "READY FOR D2 SPECIFICATION FREEZE":** (a) an **independent condition generator**; (b) a **residual-`activation`/`AE` control**; (c) a **feasibility stage** demonstrating a region where **matching-valid, non-degenerate, mutually-consistent `X` differences** co-occur across **≥ a small pilot `N_min` independent conditions**; (d) the OPEN numerical values pre-registered. Until then, D2 remains **NOT AUTHORIZED**, and this review **does not** authorize implementation, execution, Stage-2 freeze, N2/N3, receivers, or training.

---

## Required final response (check.txt §13)

- **What was actually inspected.** All eight governing documents (§2.1) and both raw artifact sets plus the determinism subset (§2.2); the frozen substrate accumulator path, the pilot generator/matcher, the refinement script, the observer, and the estimator (§2.3); the host (4 cores; ~1.4 GiB free).
- **Whether D2 is feasible.** **Conditionally.** Not with the design as currently specified; potentially feasible after the additional design work in §12.
- **The strongest design limitation.** **Degeneracy + residual-`P` confound:** the only region where `X` survives is the least-converged region, where `X` is spatially replicated (≈1 independent value per tail) and near-affine to the tolerated `activation` residual.
- **Whether F1–F4 can reasonably be tested.** F1 **inconclusively as implemented** (needs an independent generator); F2/F4 **feasibility not established**; F3 **inconclusive (structural, spatial)**.
- **Likely sample and runtime requirements.** Central scenario `N_min = 66` independent pairs (`Δ_min = 0.10`, `σ_pair = 0.25`, Holm), `N_gen = 220` generated pairs at `q = 0.30` ⇒ **~48 min** generation on all 4 cores, plus light interpreter/permutation/integrity time; the **independent** count, not the pair count, is the binding constraint.
- **Which decisions still require approval.** §11.1 (all OPEN numerics) and §11.2 (N-1…N-7), especially the independent generator and the residual-`P` control.
- **Whether a separate feasibility experiment is necessary.** **Yes** — to measure independent `q`, within-condition `σ_pair`, and non-degeneracy, before any confirmatory D2.
- **The exact recommended next stage.** A **D2 feasibility refinement** — an **experiment** (it generates trajectories and runs matching; its scope may be limited but it is **not** a read-only task and requires **explicit execution authorization**) — comprising an independent-schedule generator + a pre-registered residual-`activation`/`AE` control + a pilot `N_min`, producing a **separate D2 feasibility-results artifact**, then — only on a positive feasibility result and explicit authorization — a **Stage-2 specification freeze**.

---

## Final execution boundary

This document **stops at delivery**. It executes nothing, generates no trajectory, runs no matching or D-hypothesis, modifies no source/equation/coefficient/threshold/ordering, writes no artifact other than this new review, and changes no Git state. `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2), `PHASE_N1D_REDESIGN_REPORT.md` (v1), `PHASE_N1D_REDESIGN_REPORT_v2.md`, `PHASE_N1D_PART14_DECISION_REVIEW.md`, `PHASE_N1D_PART14_DECISION_SIGNOFF.md`, `PHASE_N1D_PILOT_RESULTS.md`, and `PHASE_N1D_F1_REFINEMENT_RESULTS.md` are preserved unchanged. D2 is **not authorized**; implementation, execution, Stage-2 freeze, N2/N3, receiver and training each require **separate, explicit authorization**.

**CONDITIONALLY FEASIBLE — ADDITIONAL DESIGN WORK REQUIRED — D2 NOT AUTHORIZED.**

*End of D2 design and feasibility review.*

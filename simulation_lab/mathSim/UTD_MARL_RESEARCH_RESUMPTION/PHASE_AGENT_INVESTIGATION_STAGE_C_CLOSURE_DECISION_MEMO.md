# PHASE_AGENT_INVESTIGATION — Stage C Closure Decision Memo

**Project:** SXC-IGC / UTD
**Workstream:** UTD Agent Investigation — Stage C (Behavioural Effect)
**Document status:** DECISION MEMO — FOR OWNER REVIEW AND APPROVAL
**Subject:** [PHASE_AGENT_INVESTIGATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC.md) **Rev 5** (SHA-256 `b76dc0c7df271ca3b3727919062a986c76912d1e3da0f54bec48fc1c988c013c`, 804 lines — DRAFT, NOT AUTHORIZED)
**Related:** [PHASE_AGENT_INVESTIGATION_SPEC_REV5_DEFECT_ANNEX.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC_REV5_DEFECT_ANNEX.md) (SHA-256 `e0133738…a43d737`)
**Prerequisite satisfied:** Stage B — PASS (`stageB_smoke.json`, SHA-256 `7d93e259…ca881264`)
**Execution authorization:** NOT AUTHORIZED

> **This memo decides nothing by itself and runs nothing.** It proposes values and procedures for the
> Stage C freeze blockers (**FB-1 … FB-4**) and resolves the sign-flip exchangeability question, so that a
> future **Rev 6** can be written against settled inputs. It edits **no** existing specification, changes
> **no** source, trains **no** agent, generates **no** substrate trajectory, and grants **no** Stage C
> execution authority. Every proposed number is either flagged as having **no empirical basis** or tied to
> a named evidence source. No variability estimate is fabricated.

---

## 0. Purpose and authorization boundary

Rev 5 is internally complete but **not freezable**: four freeze blockers (§12) plus one statistical
precondition (exchangeability of the primary test) are open. These items are **mutually dependent** — a
margin chosen before its power consequence is known produces an internally inconsistent design — so they
are resolved here **together**, as proposals, in one place.

**Authorized in producing this memo:** reading source/spec/report files; writing this memo.
**Not authorized:** editing any specification; Rev 6; source changes; PPO training; agent/environment
execution; substrate-trajectory generation; Stage C execution; Git operations; freezing anything.

Every item below carries an explicit tier:

| Tier | Meaning |
|---|---|
| **[REC]** | **Recommended value/procedure** — a defensible default this memo advocates. |
| **[SUP]** | **Empirically supportable** — backed by an identified evidence source (none exists yet for FB-1…FB-3). |
| **[OWNER]** | **Requires owner approval** — a decision, not a derivation. |
| **[NO-BASIS]** | Currently has **no** empirical justification; must not be presented as validated. |

---

## 1. Reading key

The Rev 5 confirmatory family is `{H1, H3a, H3b}` (§8.1), Holm–Bonferroni at family-wise `α = 0.05`.
Two prerequisites are load-bearing and must **not** be collapsed:

- **Superiority (H1)** — its **own** estimand `T_shift(A,B)`, its **own** inferential procedure, **two-sided**.
- **Equivalence (H3a, H3b)** — **one-sided upper confidence bounds**; equivalence holds **only when the
  upper bound falls below the margin** `δ_a` / `δ_b`. This is the Defect-A correction and is **not** TOST,
  **not** a two-sided interval, and **not** inherited from the H1 machinery.

All thresholds below are on the **same `[0,1]` total-variation scale** as `T_shift` (§1.2):
`T_shift = ½·Σ_a |Δ̄(a)|`, `Δ̄(a) = (1/N)Σ_s Δ_s(a)`, `Δ_s(a) = P_s^B(a) − P_s^A(a)`.

---

## 2. Exchangeability of the primary test  *(prerequisite — correctness)*

**Question.** Is paired sign-flipping defensible for H1, and under precisely which assumptions?

**Load-bearing facts.**
- Sign-flip validity requires that, **under the tested null**, `Δ_s` and `−Δ_s` are exchangeable.
- **Pairing by seed does not supply this.** Pairing holds nuisance variation constant (shared evaluation
  seed set `E`, shared initial conditions, matched configuration); it does not make `Δ_s` symmetric.
- The design **pins** the arm labels by condition (A is **always** `resource_only`, B is **always**
  `full`); the experimenter does **not** randomize the within-pair label. So a *classical
  randomization-of-treatment* justification is **not available as-is**.

**Resolution — frame the null as the SHARP null, which *does* yield exact validity.**

If the tested null is the **sharp null** *"`obs_mode` has no effect on a run's behavioural distribution"*,
then — given that **every** configuration row except `obs_mode` is byte-identical (**SC-1**) — the two runs
of a seed pair are draws from the **same** distribution. An exchangeable pair with a common distribution
has `Δ_s` and `−Δ_s` equally likely, so the sign-flip is an **exact** test. No separate symmetry-of-a-
continuous-distribution assumption is needed; "same distribution" follows from "the sole difference is
inert under the null" + SC-1.

| Item | Decision |
|---|---|
| **Validity argument** | **Arm-exchangeability under the SHARP null**, conditioned on **SC-1 byte-identity**. **[REC]** |
| **Null statement** | Restate H1's `H0` as the **sharp null** (no effect of `obs_mode`), not a bare mean null. Rejecting it licenses *"an effect exists"*; practical significance is supplied by the **separate** `m_TV` point-estimate requirement (§3). **[REC] [OWNER]** |
| **Preconditions (must hold at execution)** | (i) SC-1 byte-identical config except `obs_mode`; (ii) `obs_mode` is the **only** arm-specific factor (no hidden RNG, no seed leakage — Stage B §6); (iii) the paired runs share `E`. **[REC]** |
| **What is NOT claimed** | A mean-null interpretation (E[Δ]=0 with unequal dispersions) would **not** be exactly valid and would require an added symmetry assumption. Do not describe the test as two-sided (§8.4 mislabel, Defect B): it is a **one-sided upper-tail test on the nonnegative norm** `T_shift`. |

**Fallback if the owner declines the sharp-null framing** *(assumption-light alternative)* **[OWNER]**:
replace the sign-flip for H1 with a **run-level cluster bootstrap** inference — BCa / studentized
percentile CI on `T_shift` over the independent-run index (≥ 10,000 resamples), rebuilt by re-estimating
`Δ̄` within each bootstrap sample. **Caveat to record:** `T_shift ≥ 0`, so the point null `T_shift = 0` is
on the boundary and percentile intervals can be anticonservative there; a boundary-aware construction
(BCa/studentized) is required and the boundary condition must be reported.

**Effect on H3a/H3b:** none — the equivalence arms use the **one-sided upper-bound bootstrap** (Defect A)
and do **not** rely on sign-flip at all.

---

## 3. FB-1 — Minimum meaningful effect `m_TV`  *(§8.6)*

**What it is.** The smallest `T_shift(A,B)` counted as a *practically meaningful* behavioural change — i.e.
the boundary between H1 verdicts "Detected" and "Detected but below meaningful threshold" (§6.3).

| Item | Value | Tier |
|---|---|---|
| Proposed default | **`m_TV = 0.05`** — a 5-percentage-point redistribution of action-probability mass on the 6-action simplex | **[REC]** |
| Current empirical justification | **None.** No comparable pilot exists; Stage B used a **scripted** controller and carries **zero** behavioural-variability information. | **[NO-BASIS]** |
| Hard constraint | `m_TV` must **exceed** the run-level seed-noise floor `Q_{0.95}` (§8.3), else the "meaningful" boundary sits inside same-condition noise | **[REC]** |
| Final value | `m_TV = max(0.05, c · floor_{0.95})` **or** the fixed `0.05`, **after** the floor is estimated from the FB-3 source | **[OWNER]** |

**Rationale for `0.05`. [REC]** It is a conventional "small-but-non-trivial" TV: e.g. relocating 5 pp of
mass to one action, or ~3 pp each across two. It is stated on the **same scale** as the equivalence margins
(§4), which keeps one coherent "negligible ↔ meaningful" ruler across the family.

**What must NOT be asserted.** `0.05` is a **normative** choice, **not** an empirically derived threshold.
It must never be described as validated, and the design must **not** authorize confirmatory generation
while this remains unapproved (§8.6, §8.8 SC-14). **Stage C cannot derive this from Stage B.**

---

## 4. FB-2 — Equivalence margins `δ_a`, `δ_b`  *(§7.2, §8.5)*

**What they are.** The margins in the **one-sided upper-bound** equivalence tests: reject
`H0: T_shift ≥ δ_a` (M-ablation) / `δ_b` (sham) iff the upper `(1−α)` bound `U < δ`.

| Item | Value | Tier |
|---|---|---|
| Proposed default | **`δ_a = δ_b = m_TV`** (one shared negligible-difference scale) | **[REC]** |
| Empirical justification | **None** (inherits `m_TV`'s `[NO-BASIS]` status) | **[NO-BASIS]** |
| Whether `δ_a = δ_b` | Recommended equal, **absent** a justified asymmetry. A per-arm margin is permissible only with an explicit, pre-registered reason. | **[OWNER]** |

**Rationale. [REC]** Equivalence *at exactly the threshold below which no effect would be called
meaningful* is coherent: if removing `M` (or spatial organization) moves behaviour by less than `m_TV`, the
ablation's contribution is below the practical-significance bar. Tying H1's "meaningful" boundary and
H3's "negligible" boundary to **one pre-registered number** prevents a double standard.

**Interactions to record. [OWNER]**
- **Precision:** equivalence power depends on the **upper-bound precision** *and* `δ`; a **smaller** `δ`
  demands a **larger** `N` (§7). `δ` and `N` are therefore jointly fixed.
- **Not the floor:** `δ ≠ seed-noise floor` (the floor is descriptive between-run variability, §8.3).
- **Estimand-bound:** `δ` is defined for `T_shift` only; it must **not** be transferred to `D_mean`.

---

## 5. FB-3 — Independent variability source for the power analysis  *(§8.7)*

**Status: UNAVAILABLE. This is the binding blocker; it cannot be closed by this memo.**

| Item | Finding | Tier |
|---|---|---|
| Permissible sources (§8.7 item 7) | (i) comparable pilot; (ii) existing run-level data shown representative; (iii) a **separately authorized** feasibility study | **[REC]** |
| Current availability | **None.** No source exists. | **[NO-BASIS]** |
| Stage B as a source | **Cannot** serve — it used a **scripted** controller (no learning). | **[NO-BASIS]** |
| Existing run-level artifacts | `phase4_results.json`, `phase5_results*.json`, the N1-D pilot artifacts, etc. **predate** the Stage C design (grid, budget, paired-seed structure). Their representativeness is **unassessed** and must **not** be assumed. | **[OWNER]** — representativeness assessment required |
| Fabrication | **Prohibited.** No dispersion value will be invented, borrowed, or degraded into the design. | **[REC]** |

**Two distinct variability quantities are required** (they are not the same number):

1. **`Σ_Δ` — dispersion of the per-seed signed vector `Δ_s`** (its 6×6 covariance / marginal sd), which
   governs the **null scale of `T_shift` under sign-flips** → drives **H1 (superiority)** power together
   with `m_TV` (§8.7 elements 6–8).
2. **`σ_d` — run-level dispersion of the per-run displacement `d_s(X,Y) = TV(P_s^X, P_s^Y)`** for the
   ablation pairs, which governs the **upper-bound precision `U`** → drives **H3a/H3b (equivalence)**
   power together with `δ_a`, `δ_b`.

**Recommended path [REC] [OWNER].** Do **not** freeze a single `N`. Instead:
1. **Authorize (separately) a calibration/feasibility study** — reduced-`N`, same configuration — whose
   **sole** output is run-level estimates of `Σ_Δ` and `σ_d`. It must be **separately authorized** and is
   **not** confirmatory data.
2. **Alternatively**, formally assess the existing artifacts for representativeness (item (ii)); only if a
   pre-registered representativeness criterion is met may they serve as the source.
3. Until then, report the power analysis as a **power curve** `N(Σ_Δ, σ_d, m_TV, δ, α)` over a **declared
   grid** of dispersions — **transparent, parameterized, and not baked to one unvalidated number**.
4. **SC-14 stays in force:** no confirmatory generation while FB-3 is open.

---

## 6. FB-4 — Quantitative sham-disruption criterion and verification  *(§7.3, SC-12)*

Operationalises Finding D. The sham applies **one shared** cell permutation `π` to the five fields
`A, M, D, B, S` jointly (marginals preserved **exactly**). Marginal preservation alone does **not**
guarantee disruption; the criterion below is evaluated **before** the sham arm is used.

**Pre-registered acceptance criterion** (all checks on the actual in-grid field maps at the `π` stage):

| # | Criterion | Proposed threshold | Tier |
|---|---|---|---|
| **P1** | **Marginal preservation — exact.** For each of the 5 fields, the sorted value vector / histogram pre-`π` equals post-`π`. | **exact equality** (guards a by-construction invariant) | **[REC]** |
| **P2** | **Spatial disruption.** Per field, compute **Moran's I** (queen contiguity) on the in-grid map. Require `I_after(f) ≤ κ · I_before(f)` **and** `I_after(f)` **not** above the permutation null band. | `κ = 0.10`; permutation band `α_sham = 0.05`. (Randomization expectation `E[I] = −1/(n−1)`; for `32×32`, `n=1024` → `≈ −0.001`.) | **[REC] [OWNER]** |
| **P3** | **Local-composition change.** Fraction of in-grid cells whose local neighbourhood field-vector set changes under `π`. | `≥ 0.90` | **[REC] [OWNER]** |
| **P4** | **No OOD / range & dimension.** 32-dim layout and all value ranges unchanged; residual joint cross-field dependence reported. | **exact** dim/range | **[REC]** |

**Verification procedure [REC].**
1. Fix `π` from a **single pre-registered seed** (recorded; one `π` for **all** sham runs, §7.3).
2. Evaluate **P1–P4 per field** and record: pre/post histograms, `I_before`, `I_after`, the permutation
   p-value, the changed-cell fraction.
3. **Gate:** the sham arm is used **iff** P1 **and** P2 (all five fields) **and** P3 **and** P4 pass.
   If any fails → the sham arm is **withheld** and **H3b is not run** (not downgraded) — per the defect
   annex.
4. Thresholds are **pre-registered** and **never** tuned to the observed fields or to H3b's outcome.

**Caveat [REC].** A field that is spatially flat (`I_before ≈ 0`) makes the P2 ratio ill-defined; P2 must
therefore also accept the permutation-band test (disruption = *no significant positive autocorrelation
remaining*), and the per-field `I_before` must be reported so flat fields are visible.

---

## 7. Power and multiplicity reconciliation — four arms, two power requirements  *(Defect C)*

**Run accounting.** The confirmatory contrasts are a **star over four arms** `{A, B, M-ablation, sham}`
(B shared). The budget must cover **`≈ 4N`** training runs, not `2N`.

**Two distinct power requirements** — computed separately, then combined:

| Requirement | Drives | Governed by |
|---|---|---|
| **Superiority** | H1 (`T_shift(A,B)`) | `m_TV` and `Σ_Δ` (FB-1, FB-3) |
| **Equivalence** | H3a (`δ_a`), H3b (`δ_b`) | upper-bound precision (from `σ_d`) vs `δ` (FB-2, FB-3) |

**Combination rule [REC].**
- Under **Holm–Bonferroni** over `{H1, H3a, H3b}` at family-wise `α = 0.05`, with H1 **two-sided** and
  H3a/H3b **one-sided** (upper bound), compute the per-hypothesis required `N` at target power `0.80`, then
  set **`N = max(N_H1, N_H3a, N_H3b)`**. Final `N` is fixed **before** data generation, with **no** post-hoc
  expansion (§8.7, SC-9).
- **Feasibility:** `100,000 steps/run × 4 arms × N runs` on CPU. If the required `N` exceeds feasible
  compute, the study is **not ready**; power must **not** be quietly reduced nor thresholds changed
  (§8.7 element 10). **8 / 10 are planning references only** (§5).
- **Method:** simulation-based power for the sign-flip test (H1) and for the one-sided upper-bound
  equivalence test (H3a/H3b); iterate `N`; an analytic approximation may cross-check.

**Blocker link.** §7 **cannot be instantiated** until FB-1, FB-2 and FB-3 are closed; therefore final `N`
remains **unresolved** and is gated on owner approval.

---

## 8. Consolidated decision register

| ID | Decision | Proposed | Tier | Depends on | Approver |
|---|---|---|---|---|---|
| **Exch.** | Primary-test validity basis | Sharp-null arm-exchangeability conditioned on **SC-1**; label as one-sided upper-tail norm test; fallback = run-level bootstrap (BCa) | **[REC] [OWNER]** | SC-1 | Owner |
| **FB-1** | `m_TV` | `0.05` **[NO-BASIS]**; final = `max(0.05, floor_{0.95})` | **[REC] [OWNER]** | FB-3 (floor) | Owner |
| **FB-2** | `δ_a`, `δ_b` | `δ_a = δ_b = m_TV` **[NO-BASIS]** | **[REC] [OWNER]** | FB-1, FB-3 | Owner |
| **FB-3** | Variability source `Σ_Δ`, `σ_d` | **Unavailable.** Separately authorized calibration study, or a pre-registered representativeness assessment of existing artifacts; else power *curve* only | **[REC] [OWNER]** | — | Owner |
| **FB-4** | Sham criterion | P1 exact; P2 `κ=0.10`, `α_sham=0.05`; P3 `≥0.90`; P4 exact; H3b **gated** | **[REC] [OWNER]** | — | Owner |
| **Pwr.** | Family & `N` | 4 arms; separate superiority vs equivalence power; `N = max(…)` under Holm; feasibility over `4N` | **[REC]** | FB-1,2,3 | Owner |

**Tier summary.** No item carries `[SUP]`. FB-1, FB-2, FB-3 have **no** empirical basis today; FB-4's
thresholds are reasoned proposals, not measurements. These facts are stated deliberately and must survive
into Rev 6.

---

## 9. What this memo does NOT do  *(governance compliance)*

- It does **not** modify [PHASE_AGENT_INVESTIGATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC.md) — Rev 5 remains byte-identical
  (SHA-256 `b76dc0c7…c988c013c`, 804 lines).
- It does **not** write **Rev 6**, freeze anything, or authorize Stage C execution.
- It does **not** change any source, train any agent, run the environment, or generate substrate
  trajectories.
- It does **not** manufacture a variability estimate, and it explicitly forbids presenting `m_TV`/`δ` as
  empirically validated.
- It performed **no** state-changing Git operation.

---

## 10. Handoff to Rev 6 (after owner approval)

1. **Owner closes** FB-1 … FB-4 and the exchangeability basis per §8 (values + the sharp-null vs fallback
   choice).
2. **Rev 6** incorporates: the one-sided upper-bound equivalence procedure (Defect A); the sharp-null /
   exchangeability statement and the relabelled one-sided norm test (Defect B); the four-arm, two-power
   accounting (Defect C); the gated sham criterion (Finding D).
3. **Consistency audit** against this memo and the defect annex, re-verifying all source hashes and
   cross-references, before **any** freeze.
4. Only then: freeze → **separate** Stage C execution authorization → confirmatory run → Stage C verdict.

**Current status:** Stage B — **PASS / AGENT INTEGRATION VERIFIED**. Stage C — **NOT AUTHORIZED**, Rev 5
**DRAFT**, blockers **FB-1…FB-4 + exchangeability** open. This memo is the closure input for Rev 6; it is
not itself an authorization.

**End of Stage C closure decision memo.**

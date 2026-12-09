# PHASE N1-D — Part 14 Decision Review
## Proposed values and rationales for the 12 open design decisions

> ## STATUS: **DECISION REVIEW — NOT APPROVED — NOT EXECUTED — NO EXPERIMENTS RUN**
> This is a **read-only decision register**. It reviews the 12 open decisions of
> `PHASE_N1D_REDESIGN_REPORT_v2.md` (Part 14), records **proposed** values and rationales, and
> **distinguishes decisions that can be settled now from those that require further evidence**.
> It invents no values, does not treat silence as approval, and **preserves unresolved items**.
> No source code was changed, no experiment was run, no artifact was modified, and no Git state
> changed. The frozen Stage 2 specification is a **separate deliverable** and is produced only
> **after** this register is resolved and **explicitly approved**.

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Governing predecessors:** `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2) · `PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md` · `PHASE_N1D_REDESIGN_REPORT.md` (v1) · **`PHASE_N1D_REDESIGN_REPORT_v2.md` (corrected proposal; source of Part 14)**.
**Task source:** `/home/lenovo/Git/new_world/check.txt` (redesign N1-D; report only; do not execute).
**Evidence classes:** `ARTIFACT` (read from existing files) · `DERIVED` (follows from frozen equations/results) · `PROPOSAL` (a design choice, not a fact) · `JUDGEMENT` (a scientific call the analyst must make) · `UNKNOWN` (not determinable from existing evidence).

---

## 0. Process followed (per the approved sequence)

1. Reviewed all 12 open design decisions of v2 Part 14.
2. Recorded **proposed values and rationales** for each, and **classified** each as one of:
   - **SETTLE-NOW** — determinable from existing evidence or design logic; no new runs needed.
   - **NEEDS-PILOT** — the value is a *pilot output*; it cannot be fixed without running the (future, separately authorized) pilot. **Not run here.**
   - **NEEDS-JUDGEMENT** — a scientific decision only the analyst may make; no amount of evidence decides it.
   - **UNRESOLVED** — genuinely open; preserved as such.
3. **No values invented; silence ≠ approval.** Every proposed value is labelled `PROPOSAL`/`JUDGEMENT`.
4. No source changes, no experiments, no N2/N3/receiver/MARL.
5. The frozen Stage 2 specification follows **only** after this register is approved.

---

## 1. Summary classification

| # | Decision (v2 Part 14) | Classification | Proposed value available? |
|---|---|---|---|
| 1 | Matching blind to `X`; no post-hoc loosening | **SETTLE-NOW** | Yes (rule) |
| 2 | Include `transport` in matching fields | **SETTLE-NOW** | Yes |
| 3 | Demote timing-class recovery | **SETTLE-NOW** | Yes |
| 4 | Do not repeat the N1-C narrow-CI resampling | **SETTLE-NOW** | Yes (rule set) |
| 5 | `extentE`/EWMA retention language | **SETTLE-NOW** | Yes |
| 6 | `n_history_classes` + families + which of F1–F4 survive | **MIXED** — `n_classes` SETTLE-NOW; family survival **NEEDS-PILOT** | Partial |
| 7 | Tail `L*` grid, `q_target`, pilot-generation set | **MIXED** — grid/`q_target` SETTLE-NOW (provisional); `L*` **NEEDS-PILOT** | Partial |
| 8 | Tolerances `τ_*`, `s_f`, `r_min`, `τ_joint`, peak/`K`/`Q` | **NEEDS-PILOT + JUDGEMENT** | Structure yes; values no |
| 9 | `Δ_min`, `σ_pair`, `α`, power, `m`, multiplicity, `N_min`, `N_gen` | **MIXED** — `α`/power/`m`/Holm SETTLE-NOW; `Δ_min` **JUDGEMENT**; `σ_pair` **NEEDS-PILOT**; `N_min`/`N_gen` **DERIVED→UNRESOLVED** | Partial |
| 10 | D3 probe definition | **MIXED** — structure SETTLE-NOW; `n_probe`/`h` JUDGEMENT | Partial |
| 11 | Primary D2 metric + D1 pair-level rule | **SETTLE-NOW** | Yes (proposals) |
| 12 | Timing-class reuse (secondary) + corrected partition | **SETTLE-NOW (recommend)** + final choice **JUDGEMENT** | Yes |

**Net:** 7 decisions (or their settle-able parts) can be fixed now from existing evidence/design logic; **the remaining quantities are pilot-gated or judgement calls and are NOT fixed in this document.**

---

## 2. Decision register

Notation: `τ_f^cell`, `τ_f^dist`, `τ_f^agg` = per-field cellwise / distributional / aggregate tolerances; `s_f` = per-field fixed reference scale; `q` = matching yield; `N_min`/`N_gen` = required valid pairs / generation budget; `L*` = frozen tail.

---

### D-01 — Matching blind to `X`; never loosened post-hoc
- **Proposed:** **ADOPT.** The matcher operates on a `P`-only view (interface boundary + unit test asserting it receives no `X`); all tolerances, `s_f`, and the mask are frozen before confirmatory runs and never widened after seeing `X` or results.
- **Rationale (`ARTIFACT`/`DERIVED`):** The old `n_valid = 0` outcome was the direct consequence of matching that could be (and was) reconciled against the tested quantity (v2 Part 3.1).
- **Status:** **SETTLE-NOW** · **Approval: PENDING.**

### D-02 — Include `transport` in the matching fields
- **Proposed:** **ADOPT** `P = {activation, memory, fieldDepth, baseline, structuralResistance, transport}`.
- **Rationale (`ARTIFACT`):** In N1-B, `transport` was the **only** non-accumulator field carrying signal (accuracy `0.375 → 0.750`; Δ CI `[0.083, 0.625]`); all other fields' Δ = `0.0`, and S ≡ 0.5 (max dev 0.0). Omitting it would allow the matched endpoint to differ on the very field that distinguishes conditions. v2 Part 4.
- **Status:** **SETTLE-NOW** · **Approval: PENDING.**

### D-03 — Demote timing-class recovery
- **Proposed:** **ADOPT demotion** to a secondary objective.
- **Rationale (`ARTIFACT`):** `val 0.857 → held-out 0.0` is a partition/prior-shift artifact — held-out class composition was `{τ_C: 0, τ_Q: 8, τ_G: 8}` (v2 §1.3), so the `0.0` is **not** a clean scientific negative and must not define historical information.
- **Status:** **SETTLE-NOW** · **Approval: PENDING.**

### D-04 — Do not repeat the N1-C narrow-CI resampling
- **Proposed:** **ADOPT** v2 §9.1 rules: (a) pre-register `N_min` from power; (b) report CI width vs pair count; (c) **forbid** quoting a CI computed from `< N_min` pairs; (d) prefer a paired permutation test when `n` is small / values near-degenerate.
- **Rationale (`ARTIFACT`):** `boot_ci` ([estimator L135–144](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1_estimator.py#L135-L144)) resampled 14 near-identical deterministic δ values → artificially narrow CI `[0.2415, 0.2428]`.
- **Status:** **SETTLE-NOW** · **Approval: PENDING.**

### D-05 — `extentE` / EWMA retention language
- **Proposed:** **ADOPT** corrected language: `extentE` = *cumulative, monotonic retention **with saturation*** (potentially-persistent indicator, **not** arbitrary-length); EWMA = *exponentially decaying sensitivity, **no strict horizon***; timers = *contiguity of the current interval*.
- **Rationale (`DERIVED`):** Directly follows from the frozen updates (substrate L528–570); reviewed as Issue 1.
- **Status:** **SETTLE-NOW** · **Approval: PENDING.**

### D-06 — `n_history_classes`, families, and which of F1–F4 survive
- **Proposed `n_history_classes` (`PROPOSAL`):** **2** for the primary confirmatory test, using **F1 (recency)** as a binary contrast. Rationale: maximizes power, sets chance = 0.5, and matches the §6.1 binary-capable interpreters (logistic permitted for binary).
- **Proposed family triage (`DERIVED`, from v2 Part 5 analysis):**
  - **F1 recency** — analytically plausible (same source set ⇒ shared spatial pattern; timing relaxes on fast-field constants). **Settle-eligible.**
  - **F2 interruption** — conditional; requires the pilot's P-convergence check **and** the timers/`burstEwma` retention pattern at `L*`.
  - **F3 source-order / F4 concurrency** — analytically low/questionable (differing *occupied-site sets* ⇒ spatial redistribution a tail need not erase). **Candidate for omission with reason** unless the pilot establishes P-convergence.
- **Cannot be settled now:** the **final surviving family set** — it is a **pilot output**.
- **Status:** `n_classes` **SETTLE-NOW**; family survival **NEEDS-PILOT** · **Approval: PENDING.**

### D-07 — Tail `L*`: candidate grid, `q_target`, pilot-generation set
- **Proposed grid (`PROPOSAL`):** `L ∈ {25, 50, 75, 100, 125, 150, 200, 250, 300}` steps — integer multiples of the observer window stride `DW = 25` (so `L` spans whole windows), capped below the endpoint `T = 400`. Rationale (`ARTIFACT`: `DW = 25`, 16 windows).
- **Proposed `q_target` (`PROPOSAL`, provisional):** a **default of 0.30**, explicitly *revisable in Stage 2* once the pilot reports actual P-convergence yields, and chosen so that `N_gen = ceil(N_min/q)` stays within a feasible generation budget. **Not treated as frozen.**
- **`L*` itself:** **NEEDS-PILOT** — it is the *smallest* grid value whose P-convergence yield ≥ `q_target` (v2 §3.1). **Cannot be fixed here.**
- **Pilot-generation set size:** **NEEDS-PILOT** — depends on `q` and `N_min`; **UNRESOLVED**.
- **Status:** grid **SETTLE-NOW (provisional)**; `q_target` **SETTLE-NOW (provisional)**; `L*` and pilot size **NEEDS-PILOT** · **Approval: PENDING.**

### D-08 — Tolerances, `s_f`, `r_min`, `τ_joint`, peak/`K`/`Q`
- **Structure — settle-now (`PROPOSAL`):** metrics and their form are fixed (v2 Part 4): `d_f^cell` (normalized Chebyshev = `max_c|Δ|/s_f`), `d_f^dist` (KS + quantile gaps), `d_f^agg` (area-mean gap + correlation `ρ_f`), `d_f^peak` (Chebyshev cell distance, top-`K=3` for multi-peak), `D_joint = ‖(μ_a−μ_b)/s‖₂`, quantile set `Q = {0.05,0.25,0.50,0.75,0.95}`, and the **no-concealment** rule.
- **Number-line defaults — `PROPOSAL`/`JUDGEMENT`, provisional only:**
  - `s_f` source = pilot median of interior `max|Δ|`; **`ε_floor`** = a documented positive guard (e.g. `1e-6`) to forbid `s_f = 0`; actual `s_f` **NEEDS-PILOT**.
  - `τ_f^cell` provisional starting point `= 0.10` (continuity with old `tol_field`, now on the fixed-`s_f` scale); **activation expected to bind** ⇒ may require a per-field value.
  - `r_min` provisional `= 0.95`; `τ_joint`, `τ_f^dist`, `τ_f^agg`, `τ_peak` — **no non-arbitrary value** exists pre-pilot.
- **Cannot be settled now:** every numeric tolerance is a function of the pilot's P-mismatch distributions ⇒ **NEEDS-PILOT**, with the final choices carrying a **JUDGEMENT** component (**UNRESOLVED** until then).
- **Status:** structure **SETTLE-NOW**; values **NEEDS-PILOT + JUDGEMENT** · **Approval: PENDING.**

### D-09 — `Δ_min`, `σ_pair`, `α`, power, `m`, multiplicity, `N_min`, `N_gen`
- **Settle-now (`PROPOSAL`):** `α = 0.05`; power `1−β = 0.80`; `m = 3` (D1/D2/D3); multiplicity policy = **Holm** across D1/D2/D3; planning formula `N_min ≈ ceil((z_{1−α′/2}+z_{1−β})²·σ_pair²/Δ_min²)` with `N_gen = ceil(N_min/q)` (v2 §9).
- **`Δ_min`:** **NEEDS-JUDGEMENT** — the minimum scientifically meaningful paired improvement is a scientific call; **no value proposed** (inventing one would be false precision).
- **`σ_pair`:** **NEEDS-PILOT** — must be estimated from the pilot effect distribution (with `X`, **only after** `L*` is frozen; pilot disjoint from confirmatory).
- **`N_min`, `N_gen`:** **DERIVED → UNRESOLVED** — computable only once `Δ_min`, `σ_pair`, `q` are fixed.
- **Status:** `α`/power/`m`/Holm **SETTLE-NOW**; `Δ_min` **JUDGEMENT**; `σ_pair` **NEEDS-PILOT**; `N_min`/`N_gen` **UNRESOLVED** · **Approval: PENDING.**

### D-10 — D3 probe definition
- **Settle-now structure (`PROPOSAL`):** probe applied **after** matching, **independently to both members**, with **byte-identical** inputs (machine-checked); **same pre-registered site set for both** (proposed: the contrast's shared source centroid(s)); magnitude proposed `= 0.037` (reuse `impulse_magnitude`); target = pre-registered probe-response field (proposed `ΔA`, `ΔM`) summarized by the **same frozen spatial aggregation** as the representation; evaluation on **previously unseen matched pairs**; probe-only determinism control.
- **`n_probe` (duration) and `h` (horizon):** **NEEDS-JUDGEMENT** — proposed starting points (e.g. `n_probe = 20` steps ≈ 5 s; `h = 100` steps ≈ 25 s) offered only as *illustrative*, **not frozen**.
- **Status:** structure **SETTLE-NOW**; `n_probe`/`h` **JUDGEMENT** · **Approval: PENDING.**

### D-11 — Primary D2 metric and D1 pair-level rule
- **Proposed D2 primary metric (`PROPOSAL`):** **paired accuracy gain** `Δ = acc(P∪X) − acc(P)`, consistent with the operational definition (v2 Part 2/6); **AUC reported as a pre-registered secondary** (more sensitive for small `n`, but not the primary). Rank-statistic alternative **declined** to keep the primary estimand identical to the stated definition.
- **Proposed D1 pair-level rule (`PROPOSAL`):** for the binary F1 contrast, a pair is **correct iff both members are correctly classified** (equivalently, the two members are assigned to their correct, distinct classes) — a clean `{0,1}` pair-level value; the general multiclass rule (mean of member correctness) is retained if `n_classes > 2`.
- **Status:** **SETTLE-NOW** · **Approval: PENDING.**

### D-12 — Timing-class reuse (secondary) and corrected partition
- **Proposed (`PROPOSAL`):** **no** timing-class use in the primary pipeline; if retained at all, only as a **secondary** objective, with a corrected partition that guarantees **all classes present in both validation and held-out**, **≥ 8 held-out per class**, machine-checked, else the track returns **INCONCLUSIVE** (never a silent `0.0`). Original N1-D timing result stays recorded unchanged.
- **Final inclusion:** **NEEDS-JUDGEMENT** (whether to keep it at all).
- **Status:** corrected-partition rule **SETTLE-NOW**; inclusion choice **JUDGEMENT** · **Approval: PENDING.**

---

## 3. Items that cannot be settled without pilot evidence (explicit list)

These are **pilot outputs** and are **deliberately left unfixed**. No experiment was run to obtain them:

- **`L*`** — the frozen tail length (D-07).
- **Pilot-generation set size** (D-07).
- **`s_f`** per field and the confirmed `ε_floor` (D-08).
- **`τ_f^cell`, `τ_f^dist`, `τ_f^agg`, `τ_peak`, `τ_joint`, `r_min`** (D-08).
- **`σ_pair`** and the pilot-confirmed `N_min` by simulation (D-09).
- **Matching yield `q`** (D-07/D-09) — estimated **P-only**, then used for `N_gen`.
- **Which of F2/F3/F4 survive** the analytical + pilot P-convergence gate (D-06).

> **Note.** Obtaining any of these requires running the pilot, which is **forbidden without separate, explicit authorization**. Consequently the frozen Stage 2 specification **cannot** be completed from this register alone.

---

## 4. Items requiring human scientific judgement (no evidence decides them)

- **`Δ_min`** — minimum scientifically meaningful improvement (D-09).
- **`n_probe`, `h`** — probe duration and observation horizon (D-10).
- **Whether timing-class recovery is retained at all** (D-12).
- **Final numeric tolerances** — the judgement component over and above the pilot distributions (D-08).

---

## 5. Genuinely unresolved items preserved (not invented, not assumed)

1. **Final contrast family set** (D-06) — pending pilot.
2. **`L*`, pilot size, `q`** (D-07) — pending pilot.
3. **All numeric tolerances and `s_f`** (D-08) — pending pilot + judgement.
4. **`Δ_min`, `σ_pair`, `N_min`, `N_gen`** (D-09) — judgement + pilot, then derived.
5. **`n_probe`, `h`** (D-10) — pending judgement.
6. **Timing-reuse inclusion** (D-12) — pending judgement.

**No value above has been assumed. Absence of a value is recorded as "unresolved", not as a zero, default, or approval.**

---

## 6. Recommended disposition (for the analyst's decision)

- **Ready to freeze now** (subject to approval): D-01, D-02, D-03, D-04, D-05; the *structural* parts of D-07, D-08, D-10; the `α`/power/`m`/Holm parts of D-09; D-11; the corrected-partition rule of D-12.
- **Must await the (separately authorized) pilot:** all of §3.
- **Must be decided by the analyst:** all of §4.

**No decision in this register is approved by this document.** Each requires an explicit sign-off.

---

## 7. What happens next (Stage 2 gating — NOT authorized here)

The frozen Stage 2 specification is a **separate deliverable**, produced only after:
1. the SETTLE-NOW items above are approved;
2. the JUDGEMENT items are supplied by the analyst;
3. the pilot is **separately authorized**, run, and its outputs (`L*`, `s_f`, tolerances, `q`, `σ_pair`, `N_min`, `N_gen`) recorded;
4. then all parameters frozen, and **implementation** authorized separately; **confirmatory execution** authorized separately thereafter.

---

## Final execution boundary

This document stops at delivery. It executes nothing, modifies no source code, writes no artifact other than this new register, and changes no Git state. `PHASE_N1D_REDESIGN_REPORT.md` (v1) and `PHASE_N1D_REDESIGN_REPORT_v2.md` (proposal) are preserved unchanged. No experiment was run; the pilot remains **unauthorized**.

*End of Part 14 decision review.*

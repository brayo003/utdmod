# PHASE N1-D — Part 14 Decision Sign-Off
## Closure of the Part 14 decision-review stage

> ## STATUS: **DECISION CLOSURE — SIGNED**
> **Settle-now decisions: APPROVED.** · **D-09 statistical controls: APPROVED** (including the specified
> partial decisions). · **Pilot design: READY FOR IMPLEMENTATION.** · **Pilot implementation: NOT OPENED.**
> · **Pilot execution: NOT AUTHORIZED.** · **Confirmatory N1-D: NOT AUTHORIZED.** ·
> **Numerical and scientific-judgement decisions: OPEN.**
>
> This record **closes the Part 14 decision-review stage without violating the register's delivery boundary**.
> It approves **only** the items listed in §1. It executes nothing, runs no experiment, changes no source
> code, writes no artifact other than this sign-off, and changes no Git state.
> `PHASE_N1D_REDESIGN_REPORT.md` (v1), `PHASE_N1D_REDESIGN_REPORT_v2.md` (proposal), and
> `PHASE_N1D_PART14_DECISION_REVIEW.md` (register) are **preserved unchanged**. The register's read-only
> claim remains true: no existing artifact was modified.

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Date:** 2026-12-08
**Document type:** DECISION CLOSURE (sign-off). Governs the subsequent pilot and confirmatory stages of the N1-D redesign.
**Governs:** `PHASE_N1D_REDESIGN_REPORT_v2.md` (Part 13/Part 14), `PHASE_N1D_PART14_DECISION_REVIEW.md`.
**Governing predecessors:** `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2) · `PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md` · register §1 (classification) and §6 (recommended disposition).
**Evidence classes:** `APPROVED` (signed here) · `PROVISIONAL` (recorded, explicitly **not frozen**) · `OPEN` (numerical / judgement / pilot-gated — preserved, not fixed).

---

## 1. Approved — settle-now decisions

Approved per the register's SETTLE-NOW classification (§1) and its recommended disposition (§6). Rule-level and structure-level decisions are approved; any specific number they contain remains governed by §2/§3.

| # | Decision | Disposition | Basis / note |
|---|---|---|---|
| D-01 | Matching blind to `X`; never loosened post-hoc | **APPROVED** (rule) | Fixes the old `n_valid = 0` defect. `P`-only view + interface boundary + unit test. |
| D-02 | Include `transport` in the matching fields `P` | **APPROVED** | N1-B: the only non-accumulator field carrying signal (`0.375 → 0.750`); S ≡ 0.5. |
| D-03 | Demote timing-class recovery to a secondary objective | **APPROVED** | `val 0.857 → held-out 0.0` is a partition/prior-shift artifact, not a clean negative. |
| D-04 | Condition-level inference; **ban** cell-level pseudoreplication and the defective narrow-CI procedure | **APPROVED** (rules a–d) | (a) pre-register `N_min` from power; (b) report CI width vs pair count; (c) forbid quoting a CI from `< N_min` pairs; (d) prefer a paired permutation test when `n` is small / near-degenerate. |
| D-05 | Corrected `extentE` / EWMA / timer retention language | **APPROVED** | `extentE` = cumulative **with saturation**; EWMA = exponentially decaying, **no strict horizon**; timers = contiguity of current interval. |
| D-08 | Matching-metric **structure** (mask, per-field normalization *form*, cellwise / distributional / aggregate / peak distances, joint rule, no-concealment, fixed alignment, order of operations, no post-hoc change) | **APPROVED** (structure only) | Numeric tolerances and `s_f` are **OPEN** (§3). |
| D-09 | Statistical controls: `α = 0.05`; power `1−β = 0.80`; `m = 3` (D1/D2/D3); multiplicity = **Holm**; planning formula `N_min ≈ ceil((z_{1−α′/2}+z_{1−β})²·σ_pair²/Δ_min²)`, `N_gen = ceil(N_min/q)` | **APPROVED** (partial) | `Δ_min` **OPEN** (judgement); `σ_pair` **OPEN** (pilot); `N_min`/`N_gen` **OPEN** (derived). |
| D-10 | D3 probe **structure** (post-match; independent to both members; byte-identical inputs, machine-checked; same pre-registered site set for both; documented magnitude; pre-registered target field(s) + same frozen spatial aggregation; evaluation on unseen pairs; probe-only determinism control) | **APPROVED** (structure only) | `n_probe` / `h` **OPEN** (judgement). |
| D-11 | Primary D2 metric = **paired accuracy gain** `Δ = acc(P∪X) − acc(P)`; **AUC secondary**; D1 pair-level rule = both members correct (binary); mean-of-members rule retained if `n_classes > 2` | **APPROVED** | Keeps the primary estimand identical to the stated operational definition. |
| D-12 | Corrected timing partition rule (all classes present in **both** validation and held-out; `≥ 8` held-out per class; machine-checked; else **INCONCLUSIVE**, never a silent `0.0`); original N1-D timing result stays recorded unchanged | **APPROVED** (rule only) | Inclusion choice is **OPEN** (§3). |

**Provisional (recorded, NOT frozen) — from the register's settle-now parts:** the candidate tail grid `L ∈ {25, 50, 75, 100, 125, 150, 200, 250, 300}` and the `q_target` default `= 0.30`. These are **APPROVED AS PROVISIONAL ONLY** and remain revisable in Stage 2 once the pilot reports actual P-convergence yields. They are **not** frozen here.

---

## 2. Gate status (authorization boundary)

| Stage | Status |
|---|---|
| Part 14 decision review | **CLOSED** (by this record) |
| Settle-now decisions | **APPROVED** |
| D-09 statistical controls | **APPROVED** (partial, as above) |
| Pilot design | **READY FOR IMPLEMENTATION** |
| Pilot implementation | **NOT OPENED** — requires a subsequent explicit authorization |
| Pilot execution | **NOT AUTHORIZED** |
| Stage 2 protocol freeze | **NOT AUTHORIZED** (depends on pilot outputs) |
| Confirmatory N1-D execution | **NOT AUTHORIZED** |
| N2 / N3 / receiver / PPO / MARL | **NOT AUTHORIZED** |

---

## 3. OPEN — numerical and scientific-judgement decisions (preserved, not fixed)

Not approved here; preserved exactly as unresolved. **No value is assumed; absence of a value is recorded as "open," not as a zero or default.**

Numerical (per the user's direction: do not freeze invented numerical parameters):
- `n_history_classes` specific value (`= 2`, F1-on-binary) — **PROVISIONAL, NOT FROZEN**.
- All numeric tolerances `τ_f^cell, τ_f^dist, τ_f^agg, τ_peak, τ_joint, r_min` — **OPEN**.
- Reference scale `s_f` per field and `ε_floor` — **OPEN**.
- `Δ_min` — **OPEN** (scientific judgement).
- Probe parameters `n_probe`, `h` — **OPEN** (scientific judgement).
- `L*` (frozen tail) — **OPEN**.
- Pilot-generation set size — **OPEN**.
- Matching yield `q` — **OPEN**.
- `σ_pair`, `N_min`, `N_gen` — **OPEN**.

Scientific-judgement:
- `Δ_min`; probe `n_probe` / `h`; final numeric tolerances; whether timing-class recovery is retained at all (D-12 inclusion).

Pilot-gated (register §3, preserved): `L*` · pilot size · `s_f`/`ε_floor` · all tolerances · `σ_pair`/`N_min` · `q` · which of F2/F3/F4 survive.

---

## 4. Effect of this sign-off and the next authorization

- This sign-off **closes the decision-review stage**. It approves the settle-now rules/structures and the partial D-09 statistical controls, and **nothing else**.
- The frozen **Stage 2 specification remains a separate deliverable**; it **cannot** be completed until the OPEN numerical/judgement values are supplied by the analyst **and** the pilot outputs (`L*`, `q`, `s_f`, tolerances, `σ_pair`, `N_min`, `N_gen`) are recorded.
- **A subsequent explicit authorization can open the pilot implementation stage.** Until then, the pilot design is READY FOR IMPLEMENTATION but implementation and execution remain not authorized.
- **Confirmatory N1-D execution** and any Stage 2 freeze require **separate, explicit authorization**, after the pilot.
- No substrate equation, coefficient, threshold, update-ordering, or production change is implied or permitted by this record.

---

## Final execution boundary

This document **stops at delivery**. It executes nothing, runs no experiment, modifies no source code, writes no artifact other than this new sign-off file, and changes no Git state. `PHASE_N1D_REDESIGN_REPORT.md` (v1), `PHASE_N1D_REDESIGN_REPORT_v2.md`, and `PHASE_N1D_PART14_DECISION_REVIEW.md` are preserved unchanged. The pilot remains **unauthorized**; confirmatory N1-D remains **unauthorized**.

*End of Part 14 decision sign-off.*

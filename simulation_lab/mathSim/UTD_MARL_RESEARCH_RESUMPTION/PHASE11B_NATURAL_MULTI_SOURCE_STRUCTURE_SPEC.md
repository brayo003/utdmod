# PHASE 11B — Natural Multi-Source Structure Generation
## Pre-Registered Experimental Protocol (N1 isolation)

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Status:** **PRE-REGISTERED — NOT EXECUTED.** This document is the frozen protocol. No experiment code has been written or run. Execution begins only after explicit owner authorization, and only within the resource boundary in Part 8.
**Depends on:** `PHASE11A_EXISTING_FIELD_CHARACTERIZATION_REPORT.md` (verdict: single-source complexity not observed; multi-source regime untested → recommendation A).
**Evidence class on execution:** LIVE OBSERVED. Authoritative source of logic remains the Java production substrate; the Python port is bit-identical to it (`0.000e+00` max Δ, Parts 1 of the findings report).

> **Pre-registration clause.** Every threshold, separation, amplitude, window and criterion below is fixed **before** execution. Adjusting any of them after seeing results invalidates the experiment and must be recorded as a new, separately-dated amendment — never a silent edit.

---

## Part 0 — Authorization and change control

| Field | Value |
|---|---|
| Protocol version | **1.1** (pre-registration; owner amendments A–E applied before execution — see Part 11) |
| Authorized by owner | **PENDING** (boundary approved; execution not yet authorized) |
| Scheme choice (owner) | **Concurrent primary + sequential control** |
| Execution state | **Not started** |
| Amendments | Pre-execution v1.1: A–E (see Part 11). Thresholds `tol_h`, `R²<0.90`, interior-row placement **retained provisionally**. |

Any change is an **additive amendment** with a new date; the original text is preserved.

---

## Part 1 — Objective

**Question.** Can normal UTD substrate dynamics **preserve multiple independently conditioned spatial traces**, rather than collapsing them into one dominant hotspot?

**Why this is the missing experiment.** Every existing dataset (Phase 11A, D1–D10) conditions a **single** site; across all producers the substrate produces exactly **one** local maximum. The substrate's behaviour under **two comparable, spatially separated sources** has therefore never been observed. This is an **N1** (spatial-arrangement / neighbourhood) question and is posed as an **isolated** N1 experiment.

**Two distinct hypotheses — reported separately (owner amendment).** These are related but are **not the same experimental outcome** and must never be conflated:

- **11B-1 — Structure preservation.** *Can the substrate preserve two independently generated spatial memory structures?* Operationalised by **AC1** (multiple peaks) and **AC3** (persistence). A PASS means ≥2 comparable, separated peaks coexist and persist (or the collapse null H0).
- **11B-2 — Neighbourhood non-redundancy.** *Does the neighbourhood contain information that cannot be recovered from local memory magnitude M?* Operationalised by **AC2**.

11B-1 can **PASS while 11B-2 FAILS** (two real peaks exist, but their neighbourhoods remain M-redundant). 11B-2 is only meaningful once 11B-1 holds. Each outcome is reported in its own verdict, never merged.

**Hypothesis (H1).** Two separated, independently conditioned sites produce **two comparable, distinct, persistent memory peaks** (11B-1) whose neighbourhood configuration is **not** recoverable from local memory magnitude alone (11B-2).
**Null (H0).** The two traces **collapse** into a single dominant hotspot (one local maximum), or any second peak carries no neighbourhood information beyond local M.

*Conceptual illustration only (not UTD data, not used in the protocol):* multivariate kernel-density estimation producing multi-modal structure — cited solely to frame "multiple separated density modes". No external data or method is imported into the experiment.

---

## Part 2 — Scope and isolation

1. **N1 only.** No joint-field (N2) and no temporal-history/accumulator (N3) operators are built, measured, or referenced in this experiment.
2. **N2 and N3 remain open.** A negative N1 result closes *only* the tested N1 pathway; it must **not** be reported or interpreted as evidence against N2 or N3.
3. **Producer-only.** Phase 11B is a generation-and-field-characterization experiment. **No receiver, no reward, no policy** is involved. Consequently there is **no reward modification** and no training.
4. **No interpreter.** N1-A … N1-F are **not** implemented, not prototyped, and not required. Interpreter work is a later, separately-gated phase.

---

## Part 3 — Fixed apparatus (unchanged production logic)

| Item | Pre-registered value | Note |
|---|---|---|
| Substrate | frozen `java_faithful_substrate.py` (5 fields A,M,D,B,S + 6 accumulators + transport) | **No equation/coefficient/threshold change** |
| Grid | **16×16** (primary). 4×4 kept as reference only, not compared as interchangeable | Phase-10/11A protocol |
| Impulse path | `FaithfulMARLEnv.step` → `ext[(x,y)] += impulse_magnitude` → `Grid.integrate` | **the only** permitted conditioning channel |
| `impulse_magnitude` | **0.037** (unchanged) | amplitude is varied by *effort*, never by this constant |
| Conditioning action | `HARVEST` at the agent's fixed site cell | identical to Phase 10 producer step |
| Coupling (readout) | **OFF** | no SCFR; field is observed raw |
| Determinism | fixed seeds; staged frozen-snapshot update | reproducible digest required |

**Integrity reductions (must PASS before any measurement is trusted):**
- **R-0 (port identity):** the frozen port reproduces the Java reference at `0.000e+00` (already established; re-asserted, not re-derived).
- **R-1 (single-source reduction — exact reproducibility terms, owner amendment C):** the two-agent runner with site B **inactive** must bit-match a *direct `n_agents=1`* run of the same fixed-site producer at site A. Exact comparison terms:
  - **seed** = 0;
  - **initial state** = fresh `env.reset()` on the default 16×16 world (resource = 100, substrate at initial);
  - **action schedule** = agent A `HARVEST` at site A on every step `t ∈ [0, T_c)`; agent B `REST` on every step `t ∈ [0, T_c)` (then rest phase, no impulses);
  - **timestep ordering** = exactly one `env.step` per timestep, both positions fixed, no movement, single-threaded;
  - **observation windows** = every `Δw = 25` steps, identical for both runs (16 windows);
  - **comparison metric** = max |Δ| over **all** cells, **all** windows, **all** state fields (A, M, D, B, S + the 6 accumulators + transport) == **0.0**.
  - **Explicitly not required:** bit-match against the Phase-10 *moving* (`_patrol`) producer — that schedule differs, so it is out of scope. R-1 targets runner determinism and the **absence of cross-agent contamination** only.
- **R-2 (no-op):** with **zero** impulses, the field must remain at the initial state (`max Δ = 0`) — establishes no hidden injection.
- If any reduction fails → **STOP, report, do not measure** (physical-validity gate, AC4).

---

## Part 4 — Pre-registered experiment matrix

All sites are **single cells**, placed on the **interior row y = 8** (≥4 cells from every boundary) to avoid the Phase-10 corner/edge artefact. Two agents condition two separated sites through the normal HARVEST path.

**Producer schedule (identical for every condition):**
- **Conditioning phase** `T_c = 300` steps — both agents HARVEST at their site every step ⇒ equal effort `E = 300` impulses per site.
- **Rest phase** `T_r = 100` steps — no impulses ⇒ observe decay/persistence.
- **Total** `T = 400` steps. **M-field dumped every `Δw = 25` steps ⇒ 16 windows** (formation + rest).

**Conditions (small, fixed set):**

| ID | Layout | Separation (Chebyshev, cells) | Sites | Amplitude | Role |
|---|---|---|---|---|---|
| **P1** | horizontal | **D = 4** | (6,8) & (10,8) | equal (E=300 each) | primary |
| **P2** | horizontal | **D = 6** | (5,8) & (11,8) | equal | primary |
| **P3** | horizontal | **D = 8** | (4,8) & (12,8) | equal | primary |
| **P4** | diagonal | **D = 6** | (5,5) & (11,11) | equal | orientation check |
| **C1** | horizontal | **D = 6** | (5,8) & (11,8) | equal | **sequential control** — A conditioned `[0,T_c)`, B conditioned `[T_c, 2·T_c)`, rest `[2·T_c, 2·T_c+T_r)`; **total T = 700 steps** |

- **Timeline (owner amendment D).** Concurrent runs P1–P4 use the same `T = T_c + T_r = 400` steps ⇒ **16 windows**. The sequential control **C1 is longer**: `T_c` (A only) + `T_c` (B only) + `T_r` (rest) = **700 steps** ⇒ **28 windows**. C1's window timeline is indexed to its own clock; it is **never** compared window-for-window against the concurrent runs — comparisons are made at matched *phases* (formation / coexistence / decay), defined per-condition.
- **Physical separation — report both metrics (owner amendment E).** Chebyshev distance controls the axis-aligned comparison, but the diagonal layout has a larger **Euclidean** separation; the orientation comparison (P4 vs P2) is therefore **not** a perfectly controlled distance comparison.

  | ID | Layout | Chebyshev | Euclidean |
  |---|---|---:|---:|
  | P1 | horizontal | 4 | 4.00 |
  | P2 / C1 | horizontal | 6 | 6.00 |
  | P3 | horizontal | 8 | 8.00 |
  | P4 | diagonal | 6 | 8.49 |

- **Amplitude set:** primary is **equal amplitude (1:1)**; the only amplitude variation is via **effort** and **concurrency/sequence**, never `impulse_magnitude`. A single-source reference already exists (Phase 10, D1) and is reused — no new single-source run.
- **Total new runs: 5** (P1–P4, C1). This is the *entire* two-source experiment.

---

## Part 5 — Measurement definitions (exact)

Let `M_w` be the memory field at window `w` (`w = 1…16`), `g = ∇M` the von-Neumann max-abs gradient (no wrap/pad; reproduces `Stencil.memoryGradient`).

| Symbol | Meaning | Value |
|---|---|---|
| `θ_trace` | trace-occupancy threshold | **1e-3** |
| `θ_occ` | plume-occupancy threshold | **1e-6** |
| `θ_peak` | minimum peak height | **1e-3** |
| `tol_M` | relative same-M tolerance | **0.05 · max(M_w)** |
| `tol_h` | minimum neighbourhood difference for a same-M pair | **max(0.10·mean(g over occ), 5e-3)** |
| `K_persist` | consecutive stable windows required | **4** |

**Measurements per window:**
1. **Peak set** — strict local maxima (≥ all in-grid Moore neighbours, M>θ_peak), sorted by height; report count, heights, locations.
2. **Comparability ratio** `r = min(peak_1, peak_2) / max(peak_1, peak_2)` for the two tallest peaks.
3. **Peak separation** — Chebyshev distance between the two tallest peaks.
4. **Saddle depth** — `saddle = min(M)` along the straight cell-path between the two peaks; with peak ratio `r`, `saddle_ratio = saddle / min(peak_1, peak_2)` (collapse diagnostic).
5. **Same-M / different-neighbourhood** — for all occupied cells (M>θ_occ): pairs with `|ΔM| ≤ tol_M`; count those with `|Δg| ≥ tol_h`; report `max|Δg|`.
6. **Redundancy** — Spearman(M,g) and R² of `g` on `rank(M)` (cubic) over occupied cells.
7. **Stability** — per-window Spearman of the occupied-cell M-vector vs the next window (persistence of arrangement).

---

## Part 6 — Pre-registered acceptance criteria

A criterion is **PASS** only if it holds as stated at the **final window** and, where required, across windows. Evidence must be reproducible.

| # | Criterion | PASS condition | Class if met |
|---|---|---|---|
| **AC1** | **Multiple peaks** | ≥2 strict local maxima with M>θ_peak, height ratio `r ≥ 0.5`, Chebyshev separation ≥2 cells, and `saddle_ratio ≤ 0.5` (a genuine valley between them). **Evaluated at *every* window**; the final-window PASS requirement is retained **in addition**. | observed |
| **AC2** | **Spatial non-redundancy** | ≥1 same-M pair within `tol_M` whose gradients differ by ≥ `tol_h`; **and** the fit `g ~ rank(M)` leaves a residual (R² < 0.90). Full robustness reporting required (Part 6a). | observed |
| **AC3** | **Persistence** | the 2-peak set (peak locations within ±1 cell, `r ≥ 0.5`, `saddle_ratio ≤ 0.5`) is stable across **≥ K_persist = 4** consecutive windows | observed |
| **AC4** | **Physical validity** | all conditioning via the HARVEST impulse path; `impulse_magnitude = 0.037` unchanged; substrate code unchanged; reductions R-0/R-1/R-2 PASS; no artificial field injection; deterministic digest reproduced | — |

**Reporting rule.** A failure of any of AC1–AC3 is reported **honestly as-is**. **No parameter tuning** to manufacture a positive. Any post-hoc change becomes a dated amendment and a **new** experiment.

---

## Part 6a — AC1 per-window reporting (owner amendment A)

AC1 is recorded at **every** window, never only at the final one, because a structure may form during conditioning and decay during rest, or two peaks may only separate during rest. For each condition, report the **peak set, comparability ratio `r`, saddle_ratio, and peak locations per window**, and summarise as three separate phase verdicts:

| Phase | Windows (concurrent P1–P4) | Windows (sequential C1) | What is reported |
|---|---|---|---|
| **Formation** | during conditioning `[0, T_c)` | A-formation `[0,T_c)`, B-formation `[T_c,2·T_c)` | whether a ≥2-peak set *emerges* |
| **Coexistence** | end of conditioning `~T_c` | `~2·T_c` | whether the 2-peak set is *simultaneously* present with `r≥0.5` |
| **Decay** | rest `[T_c, T)` | rest `[2·T_c, 2·T_c+T_r)` | whether the 2-peak set *survives* rest |

The **final-window** AC1 PASS remains required, but the three phase verdicts are reported separately and are never merged into a single scalar.

---

## Part 6b — AC2 robustness reporting (owner amendment B)

Gradient differences can arise from **position, boundary geometry, or numerical discretization** rather than from independent neighbourhood information. The `tol_h` threshold alone does **not** establish independent neighbourhood information, so every qualifying (and near-qualifying) same-M pair is reported with:

1. **count** of qualifying same-M pairs (and near-threshold pairs, `|Δg| ≥ 0.5·tol_h`);
2. **spatial locations** (coordinates) of each pair;
3. **source association** of each member cell (distance to site A vs site B, and to which conditioned plume it belongs);
4. **gradient difference** `|Δg|` for each pair;
5. **boundary-exclusion survival** — whether the qualifying pairs **persist after excluding boundary-adjacent cells** (any cell on the grid perimeter, or within 1 cell of a wall).

Additionally report the Spearman(M,g) and the `g ~ rank(M)` R² for each window, and the **fraction of `h` variance** not explained by a monotone function of M.

**Non-claim (mandatory wording).** Failure to find a qualifying same-M/different-neighbourhood pair is **not** proof that neighbourhood information does not exist; it may reflect the coarse grid, the single-plume geometry, or insufficient statistical power. The result is reported as *"not demonstrated in this configuration"*, never as *"redundancy proven."*

---

## Part 7 — Decision gate (pre-registered outcomes)

Two **separate** verdicts are emitted: **11B-1** (AC1 + AC3 — structure preservation) and **11B-2** (AC2 — neighbourhood non-redundancy). The table maps combined outcomes to actions.

| Observed | Interpretation | Next action |
|---|---|---|
| AC1–AC4 all PASS | **11B-1 PASS** and **11B-2 PASS**: structure preserved and non-redundant | Authorize the **single three-source confirmation** (separately gated) |
| **AC1 FAIL** (one peak / `r<0.5` / `saddle_ratio>0.5`) | Substrate **collapses** multi-source to one hotspot → **11B-1 FAIL** | **Precise negative for N1 accessibility**; do **not** tune; N2/N3 remain open |
| AC1 PASS, **AC2 FAIL** | Two peaks exist but neighbourhood is **redundant with local M** → **11B-1 PASS, 11B-2 FAIL** | Partial; record both verdicts; no tuning |
| AC1/AC2 PASS, **AC3 FAIL** | Structure is **transient**, not persistent → **11B-1 FAIL (persistence)** | Partial; record; no tuning |
| **AC4 FAIL** | Run **invalid** | STOP, diagnose the integrity failure, re-run only after the cause is fixed and documented |
| C1 (sequential) diverges from P2 (concurrent) | Concurrency is a governing factor | Report as a finding; does not by itself change AC outcomes for P1–P4 |

---

## Part 8 — Resource boundary (owner-set, binding)

- **≤ 5** producer runs (P1–P4, C1). **One** two-source experiment; **one** three-source confirmation **only if** the two-source result is successful; that confirmation is a **separate** gate.
- **Mandatory stop-and-report gate** after the two-source experiment. No automatic progression.
- **Prohibited:** large simulation campaign; interpreter development (N1-A…F); PPO/MARL training; reward modification; production substrate changes; artificial injection of hotspots/patterns; changing `impulse_magnitude`, coefficients, thresholds, gates or equations; Minecraft launch; Git state changes.
- Pre-registered set of separations {4,6,8} and orientations {horizontal, diagonal} is **small and fixed**; no exploratory sweeps.

---

## Part 9 — Non-negotiables

1. **Physical validity:** structures must arise only through normal impulse pathways under unchanged substrate equations.
2. **Honest negatives:** a collapse result is a first-class result. No tuning.
3. **No over-reading:** absence of a same-M/different-neighbourhood case on a coarse grid is not a proof of exact redundancy; presence of one is not proof of receiver usefulness (that would be a later phase).
4. **Isolation:** N2/N3 untouched and unclosed by any N1 outcome.
5. **Additivity:** no existing artifact is modified; all Phase-11B outputs are new files.

---

## Part 10 — Integrity, determinism, provenance

- All runs use the frozen port with fixed seeds; each condition emits a reproducible digest.
- The two-source producer must be a strict superset of the known single-source producer (R-1).
- Output artifact (on execution): `phase11b_multisource.json` + `phase11b_multisource.log`, written once at end-of-run (no partial checkpoint), containing per-window fields, peak sets, same-M pair statistics, and AC verdicts.
- This pre-registration is **preserved unmodified**; results are reported against it.

---

## Part 11 — Pre-execution amendments (v1.1, owner-directed)

Applied **before** any execution; the boundary and apparatus remain as approved. Traceable record:

| # | Amendment | Where applied |
|---|---|---|
| **A** | AC1 recorded at **every** window; final-window requirement retained; formation / coexistence / decay reported **separately**. | Part 6 (AC1 row), Part 6a |
| **B** | AC2 robustness reporting mandated (count, locations, source association, gradient differences, boundary-exclusion survival); explicit non-claim that absence ≠ proof of redundancy. | Part 6b |
| **C** | R-1 given **exact reproducibility terms** (seed, initial state, action schedule, timestep ordering, observation windows, comparison metric); Phase-10 moving-producer match explicitly excluded. | Part 3 |
| **D** | Sequential control **C1 timeline corrected to 700 steps** (28 windows) and explicitly distinguished from the 400-step concurrent runs. | Part 4 |
| **E** | Both **Chebyshev and Euclidean** separations reported; P4-vs-P2 orientation comparison flagged as not distance-controlled. | Part 4 |
| **Hyp** | Two hypotheses (**11B-1** structure preservation, **11B-2** neighbourhood non-redundancy) split into separate verdicts. | Part 1, Part 7 |

**Parameter decisions (owner):** `tol_h = max(0.10·mean(g), 0.005)` — **retained provisionally**; `R² < 0.90` — **retained provisionally**; interior-row placement — **retained**. **No threshold is changed after observing experimental data.**

**Additional confirmations accepted:** two-source concurrent primary; sequential secondary control; normal HARVEST pathway only; `impulse_magnitude = 0.037` unchanged; frozen 16×16; ≤5 runs; no artificial injection / coefficient fitting / substrate modification; separate authorization for three-source confirmation; N2/N3 untouched.

---

### Appendix — Symbol summary

`T_c`=300 (conditioning) · `T_r`=100 (rest) · concurrent `T`=400 (16 windows) · **sequential C1 `T`=700 (28 windows)** · `Δw`=25 · `E`=300 impulses/site · `θ_trace`=1e-3 · `θ_occ`=1e-6 · `θ_peak`=1e-3 · `tol_M`=0.05·max M · `tol_h`=max(0.10·ḡ, 5e-3) · `K_persist`=4 · separations D∈{4,6,8} (Chebyshev) · conditions P1–P4 + C1 · verdicts 11B-1 / 11B-2.

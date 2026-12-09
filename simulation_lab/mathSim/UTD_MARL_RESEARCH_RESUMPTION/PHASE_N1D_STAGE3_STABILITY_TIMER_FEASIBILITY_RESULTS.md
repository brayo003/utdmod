# N1-D STAGE 3 — STABILITY-TIMER INTERRUPTION FEASIBILITY PILOT — RESULTS

> ## STATUS: **EXPLORATORY FEASIBILITY RESULTS** — distributions + feasibility only.
> **Governing artifact (FROZEN):** [PHASE_N1D_STAGE2_STABILITY_TIMER_INTERRUPTION_PAIR_DESIGN.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1D_STAGE2_STABILITY_TIMER_INTERRUPTION_PAIR_DESIGN.md) (Rev 3.1).
> **Substrate:** frozen, unmodified — `java_faithful_substrate.py` sha256 `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5`.
> **Executor:** `run_n1d_stage3_timer_pilot.py` sha256 `3156b2aabee1256431f586a0d45a08a3e674513609295c7b0baa81d24db0a679`.
>
> This document reports **measured distributions and feasibility outcomes only**. It assigns **no**
> clean/confounded labels (§3.3.1), derives **no** `Δ_min` (separate Stage-5 input), runs **no**
> interpreter, and **does not** prove or disprove the temporal-information hypothesis. It is
> additive; no prior artifact was modified.

---

## 1. What was run

The Stage-3 pilot authorized by the owner (2026-12-09) executes the §9 interruption families on the
frozen substrate, using the §4.3 timing framework (`T = Q + I + R + C`) adapted to the **measured**
band build-up, and the §5.1 **frozen P-only matcher**.

- **Apparatus:** 16×16 grid, `dt = 0.25 s`, uniform 16×16 harvest at `IMPULSE = 0.037`, single
  interior probe cell `(8, 8)` for the C4 probe. Matching imported byte-identically from
  [run_n1d_pilot.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1d_pilot.py) (`p_only_match`, `provisional_pass`, `test_matcher_blindness`).
- **Regime anchors** (steps): `I-a T=700 C=200`, `II T=900 C=200`, `I-b T=1600 C=200`.
- **Families:** `B1` (burst reset) and `B2` (state reset), **separate**, never pooled (§9.3).
- **Experimental unit:** one independent schedule (§6). **34 schedules** → 68 member runs.
- **Execution:** `jobs=4` (all 4 cores), `imap_unordered`; wall time **1349.9 s**, **peak RSS 41 MB**
  (laptop-stable; no swap pressure).
- **Blindness guard (§5.1):** `{"matcher_blind_to_X": true, "x_fields_permuted_no_effect": true}`.
- **Determinism:** a schedule re-run twice produced **identical** member digests (`DET_CONT=True`,
  `DET_INT=True`).

**Measured band build-up.** With uniform harvest at `IMPULSE`, the stability band first holds once
`fieldDepth ≥ 0.05`, at **step ≈ 283 (70.8 s)**. The interruption therefore must sit **above** this
build-up (`Q ≥ 300`), else no accumulated timer exists to reset. This is why the §4.3 "`T < 480`"
corollary (which assumed qualification from step 0) is replaced here by the build-aware bound
`t_meas = T − build`.

---

## 2. Headline feasibility summary

| family | regime | n | **yield** | reset | band | **Pmatch** | tailOk | timer_diff min/med/max (s) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| B1 | I-a | 8 | **0.00** | 1.00 | 1.00 | **0.00** | 1.00 | 14.00 / 30.50 / 42.25 |
| B1 | II  | 5 | **0.00** | 1.00 | 0.80 | **0.00** | 1.00 | 24.50 / 61.50 / 70.75 |
| B1 | I-b | 4 | **0.00** | 1.00 | 1.00 | **0.00** | 1.00 | 9.00 / 15.75 / 17.25 |
| B2 | I-a | 8 | **0.00** | 1.00 | 1.00 | **0.00** | 1.00 | 16.50 / 39.75 / 45.25 |
| B2 | II  | 5 | **0.00** | 1.00 | 0.80 | **0.00** | 1.00 | 17.75 / 75.50 / 83.25 |
| B2 | I-b | 4 | **0.00** | 1.00 | 1.00 | **0.00** | 1.00 | 16.00 / 25.50 / 27.00 |

`yield` = fraction of schedules with `reset_fired ∧ band_ok ∧ P-matched ∧ tail_stable` (§6.1).
`Pmatch` uses the **provisional** matcher tolerances (`τ_cell=0.10`, `R_min=0.95`, `peak≤1.0`,
`joint≤0.10`) which are **not frozen** (they are pilot outputs).

**Reading:** the *reset* and *band* requirements are satisfied at essentially 100%. The sole cause of
zero yield is **P not matching**.

---

## 3. Reset verification (§2.1, §9) — **VERIFIED, not assumed**

Reset is recorded as an actual event (which conjunct fired, at which step, inside the window).

- **B1 (5-step checklist, §9.1):** `B1-1…B1-5` all true for **every** B1 schedule. The single-step
  burst raises `burstEwma` to `0.0407–0.0537` (crosses 0.04), the timer resets at the burst step
  **inside the interruption window**, `burstEwma` falls back below 0.04, and `A/M/D` conjuncts are
  restored at the start of the common tail.
- **B2 (analogue checklist, §9.2):** `B2-1…B2-3` all true for **every** B2 schedule. The drought
  drives `A < 0.08` (reset fires 31–68 steps into the window, all `in_interruption_window=True`),
  and conjuncts are restored.

No schedule required substitution or repair; failed-and-recorded schedules = 0.

---

## 4. Band sustainability (§4.4 OPEN risk, Q1) — **RESOLVED POSITIVE**

- `tail_stable = 1.00` for **all six** (family, regime) cells: the band held over the **entire**
  common tail for every member.
- `band_rate = 1.00` for **I-a** and **I-b**; `0.80` for **II** (one II member per family lands
  outside the intended crossing band — a placement margin issue, not a band failure).
- **Regime I-b is reachable**: with `T = 1600`, both members exceed `t_meas ≥ 300 s` (gate = 1).
  This directly answers the §4.4 open question — the band **can** be held ≥ 300 s at a site.

---

## 5. Timer retention (Claim A, §8.1) — **snapshot difference survives**

At measurement the two members carry **different** `stabilityTimerSeconds`, tail-stable, with no
subsequent reset: differences of **9.0–83.25 s** across regimes (table §2). This is a
**snapshot-level retention** of a timer contrast associated with the prior history — recorded as a
covariate distribution, **not** interpreted (no labeling, §3.3.1).

---

## 6. P-field convergence (Q2) — **NOT achieved; cause = level offset, not pattern**

`Pmatch = 0.00` and `yield = 0.00` in **all** regimes and **both** families.

**Attribution (median over each cell).** For **every** P field, the members' spatial patterns are
**identical** (`rho = 1.000`, `peak displacement = 0.00`). The failure is solely the **cellwise
normalized magnitude** `norm_cell = max|ΔP| / s_f` exceeding `τ_cell = 0.10`.

Pilot-derived scales `s_f` (median interior `max|ΔP|`, frozen matcher convention):
`activation=4.553e-3, memory=2.904e-2, fieldDepth=9.599e-3, baseline=1.523e-2, structuralResistance=2.425e-2, transport=1e-6`.

| family | regime | activation | memory | fieldDepth | baseline | structuralResistance | transport |
|---|---|---:|---:|---:|---:|---:|---:|
| B1 | I-a | **3.099** | 0.407 | 0.368 | 0.894 | **3.820** | 0.000 |
| B1 | II  | **3.300** | 0.532 | 0.508 | 0.992 | **3.885** | 0.000 |
| B1 | I-b | **9.918** | **3.984** | **5.126** | **3.875** | **10.070** | 0.000 |
| B2 | I-a | 0.605 | **1.063** | **1.050** | **1.205** | 0.000 | 0.000 |
| B2 | II  | 0.405 | **1.009** | **1.013** | 0.986 | 0.067 | 0.000 |
| B2 | I-b | 0.382 | 0.791 | **1.225** | 0.548 | 0.665 | 0.000 |

(`rho = 1.000`, `peak = 0.00` for all entries; bold = `norm_cell > 0.10`.)

**Interpretation.** The interruption leaves an identical *pattern* but a persistent **uniform level
offset** that does not decay under the band-preserving common tail. The offset is the binding
obstacle. Diagnostic trajectory (B2, `Q=300, I=50, T=700`): the `memory` offset rises to ~0.032 by
step 450 and is **flat** from 450→700, while `activation` decays only to ~0.003. The offset is a slow
mode whose **derivative is ~0** in the tail (§7), i.e. the two trajectories run **in parallel with a
fixed separation** — lengthening the tail does not close it within the stable regime.

**§12 classification.** Regime I pairs **cannot be generated**, and the cause is **P not matching**
(band reachable, reset fires). Per §12 this is recorded as a **feasibility failure** attributed to
P-matching — **not** as evidence about historical information, and the design is **not** extended to
rescue it (consistent with §12's "do not expand into additional accumulator investigations").

---

## 7. C4 short-probe (§3.5, Regime I-a) — **subsequent dynamics agree**

Median per-field `max|ΔṖ₁ − ΔṖ₂|` over the 60-step (15 s) identical continuation:

| family | A | M | D | B | S |
|---|---:|---:|---:|---:|---:|
| B1 | 6.70e-6 | 4.43e-5 | 1.49e-5 | 2.50e-5 | 1.07e-6 |
| B2 | 4.95e-6 | 1.00e-5 | 2.92e-6 | 2.03e-5 | 0.00 |

The derivatives agree to ~1e-5 while levels differ by ~1e-2–1e-1 — confirming the §6 picture: the
residual lives in a **near-zero-derivative slow mode**. (C4 residual ≠ §10 `Δt_crossing`; the
downstream probe was **not** run.)

---

## 8. Hidden-variable spreads (Q5; Stage-5 `τ_X` evidence)

Median absolute deviation across schedules (both members pooled), at measurement:

| family | regime | memoryTimer | **stabilityTimer** | burstEwma | activationExposure | flowExposure | extentE |
|---|---|---:|---:|---:|---:|---:|---:|
| B1 | I-a | 0.000e0 | **7.000e0** | 1.35e-12 | 1.875e-3 | 0.000e0 | 9.33e-5 |
| B1 | II  | 0.000e0 | **1.225e1** | 3.36e-15 | 2.307e-3 | 0.000e0 | 9.14e-5 |
| B1 | I-b | 0.000e0 | **4.500e0** | 0.000e0 | 3.176e-3 | 0.000e0 | 8.52e-5 |
| B2 | I-a | 0.000e0 | **8.250e0** | 1.80e-10 | 2.641e-3 | 0.000e0 | 1.87e-3 |
| B2 | II  | 0.000e0 | **8.875e0** | 8.11e-15 | 1.225e-3 | 0.000e0 | 1.83e-3 |
| B2 | I-b | 0.000e0 | **8.000e0** | 0.000e0 | 3.920e-4 | 0.000e0 | 1.71e-3 |

`stabilityTimerSeconds` dominates the spread; `memoryTimerSeconds` and `flowExposure` have **no**
contrast at measurement; `burstEwma` contrast has decayed to ~0 by the tail (τ ≈ 5 s);
`activationExposure`/`extentE` carry small residuals. **Distributions only** — no clean/confounded
labeling (§3.3.1).

---

## 9. Inventory divergence (Q8, §2.3) — **anomaly**

Per-site cumulative input difference, INT vs CONT:

- **B1: `|Δinv| = 0.0000` (exact).** The single-step burst re-delivers the window's input as a
  concentration, so **I-2 holds** — the intended **temporal** manipulation only (V-1).
- **B2: median `|Δinv| = 1.66–2.13`, max `2.59`** (≈ 6–10% of the 25.9-unit total). The drought
  **removes** the window's input rather than deferring it, so **I-2 does not hold for B2 as
  constructed**.

**This is a reportable deviation, not silently accepted:** under a strict reading of §2.3, B2's
construction violates the "constrained equal" inventory rule (I-2). It is recorded so that any B2
result is **not** attributed to the timer alone. (Whether a deferral variant could conserve B2's
inventory while still firing the `A<0.08` reset is a **design** question for the frozen §2.3 — it is
**not** resolved here.)

---

## 10. Open-question answers (Stage-3 scope only, §13)

| # | Question | Stage-3 result |
|---|---|---|
| Q1 | Band sustainable ≥120 s / ≥300 s? | **YES** — `tail_stable=1.0`; I-b (≥300 s) reachable |
| Q2 | Does the interruption reset the timer, and do members reconverge in P? | reset **YES**; P reconvergence **NO** (level offset) |
| Q3 | Do B1-1…5 / B2 checklists hold in sequence? | **YES** for both families, 100% |
| Q4 | Yield of structurally qualifying pairs (yield-vs-timer-diff)? | **0.00** across the observed timer-diff range; cause = P not matching |
| Q5 | Do other hidden variables co-vary enough to confound C3? | timer dominates; `burst`/`memTimer`/`flowExp` ~0, `aExp`/`extentE` small (distributions only) |
| Q6 | Gate-live or inert at measurement? | I-a/I-b: **inert** (both gates equal: 0 or 1); II: crossing (gate-live) |
| Q7 | Are `τ_X, F_X, ε_dyn` derivable from distributions? | distributions **provided**; derivation judgement deferred to Stage 5 |
| Q8 | Inventory (I-2) vs temporal (V-1) divergence across B1/B2? | B1 = 0 (conserving); **B2 non-conserving** (median 1.7–2.1) |

---

## 11. Anomalies and caveats

- **A-1 (principal):** P-match failure is a **uniform level offset** (`rho=1`, `peak=0`), not a
  pattern failure. Binding fields: **`structuralResistance` + `activation`** (B1),
  **`memory`/`fieldDepth`/`baseline`** (B2).
- **A-2:** B2 is **inventory-non-conserving** (§9; §2.3 I-2 deviation).
- **A-3:** `transport` residual is identically ~1e-6 (quiescent) — the matcher's quiescent guard
  applies; it is not a matchable field here.
- **A-4:** `memoryTimerSeconds` and `flowExposure` have **zero** contrast at measurement.
- **A-5:** "P not matching" is relative to the **provisional** matcher tolerances
  (`τ_cell=0.10`, `R_min=0.95`), which are not frozen. The raw per-field residuals (§6) are the
  defensible output; re-evaluation under any later-frozen tolerance can reuse them.
- **Caveats:** single frozen amplitude (`0.037`); uniform harvest; C4 probe limited to I-a; `B2`
  reset depth `I ≥ 35` forced by the measured `A`-decay rate; the §4.3 segment lengths were re-anchored
  to the measured build-up (§1). Determinism was confirmed by a two-run digest match (§1).

---

## 12. Artifacts (written next to the executor)

| File | Contents |
|---|---|
| `n1d_stage3_timer_pilot.json` | full summary, 34 schedules, per-row metrics, digests, matcher guard |
| `n1d_stage3_timer_pilot.log` | console transcript of the run |
| `n1d_stage3_timer_pilot_endpoints.npz` | P/X endpoint fields, shape `(34, 6, 16, 16)` each |

Reproduction: `python run_n1d_stage3_timer_pilot.py --regimes I-a,II,I-b --n-ia 8 --n-ii 5 --n-ib 4 --jobs 4`.

---

*End of Stage-3 feasibility results. Exploratory; distributions + feasibility only. Frozen substrate
and all prior artifacts unmodified.*

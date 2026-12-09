# PHASE 11B — Natural Multi-Source Structure Generation
## Execution Report (N1 isolation) — against pre-registered protocol v1.1

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Protocol (frozen, unmodified):** `PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_SPEC.md` (v1.1)
**Depends on:** `PHASE11A_EXISTING_FIELD_CHARACTERIZATION_REPORT.md` (recommendation A)
**Evidence class:** LIVE OBSERVED (deterministic; reproducible digests below)
**Artifacts produced (new files):** `scripts/run_phase11b_multisource.py`, `scripts/phase11b_multisource.json`, `scripts/phase11b_multisource.log`, this report.
**Run accounting:** 5 producer runs (P1–P4, C1) + 1 integrity-only determinism re-execution of P1 (identical trace; no new measurement).

> The pre-registration is preserved **unmodified**. Every threshold/geometry/amplitude and every acceptance criterion below was fixed **before** execution. No threshold was changed after observing data. No parameter fitting, no artificial injection, no substrate modification, no interpreter, no PPO/MARL, no Minecraft launch, no Git state change.

---

## Verdict summary (three INDEPENDENT verdicts — never merged)

| Verdict | Basis | Outcome |
|---|---|---|
| **11B-1 — Structure preservation** | AC1 (multiple peaks) + AC3 (persistence) | **PASS** |
| **11B-2 — Neighbourhood non-redundancy** | AC2 (same-M / different-neighbourhood) | **PASS** *(with a first-order amplitude qualification — Part 7)* |
| **AC4 — Physical validity** | R-0 / R-1 / R-2 + determinism + impulse unchanged | **PASS** |

A successful 11B-1 alongside a failed 11B-2 was a legitimate outcome; here **both met the pre-registered criteria**, but 11B-2's witness is confined to the low-amplitude plume skirt (reported honestly in Part 7). The two verdicts were computed and are reported **separately**.

**Decision-gate position (Part 7 of the spec):** the "**AC1–AC4 all PASS**" row maps to *"authorize the single three-source confirmation (separately gated)"*. That authorization is **NOT** taken here — execution ends at this report. Three-source confirmation, interpreters (N1-A…N1-F), PPO/MARL, reward modification and production changes remain **unauthorized**.

---

## Part 1 — Executive findings

1. **Two comparable, separated, persistent peaks form — for all four concurrent conditions (P1–P4).** From window 3 (t=75) onward the substrate holds **exactly two** local maxima, located **at the two conditioned sites**, with comparability ratio **r = 1.000**, a deep valley between them (**saddle_ratio ≈ 0.000–0.002**, criterion ≤ 0.5), and measured separation matching the pre-registered geometry (Chebyshev 4/6/8/6; Euclidean 4.00/6.00/8.00/**8.49** for the diagonal P4). The 2-peak set persists 14 consecutive windows (conditioning **and** rest). **11B-1 = PASS.**
2. **The substrate does NOT collapse multi-source input to a single hotspot.** At no window did P1–P4 reduce to one local maximum (post-onset).
3. **Spatial non-redundancy is present but confined to the low-amplitude plume skirt.** Every qualifying same-M/different-neighbourhood pair has at least one member with `M < 0.1·max(M)`; the M-field is bimodal (≈2 cells near-peak, ≈40 cells at ≲0.1·max, ~none between). `R²(g | cubic rank(M))` ≈ **0.76–0.82** (< 0.90) in every condition, i.e. the gradient is **not** fully recoverable from local M. **11B-2 = PASS by the pre-registered criterion**, with the qualification that the witness pairs are low-amplitude (Part 7).
4. **The sequential control (C1) also produces two peaks, but the earlier trace decays.** During B's conditioning the pre-existing A-peak decays (0.087 → 0.063) while B builds; final **r = 0.770** (vs 1.000 concurrent). Concurrency governs peak *comparability*, not peak *existence*. This is reported as a finding and does **not** alter the P1–P4 AC outcomes (spec Part 7).
5. **No integrity failure.** R-0, R-1, R-2 all PASS at `0.0`; the P1 digest reproduced exactly under re-execution.

---

## Part 2 — Integrity reductions (AC4) — all PASS before measurement

| Reduction | Definition | Result |
|---|---|---|
| **R-0** port identity | frozen port vs stored Java reference trajectories (`java_ref/out`), scenarios mining/sparse/stress/**stable** | **PASS** — overall max\|Δ\| = **0.0** (all four scenarios 0.0) |
| **R-1** single-source reduction | two-agent runner with site B inactive vs a direct `n_agents=1` fixed-site run at site A (seed 0, fresh reset, A=HARVEST on [0,T_c) then rest, B=REST always, one `env.step`/timestep, windows Δw=25, 16 windows) | **PASS** — max state-field Δ = **0.000e+00**, max resource Δ = **0.0**, over **49,152** field comparisons; no cross-agent contamination |
| **R-2** zero-impulse no-op | all-REST for 120 steps ⇒ field must stay at initial | **PASS** — max Δ from initial = **0.000e+00** |
| Determinism | re-execute P1 and compare digest | **IDENTICAL** — `1c30d73e31a9…` reproduced exactly |

`impulse_magnitude = 0.037` unchanged; conditioning exclusively via the HARVEST impulse path; **no artificial field injection**.

**AC4 = PASS.**

---

## Part 3 — Frozen apparatus and measured geometry

- Grid **16×16**; single-cell interior-row sites (`y=8`, or diagonal for P4); readout **OFF**.
- Conditioning `T_c = 300` steps, rest `T_r = 100`; concurrent `T = 400` (**16 windows**); sequential C1 `T = 700` (**28 windows**); dump stride `Δw = 25`; equal effort `E = 300` impulses/site.
- Thresholds: `θ_peak = 1e-3`, `θ_occ = 1e-6`, `tol_M = 0.05·max(M_w)`, `tol_h = max(0.10·mean(g over occ), 5e-3)`, `K_persist = 4`.

| ID | Layout | Sites | Chebyshev (theory/measured) | Euclidean (theory/measured) | peak_M |
|---|---|---|---|---|---|
| P1 | horizontal | (6,8)&(10,8) | 4 / **4** | 4.00 / **4.00** | 0.08738 |
| P2 | horizontal | (5,8)&(11,8) | 6 / **6** | 6.00 / **6.00** | 0.08699 |
| P3 | horizontal | (4,8)&(12,8) | 8 / **8** | 8.00 / **8.00** | 0.08698 |
| P4 | diagonal | (5,5)&(11,11) | 6 / **6** | 8.49 / **8.49** | 0.08697 |
| C1 | horizontal (sequential) | (5,8)&(11,8) | 6 / **6** | 6.00 / **6.00** | 0.08700 |

Peaks sit **exactly** at the conditioned sites for P1–P4. The P4-vs-P2 orientation comparison is flagged (spec amendment E) as **not distance-controlled** (Chebyshev equal, Euclidean differs: 8.49 vs 6.00).

---

## Part 4 — Per-condition results (P1–P4 concurrent, primary)

| ID | peaks (final) | r (final) | sep C/E | saddle_ratio (final) | AC1 windows | AC3 run | AC2 pairs | R²(g\|rank M) | Spearman(M,g) |
|---|---|---|---|---|---|---|---|---|---|
| P1 | 2 @ (6,8),(10,8) | 1.000 | 4 / 4.00 | 0.002 | 14 / 16 | 14 | 204 | 0.815 | 0.952 |
| P2 | 2 @ (5,8),(11,8) | 1.000 | 6 / 6.00 | 0.000 | 14 / 16 | 14 | 256 | 0.815 | 0.909 |
| P3 | 2 @ (4,8),(12,8) | 1.000 | 8 / 8.00 | 0.000 | 14 / 16 | 14 | 256 | 0.815 | 0.901 |
| P4 | 2 @ (5,5),(11,11) | 1.000 | 6 / 8.49 | 0.000 | 14 / 16 | 14 | 256 | 0.816 | 0.898 |

`n_occ` (M > 1e-6) at the final window: P1 = 39, P2 = 42, P3 = 42, P4 = 42 cells.

**AC1 (multiple peaks):** PASS at the final window **and** at 14 consecutive windows (w3–w16) for every concurrent condition. Onset at w3 (t=75).
**AC3 (persistence):** PASS — the 2-peak set (locations within ±1 cell, r ≥ 0.5, saddle_ratio ≤ 0.5) persists **14 consecutive windows** (≫ K_persist = 4), spanning the entire rest phase (peaks decay slightly, 0.087 → 0.082, but remain comparable).
**AC2 (non-redundancy):** PASS at the final window for all four (≥1 qualifying pair; R² < 0.90). See Part 7 for the qualification.

---

## Part 5 — Sequential control results (C1)

| Window band | Observed |
|---|---|
| A-formation [0,300) → w1–w12 | **1 peak** (only site A; site B not yet conditioned) |
| B-formation [300,600) → w13–w24 | B-peak appears at w15; r crosses 0.5 at **w19**; A-peak decays while B builds |
| Rest [600,700] → w25–w28 | 2 peaks coexist; **final r = 0.770**; saddle_ratio = 0.000; sep C/E = 6 / 6.00 |

- **AC1:** final-window PASS (`r = 0.770 ≥ 0.5`, sep 6 ≥ 2, saddle_ratio 0 ≤ 0.5); 10 qualifying windows.
- **AC3:** PASS — best consecutive stable windows = **5** (spec window w24–w28). *(The 5 rather than 10 reflects the conservative ordered-pairing rule: at w23 the two peaks swap magnitude order, so a strict "peak-1 stays peak-1" chain resets. This is a reporting artefact of the conservative rule, not a loss of structure.)*
- **AC2:** PASS — 160 qualifying pairs, R² = 0.760.

**Finding (spec Part 7 row: "C1 diverges from P2"):** sequential conditioning still yields two coexisting peaks, but the earlier trace **decays** under continued B-effort, so comparability (r = 0.770) is materially lower than the concurrent P2 (r = 1.000). **Concurrency is a governing factor for peak comparability, not for peak existence.** This does not change the P1–P4 AC outcomes.

---

## Part 6 — Formation / coexistence / decay (AC1 per-window, spec Part 6a)

Per pre-registered phase definitions (never merged into a scalar):

| Condition | Formation | Coexistence (~end of conditioning) | Decay (rest) |
|---|---|---|---|
| P1 | present (onset w3) | present (w12, r=1.000) | present (survives rest) |
| P2 | present | present (w12, r=1.000) | present |
| P3 | present | present (w12, r=1.000) | present |
| P4 | present | present (w12, r=1.000) | present |
| C1 | A-formation: **absent** (1 peak) · B-formation: **present** | present (w24, r=0.811) | present (final r=0.770) |

For P1–P4 the ≥2-peak set **emerges during conditioning, is simultaneously present at the end of conditioning, and survives the rest phase**. For C1 the second peak only exists once B is conditioned.

---

## Part 7 — AC2 robustness reporting (spec Part 6b) — required detail and the honest qualification

**Criterion (pre-registered):** ≥1 same-M pair within `tol_M` whose gradients differ by ≥ `tol_h`, **and** `R²(g | cubic rank(M)) < 0.90`.

**Result:** PASS in every condition (204–256 qualifying pairs concurrent; 160 sequential; `R²` = 0.76–0.82 < 0.90).

**Robustness fields (mandated):**

- **Count:** qualifying pairs per condition at the final window — P1 204, P2 256, P3 256, P4 256, C1 160; near-threshold pairs (`|Δg| ≥ 0.5·tol_h`) — P1 210, P2 256, P3 256, P4 256, C1 320.
- **Max gradient difference:** `max|Δg| ≈ 0.0783–0.0786` (≈ the peak height) in every condition.
- **Spatial locations / source association (examples, P1 final):** e.g. `[5,6]` (src A) ↔ `[10,7]` (src B), and `[5,6]` (src A) ↔ `[6,7]` (src A) — **both cross-plume and same-plume** witnesses occur (P1: 102 cross / 102 same; P2: 128 / 128; C1: 92 / 68).
- **Boundary-exclusion survival:** excludes nothing material — P1 204/204, P2 256/256, P4 256/256, C1 160/160 all have **both** members interior (≥2 cells from every wall); P3 232/256 interior. The witnesses are **not** a boundary-geometry artefact.
- **`h`-variance not explained by monotone M:** `1 − R²` ≈ 0.18–0.24.

**⚠ First-order qualification (reported as-is, per the non-over-reading rule).** The M-field is **bimodal**: ≈2 cells sit near the peak, ≈40 cells sit at ≲ 0.1·max(M), and almost nothing lies between. Consequently **every** qualifying pair has at least one member with `M < 0.1·max(M)` — for P2 and C1, **100 %** of qualifying pairs have both members < 0.1·max(M), and **no** qualifying pair exists with both members ≥ 0.1·max(M). The witness is consistently: a near-zero-M cell adjacent to a conditioned site (gradient ≈ peak ≈ 0.078) paired with a slightly-larger-M cell in a flatter neighbourhood (gradient ≈ 0). So the demonstrated non-redundancy is real and cross-plume, but it lives in the **low-amplitude plume skirt**, where the discrimination amounts to "is this near-zero-memory cell adjacent to a trace?" **Near the peaks themselves, local M remains locally sufficient** — no same-M/different-neighbourhood witness was found there.

**Mandatory non-claim (wording fixed by the spec):** the *presence* of a qualifying pair does not establish receiver usefulness (a later phase); and symmetrically, the low-amplitude confinement does not prove that high-amplitude neighbourhood information is absent — it is **"not demonstrated in this configuration."** Neither a coarse-grid effect nor insufficient statistical power can be excluded at high M.

---

## Part 8 — Reproducibility digests (SHA-256)

Digest = SHA-256 over all per-window M-fields (17-sig-digit round-trip) concatenated with the final full-state vector (A, M, D, B, S + 6 accumulators + transport, all 256 cells).

| Run | SHA-256 |
|---|---|
| P1 | `1c30d73e31a911b67568cc92fe6fba3add4ccbf17870398533cf98be19272920` |
| P2 | `ee67885d7ca5f30fd8f47ca8b14d2c40b97b4e7e83c26fa90ba14264fc163c98` |
| P3 | `665f720b62be9e1afb41cdf118105b0435d0ed0a44e4f762bf8df49e7b30a3aa` |
| P4 | `f681aaa3ad231fc7b7f7aa6468380f1ffe2906d891028860b3d63f5127f2f0b8` |
| C1 | `36c3dd06ea4329289c5526753bb7643748c655fa1d9f30581a627e0051e9d1b5` |
| P1 (re-execution) | `1c30d73e31a911b67568cc92fe6fba3add4ccbf17870398533cf98be19272920` — **identical** |

---

## Part 9 — Decision gate mapping and what remains unauthorized

| Gate row (spec Part 7) | Match | Action |
|---|---|---|
| AC1–AC4 all PASS | **matched** | Authorize the single three-source confirmation (**separately gated**) |
| C1 diverges from P2 | reported | Finding only; does not change P1–P4 outcomes |

**Execution ends here (mandatory stop-and-report).** The following remain **unauthorized** and untouched: the three-source confirmation; interpreters N1-A…N1-F; PPO/MARL training; reward modification; production substrate changes; `impulse_magnitude`/coefficient/threshold changes; Minecraft launch; Git state changes. **N2 and N3 remain open and are neither tested nor closed by this N1 result.**

---

## Part 10 — Limitations and non-negotiables honoured

1. **Simulation-only.** All evidence is from the zero-divergence Python port (R-0 re-asserted at 0.0 against stored Java reference trajectories). No live Minecraft run was performed (forbidden).
2. **No receiver.** 11B is generation-and-characterisation only; a structure existing in the substrate is **not** evidence of task utility (that is a later, separately-gated phase).
3. **AC2 amplitude confinement** (Part 7) is the principal caveat; it is reported, not tuned around.
4. **Peak-pairing convention (AC3):** the ordered top-two rule is conservative; a magnitude crossover resets the persistence chain (relevant only to C1's run-length, not to its final-window PASS).
5. **Honest negatives preserved:** no threshold was changed after observing data; the pre-registration is unmodified; all Phase-11B outputs are new files.

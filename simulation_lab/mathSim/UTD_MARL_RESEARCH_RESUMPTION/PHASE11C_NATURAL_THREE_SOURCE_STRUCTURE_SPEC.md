# PHASE 11C — Natural Three-Source Structure Confirmation
## Pre-Registered Experimental Protocol (N1 isolation)

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Status:** **PRE-REGISTERED — NOT EXECUTED.** This document is the frozen protocol. No experiment code has been written or run. Execution begins only after explicit owner authorization, and only within the boundary in Part 11.
**Depends on:**
- `PHASE11A_EXISTING_FIELD_CHARACTERIZATION_REPORT.md`
- `PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_SPEC.md` (v1.1, frozen — **not** modified by this document)
- `PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_REPORT.md`
**Evidence class on execution:** LIVE OBSERVED (frozen Python port of the Java production substrate; the port is bit-identical to the Java reference at `0.000e+00` max Δ).

> **Pre-registration clause.** Every threshold, separation, amplitude, window and criterion below is fixed **before** execution. Adjusting any of them after seeing results invalidates the experiment and must be recorded as a new, separately-dated amendment — never a silent edit. **No threshold is changed after observing experimental data.**

---

## Part 0 — Authorization and change control

| Field | Value |
|---|---|
| Protocol version | **1.0** (pre-registration) |
| Authorized by owner | **PENDING** (execution not yet authorized) |
| Execution state | **Not started** |
| Predecessor | Phase 11B v1.1 — 11B-1 PASS, 11B-2 PASS (with low-amplitude qualification), AC4 PASS |
| New code required | **Yes** — one new runner `scripts/run_phase11c_threesource.py` (see Part 12 / Part 13). It reuses the frozen substrate unmodified. |
| Amendments | **Amendment A** (owner review, pre-execution): reporting clarification only — *spatial association* vs *causal attribution* (see Part 8a). No configuration, threshold, or schedule change. |

Any change is an **additive amendment** with a new date; the original text is preserved.

---

## Part 1 — Objective and hypotheses

**Question.** Can the frozen UTD substrate form and preserve **three** spatially separated memory structures through its existing, **normal HARVEST conditioning pathway** — without changing the substrate, coefficients, conditioning pathway, thresholds, transport rules, field equations, or update ordering?

This is a **confirmation** experiment. It follows Phase 11B, which reported that **two** concurrently conditioned sources produced **two** persistent, spatially separated memory peaks. Phase 11C tests exactly one structural next step: whether the same apparatus supports **three**.

**Hypotheses (reported as separate verdicts — never merged):**

- **11C-1 — Three-source structural formation.** Three concurrently conditioned, equal-effort sources on the frozen 16×16 substrate produce **three** comparable, spatially separated, source-associated memory peaks. Operationalised by **AC1 + AC2 + AC3**.
- **11C-2 — Three-source structural persistence.** The three-peak configuration persists across **≥ K_persist** consecutive observation windows under a label-invariant peak-matching rule, including the rest period. Operationalised by **AC4**.
- **11C-3 — Neighbourhood non-redundancy (secondary / exploratory).** Whether same-M / different-neighbourhood witnesses exist, and at which amplitude band. Reported separately (Part 8), **never** merged with 11C-1/11C-2, and **never** used to invalidate a successful structural result.
- **AC5 — Implementation and physical validity.** Mandatory precondition for trusting any of the above.

**H1.** Three separated, independently conditioned sites produce three comparable, distinct, persistent, source-associated memory peaks (11C-1, 11C-2).
**H0.** The three traces collapse into fewer than three identifiable peaks (merging, dominance, or a single broad plateau).

---

## Part 2 — Scope and isolation

1. **N1 only.** No joint-field (N2), no temporal-history/accumulator (N3), no interpreter (N1-A…N1-F) work is built, measured, prototyped, or referenced.
2. **Producer-only.** No receiver, no reward, no policy, no PPO/MARL, no training.
3. **Three-source is the ceiling of this phase.** Four-source and higher are **out of scope**. A successful Phase 11C result establishes a bounded three-source capability **only**, and is **not** authorization for any subsequent phase.
4. **Confirmation, not expansion.** This phase must not be widened into a source-count sweep, an orientation study, or a parameter study. Exactly one primary three-source configuration is authorized for execution.

---

## Part 3 — Frozen apparatus (unchanged production logic)

| Item | Pre-registered value | Note |
|---|---|---|
| Substrate | frozen `java_faithful_substrate.py` (5 fields A,M,D,B,S + 6 accumulators + transport) | **No equation/coefficient/threshold change** |
| Grid | **16×16** (primary); interior row `y=8` | Phase-10/11A/11B protocol |
| Impulse path | `FaithfulMARLEnv.step` → `ext[(x,y)] += impulse_magnitude` and `ext_blocks[(x,y)] += 1.0` → `Grid.integrate` | **the only** permitted conditioning channel |
| `impulse_magnitude` | **0.037** (unchanged) | amplitude is varied by *effort*, never by this constant |
| Conditioning action | `HARVEST` at each agent's fixed site cell | identical to the Phase 10/11B producer step |
| Coupling (readout) | **OFF** | no SCFR; the field is observed raw (preserves the Phase 11B configuration) |
| Determinism | fixed seed (`seed=0`); staged frozen-snapshot update | reproducible digest required |
| Number of agents | **3** (one per fixed source) | `Phase10SCFREnv(..., n_agents=3)` with `env.pos` overridden to the three site cells |

**Frozen identity.** The simulation substrate is the Python port, not live Minecraft. It is asserted against the stored Java reference trajectories (R-0). R-0 is a **port-identity** re-assertion and is **not** live-Minecraft validation.

---

## Part 4 — Preregistered primary configuration

### 4.1 Source coordinates (single primary configuration)

| Source | Coordinate `(x, y)` | Role |
|---|---|---|
| **A** | **(4, 8)** | left |
| **B** | **(8, 8)** | centre |
| **C** | **(12, 8)** | right |

Three concurrent fixed sources, all on the interior row `y=8`, collinear and **symmetric about column `x=8`** (A and C are ±4 columns from B).

### 4.2 Geometry (exact)

| Pair | Δx | Δy | Chebyshev | Euclidean |
|---|---|---|---|---|
| A–B ((4,8)-(8,8)) | 4 | 0 | **4** | **4.00** |
| B–C ((8,8)-(12,8)) | 4 | 0 | **4** | **4.00** |
| A–C ((4,8)-(12,8)) | 8 | 0 | **8** | **8.00** |

- **Minimum pairwise separation:** Chebyshev 4 / Euclidean 4.00 (the A–B and B–C pairs).
- **Maximum pairwise separation:** Chebyshev 8 / Euclidean 8.00 (the A–C pair).
- **This configuration is isoceles-collinear, not equilateral.** The two adjacent separations (4.00/4.00) are **not** geometrically equivalent to the outer separation (8.00/8.00); they are reported separately and must not be described as equivalent.
- **Centre of mass** = (8, 8).

### 4.3 Rationale for these coordinates (chosen from the frozen 11B *design*, not from 11C results)

1. **Minimum validated distinguishable separation.** Phase 11B tested separations `D ∈ {4, 6, 8}` (Chebyshev) and validated that `D=4` (P1: (6,8)&(10,8)) yields two **distinct** peaks with `saddle_ratio ≈ 0.002`. `D=3` was **never** tested. Choosing adjacent separation 4 therefore uses the smallest separation **already validated** as distinguishable, and does not rely on an untested value.
2. **Symmetric / near-symmetric.** The triple is symmetric about `x=8`.
3. **Boundary-effect minimisation.** All three cells lie on the interior row `y=8` (7–8 cells from the horizontal walls) and satisfy the Phase 11B interior test `2 ≤ x ≤ W−3 = 13`, `2 ≤ y ≤ H−3 = 13`. Column margins: A is 4 cells from the left wall (`x=0`), C is 3 cells from the right wall (`x=15`); this 1-cell residual asymmetry is stated explicitly and is the smallest achievable for an integer triple symmetric about `x=8` on a width-16 grid.
4. **Comparability with Phase 11B.** The outer endpoints reuse Phase 11B's P3 x-positions (`x ∈ {4, 12}`) on the same interior row; the centre source is the natural midpoint. The apparatus (grid, impulse, HARVEST pathway, readout OFF, schedule) is identical to Phase 11B.

### 4.4 Rejected alternatives (recorded, not executed)

| Alternative | Min pair sep (Cheb) | Why rejected |
|---|---|---|
| (5,8),(8,8),(11,8) | 3 | Adjacent separation 3 was never validated as distinguishable; risks plume merging ⇒ false FAIL. |
| (4,8),(8,8),(12,8) **vertical** | 4 | Preserves 11B comparability less well (11B used row `y=8`); horizontal arrangement mirrors the established interior-row method. |
| Equilateral triangle, e.g. (8,4),(4,11),(12,11) | 7 (Cheb) | Near-boundary rows/columns amplify boundary effects; Euclidean separations dominate Chebyshev; less comparable to 11B. |
| (3,8),(8,8),(13,8) | 5 | Larger separation but pushes A/C to 3/2 cells from the physical walls — more boundary effect, not less. |

---

## Part 5 — Schedule (baseline = Phase 11B, unchanged)

| Parameter | Pre-registered value |
|---|---|
| Conditioning phase `T_c` | **300** steps (all three sources HARVEST simultaneously, every step) |
| Rest phase `T_r` | **100** steps (all three agents REST) |
| Total `T` | **400** steps |
| Observation stride `Δw` | **25** steps |
| Observation windows | **16** (M-field dumped at steps 25, 50, …, 400) |
| Conditioning effort | **E = 300 impulses per source** (equal; no source receives more) |
| Impulse magnitude | **0.037** (unchanged) |

Action schedule (per step `i`):

```
0 ≤ i < 300 :  [HARVEST, HARVEST, HARVEST]   (agents at A, B, C respectively)
300 ≤ i < 400 : [REST, REST, REST]
```

**Gate (§5 discrepancy check).** If the inspected Phase 11B implementation is found *not* to have applied these settings as described, execution must **stop and report the discrepancy** rather than silently adapt. (Inspection finding: the 11B runner applies `T_c=300`, `T_r=100`, `Δw=25`, `impulse=0.037`, equal effort = 300/site exactly as specified — see the accompanying inspection report.)

---

## Part 6 — Metrics and precise definitions

All per-window metrics below are computed at **every** observation window (never reduced to a single final-window statistic). Peak matching across windows must be **label-invariant** (see Part 7, AC4).

**Definitions (reusing the frozen Phase 11B operators and threshold constants):**

1. **Strict local maximum (peak).** Cell with `M > θ_peak` whose value is `≥` all its in-grid Moore neighbours (no wrap, no padding). Ties (co-maximal plateau cells) are retained by the detector and must be flagged; the saddle criterion (below) is what distinguishes a genuine peak from a plateau.
2. **Peak magnitude** — the `M` value at a qualifying maximum.
3. **Pairwise comparability ratio** `r_ij = min(M_i, M_j) / max(M_i, M_j)` for each of the three peak pairs `(A-B, B-C, A-C)`. Note `r_ij ∈ (0, 1]`.
4. **Pairwise Chebyshev distance** between peaks `i, j`: `max(|Δx|, |Δy|)`.
5. **Pairwise Euclidean distance** between peaks `i, j`: `hypot(Δx, Δy)`.
6. **Saddle** between peaks `i, j`: the **minimum** `M` along the integer Bresenham cell path joining the two peak cells.
7. **Saddle-depth ratio** `s_ij = saddle_ij / min(M_i, M_j)`.
8. **Source association.** Each peak is assigned to the **nearest** of the three source cells (Euclidean). AC1 requires a **bijective** nearest-source assignment: the three peaks map to the three distinct sources (no two peaks to the same source). This uses only nearest-neighbour geometry — **no new numeric threshold**.
9. **Peak matching across windows (label-invariant).** Between consecutive windows, peaks are paired by a **minimum-total-distance assignment** over the three peak cells (smallest sum of Chebyshev distances among all bijections; Hungarian/brute-force over ≤3×3). If the cardinality differs, unmatched peaks are declared "appeared/disappeared". Magnitude-order is **not** used for identity.
10. **Neighbourhood gradient** `h_c = |∇M|_c` — max over in-grid von-Neumann neighbours `|nM − M_c|`, per `Stencil.memoryGradient`.
11. **Same-M / different-neighbourhood pair** (Part 8) — for occupied cells (`M > θ_occ`), a pair with `|ΔM| ≤ tol_M`; **qualifying** if additionally `|Δh| ≥ tol_h`.

**Per-window reported table (mandatory):** number of strict local maxima `> θ_peak`; coordinates and magnitudes of **all** qualifying maxima; all three pairwise magnitude ratios; all three pairwise Chebyshev distances; all three pairwise Euclidean distances; all three pairwise saddles; all three saddle-depth ratios; each peak's nearest source and distance to each source; the bijective assignment status; whether the three peaks remain distinct during rest.

---

## Part 7 — Acceptance criteria

Thresholds are the **frozen Phase 11B values** (Part 9 table), applied to the three-peak setting. No new thresholds are introduced; where the 11B criterion was intrinsically two-peak (comparability, saddle), it is extended to **all three pairwise comparisons** — this is a mechanical generalisation of the same threshold, not a new threshold.

| ID | Criterion | Definition | Verdict it feeds |
|---|---|---|---|
| **AC1** | **Three-peak formation** | At least **three** strict local maxima simultaneously satisfy `M > θ_peak`; each peak is spatially associated with a **distinct** one of the three conditioned sources (bijective nearest-source assignment, §6.8). | 11C-1 |
| **AC2** | **Three-peak comparability** | **All three** pairwise ratios satisfy `r_ij ≥ 0.5`. Report all three pairwise ratios. A configuration with two strong peaks and a negligible third **fails** (it is not three-source preservation). | 11C-1 |
| **AC3** | **Spatial separation** | **All three** pairwise peaks satisfy Chebyshev separation `≥ 2` **and** `saddle_ratio ≤ 0.5` (a genuine valley between each pair). A single broad plateau or one connected peak counted three times **fails**. | 11C-1 |
| **AC4** | **Persistence** | Under **label-invariant** matching (§6.9), a three-peak set with `r_ij ≥ 0.5` and `saddle_ratio ≤ 0.5` for all pairs, with matched peak locations within **±1** cell across windows, is stable for **≥ K_persist = 4** consecutive windows. Report the number of consecutive qualifying windows and whether persistence includes the rest period. | 11C-2 |
| **AC5** | **Physical / implementation validity** | All integrity gates PASS (Part 9: R-0, R-1, R-2, R-3); all conditioning via the HARVEST impulse path; `impulse_magnitude = 0.037` unchanged; no direct memory-field injection; substrate code, coefficients, thresholds, transport and update ordering unchanged; deterministic digest reproduced. | AC5 |

**Verdict aggregation (Part 11 of the execution prompt):**

| Verdict | Source | Scale |
|---|---|---|
| Three-source structural formation | AC1 ∧ AC2 ∧ AC3 | PASS / FAIL / INCONCLUSIVE |
| Three-source structural persistence | AC4 | PASS / FAIL / INCONCLUSIVE |
| Neighbourhood non-redundancy | Part 8 | PASS / FAIL / INCONCLUSIVE (with amplitude qualification) |
| Implementation and physical validity | AC5 | PASS / FAIL |

**INCONCLUSIVE** is reserved for cases where a criterion cannot be evaluated without ambiguity (e.g., peak cardinality is unstable in a way that neither clearly passes nor clearly fails). It must be justified explicitly; it is not a soft-fail.

**Reporting rule.** A failure of any criterion is reported **honestly as-is**. **No parameter tuning** to manufacture a positive. Any post-hoc change becomes a dated amendment and a **new** experiment.

---

## Part 8 — Neighbourhood non-redundancy (separate exploratory analysis)

This analysis is **secondary** and **not merged** with the structural verdict. A failure to demonstrate high-amplitude neighbourhood non-redundancy does **not** invalidate a successful three-peak structural result.

**Thresholds unchanged from 11B:** `tol_M = 0.05·max(M_w)`; `tol_h = max(0.10·mean(h over occupied), 5e-3)`; residual criterion `R² < 0.90`.

**Amplitude bands (reported distinctly, never conflated):**

| Band | Definition |
|---|---|
| Low-amplitude (plume skirt) | both pair members `< 0.1 · max(M_w)` |
| Intermediate-amplitude | one or both members in `[0.1, 0.5) · max(M_w)` |
| High-amplitude | both pair members `≥ 0.5 · max(M_w)` |
| No qualifying witness | zero qualifying pairs |

**Reported items:**
1. Number of qualifying same-M/different-neighbourhood pairs (and near-threshold pairs, `|Δh| ≥ 0.5·tol_h`).
2. Locations of each member.
3. Whether each member is **inside or outside** the conditioned-source neighbourhood (nearest of the three sources; report distance to each).
4. Memory magnitude of both members.
5. Gradient difference `|Δh|`.
6. Whether both cells are **interior** (`2 ≤ x ≤ 13`, `2 ≤ y ≤ 13`).
7. Whether both cells are **high-amplitude** (both `≥ 0.5 · max M`).
8. **Cubic `rank(M)` regression `R²`** (`g ~ rank(M)`, deg 3) — same implementation as Phase 11B.
9. Results **after excluding boundary-adjacent cells** (the `both_interior` subset).

**Explicit non-claim.** A low-amplitude witness must **not** be described as evidence of high-amplitude neighbourhood encoding. Phase 11B's qualifying witnesses were concentrated in the plume skirt; Phase 11C preserves that distinction.

---

## Part 8a — Reporting clarification: spatial association vs causal attribution (Amendment A)

The AC1 source-association rule (Part 6.8) assigns each detected peak to its **nearest** conditioned source. This establishes **geometric correspondence only**. It does **not**, by itself, prove that the assigned source *caused* that peak. The report must keep these two claims strictly separate:

| Claim | Definition | Established by Phase 11C? |
|---|---|---|
| **Spatial association** | Each peak is nearest to a **different** one of the three conditioned sources (bijective nearest-source assignment). | **Yes** — this is what AC1 measures. |
| **Causal attribution** | The corresponding source actually **produced** that peak (rather than the peak arising from transport, overlap, or another source). | **No** — not established by nearest-source assignment alone. Requires additional controls (e.g., per-source ablation, ordered conditioning, or transport-tracing) that are **out of scope** for this phase. |

**Rules for the report:**
1. Report the bijective nearest-source result as **spatial association**, explicitly labelled as such.
2. Do **not** state or imply that a peak was *causally* produced by its nearest source. Where causal language is unavoidable, state that causal attribution is **not established** by this experiment.
3. **Do not add extra experimental runs** merely to strengthen causal attribution. Causal attribution is deferred to a later, separately-authorised phase.
4. Phase 11B already provides a *design-level* plausibility argument for per-source production (each site physically received its own equal impulse stream); Phase 11C may cite that as context but must still label the AC1 result as **spatial association**, not proof of causation.

This amendment changes **reporting/interpretation only**. Configuration, coordinates, thresholds, schedule, and acceptance criteria are unchanged.

---

## Part 9 — Integrity and reproducibility gates

Executed **before** interpreting any measurement. Threshold constants: `θ_trace = 1e-3`, `θ_occ = 1e-6`, `θ_peak = 1e-3`, `tol_M = 0.05·max(M_w)`, `tol_h = max(0.10·mean(h over occ), 5e-3)` (`tol_h_floor = 5e-3`), `K_persist = 4`.

**R-0 — Java-reference parity.** Verify the frozen Python substrate against the stored Java reference trajectories using the **established Phase 11B method** (`compare_parity.py` vs `scripts/java_ref/out/java_traj_{mining,sparse,stress,stable}.csv` and `py_traj_*.csv`). Report: reference datasets used; fields compared; number of comparisons; maximum absolute difference; any mismatch. **Explicitly not live-Minecraft validation.**

**R-1 — Single-source reduction.** Demonstrate that the three-source runner reduces to the established single-source behaviour when **two** sources are inactive. Use the same reset, seed (`seed=0`), action schedule, step ordering and observation intervals as the Phase 11B integrity check. Compare **complete relevant field trajectories** (all cells × all state fields at matched windows), not only final values; maximum absolute difference must be `0.0`.

**R-2 — Zero-impulse invariance.** With **zero** impulses (all three agents REST) the substrate must remain at its initial state under the same conditions used in Phase 11B (`120` steps). Maximum delta from initial must be `0.0`.

**R-3 — Determinism.** Repeat the **primary three-source run exactly once** as an **integrity-only** re-execution. Compare complete trace outputs and SHA-256 digests; they must be identical. The re-execution must **not** be treated as an additional independent experimental configuration.

**Gate.** Any integrity failure means the structural result is **not accepted**: **STOP** and report.

---

## Part 10 — Failure and stop conditions

1. **Integrity failure** (any of R-0…R-3) → stop, report, do not interpret measurements.
2. **§5 schedule discrepancy** — if the Phase 11B implementation is found to have applied settings other than those described, stop and report before adapting.
3. **Unexpected code/data modification appears necessary** → **stop and report the requirement; do not implement it.**
4. **AC5 FAIL** → the run is invalid; stop and report; re-run only after the cause is fixed and documented.
5. **Successful result is not authorization** for any subsequent phase (interpreters, receivers, four-source, Minecraft, production).

---

## Part 11 — Resource limits

| Limit | Value |
|---|---|
| Primary three-source runs | **1** (concurrent, `T=400`) |
| Deterministic integrity-only re-executions | **1** |
| Integrity reductions | R-0 (file comparison), R-1 (2 × 400-step env executions), R-2 (1 × 120-step env execution) |
| Total env executions | **5** (primary + R-1 pair + R-2 + determinism re-exec) |
| Additional configurations / source-count sweeps | **0** (forbidden) |
| Peak RAM target | keep below ~200 MB; monitor RAM and CPU |
| Grid | 16×16 |

Resource monitoring (RAM/CPU) is performed for the duration; a hard abort is triggered if the machine shows memory pressure.

---

## Part 12 — Authorization boundary

**Authorized work (after separate, explicit execution authorization):**
- Inspecting Phase 11A / 11B specifications, reports, scripts and result artifacts.
- Creating one new runner `scripts/run_phase11c_threesource.py` that **reuses** the frozen substrate unmodified and implements the three-peak analyzer of Parts 6–7 with the frozen thresholds.
- Running the single preregistered three-source concurrent configuration.
- Running the required R-0, R-1, R-2 integrity checks and the R-3 determinism re-execution.
- Producing `PHASE11C_NATURAL_THREE_SOURCE_STRUCTURE_REPORT.md` and preserving its outputs (JSON + log, written once at end-of-run).

**Not authorized:**
- Modifying the production Minecraft substrate.
- Modifying the frozen Python substrate implementation (`java_faithful_substrate.py`, `faithful_marl_env.py`, `phase10_scfr_env.py`).
- Modifying the Phase 11B specification, report, runner, or results.
- Changing coefficients, thresholds, impulse magnitude, transport rules, field equations, or update ordering.
- Artificial field injection / directly writing memory values.
- Implementing N1-A…N1-F interpreters.
- Implementing or executing PPO, MARL, receiver policies, reward changes, or N2/N3.
- Launching Minecraft.
- Modifying Git state (commit, branch, reset, stash, clean).
- Running additional source-count sweeps or exploratory experiments; four-source or higher tests.
- Treating a successful three-source result as authorization for any subsequent phase.

**Execution gate.** This specification must be **complete and frozen before execution**. Execution begins **only** after: (i) the owner has reviewed this specification, (ii) the owner has noted the methodological concerns in Part 13, and (iii) the owner grants **separate, explicit execution authorization**. The authorization, if granted, is limited to the items in Part 11 / Part 12 — one primary configuration, the integrity checks, one determinism re-execution, one report. No additional configurations.

---

## Part 13 — Methodological concerns carried from the Phase 11B inspection

These concerns arise from inspecting the **actual** Phase 11B implementation (`scripts/run_phase11b_multisource.py`) and its recorded outputs. They are **reported before execution**, as required, and each is resolved by a mechanical three-peak generalisation using the **same frozen thresholds** — no threshold is changed.

| # | Concern in the 11B implementation | Material effect on a three-source test | 11C resolution |
|---|---|---|---|
| **C-1** | `analyze_window` derives comparability `r`, saddle, separation and `ac1_token` **only from the top-two peaks** (`peaks[0]`, `peaks[1]`). | A three-peak field would be adjudicated on two peaks only; a negligible third peak would still pass the (two-peak) comparability token, contradicting §7 ("two strong and a third negligible does not count"). | Extend comparability/saddle/separation to **all three pairwise** comparisons; require **all three** to satisfy the same thresholds (AC2, AC3). |
| **C-2** | AC3 peak-matching is **order/index-based** (`peaks` sorted by descending `M`; `peaks[0]↔prev[0]`, `peaks[1]↔prev[1]`). | With three near-equal peaks (`r→1`) — the exact target regime — a magnitude-order swap between windows registers a **false disappearance**, violating §6 ("do not count an identity swap as physical disappearance"). | Use a **label-invariant minimum-total-distance** assignment between consecutive windows' peak sets (AC4, §6.9). |
| **C-3** | Saddle is computed for the **single** top-two peak pair only. | §6 requires saddle values "between each relevant pair of peaks"; two of the three pairs would be unreported. | Compute and report saddles for **all three** pairs (Part 6.6, AC3). |
| **C-4** | Same-M/different-neighbourhood source association is hardcoded to **two** sites (`dist_A_*`, `dist_B_*`, `source_a`/`source_b`). | §8 requires each member to be classified **inside/outside the conditioned-source neighbourhood**; this is undefined for three sources as written. | Generalise source association to the **nearest of three** sources; report distance to each (Part 6.8, Part 8). |
| **C-5** | `peak_set` treats ties as maxima (`M ≥ all in-grid Moore neighbours`), so a flat co-maximal plateau yields multiple "peaks". | §7 warns that a single broad plateau must not be counted as three peaks; raw `n_peaks` alone would be misleading. | Report per-window `n_peaks` **together with** all-pair saddles; the `saddle_ratio ≤ 0.5` requirement is what rejects a plateau (AC3). |

**Note on code.** The 11B analyzer is two-peak by construction and is **not** modified (Part 12 forbids it). Phase 11C therefore implements its own frozen three-peak analyzer in the new runner, reusing: the frozen substrate, `memory_gradient_field`, and the **identical threshold constants** (`θ_peak`, `θ_occ`, `θ_trace`, `tol_M`, `tol_h`, `K_persist`, `r ≥ 0.5`, `saddle_ratio ≤ 0.5`, Chebyshev separation `≥ 2`).

---

## Appendix — Frozen constants (for execution)

```
W, H           = 16, 16
sources        = [(4, 8), (8, 8), (12, 8)]        # A, B, C ; symmetric about x=8
n_agents       = 3
impulse        = 0.037                             # unchanged
T_c            = 300 ; T_r = 100 ; T = 400         # concurrent
dw             = 25   ; windows = 16
effort         = 300 impulses/source (equal)
theta_trace    = 1e-3 ; theta_occ = 1e-6 ; theta_peak = 1e-3
tol_M          = 0.05 * max(M_w)
tol_h          = max(0.10 * mean(h over occ), 5e-3)
K_persist      = 4
r_min (all 3 pairwise)   = 0.5
saddle_ratio_max (all 3) = 0.5
min Chebyshev separation (all 3 pairs) = 2
R2 residual threshold    = 0.90   (neighbourhood, secondary)
seed                     = 0
separations:  A-B Cheb 4 / Euc 4.00 ; B-C Cheb 4 / Euc 4.00 ; A-C Cheb 8 / Euc 8.00
```

**End of pre-registered specification. Execution requires separate explicit owner authorization.**

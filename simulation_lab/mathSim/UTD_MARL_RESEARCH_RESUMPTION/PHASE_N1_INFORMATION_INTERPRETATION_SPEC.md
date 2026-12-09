# PHASE N1 — Substrate Information Interpretation
## Experimental Design and Measurement Specification (pre-registration)

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Status:** **PRE-REGISTERED — NOT EXECUTED.** This document is a design/measurement specification only. No interpreter has been implemented or run. Execution begins only after explicit owner authorization and only within the boundary of Part 12.
**Depends on:**
- `PHASE9_ENVIRONMENTAL_INFORMATION_NON_REDUNDANCY_AUDIT.md` (operator taxonomy N1–N4; Readout-Redundancy Theorem; NRAC)
- `PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md` / `..._REPORT.md` (SCFR-B)
- `PHASE11A_EXISTING_FIELD_CHARACTERIZATION_REPORT.md`
- `PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_SPEC.md` (v1.1) / `..._REPORT.md`
- `PHASE11C_NATURAL_THREE_SOURCE_STRUCTURE_SPEC.md` (v1.0 + Amdt A) / `..._REPORT.md`
**Evidence class on execution:** LIVE OBSERVED (frozen Python port; bit-identical to the Java reference at 0.000e+00 max Δ). The design/audit content of this document is ANALYTICAL.

> **Pre-registration clause.** Every condition, observation boundary, control, baseline, metric and acceptance threshold below is fixed **before** execution. Any post-hoc change becomes a dated **additive amendment** and a **new** experiment — never a silent edit. **No threshold is tuned after seeing data**; a valid negative is reported as-is.

---

## Part 0 — Authorization and change control

| Field | Value |
|---|---|
| Protocol version | **1.2** (pre-registration; incorporates owner review of v1.0 and the G-0…G-5 verification) |
| **Governing frozen version** | **v1.2 of this document is the frozen artifact.** It supersedes the un-scoped "N1-A…N1-F" placeholder set (v0) and the v1.0/v1.1 drafts. Anything else is a historical draft. |
| Authorized by owner | **PENDING** (execution not yet authorized) |
| Execution state | **Not started** |
| New code required | **Yes**, if authorized — one observer/archiver + one estimator harness (see Part 12). The frozen substrate is **not** modified. |
| Predecessor | Phase 11C — 11C-1 PASS, 11C-2 PASS, 11C-3 PASS (low-amplitude qualification), AC5 PASS |
| Amendments | **v1.2 (dated)** — G-0…G-5 verification fixes (frozen-version statement, interpreter capacity bounds, conditional-population clause, N1-D scope limit, verdict-token clarity). **G-2/G-3 escalation resolved by owner decision:** expand to **≥ 8 held-out per class** (implemented as the **§4.2.1 expansion blocks**, C01–C25 preserved) and add an **enumerated pair-run set** (the **§4.4 `H01–H04`** history-contrast set). Total budget **102 conditions**. **No threshold was changed to favour a result.** |

### v1.2 change record (G-0…G-5 verification — dated, additive)

| # | G-review finding | Spec change |
|---|---|---|
| G-0 | Frozen version not explicitly named | Part 0 now names **v1.2 as the governing frozen version** and its predecessors |
| G-1 | Interpreter capacity not numerically bounded; model count not fixed | **§6.1** now fixes a **finite candidate-model list**, a numeric capacity bound, and forbids feature engineering |
| S-1 | *Scrutiny 1* — deterministic ≠ independent | **§4.3** now states inference is **conditional on the finite configuration population**; configurations may be structurally related; they are not stochastic replications |
| S-2 | *Scrutiny 2* — N1-D scope | **§5-N1-D** and **Part 11** now state N1-D is **not a complete test of temporal information** |
| G-5 | Verdict mappings ambiguous | **§5-N1-C/N1-D** and **Part 8** now give **unambiguous verdict tokens** |
| **G-2 / G-3** | **Budget vs sample-size conflict; §4.4 pairs uncosted** | **RESOLVED (owner)** — **§4.2.1 expansion blocks** expand every categorical class to **≥ 8** (C01–C25 preserved; fine separations handled as a continuous covariate); **§4.4 `H01–H04`** enumerates and costs the pair-runs (four pairs × two runs). Total budget **102 conditions**. See Part 13. |

### v1.1 change record (owner review of v1.0 — dated, additive)

| # | Review point | Spec change |
|---|---|---|
| 1 | N1-A needed a rigorous statistical design | New **§4.3 statistical design**: experimental unit = **configuration/run**, not cell; configuration-level bootstrap CI; partition sizes; minimum-sample rule |
| 2 | N1-B must establish **incremental** information on unseen conditions | **§5 N1-B** and **AC-N1-B** rewritten as a held-out **incremental** comparison; `S ≡ 0.5` retained as a useful *negative* result |
| 3 | N1-C acceptance was too permissive | **AC-N1-C** split into (i) statistical non-redundancy *(descriptive)* and (ii) held-out incremental recovery *(the strong evidential test)*; the count-of-witnesses criterion is demoted to descriptive |
| 4 | N1-D asserted "the Markov baseline **must** fail" | **§5 N1-D** and **AC-N1-D** rewritten to **measure** field similarity, Markov distinguishability, accumulator improvement, and shuffle/ablation collapse — all three outcomes (Markov-poor/accumulator-good; both-good/accumulator-redundant; both-fail) are pre-registered as useful |
| 5 | Condition generator not executable | **§4.2** fully enumerated: exact site sets, effort definition, timing classes, held-out list, seed/run budget |

### Naming reconciliation (change control)
Earlier documents used the placeholder label set **"N1-A…N1-F"** for a *forbidden* set of interpreters. **That placeholder set is hereby superseded** by the four investigation tracks **N1-A, N1-B, N1-C, N1-D** defined in Part 5 of this document. The earlier exclusion ("do not implement N1-A…N1-F interpreters") referred to the *un-scoped* placeholder; the present four tracks are explicitly scoped, pre-registered, and remain subject to the Part 12 authorization gate. **This reconciliation itself requires owner confirmation** (see Part 13, gate G-0).

---

## Part 1 — Objective and hypotheses

### 1.1 Shifted research objective
The programme has established that the substrate **can generate and preserve** distinct spatial memory structures (Phases 11B/11C). The objective now shifts to:

> **Does the frozen substrate encode identifiable information that an independent observer can recover — and which measurements are sufficient, which are redundant, and which are ambiguous?**

This is an **information-representation** question, **not** a learning question. A successful N1 establishes *what information is available to a downstream agent*; it does **not** by itself justify MARL.

### 1.2 Track-level hypotheses (reported as separate verdicts — never merged)

| Track | Question | Null (H0) |
|---|---|---|
| **N1-A — Memory-field information** | What source-related information can be recovered from **M alone**? | M is insufficient beyond aggregate magnitude (source count / locations / relative strength / configuration not recoverable above controls). |
| **N1-B — Joint-field information** | Does **{A,M,D,B,S}** reveal distinctions unavailable from **M alone**? | Joint fields add no recoverable information beyond M (no field contributes distinct information). |
| **N1-C — Neighbourhood information** | Does **local spatial context** add information beyond a cell's own M magnitude? | Neighbourhood context is a monotone function of local M (no independent, amplitude-qualified contribution). |
| **N1-D — Temporal / historical information** | Do the **6 accumulators / field histories** preserve information a single snapshot cannot reconstruct? | The state is Markov in the instantaneous fields (accumulators add no recoverable history). |

> **N1-D scope limit (Scrutiny 2).** N1-D tests **only** the history classes and readouts specified here — the timing classes `{τ_C, τ_Q, τ_G}`, the §4.4 designed close-current-field pairs, and the **six named accumulators**. A positive N1-D result therefore establishes temporal information **for the specified histories/readouts on the specified configuration population**; it is **not** a complete test of temporal information, and a negative is **not** evidence that no history is encoded under other histories, durations, or readouts.

### 1.3 Standing qualification (from 11B/11C — must remain explicit)
Phase 11B/11C established neighbourhood non-redundancy **only in the low-amplitude plume skirt** (both members `< 0.1·max M`); **no high-amplitude witness** was found. N1 must **not** assume neighbourhood information is equally available across the field. Every neighbourhood result in N1-C is reported **per amplitude band** (low / intermediate / high), and the plume-skirt confinement is the **starting hypothesis**, not an assumed general property.

---

## Part 2 — Scope and isolation

1. **Substrate frozen.** No changes to equations, coefficients, thresholds, transport rules, update ordering, gates, or the impulse path. `impulse_magnitude = 0.037` unchanged.
2. **Producer + observer only.** No receiver policy, no reward engineering, no **PPO/MARL**, no training of an acting agent. Interpreters are **measurement instruments** (Part 5, Part 6), not agents.
3. **No artificial injection.** Substrate states are produced only through the normal HARVEST impulse path.
4. **Four tracks only.** N1-A…N1-D. No new substrate capability is claimed or built.
5. **Minecraft is outside this roadmap.** UTD is treated as an independent agent-research architecture. Any game integration is a separate, later application decision, conditional on the research establishing practical value.
6. **Reuse-first.** Maximise reuse of existing archived M-field data (Part 10) before authorizing new runs.

---

## Part 3 — Audit of existing evidence (as of this pre-registration)

### 3.1 What the frozen substrate actually exposes per cell
Per cell `c`, the substrate state is:

```
five fields      : A (activation), M (memory), D (fieldDepth), B (baseline), S (structuralResistance)
extra scalars    : transport (instantaneous incoming transport), externalInput
six accumulators : memoryTimerSeconds, stabilityTimerSeconds, burstEwma,
                   activationExposure, flowExposure, extentE
harness          : resource r_c  (not a substrate field)
```

**Receiver observation (32-dim, `faithful_marl_env`):** `[A,M,D,B,S,resource_norm]` for the agent cell **and its 4 von-Neumann neighbours** (6×5 = 30), plus normalised position (2). **The six accumulators are NOT in the observation.**

### 3.2 Analytical facts established before execution (source-level; to be *re-tested*, not assumed)
These follow from the frozen parameters and must be **verified empirically** in N1, not taken on faith:

- **S is analytically constant at 0.5 under the 11B/11C regime.** `stabilityFormationGate` requires `stabilityTimerSeconds ≥ sStabilityQualificationSeconds = 120 s` (= 480 steps at `dt = 0.25 s`), which the 300–400-step runs never reach ⇒ `organization_build = 0`. And `impulse = 0.037 < sImpulseThreshold = 0.060` ⇒ `impulse_loss = 0`; `burstEwma ≈ 0.037 < sBurstRateThreshold = 0.04` ⇒ `rate_loss = 0`. Hence `dS = recenter = −(S − 0.5)·sRecenterRate` ⇒ **`S ≡ 0.5` if it starts at 0.5**. *Prediction (N1-B):* S carries **zero** information in this regime.
- **M formation is gated.** `memoryTimerSeconds` accrues `dt` only while `prevA ≥ memoryFormationThreshold = 0.012`; `memoryFormationGate` ramps from 0 at 10 s of sustained activation. This is the "40-epoch" gate.
- **The accumulators are history carriers.** `burstEwma` = EWMA(externalInput, τ = 5 s); `activationExposure` = EWMA(A, τ = 30 s); `flowExposure` = EWMA(|transport|, τ = 20 s); `memoryTimerSeconds`/`stabilityTimerSeconds` are sustained-activation timers that reset on interruption; `extentE` is a bounded **monotone** ledger of accumulated extent blocks (never decreases). *Prediction (N1-D):* these encode recent-input / occupancy history that a single `(A,M,D,B,S)` snapshot cannot fully reconstruct.

### 3.3 What is archived (and what is not)
| Dataset | Stored per window | Reusable for |
|---|---|---|
| `phase11b_multisource.json` | **M-field only** (`M_maps`), 5 runs (P1–P4, C1), 16–28 windows | N1-A (descriptive), N1-C (gradient/Laplacian derivable from M) |
| `phase11c_threesource.json` | **M-field only** (`M_maps`), 1 run (T1), 16 windows | N1-A, N1-C |
| 11A datasets (D1–D10) | final M snapshots (single-source) | descriptive baseline only |
| `phase10_scfr.json` | single final `M_map` snapshot | descriptive baseline only |

**Critical gap:** **no per-window `A/D/B/S` or accumulator state is archived anywhere.** The 11B/11C digest covers the final full-state vector but does **not** persist it. Therefore **N1-B and N1-D cannot be evaluated from existing data** and require new runs that archive full state.

> **Caveat honoured (from 11A):** whole-grid correlations can be corrupted by near-zero "dust". All N1 field statistics are computed on an explicit domain (plume vs whole grid) reported per result; whole-grid vs plume values are **not** conflated.

---

## Part 4 — Ground truth and experimental conditions

### 4.1 Ground-truth variables (known by construction; never given to the interpreter)
Because the substrate is deterministic given (seed, schedule), ground truth is **exact**:

| Variable | Symbol | Values |
|---|---|---|
| Source count | `n_src` | 1, 2, 3 |
| Source coordinates | set `{(xᵢ,yᵢ)}` | on the interior row `y=8`; frozen candidate set (Part 4.2) |
| Relative input strength | `sᵢ` | equal or specified per-source effort |
| Inter-source geometry | `G` | separations `{4,6,8,12}` (Chebyshev) and orientation {horizontal, diagonal} |
| Timing class | `τ` | concurrent vs staggered/sequential; rest duration |
| History class | `H` | recent-input / sustained / interrupted (for N1-D) |

### 4.2 Frozen condition generator (fully enumerated before execution)
Substrate states are produced with the **already-frozen** apparatus (identical to 11C):

```
grid 16×16 ; single-cell HARVEST sites ; readout (SCFR) OFF
impulse_magnitude = 0.037 ; T_c = 300 ; T_r = 100 ; T = 400 ; Δw = 25 → 16 windows
```

A run is **fully determined** by `(site set, effort vector, timing class)`. There is no RNG in the substrate; therefore **the condition lists below (§4.2 and §4.2.1) are the entire sample** — they are frozen now and are the experimental unit for all inference (§4.3).

**Frozen candidate site set** (all interior; Chebyshev separation = max(|Δx|,|Δy|)):

```
H-sites  (row y = 8)     : columns {2, 4, 6, 8, 10, 12, 14}
D-sites  (main diagonal) : {(4,4), (8,8), (12,12)}
A-sites  (anti-diagonal) : {(4,12), (8,8), (12,4)}
```

**Effort definition (exact).** `E_s` = number of steps in `[0,T)` at which site `s` is HARVESTed (its duty cycle). One HARVEST step deposits exactly `impulse_magnitude = 0.037` into `ext` at that cell. *Equal effort* ⇒ every source has the same `E_s`; *2:1 effort* ⇒ the stronger source's `E_s` is twice the weaker's.

**Timing classes (exact).** Applied to a fixed site set; each source `s` is active (HARVEST every step) over an epoch `[start_s, end_s)`, and idle otherwise:
- **τ_C concurrent:** all sources active over `[0, 300)`.
- **τ_Q sequential (disjoint):** source `k` (0-indexed, `n` sources) active over `[k·300/n, (k+1)·300/n)`; e.g. `n=2` ⇒ `[0,150)` and `[150,300)`.
- **τ_G staggered:** source `k` active over `[k·100, k·100+300)` **clipped to `T=400`**; e.g. `n=2` ⇒ `[0,300)` and `[100,400)`.

**Frozen condition list** (each row = one named condition; **all** are enumerated — none left to the implementer):

| # | Family | `n_src` | Orientation | Exact sites | Effort `E_s` | Timing | Tests |
|---|---|---|---|---|---|---|---|
| C01–C03 | F1 | 1 | H | {(4,8)}, {(8,8)}, {(12,8)} | 300 | τ_C | N1-A/D baseline |
| C04–C09 | F2 | 2 | H | {(4,8),(8,8)}, {(8,8),(12,8)}, {(2,8),(8,8)}, {(6,8),(12,8)}, {(4,8),(12,8)}, {(2,8),(14,8)} | 300,300 | τ_C | N1-A geometry sep {4,6,8,12} |
| C10–C11 | F3 | 3 | H | {(4,8),(8,8),(12,8)}, {(2,8),(8,8),(14,8)} | 300,300,300 | τ_C | N1-A/D (11C reuse = C10) |
| C12–C15 | F-diag | 2 | D / A | {(4,4),(8,8)}, {(8,8),(12,12)}, {(4,12),(8,8)}, {(8,8),(12,4)} | 300,300 | τ_C | N1-A orientation |
| C16–C17 | F-diag | 3 | D / A | {(4,4),(8,8),(12,12)}, {(4,12),(8,8),(12,4)} | 300,300,300 | τ_C | N1-A orientation |
| C18 | F4 | 2 | H | {(4,8),(8,8)} | 300,300 (equal) | τ_C | N1-A strength ref |
| C19 | F4 | 2 | H | {(4,8),(8,8)} | 300,150 (2:1) | τ_C | N1-A strength |
| C20 | F4 | 2 | H | {(4,8),(8,8)} | 150,300 (1:2) | τ_C | N1-A strength (symmetry) |
| C21 | F4 | 2 | H | {(4,8),(8,8)} | 225,225 (aggregate-matched to C19) | τ_C | aggregate-neutrality control |
| C22 | F5 | 2 | H | {(4,8),(8,8)} | 300,300 | τ_Q | N1-D timing |
| C23 | F5 | 2 | H | {(4,8),(8,8)} | 300,300 | τ_G | N1-D timing |
| C24 | F5 | 3 | H | {(4,8),(8,8),(12,8)} | 300,300,300 | τ_Q | N1-D timing |
| C25 | F5 | 3 | H | {(4,8),(8,8),(12,8)} | 300,300,300 | τ_G | N1-D timing |

**Seed strategy.** The substrate is **deterministic** given `(sites, effort, timing)`; hence reseeding the same condition reproduces it bit-for-bit (verified by the deterministic-digest step). **No seed inflation is used to manufacture sample size.** All conditions in the list are run once; the digest is recorded per condition. Independent samples therefore come from **distinct configurations**, not from repeated seeds — this is what makes the §4.3 bootstrap valid.

**Design rule.** The condition list is partitioned **before** execution into a **calibration split** and a **held-out split**, disjoint in the ground-truth variable being tested (see §4.3). No held-out configuration is used to fit any estimator.

### 4.2.1 Expansion blocks (G-3 resolution — C01–C25 preserved unchanged)
The owner's G-3 decision is **"expand to ≥ 8 held-out conditions per class."** **C01–C25 are preserved verbatim**; the blocks below are **added**. All expansion conditions are `τ_C`, equal effort `E_s = 300` per source, unless the row says otherwise. H-pool columns = `{2,4,6,8,10,12,14}`; diagonal sites as §4.2.

| # | Family | `n_src` | Orient. | Exact sites / rule | Effort | Timing |
|---|---|---|---|---|---|---|
| X01–X08 | count-1 | 1 | H | `{(2,8)},{(3,8)},{(4,8)},{(6,8)},{(8,8)},{(10,8)},{(12,8)},{(14,8)}` | 300 | τ_C |
| X09–X29 | count-2 | 2 | H | **all 21** unordered pairs of `{2,4,6,8,10,12,14}` (as `(x,8)`) | 300,300 | τ_C |
| X30–X37 | count-3 | 3 | H | 8 triples `(x,8)`: {2,6,10},{4,8,12},{2,8,14},{6,10,14},{2,4,6},{8,10,12},{4,8,14},{2,6,12} | 300×3 | τ_C |
| D01–D04 | orientation-2 | 2 | DL/DA | `{(4,4),(8,8)},{(8,8),(12,12)},{(4,12),(8,8)},{(8,8),(12,4)}` | 300,300 | τ_C |
| D05–D08 | orientation-2 | 2 | DL/DA | `{(4,4),(4,12)},{(12,12),(12,4)},{(4,4),(12,4)},{(4,12),(12,12)}` | 300,300 | τ_C |
| T01–T16 | timing | 2–3 | H | 8 site-sets `A–H` × `{τ_Q, τ_G}` (see below) | 300/source | τ_Q/τ_G |
| S01–S04 | strength | 2 | H | `{(4,8),(8,8)},{(8,8),(12,8)},{(4,8),(12,8)},{(2,8),(8,8)}` | 300,150 (2:1) | τ_C |
| S05–S08 | strength | 2 | H | same 4 sites | 150,300 (1:2) | τ_C |
| **H01–H04** | **history-contrast** (4 pairs × 2 runs = **8 runs**) | 1–3 | H | **defined in §4.4** | **matched total effort & input (see §4.4)** | **see §4.4** |

T site-sets (`A–H`): `{(4,8),(8,8)}`, `{(8,8),(12,8)}`, `{(4,8),(12,8)}`, `{(2,8),(8,8)}`, `{(6,8),(12,8)}`, `{(2,8),(14,8)}`, `{(4,8),(8,8),(12,8)}`, `{(2,8),(8,8),(14,8)}`.

**Expansion tally:** X = 37, D = 8, T = 16, S = 8, H = 8 (4 pairs) → **77 added**; population = **C01–C25 (25) + 77 = 102 conditions**.

> **Structural limitation (reported, not worked around).** The G-3 rule "≥ 8 held-out **per class**" is applied to the **categorical targets** `n_src ∈ {1,2,3}`, `orientation ∈ {H, D}`, `timing ∈ {τ_C, τ_Q, τ_G}`, `strength ∈ {equal, unequal}` — all feasible above. It **cannot** hold for **fine separation classes** `{4,6,8,12}`: on a 16×16 grid the number of distinct interior pairs with separation `Δx = 12` is at most 2, so `≥ 8` is **structurally unreachable**. Separation is therefore handled as a **continuous covariate** (regression / ordering recovery), **not** as a classification class — recorded as a precise negative structural finding, not tuned around.

**Separately named history-contrast set.** Per the owner's amendment, the N1-D history pairs are a **distinctly named block `H01–H04`** (never merged into C01–C25), with the exact requirements of §4.4.

### 4.3 Statistical design (experimental unit, partition, confidence intervals)

> **Core rule (owner review, Issue 1).** A **cell is not an observation.** Cells within one field are spatially autocorrelated; thousands of correlated cells from one run must **never** be treated as thousands of independent observations. The **experimental unit is the configuration/run** `(sites, effort, timing)`.

| Element | Pre-registered rule |
|---|---|
| **Experimental unit** | One **condition/run** (a row of §4.2). Sample size `N` = number of conditions, **not** the number of cells or windows. |
| **Cell-level statistics** | Witness counts, `R²`, rank-correlations and per-band values are **descriptive**; they are never summed into a pseudo-sample-size. |
| **Sampling unit for inference** | **Cluster = run.** Any CI or test resamples at the run level. |
| **Calibration split** | Conditions used to fit probes / choose any hyperparameter (e.g. C01–C09, C18, C19, C22, C23 → the "even" half). |
| **Held-out test split** | Disjoint conditions sharing **no** ground-truth value under test: held-out **separations** {6,8,12} and held-out **orientation** {D/A} for geometry; held-out **timing** {τ_Q,τ_G} for history; the **symmetry** condition C20 for strength. |
| **Number of conditions** | As listed in §4.2 + §4.2.1 (**102**). Minimum for a classification verdict: **≥ 8 held-out conditions per class** — else the track is `INCONCLUSIVE` (not a soft-pass). The expansion blocks (§4.2.1) are sized so that **every categorical class** (`n_src`, `orientation`, `timing`, `strength`) has ≥ 8 members; **fine separations** cannot (see §4.2.1) and are treated as a continuous covariate instead. |
| **Confidence interval** | **95% nonparametric bootstrap over conditions** (resample held-out conditions with replacement, `B = 10 000`, fixed RNG seed). "Excludes chance" ⇔ CI **lower bound > chance rate**. |
| **Chance level** | Classification: `1/n_classes` (e.g. `n_src ∈{1,2,3}` ⇒ 1/3; binary history ⇒ 1/2). Regression: 0 explained variance. |
| **Permutation test** | Label-shuffle with **conditions** as the exchangeable unit; `p` = fraction of `B` shuffles matching/exceeding the observed statistic. |
| **Reporting** | Every condition, every split, the full condition list, and the bootstrap seed are reported; **no favourable-subset or favourable-seed selection**. |
| **Correlated-cell caveat** | Where a per-cell statistic is quoted, it is labelled descriptive and accompanied by the run-level test that carries the inferential weight. |
| **Deterministic ≠ independent (Scrutiny 1)** | The `N` conditions are **deterministic configurations, not stochastic replications**. Inference is **conditional on this finite, specified configuration population** and does **not** generalise beyond it. Configurations may be **structurally related** (e.g. C04–C09, C18–C21 share the site `(4,8)`; C13 shares `(8,8)` with the F1/F3 sets). The bootstrap treats them as exchangeable **units of that population**, not as i.i.d. samples from an underlying generative distribution. Wording throughout reports "recovered on the specified configuration population", never "expected over random environments". |

### 4.4 Designed "close-current-field / different-history" pairs (N1-D core)
To test non-Markov information **directly**, the runner constructs state pairs that are (near-)equal in the **current** fields but different in **history**. Two pre-registered mechanisms:

1. **Within-field pairs (free; no extra runs).** Cells in one snapshot with `|ΔM| ≤ tol_M` (and optionally `|ΔA|,|ΔD|,|ΔB|,|ΔS| ≤ tol`) but different accumulators. Report existence, count, and amplitude band.
2. **Across-run pairs (enumerated below as `H01–H04`).** Two runs reaching observation-close `(A,M,D,B,S)` fields at the predefined endpoint but with different input history.

#### 4.4.1 Enumerated history-contrast set `H01–H04` (four pairs × two runs = eight runs)
Each pair `Hnn = (Hnn-a, Hnn-b)` is a **controlled contrast**: identical source set, **equal total effort `E_s` per source**, and **equal total input**, but a **different temporal ordering / occupancy history**. No member schedule is adjusted after seeing an outcome.

| Pair | Theme | Run | Source set | Exact schedule (active intervals within `[0,T=400)`) | `E_s`/source | Total input |
|---|---|---|---|---|---|---|
| **H01** | recency (early vs late intake) | H01-a | {(4,8),(8,8)} | each active `[0,300)`, idle `[300,400)` | 300 | 600 |
| | | H01-b | {(4,8),(8,8)} | each active `[100,400)`, idle `[0,100)` | 300 | 600 |
| **H02** | interruption (continuous vs split) | H02-a | {(8,8)} | active `[0,300)`, idle `[300,400)` | 300 | 300 |
| | | H02-b | {(8,8)} | active `[0,150) ∪ [250,400)`, idle `[150,250)` | 300 | 300 |
| **H03** | source-order swap (identical input multiset) | H03-a | {(4,8),(8,8)} | (4,8)`[0,150)`, (8,8)`[150,300)`, idle `[300,400)` | 150 | 300 |
| | | H03-b | {(4,8),(8,8)} | (8,8)`[0,150)`, (4,8)`[150,300)`, idle `[300,400)` | 150 | 300 |
| **H04** | concurrent vs sequential (3 sources) | H04-a | {(4,8),(8,8),(12,8)} | each active `[0,100)`, idle `[100,400)` | 100 | 300 |
| | | H04-b | {(4,8),(8,8),(12,8)} | (4,8)`[0,100)`, (8,8)`[100,200)`, (12,8)`[200,300)`, idle `[300,400)` | 100 | 300 |

> **Matched per pair (invariant):** source set, total effort `E_s` per source, total input `Σ` impulses, and `impulse_magnitude = 0.037`. **Contrasted:** the temporal ordering / occupancy history. (H03 is the purest ordering contrast: the input multiset is identical in time and location, differing only in **which** site received each slot.)

#### 4.4.2 Predefined endpoint and field-similarity tolerance (frozen before execution)
- **Endpoint.** Similarity is evaluated at the **final window, `T = 400`** (snapshot `(A,M,D,B,S)`) for both members.
- **Similarity measure.** Per field `f ∈ {A,M,D,B,S}`: `δ_f = max_c |f_a(c) − f_b(c)|`, normalised by `max(max_c f_a, max_c f_b)`.
- **Tolerance (pre-registered).** A pair is a **valid close-current-field witness** iff **every** field satisfies `δ_f ≤ tol_field · max(max_c f_a, max_c f_b)` with **`tol_field = 0.10`** (per field; `S` is trivially satisfied when `S ≡ 0.5`).
- **Invalid pairs.** A pair failing the tolerance is **not** a close-current-field witness: it is **reported separately as invalid**, is **not** replaced, and is **not** re-scheduled after inspecting the outcome. The across-run test requires **≥ 3 valid pairs**; if fewer survive, that mechanism is `INCONCLUSIVE` (the within-field mechanism of §4.4(1) is reported independently).
- **No widening.** `tol_field = 0.10` is fixed now and is **never** widened after observing whether the accumulators separate a pair.

#### 4.4.3 Required comparisons (all four, on every valid pair)
On each **valid** pair, four estimators are compared; the estimator is trained on the remaining valid pairs and scored on the **held-out** pair (leave-one-pair-out; `V` valid pairs ⇒ `V` held-out evaluations):
1. **Current-field-only Markov estimator** — features = endpoint `(A,M,D,B,S)` only. *If the fields are genuinely close, this sits at chance.*
2. **Current fields + accumulators** — features = `(A,M,D,B,S)` **plus the six accumulators**. The **paired** improvement over (1), with condition-level 95% CI, is the N1-D statistic.
3. **Accumulator ablation** — features = `(A,M,D,B,S)` with the accumulator block removed (≡ (1)); the improvement of (2) must **collapse** back to the (1) level.
4. **History-label shuffle control** — history/order labels permuted across conditions; recovery must **collapse to chance**.

Reported per pair: the realised `δ_f` for every field, valid/invalid status, and the four comparison scores with CIs.

---

## Part 5 — The four investigation tracks

Each track fixes: (i) the ground-truth variable to recover, (ii) the **observation boundary** (what the interpreter is permitted to see), (iii) the measurement, (iv) the controls, (v) the acceptance criterion. **An interpreter receives nothing outside its declared boundary** — in particular, no coordinates, no labels, no seed, no ground-truth variable. These instruments are **measurement devices**, not new substrate capabilities.

### N1-A — Memory-field information
- **Recover from:** the **M field alone** (H×W per snapshot), and single-cell M at the agent's site.
- **Ground-truth targets:** `n_src` (count) · source coordinates · relative strength ordering · geometry class.
- **Observation boundary:** `{M}` only. Position is available only where the *task explicitly asks about a located cell*; any absolute-coordinate-only shortcut is neutralised by the position-only control (Part 7).
- **Measurement:** (a) rank/ordering recovery (does `argmax_c M` recover a source cell?); (b) `n_src` and geometry classification from held-out fields; (c) reconstruction error of source coordinates from the M field.
- **Inference (Issue 1):** all recovery rates and their 95% CIs are computed at the **condition level** (§4.3) — one value per run; cell-level hit-rates are reportable as **descriptive** only and never inflate `N`.
- **Controls:** position-only baseline; value-shuffle null; label-shuffle null; aggregate-only baseline (`ΣM`, `peak_M`) — the interpreter must beat the aggregate-only baseline to claim **beyond-magnitude** recovery.
- **Verdict feeds:** **N1-A**.

### N1-B — Joint-field information
- **Recover from:** the **full instantaneous per-cell vector** `{A,M,D,B,S}` (and `transport`), i.e. joint fields, **excluding** the accumulators and resource.
- **Ground-truth targets:** same as N1-A (count, coordinates, strength, geometry).
- **Core question (Issue 2).** *Five fields do not imply five independent information channels.* The test is **incremental information on unseen conditions**, not field correlation. Fixed statistical comparison: for each target, train the frozen probe on the **calibration split** and score it on the **held-out split** under (i) the **M-alone** boundary and (ii) each **field-added** boundary; the statistic is the **paired per-condition difference** `Δ = score(field-subset) − score(M-alone)` over held-out conditions, with a **condition-level bootstrap 95% CI**. Fields whose `Δ` CI includes zero are reported **redundant**.
- **Ablation protocol (fixed):** (a) forward selection M → +A → +D → +B → +S → +transport; (b) leave-one-out from the full set. Each step reports the paired `Δ` and its CI.
- **Observation boundary:** `{A,M,D,B,S[,transport]}` only. No accumulators, no resource, no labels.
- **Measurement:** incremental held-out recovery over N1-A (paired `Δ`); per-field ablation `Δ`; redundancy matrix (pairwise mutual-information / rank-correlation between fields on the occupied domain — **descriptive**).
- **Controls:** N1-A boundary as the baseline; single-field ablations; shuffle nulls. The `S ≡ 0.5` analytical prediction (§3.2) is registered as an **explicitly expected redundancy**: if confirmed, the honest conclusion is *"S carries no information in this operating regime"* — a **useful negative**, **not** a claim that S is useless in every regime.
- **Verdict feeds:** **N1-B**.

### N1-C — Neighbourhood information
- **Recover from:** a cell's **own M plus its local spatial context** (pre-registered context operators: von-Neumann/Moore gradient & Laplacian — i.e. `Stencil.memoryGradient` and the 5-point Laplacian — and Moore mean/variance).
- **Three distinct claims (Issue 3 — reported separately, not merged):**
  1. **Statistical non-redundancy** *(descriptive).* The context operator is not a single-valued function of local M (`R²(M → context) < 0.90`) and/or witness pairs exist. **This alone is not a PASS** — it is a descriptive result, and its existence is already established by 11B/11C.
  2. **Reliable recovery of additional information** *(strong evidential test).* On **held-out** conditions, a context-augmented estimator recovers the ground-truth target **better than a local-M-only estimator**, with a **paired condition-level 95% CI excluding zero**. This is the criterion that must hold.
  3. **Generalisation.** The increment persists on **unseen geometries/orientations** (held-out separations and diagonal orientations from §4.2), and vanishes under **context ablation** (replacing the neighbourhood with the cell's own M).
- **Core comparison:** claim 2 — does context add **recoverable** information beyond the cell's own M on held-out conditions (not merely correlational non-redundancy).
- **Amplitude bands (mandatory separation — from 11B/11C):** low `[0, 0.1)·maxM`, intermediate `[0.1, 0.5)·maxM`, high `[0.5, 1]·maxM`. Report every result **per band**; the plume-skirt confinement is the **starting hypothesis**, not an assumption.
- **Observation boundary:** local M + declared context operators only. The context radius is frozen (von-Neumann 1 for gradient; 5-point Laplacian); a Moore-radius sensitivity check is a **pre-registered secondary**, reported separately, never substituted after seeing results.
- **Measurement:** held-out paired `Δ` (context-augmented − local-M-only), per band, with condition-level CI; rank-correlation `M ↔ context` and cubic `rank(M)` regression `R²` (both **descriptive**); same-M/different-context witness counts **per band** (with the 11B/11C tolerances: `tol_M = 0.05·max(M_w)`, `tol_h = max(0.10·mean h, 5e-3)`) — reported as the descriptive claim-1 result.
- **Controls:** boundary-exclusion subset (`both_interior`); amplitude-band split; context ablation; the 11B/11C result is the reference baseline.
- **Verdict mapping (unambiguous — G-5):** **PASS** ⇔ claim 2 holds (paired increment CI excludes zero) **in at least the low band** *and* claim 3 holds (persists on unseen geometries/orientations and vanishes under context ablation); reported **per band** with the low-amplitude qualification attached. **FAIL** ⇔ claim 2's CI includes zero in every band. **INCONCLUSIVE** ⇔ fewer than the minimum held-out conditions per band. **Claim 1 never determines PASS/FAIL** — it is descriptive only.
- **Verdict feeds:** **N1-C** (amplitude-qualified; claim 2 carries the verdict).

### N1-D — Temporal and historical information
- **Recover from:** the **six accumulators** `{memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE}` (and, secondarily, multi-snapshot field evolution).
- **Ground-truth targets:** timing class `τ`; history class `H`; "recently harvested vs harvested-long-ago"; sustained vs interrupted occupancy.
- **Core test (non-Markov):** the **close-current-field / different-history** pairs (§4.4, enumerated `H01–H04`). Does the accumulator vector separate state pairs that are observation-close in `(A,M,D,B,S)`? Does it recover `H`/`τ` on **held-out timing patterns**?
- **Observation boundary:** accumulators (and, for the temporal variant, multi-snapshot observables) only — but **never** an explicit "time since input" label. The interpreter must infer history from the accumulator values.
- **Measurement (Issue 4 — no failure is assumed).** The runner **measures**, and reports as four separate numbers:
  1. **How similar the instantaneous fields actually are** on the designed pairs (the realised `(A,M,D,B,S)` distance vs the pre-registered "close" tolerance) — *tolerance-close is not identical*.
  2. **Whether the Markov-only estimator** (using only `(A,M,D,B,S)`) can distinguish the two histories.
  3. **Whether the accumulator-augmented estimator improves** on the Markov-only estimator (paired, condition-level 95% CI).
  4. **Whether that improvement vanishes** under **accumulator-shuffle** and **accumulator ablation**.
- **Pre-registered outcomes (all scientifically useful):**
  - *Markov-poor / accumulator-good* ⇒ **evidence of additional historical information** (the strong positive).
  - *Both-good* ⇒ the accumulators are **redundant for this task** (a valid negative).
  - *Both-fail* ⇒ the proposed history representation is **insufficient** at this tolerance/timing (a valid negative).
  The interpreter's job is to measure which case holds — **not** to assume the Markov baseline fails.
- **Controls:** Markov-only baseline (mandatory); accumulator-shuffle null; single-accumulator ablations; the `extentE` monotone-stamp property (a cell that was ever harvested keeps `extentE > 0`).
- **Verdict mapping (unambiguous — G-5):** **PASS** ⇔ held-out `H`/`τ` recovery CI excludes chance **and** the outcome is *Markov-poor / accumulator-good* (paired improvement CI excludes zero, survives accumulator-shuffle, collapses under ablation). **FAIL — redundant** ⇔ *both-good* (Markov-only already sufficient ⇒ H0 not rejected). **FAIL — insufficient** ⇔ *both-fail* (H0 not rejected and representation inadequate at this tolerance/timing). **INCONCLUSIVE** ⇔ too few held-out timing conditions *or* the pair construction yields no tolerance-close pairs.
- **Verdict feeds:** **N1-D**.

---

## Part 6 — Experimental design principle

```
KNOWN EXPERIMENTAL HISTORY  (ground truth: n_src, coords, strength, timing, history)
        │
        ▼
FROZEN UTD SUBSTRATE  (produces A, M, D, B, S, transport, 6 accumulators, resource)
        │
        ▼
INDEPENDENT OBSERVATION / INTERPRETER  (receives ONLY its track's permitted channel)
        │
        ▼
RECOVERED INFORMATION  →  compared to ground truth on HELD-OUT conditions
```

**Interpreters are measurement instruments.** The permitted instrument family is pre-registered (Part 6.1); it is deliberately capacity-limited so that a positive result reflects *recoverable substrate information*, not decoder power.

### 6.1 Permitted interpreter family (pre-registered)
- **Finite candidate-model list (exhaustive; nothing else may be run):**
  1. closed-form statistics (Pearson/Spearman correlation, mutual information, nearest-reference/template matching);
  2. **linear** discriminant / least-squares (no polynomial or interaction terms);
  3. **logistic** regression (binary targets only);
  4. **nearest-centroid** classifier;
  5. **k-NN with `k` fixed at 3**.
- **Capacity bound (numeric).** Each model has **no hidden layers**; input dimension = the track's **permitted observation only** (`{M}` = 256 cells for a full-field task, or 1 for a single-cell task; joint = 5×256). **No feature engineering**: no expansions, interactions, learned embeddings, or any feature derived from a ground-truth variable, coordinate, seed, or label.
- **Feature access.** Models read **only** the track's declared observation boundary (Part 5). Anything outside it is a protocol violation.
- **Forbidden:** PPO, MARL, any RL policy, receiver reward, learned acting agents, deep networks, and any use of held-out labels to fit or select.
- **Model-selection rule.** Exactly **one** of the five candidates is selected **per track** on a **validation slice disjoint** from the held-out test set; the selected model, its selection score, and the 5-candidate comparison are **reported**. No candidate is added or swapped after seeing held-out results. *(Owner confirmation recorded at gate G-1, Part 13.)*

### 6.2 Leakage and shortcut controls (mandatory for every track)
1. **Position-only baseline** — can labels be recovered from absolute coordinates alone? (Neutralises trivial coordinate shortcuts; if position alone suffices, geometry claims are withdrawn.)
2. **Value-shuffle null** — permute observed field values across cells; recovery must collapse to chance.
3. **Label-shuffle null** — shuffle ground-truth labels; recovery must collapse to chance.
4. **Aggregate-only baseline** — `ΣM`, `peak_M`, `Σg(M)`; the interpreter must beat this to claim recoverability **beyond aggregate magnitude**.
5. **No-hidden-truth rule** — the interpreter never receives any ground-truth variable, coordinate set, seed, or configuration label.
6. **Held-out configurations** — report generalisation to unseen geometry/history, not fit-on-test.

---

## Part 7 — Baselines, negative controls, held-out protocol

| Element | Specification |
|---|---|
| Chance baseline | Majority-class rate (classification) / 0 explained variance (regression), reported per track |
| Trivial baselines | Position-only; aggregate-only (see Part 6.2) |
| Negative controls | Value-shuffle; label-shuffle; Markov-only (N1-D); single-field ablation (N1-B); single-accumulator ablation (N1-D) |
| Amplitude control | N1-C reported **per band**; high-amplitude claims require **high-amplitude witnesses** |
| Split | Calibration vs held-out, disjoint in the tested ground-truth variable, fixed before execution |
| Reporting | All splits, all seeds, all conditions reported — no favourable-seed selection |

---

## Part 8 — Pre-registered acceptance criteria (before execution)

Each track's verdict is PASS only if **all** its criteria hold. `INCONCLUSIVE` is reserved for genuinely unevaluable cases (e.g. too few occupied cells to support the statistic) and must be justified explicitly; it is not a soft-fail.

| ID | Track | Criterion (pre-registered) |
|---|---|---|
| **AC-N1-A** | N1-A | On **held-out** conditions, computed at the **condition level** (§4.3; `N ≥ 8` held-out conditions per class, else `INCONCLUSIVE`): (i) source-count recovery exceeds **both** the position-only **and** the aggregate-only baselines, with a 95% **condition-bootstrap CI whose lower bound exceeds chance**; (ii) `argmax_c M` recovers a true source cell above the position-only baseline; (iii) recovery **collapses to chance** under value-shuffle and label-shuffle nulls. |
| **AC-N1-B** | N1-B | On **held-out** conditions (§4.3), there exists a field subset whose **paired per-condition incremental** recovery over M-alone has a **95% condition-bootstrap CI excluding zero**, and which **survives leave-one-out ablation** (removing the contributing field returns recovery to the M-alone level). Fields whose CI includes zero — **including S** if the `S ≡ 0.5` prediction (§3.2) holds — are reported as **redundant** (a valid negative). Forward-selection and leave-one-out `Δ`s are both reported. |
| **AC-N1-C** | N1-C | **Claim 2 (carries the verdict):** on **held-out** conditions, a context-augmented estimator's paired incremental recovery over a **local-M-only** estimator has a **95% condition-bootstrap CI excluding zero**, **per amplitude band**, and **vanishes under context ablation**. **Claim 1 (descriptive, not sufficient):** `R²(M → context) < 0.90` and/or witness counts are reported per band but **do not** by themselves constitute a PASS. **Claim 3:** the increment persists on unseen geometries/orientations. Any claim beyond the plume skirt requires the increment in the intermediate/high bands; the 11B/11C low-amplitude confinement is preserved as a standing qualification. |
| **AC-N1-D** | N1-D | On **held-out** timing patterns (§4.3): (i) history class `H`/`τ` is recoverable from the accumulators with a 95% condition-bootstrap CI excluding chance; **and** (ii) the four measurements of §5-N1-D are reported — realised field similarity, Markov-only separability, the **paired** accumulator-augmented improvement (95% CI), and its **collapse under accumulator-shuffle and ablation**. The verdict is stated as one of the three pre-registered outcomes (*Markov-poor/accumulator-good* = positive; *both-good* = accumulators redundant; *both-fail* = history representation insufficient) — **the Markov baseline is not assumed to fail**. |
| **AC-N1-V** | all | Validity precondition: R-0 port identity re-asserted at `0.0`; the substrate, thresholds, and `impulse_magnitude` unchanged; deterministic digest reproduced; no hidden truth supplied to any interpreter. |

**Reporting rule.** A failed or ambiguous track is reported **as-is** (a valid negative). **No tuning to manufacture a positive.** Where a track cannot be evaluated on existing data, that is stated and a new-run requirement is recorded (Part 10).

---

## Part 9 — What remains frozen during N1

- No changes to the substrate equations, coefficients, thresholds, gates, transport rules, or update ordering.
- No coefficient fitting to improve results.
- No artificial memory-field injection; conditioning only via the HARVEST impulse path; `impulse_magnitude = 0.037` unchanged.
- No PPO, MARL, receiver policy, or reward engineering.
- No production/Minecraft integration.
- No modification of any prior Phase 9/10/11 spec, report, runner, or result.

---

## Part 10 — Data reuse vs new experiments required

| Track | Reusable from existing data | New experiment required? |
|---|---|---|
| **N1-A** | **Partial** — M-field maps exist (11B ×5, 11C ×1) for descriptive baselines and held-out *only if* the condition set is respected | **Yes** (minimal) — to supply a proper calibration/held-out split across `n_src`/geometry if the existing 6 fields are insufficient |
| **N1-B** | **No** — no per-window `A/D/B/S` archived | **Yes** — runs that archive full instantaneous state per window |
| **N1-C** | **Yes (descriptive)** — gradient/Laplacian/Moore stats are derivable from the archived M maps | **Yes (secondary)** only if intermediate/high-amplitude witnesses are needed beyond 11B/11C |
| **N1-D** | **No** — accumulators not archived | **Yes** — runs that archive the 6 accumulators per window **and** the designed close-current-field / different-history pairs |

**New-run budget (if authorized):** one observer/archiver that mirrors the frozen 11C runner and additionally dumps **full per-window state** (A, M, D, B, S, transport, the 6 accumulators) for the **C01–C25 core set** (§4.2) + the **expansion blocks** (§4.2.1: X, D, T, S, H) + the §4.4 pair-construction. No substrate change. **Exact run count = 102 condition runs** (25 core + 77 expansion, of which 8 are the four `H01–H04` history pairs; the deterministic-digest step is an identity re-check, not an extra sample). *(Owner decisions on G-2/G-3 recorded in Part 13.)*

**Reuse-first ordering (owner review).** N1-A and N1-C begin from the six archived 11B/11C M-field datasets (plus 11A) and only request new runs if the archived set cannot supply the required split; **N1-B and N1-D require new runs by construction** (no A/D/B/S or accumulator state is archived). **N1-D receives priority** as the track with the greatest potential agent-research significance.

---

## Part 11 — Required deliverable: the information inventory

At conclusion, N1 must deliver an evidence-based inventory (one row per question), each with a verdict `PASS / FAIL / INCONCLUSIVE` and explicit limitations:

| Question | Required conclusion |
|---|---|
| What does **M** encode? | identifiable information + limitations |
| What do **joint fields** encode? | incremental information beyond M |
| Does **neighbourhood context** matter? | independent contribution, **amplitude-qualified** |
| Do **accumulators** encode history? | recoverable temporal information |
| Does the representation **generalise**? | performance on unseen configurations |
| What is **redundant**? | fields/measurements adding no meaningful information |

A successful N1 does **not** automatically authorize MARL; it establishes what information is available to a downstream agent.

> **Scope caveat carried into the inventory (Scrutiny 2).** The row *"Do accumulators encode history?"* is answered **only** for the history classes and six accumulator readouts specified here. It must not be written up as a complete determination of temporal information, and its inference is **conditional on the specified configuration population** (Scrutiny 1).

---

## Part 12 — Authorization boundary

**Authorized work (only after separate, explicit execution authorization):**
- Auditing Phase 9/10/11 specifications, reports, scripts and artifacts (read-only).
- Creating the N1 observer/archiver and estimator harness (new files) that **reuse** the frozen substrate unmodified.
- Running the pre-registered condition set (Part 4) and the integrity checks (R-0…R-3).
- Producing `PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md` and preserving outputs (JSON + log).

**Not authorized:**
- Modifying the production Minecraft substrate or any frozen Python substrate/env module.
- Modifying any Phase 9/10/11 spec, report, runner, or result.
- Changing coefficients, thresholds, impulse magnitude, transport rules, field equations, or update ordering.
- Artificial field injection / direct memory writes.
- PPO, MARL, receiver policies, reward changes, trained acting agents.
- Minecraft launch; Git state changes (commit/branch/reset/stash/clean).
- Any information mechanism other than the four N1 tracks; four-source-and-higher sweeps are out of scope.

**Execution gate.** This specification must be **complete and frozen**, and the owner must (i) review this document, (ii) record decisions at gates G-0…G-5 (Part 13; **G-2/G-3 now resolved**), and (iii) grant **separate, explicit execution authorization**. A successful track result is **not** authorization for any subsequent phase (receiver, learning, integration).

---

## Part 13 — Review gates (decisions required before execution)

| Gate | Decision | Default in this spec |
|---|---|---|
| **G-0** | Confirm the **N1-A…N1-D** naming supersedes the earlier "N1-A…N1-F" placeholder (Part 0). | Proposed: supersede; four scoped tracks |
| **G-1** | Confirm the **permitted interpreter family** (Part 6.1): closed-form + shallow capacity-limited supervised probes; RL/PPO/MARL forbidden. | Proposed: as written |
| **G-2** | Authorize the **new-run budget** for N1-B/N1-D (Part 10) and confirm the **frozen condition list** (§4.2 + §4.2.1, **102 conditions**) / seed strategy / run count. | **RESOLVED (owner).** Enumerated core **C01–C25** preserved + expansion blocks (**102 conditions**, incl. the costed `H01–H04` pair set); deterministic digest re-check only (no seed inflation) |
| **G-3** | Confirm the **held-out split** (disjoint ground-truth variables) and the **statistical design** (§4.3). | **RESOLVED (owner): expand to ≥ 8 held-out per class (budget grows).** Expansion blocks (§4.2.1) give every categorical class ≥ 8; fine separations handled as a continuous covariate (§4.2.1); held-out separations {6,8,12} + orientations {D/A} (N1-A/B), held-out timing {τ_Q,τ_G} + symmetry C20 (N1-D); condition-level bootstrap CI |
| **G-4** | Confirm **amplitude-band reporting** is mandatory for N1-C and the plume-skirt qualification is retained. | Proposed: mandatory |
| **G-5** | Confirm the **N1-C three-claim split** (statistical non-redundancy = descriptive; held-out incremental recovery = verdict) and the **N1-D non-assumption of Markov failure** (three pre-registered outcomes). | Proposed: as written in §5 and Part 8 |

> **RESOLVED escalation (G-2 / G-3) — owner decisions recorded.** Both parametric conflicts flagged in the v1.2 draft are now closed, **without** silent edits and **without** any threshold change favouring a result:
> 1. **G-3 (sample vs budget) — resolved by expansion.** Owner decision: **expand to ≥ 8 held-out conditions per class; the budget grows.** Implemented as the **§4.2.1 expansion blocks** (C01–C25 preserved verbatim). Every **categorical** class (`n_src`, `orientation`, `timing`, `strength`) now has ≥ 8 members. **Fine separation classes `{4,6,8,12}` remain structurally unreachable at ≥ 8 on a 16×16 grid**; separation is therefore handled as a **continuous covariate**, recorded as a precise negative structural finding (§4.2.1), not tuned around.
> 2. **G-2 (pair-runs uncosted) — resolved by enumeration.** Owner decision: **add an enumerated pair-run set.** Implemented as the **separately named `H01–H04` history-contrast set** (§4.4: four pairs × two runs = 8 runs, matched total effort/input, pre-registered endpoint `T = 400`, pre-registered tolerance `tol_field = 0.10`, the four required comparisons, invalid pairs reported separately and never replaced adaptively). Total budget is now **102 condition runs**.
>
> No N1-A/B/C/D verdict is now gated on an unresolved parameter. Execution of the expanded set still requires **separate explicit authorization** (Part 12).

---

## Part 14 — Resource limits

| Limit | Value |
|---|---|
| Substrate modification | **0** (forbidden) |
| MATLAB/Python substrate runs | reuse-first; new runs = the frozen **102-condition set** (§4.2 core + §4.2.1 expansion + §4.4 `H01–H04`), at the G-2 budget |
| Peak RAM target | keep below ~200 MB; monitor RAM and CPU; hard abort on memory pressure |
| Grid | 16×16 (primary); 4×4 reference not compared as interchangeable |

---

## Appendix — Frozen constants (for execution)

```
grid                = 16×16 ; interior row y = 8 ; readout (SCFR) OFF
impulse_magnitude   = 0.037 (unchanged)
T_c = 300 ; T_r = 100 ; T = 400 ; dw = 25 ; windows = 16 ; seed = 0
sources (11C reuse) = [(4,8), (8,8), (12,8)]   # A, B, C
theta_trace = 1e-3 ; theta_occ = 1e-6 ; theta_peak = 1e-3
tol_M       = 0.05 * max(M_w)
tol_h       = max(0.10 * mean(h over occ), 5e-3)
context ops  = Stencil.memoryGradient (von-Neumann max-abs, no wrap/pad) ; 5-point Laplacian ; Moore mean/var
amplitude bands = low [0,0.1)·maxM ; intermediate [0.1,0.5)·maxM ; high [0.5,1]·maxM
conditions   = 102 enumerated = C01–C25 (§4.2) + expansion §4.2.1 (X 37, D 8, T 16, S 8, H 8)
               sites H{2,4,6,8,10,12,14}×y=8 ; D/A diagonals ; H-set = four pairs §4.4
effort E_s   = HARVEST duty cycle over [0,T) ; equal or 2:1 ; aggregate-matched control C21
timing       = τ_C [0,300) all ; τ_Q disjoint 300/n segments ; τ_G source k at [k·100, k·100+300)∩T
H-set (N1-D) = H01–H04, four pairs × 2 runs (8 runs) ; matched total effort & input per pair
               endpoint T=400 ; tol_field = 0.10 (per field, normalised) ; invalid pairs reported, not replaced
inference unit = one condition/run (NOT a cell) ; cluster = run ; bootstrap B = 10 000 over held-out conditions
min held-out conditions per class = 8 (else INCONCLUSIVE) ; chance = 1/n_classes
state vector = A, M, D, B, S, transport, memoryTimerSeconds, stabilityTimerSeconds,
               burstEwma, activationExposure, flowExposure, extentE   (+ harness resource)
obs boundary = [A,M,D,B,S,resource_norm]×(self+4 vN neighbours) + position(2)  — accumulators EXCLUDED
substrate refs for R-0 = scripts/java_ref/out/java_traj_{mining,sparse,stress,stable}.csv
```

**End of pre-registered specification. Execution requires separate explicit owner authorization.**

---

## Provenance & integrity of this specification

- **Read-only audit.** This specification was produced by reading (no modification): `java_faithful_substrate.py`, `faithful_marl_env.py`, `phase10_scfr_env.py`, `run_phase11b_multisource.py`, `run_phase11c_threesource.py`, `phase11b_multisource.json`, `phase11c_threesource.json`, and the Phase 9 / 10 / 11A / 11B / 11C reports and specs.
- **No simulation was run** to produce this document. No training. No Minecraft. No Git state change. The frozen substrate is untouched.
- **Evidence classes:** the audit content is ANALYTICAL (source-level); the reused datasets are LIVE OBSERVED. The `S ≡ 0.5` statement (Part 3.2) is an **analytical prediction to be empirically re-tested**, not an assumed fact.
- **Standing qualification preserved:** the 11B/11C low-amplitude (plume-skirt) neighbourhood result is carried forward as a hypothesis, not a general property.

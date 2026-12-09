# PHASE 11C — Natural Three-Source Structure Confirmation
## Execution Report (N1 isolation) — against pre-registered protocol v1.0 + Amendment A

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Protocol (frozen, unmodified except Amendment A):** `PHASE11C_NATURAL_THREE_SOURCE_STRUCTURE_SPEC.md` (v1.0 + Amendment A)
**Depends on:** `PHASE11A_EXISTING_FIELD_CHARACTERIZATION_REPORT.md`; `PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_SPEC.md` (v1.1) and `PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_REPORT.md`
**Evidence class:** LIVE OBSERVED (deterministic; reproducible digest below), on the frozen Python port of the Java production substrate — **not** live Minecraft.
**Artifacts produced (new files):** `scripts/run_phase11c_threesource.py`, `scripts/phase11c_threesource.json`, `scripts/phase11c_threesource.log`, this report.
**Run accounting:** 5 env executions total (Part 11 of the protocol) — 1 primary three-source run (`T1`) + 1 integrity-only determinism re-execution of `T1` + R-1 (2 executions: three-agent-with-B/C-inactive and the `n_agents=1` reference) + R-2 (1 × 120-step execution). No additional configuration, no sweep.

> **Pre-registration clause honoured.** Every threshold, coordinate, separation, schedule and acceptance criterion was fixed **before** execution. No threshold was changed after observing data. **Amendment A changed reporting/interpretation only** (spatial association vs causal attribution) — no configuration, threshold, or schedule change. No parameter fitting, no artificial field injection, no substrate modification, no interpreter, no receiver/PPO/MARL, no Minecraft launch, no Git state change.

---

## Verdict summary (four INDEPENDENT verdicts — never merged)

| Verdict | Basis | Outcome |
|---|---|---|
| **11C-1 — Three-source structural formation** | AC1 (≥3 peaks, bijective spatial association) ∧ AC2 (all 3 pairwise `r ≥ 0.5`) ∧ AC3 (all 3 pairwise `sep ≥ 2` & `saddle_ratio ≤ 0.5`) | **PASS** |
| **11C-2 — Three-source structural persistence** | AC4 (label-invariant three-peak persistence ≥ `K_persist = 4`, including rest) | **PASS** |
| **11C-3 — Neighbourhood non-redundancy** *(secondary / exploratory)* | Part 8 (same-M / different-neighbourhood) | **PASS** — **with a first-order amplitude qualification** (low-amplitude plume skirt only; no high-amplitude witness) |
| **AC5 — Implementation and physical validity** | R-0 / R-1 / R-2 / R-3 + impulse unchanged | **PASS** |

These four outcomes were computed and are reported **separately**. A failure of 11C-3 would **not** invalidate 11C-1/11C-2 (spec Part 8). The honesty constraint is preserved: **no threshold was tuned**; all results are reported as observed.

---

## Part 1 — Executive findings

1. **Three comparable, separated, source-associated memory peaks form and persist.** From window 3 (t = 75) to the final window 16 (t = 400), the frozen substrate holds **exactly three** strict local maxima, located at the three conditioned sites `(4,8)`, `(8,8)`, `(12,8)`. All three pairwise comparability ratios stay `≥ 0.9949` (criterion ≥ 0.5), each pairwise valley is deep (`saddle_ratio ≤ 0.00163`, criterion ≤ 0.5), and the measured separations equal the pre-registered geometry exactly (A–B Cheb 4 / Euc 4.00; B–C Cheb 4 / Euc 4.00; A–C Cheb 8 / Euc 8.00). **11C-1 = PASS.**
2. **The three-peak configuration persists across 14 consecutive windows (w3–w16), spanning the entire rest phase.** The peak set survives the 100-step rest with only mild decay (aggregate M-sum 0.30118 at end-conditioning → 0.29283 final, ≈ 2.8 % loss). **11C-2 = PASS.**
3. **The substrate does NOT collapse three-source input to one or two hotspots** at any post-onset window; `n_peaks = 3` at every window from w3 onward.
4. **Neighbourhood non-redundancy is present but confined to the low-amplitude plume skirt.** `R²(g | cubic rank(M)) = 0.815 < 0.90` (criterion threshold); there are **448 qualifying same-M/different-neighbourhood pairs**, **all** in the low-amplitude band (0 intermediate, 0 high). **11C-3 = PASS by the pre-registered criterion**, with the qualification that **no high-amplitude witness was found** (reported honestly in Part 7).
5. **Peak↔source correspondence is spatial association, NOT causal attribution.** Each peak is *nearest to a different* source (bijective), establishing geometric correspondence. This experiment does **not** independently prove that each source *produced* its nearest peak (Amendment A; Part 8a). **No extra runs were added** to strengthen causal attribution.
6. **No integrity failure.** R-0, R-1, R-2 all PASS at `0.0`; the `T1` digest reproduced exactly under re-execution (`ac26f98fbf56…`).

---

## Part 2 — Files inspected and exact frozen identity

**Inspected before execution (read-only):**
- `PHASE11C_NATURAL_THREE_SOURCE_STRUCTURE_SPEC.md` (the governing frozen protocol).
- `PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_SPEC.md` (v1.1) and `PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_REPORT.md`.
- `scripts/run_phase11b_multisource.py` (two-peak reference runner; the five methodological weaknesses C-1…C-5 originate here — see protocol Part 13).
- `scripts/phase11b_multisource.json` (11B integrity + final verdicts).
- Frozen substrate / env: `scripts/java_faithful_substrate.py`, `scripts/faithful_marl_env.py`, `scripts/phase10_scfr_env.py`.
- Java reference trajectories for R-0: `scripts/java_ref/out/java_traj_{mining,sparse,stress,stable}.csv` and `scripts/py_traj_*.csv`.

**Frozen identity.** The substrate used is the Python port, not live Minecraft. It is asserted against the **stored Java reference trajectories** (R-0). R-0 is a **port-identity** re-assertion and is **not** live-Minecraft validation. No substrate equation, coefficient, threshold, transport rule, or update ordering was modified; `impulse_magnitude = 0.037` was unchanged.

---

## Part 3 — Preregistered configuration (executed exactly as frozen)

| Item | Value (as run) |
|---|---|
| Grid | **16×16**, interior row `y = 8`; readout (SCFR coupling) **OFF** |
| Sources | **A = (4,8)**, **B = (8,8)**, **C = (12,8)** — symmetric about `x = 8` |
| Number of agents | **3** (one fixed site each) |
| Conditioning `T_c` | **300** steps, all three HARVEST simultaneously every step |
| Rest `T_r` | **100** steps, all three REST |
| Total `T` | **400** steps |
| Observation stride `Δw` | **25** steps → **16** windows (t = 25, 50, …, 400) |
| Conditioning effort | **E = 300 impulses/source** (equal; measured `n_impulse = (300, 300, 300)`) |
| Impulse magnitude | **0.037** (unchanged) |
| Coupling / readout | OFF — field observed raw |
| Seed | `seed = 0`; staged frozen-snapshot update |

**Geometry (theory = measured, exactly):**

| Pair | Δx | Δy | Chebyshev (theory / measured) | Euclidean (theory / measured) |
|---|---|---|---|---|
| A–B (4,8)-(8,8) | 4 | 0 | 4 / **4** | 4.00 / **4.00** |
| B–C (8,8)-(12,8) | 4 | 0 | 4 / **4** | 4.00 / **4.00** |
| A–C (4,8)-(12,8) | 8 | 0 | 8 / **8** | 8.00 / **8.00** |

The configuration is **isoceles-collinear, not equilateral** (two adjacent separations 4.00/4.00 vs the outer 8.00/8.00); the three pairs are reported separately and are not described as geometrically equivalent.

**Thresholds (frozen Phase 11B values, generalised to all three pairs):** `θ_trace = 1e-3`, `θ_occ = 1e-6`, `θ_peak = 1e-3`, `tol_M = 0.05·max(M_w)`, `tol_h = max(0.10·mean(h over occ), 5e-3)`, `K_persist = 4`, `r_min = 0.5`, `saddle_ratio_max = 0.5`, min Chebyshev separation `= 2`, `R²` residual threshold `= 0.90`.

---

## Part 4 — Integrity reductions (AC5) — all PASS before measurement

| Reduction | Definition | Result |
|---|---|---|
| **R-0** port identity | frozen port vs stored Java reference trajectories (`java_ref/out`), scenarios `mining` / `sparse` / `stress` / `stable`; fields A, M, D, B, S + 6 accumulators + transport | **PASS** — overall max\|Δ\| = **0.0** (all four scenarios 0.0), over **611,369** comparisons |
| **R-1** single-source reduction | three-agent runner with **B and C inactive** vs a direct `n_agents = 1` fixed-site run at A (seed 0, fresh reset, A = HARVEST on [0, T_c) then rest, one `env.step`/timestep, windows `Δw = 25`, 16 windows) | **PASS** — max state-field Δ = **0.000e+00**, max resource Δ = **0.0**, max externalInput Δ = **0.0**, over **49,152** field comparisons across 16 windows; no cross-agent contamination |
| **R-2** zero-impulse no-op | all three agents REST for 120 steps ⇒ field must stay at initial | **PASS** — max Δ from initial = **0.000e+00** |
| **R-3** determinism | re-execute the primary run `T1` exactly once and compare complete traces + SHA-256 digests | **IDENTICAL** — `ac26f98fbf568f8445bec5f4f95e04758bc264d077d1190ba904714d8cf7db8b` reproduced exactly |

`impulse_magnitude = 0.037` unchanged (`impulse_magnitude_unchanged = true`); conditioning exclusively via the HARVEST impulse path; no direct memory-field injection.

**AC5 = PASS** → all downstream measurements are trusted.

---

## Part 5 — Primary three-source results (T1) — complete time series

**Per-window peak count and structure** (window `w` ↔ t = 25·w):

| w | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `n_peaks` | 0 | 0 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| `three_peak_ok` | – | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `min_pair_ratio` | – | – | .9992 | .9987 | .9982 | .9977 | .9973 | .9969 | .9965 | .9962 | .9960 | .9957 | .9953 | .9951 | .9950 | **.9949** |
| `max_pair_saddle_ratio` | – | – | 2e-6 | 9e-6 | 2e-5 | 4e-5 | 7e-5 | 1.3e-4 | 2.1e-4 | 3.2e-4 | 4.5e-4 | 5.9e-4 | 7.9e-4 | 1.0e-3 | 1.3e-3 | **1.6e-3** |
| `min_pair_sep_cheb` | – | – | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| `assoc_bijective` | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `R²(g\|rank M)` | – | – | .094 | .094 | .095 | .861 | .839 | .840 | .840 | .840 | .840 | .840 | .824 | .824 | .814 | .815 |

**Aggregate memory** `M_sum` per window: `0.000, 0.0004, 0.0178, 0.0423, 0.0679, 0.0945, 0.1225, 0.1531, 0.1853, 0.2186, 0.2531, 0.2887` (w1–w12, conditioning) → `0.3012, 0.2987, 0.2958, 0.2928` (w13–w16, rest). The field retains ≈ 97.2 % of its end-conditioning mass through the 100-step rest.

**Occupied cells** `n_occ` (M > θ_occ) per window: `0, 3, 15, 15, 15, 29, 37, 37, 37, 37, 37, 37, 41, 41, 57, 57`.

**Onset.** The first observable memory appears at w2 (t = 50, `M_max = 1.4e-4`, below θ_peak); the three peaks cross θ_peak at **w3 (t = 75)** and remain thereafter — consistent with the slow, gated M-formation behaviour established in Phases 8–11.

**Final-window peak inventory (t = 400):**

| Peak | Coordinate | M | Nearest source | Distance |
|---|---|---|---|---|
| 1 | (8,8) | 0.0824631 | **B** | 0.0 |
| 2 | (12,8) | 0.0820595 | **C** | 0.0 |
| 3 | (4,8) | 0.0820454 | **A** | 0.0 |

**Final-window pairwise metrics:**

| Pair | r | sep (Cheb / Euc) | saddle | saddle_ratio |
|---|---|---|---|---|
| B–C | 0.99511 | 4 / 4.00 | 1.3376e-4 | 0.001630 |
| B–A | 0.99494 | 4 / 4.00 | 1.3371e-4 | 0.001630 |
| C–A | 0.99983 | 8 / 8.00 | 1.3371e-4 | 0.001630 |

**Spatial snapshot — final M-field (M / max(M), 10-level shade; `@` = ≈max):**

```
(blank rows above y=8 omitted; only the interior row carries signal)
 y=8:   .  .  :  =  @  =  .  =  @  =  .  =  @  =  :  .
```
Row `y=8` (x = 0…15): `0.000000, 0.000001, 0.000051, 0.003305, 0.082045, 0.004120, 0.000134, 0.004188, 0.082463, 0.004188, 0.000134, 0.004122, 0.082059, 0.003333, 0.000051, 0.000001`. The three peak cells sit exactly on the three sources; their immediate neighbours carry ≈ 5 % of the peak (e.g. (5,8)/max = 0.0500), and two cells away the value collapses to ≈ 5e-5. The field is **sharply trimodal with a very narrow skirt**, matching the 11B "bimodal" character.

---

## Part 6 — Three-peak formation (AC1 / AC2 / AC3)

- **AC1 — three-peak formation.** Final window: `n_peaks = 3`, `assoc_bijective = true` (peaks at (4,8)/(8,8)/(12,8) map bijectively to A/B/C at distance 0.0 each). Also true at every window w3–w16. **PASS.**
- **AC2 — three-peak comparability.** All three pairwise ratios at the final window: `0.99511, 0.99494, 0.99983` — all `≥ 0.5`. There is **no negligible third peak** (the weakest is within 0.5 % of the strongest). **PASS.**
- **AC3 — spatial separation.** All three pairwise Chebyshev separations `= 4, 4, 8` (all `≥ 2`); all three `saddle_ratio = 0.001630` (all `≤ 0.5`, deep valleys). The three peaks are genuinely separated by low-M saddles, **not** one broad plateau counted three times. **PASS.**

**11C-1 = PASS** (AC1 ∧ AC2 ∧ AC3).

---

## Part 7 — Three-peak persistence (AC4)

Under **label-invariant** matching (minimum-total-distance bijection between consecutive windows' peak sets; magnitude order is not used for identity):

- **Best consecutive qualifying run = 14 windows**, spanning w3–w16 (t = 75 … 400). Criterion `K_persist = 4` is exceeded by a wide margin.
- **Persistence includes the rest period** (`includes_rest = true`): the three peaks survive the full 100-step rest with only mild decay.
- The peak locations stay fixed at the source cells (within ±1 cell) throughout; `assoc_bijective` holds at every window from w3.

**11C-2 = PASS.**

*Phases (spec Part 6a, reported separately):* **formation** (w1–w12; three-peak present in 10 of them, from w3), **coexistence** (w12, end of conditioning), **decay** (w13–w16; three peaks still present, all `three_peak_ok`).

---

## Part 8 — Neighbourhood non-redundancy (Part 8, secondary / exploratory)

**This analysis is secondary and is NOT merged with 11C-1/11C-2.** Thresholds unchanged from 11B: `tol_M = 0.05·max(M_w)`, `tol_h = max(0.10·mean(h over occ), 5e-3)`, residual criterion `R² < 0.90`.

**Result (final window).**

| Quantity | Value |
|---|---|
| Qualifying same-M / different-neighbourhood pairs | **448** (near-threshold pairs `\|Δh\| ≥ 0.5·tol_h`: 440) |
| Both members **interior** (`2 ≤ x,y ≤ 13`) | **418 / 448** — witnesses are **not** a boundary-geometry artefact |
| Amplitude bands (low / intermediate / high) | **448 / 0 / 0** |
| Max gradient difference `max\|Δh\|` | 0.07876 (≈ the peak height) |
| `Spearman(M, g)` | 0.9695 |
| `R²(g \| cubic rank(M))` | **0.8152 < 0.90** → criterion met |
| `1 − R²` (h-variance not explained by monotone M) | 0.1848 |

**⚠ First-order amplitude qualification (reported as-is).** **Every** qualifying pair has at least one member in the **low-amplitude plume skirt** (`< 0.1·max(M)`); there are **zero** intermediate- and **zero** high-amplitude witnesses. The demonstrated non-redundancy is real and mostly cross-plume, but it amounts to the discrimination "is this near-zero-memory cell adjacent to a trace?" (a near-zero-M cell next to a conditioned site, gradient ≈ peak, paired with a slightly-larger-M cell in a flatter neighbourhood, gradient ≈ 0). **Near the peaks themselves, local M remains locally sufficient** — no same-M / different-neighbourhood witness was found at high amplitude. Consistent with Phase 11B, whose qualifying witnesses were also confined to the plume skirt.

**Mandatory non-claim.** The presence of a qualifying pair does **not** establish receiver usefulness (a later, separately-gated phase). Symmetrically, the low-amplitude confinement does **not** prove that high-amplitude neighbourhood information is absent — it is **"not demonstrated in this configuration."** Neither a coarse-grid effect nor insufficient statistical power at high M can be excluded.

**11C-3 = PASS** (by the pre-registered criterion), **with the low-amplitude qualification above**.

---

## Part 8a — Spatial association vs causal attribution (Amendment A — mandatory distinction)

The AC1 source-association rule assigns each detected peak to its **nearest** conditioned source. This establishes **geometric correspondence only**. The two claims are reported strictly separately:

| Claim | Definition | Established by Phase 11C? |
|---|---|---|
| **Spatial association** | Each peak is nearest to a **different** one of the three conditioned sources (bijective nearest-source assignment). | **YES** — peak (4,8)↔A, (8,8)↔B, (12,8)↔C, each at distance 0.0; bijective at every window from w3. |
| **Causal attribution** | The corresponding source actually **produced** that peak (rather than the peak arising from transport, overlap, or another source). | **NO — not established by this experiment.** Nearest-source assignment alone does not prove causation; independent controls (per-source ablation, ordered conditioning, or transport-tracing) would be required and are **out of scope** for this phase. |

**Rules applied:**
1. The bijective nearest-source result is reported above as **spatial association**, explicitly labelled as such.
2. **No** statement or implication is made that a peak was *causally* produced by its nearest source. Causal attribution is **not established** by this experiment.
3. **No extra experimental runs** were added to strengthen causal attribution (deferred to a later, separately-authorised phase).
4. Phase 11B's *design-level* plausibility argument (each site physically received its own equal impulse stream) is cited **as context only**; the AC1 result remains **spatial association**, not proof of causation.

---

## Part 9 — Reproducibility digest (SHA-256)

Digest = SHA-256 over all per-window M-fields (17-sig-digit round-trip) concatenated with the final full-state vector (A, M, D, B, S + 6 accumulators + transport, all 256 cells).

| Run | SHA-256 |
|---|---|
| `T1` (primary three-source) | `ac26f98fbf568f8445bec5f4f95e04758bc264d077d1190ba904714d8cf7db8b` |
| `T1` (integrity-only re-execution, R-3) | `ac26f98fbf568f8445bec5f4f95e04758bc264d077d1190ba904714d8cf7db8b` — **identical** |

The re-execution is an **integrity check only** and is **not** treated as an additional independent experimental configuration.

---

## Part 10 — Deviations, anomalies and limitations

1. **No deviations from the frozen protocol.** The single preregistered configuration ran exactly as specified; 5 env executions (Part 11); no sweep; no threshold change.
2. **Delayed onset (expected, not an anomaly).** M remains at/near zero for the first two windows (t = 25, 50) and crosses θ_peak at w3 (t = 75). This is the established slow, gated M-formation behaviour, consistent with Phases 8–11 — not a defect. A single primary configuration cannot resolve whether three-source formation *would* onset even later under a different schedule; that is out of scope here.
3. **Simulation-only.** All evidence is from the zero-divergence Python port (R-0 re-asserted at 0.0 against stored Java reference trajectories). **No live Minecraft run was performed** (forbidden).
4. **Neighbourhood non-redundancy is amplitude-confined** (Part 8) — the principal caveat; reported, not tuned around.
5. **No receiver / no utility claim.** 11C is generation-and-characterisation only: a structure existing in the substrate is **not** evidence of task utility or that the field "carries usable information" for an agent. That is a later, separately-gated phase.
6. **No causal claim** for peak↔source correspondence (Part 8a).

---

## Part 11 — What remains untouched / unauthorized

The following were **not** built, run, or modified, and remain **unauthorized**:
- Interpreters N1-A…N1-F; N2 (joint-field); N3 (temporal-history/accumulator) work.
- Receiver policies, reward changes, PPO / MARL training, any learning integration.
- Production Minecraft substrate; the frozen Python substrate (`java_faithful_substrate.py`, `faithful_marl_env.py`, `phase10_scfr_env.py`); the Phase 11B spec / report / runner / results.
- Coefficients, thresholds, `impulse_magnitude`, transport rules, field equations, update ordering.
- Additional configurations, source-count sweeps, **four-source or higher** experiments.
- Minecraft launch; Git state changes (commit / branch / reset / stash / clean).

---

## Part 12 — Decision-gate position and final authorization status

| Item | Status |
|---|---|
| Phase 11C specification | Written and preregistered (v1.0 + Amendment A) |
| Phase 11C experiment | **Executed** (1 primary configuration + R-3 re-execution) |
| New runner | **Created** — `scripts/run_phase11c_threesource.py` |
| Three-source results | **Recorded** — `phase11c_threesource.json` + `phase11c_threesource.log` |
| 11C-1 formation / 11C-2 persistence / 11C-3 non-redundancy / AC5 | **PASS / PASS / PASS (low-amplitude) / PASS** |
| Four-source or higher | Excluded |
| Receiver development and PPO/MARL | Excluded |
| Minecraft validation | Excluded |

**Execution ends here (mandatory stop-and-report).** A successful Phase 11C result establishes a **bounded three-source structural capability only**, and is **NOT authorization** for any subsequent phase.

**Owner roadmap (for context; each step separately gated):**
1. **Phase 11C — Three-source confirmation** — *DONE (this report).*
2. **N1 information interpretation** — investigate what information can actually be extracted from the established substrate fields; keep the neighbourhood non-redundancy limitation (low-amplitude confinement) visible.
3. **Receiver experiments** — test whether an agent can use the substrate's information to make useful decisions.
4. **Learning integration** — PPO/MARL only after the receiver and information pathway have meaningful evidence.
5. **Minecraft validation** — establish that the demonstrated behaviour also occurs in the actual game environment.

> Strategic note carried from the owner's authorization: stop spending effort proving the substrate *can* produce interesting fields; progress toward demonstrating that those fields **carry usable information**. Phase 11C closes the "can it produce three fields?" question; the next authorized step is the **N1 information-interpretation** phase.

**End of Phase 11C report.**

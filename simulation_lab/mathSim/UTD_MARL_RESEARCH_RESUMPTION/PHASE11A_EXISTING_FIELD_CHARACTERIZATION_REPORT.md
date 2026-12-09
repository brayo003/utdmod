# PHASE 11A — N1 Spatial Information: Existing-Field Characterization Audit

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/` (plus archived live-validation data elsewhere in the repo, inventoried in Part 2).
**Scope:** Phase 11A only — **strictly READ-ONLY**. No source, coefficient, threshold, equation, readout or experiment output was modified. No new simulation was started. No PPO/MARL training. No Minecraft launch. No Git state change. No file in the research tree was created, renamed, moved, or overwritten except this report.
**Evidence class:** **LIVE OBSERVED / ARCHIVED-OBSERVED** — every statistic is recomputed in-memory from existing artifacts; every value identifies its source dataset.
**Phase 10 protection:** PID `551057` verified **not running** (`ps` → no such process). Its final artifact `phase10_scfr.json` (written `2026-12-08 17:33:58`, 30/30 condition-passes) is included as **one additional, verified producer configuration** (Q-C15, D1).

**Central question (from the Phase 11 brief):** Can the UTD substrate naturally produce persistent spatial structures whose information is not adequately described by local memory magnitude M or aggregate memory measurements?

---

## Part 1 — Executive findings

1. **Every available producer produces exactly one local maximum.** Across 10 distinct datasets spanning the pure-Python sim lab (4×4, 5×5, 16×16) and the archived live Minecraft validation (chunk-level), **no field exhibits two or more comparable, coexisting memory peaks**. Peak counts are 1 in every non-vacuous case.

2. **Field geometry is producer-independent.** Six very different scripted producer policies (`camp`, `intermittent2`, `patrol_dwell`×2, `move_harvest_alt`, `resource_greedy`) plus live gameplay and `random` **all** yield the same qualitative field: a single smooth hotspot with monotone-ish decay. Peak magnitude varies over two orders of magnitude (0 → 0.183), but the *shape class* does not. For single-source conditioning this is **representative of normal substrate output**, not a quirk of one policy.

3. **On the physical plume, gradient is NOT perfectly redundant with M — the Phase-10 figure was inflated by denormal "dust".** Phase 10 reported `Spearman(M,h)=0.9996`. That value was computed over all 256 cells, **54 of which carry denormal-scale M (≥1e-12) and most of which are numerically zero**. Restricted to the physical plume (18 cells, M>1e-6), `Spearman(M,h)=0.9245`, `Pearson=0.559`, and the map `M→h` is **non-monotone**. So the whole-grid redundancy figure is an artifact of including dust; the plume is only *strongly*, not perfectly, M-describable.

4. **No same-M / different-neighbourhood case is demonstrated.** Within explicit M-tolerance, the neighbourhood descriptors (gradient, Moore mean/variance) are tightly clustered: close-M cells have close neighbourhoods. The apparent non-monotonicity is **across** large M differences (different-M→same-h), not same-M→different-neighbourhood. `M→h` remains approximately single-valued on each field, i.e. h is *largely recoverable* from local M. No mathematical proof of **exact** redundancy is claimed (per the brief).

5. **Temporal persistence is high but carries no multi-peak structure.** In the live series, the spatial ordering of chunks is essentially frozen (consecutive-window Spearman 0.95–1.00 over thousands of ticks), and a single chunk holds the maximum for nearly the entire run. The one dataset with three cluster groups (live phase4) shows them activating **sequentially**, never coexisting as comparable peaks.

6. **Decisive gap: no experiment ever produced multiple spatially separated conditioning sources.** Every producer conditions a single patch. The substrate's capacity to preserve *distinguishable* multi-source structure is therefore **not tested by any existing data**.

7. **Verdict.** For single-source conditioning: **spatial complexity is not observed**. Whether the substrate *can* produce non-redundant structure under multi-source input is **data-insufficient to determine**. Local M is **strongly predictive but not proven fully sufficient**. → Recommendation: **A (proceed to Phase 11B)**, narrowly scoped to the multi-source generation question (Part 10).

---

## Part 2 — Dataset inventory

Search covered: all `.json/.jsonl/.csv/.txt` in the research `scripts/` tree; repo-wide scan for `nbt/csv/npy/npz/h5/jsonl/mca/dat`; coordinate-keyed map detection in every JSON; and the live-validation reconstruction tree. Only artifacts containing an actual **spatial memory field** (grid or coordinate-keyed map, or per-chunk time series) are listed as usable; aggregate-only summaries are listed as *not usable*.

### Usable spatial-field datasets

| ID | Dataset (path) | Provenance | Resolution / extent | Fields | Producer / input | Completeness |
|---|---|---|---|---|---|---|
| **D1** | `scripts/phase10_scfr.json` → `producer.M_map` | Phase 10 SCFR-B, final run `2026-12-08 17:33:58` | **16×16** | M (hand-off snapshot) | `patrol_dwell10`, coupling OFF, 500 steps | full 1 snapshot |
| **D2** | `scripts/stage3_memory_role.json` → `producer.handoff_M_map` | Phase 8 Stage 3 | 4×4 | M | `patrol_dwell10`, 500 steps | full 1 snapshot |
| **D3** | `scripts/stage3b_spatial_information.json` → `producer.M_map` | Phase 8 Stage 3B | 4×4 | M | same producer (values **bit-identical to D2**) | full 1 snapshot |
| **D4** | `scripts/phase6_stageB_production.json` → `trajectories[*].final_M_map` | Phase 6 Stage B | 4×4 | M | **6 policies** × seeds (`camp`, `intermittent2`, `patrol_dwell`×2, `move_harvest_alt`, `resource_greedy`, `random`×8) | 14 finals |
| **D5** | `scripts/phase6_stageA_probe.json` → `A3_spatial.m_map` | Phase 6 Stage A spatial probe | 5×5 | M | **single-cell** conditioning (center [2,2]) | full 1 snapshot |
| **D6** | `validation/UTD_DYNAMICAL_VALIDATION_01/substrate_reconstruction/field_evolution_phase3.jsonl` | Live Minecraft validation | 3 chunks; 1 033 ticks | A,M,D,B,S,h-exposures,accumulators | live gameplay | partial (3 chunks) |
| **D7** | `…/field_evolution_phase4.jsonl` | Live Minecraft validation | 8 chunks (3 clusters); 1 004 ticks | as D6 | live gameplay | partial (8 chunks) |
| **D8** | `…/field_evolution_rest.jsonl` | Live Minecraft validation | 3 chunks; 3 925 ticks | as D6 | live gameplay (rest/idle) | partial (3 chunks) |
| **D9** | `…/field_evolution_phase6.jsonl` | Live Minecraft validation | 5 chunks; 1 401 ticks | as D6 | live gameplay | partial (5 chunks) |
| **D10** | `archieve/INNA_FORENSIC_RESULTS/substrate_state.csv` | INNA forensic extraction | 58 chunks (`x∈[-15,9]`, `z∈[-24,1]`) | full substrate state | live gameplay | single time snapshot, 58 chunks |

### Relevant non-spatial records (temporal, single-location — *not* usable as spatial fields)

- `scripts/phase7_stageQ2a_informativeness.json` (3.4 MB `samples`), `phase6_stageA_probe.json` A1/A2/A4/A5 (single-cell temporal series), `run/marl_revised/…/run_python_variants/V*_{single_block,timeseries}.csv` (`tick,phase,A,M,D,B,S` — one location), `analysis/S_CHANNEL_…/raw_filtered/*.jsonl` (perturbation events, no fields).

### Aggregate-only (explicitly **not** usable for spatial topology)

`causal_memory_results.json`, `phase4_results.json`, `phase5*.json`, `phase6_stageC/D`, `phase7_stageQ1`, `stage2_interaction_models.json` — scalar/per-seed summaries, no memory grid.

### Un-extracted but existing source

The production mod persists substrate state via `RegionPersistentState` / `ChunkTensionData` (NBT) inside world saves (`run/world_session2_coal_ready/`, `analysis/AWE_LIVE_VALIDATION/EXP002_PRIOR_ATTEMPTS/world-20261125-2311/`). These are region `.mca` files; **no extracted, analyzable full-field artifact exists** beyond D6–D10. The present world saves observed are small (≤4 region files ≈ a few chunks). Flagged as a limitation (Part 8); **not extracted** here to remain within a read-only, one-audit scope.

> **Comparability caveat (honoured):** D6–D10 are from the **live Java production substrate**; D1–D5 are from the **bit-identical Python port**. Their absolute M magnitudes are **not compared as interchangeable**; D6–D10 are used only for *shape class, peak count, and persistence*, which are scale-relative. D2 ≡ D3 (same hand-off); their 4×4 fields are reported once.

---

## Part 3 — Spatial topology

Neighbourhood definition for "local maximum": cell ≥ all in-grid Moore neighbours, value > 1e-3 (trace scale). Occupancy thresholds are reported explicitly; sensitivity is given.

| ID | Grid | max M | ΣM | occ(>1e-3) | **# local maxima** | peak location | spatial extent |
|---|---|---:|---:|---:|---:|---|---|
| D1 | 16×16 | 0.02546 | 0.08301 | 4 (54 @ >1e-12; 18 @ >1e-6) | **1** | (row 8, col 0) | corner plume, ~4×4 |
| D2/D3 | 4×4 | 0.03102 | 0.11220 | 6 | **1** | (2,0) | left-edge plume |
| D4 `camp` | 4×4 | **0.18261** | 0.27376 | 5 | **1** | (0,2) | single blob |
| D4 `intermittent2` | 4×4 | 0.05103 | 0.05969 | 4 | **1** | (0,2) | single blob |
| D4 `patrol_dwell` | 4×4 | 0.03102 | 0.11220 | 6 | **1** | (0,2) | ≡ D2 |
| D4 `patrol_dwell` | 4×4 | 0.01870 | 0.06495 | 4 | **1** | (0,2) | single blob |
| D4 `move_harvest_alt` | 4×4 | 0.00219 | 0.00454 | 2 | **1** | (0,2) | minimal |
| D4 `resource_greedy` | 4×4 | 7.8e-6 | 1.0e-5 | 0 | 0 | — | no trace |
| D4 `random`×8 | 4×4 | ~0 | ~0 | 0 | 0 | — | no trace |
| D5 | 5×5 | 0.04852 | — | 1 | **1** | center (2,2) | radial rings |
| D6 | chunks | 0.787 | — | — | **1** (per time) | chunk (3,23) | 3 chunks |
| D7 | chunks | 0.084 | — | — | **1** (per time) | chunk (9,25) | 3 clusters (sequential) |
| D8 | chunks | 0.031 | — | — | **1** (per time) | chunk (21,27) | 3 chunks |
| D9 | chunks | ~1e-34 | — | 0 | 0 | — | decayed |
| D10 | 58 chunks | 0.732 | — | 9 (>1e-3) | **1 dominant** | (-14,-24) cluster | 1 hot cluster + 1 minor |

**Findings.**

- **Peak count = 1 in every non-vacuous dataset.** No field shows two comparable, spatially separated, coexisting peaks.
- **Concentration is single-dominant.** D10 has a primary cluster (0.732, 0.427, 0.334, 0.214) plus a **much weaker** secondary group at (9,-8)=0.041, (8,-8)=0.027 — an order of magnitude smaller; not a comparable second source.
- **No saddle/valley structure between comparable peaks** exists in any field (there is only one peak).
- **Boundaries exist and are sharp.** The dominant gradient feature in D1 is the **plume edge** where M drops to the denormal floor; this edge, not local magnitude, drives the gradient field (Part 4).

**Sensitivity.** D1 occupancy is strongly threshold-dependent because the field spans **9.7e-48 → 0.0255** (54 cells >1e-12; 32 >1e-9; 18 >1e-6; 10 >1e-4; 4 >1e-3). Any whole-grid statistic on D1 is dominated by the denormal floor; all subsequent D1 statistics are reported on the **plume (M>1e-6, n=18)** unless stated.

---

## Part 4 — Gradient and Laplacian

Gradient: `h(c)=max over in-grid von-Neumann neighbours |nM−M(c)|` (no wrap/pad) — reproduces `Stencil.memoryGradient`'s max-abs-difference. Laplacian: 5-point `Σvn − deg·M(c)`. Both are analytical measurements only; **no production operator was touched**.

| ID | domain | Spearman(M,h) | Pearson(M,h) | Spearman(M,\|L\|) |
|---|---|---:|---:|---:|
| D1 | **whole grid (256, dust incl.)** | 0.9962 | 0.6494 | 0.9989 |
| D1 | **plume (18, M>1e-6)** | **0.9245** | **0.5591** | (high) |
| D2/D3 | 4×4 (6 occ) | 0.029 | −0.203 | 0.771 |
| D4 `camp` | 4×4 | 0.462 | 0.431 | 0.600 |
| D5 | 5×5 | (radial) | — | — |
| D6–D8 | chunks | ordering-stable (Part 6) | — | — |

**Findings.**

- **The Phase-10 "0.9996" is a dust artifact.** Restricting D1 to the physical plume lowers Spearman(M,h) to **0.9245** and Pearson to **0.559**. The whole-grid figure is inflated because ~238/256 cells are at/near the denormal floor, where M≈0 and h≈0 jointly.
- **On the plume, `M→h` is non-monotone.** Sorted (M, h) on D1:

  | M | h |
  |---:|---:|
  | 3e-6 | 2.4–2.7e-4 |
  | 1.4e-5 | 6.9–7.1e-4 |
  | **2.6e-4** | **1.51e-2** |
  | **7.0e-4** | **2.36–2.47e-2** |
  | **1.54e-2** | **1.51e-2** |
  | **2.55e-2** | **2.47e-2** |

  Cells with **M≈2.6e-4 and M≈1.5e-2 share h≈1.51e-2** (a ~60× M gap at equal gradient); cells with M≈7e-4 and M≈2.6e-2 share h≈2.4e-2. Gradient magnitude is **not** a monotone relabeling of M on the plume.
- **But `M→h` is still approximately single-valued** (each M bin maps to a tight h band), so h is *largely recoverable* from local M. Non-monotonicity ≠ non-redundancy.
- **Gradient is boundary-driven.** In D1 the largest gradients sit on the plume edge (drop to denormal floor), which is why different-M edge cells share similar h.
- **D5 is the idealized single-source case:** a perfectly radial ring decay — rings at Manhattan distance {0:4.85e-2, 1:7.20e-4, 2:4.57e-6, 3:4.34e-8, 4:5.60e-10} — i.e. a smooth monotone radial field. On such a field `M→h` is a pure function of radius, hence of M.
- **Laplacian** carries a similar rank relationship to M (Spearman ~0.99 whole-grid, high on plume); no independent concentration structure beyond the single peak.

---

## Part 5 — Same-M / different-neighbourhood analysis (central test)

**Method.** For each field: (i) quantile-bin occupied cells by M and measure within-bin spread of gradient `h` and Moore neighbourhood variance; (ii) exhaustive pair test — count pairs with `|ΔM|<tol` (tol ∈ {1e-4, 1e-5}) and report `max|Δh|`. Matching tolerances are explicit; results are reported for both.

| ID | pair test \|ΔM\|<1e-4 : matched / h-differing | within-M-bin h spread | assessment |
|---|---|---|---|
| D1 | 1 / 0 (max\|Δh\|=1e-5) | tiny vs mean h (bins near-constant h) | no case |
| D2/D3 | 0 / 0 | std_h 2.6e-3–3.4e-3 across 2 bins | no case |
| D4 `camp` | 0 / 0 | bin1 std_h 5.9e-2 (n=3, M≈0.015) | weak, n≪ |
| D4 `patrol_dwell` | 1 / 0 (max\|Δh\|=7e-5) | small | no case |
| D5 | (1 occ at >1e-3) | — | no case |
| D6–D10 | chunk-level | single dominant chunk | no case |

**Findings.**

- **No dataset demonstrates same-M / different-neighbourhood.** Within explicit M-tolerance, neighbourhood descriptors are tightly clustered; close-M ⇒ close-neighbourhood in all tested fields.
- The apparent structure in D1 is **different-M → same-h** (Part 4), not same-M → different-neighbourhood.
- **Small-grid under-powering.** D2–D5 have 1–6 occupied cells; the pair test is essentially degenerate there. D1 (18 plume cells) is the only field with enough occupied cells to test meaningfully, and it yields **no** qualifying pair.
- **Mathematical caution (per brief).** A high correlation does not prove equivalence and a low one does not prove information. This audit **does not** claim exact redundancy; it reports **no observed same-M/different-neighbourhood case** in the available data, with the power limitation stated.

---

## Part 6 — Temporal persistence

Source: live-series datasets D6–D9 (the sim subsystem stores **only final snapshots** — no M time series exists there).

| ID | span | spatial-ordering Spearman (consecutive windows) | max-holding chunk over time | coexisting peaks |
|---|---|---:|---|---|
| D6 phase3 | 1 033 ticks, 3 chunks | **1.000** | (3,23): 972 / 1033 | none |
| D7 phase4 | 1 004 ticks, 8 chunks (3 clusters) | 0.953 (min 0.786) | (9,25): 886 / 1004 | **sequential, not coexisting** |
| D8 rest | 3 925 ticks, 3 chunks | **1.000** | (21,27): 3925 / 3925 | none |
| D9 phase6 | 1 401 ticks, 5 chunks | 0.995 | (32,12): 1401 / 1401 | none (M≈1e-34, decayed) |

**Findings.**

- **Structures persist and are monotonically stable.** The spatial ordering of chunks is essentially frozen (Spearman 0.95–1.00) over thousands of ticks; a single chunk holds the maximum for nearly the whole run. This satisfies the brief's level-2 persistence ("persists across several frames").
- **But persistence carries no multi-peak information.** Even where three spatial clusters exist (D7), their activity is **temporally staggered** — cluster A peaks ≈ tick 24.3k–25.1k, B ≈ 26.0k–26.4k, C ≈ 28.5k — i.e. three successive single-source events, never comparable coexisting peaks.
- **The sim subsystem cannot speak to persistence** — it stores only the final hand-off, not the trajectory.
- **Boundary (per brief):** persistence is **not** inferred from isolated snapshots; it is measured only where genuine time series exist (D6–D9).

---

## Part 7 — Producer dependence

Comparison across producer behaviours/inputs with existing records (D4 = 6 policies; D6–D10 = live gameplay; D1–D3 = patrol_dwell).

| Input / producer | observed geometry | peak M |
|---|---|---:|
| `camp` (aggressive, single site) | single blob | 0.183 |
| `intermittent2` (bursty, single site) | single blob | 0.051 |
| `patrol_dwell` (dwell, single site) | single blob | 0.031 |
| `patrol_dwell` (alt) | single blob | 0.019 |
| `move_harvest_alt` | single blob (minimal) | 0.002 |
| `resource_greedy` | **no trace** | ~8e-6 |
| `random` ×8 | **no trace** | ~0 |
| single-cell conditioning (D5) | radial single blob | 0.049 |
| live gameplay (D6–D10) | single dominant hotspot | 0.03–0.79 |

**Findings.**

- The single-hotspot smooth field is **producer-independent** across every conditioning mode available. Disposition: **A — representative of the substrate's normal output** for single-source conditioning.
- Magnitude is strongly producer-dependent (0 → 0.183) — consistent with prior Phase 6/7 findings — but the **shape class does not change**.
- **Not tested by any dataset:** multiple spatially separated conditioning events (≥2 comparable sources). The observed simplicity is therefore a property of *single-source input*, not a demonstrated ceiling on the substrate's *capacity* (brief's Possibility A vs B remains open — leaning "not yet distinguished").

---

## Part 8 — Evidence limitations

1. **No multi-source dataset exists.** Every producer conditions a single patch. The regime most likely to yield non-redundant structure is **absent from all existing data** — the single most important gap.
2. **Whole-grid correlations are dust-contaminated** where the field spans denormal scales (D1: 9.7e-48→0.0255). Phase-10's 0.9996 is largely this artifact; plume-restricted values differ materially (0.9245).
3. **Grids are small and plumes are tiny relative to grid.** D1's trace occupies a ~4×4 corner of a 16×16 grid; D2–D5 have 1–6 occupied cells. Same-M/different-neighbourhood pair statistics are **underpowered**; absence of a case in D1 is not strong evidence of absence generally.
4. **Trace-at-boundary geometry.** Producers conditioned a fixed corner patch, so the trace hugs the grid edge; the dominant gradient is the edge-to-floor drop. Whether this is representative of interior traces is untested.
5. **Sim subsystem stores only final snapshots** — no M-field time series; persistence is measurable only in live data (D6–D9), whose footprints are 2–8 chunks.
6. **Live datasets are chunk-granular** with small, partly disjoint footprints (D7 spans three separated 2–3-chunk clusters), limiting grid topology (no dense interior).
7. **D2 ≡ D3** (identical hand-off) — one producer, not two independent ones.
8. **Production substrate state is persisted to NBT** in world saves but **not extracted** into any analyzable full-field artifact; the observed world saves are small (≈a few chunks). This is an available-but-unmined source, not a compensated gap (no new simulation was run).
9. **8 Phase-10 permutation seeds are transforms of one hand-off**, not independent realizations — a transformation variance, not replication variance (carried over from the Phase-10 report).

---

## Part 9 — Scientific verdict

**Spatial-complexity classification (brief's four options):**

- **Spatial complexity not observed in available data** — for **single-source conditioning** (all of D1–D10). *Every* non-vacuous field is a single smooth hotspot; no same-M/different-neighbourhood case is demonstrated.
- **Data insufficient to determine** whether the substrate *can* produce non-redundant spatial structure — because **no multi-source conditioning experiment exists** in any archived dataset.
- Corruption caveat: the strongest apparent structure (D1 non-monotone h) is a **coarse-grid boundary/edge effect within a single plume**, not a multi-source structure; its receiver usefulness is untested (Phase 11D/E).

**Local-M adequacy classification (brief's four options):**

- **Strongly predictive but not fully sufficient.** M explains most neighbourhood variation (plume Spearman 0.92; functional `M→h` relation), but the relation is **non-monotone** (different-M→same-h) and a residual component exists near the plume boundary. Exact sufficiency/redundancy is **not** proven (and per the brief, is not claimed either way).

---

## Part 10 — Phase 11B recommendation

**Decision: A — Proceed to a narrowly-scoped Phase 11B (natural structure generation investigation).**

**Justification (measured).**
- The observed simplicity is **specific to single-source input**, which is the *only* regime any existing dataset exercises (Part 7). It is **not** a demonstrated capacity limit of the substrate (Part 7, Possibility A/B undecided).
- The single untested regime that could yield non-redundant structure — **multiple spatially separated, physically permitted conditioning sources** — is exactly what Phase 11B is designed to probe ("whether the actual substrate equations can produce non-redundant spatial structures under physically permitted inputs").
- 11A therefore "identifies a promising but insufficiently explored possibility" (the 11B entry condition), rather than exhausting it (which would warrant D) or merely re-observing the same single-source data (B).

**Mandatory scope constraints for 11B (to honour the brief):**
- **No artificial injection** of hotspots/patterns; only physically permitted inputs applied through the normal impulse path.
- **Bounded**: one narrow multi-source experiment (e.g. two-to-three separated conditioning sites with pre-registered geometry and amplitudes), not a simulation campaign.
- **Pre-registered acceptance criteria** before any measurement: (1) ≥2 comparable peaks; (2) same-M/different-neighbourhood pairs with a documented tolerance and a demonstrated non-redundancy (e.g. `M→h` non-function or neighbourhood variance unexplained by M); (3) persistence of the multi-peak structure across frames; (4) honest negative handling — **if multi-source input also collapses to a single peak, the N1 accessibility pathway closes as a precise negative** (no tuning to force structure).
- **No interpreter implementation** (N1-A…N1-F) is authorized until 11B establishes that a target structure actually exists.
- **No PPO/MARL training.**

**Alternatives explicitly considered and rejected:**
- **B (expand observation):** existing datasets are exhausted of distinct producer configurations; re-mining them cannot create the missing multi-source regime. (The one genuine expansion avenue — extracting NBT world-state to a full field — is unlikely to differ in shape class given D6–D10 and is left as an optional future step.)
- **C (producer limitation):** the limitation identified is a **data-coverage** gap (all producers single-source), which 11B directly addresses; nothing in the *producers themselves* is known to be broken.
- **D (close):** premature — the substrate's multi-source capacity is untested, not falsified.

> **Stop-and-report honoured.** This audit stopped at the 11A-3 decision gate. **Phase 11B is NOT started. N1-A…N1-F are NOT implemented. No production code changed.** Awaiting explicit owner authorization.

---

## Provenance & integrity appendix

- All statistics recomputed in-memory from the files named in Part 2; **no source dataset was modified**; no temporary files were written (analysis executed as read-only stdin scripts).
- Neighbourhood definitions, thresholds (occupancy 1e-3 / plume 1e-6), matching tolerances (1e-4, 1e-5), gradient (von-Neumann max-abs, no wrap/pad) and Laplacian (5-point) are stated inline.
- **Evidence classes used:** LIVE OBSERVED (in-memory recomputation of archived artifacts), with the whole-grid vs plume distinction made explicit where dust corrupts the estimate.
- Phase 10 verified complete before inclusion (PID 551057 absent; artifact written `2026-12-08 17:33:58`; 30/30 passes).
- Repo scan: `.json` coordinate-map detection + `.jsonl/.csv/.txt/.nbt/.npy/.mca` sweep; results in Part 2.
- A negative/inconclusive result is reported as such; **no parameter was tuned and no simulation was created to manufacture a positive.**

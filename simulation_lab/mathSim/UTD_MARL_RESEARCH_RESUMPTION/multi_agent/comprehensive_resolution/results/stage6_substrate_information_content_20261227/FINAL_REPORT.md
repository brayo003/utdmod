# Stage 6 — Substrate Information Production and Independent Information-Content Experiment

**Experiment ID:** `stage6_substrate_information_content_20261227`  
**Date:** 2026-12-27  
**Location:** `results/stage6_substrate_information_content_20261227/` (new directory; all prior results and frozen sources preserved read-only)

## 1. Verdicts (mandatory, separate)

| Axis | Verdict |
|---|---|
| **Production** | **`INTERACTION_TRACE_PRODUCTION_ESTABLISHED`** |
| **Information content** | **`SUBSTRATE_INFORMATION_CONTENT_ESTABLISHED`** |
| **Incremental information** | **`INCREMENTAL_SUBSTRATE_INFORMATION_ESTABLISHED`** |
| **Structural attribution** | **`SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED`** |
| Supporting persistence verdict | **`PERSISTENCE_SUPPORTED`** |
| Behavioural utility / agent awareness / biological memory / cognition | **NOT TESTED and NOT ESTABLISHED** |

These verdicts apply to the pre-registered Stage 6 experimental design only. They do **not** establish agent awareness, biological memory, cognition, sentience, or behavioural utility, and they do **not** change the historical Stage 5 Gate C failure. No receiver policy was trained, evaluated, rewarded, or scripted in Stage 6.

---

## 2. Scope, isolation, and implementation facts

### 2.1 Isolation and preserved state
- All new code and artifacts are inside `results/stage6_substrate_information_content_20261227/`.
- No frozen production source, substrate equation/coefficient/threshold, accelerated backend, Minecraft mod, Stage 5 receiver reward/training artifact, or historical result was edited. Verification against the pre-execution baseline confirms 6,415 pre-existing results files and 8,635 frozen source files unchanged, same Git branch (`defect-correction-baseline`) and HEAD (`67d1e285ebf8612afadeb702fa8ddd712f107256`), and no Git operations performed.
- The pre-existing modified `results/stage5_receiver_action_selection_audit_20261226/FEASIBILITY_REPORT.md` and all pre-existing untracked Stage 5/`slim` directories remain untouched. The only new untracked entry is this Stage 6 directory.

### 2.2 Authoritative sources (full references in `source_inventory.json`)
- Substrate equations/parameters: `scripts/java_faithful_substrate.py` (`JParams`, `compute_unified`, `State.apply_unified_field_step`, `Grid.integrate`), cross-referenced to Java `ParameterSet.java`, `FieldDerivative.java`, `SubstrateState.java`, `SubstrateTransport.java` under `scripts/java_ref/src/com/utdmod/tension/`.
- Production accelerated backend: `accelerated_backend/accelerated_substrate.py` (`AccelGrid`, packed 13-field state) bound through `preflight.common.init_production_backend()` / `stagec_backend.activate`; active backend SHA-256 recorded at execution: `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13`.
- Interaction/observation path: `scripts/faithful_marl_env.py`, `scripts/phase8_stage3_env.py`, `multi_agent/ma_env.py`, `preflight/scalar_observation_wrapper.py`.
- No equations, coefficients, thresholds, or reward/impulse magnitudes were changed. `make_ma_env("A", seed=..., coupling=False)` leaves production substrate dynamics untouched and W2 coupling off.

### 2.3 Design executed (pre-registered in `experiment_manifest.json` before episodes)
- Grid 32×32; 2 agents; initial blank substrate state (`A=M=D=B=0`, `S=0.5`, diagnostic fields zero), resource 100 everywhere.
- Receiver/probe fixed at `(16,16)`; interacting agent 0 at target defined by direction (`N,NE,E,SE,S,SW,W,NW`) × radius `{2,3,4}` × dwell `{200,400}` → 48 unique seed configurations (`61001..61048`), one per seed.
- Three matched conditions per seed (144 episodes total, 144/144 completed, 0 failed):
  - `P`: HARVEST at target for `dwell` steps; impulse magnitude 0.12 and extent delivered to substrate; resource depleted (harvest yield 0.1).
  - `S`: matched HARVEST dwell with `suppress_agents=(0,)`; substrate impulse and extent withheld; resource depletion still occurs.
  - `N`: REST at target for `dwell` steps; no substrate input and no resource depletion.
- Follow-up: all agents REST for 400 steps. Raw snapshots saved at offsets `[0,25,50,100,200,400]` after interaction (plus initial): full 13-field `(13,32,32)` state, resource, and production 32-D probe-local observation (5 cells `self,N,S,W,E` × `[A,M,D,B,S,resource_norm]` + normalised position).
- Train/test split: per direction, held-out test configs are `(radius=2,dwell=200)` and `(radius=4,dwell=400)` (16 test seeds, 32 test episodes); remaining 4 configs per direction are train (32 seeds, 64 train episodes). Seed and config overlap are both empty; all 5 snapshots of an episode stay in one split. Preprocessing (`StandardScaler`) fit on training episodes only.
- Primary target `T1`: binary `P` (1) vs `S` (0) — substrate impulse present vs withheld with matched HARVEST control. Decoder offsets `[0,50,100,200,400]`: ordinary-only 35 features, substrate-only 125 features, combined 160 features.
- Primary decoder: L2 logistic regression (`C=1.0`, balanced, `lbfgs`, `max_iter=5000`, train-only standardisation). Secondary exploratory: depth-4 decision tree and 300-tree random forest.
- Controls: substrate ablation, spatial scrambling (independent local-cell permutation per field/time), temporal scrambling (permutation of 5 time slices), matched `S`/`N` substrate background, 200 training-label permutations.
- Statistics: 2000-resample paired bootstrap over test seeds; 5000-resample bootstrap over 48 seeds for production/persistence; 10,000 sign-flip permutations; 200 label permutations; Holm correction for registered families. All decision rules and thresholds were fixed before execution.

---

## 3. Mandatory questions answered

### Q1. Does the interaction actually produce a substrate trace from rest, relative to matched controls?
**Yes — established.** At offset 0 immediately after interaction, the target cell in `P` has mean `M = 0.64539` (median 0.64539, SD 0.27167, range 0.37656–0.91422) versus exactly `0.0` in both `N` and `S`. Paired `P−N` mean difference is `0.64539`, 95% bootstrap CI `[0.56698, 0.72380]`, one-sided sign-flip `p = 9.999e-05` (minimum with 10,000 permutations), positive in 48/48 seeds (100%), Cohen's `dz = 2.376`. `P−S` is identical. `S−N` is exactly 0. Maximum absolute state change from initial is `0.0` in all 48 `N` and all 48 `S` episodes and nonzero in all 48 `P` episodes. Per the pre-registered rule this yields **`INTERACTION_TRACE_PRODUCTION_ESTABLISHED`**.

Other produced fields at the target cell at offset 0 (P vs N/S): `A = 0.34208` vs 0, `B = 0.30025` vs 0, `D = 0.004999` vs 0, `S = 0.0` vs 0.5. The first four fields are positive with paired CIs well above zero and Holm-adjusted `p = 0.0005`; `S` unlike the others decreases at the target cell under P (still a real state change; its P−N difference is negative, consistent with production dynamics, not a failure of trace production). Grid-wide P means: `ΣM = 1.1245`, `ΣA = 1.2356` (N/S zero). Spatial extent at offset 0: mean cells above `1e-6 / 1e-4 / 1e-2 / 0.1` are `33 / 19 / 9 / 3` for P and 0 for N/S. Mean M by Chebyshev radius from target: r0 `0.64539`, r1 `0.05312`, r2 `0.003355`, r3 `2.24e-5`, r4 `1.37e-7`; A extends farther (`r1 0.06584`, `r2 0.01476`, `r3 0.003619`, `r4 0.000926`). Diagnostic fields at target also show nonzero production (`externalInput = 0.12`, `burstEwma = 0.12`, `memoryTimerSeconds = 74.5`, etc.; full values in `production_results.json`).

### Q2. Does the produced trace persist after interaction stops?
**Yes — supported (`PERSISTENCE_SUPPORTED`).** After 400 follow-up REST steps, target `M` in `P` remains mean `0.50241` vs `0.0` in `N` and `S`; paired `P−N` 95% CI `[0.44361, 0.56120]`, one-sided permutation `p = 9.999e-05`, positive in 48/48 seeds. Mean retention relative to offset 0 is `0.78445` (notably above the pre-registered 0.10 threshold). Mean target `M` across offsets: `0.6454` (0), `0.6655` (25), `0.6583` (50), `0.6349` (100), `0.5875` (200), `0.5024` (400). It initially rises slightly through offset 25 before decaying; log-linear mean ratio fit slope `-0.000768` per step (`-0.003073` per second), `R² = 0.9985`, implied half-life ~902 steps (~225.6 s) over this window. Target `A` decays faster (`0.34208` at 0 → `1.77e-5` at +400), while target `S` remains small but nonzero (`0.00219` at +400). Spatial extent and grid-sum M remain above zero in P throughout; exact per-offset contrasts are in `persistence_results.json`.

### Q3. Is substrate information recoverable from the receiver's ordinary local observation?
**Yes — established (`SUBSTRATE_INFORMATION_CONTENT_ESTABLISHED`).** On the 32 held-out test episodes (16 seeds × P/S), the primary substrate-only logistic decoder (`B`) achieves balanced accuracy `1.0` (accuracy `1.0`, ROC AUC `1.0`, log loss `0.02572`, Brier `0.001216`, 5-bin ECE `0.02509`, confusion matrix `[[16,0],[0,16]]`), with paired seed-bootstrap 95% CI `[1.0, 1.0]`. Training-label permutation `p = 0.004975` (1/201 floor). All pre-registered criteria are met (`BA_B > 0.5`, CI lower `> 0.5`, permutation `p < 0.05`, matched-control/background BA `0.5 <= 0.5625`). Secondary exploratory tree and random forest also achieve BA `1.0`. Importantly, this is decoding from the production receiver-local 32-D observation (five cells `self,N,S,W,E`), not from privileged global state or target metadata.

### Q4. Is the substrate information incremental over ordinary environmental observations?
**Yes — established (`INCREMENTAL_SUBSTRATE_INFORMATION_ESTABLISHED`).** The ordinary-only decoder (`A`, local `resource_norm` + probe position, 35 features) is exactly at chance on held-out T1: BA `0.5`, AUC `0.5`, log loss `0.69315`. Combining ordinary + substrate (`C`) yields BA `1.0`: `ΔBA(C−A) = +0.5`, paired bootstrap 95% CI `[0.5, 0.5]`, seed sign-flip `p = 0.0002`, combined training label-permutation `p = 0.004975`, log-loss reduction `0.66742` (95% CI of delta `[-0.67491, -0.65745]`), Brier reduction from `0.25` to `0.001216`. Zeroing all 125 substrate features and retraining returns BA to `0.5`; post-hoc test-time zeroing under the combined model also gives BA `0.5`. Matched `S`-control and matched `N`-background inputs to the combined model give BA `0.5`, as does the substrate model on `N` background; all meet the pre-registered control thresholds. All ordinary features are constant across episodes because the probe cell is never harvested and local resource stays `1.0`.

### Q5. Are the results robust across pre-registered controls and statistical checks?
**Yes for production/information/incremental controls; structural attribution fails its confirmatory rule.** Substrate ablation drops BA `1.0 → 0.5` (delta 0.5, CI `[0.5,0.5]`). Matched `S` and `N` background controls are at chance (`0.5`). Training-label permutations: B observed BA `1.0` vs null mean `0.4555` (SD `0.2939`, 95th percentile `0.84375`), `p = 0.004975`; C observed `1.0` vs null mean `0.5300` (SD `0.2921`, 95th percentile `0.875`), `p = 0.004975`. Spatial scrambling preserves BA `1.0` for both B and C (`Δ = 0.0`, CI `[0,0]`, Holm `p = 1.0`). Temporal scrambling lowers BA to `0.875` for B and C (`Δ = 0.125`, bootstrap 95% CI `[0.03125, 0.21875]`, raw seed sign-flip `p = 0.06579`, Holm-adjusted `p = 0.13159`; AUC remains `1.0`, four P test episodes misclassified at 0.5 threshold). The full table is in `decoder_results.json`, `ablation_results.json`, `scrambling_results.json`, and `permutation_results.json`.

### Q6. Does information depend on spatial/temporal structure beyond preserved feature marginals?
**No — not established (`SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED`) under the pre-registered rule.** To establish structural attribution, at least one registered scrambling control had to show a positive BA drop with bootstrap CI lower `> 0` and Holm-adjusted `p < 0.05`. Spatial scrambling did not reduce BA at all (`1.0 → 1.0`, `p = 1.0`). Temporal scrambling produced a non-zero point drop (`1.0 → 0.875`) whose bootstrap CI excluded zero at the 95% level but whose raw sign-flip `p = 0.0658` and Holm `p = 0.1316` did not reach the pre-registered `0.05` threshold; AUC remained perfect `1.0` and only four P predictions crossed the 0.5 threshold. Therefore the rule triggers **`SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED`**, not `STRUCTURAL_ATTRIBUTION_INCONCLUSIVE`: neither scramble yielded a positive drop meeting significance after correction. Substantively, this indicates that for T1 the 5-cell per-field magnitude pattern alone is sufficient for separation; spatial arrangement of those five cells is not required, and evidence for temporal-order dependence is at most suggestive, not confirmed. This does not deny that the trace has a spatial/temporal structure; it says the pre-registered tests do not establish that classification depends on that structure beyond preserved marginals.

### Q7. What are the secondary/exploratory findings, and are they confirmatory?
They are **exploratory and not confirmatory** (fixed in the manifest as secondary targets):
- `T2` (dwell 400 vs 200 among P episodes only): substrate/combined logistic BA `0.75` (95% bootstrap CI `[0.5714, 0.9375]`), ordinary BA `0.5`; small held-out sample (16 test episodes) and wide CI.
- `T3` (horizontal E/W vs vertical N/S among cardinal-direction P episodes, diagonals excluded): substrate/combined logistic BA `1.0` (CI `[1.0,1.0]`), ordinary `0.5`; small test set (8 episodes) and a local pattern reflects the interaction geometry, so this is a sanity/exploratory check rather than a general direction-decoding claim.
- Production values collapse to two exact target-M values by dwell (`0.37656` for dwell 200, `0.91422` for dwell 400) with identical means across all radii and directions, reflecting the deterministic translation-invariant production dynamics and fixed local geometry. Grid sums/extent counts likewise take a small set of discrete values.

### Q8. What are the main limitations and threats to interpretation?
1. **Synthetic frozen-core scope:** Results are from the frozen Python accelerated substrate core (`AccelGrid`) bound as production backend, not from a live Minecraft client/server session, network protocol, or gameplay UI. Equations/parameters are the frozen production port, and the backend is hash-pinned, but this is not an in-game deployment test.
2. **Deterministic geometry and limited sampling:** The 48 seeds span 8 directions × 3 radii × 2 dwells, but dynamics are deterministic and translation-invariant so most production variation is driven only by dwell. Treating seeds as independent units follows the pre-registered plan; the effective diversity is smaller than 48 arbitrary random environments. Held-out test is 16 seeds (32 episodes).
3. **Perfect separation and degenerate intervals:** The primary decoder separates test T1 perfectly (BA/AUC 1.0), so bootstrap CIs for B and C collapse to `[1.0,1.0]` and cannot express uncertainty about generalization outside this design. Label-permutation resolution is bounded by 200 permutations (`min p = 1/201 ≈ 0.004975`).
4. **Global resource echo between P and S:** Although the probe-local `resource_norm` is exactly `1.0` in every condition/time and the ordinary feature set is constant, substrate `A/D` feedback inhibits resource regeneration at the target and surrounding cells: mean target resource at offset 0 is `74.76` in P vs `76.00` in S vs `100.0` in N, and at +400 is `82.65` in P vs `84.00` in S vs `100.0` in N. This is a genuine production substrate-to-resource coupling outside the probe window. It does not affect the probe-local ordinary observation used by the decoder, but it means P vs S is not globally identical in resource state; claims are specifically about information available in the receiver's local ordinary observation.
5. **Scrambling design limits:** Spatial scrambling permutes only the 5 local cells per field/time and therefore preserves strong per-field magnitudes that already distinguish P from S; it tests local spatial arrangement, not global spatial layout or transport. Temporal scrambling permutes 5 snapshots and is valid because 5 ordered snapshots exist, but with AUC staying at 1.0 the signal is largely order-insensitive in ranking, with threshold shifts affecting only 4/32 test cases. Structural attribution might differ for subtler traces, larger windows, or tasks requiring localization rather than presence detection.
6. **Non-interchangeable controls:** `S` (matched HARVEST with substrate withheld), `N` (REST), zero-substrate ablation, and background-substitution decoders each isolate different factors. The `P` vs `S` primary contrast isolates substrate input while preserving resource depletion timing; `P` vs `N` adds absence of harvesting/resource depletion. Conclusions are scoped accordingly.
7. **No behavioural endpoint:** No receiver policy was trained or evaluated; no utility, reward, survival, or evolutionary consequence is measured. Persistence and decodability do not imply an agent can or will use the trace.

### Q9. What may and may not be concluded about awareness, memory, cognition, or behavioural utility?
- **Permitted:** Within this frozen production substrate and fixed local-observation design, controlled HARVEST interaction reliably produces a measurable, persistent substrate state; that state is strongly recoverable from the receiver's ordinary local observation and adds substantial information beyond ordinary local resource/position observation; controls and ablations support that this information comes from the substrate channel rather than ordinary observations or label leakage.
- **Not permitted:** No claim that any agent is aware of the trace, has biological memory or cognition, experiences anything, possesses sentience, or can obtain behavioural/economic utility from the trace. No receiver policy exists in Stage 6; behavioural utility is `NOT_TESTED`. Stage 5's `LEARNING_FAILURE_PERSISTS` / `EXPLOITATION_NOT_DEMONSTRATED` and Gate C `NOT PASSED` remain unchanged. Structural attribution is `NOT_ESTABLISHED`.
- **User-visible bottom line:** The substrate is not merely an inert side effect: in this production model it carries strong, persistent, decodable information about an interaction that is absent from the probe's ordinary observations. However, whether that information is structurally organized in a way this experiment can confirm, and whether an agent can learn to exploit it, are separate questions: the pre-registered structural test did not establish structural dependence, and behavioural exploitation was not tested.

---

## 4. Reproducibility, verification, and integrity

- **Raw completeness:** 144/144 attempted episodes completed, 0 failed (`raw_results/run_log.json`, elapsed 370.053 s). Each episode `.npz` SHA-256 matches its metadata `.json`. Initial state/resource identical across all conditions/seeds; `N`/`S` substrate change exactly 0; probe local resource channel exactly 1.0 and position constant across all conditions/times.
- **Recomputation from raw:** `scripts/stage6_verify.py` independently reloads raw episode files and derived raw artifacts, recomputes production/persistence contrasts, dataset matrices/labels, refits primary logistic models and compares predictions/metrics/CIs, recomputes permutation p-values from saved null distributions, verifies train/test seed and config disjointness and control validity. Result: **76/76 checks passed, 0 failed** (`raw_results/verification_report.json`).
- **Tests:** `tests/test_stage6.py` covers raw completeness/hash integrity, initial-state equality, P/S/N control validity, probe resource constancy and target resource depletion, P vs S local substrate differences, train/test seed+config separation, dataset recomputation, spatial and temporal scrambling marginal preservation, stored prediction metrics and model refit, ordinary-only chance performance, allowed verdict strings, and required deliverables. Result saved in `raw_results/test_results.json` (**13 tests, all passed**).
- **Integrity:** `scripts/stage6_integrity.py` compares current Git branch/HEAD/status, all 6,415 pre-existing results files and 8,635 frozen source files against `raw_results/baseline_repo_state.json`, confirms only the new Stage 6 directory was added, checks required deliverables, writes `integrity_manifest.json` with SHA-256 of every file in this directory except itself, then immediately re-hashes and verifies all entries. Final run result recorded in the manifest's `integrity_checks_before_manifest` (all pre-manifest checks passed and manifest self-verification passed).
- **Known scope of verification:** The integrity manifest intentionally excludes itself; no file outside this Stage 6 directory was created or modified by Stage 6 execution, aside from Python/Numba cache avoidance in `/tmp/opencode`.

## 5. File map

- `README.md`, `FINAL_REPORT.md` — overview and full report.
- `experiment_manifest.json` — pre-registered design and decision rules.
- `source_inventory.json` — source references with exact line ranges/hashes and historical context.
- `production_results.json`, `persistence_results.json` — production/persistence results and seed records.
- `dataset_manifest.json` — dataset construction, split, feature definitions and derived dataset hash.
- `decoder_results.json`, `ablation_results.json`, `scrambling_results.json`, `permutation_results.json`, `statistical_analysis.json` — decoders/controls/statistics.
- `raw_results/` — raw episodes (144 npz + 144 json), `run_log.json`, `baseline_repo_state.json`, `dataset_T1.npz`, `decoder_predictions.json`, `permutation_null_distributions.json`, `verification_report.json`, `test_results.json`.
- `scripts/` — all executable analysis, verification, and integrity scripts.
- `tests/` — Stage 6 test suite.
- `integrity_manifest.json` — final SHA-256 manifest for every other file in this directory.

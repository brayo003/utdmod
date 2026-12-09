# PHASE N1 — Substrate Information Interpretation
## Execution Report — against pre-registered protocol v1.2

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Protocol (frozen):** `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2; G-2/G-3 RESOLVED)
**Depends on:** PHASE9 non-redundancy audit; PHASE10 SCFR-B; PHASE11A field characterization; PHASE11B/11C natural multi/three-source structure.
**Evidence class:** LIVE OBSERVED (frozen Python port, bit-identical to the Java reference at `0.000e+00` max Δ), **not** live Minecraft. Design/audit content is ANALYTICAL.
**Artifacts produced (new files):** `scripts/run_n1_observer.py`, `scripts/run_n1_estimator.py`, `scripts/n1_observer.npz`, `scripts/n1_conditions.json`, `scripts/n1_observer.log`, `scripts/n1_estimator.json`, `scripts/n1_estimator.log`, this report.
**Run accounting:** one observer/archiver execution covering the **102 pre-registered condition runs** (§4.2 C01–C25 = 25; §4.2.1 X=37, D=8, T=16, S=8, H=8 = 77), **plus** one determinism re-execution of C10 (identity re-check, not an extra sample), **plus** R-0 and R-2 integrity reductions. No sweep, no extra configuration.

> **Pre-registration clause honoured.** Every condition, observation boundary, control, baseline, metric and acceptance threshold was fixed **before** execution. **No threshold was tuned after seeing data.** A valid negative is reported as-is. No parameter fitting, no artificial field injection, no substrate modification, no interpreter outside the permitted family, no receiver/PPO/MARL, no Minecraft launch, no Git state change.

---

## Errata / anomaly disclosure (high-fidelity reporting)

One implementation defect was found **during** execution and **corrected before the archived data used for the verdicts was produced**. It is disclosed here in full:

- **Defect.** In the first archive-fill loop of `run_n1_observer.py`, the self-check result for condition **C10** was written to array index 0, then overwritten by C01, and C10 was skipped by a `continue`. Array **index 9 (C10's slot) was left as uninitialized `np.empty` garbage**.
- **Detection.** The first estimator pass reported `S_all_equal_0.5 = false` with `S_max_abs_dev_from_0.5 = 0.5` — i.e. exactly one condition showed `structuralResistance ≡ 0.0` instead of the analytically predicted `0.5`.
- **Impact (assessed).** The defect corrupted **one archived row (C10)**. C10 is **not** a held-out test condition in any of the four tracks, but it sat in the shared training/calibration pool. The digest self-check was unaffected (it used the in-memory `res10` directly).
- **Remediation.** The loop was fixed to reuse the self-check result when `id == "C10"`. The observer was **re-run in full**, and the estimator was **re-run on the corrected archive**. The definitive results below are from the corrected run.
- **Post-fix confirmation.** In the corrected archive the final `structuralResistance` is `0.5` for **every** cell of **every** condition (max abs dev `0.0`), and `per_field_std_final["structuralResistance"] = 0.0`. The §3.2 `S ≡ 0.5` prediction therefore holds exactly on valid data.
- **Effect on verdicts.** The four verdicts are **identical** before and after the fix (`N1-A FAIL · N1-B PASS · N1-C PASS · N1-D INCONCLUSIVE`). The fix **changed one attribution detail**: in the corrupted pass, leave-one-out of `structuralResistance` appeared to reduce accuracy; after the fix it contributes exactly `0.0` (it is constant), confirming redundancy. No threshold was changed.

---

## Verdict summary (four INDEPENDENT verdicts — never merged)

| Verdict | Track | Basis (pre-registered AC) | Outcome |
|---|---|---|---|
| **N1-A** | What does the **M-field** encode? | AC-N1-A (i)+(ii)+(iii) | **FAIL** |
| **N1-B** | What do **joint fields** encode beyond M? | AC-N1-B | **PASS** |
| **N1-C** | Does **neighbourhood context** matter? | AC-N1-C (claim-2 carries the verdict) | **PASS** (amplitude-qualified) |
| **N1-D** | Do **accumulators** encode **history**? | AC-N1-D (i)+(ii) | **INCONCLUSIVE** |
| **AC-N1-V** | Validity precondition | R-0 = 0.0; digest reproduced | **PASS** |

The four outcomes are reported **separately**; a failure or null in one does **not** invalidate another. The honesty constraint is preserved: **no threshold was tuned**; all results are reported as observed. `INCONCLUSIVE` is used only for genuinely unevaluable cases and is justified explicitly below.

---

## Part 1 — Executive findings

1. **Source count is NOT encoded in the memory field beyond the trivial aggregate.** On 24 held-out conditions (8 per count class `{1,2,3}`), M-field count recovery is `0.375` (chance `0.333`), CI `[0.208, 0.583]` **includes chance**, and is far below the **aggregate-only** baseline `0.958`. **N1-A = FAIL** (a clean valid negative). The M-field *does* recover a **source location** (`argmax M` hits a true source in `24/24`) but that recovers **presence/position**, not **count**.
2. **A joint field subset adds held-out count information beyond M-alone — carried by `transport`.** Forward selection: `{M}+…+transport` reaches held-out `0.750` vs M-alone `0.375`, paired Δ `+0.375`, 95% CI `[0.083, 0.625]` (excludes zero); the gain **reverts under leave-one-out of `transport`** (`0.750 → 0.542`, Δ `0.208`, CI `[0.042, 0.375]`). All other fields, and `structuralResistance` in particular, add exactly `0.0`. **N1-B = PASS.** The absolute level `0.750` is **still below** the trivial aggregate baseline `0.958`.
3. **Neighbourhood context independently predicts the next-window memory increment — in the low-amplitude band.** A context-augmented estimator beats a local-M-only estimator on held-out conditions: **low band** `R²: 0.518 → 0.760`, paired Δ `+0.242`, 95% CI `[0.2415, 0.2428]` (excludes zero); **high band** `0.280 → 0.424`, Δ `+0.144`, CI excludes zero; the increment **vanishes under context ablation**. **Intermediate band is unevaluable** (no held-out cells; INCONCLUSIVE). **N1-C = PASS**, amplitude-qualified: the verdict is carried by the low band.
4. **Whether the accumulators encode history could NOT be decided by the designed test.** All four `H01–H04` history-contrast pairs **fail** the pre-registered field-similarity gate `tol_field = 0.10` (activation δ `0.842–0.973`, fieldDepth δ `0.182–0.407`), giving **`n_valid = 0`** → **N1-D = INCONCLUSIVE** (rule: ≥ 3 valid pairs required). Descriptively, same-M / different-accumulator **witnesses do exist** (fraction `0.503` at w8, `0.693` at w16), so the accumulator readouts are not a function of M — but the *designed cross-run history test* was not executable.
5. **Undetermined / ungeneralised cases:** the orientation held-out test is **INCONCLUSIVE** (single-class calibration — all D/A configurations are held-out, so the capacity-limited probes cannot generalise to an unseen class); the intermediate amplitude band has no held-out cells; and source-count recovery is below the aggregate baseline.
6. **Redundancies confirmed:** `structuralResistance S ≡ 0.5` **exactly** (all cells, all conditions); `M` and its von-Neumann gradient are near-redundant in the low (`R² = 0.945`) and high (`R² = 0.9999`) bands; `transport` is near-constant in its per-condition spatial mean (`std = 1.6e-6`).
7. **No integrity failure.** R-0 port identity PASS at `0.0` (611,369 comparisons, 11 fields, 4 scenarios); the C10 digest reproduces the stored Phase-11C `T1` value **exactly**; the C10 determinism re-execution is IDENTICAL; R-2 zero-impulse no-op PASS at `0.0`.

---

## Part 2 — Frozen identity and integrity (AC-N1-V)

**Frozen identity.** The substrate used is the Python port (`scripts/java_faithful_substrate.py`), not live Minecraft. Substrate equations, coefficients, thresholds (`memoryFormationThreshold=0.012`, `memoryQualificationSeconds=10`, `sStabilityQualificationSeconds=120`, `sImpulseThreshold=0.060`, `sBurstRateThreshold=0.04`, `sNeutral=0.5`, `sResistanceRho=0.60`), transport rules, update ordering and `impulse_magnitude = 0.037` were unchanged. Conditioning is applied **only** through the normal HARVEST impulse path (`ext[(x,y)] += 0.037`; `ext_blocks[(x,y)] += 1.0`); no readout (SCFR) and no resource coupling are active.

**Self-check (apparatus reproduction).** Condition **C10** = `{(4,8),(8,8),(12,8)}`, 300 impulses each, concurrent τ_C — byte-for-byte the Phase-11C `T1` run. Its window-M + final-state SHA-256 digest:

```
ac26f98fbf568f8445bec5f4f95e04758bc264d077d1190ba904714d8cf7db8b
```

equals the stored `phase11c_threesource.json` `T1` digest (match = `true`). The direct-`Grid` archiver therefore reproduces the frozen 11C apparatus exactly.

**Integrity reductions**

| Check | Result |
|---|---|
| R-0 port identity vs stored Java reference trajectories | **PASS**, overall max abs Δ `0.0` (mining/sparse/stress/stable all `0.0`; 611,369 comparisons; fields A,M,D,B,S,memTimer,stabTimer,burstEwma,aExp,fExp,extent) |
| R-2 zero-impulse no-op (120 steps) | **PASS**, max Δ from initial `0.0` |
| C10 digest vs 11C `T1` | **MATCH** |
| C10 determinism re-execution | **IDENTICAL** |
| Total wall time | 1468.6 s |

*(R-1 / R-3 are inherited unchanged from the Phase-11C pass and were not re-run here; the N1 acceptability precondition AC-N1-V requires R-0 at `0.0` and digest reproduction, both satisfied.)*

---

## Part 3 — Pre-registered configuration (executed exactly as frozen)

| Item | Value (as run) |
|---|---|
| Grid | **16 × 16**, interior row `y = 8`; readout OFF |
| Conditioning `T_c` / rest `T_r` / total `T` | 300 / 100 / **400** steps |
| Observation stride `Δw` | 25 → **16** windows |
| Impulse magnitude | **0.037** (unchanged) |
| Windows archived | full state (12 fields) per window; 6 accumulators per window |
| Conditions | **102** = C01–C25 (25) + X01–X37 (37) + D01–D08 (8) + T01–T16 (16) + S01–S08 (8) + H01–H04 (8) |
| Experimental unit | **condition/run** (a cell is never an observation) |
| Estimator | 95% nonparametric **bootstrap over conditions**, `B = 10 000`, seed `20261208`; permutation `B = 1000`; chance `= 1/n_classes` |

**Permitted interpreter family (§6.1)** — closed-form stats; linear LS; logistic (binary only); nearest-centroid; kNN (`k=3` fixed); **no feature engineering**; ONE model selected per track on a validation slice **disjoint** from the held-out test set.

---

## Part 4 — N1-A — what does the M-field encode? (FAIL)

**Boundary:** interpreter receives the final M field only (no coordinates, no labels); ground truth = source count `n_src ∈ {1,2,3}`.
**Held-out conditions (24):** X01–X16, X30–X37 — 8 per class.

| Measurement | Value |
|---|---|
| Chance | 0.3333 |
| Held-out count accuracy (knn3) | **0.375** |
| 95% CI (condition bootstrap) | **[0.208, 0.583]** (includes chance) |
| Position-only baseline | 0.3333 |
| **Aggregate-only baseline** | **0.9583** |
| Value-shuffle null (mean) | 0.3625 (min 0.250, max 0.583) |
| Label-shuffle p | 1.0 |
| Permutation p | 1.0 |
| `argmax M` source-cell hit | 1.0 (n = 24) vs position-only 1.0 |
| Orientation held-out | **INCONCLUSIVE** (single-class calibration) |

**Verdict N1-A = FAIL.** Criterion (i) fails: recovery does **not** exceed the aggregate-only baseline (`0.375 < 0.958`) and the CI lower bound does **not** exceed chance. Criterion (ii) fails to *exceed* the position-only baseline (`argmax M` recovers a source in 24/24, but so does position alone). Criterion (iii) holds (collapses toward chance under shuffles) but is not decisive on its own.
**Interpretation:** the memory field encodes source **presence / location**, not source **count** beyond the trivial aggregate. **Valid negative.**

---

## Part 5 — N1-B — what do joint fields encode beyond M? (PASS)

**Boundary:** interpreter receives the joint field set `{M, A, D, B, S, transport}` (final window); ground truth = count `{1,2,3}`; held-out = X01–X16, X30–X37 (24).

**Forward selection (paired per-condition Δ over M-alone):**

| Step | Model | Held-out acc | Δ vs M (mean) | 95% CI vs M |
|---|---|---|---|---|
| M-alone | knn3 | 0.375 | — | — |
| +activation | linear | 0.333 | −0.042 | [−0.250, 0.167] |
| +fieldDepth | linear | 0.542 | +0.167 | [−0.083, 0.417] |
| +baseline | linear | 0.542 | +0.167 | [−0.083, 0.417] |
| +structuralResistance | linear | 0.542 | +0.167 | [−0.083, 0.417] |
| **+transport** | linear | **0.750** | **+0.375** | **[0.083, 0.625]** |

**Leave-one-out from the full set (Δ = full − without):** removing `transport` → `0.542`, Δ `+0.208`, CI `[0.042, 0.375]`; removing activation/fieldDepth/baseline/structuralResistance → **`0.0`** each.

**Contributing field:** only **`transport`** has a CI (vs M-alone) excluding zero and survives leave-one-out reversion.

**Redundancy (descriptive, §3.2 re-test):** `S_all_equal_0.5 = true`; per-condition spatial-mean std: `structuralResistance = 0.0` (exactly redundant), `transport = 1.6e-6` (near-constant mean), memory `0.0067`, baseline `0.0053`.

**Verdict N1-B = PASS.** There exists a field subset whose paired incremental recovery over M-alone has a 95% CI excluding zero and reverts under leave-one-out. **Valid positive.** **Limitation:** the increment is attributable to the `transport` readout, **not** to any accumulator; and the absolute level (`0.750`) remains **below** the trivial aggregate baseline (`0.958`). `S` is confirmed **redundant** (a valid negative), as predicted in §3.2.

---

## Part 6 — N1-C — does neighbourhood context matter? (PASS, amplitude-qualified)

**Boundary:** interpreter predicts the next-window memory increment `dM = M_{w+1} − M_w` from a local-M-only estimator vs a context-augmented estimator (von-Neumann neighbourhood operators; no feature engineering). Held-out = C12–C17, D01–D08 (14 conditions).

| Band | Status | `R²` local-M | `R²` context | Paired Δ (mean) | 95% CI | Ablation Δ |
|---|---|---|---|---|---|---|
| **low** | measured (n=14) | 0.518 | 0.760 | **+0.242** | **[0.2415, 0.2428]** | −0.00148 |
| intermediate | **INCONCLUSIVE** | — | — | — | — | (no held-out cells) |
| **high** | measured (n=14) | 0.280 | 0.424 | **+0.144** | **[0.1435, 0.1442]** | +6.4e-5 |

**Claim 1 (descriptive, not sufficient):** `R²(M → context-gradient)` — low `0.945` (not below 0.90 → M and gradient **near-redundant**), high `0.9999` (**strongly redundant**), intermediate `0.173` (below 0.90, but only 356 cells).
**Claim 2 (carries the verdict):** the paired incremental recovery over local-M-only has a 95% CI excluding zero, and the increment **vanishes under context ablation**.

**Verdict N1-C = PASS** on the pre-registered rule (`low` band CI excludes zero). **Amplitude qualification (mandatory, §1.3/G-4):** the reliable increment is confined to the **low-amplitude plume skirt**; the high band shows a smaller but also CI-significant increment; the **intermediate band is unevaluable**. Claim 1 shows that, in low and high bands, M and its local gradient are themselves nearly redundant — so the context contribution is not merely a re-expression of local M.

---

## Part 7 — N1-D — do the accumulators encode history? (INCONCLUSIVE)

**Boundary:** history class `H/τ` recovery from the six accumulators; and the four §4.4 history-contrast measurements.

**(i) Timing recovery** — held-out = C22–C25, T01–T12; classes `{τ_Q, τ_G}` held out, `τ_C` calibration:

| Measurement | Value |
|---|---|
| Majority-chance | 0.5 |
| Held-out accuracy (knn3) | **0.0** |
| 95% CI | [0.0, 0.0] |
| Calibration val (knn3) | 0.857 |
| n held-out per class | `τ_C = 0`, `τ_Q = 8`, `τ_G = 8` |

**(ii) History-contrast pairs (designed close-current-field, `T = 400`, `tol_field = 0.10`):**

| Pair | activation δ | memory δ | fieldDepth δ | baseline δ | valid |
|---|---|---|---|---|---|
| H01 | 0.966 | 0.034 | 0.375 | 0.015 | **false** |
| H02 | 0.968 | 0.221 | 0.407 | 0.190 | **false** |
| H03 | 0.842 | 0.135 | 0.286 | 0.160 | **false** |
| H04 | 0.973 | 0.178 | 0.182 | 0.231 | **false** |

`n_valid = 0` → the across-run accumulator test **cannot be executed** (rule: ≥ 3 valid pairs required) → **N1-D = INCONCLUSIVE**. The four required comparisons are left empty.

**Within-field witness counts (descriptive, independent of the pair gate):** same-M / different-accumulator pairs exist in quantity — window 1: `0`; window 8: `7 824 / 15 555 = 0.503`; window 16: `10 770 / 15 537 = 0.693`. This shows the accumulator readouts are **not** a single-valued function of M, but does **not** by itself establish recoverable history.

**Anomalies reported as-is:** (a) every designed pair fails the field-similarity gate, so the intended controlled contrast was not realisable under these schedules at these fields; (b) the timing-recovery held-out accuracy is a degenerate `0.0` despite a calibration value of `0.857` — flagged as an unexplained calibration→test transfer artifact and **not** tuned. Neither was re-scheduled or replaced (per §4.4: invalid pairs are reported, never adaptively replaced).

**Scope caveat (Scrutiny 2, carried into Part 8):** this row is answered **only** for the history classes and six accumulator readouts specified here; it is **not** a complete determination of temporal information, and any inference is **conditional on the specified configuration population** (Scrutiny 1).

---

## Part 8 — Information inventory (required deliverable, Part 11)

| Question | Conclusion (evidence-based) | Verdict |
|---|---|---|
| **What does M encode?** | Source **presence/location** (`argmax M` hits a source 24/24), **not source count** beyond the trivial aggregate (held-out 0.375 vs aggregate 0.958; CI includes chance). | **N1-A: FAIL** |
| **What do joint fields encode?** | A joint subset adds held-out count information **beyond M-alone** (0.375 → 0.750, CI excludes 0), **carried by `transport`**, reverting under leave-one-out. | **N1-B: PASS** |
| **Does neighbourhood context matter?** | Yes — independent next-window `dM` information beyond local M in the **low** band (Δ `+0.242`, CI excludes 0) and weakly in **high** (Δ `+0.144`); intermediate band unevaluable. **Amplitude-qualified.** | **N1-C: PASS** |
| **Do accumulators encode history?** | **Undetermined.** Designed close-current-field pairs all fail `tol_field` (`n_valid = 0`); cross-run test unevaluable. Descriptively, same-M/different-accumulator witnesses exist (0.693 at w16). | **N1-D: INCONCLUSIVE** |
| **Does the representation generalise?** | Partially: generalises across held-out **count** classes (N1-B) and **timing** splits only descriptively; **orientation** held-out test is INCONCLUSIVE (single-class calibration); count recovery does not generalise above the aggregate baseline. | **mixed** |
| **What is redundant?** | `structuralResistance S ≡ 0.5` exactly (all cells/conditions); `M ↔ its von-Neumann gradient` near-redundant in low (`R²=0.945`) and high (`R²=0.9999`) bands; `transport` near-constant in spatial mean. | **reported** |

> **Inventory scope caveat.** The *accumulator-history* row is answered only for the specified history classes and six accumulator readouts, and all inference is conditional on the finite, pre-registered configuration population (Scrutiny 1 & 2).

---

## Part 9 — Valid negatives / redundancies (reported as-is)

1. **N1-A FAIL** — count is not recoverable from the M-field above the aggregate baseline.
2. **`S ≡ 0.5` redundancy CONFIRMED** — `structuralResistance` carries no count information (std `0.0`) and adds `0.0` to N1-B.
3. **Fine-separation structural negative** — separations `{4,6,8,12}` cannot reach ≥ 8 held-out conditions per class on a 16×16 grid; handled as a continuous covariate, never tuned around (§4.2.1).
4. **Intermediate amplitude band unevaluable** in N1-C (no held-out cells).
5. **Orientation held-out test INCONCLUSIVE** — single-class calibration cannot generalise to an unseen class.
6. **N1-D unevaluable** — every designed history pair fails the pre-registered field tolerance; `n_valid = 0`.

---

## Part 10 — Limitations and standing qualifications

- **Inference is conditional on the pre-registered finite configuration population** (16×16 grid, row `y=8`, impulse `0.037`, τ schedules and effort settings as enumerated). It is **not** a claim over unenumerated geometries, amplitudes, or grids.
- **N1 is a measurement phase.** A PASS (N1-B, N1-C) establishes **available information**, not agent usability; it is **not** authorization for any receiver, learning, or MARL phase.
- **N1-B's positive is relative** (`0.750 < 0.958` aggregate baseline) and rests on a single readout (`transport`).
- **N1-C's positive is amplitude-confined** (reliable in the low band) and does **not** extend to the intermediate band (unevaluable).
- **No live-Minecraft validation** was performed; all evidence is on the frozen Python port, asserted against stored Java reference trajectories at `0.0`.

---

## Part 11 — Conclusion

Within the pre-registered boundary, the substrate carries **some** interpretable quantity information beyond raw memory — a **joint-field increment attributable to `transport`** (N1-B) and an **amplitude-qualified neighbourhood-context increment** for next-window memory growth (N1-C) — but it does **not** carry source **count** in the memory field above the trivial aggregate (N1-A FAIL), and its **accumulator–history** content could not be decided by the designed test (N1-D INCONCLUSIVE, `n_valid = 0`). Field `structuralResistance` is **exactly redundant** (`≡ 0.5`), confirming the §3.2 prediction. All four verdicts are unchanged by the disclosed C10 fix; no threshold was tuned; every negative is reported as observed.

**`A successful N1 does not automatically authorize MARL`** — this report establishes only what information is available to a downstream agent. Any subsequent phase requires separate, explicit authorization (Part 12).

---

**Artifact index (all new):**
`scripts/run_n1_observer.py` · `scripts/run_n1_estimator.py` · `scripts/n1_observer.npz` (per-window full state, 102 runs) · `scripts/n1_conditions.json` (labels/metadata/digests/integrity) · `scripts/n1_observer.log` · `scripts/n1_estimator.json` (four-track results + verdicts) · `scripts/n1_estimator.log` · this report.

# Stage 5E Consolidation Report — Pre-Publication Validation

**Status:** Independent read-only review of the completed Stage 5E campaign  
**Evidence root:** `results/stage5e_prepublication_validation_20261228/`  
**Frozen protocol:** `PROTOCOL_FROZEN.json` (`stage5e_prepublication_validation`, statistical unit `training_seed`)  
**Review artifacts:** `review/independent_recomputation.json` (new, read-only recomputation output)  
**Constraints observed:** No experiments rerun, no parameters changed, no historical results modified, no raw episode data altered, no Minecraft launched. This report and the `review/` output are new review artifacts; existing campaign files are unchanged.

---

## 1. Executive conclusion

The saved episode data independently reproduce the existing Stage 5E numbers to floating-point tolerance. Across A, B, C/C2, D2 and D3, there are **no numerical discrepancies** between the independently recomputed contrasts and the stored summaries. There are, however, **completeness gaps** in the historical directory: `raw_results/D3_removal/` has episodes but no `summary.json`, `raw_results/C2/` has only a summary (its inputs are the saved A episodes), and `raw_results/B/mechanism.json` cannot be recomputed from episode files without re-running the scripted mechanism probe.

**Registered-test classification:**

| Test | Classification | Basis |
|---|---|---|
| A | **PASSED** | All four primary return contrasts (B−A, B−C, B−E, B−F) exceed the 0.5 practical return margin and have exact sign-flip p = 0.00390625 < α = 0.0125. |
| B | **PASSED** | Read-only replication (four return contrasts) meets α = 0.0125 and margin 0.5; causal read-only minus destroy B contrast meets α = 0.05 and margin 0.5. The destroy zero-shot probe is a causal probe, not a superiority pass criterion. |
| C2 | **PASSED** | Identification B−A = 0.71875 and B−E = 0.578125 both exceed the 0.25 rate margin, with p = 0.00390625 < α = 0.05. C1 reuses Experiment A unchanged. |
| D2 | **FAILED** | Primary rate contrast B−E = −0.0234375 (CI [−0.09375, 0.0234375], p = 0.75), below the 0.25 rate margin. Return contrasts also fail the 0.5 margin (and B−E/B−F are non-significant). |
| D3 return-margin test | **FAILED** | The pre-registered primary return-margin contrast `distant_B-A` has mean difference 0.348761 (CI [0.132022, 0.581882]), p = 0.00390625 < α = 0.025, but **0.348761 < 0.5**, so the practical margin is not met. The separate causal `distant_minus_removal_B` contrast (0.692807, p = 0.00390625) meets the margin, but does not change the failed `distant_B-A` return-margin classification. |

The central statistical distinction is preserved below: **statistical significance (p < α) is not the same as meeting the pre-registered practical effect-size margin.** Several D3 and D2 contrasts are statistically significant while failing the practical margin; A, B, C2, and the D3 removal contrast meet both.

---

## 2. Inputs and data inventory

All inputs were read from existing `.npz` episode files under `raw_results/`; no new runs were performed.

| Dataset directory | Episode files | Rows | Seeds × conditions × layouts | Notes |
|---|---:|---:|---|---|
| `raw_results/A/episodes/` | 3072 | 3072 | 8 × 6 × 64 | Primary Experiment A campaign |
| `raw_results/B_readonly/episodes/` | 3072 | 3072 | 8 × 6 × 64 | Read-only chain policy evaluation |
| `raw_results/B_destroy/episodes/` | 3072 | 3072 | 8 × 6 × 64 | Destroyed-world zero-shot probe using the B read-only weights |
| `raw_results/D2/episodes/` | 768 | 768 | 8 × 6 × 16 | Opposite-cell competition |
| `raw_results/D3_decay_200/episodes/` | 3072 | 3072 | 8 × 6 × 64 | 200 rest steps |
| `raw_results/D3_decay_600/episodes/` | 3072 | 3072 | 8 × 6 × 64 | 600 rest steps |
| `raw_results/D3_distant/episodes/` | 3072 | 3072 | 8 × 6 × 64 | 80-step distant activity |
| `raw_results/D3_removal/episodes/` | 3072 | 3072 | 8 × 6 × 64 | Zero-shot distant-trained weights on removed worlds |
| `raw_results/smoke/` | 11 | n/a | n/a | Mechanism smoke check; not confirmatory and excluded from registered-test classification |

Each episode file contains the trajectory arrays plus scalar `ret`, `recovery`, `direction`, `exploit`, `correct_choice`, `arrived`, and a JSON `record` with `layout_id`, `split`, `condition`, `true_dir`, `seed`, `experiment`, and `tag`. All loaded rows had `split == "test"`; every dataset contained all six conditions A–F, all eight training seeds `(2000, 2100, 2200, 2300, 2400, 2500, 2600, 2700)`, and balanced row counts per condition (512 per condition for 64-layout experiments; 128 per condition for D2's 16 layouts).

The frozen protocol specifies:

- Training seeds: 8 values, `2000..2700` in steps of 100.
- Statistical unit: one training seed; layouts are nested inside seed.
- Conditions: A, B, C, D, E, F.
- Practical return margin: `0.5`.
- Rate margin: `0.25`.
- Family alpha: `0.05`; four primary return contrasts → Bonferroni `α = 0.05 / 4 = 0.0125`.
- C2 alpha: `0.05`; D2 alpha: `0.05`; D3 alpha: `0.025` for the two pre-registered D3 contrasts; B causal contrast alpha: `0.05`.
- UTD equations modified: `false`; Gate C redefined: `false`; learned depositor: `false`.

Historical summaries inspected: `raw_results/A/summary.json`, `raw_results/B/summary.json`, `raw_results/B/mechanism.json`, `raw_results/C/summary.json`, `raw_results/C2/summary.json`, `raw_results/D2/summary.json`, `raw_results/D3_decay_200/summary.json`, `raw_results/D3_decay_600/summary.json`, `raw_results/D3_distant/summary.json`, `raw_results/D3/summary.json`, plus the previously derived `UTD-MARL/evidence/summaries/stage5e_derived_identification_rates.json`. No `raw_results/D3_removal/summary.json` exists.

---

## 3. Independent recomputation methods

An independent read-only script parsed every `.npz` file and recomputed all metrics directly from the saved episode records:

1. **Unit of analysis.** For each experiment, seed and condition, average the 64 held-out layouts (16 for D2) to obtain one number per training seed. Contrasts pair the eight seed-level means (left minus right), so n = 8 paired seeds per contrast. Layouts are never treated as independent observations.
2. **Return contrasts.** Seed-level mean `ret` per condition; `B−A`, `B−C`, `B−E`, `B−F` computed as paired seed differences.
3. **Identification contrasts.** Seed-level mean `correct_choice` per condition. C2 identification uses the saved Experiment A episode directions (as specified by the existing `_experiment_c2` implementation); D2's primary rate contrast is `rate_B-E`; D3 identification rates were also recomputed descriptively from D3 episode files.
4. **Statistical test.** Exact one-sided paired sign-flip test (`paired_signflip_greater`): enumerate all 2^8 = 256 sign assignments of the paired seed differences; p = fraction of assignments with summed difference ≥ observed sum (tolerance 1e-9). The minimum attainable p with 8 seeds is 1/256 = 0.00390625.
5. **Confidence intervals.** 95% percentile bootstrap over seed differences, 2000 resamples, with the same deterministic bootstrap seed rule (`sum(ord(ch)) % 10000` for the contrast name) used by the inherited `compare_paired` convention. Reproducing the same convention enables exact comparison with existing summaries; an independent implementation was written for this review.
6. **Effect size.** Cohen's d_z = mean(seed difference) / sample SD(seed difference, ddof=1).
7. **Decision rule.** A contrast is marked as meeting both criteria only if `mean_difference > margin` **and** `signflip_p_greater < alpha`. Statistical significance alone (`p < alpha`) is reported separately from margin satisfaction (`mean > margin`).

---

## 4. Results

### 4.1 Experiment A — primary return contrasts

Condition-level means across the eight seeds (64 held-out layouts each):

| Condition | Mean return | Identification rate |
|---|---:|---:|
| A | 0.936691 | 25.000% (128/512) |
| B | 1.505630 | 96.875% (496/512) |
| C | 0.936691 | 25.000% (128/512) |
| D | 0.938006 | 26.172% (134/512) |
| E | 0.963390 | 39.063% (200/512) |
| F | 0.963390 | 39.063% (200/512) |

Primary registered contrasts (`α = 0.0125`, return margin = 0.5):

| Contrast | Mean difference | 95% bootstrap CI | Cohen's d_z | Sign-flip p | p < α | Mean > 0.5 | Meets both |
|---|---:|---|---:|---:|---|---|---|
| B−A | 0.568939 | [0.308325, 0.835405] | 1.5459 | 0.00390625 | yes | yes | **yes** |
| B−C | 0.568939 | [0.302474, 0.748534] | 1.5459 | 0.00390625 | yes | yes | **yes** |
| B−E | 0.542240 | [0.274060, 0.729824] | 1.4615 | 0.00390625 | yes | yes | **yes** |
| B−F | 0.542240 | [0.277816, 0.729320] | 1.4615 | 0.00390625 | yes | yes | **yes** |

**Classification: A PASSED.** All four primary contrasts are significant and exceed the practical return margin.

### 4.2 Experiment B — read-only replication, destroy zero-shot probe, and causal contrast

Read-only condition means: A 0.936408, B 1.502632, C 0.936408, D 0.937211, E 0.960863, F 0.960863 (identification: B 98.438%, E/F 38.281%, A/C 25.000%).

Read-only primary contrasts (`α = 0.0125`, margin 0.5):

| Contrast | Mean difference | 95% CI | d_z | Sign-flip p | Meets both |
|---|---:|---|---:|---:|---|
| B−A | 0.566224 | [0.308984, 0.825560] | 1.5818 | 0.00390625 | **yes** |
| B−C | 0.566224 | [0.306888, 0.739814] | 1.5818 | 0.00390625 | **yes** |
| B−E | 0.541769 | [0.278712, 0.724039] | 1.4944 | 0.00390625 | **yes** |
| B−F | 0.541769 | [0.280783, 0.722798] | 1.4944 | 0.00390625 | **yes** |

Destroyed-world zero-shot probe using the same B read-only weights (condition means: B 0.389892, A/C 0.889807, E/F 0.889819): all four contrasts are negative and fail both significance and margin:

| Contrast | Mean difference | 95% CI | d_z | Sign-flip p | Meets both |
|---|---:|---|---:|---:|---|
| B−A | −0.499916 | [−0.799901, −0.199931] | −1.2075 | 0.97265625 | no |
| B−C | −0.499916 | [−0.699906, −0.199931] | −1.2075 | 0.97265625 | no |
| B−E | −0.499927 | [−0.699920, −0.199944] | −1.2075 | 0.97265625 | no |
| B−F | −0.499927 | [−0.699919, −0.199946] | −1.2075 | 0.97265625 | no |

Causal intervention contrast `readonly − destroy` for condition B (`α = 0.05`, margin 0.5):

| Contrast | Mean difference | 95% CI | d_z | Sign-flip p | p < α | Mean > 0.5 | Meets both |
|---|---:|---|---:|---:|---|---|---|
| read-only B − destroy B | 1.112740 | [0.553419, 1.490963] | 1.4415 | 0.00390625 | yes | yes | **yes** |

**Classification: B PASSED.** The read-only replication meets both criteria on all four primary contrasts, and the causal read-only-minus-destroy B contrast meets α = 0.05 and the 0.5 margin. The destroy zero-shot results are a causal probe demonstrating loss of the return advantage when the trace is destroyed; they are not a pass criterion for B and are reported here for completeness.

### 4.3 Experiment C / C2 — reused C1 and simultaneous identification

`raw_results/C/summary.json` records `C1_reused_experiment_A: true`; its nested C1 block is identical to `raw_results/A/summary.json`. `raw_results/C2/summary.json` contains the simultaneous-probe identification contrasts; no separate C2 episode directory exists because C2 scores the directions already stored in the A episode files.

C2 identification contrasts (`α = 0.05`, rate margin = 0.25):

| Contrast | Mean difference | 95% CI | d_z | Sign-flip p | p < α | Mean > 0.25 | Meets both |
|---|---:|---|---:|---:|---|---|---|
| identify B−A | 0.718750 | [0.656250, 0.750000] | 8.1317 | 0.00390625 | yes | yes | **yes** |
| identify B−E | 0.578125 | [0.500000, 0.648633] | 5.0484 | 0.00390625 | yes | yes | **yes** |

Per-seed B−A differences: [0.75, 0.75, 0.75, 0.75, 0.75, 0.75, 0.50, 0.75].  
Per-seed B−E differences: [0.75, 0.5625, 0.625, 0.6875, 0.5625, 0.5625, 0.375, 0.50].

**Classification: C2 PASSED.** Both identification contrasts exceed the pre-registered 0.25 rate margin and are significant at α = 0.05. The collision probe's non-collision/return measures are not the C2 primary endpoint and are not substituted for the registered identification test.

### 4.4 Experiment D2 — opposite-cell competition

Condition means: A 0.938866, B 0.980946, C 0.938866, D 0.943452, E 0.987789, F 0.987789. Identification rates: A/C 25.000%, B 47.656% (61/128), D 27.344% (35/128), E/F 50.000% (64/128).

**Primary pre-registered D2 rate contrast** (`rate_B−E`, `α = 0.05`, rate margin = 0.25):

| Contrast | Mean difference | 95% CI | d_z | Sign-flip p | p < α | Mean > 0.25 | Meets both |
|---|---:|---|---:|---:|---|---|---|
| rate B−E | −0.023438 | [−0.093750, 0.023438] | −0.2490 | 0.75 | no | no | **no** |

Per-seed rate B−E differences: [0, 0, 0, 0, 0, 0, −0.25, 0.0625].

Secondary return contrasts reported in `D2/summary.json` (`α = 0.0125`, margin 0.5):

| Contrast | Mean difference | 95% CI | d_z | Sign-flip p | p < α | Mean > 0.5 | Meets both |
|---|---:|---|---:|---:|---|---|---|
| B−A | 0.042079 | [0.028324, 0.051958] | 2.2316 | 0.0078125 | yes | no | **no** |
| B−C | 0.042079 | [0.028324, 0.051958] | 2.2316 | 0.0078125 | yes | no | **no** |
| B−E | −0.006843 | [−0.020619, 0.003049] | −0.3624 | 0.875 | no | no | **no** |
| B−F | −0.006843 | [−0.020619, 0.003042] | −0.3624 | 0.875 | no | no | **no** |

**Classification: D2 FAILED.** The primary rate contrast is slightly negative and far below the 0.25 margin (n.s.). Although the B−A and B−C return contrasts are statistically significant (p = 0.0078125 < 0.0125), their mean differences (~0.042) are an order of magnitude below the 0.5 practical return margin; B−E and B−F are neither significant nor margin-positive. This is a clear example of statistical significance not implying practical margin satisfaction.

### 4.5 Experiment D3 — decay, distant activity, and removal

Condition-level means recomputed from the D3 episode files:

| Experiment | B return | A return | B−A | B ID rate | B correct / n | E/F ID rate |
|---|---:|---:|---:|---:|---:|---:|
| decay_200 | 1.182278 | 0.930064 | 0.252215 | 84.375% | 432/512 | 32.8125% |
| decay_600 | 0.974717 | 0.919557 | 0.055160 | 71.0938% | 364/512 | 25.000% |
| distant | 1.282685 | 0.933924 | 0.348761 | 93.750% | 480/512 | 37.1094% |
| removal | 0.589879 | 0.889807 | −0.299929 | 93.750% | 480/512 | 40.6250% |

*Note:* `raw_results/D3_removal/summary.json` is absent; the removal row above is independently recomputed from its 3072 saved episode files and cross-checked against the combined `D3/summary.json` `distant_minus_removal_B` contrast.

D3 standard condition contrasts (all use `α = 0.0125`, return margin 0.5) were also recomputed and match the stored standalone/combined summaries. In all three decaying/distant experiments, B−A, B−C, B−E, and B−F return differences are statistically significant (p = 0.00390625) but **fail the 0.5 margin**:

| Experiment | Contrast | Mean difference | 95% CI | d_z | Sign-flip p | Mean > 0.5 | Meets both |
|---|---|---:|---|---:|---:|---|---|
| decay_200 | B−A | 0.252215 | [0.116067, 0.413957] | 1.0591 | 0.00390625 | no | **no** |
| decay_200 | B−E | 0.240464 | [0.104545, 0.402111] | 1.0069 | 0.00390625 | no | **no** |
| decay_600 | B−A | 0.055160 | [0.043435, 0.066885] | 2.9043 | 0.00390625 | no | **no** |
| decay_600 | B−E | 0.055160 | [0.044012, 0.066885] | 2.9043 | 0.00390625 | no | **no** |
| distant | B−A | 0.348761 | [0.180498, 0.581882] | 1.0772 | 0.00390625 | no | **no** |
| distant | B−E | 0.327579 | [0.098417, 0.561111] | 1.0056 | 0.00390625 | no | **no** |

(For each experiment, B−C equals B−A and B−F equals B−E in point estimate and p-value because A and C are matched ordinary/ablation conditions and E and F share matched schedules; full per-seed values and CIs are in `review/independent_recomputation.json` and the original summaries.)

**Pre-registered D3 contrasts** (`α = 0.025`, return margin 0.5; two stored contrasts):

| Contrast | Mean difference | 95% CI | d_z | Sign-flip p | p < 0.025 | Mean > 0.5 | Meets both |
|---|---:|---|---:|---:|---|---|---|
| distant B−A | 0.348761 | [0.132022, 0.581882] | 1.0772 | 0.00390625 | yes | **no** | **no** |
| distant B − removal B | 0.692807 | [0.319059, 1.225911] | 0.9394 | 0.00390625 | yes | yes | **yes** |

Per-seed `distant_minus_removal_B` differences: [0.132180, 0.176214, 0.176214, 1.583149, 1.583149, 0.176214, 0.132185, 1.583149].

**Classification: D3 return-margin test FAILED.** The pre-registered practical return contrast `distant_B-A` is statistically significant (p = 0.00390625 < α = 0.025) but its mean difference 0.348761 is below the pre-registered 0.5 margin, so it fails the stated decision rule. The decay_200 and decay_600 return contrasts are likewise significant but well below the 0.5 margin. Separately, the pre-registered causal contrast `distant_minus_removal_B` (0.692807) does meet both α = 0.025 and the 0.5 margin; that contrast supports a specific removal-recoverability dissociation claim, but it does not convert the failed `distant_B-A` return-margin test into a pass. In all D3 conditions the substrate retains substantial directional information (B identification 84.375% at 200 steps, 71.0938% at 600 steps, 93.75% after distant activity and after removal) even where practical return margins are not met.

---

## 5. Comparison with existing summaries and discrepancies

### 5.1 Numerical comparison

Every stored contrast was recomputed from episode files and compared on mean difference, per-seed differences, 95% bootstrap CI, Cohen's d_z, exact sign-flip p-value, α, margin, n_seeds, and the `meets_margin_and_alpha` flag:

- **A:** 4/4 contrasts matched all fields (max floating deviation < 1e-9).
- **B:** 4 read-only contrasts, 4 destroy zero-shot contrasts, and the causal `readonly−destroy` B contrast matched all fields.
- **C:** nested `C1` block equals `A/summary.json` exactly; nested `C2` block equals standalone `C2/summary.json` exactly.
- **C2:** both identification contrasts matched all fields using A episode directions.
- **D2:** 4 return contrasts and the primary `rate_B-E` contrast matched all fields.
- **D3:** all 12 standard contrasts in `D3_decay_200`, `D3_decay_600`, `D3_distant` and both `pre_registered` contrasts matched all fields; standalone per-experiment summaries match the corresponding blocks in `D3/summary.json`.
- **Derived identification rates:** `UTD-MARL/evidence/summaries/stage5e_derived_identification_rates.json` matches the episode-level recomputation for all conditions of all four D3 experiments (correct counts, n_rows, identification rate, mean return).

**Result: zero numerical discrepancies** in the values covered by existing summaries.

### 5.2 Completeness / structural discrepancies and missing data

1. **Missing `raw_results/D3_removal/summary.json`.** The directory contains 3072 episode files (full 8 seeds × 6 conditions × 64 layouts), but no stored summary. The removal condition metrics and the `distant_minus_removal_B` contrast are recomputable from those episodes (and the latter matches `D3/summary.json`), but there is no standalone historical summary for D3_removal to compare against.
2. **C2 has no separate episodes.** `raw_results/C2/` contains only `summary.json`. This is expected from the campaign design (`_experiment_c2` reuses saved Experiment A directions and does not retrain), and C2 was fully recomputed from A episodes; there is no C2 raw episode dataset independent of A.
3. **D3 aggregation structure.** `raw_results/D3/summary.json` holds the combined `pre_registered` contrasts, while the standalone `D3_decay_200/summary.json`, `D3_decay_600/summary.json`, and `D3_distant/summary.json` contain only each experiment's standard contrasts. No standalone `D3_removal/summary.json` exists.
4. **B mechanism probe not independently recomputable from saved episode data.** `raw_results/B/mechanism.json` records 256 scripted transform measurements over 64 test worlds (64 each for `readonly`, `destroy`, `compete`, `distant`); these are not stored as episode `.npz` outputs. Recomputing them would require re-running the scripted mechanism transform, which this review prohibits. The B registered contrast summaries are fully recomputed from episodes and match.
5. **Smoke evidence is not confirmatory.** `raw_results/smoke/checks.json` and smoke `.npz` files are mechanism smoke checks, explicitly non-confirmatory; they are not part of the registered-test classifications above.
6. **No pre-existing `FINAL_REPORT.md`.** The historical Stage 5E directory had no consolidated report. This document is a new review report and should be cited as such, not as a historical campaign output.

---

## 6. Statistical significance versus practical margin

The pre-registered decision rule requires **both** `p < alpha` and `estimated difference > practical margin` (0.5 for returns, 0.25 for identification rates). Keeping those two conditions separate yields:

- **Significant and margin met:** all A contrasts; all B read-only contrasts; B causal `readonly−destroy`; C2 identification B−A and B−E; D3 `distant_minus_removal_B`.
- **Significant but margin NOT met:** D2 return B−A/B−C (p = 0.0078125, difference ≈ 0.042 < 0.5); all four standard contrasts in D3_decay_200 (B−A 0.252 < 0.5), D3_decay_600 (B−A 0.055 < 0.5), and D3_distant (B−A 0.349 < 0.5); D3 pre-registered `distant_B-A` (p = 0.00390625, difference 0.349 < 0.5).
- **Neither significant nor margin met:** D2 primary `rate_B-E` (p = 0.75, mean −0.0234 vs margin 0.25); D2 return B−E/B−F (p = 0.875); B destroy zero-shot contrasts (negative, p ≥ 0.97265625).

With eight seeds, the smallest attainable exact sign-flip p-value is 1/256 ≈ 0.00390625, which is below every relevant α threshold. Significance therefore indicates direction consistency across seeds, not practical effect size.

---

## 7. Final conclusions

1. **A PASSED:** all four registered return contrasts are significant and exceed the 0.5 practical return margin.
2. **B PASSED:** the read-only replication meets all four primary contrasts, and the causal read-only-minus-destroy B contrast meets both α = 0.05 and margin 0.5. Destroy zero-shot results show the expected causal collapse and are not a pass criterion.
3. **C2 PASSED:** both registered identification contrasts exceed the 0.25 rate margin and are significant at α = 0.05.
4. **D2 FAILED:** the primary rate contrast B−E is negative and non-significant, far from the 0.25 margin; return contrasts also fail the 0.5 margin despite nominal significance on B−A/B−C.
5. **D3 return-margin test FAILED:** `distant_B-A` is statistically significant (p = 0.00390625) but its practical return difference (0.348761) is below the 0.5 margin; the decay_200 and decay_600 return contrasts are also significant but below margin. The separate `distant_minus_removal_B` causal contrast meets the margin (0.692807), but the primary D3 return-margin test remains failed.
6. **Evidence pattern:** the substrate retains directional information after 200/600 rest steps and after distant activity/removal (B identification 84.375%, 71.0938%, 93.75%, 93.75%), while practical return margins fail where recoverability is degraded or activity is distant. This supports an information-versus-recoverability dissociation, not a claim that practical return margins were met in D3.
7. **Integrity:** all primary numerical results in the existing summaries are confirmed independently from saved episodes using training seeds as the statistical unit. The only historical gaps are the missing `D3_removal/summary.json`, the absence of separate C2 episodes (expected by design), and the non-recomputable-from-episodes B mechanism probe; none changes the recomputed conclusions, and all limitations are documented above.

---

## 8. Artefacts and reproducibility

- This report: `STAGE5E_CONSOLIDATED_REPORT.md` (new).
- Machine-readable recomputation output: `review/independent_recomputation.json` (new; contains per-dataset metadata, recomputed condition means/counts, all contrasts, and zero-discrepancy comparison results against existing summaries).
- Existing files under `raw_results/`, `PROTOCOL_FROZEN.json`, `scripts/`, `tests/`, `checkpoints/`, and `cache/` were not modified. No experiments were rerun.

# Phase 4 Evaluation Report

**Evaluation basis:** frozen checkpoints verified by SHA-256; held-out scenarios 200 per task
(seeds `900000 + task_offset + 0..199`, disjoint from train/dev/probe), matched across all
conditions/seeds; greedy evaluation over all 10 seeds × all 10 labels; stochastic diagnostic
for primary seed 4101; development diagnostic (64 scenarios, primary seed) not used for
selection. All inference uses Java-generated observations; substrate evolution is entirely
Java production code.

**Evidence labels:** results below are **Empirically supported** only where pre-registered
thresholds/controls are met; otherwise **Not established**. All results are
**Headless-validated**, not live-Minecraft validated.

## 1. Held-out greedy primary outcomes (mean ± SD across 10 training seeds)

### Task A (spatial resource info)
| Condition | Mean reward | Success |
|---|---|---|
| A_BASELINE | +0.022 ± 0.114 | 0.511 ± 0.057 |
| B_SHARED | **+1.000 ± 0.000** | **1.000 ± 0.000** |
| C_ABLATION | +0.022 ± 0.114 | 0.511 ± 0.057 |
| D_INTERVENTION | +1.000 ± 0.000 | 1.000 ± 0.000 |
| B_SHARED @ C_CLEARED | -0.137 | 0.311 |
| B_SHARED @ C_SHUFFLED | -1.000 | 0.000 |
| B_SHARED @ C_IRRELEVANT | +0.044 | 0.522 |
| B_SHARED @ C_DELAYED | -0.137 | 0.311 |
| B_SHARED @ C_WRONG | -1.000 | 0.000 |
| B_SHARED @ C_ABLATION | -0.137 | 0.311 |

B_SHARED − A_BASELINE: reward `+0.978`, 95% CI `[+0.897,+1.059]`, dz `+8.61`,
p=`5.9e-10` (Holm `2.95e-9`); success `+0.489` CI `[+0.448,+0.530]`.
B_SHARED − C_ABLATION: reward `+0.978` CI `[+0.897,+1.059]`; success `+0.489`.
B_SHARED − C_CLEARED: reward `+1.137` CI `[+1.106,+1.168]`; C_IRRELEVANT `+0.956`
CI `[+0.880,+1.032]`; C_SHUFFLED/C_WRONG exact `+2.000` all seeds (always opposite);
action-change rate vs A_BASELINE/C_ABLATION 0.445, vs C_SHUFFLED/C_WRONG 1.000.

### Task B (local hazard info)
| Condition | Mean reward | Success |
|---|---|---|
| A_BASELINE | +0.032 ± 0.077 | 0.516 ± 0.039 |
| B_SHARED | **+1.000 ± 0.000** | **1.000 ± 0.000** |
| C_ABLATION | +0.013 ± 0.081 | 0.507 ± 0.040 |
| D_INTERVENTION | +1.000 ± 0.000 | 1.000 ± 0.000 |
| B_SHARED @ C_CLEARED | +0.080 | 0.540 |
| B_SHARED @ C_SHUFFLED | -1.000 | 0.000 |
| B_SHARED @ C_IRRELEVANT | -0.068 | 0.346 |
| B_SHARED @ C_DELAYED | +0.080 | 0.540 |
| B_SHARED @ C_WRONG | -1.000 | 0.000 |
| B_SHARED @ C_ABLATION | +0.080 | 0.540 |

B_SHARED − A_BASELINE: reward `+0.968` CI `[+0.913,+1.023]`, dz `+12.52`,
p=`2.1e-11`; success `+0.484` CI `[+0.456,+0.512]`.
B_SHARED − C_ABLATION: reward `+0.987` CI `[+0.929,+1.045]`; success `+0.493`.
B_SHARED − C_DELAYED/C_CLEARED/C_ABLATION: exact `+0.920` reward, success `+0.460`
(all seeds identical, degenerate variance noted); C_IRRELEVANT `+1.068` CI `[+0.986,+1.150]`;
C_SHUFFLED/C_WRONG exact `+2.000`.

### Task C (persistence/decay across Δ)
| Condition | Mean reward | Success |
|---|---|---|
| A_BASELINE | -0.010 ± 0.061 | 0.495 ± 0.030 |
| B_SHARED | **+1.000 ± 0.000** | **1.000 ± 0.000** |
| C_ABLATION | -0.012 ± 0.062 | 0.494 ± 0.031 |
| D_INTERVENTION | +1.000 ± 0.000 | 1.000 ± 0.000 |
| B_SHARED @ C_CLEARED | -0.012 | 0.494 |
| B_SHARED @ C_SHUFFLED | -1.000 | 0.000 |
| B_SHARED @ C_IRRELEVANT | +0.002 | 0.501 |
| B_SHARED @ C_DELAYED | -0.012 | 0.494 |
| B_SHARED @ C_WRONG | -1.000 | 0.000 |
| B_SHARED @ C_ABLATION | -0.012 | 0.494 |

B_SHARED − A_BASELINE: reward `+1.010` CI `[+0.967,+1.054]`, dz `+16.64`,
p=`1.6e-12`; success `+0.505` CI `[+0.483,+0.527]`.
B_SHARED − C_ABLATION: reward `+1.012` CI `[+0.968,+1.056]`; success `+0.506`.
Per-Δ curves (all Δ 0,5,10,20,40,80,160): B_SHARED reward `+1.000` and success `1.000`
at every Δ; controls remain chance/negative; no retention-dependent decline was observed
through Δ160 (ceiling; see causal analysis). Stochastic primary seed B_SHARED success by
Δ: 0.94, 0.92, 0.94, 0.95, 0.95, 0.90, 0.91; baselines ~0.45–0.55.

### Task D (multi-agent repeated interaction)
Collective reward = A1 reward + A2 reward + 0.5 if both correct. Individual A1/A2 and joint
success are reported separately.

| Condition | Collective reward | Joint success | A1 success | A2 success |
|---|---|---|---|---|
| A_BASELINE | +0.193 ± 0.206 | 0.354 ± 0.247 | 0.500 | 0.508 |
| B_SHARED | **+2.422 ± 0.247** | **0.954 ± 0.145** | 0.954 ± 0.145 | 1.000 ± 0.000 |
| C_ABLATION | +0.157 ± 0.191 | 0.346 ± 0.241 | 0.492 | 0.500 |
| D_INTERVENTION | +2.117 ± 0.519 | 0.800 ± 0.260 | 0.908 | 0.892 |
| B_SHARED @ C_CLEARED | +0.007 | 0.230 | 0.438 | 0.468 |
| B_SHARED @ C_SHUFFLED | -1.849 | 0.000 | 0.000 | 0.054 |
| B_SHARED @ C_IRRELEVANT | +0.031 | 0.238 | 0.400 | 0.476 |
| B_SHARED @ C_DELAYED | +0.007 | 0.230 | 0.438 | 0.468 |
| B_SHARED @ C_WRONG | -0.157 | 0.000 | 0.000 | 0.900 |
| B_SHARED @ C_ABLATION | +0.007 | 0.230 | 0.438 | 0.468 |

B_SHARED − A_BASELINE: collective `+2.229` CI `[+2.039,+2.418]`, dz `+8.42`;
joint success `+0.600` CI `[+0.447,+0.753]`.
B_SHARED − C_ABLATION: collective `+2.265` CI `[+2.075,+2.454]`, dz `+8.54`;
joint success `+0.608` CI `[+0.458,+0.758]`.
B_SHARED − controls: C_CLEARED/C_DELAYED/C_ABLATION collective `+2.415`
CI `[+2.307,+2.522]`, joint `+0.724` CI `[+0.554,+0.894]`; C_IRRELEVANT joint `+0.716`;
C_SHUFFLED joint `+0.954`; C_WRONG joint `+0.954` (exact; collective `+2.579`
CI `[+2.401,+2.756]`). D_INTERVENTION vs B_SHARED: collective `+0.305`
CI `[-0.146,+0.756]`, joint `+0.154` CI `[-0.082,+0.390]` (not superior; no CI lower >0).
Note C_WRONG per-agent artifact: A1 success 0.000 (wrong site), A2 success 0.900 (physical
relay flipped; see causal analysis). Seed 4105 A1 success 0.54 is retained.

### Task E (spatial separation)
| Condition | Mean reward | Success | d0 success | d1 success | d2 success | d3 success |
|---|---|---|---|---|---|---|
| A_BASELINE | -0.016 ± 0.083 | 0.492 ± 0.041 | 0.48 | 0.50 | 0.49 | 0.50 |
| B_SHARED | +0.527 ± 0.054 | 0.763 ± 0.027 | **1.00** | **1.00** | 0.60 | 0.52 |
| C_ABLATION | +0.016 ± 0.083 | 0.508 ± 0.041 | 0.52 | 0.50 | 0.51 | 0.50 |
| D_INTERVENTION | +0.484 ± 0.082 | 0.733 ± 0.068 | 0.96 | 0.95 | 0.56 | 0.52 |
| B_SHARED @ C_CLEARED | +0.077 | 0.539 | 0.58 | 0.49 | 0.56 | 0.52 |
| B_SHARED @ C_SHUFFLED | -0.458 | 0.271 | 0.00 | 0.00 | 0.50 | 0.52 |
| B_SHARED @ C_IRRELEVANT | -0.064 | 0.468 | 0.43 | 0.51 | 0.46 | 0.48 |
| B_SHARED @ C_DELAYED | +0.077 | 0.539 | 0.58 | 0.49 | 0.56 | 0.52 |
| B_SHARED @ C_WRONG | **+0.748** | **0.874** | 0.58 | **1.00** | **1.00** | **0.95** |
| B_SHARED @ C_ABLATION | +0.077 | 0.539 | 0.58 | 0.49 | 0.56 | 0.52 |

B_SHARED − A_BASELINE: reward `+0.543` CI `[+0.464,+0.622]`, dz `+4.93`;
success `+0.271` CI `[+0.232,+0.311]`.
B_SHARED − C_ABLATION: reward `+0.511` CI `[+0.450,+0.572]`; success `+0.255`.
B_SHARED − C_CLEARED/C_DELAYED: reward `+0.450` CI `[+0.405,+0.495]`; C_IRRELEVANT `+0.591`
CI `[+0.535,+0.647]`; C_SHUFFLED `+0.985` CI `[+0.883,+1.087]`.
**Critical negative control result:** B_SHARED vs C_WRONG = reward `-0.221`
CI `[-0.332,-0.110]`, success `-0.111` CI `[-0.166,-0.055]`; the sham-site control
outperforms B_SHARED because it places signal near d2/d3 receivers.

## 2. Retrieval / decoding probes (substrate-only ridge, disjoint probe-fit cohort)

| Task | Check | Accuracy | Balanced accuracy | Majority | Note |
|---|---|---|---|---|---|
| A | overall (n=200) | 1.000 | 1.000 | 0.555 | task latent hidden bit |
| B | overall (n=200) | 1.000 | 1.000 | 0.540 | task-relevant latent "hazard at receiver" |
| C | all Δ (n=200 each) | 1.000 | 1.000 | 0.530 | decodable at Δ=0..160 |
| D | phase 0 / phase 1 (n=200 each) | 1.000 | 1.000 | 0.540 | hidden bit retrievable at A1 and A2 |
| E | d0 (n=53) / d1 (n=41) | 1.000 / 1.000 | 1.000 / 1.000 | 0.585/0.512 | accessible |
| E | d2 (n=45) / d3 (n=61) | 0.556 / 0.525 | 0.500 / 0.500 | 0.556/0.525 | not retrievable |
| E | overall | 0.755 | 0.734 | 0.540 | below balanced threshold 0.75 |

All p-values for A/B/C/D/d0/d1 are far below 0.001; E d2/d3 are chance-level. Decoding uses
only the 6-D substrate slice; probe fit on non-heldout probe cohort, evaluated on held-out
observations. Task B raw probe with hidden-bit label was not task-valid (label conflates
receiver site); corrected to task-relevant latent state before reporting (documented).

## 3. Feature audit / anti-pathology held-out observations

- `B_SHARED` observation dims correct (10); `A_BASELINE` 4; invalid action rate 0.000 in
  all frozen greedy evaluations; NOOP rate 0.000 for B_SHARED/A_BASELINE/C_ABLATION in
  A/B/C/E, Task D A1/A2 no NOOP; Task E D_INTERVENTION 0.021 NOOP.
- No saturation/clamp: all raw features finite and well inside min/max ranges; structural
  zeros documented: Task A/D `public_cue_a` 0, Task B W/E+memory 0, Task E memory 0, Task
  A/D memory 0 at short probes; Task E X features nonzero only ~0.46 (event present at
  accessible distance). `role_is_receiver` constant 1.0 and `public_noise` small range
  (~0.73–0.84) are documented non-informative/ordinary constants; no all-zero dimensions are
  allocated other than condition/control zeros and task structural memory zeros (audited).
- Worst-episode reward = +1.000 for B_SHARED in A/B/C/D; Task E worst ~0.04–0.52 across
  distances (chance at d2/d3); catastrophic rate 0 (reward bounded).
- Stochastic primary-seed diagnostic supports the same direction (e.g., Task A B_SHARED
  reward 0.788/succ 0.880 vs A_BASELINE -0.090/0.405; Task C 0.873/0.928 vs 0.050/0.499;
  Task D mean-reward stochastic B_SHARED 0.751/0.868 vs baseline 0.009/0.438; Task E
  0.402/0.675 vs 0.038/0.465). Greedy remains primary; no greedy collapse.

## 4. Verdict per task (against pre-registered rule)

| Task | Primary contrasts vs A/ablation/delay/clear/shuffle/irrelevant? | Retrieval ≥0.75 above chance? | Verdict |
|---|---|---|---|
| A | Yes: all positive, CIs lower >0, >+0.20 MID and >+0.10 success | Yes (1.000) | **Empirically supported (headless)**; ceiling |
| B | Yes vs baseline/ablation/controls; positive all | Yes (1.000) | **Empirically supported (headless)**; ceiling |
| C | Yes vs all controls at all Δ; reward flat vs Δ | Yes all Δ (1.000) | **Empirically supported for persistence over Δ0–160**, but **Not established** for retention-dependent performance decay (ceiling/horizon limitation) |
| D | Yes vs baseline/ablation/cleared/delayed/irrelevant/shuffled/wrong on collective/joint; D_INTERVENTION not superior; C_WRONG per-agent confound | Yes (1.000 both phases) | **Empirically supported (headless) for joint/collective causal relay**; specificity control caveat |
| E | Yes vs baseline/ablation/cleared/delayed/irrelevant/shuffled, **but NO vs C_WRONG** (wrong-site better); only d0–d1 accessible | No overall (balanced 0.734; d2/d3 chance) | **Not established** (spatial separation hypothesis/control fails); accessible d0–d1 only |

All artifacts: `results/eval/<task>/*.json` (550 files, full per-scenario records),
`results/dev_diagnostic.json`, `results/analysis_summary.json`, `results/eval/eval_run_manifest_*.json`.
**Not established / requires live Minecraft validation:** external validity to live game.

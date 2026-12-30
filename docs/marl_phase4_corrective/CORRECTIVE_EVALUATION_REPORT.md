# Corrective Evaluation Report

**Status:** held-out evaluation completed for all pre-registered corrective Task D and Task E
conditions and distances under frozen models; all reported numbers are headless. Negative and
null results are preserved. Primary metric unit is the independent training seed (n=10 per
condition), paired across conditions on identical scenarios; per-scenario values are
descriptive only.

## 1. Evaluation setup executed

- **Frozen protocol check before evaluation:** `eval_phase4c.py` verified protocol SHA-256
  `93b528098505c757afc01b4e5d0b07e9bd808eda57cd75650a66fb94f5094603`, all 10 corrective
  checkpoint hashes, and 20 reused Phase 4 Task D checkpoint hashes against the original Phase 4
  manifest.
- **New held-out cohort:** base `2,000,000`.
  - Task D: 200 scenarios `2,000,000..2,000,199`; 8 conditions; greedy for all 10 reused seeds
    plus stochastic diagnostic for all 10 seeds.
  - Task E: 100 scenarios `2,000,000..2,000,099` evaluated separately at distance override
    `d=0,1,2,3` (400 episodes per condition per seed); 7 conditions; greedy for all 10
    corrective seeds plus stochastic diagnostic for seeds `6101,6102,6103`.
- **Total held-out coverage:** Task D 8 conditions × 2 modes × 10 seeds; Task E 4 distances × 7
  conditions × (10 greedy + 3 stochastic seeds). Run manifest:
  `results/eval/eval_run_manifest.json`; stdout `results/eval_stdout.log`; elapsed ~104.3 s.
- **Invalid action rate:** 0.0 in every task/condition/distance/seed; deterministic greedy
  evaluation and blocked-action handling verified separately in tests.

## 2. Task D held-out greedy results (n=200 scenarios × 10 seeds per condition)

### 2.1 Condition means

| Condition | A1 relay acc | A2 decision acc | Joint success | A1 reward | A2 reward | Collective reward | Relay impulse | Receiver self act. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `B_SHARED` | 0.9530 | 1.0000 | 0.9530 | 0.9436 | 1.0000 | 2.4201 | 0.3050 | 0.0017 |
| `D_SOURCE_WRONG` | 0.0000 | 0.0000 | 0.0000 | -0.9576 | -1.0000 | -1.9576 | 0.3030 | 0.0017 |
| `D_RELAY_WRONG` | 0.9530 | 0.1000 | 0.0530 | 0.9436 | -0.8000 | 0.1701 | 0.3050 | 0.0017 |
| `D_BOTH_WRONG` | 0.0000 | 0.9000 | 0.0000 | -0.9576 | 0.8000 | -0.1576 | 0.3030 | 0.0017 |
| `C_ABLATION` | 0.4410 | 0.4230 | 0.2350 | -0.0380 | -0.0740 | 0.0055 | 0.0000 | 0.0000 |
| `C_RELAY_CLEARED` | 0.9530 | 0.4230 | 0.3760 | 0.9436 | -0.0740 | 1.0576 | 0.3050 | 0.0017 |
| `C_RELAY_DELAYED` | 0.9530 | 0.4230 | 0.3760 | 0.9436 | -0.0740 | 1.0576 | 0.3050 | 0.0000* |
| `C_RELAY_IRRELEVANT` | 0.9530 | 0.5350 | 0.4880 | 0.9436 | 0.0700 | 1.2576 | 0.3050 | 0.0017 |

`*` `C_RELAY_DELAYED` receiver observation slice at the A2 decision is zero; the raw published
substrate captured before the post-decision relay execution is zero at decision time
(`a2_receiver_published_substrate` max 0). Relay executes after decision with matching
impulse/position (verified in telemetry/tests).

### 2.2 Primary and secondary contrasts vs `B_SHARED` (paired over 10 seeds)

| Contrast | Metric | Base | Ctrl | Paired diff | 95% CI | Cohen's dz | p (two-sided) |
|---|---|---:|---:|---:|---|---:|---:|
| `D_RELAY_WRONG` | Collective reward | 2.4201 | 0.1701 | 2.2500 | [1.6845, 2.8155] | 2.846 | 8.54e-6 |
| `D_RELAY_WRONG` | Joint success | 0.9530 | 0.0530 | 0.9000 | [0.6738, 1.1262] | 2.846 | 8.54e-6 |
| `D_RELAY_WRONG` | A1 relay accuracy | 0.9530 | 0.9530 | 0.0000 | [0,0] | — (degenerate) | — |
| `D_RELAY_WRONG` | A2 decision accuracy | 1.0000 | 0.1000 | 0.9000 | [0.6738, 1.1262] | 2.846 | 8.54e-6 |
| `D_RELAY_WRONG` | Retrieval accuracy (probe) | 1.0000 | 0.0470 | 0.9530 | [0.8467, 1.0593] | 6.412 | 8.04e-9 |
| `D_SOURCE_WRONG` | Collective reward | 2.4201 | -1.9576 | 4.3777 | [4.1010, 4.6544] | 11.319 | 5.13e-11 |
| `D_SOURCE_WRONG` | Joint success | 0.9530 | 0.0000 | 0.9530 | [0.8467, 1.0593] | 6.412 | 8.04e-9 |
| `D_BOTH_WRONG` | Collective reward | 2.4201 | -0.1576 | 2.5777 | [2.4019, 2.7535] | 10.491 | 1.01e-10 |
| `D_BOTH_WRONG` | Joint success | 0.9530 | 0.0000 | 0.9530 | [0.8467, 1.0593] | 6.412 | 8.04e-9 |
| `D_BOTH_WRONG` | A2 decision accuracy | 1.0000 | 0.9000 | 0.1000 | [-0.1262, 0.3262] | 0.316 | 0.343 |
| `C_ABLATION` | Collective reward | 2.4201 | 0.0055 | 2.4146 | [2.2733, 2.5559] | 12.221 | 2.58e-11 |
| `C_RELAY_CLEARED` | Collective reward | 2.4201 | 1.0576 | 1.3625 | [1.2777, 1.4473] | 11.490 | 4.49e-11 |
| `C_RELAY_DELAYED` | Collective reward | 2.4201 | 1.0576 | 1.3625 | [1.2777, 1.4473] | 11.490 | 4.49e-11 |
| `C_RELAY_IRRELEVANT` | Collective reward | 2.4201 | 1.2576 | 1.1625 | [0.8669, 1.4581] | 2.813 | 9.38e-6 |

Secondary-control p-values with Holm–Bonferroni adjustment are in
`analysis_summary.json` under `task_d.contrasts[*][metric].p_holm_secondary`; primary
`B_SHARED - D_RELAY_WRONG` was pre-registered and not multiplicity-adjusted. Degenerate
zero-variance contrasts are marked rather than given fake t-tests/effect sizes.

### 2.3 Per-seed outcome details and action changes

- Primary contrast per-seed collective diff (`B_SHARED - D_RELAY_WRONG`):
  `[2.5, 2.5, 2.5, 2.5, 0.0, 2.5, 2.5, 2.5, 2.5, 2.5]`. Nine of ten seeds show the maximum
  separation; seed `4105` shows no difference. In seed 4105 the A1 policy is degenerate:
  it selects `NOOP` on 94/200 hidden-0 scenarios and `RELAY_1` on hidden-1 scenarios
  (`A1 relay accuracy 0.53`), and its A2 policy classifies both zero (when A1 NOOPed) and
  either relay-side signal correctly (A2 accuracy 1.0), so flipping relay side does not change
  outcome. This is reported as per-seed heterogeneity, not dropped.
- `D_SOURCE_WRONG` changes A1 decisions completely (A1 accuracy 0, phase-0 action-change rate
  1.0), and A2 sees mirror-flipped source information (A2 accuracy 0). `D_BOTH_WRONG` produces
  a non-additive cancellation: A1 still fails (source wrong makes it choose the opposite
  relay action), but `relayWrong` flips the physical target back to the correct side relative
  to the hidden bit, so A2 receives correct-looking information (A2 accuracy 0.90, probe
  0.947) while joint success remains 0 because A1 failed. `C_ABLATION` removes source signal
  before A1, degrading A1 accuracy to 0.441 as well as A2 to chance.
- Action-change rates relative to `B_SHARED`: `D_RELAY_WRONG` phase-0 0.0, phase-1 0.90
  (only A2 changes); `D_SOURCE_WRONG` phase-0 1.0, phase-1 1.0; `D_BOTH_WRONG` phase-0 1.0,
  phase-1 0.10; `C_RELAY_CLEARED`/`C_RELAY_DELAYED` phase-1 0.577; `C_RELAY_IRRELEVANT`
  phase-1 0.465; `C_ABLATION` phase-0 0.512, phase-1 0.577.
- Substrate-only probe accuracies on Task D A2 observation slice: `B_SHARED` 1.000,
  `D_SOURCE_WRONG` 0.000, `D_RELAY_WRONG` 0.047, `D_BOTH_WRONG` 0.947, ablation/cleared/
  delayed/irrelevant 0.470 (balanced 0.500). Probe accuracy tracks the received information,
  not reward or joint success (e.g., `D_BOTH_WRONG` high probe but zero joint success).
- Held-out telemetry integrity: for every condition, 2000/2000 episodes had expected source
  target placement (considering hidden bit/source-wrong) and expected relay target class
  (considering action/wrong/irrelevant split); control-specific checks matched all episodes
  except expected NOOP episodes where no relay impulse is correct (1906/2000 for conditions
  with action-dependent relay, i.e., 94 NOOP decisions per 2000 episodes). No integrity
  violation was observed.

### 2.4 Task D stochastic diagnostic (all 10 seeds)

| Condition | Collective reward | Joint success | A1 relay acc | A2 decision acc |
|---|---:|---:|---:|---:|
| `B_SHARED` | 1.8801 | 0.7650 | 0.8970 | 0.8150 |
| `D_SOURCE_WRONG` | -1.4700 | 0.0445 | 0.0495 | 0.1670 |
| `D_RELAY_WRONG` | 0.4247 | 0.1590 | 0.8970 | 0.2400 |
| `D_BOTH_WRONG` | -0.3490 | 0.0100 | 0.0495 | 0.7355 |
| `C_ABLATION` | -0.0387 | 0.1510 | 0.3740 | 0.4095 |
| `C_RELAY_CLEARED` | 0.9589 | 0.3445 | 0.8970 | 0.4095 |
| `C_RELAY_DELAYED` | 0.9589 | 0.3445 | 0.8970 | 0.4095 |
| `C_RELAY_IRRELEVANT` | 1.1106 | 0.4440 | 0.8970 | 0.5085 |

Stochastic primary contrast: collective diff 1.4554, 95% CI [1.0387, 1.8721]; joint success
diff 0.6060, CI [0.4329, 0.7791]; A1 accuracy diff 0.0 degenerate; A2 accuracy diff 0.5750,
CI [0.4092, 0.7408]. Directionally consistent with greedy; lower absolute levels due to
sampling.

## 3. Task E held-out greedy results by distance (100 scenarios × 10 seeds = 1000 episodes per condition)

### 3.1 Condition means per distance

**d0** (co-located; `E_WRONG_MATCHED` is degenerate identical to `B_SHARED`):

| Condition | Reward | Success | Receiver act. | Receiver mem. | Retrieval acc | Balanced acc |
|---|---:|---:|---:|---:|---:|---:|
| `B_SHARED` | 1.000 | 1.000 | 0.013792 | 0.0 | 1.000 | 1.000 |
| `E_WRONG_MATCHED` | 1.000 | 1.000 | 0.013792 | 0.0 | 1.000 | 1.000 |
| `E_ABLATION` | -0.060 | 0.470 | 0.0 | 0.0 | 0.470 | 0.500 |
| `E_CLEARED` | -0.060 | 0.470 | 0.013792* | 0.0 | 0.470 | 0.500 |
| `E_DELAYED` | -0.060 | 0.470 | 0.0* | 0.0 | 0.470 | 0.500 |
| `E_IRRELEVANT` | 0.022 | 0.471 | 0.013792* | 0.0 | 0.530 | 0.500 |
| `E_ABSENT` | -0.060 | 0.470 | 0.0 | 0.0 | 0.470 | 0.500 |

**d1:**

| Condition | Reward | Success | Receiver act. | Receiver mem. | Retrieval acc | Balanced acc |
|---|---:|---:|---:|---:|---:|---:|
| `B_SHARED` | 0.936 | 0.947 | 0.000719 | 0.0 | 1.000 | 1.000 |
| `E_WRONG_MATCHED` | 0.894 | 0.947 | 0.000719 | 0.0 | 1.000 | 1.000 |
| `E_ABLATION` | -0.060 | 0.470 | 0.0 | 0.0 | 0.470 | 0.500 |
| `E_CLEARED` | -0.060 | 0.470 | 0.000719* | 0.0 | 0.470 | 0.500 |
| `E_DELAYED` | -0.060 | 0.470 | 0.0* | 0.0 | 0.470 | 0.500 |
| `E_IRRELEVANT` | 0.010 | 0.465 | 0.000719* | 0.0 | 0.530 | 0.500 |
| `E_ABSENT` | -0.060 | 0.470 | 0.0 | 0.0 | 0.470 | 0.500 |

**d2:**

| Condition | Reward | Success | Receiver act. | Receiver mem. | Retrieval acc | Balanced acc |
|---|---:|---:|---:|---:|---:|---:|
| `B_SHARED` | -0.060 | 0.470 | 1.95e-5 | 0.0 | 1.000 | 1.000 |
| `E_WRONG_MATCHED` | 0.258 | 0.629 | 1.95e-5 | 0.0 | 1.000 | 1.000 |
| `E_ABLATION` | -0.060 | 0.470 | 0.0 | 0.0 | 0.470 | 0.500 |
| `E_CLEARED` | -0.060 | 0.470 | 1.95e-5* | 0.0 | 0.470 | 0.500 |
| `E_DELAYED` | -0.060 | 0.470 | 0.0* | 0.0 | 0.470 | 0.500 |
| `E_IRRELEVANT` | 0.010 | 0.465 | 1.95e-5* | 0.0 | 0.530 | 0.500 |
| `E_ABSENT` | -0.060 | 0.470 | 0.0 | 0.0 | 0.470 | 0.500 |

**d3:**

| Condition | Reward | Success | Receiver act. | Receiver mem. | Retrieval acc | Balanced acc |
|---|---:|---:|---:|---:|---:|---:|
| `B_SHARED` | -0.060 | 0.470 | 2.7e-7 | 0.0 | 1.000 | 1.000 |
| `E_WRONG_MATCHED` | -0.060 | 0.470 | 2.7e-7 | 0.0 | 1.000 | 1.000 |
| `E_ABLATION` | -0.060 | 0.470 | 0.0 | 0.0 | 0.470 | 0.500 |
| `E_CLEARED` | -0.060 | 0.470 | 2.7e-7* | 0.0 | 0.470 | 0.500 |
| `E_DELAYED` | -0.060 | 0.470 | 0.0* | 0.0 | 0.470 | 0.500 |
| `E_IRRELEVANT` | 0.010 | 0.465 | 2.7e-7* | 0.0 | 0.530 | 0.500 |
| `E_ABSENT` | -0.060 | 0.470 | 0.0 | 0.0 | 0.470 | 0.500 |

`*` Receiver activation shown for `E_CLEARED`/`E_IRRELEVANT` is the raw published substrate
recorded before observation override; the policy observation slice is zeroed/constant
respectively. `E_DELAYED` has no timely contribution before decision so raw and observed are
both zero at decision time. Source impulse per event-present episode is matching: 0.212 for
B_SHARED/sham/cleared/irrelevant, 0 for ablation/absent, and delayed contribution impulse
post-decision (mean 0.1696 including absent episodes; event-present total 0.212 after decision).
E_WRONG_MATCHED has identical receiver SELF activation to B_SHARED at every distance, with
mirror-swapped W/E neighbour signals (verified in geometry evidence and telemetry).

### 3.2 Task E correct-source vs matched-sham contrasts by distance

| Distance | Metric | B_SHARED | E_WRONG_MATCHED | Paired diff | 95% CI | Cohen's dz | p |
|---|---|---:|---:|---:|---|---:|---:|
| d0 | Reward / success / retrieval | 1.0 / 1.0 / 1.0 | 1.0 / 1.0 / 1.0 | 0.0 / 0.0 / 0.0 | [0,0] | — degenerate | — |
| d1 | Reward | 0.9364 | 0.8940 | 0.0424 | [-0.2506, 0.3354] | 0.104 | 0.751 |
| d1 | Success | 0.947 | 0.947 | 0.0000 | [-0.1787, 0.1787] | 0.000 | 1.000 |
| d1 | Retrieval / balanced | 1.000 | 1.000 | 0.0000 | [0,0] | — degenerate | — |
| d2 | Reward | -0.0600 | 0.2580 | -0.3180 | [-0.6843, 0.0483] | -0.621 | 0.081 |
| d2 | Success | 0.470 | 0.629 | -0.1590 | [-0.3421, 0.0241] | -0.621 | 0.081 |
| d2 | Retrieval / balanced | 1.000 | 1.000 | 0.0000 | [0,0] | — degenerate | — |
| d3 | Reward / success / retrieval | -0.060 / 0.470 / 1.0 | -0.060 / 0.470 / 1.0 | 0.0 | [0,0] | — degenerate | — |

At d1 the only nonzero per-seed differences are seed 6103 (B_SHARED success 0.47 vs sham
1.00, diff -0.53) and seed 6109 (B_SHARED success 1.00 vs sham 0.00, diff +0.53); all other
seeds are identical, so the mean success difference is exactly 0.
At d2 exact action choices differ on some seeds (action-change rate 0.159) but B_SHARED policy
never predicts event-present (success equals absent fraction 0.470 on all 10 seeds), while
E_WRONG_MATCHED achieves success 0.629 in expectation due to directional weight differences;
this is directionally opposite to a correct-source advantage and statistically nonsignificant
at 0.05 but reported as a negative/nuanced result. At d3 both conditions are exactly chance-like
(success = absent base rate 0.470). No distance shows a significant or directionally positive
correct-source advantage over matched sham. d0 comparison is registered degenerate.

### 3.3 Null-control contrasts (selected; full values in analysis summary)

- `B_SHARED - E_ABLATION`, `- E_CLEARED`, `- E_DELAYED`, `- E_ABSENT`:
  d0 reward diff 1.060, success diff 0.530 (degenerate zero variance because policy is
  deterministic across seeds at d0); d1 reward diff 0.9964, 95% CI [0.8525, 1.1403], success
  diff 0.4770, CI [0.3571, 0.5969], dz 2.846, p 8.54e-6; d2 and d3 reward/success diff 0.0
  (policy already chance-like without signal). Retrieval accuracy difference vs null controls is
  0.530 (balanced 0.500) at every distance, because probes classify nonzero published signal
  as event; this demonstrates information presence but not decision utility at d2/d3.
- `B_SHARED - E_IRRELEVANT`: d0 reward diff 0.978, CI [0.9160, 1.0400], p 5.26e-11; d1 diff
  0.9264, CI [0.7579, 1.0949], p 5.66e-7; d2/d3 diff -0.070, CI [-0.1337, -0.0063], p 0.0347
  (B_SHARED slightly worse than constant-observation at chance levels, a negative result
  preserved).
- Held-out telemetry integrity per distance: all 1000 episodes per condition matched expected
  event-present target placement (530/1000 event-present), all 470 event-absent episodes made
  no contribution and had zero source impulse, except `E_ABSENT` where event-present also made
  no contribution. `E_ABLATION` made contribution calls with zero impulse; `E_DELAYED`
  contributed only post-decision.

### 3.4 Task E stochastic diagnostic (seeds 6101–6103)

Directionally consistent with greedy: d0 `B_SHARED`/`E_WRONG_MATCHED` reward 0.70, success
0.817, retrieval 1.0 identical; d1 `B_SHARED` reward 0.488/success 0.660 vs sham 0.587/0.740
(retrieval 1.0 both); d2 `B_SHARED` -0.036/0.423 vs sham 0.163/0.527 (retrieval 1.0 both); d3
`B_SHARED` -0.085/0.407 vs sham -0.072/0.413 (retrieval 1.0 both). Null controls remain near
chance at all distances.

## 4. Negative and null results retained explicitly

1. Task E correct-source vs matched-sham specificity is **Not established** at every distance:
   d0 degenerate identical; d1 equal success/retrieval and nonsignificant reward difference;
   d2 direction favors sham (nonsignificant); d3 identical.
2. Task E d2/d3 policy utility is absent despite nonzero receiver activation and probe accuracy
   1.000: signals are 1.95e-5 (d2) and 2.7e-7 (d3) mean SELF activation, memory 0, and the
   policy defaults to class-absent decisions (success = 0.47 absent base rate). Retrieval
   accuracy alone overstates practical utility.
3. Task E new corrective training did not outperform reused original Phase 4 Task E policies
   on the validation diagnostic.
4. Task D seed 4105 is an outlier with no relay-location sensitivity due to a degenerate A1/A2
   policy pattern; primary effect is driven by 9/10 seeds (still paired CI lower > 0).
5. Task D `D_BOTH_WRONG` shows non-additive cancellation: A2 accuracy remains high (0.90)
   though joint success is 0 because A1 fails.

# Corrective Causal Analysis

**Scope:** causal/statistical analysis of the corrective Task D controls and Task E mirrored
geometry. All results are **Headless-validated** only; live Minecraft transfer is **Requires
live Minecraft validation** and external validity is **Not established**.

## 1. Analytical separation

The analysis distinguishes the following links and does not collapse them into one claim:

1. **Production pathway:** contribution executes through real Java
   `ZombieSubstrateContributionService.applyCounts` → `ChunkTensionData` integration →
   atomic publication → `MinecraftObservationAdapter.sample`. Verified by Java tests and
   geometry telemetry (requested targets/counts/impulse, ticks, published epochs).
2. **Integration and persistence:** published epoch/tick evolution and receiver activation/
   memory. Decision-time memory is 0 at the short Task E horizon despite activation being
   nonzero; Task D receiver memory is 0. This is reported rather than inferred as persistent
   memory.
3. **Accessibility:** measured published receiver activation/memory at each Task E distance:
   d0 0.0260, d1 0.001357, d2 3.67e-5, d3 5.04e-7 mean event-present SELF activation on dev/
   validation geometry; held-out mean activation across all scenarios (mixing 53% event
   present) d0 0.013792, d1 0.000719, d2 1.95e-5, d3 2.7e-7. Absent-event substrate is 0.
4. **Retrieval:** substrate-only ridge probe fit on a disjoint probe cohort (base
   `1,700,000+110,000`, 200 scenarios) and evaluated on held-out receiver substrate slices.
   Retrieval accuracy/balanced accuracy are reported separately from decisions.
5. **Behavioral response:** greedy and stochastic policy action accuracy, task success, and
   action-change rates relative to `B_SHARED`.
6. **Individual/collective utility:** Task D A1/A2 individual rewards, collective reward,
   joint success; Task E receiver reward/success. These are separated from probe accuracy and
   from accessibility.
7. **Invalid/blocked/degenerate handling:** invalid rate 0 everywhere; zero-variance paired
   contrasts marked degenerate; d0 Task E sham comparison registered degenerate.

## 2. Statistical method

- **Primary independent unit:** independent training seed (n=10, paired across conditions on
  identical scenarios). Scenario-level outcomes are descriptive only.
- **Contrasts:** paired difference base − control; mean/median; paired t 95% CI; two-sided
  paired t-test p-value when non-degenerate; Cohen's dz = mean(diff)/SD(diff); per-seed base,
  control, and difference vectors retained in `results/analysis_summary.json`.
- **Degenerate contrasts:** when paired diff SD = 0, no t-test or dz is fabricated; marked
  `degenerate_zero_variance=true` and CI is the point difference. This occurs often for
  deterministic greedy policies and for fully saturated conditions.
- **Multiplicity:** one pre-registered primary contrast per task (Task E: per distance); Holm–
Bonferroni adjustment applied across secondary control contrasts within each task/distance
family for reward/success/joint/collective/accuracy/retrieval outcomes. Primary contrasts are
reported unadjusted as pre-registered.
- **Decision thresholds (pre-registered):** reward MID 0.20, success MID 0.10, retrieval
  accuracy ≥ 0.75 with balanced chance margin 0.20, minimum 10 seeds. Support requires point
  estimate ≥ MID, paired 95% CI lower > 0, directional superiority over matched control, and
  retrieval threshold where retrieval is claimed. Statistical significance alone is not
  sufficient.

## 3. Task D causal findings

### 3.1 Manoeuvre isolation established

On both dev and validation cohorts (64 scenarios each), all 64/64 terminal checks passed for:
expected source site in `B_SHARED`/`D_RELAY_WRONG`, flipped source only in `D_SOURCE_WRONG`,
flipped relay only in `D_RELAY_WRONG`, both flipped in `D_BOTH_WRONG`; A1 pre-relay
observation identical for `B_SHARED` vs `D_RELAY_WRONG`; relay magnitude/call count/tick
identical; A2 receiver observation differs through production publication; ablation zero
substrate; relay-cleared zero observed slice with positive raw receiver signal; delayed relay
zero timely impulse but positive post-decision impulse; irrelevant relay symmetric W/E signal.
Held-out telemetry verified expected targets in 2000/2000 episodes per condition and controls
in all applicable episodes.

### 3.2 Causal effect of relay location

Primary contrast `B_SHARED - D_RELAY_WRONG`:

- Collective reward diff **2.2500**, 95% CI [1.6845, 2.8155], dz 2.846, p 8.54e-6.
- Joint success diff **0.9000**, CI [0.6738, 1.1262].
- A1 relay accuracy diff **0.0000** degenerate (isolation of A1 from the relay manipulation).
- A2 decision accuracy diff **0.9000**, CI [0.6738, 1.1262].
- Substrate-only retrieval accuracy diff **0.9530**, CI [0.8467, 1.0593].
- Phase-0 action change 0.0; phase-1 action change 0.90: only A2 behaviour changes.

The paired lower CI exceeds the pre-registered reward/success MIDs, and the direct
intervention isolates relay contribution location while matching A0 source, magnitude, timing,
A1 observation/policy/action space, geometry, rewards, integration and seeds. This supports
that **relay contribution location is causally necessary for the receiver obtaining the correct
signal and for collective success under the frozen Task D policies**, with the documented
per-seed exception 4105.

### 3.3 Controls and non-additive nuance

- `D_SOURCE_WRONG`: source flips and A1 fails (A1 acc 0), A2 sees mirror-swapped source-derived
  wrong signal (A2 acc 0, probe 0) → collective diff 4.3777 [4.1010, 4.6544]; A1 action change
  1.0. Source manipulation affects A1, unlike relay manipulation.
- `D_BOTH_WRONG`: A1 fails (source flipped), but relay location is also flipped relative to the
  action, so the physical relay target lands back at the side corresponding to the true hidden
  bit. Result: A2 accuracy 0.90 / probe 0.947, but joint success 0 because A1 failed
  (collective diff 2.5777 [2.4019, 2.7535]). This shows source and relay effects are not
  simply additive and explains why a "both wrong" outcome cannot be interpreted as the sum of
  single manipulations.
- `C_ABLATION`: zero contribution calls' impulse (calls still made with `enabled=false`),
  substrate zero; A1 accuracy drops to 0.441 because A1 also loses source signal, A2 chance
  0.423; collective diff 2.4146 [2.2733, 2.5559].
- `C_RELAY_CLEARED`: relay executes with matched impulse but A2 obs slice zero; A1 unchanged
  (0.953), A2 chance 0.423, joint 0.376; collective diff 1.3625 [1.2777, 1.4473].
- `C_RELAY_DELAYED`: no timely relay impulse; identical A2 observation behavior to cleared
  (A2 0.423) with A1 0.953; post-decision relay impulse/position executes correctly; same
  contrast 1.3625 [1.2777, 1.4473].
- `C_RELAY_IRRELEVANT`: symmetric equal-magnitude contributions at both relay sites give
  symmetric W/E receiver signal (irrelevant to side); A1 0.953, A2 0.535 (near chance),
  joint 0.488; collective diff 1.1625 [0.8669, 1.4581]. Probe balanced accuracy 0.500.
- Retrieval vs utility: `D_BOTH_WRONG` has high retrieval (0.947) but zero joint success;
  `B_SHARED` retrieval 1.0 but decision success 1.0; `C_RELAY_IRRELEVANT` retrieval chance
  0.47/balanced 0.50 and decision near chance. Retrieval is necessary but not sufficient for
  collective utility; Task D utility additionally requires A1 success and relay-location
  alignment.

## 4. Task E causal findings

### 4.1 Geometry equivalence established, not assumed from Euclidean distance

Java geometry verification on dev and validation cohorts (34 event-present seeds each; 102
matched comparisons per cohort) confirmed for d1–d3:

- correct target `(0,0)`, sham target `(2d,0)`, receiver `(d,0)` with symmetric window
  `x=-1..2d+1` at `z=0`;
- identical source impulse/count/calls/tick/published epoch;
- receiver SELF activation/memory absolute difference 0.0; W/E mirror-swap absolute difference
  0.0 within tolerance;
- d0 source and receiver co-located at `(0,0)`, with `E_WRONG_MATCHED` also at `(0,0)`
  (degenerate identical, 34/34).

Thus Euclidean matching was verified through actual production transport/publication/sampling,
including directional W/E structure and symmetric candidate windows.

### 4.2 Retrieval, decision utility, and correct-vs-sham specificity

- **Retrieval probe:** balanced accuracy 1.000 for `B_SHARED` and `E_WRONG_MATCHED` at every
  distance, and 0.500 for all null/cleared/delayed/irrelevant/absent controls. However, at d2
  and d3 this probe detects presence vs absence of a nonzero published signal whose mean
  activation is only 1.95e-5 / 2.7e-7; it is effectively a nonzero-signal detector, not
  evidence of usable long-range communication or correct-location decoding. At d1 both correct
  and sham also have retrieval 1.0 because mirror-swapped W/E still carries the same presence
  information.
- **Decision utility:** d0 `B_SHARED` reward 1.0/success 1.0; d1 reward 0.9364/success 0.947;
  d2 reward -0.060/success 0.470; d3 reward -0.060/success 0.470. At d2/d3 the deterministic
  policy predicts class-absent (success equals absent base rate 0.470 on every seed); no
  utility emerges despite nonzero probe retrieval. Null/ablation/cleared/delayed/absent
  controls all give reward -0.060/success 0.470 (chance-like), confirming that the policy has
  no decision benefit without usable signal at those distances. At d0/d1, dependence on the
  timely published signal is causally confirmed by cleared/delayed/ablation/absent contrasts
  (e.g., d1 reward diff 0.9964, CI [0.8525, 1.1403], p 7.73e-8; success diff 0.4770, CI
  [0.3571, 0.5969]).
- **Correct source vs matched sham:** `B_SHARED - E_WRONG_MATCHED` reward diff d0 0.0
  degenerate; d1 0.0424 [−0.2506, 0.3354] p 0.751 (success diff 0.0); d2 −0.3180
  [−0.6843, 0.0483] p 0.081 (success diff −0.1590; point estimate favors sham, not correct
  source); d3 0.0 degenerate. No distance supports a correct-location advantage; d2's
  direction is opposite and nonsignificant. This is a **null/negative specificity finding**.
- **Long-range claim:** d0/d1 success cannot be generalized to d2/d3. Long-range
  communication/utility beyond d1 is **Not established** and actually **failed** for the frozen
  policy at d2/d3 on held-out scenarios.

## 5. Uncertainty, anomalies, and limitations

- Seed 4105 in Task D has a degenerate policy pattern and zero relay-location contrast; the
  primary result is robust in 9/10 seeds but this heterogeneity is retained.
- Task E seed 6103 fails at d1 under both B_SHARED/sham, and seed 6109 shows an opposite
  per-seed reversal; only 3 seeds were run in the stochastic diagnostic (6101–6103), so
  stochastic generalization is limited.
- Deterministic greedy policies produce many zero-variance paired contrasts; these are marked
  degenerate rather than treated as evidence of infinite precision.
- Probe accuracy is not decision utility; activation magnitude, memory, retrieval, and utility
  are reported separately.
- All evidence is headless synthetic tasks around the production Java substrate path; no live
  Minecraft world, chunk loading, mobs, network or server restart persistence was tested.

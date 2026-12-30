# Corrective Decision Report

**Corrective extension status:** **`CORRECTIVE_EXTENSION_COMPLETE`**  
**Meaning of status:** the pre-registered corrective design, implementation, validation,
training, held-out evaluation, causal/statistical analysis, provenance and reports are complete
and internally valid for the headless scope. This status does **not** mean every scientific
hypothesis was confirmed; negative/null findings are retained below.  
**Original Phase 4 final decision:** remains preserved as `PARTIAL` (historical, unchanged).  
**Evidence scope:** all corrective findings are **Headless-validated**; live Minecraft
behaviour/live mob claims remain **Requires live Minecraft validation**; external/gameplay
validity remains **Not established**.

## 1. Task D questions 1–6

### Q1. Does `B_SHARED` outperform `D_RELAY_WRONG` (relay location only)?

**Yes, empirically supported on the held-out headless cohort, with per-seed caveat.** Paired
over 10 seeds × 200 scenarios: collective reward 2.4201 vs 0.1701, diff **2.2500**, 95% CI
[1.6845, 2.8155], dz 2.846, p 8.54e-6; joint success 0.9530 vs 0.0530, diff **0.9000**, CI
[0.6738, 1.1262]; A1 relay accuracy identical 0.9530 (diff 0 degenerate); A2 decision accuracy
1.0000 vs 0.1000, diff **0.9000**. A1 observation before relay is identical and relay
impulse/calls/tick matched; only relay contribution chunk differs. Phase-0 action change 0.0,
phase-1 action change 0.90. Caveat: 9/10 seeds show maximum separation; seed `4105` has a
degenerate policy with no relay-location sensitivity (paired diff 0.0). Stochastic all-10-seed
diagnostic is directionally consistent (collective diff 1.4554, CI [1.0387, 1.8721]).

### Q2. Are source and relay manipulations independent and matched per episode?

**Yes, implemented and verified.** Dev and validation geometry evidence (64 scenarios each)
passed 64/64 checks per cohort for expected source/relay targets, independent flips for
`D_SOURCE_WRONG`, `D_RELAY_WRONG`, `D_BOTH_WRONG`, identical A1 pre-relay observation for
`B_SHARED` vs `D_RELAY_WRONG`, identical source/relay impulse/call counts/timing, and expected
held-out telemetry in 2000/2000 episodes per condition. Only relay contribution target differs
in the primary contrast; A0 hidden info/site/magnitude/timing, A1 obs/policy/action space/timing,
A2 position/policy/action space, integration, substrate init, difficulty, rewards and seeds are
matched.

### Q3. Do source-only, relay-only, both-wrong and isolated ablation/cleared/delayed/irrelevant controls confirm the causal pathway?

**Yes for the production pathway and causal necessity; with an important non-additive nuance.**
- `D_SOURCE_WRONG`: A1 fails (accuracy 0, action change 1.0), A2 sees mirror-flipped wrong
  information (accuracy 0, probe 0), collective diff 4.3777 [4.1010, 4.6544].
- `D_RELAY_WRONG`: A1 unaffected, A2 receives mirror-swapped receiver substrate through
  production integration/publication/observation, A2 accuracy drops to 0.10; collective diff
  2.2500 [1.6845, 2.8155].
- `D_BOTH_WRONG`: A1 fails (0), but the relay flip reverses the physical target back to the
  true hidden-bit side, so A2 accuracy stays 0.90 and probe 0.947 while joint success is 0
  (collective diff 2.5777 [2.4019, 2.7535]). This is a genuine non-additive cancellation, not a
  defect.
- `C_ABLATION`: calls made with disabled seam (impulse 0), published substrate zero; A1 accuracy
  0.441 (source signal absent), A2 0.423; collective diff 2.4146 [2.2733, 2.5559].
- `C_RELAY_CLEARED`: correct source and relay execute (raw receiver signal positive) but A2
  observed slice zero; A1 0.953, A2 0.423, joint 0.376; collective diff 1.3625 [1.2777, 1.4473].
- `C_RELAY_DELAYED`: matching relay contribution executes after the A2 decision; no timely
  receiver signal (raw 0 at decision); A1 0.953, A2 0.423; identical contrast 1.3625
  [1.2777, 1.4473]; delayed relay target/impulse verified post-decision.
- `C_RELAY_IRRELEVANT`: symmetric equal-total impulse at both relay sites; symmetric W/E
  receiver signal (W=E), A2 0.535 near chance, probe balanced 0.500; collective diff 1.1625
  [0.8669, 1.4581].

### Q4. Does the receiver observe changed signal through the production path without private-state access?

**Yes.** Java tests and telemetry show `B_SHARED` vs `D_RELAY_WRONG` A2 receiver substrate is
mirror-swapped (`W`/`E` exchange, SELF equal), produced by real
`ZombieSubstrateContributionService.applyCounts` → `ChunkTensionData` integration/publication →
`MinecraftObservationAdapter.sample`. Observations remain 10-D ordinary+substrate only with no
hidden bit/private state/telemetry injection; all action contracts unchanged.

### Q5. Are A1/A2 accuracy, joint success, rewards, collective reward, retrieval, action-change and invalid/blocked rates reported with paired statistics?

**Yes.** Complete greedy/stochastic means, per-seed vectors, paired differences, 95% CIs,
Cohen's dz, Holm-adjusted secondary p-values, probe accuracy/balanced accuracy, action-change
rates, telemetry integrity and invalid/blocked rates (0.0 everywhere) are in
`results/analysis_summary.json` and the evaluation/causal reports. Deterministic zero-variance
contrasts are flagged degenerate rather than given fabricated confidence intervals/tests.

### Q6. Does retrieval equal utility in Task D, and are any negative/nuanced results preserved?

**Retrieval is separated from utility and not equivalent.** `D_BOTH_WRONG` has probe accuracy
0.947 yet zero joint success; `C_RELAY_IRRELEVANT` retrieval is chance-level (0.470/0.500) and
A2 utility near chance; `B_SHARED` retrieval 1.0 and high utility. Seed 4105 heterogeneity and
`D_BOTH_WRONG` cancellation are preserved honestly.

## 2. Task E questions 1–7

### Q1. Is the matched sham geometry actually spatially equivalent under Java behaviour for d1–d3? What about d0?

**Yes for d1–d3, verified against production Java transport/publication/sampling, not merely
Euclidean distance; d0 is a registered degenerate case.** Correct source `(0,0)`, receiver
`(d,0)`, sham `(2d,0)`, symmetric candidate window `x=-1..2d+1` at `z=0`. On dev and validation
cohorts (102 comparisons each across 34 event-present seeds): identical target distances, equal
source impulse/calls/tick/published epoch; receiver SELF activation/memory absolute diff 0.0;
W/E mirror-swap absolute diff 0.0. At d0 source and receiver are co-located `(0,0)` and no
distinct zero-distance sham exists; `E_WRONG_MATCHED` at d0 is identical/degenerate (34/34).

### Q2. Does correct source differ from matched sham at each distance in published signal, retrieval, decision success or reward?

**No confirmatory correct-location advantage is established; null/negative at all distances.**
- d0: identical degenerate (reward/success/retrieval all 1.0).
- d1: receiver SELF activation identical 0.000719 with W/E mirror swap; retrieval 1.000 both;
  success 0.947 both; reward diff 0.0424, CI [−0.2506, 0.3354], p 0.751 (nonsignificant).
- d2: SELF 1.95e-5 identical with W/E mirror swap; retrieval 1.000 both; B_SHARED success
  0.470 vs sham 0.629; reward diff **−0.3180**, CI [−0.6843, 0.0483], p 0.081 (direction
  favors sham, nonsignificant). No correct-source benefit; if anything a negative point
  estimate.
- d3: SELF 2.7e-7 identical with W/E mirror swap; both reward −0.060, success 0.470, retrieval
  1.000; exact zero diff.

### Q3. What receiver activation/memory and source magnitude were published at each distance?

Mean event-present SELF activation (dev/validation geometry): d0 0.0260224, d1 0.00135726,
d2 3.67031e-5, d3 5.04363e-7; held-out all-scenario means 0.013792, 0.000719, 1.95e-5,
2.7e-7. Receiver memory at decision time is 0.0 at all distances; absent-event substrate is 0.
Event-present source impulse per episode is matched at 0.212 for B_SHARED/sham/cleared/
irrelevant, 0 for ablation/absent, delayed executes post-decision.

### Q4. Is substrate-only retrieval possible per distance, and is it separate from decision utility?

**Probe retrieval accuracy/balanced accuracy is 1.000 at all distances for B_SHARED and
matched sham, and 0.470/0.500 for null controls — but this must not be read as useful
communication.** At d2/d3 the probe is detecting the presence vs absence of a nonzero
published substrate whose mean activation is only 1.95e-5 / 2.7e-7. Policy decision utility is
absent at d2/d3: reward −0.060, success 0.470 = absent base rate on every seed (policy defaults
to class-absent on held-out). At d0/d1 decision utility is present and causally dependent on
timely published signal (vs ablation/cleared/delayed/absent: d1 reward diff 0.9964, CI
[0.8525, 1.1403], p 7.73e-8), but correct vs matched sham utility is equal/nonsignificant.
Retrieval is therefore separated from, and insufficient for, decision utility.

### Q5. Do distant failures remain visible rather than being hidden in aggregates?

**Yes.** Results are reported separately per distance d0–d3; d2/d3 chance-like success 0.470 and
reward −0.060 are explicit; no aggregate across distances masks them. d0 degenerate sham is
reported separately and excluded from specificity claims.

### Q6. Did null/ablation/cleared/delayed/irrelevant/absent controls behave correctly?

**Yes.** Ablation calls `enabled=false` with zero impulse; cleared executes contribution (raw
receiver substrate positive) but observation slice zero; delayed has no timely contribution and
zero observation before decision, with delayed impulse executed after decision; irrelevant gives
constant observation (0.02, 0.004, ...) independent of state/signal; absent makes zero
contribution calls. All null controls at d0–d3 give chance-level decision outcomes (success
0.470, reward −0.060; `E_IRRELEVANT` 0.465/0.010) and probe balanced accuracy 0.500. Telemetry
integrity: all event-present source targets matched expected placement (530/1000 per condition
per distance), and all 470 event-absent episodes per condition made no contribution and had
zero source impulse.

### Q7. Does this establish long-range communication or correct-location specificity?

**No.**
- Correct-location specificity: **Not established / failed** (no distance favors correct source
  over matched sham; d2 point estimate favors sham; d0 and d3 identical; d1 equal).
- Long-range communication/utility beyond d1: **Not established / failed** for d2/d3 on
  held-out scenarios. Nonzero substrate and probe accuracy 1.000 at d2/d3 do not establish
  usable communication; the policy shows no decision benefit, and memory at decision time is 0.
- Short-range d0/d1 utility and causal dependence on published signal are supported, but d0/d1
  cannot be extrapolated to long range.

## 3. Overall questions 1–5

### Q1. Is the Task D control defect corrected?

**Yes, implemented and tested.** Source and relay manipulations are independent and per-episode
verified; the corrected `D_RELAY_WRONG` differs from `B_SHARED` only in relay contribution
location with matched magnitude/timing/observations/actions/seeds. The held-out primary contrast
supports relay-location causal specificity (with seed 4105 caveat).

### Q2. Is the Task E geometry defect corrected?

**Yes, implemented and empirically verified against actual Java substrate behaviour.** Mirrored
sham geometry with symmetric candidate window gives verified equal accessibility (identical
receiver SELF/W-E mirror) for d1–d3; d0 co-located degeneracy is registered, not hidden. The
scientific specificity/long-range hypotheses remain unconfirmed, which is a negative result,
not an implementation failure.

### Q3. What happens to original Phase 4 findings?

Original Phase 4 evidence is untouched and its final decision remains `PARTIAL`. Within the new
corrective evidence:
- **Validated/retained:** production Java substrate pathway, contribution/integration/
  publication/observation contracts, deterministic replay, Java/Python parity; Task D
  `B_SHARED`/ablation/cleared/delayed/irrelevant pathway findings; Task D relay-location
  specificity now isolated and supported; Task E d0/d1 signal-accessibility and dependence on
  timely published signal; Task E d2/d3 distant failures preserved.
- **Invalidated/replaced:** original Phase 4 Task D `C_WRONG` double-flip interpretation (now
  decomposed into `D_SOURCE_WRONG`, `D_RELAY_WRONG`, `D_BOTH_WRONG`); original Task E `C_WRONG`
  at `(2,0)` as a fair spatial control (replaced by mirrored `(2d,0)` geometry).
- **Not confirmed:** Task E correct-source advantage over matched sham at any distance; Task E
  long-range decision utility beyond d1; original-way interpretation of d0 sham.

### Q4. What is implemented/tested vs empirically supported/failed/unestablished/requires live validation?

- **Implemented / Tested / Headless-validated:** all corrective Java/Python code, controls,
  geometry, parity, replay, schema, hash preservation, provenance; full offline build 217
  suites/1746 tests, 0 failures/errors/skips; original 15 Python + 20 targeted Java tests still
  pass; 12 corrective Python tests + 5 corrective Java tests pass.
- **Empirically supported (headless):** Task D relay-location causal effect on A2 information,
  decisions, joint success and collective reward; source/relay isolation and non-additive
  both-wrong cancellation; Task E mirrored geometry equivalence d1–d3; Task E d0/d1
  signal-dependence of receiver decisions; Task E null/ablation/cleared/delayed/irrelevant/
  absent control behavior; separation of probe retrieval from decision utility.
- **Empirically not supported / failed (headless):** Task E correct-source specificity versus
  matched sham at every distance; Task E long-range decision utility at d2/d3; new corrective
  training outperforming reused Phase 4 Task E policies.
- **Unestablished:** external validity, transfer to live Minecraft worlds/mobs, meaningful
  long-range communication, emergent non-scripted multi-agent behavior.
- **Requires live Minecraft validation:** all live-world/chunk/mob/server-persistence/
  multiplayer behavior and production default effects.

### Q5. Final corrective status and boundary

**`CORRECTIVE_EXTENSION_COMPLETE`** for the headless corrective scope. The corrective extension
fixes both identified experimental-design defects, verifies control isolation and spatial
geometry through the production Java substrate path, completes frozen-policy held-out
evaluation and causal analysis, and records all negative/null findings honestly. It does not
declare Task E long-range/correct-location success, does not alter production semantics, and
does not substitute for live Minecraft validation. Original Phase 1/2/3/4 evidence remains
preserved and unchanged; all corrective provenance is under
`simulation_lab/marl_phase4_corrective/results/provenance.json`.

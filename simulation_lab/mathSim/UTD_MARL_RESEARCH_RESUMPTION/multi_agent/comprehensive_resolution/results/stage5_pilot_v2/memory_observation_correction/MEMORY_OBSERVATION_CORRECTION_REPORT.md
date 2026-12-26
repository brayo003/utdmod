# Stage 5 Memory-Observation Correction Experiment — Final Report

**Experiment ID:** `stage5_memory_observation_correction_v1`  
**Version:** `1.0`  
**Date:** 2026-12-25  
**Directory:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/results/stage5_pilot_v2/memory_observation_correction/`  
**Condition:** original Stage 5 `A_H1` (UTD RAW, history H=1, original reward objective)

## 0. Integrity declaration

All new code and outputs live only inside the new experiment directory above. Original
Stage 5 code, manifests, reports, raw evidence, substrate equations/coefficients,
initialization/update order, rewards/coefficients, PPO architecture/hyperparameters,
action space, dynamics, target generation, sensor coverage/radius, evaluation protocol
and termination were left unmodified. No Git commit, push, reset, or branch change was
performed. Scratch Numba/BLAS caches used `/tmp/opencode/numba_cache`; Python bytecode
writing was disabled. The protected-file and Git before/after comparison is recorded in
`integrity_manifest.json` (original protected tree unchanged; only this experiment
directory added; branch `defect-correction-baseline`, HEAD
`7042bcdf4c9e490ac86000a6863cc9737349d78e` preserved).

## 1. Final classification

Multiple pre-defined classifications apply:

- **`CORRECTION_VALIDATED`** — the isolated corrected memory representation was numerically
  validated in Phase A, preserved observation semantics and improved local
  spatial/temporal fidelity in Phase B, and passed before any training.
- **`CORRECTION_NUMERICALLY_VALID_BUT_NO_LEARNING_GAIN`** — under matched independent
  seeds, matched training budget and deterministic held-out evaluation, correcting the
  memory representation did not produce a consistent learned-exploitation gain; usable-target
  harvest reward remained exactly zero in both arms.
- **`OBSERVABILITY_LIMITATION_REMAINS`** — 99.77% of usable-target decision steps in the
  replayed original evaluation trajectories occur while the target is outside the unchanged
  5-cell local observation window; numerical correction cannot make out-of-window target
  cells observable.
- **`NUMERICAL_CORRECTION_INSUFFICIENT`** — numerical memory fidelity is necessary but not
  sufficient for target exploitation in this setup; the dominant limitation is local
  coverage, not the float32 preprocessing of observed memory cells.

The following classifications do **not** apply: `CORRECTION_PASSES_GATE_C`,
`CORRECTION_IMPROVES_LEARNING_BUT_GATE_C_NOT_PASSED`, `INSUFFICIENT_EVIDENCE` (the matched
test has sufficient evidence to reject a correction-driven exploitation improvement here),
and any Gate C claim from harvest frequency, recovery reward, training reward or privileged
information.

## 2. Explicit answers to required questions

### Q1. Is the corrected memory representation numerically faithful?

**Validated with an explicitly quantified residual tail — not total lossless preservation.**
Selected representation:
`PRIMARY_REPRESENTATION = stable_signed_log1p_eps1e8_f64_to_f32`:
for exact float64 substrate memory `x` read at the same 5 authorized local cells
(self, N, S, W, E), compute
`sign(x) * log1p(|x| / 1e-8) / (8 * ln(10))` in float64, then cast once to float32 at the
PPO interface. Corrected memory slots bypass the running normalizer; all non-memory fields
retain the original raw frame and original `RunningNormalizer`.

On 5,120 sampled full-grid frozen states (5,242,880 nonzero memory values):
- exact-zero loss: **343,470 / 5,242,880 = 6.5512%**, confined to the extreme tiny tail
  (`|x| <= ~1.29e-52`, the float32 output-zero threshold); active values `|x| >= 0.03`
  lost **0 / 68,645** and `|x| >= 0.1` lost **0 / 33,934**;
- sign changes among surviving values: **0**;
- full-grid Spearman (all values): mean **0.999645**, min **0.997131**; surviving-order
  Spearman mean **0.999991**; gradient direction opposite **0**; lost-to-tie **5.27%**;
  gradient-magnitude correlation mean **0.1232**; distinct-value loss
  **1,646,404 / 5,180,640 = 31.78%** from float32 rounding collisions.

On the observed local corpus from the 128 original A_H1 evaluation episodes
(102,400 steps, 486,389 nonzero local memory values): exact-zero loss **0**, sign changes
**0**, active losses **0**, cross-cell opposite-order pairs **0 / 1,021,076**, local
first-difference opposite sign reversals **0 / 485,846** (lost-to-tie 66 = 0.0136%),
local 5-cell Spearman mean **0.98784**.

Alternatives evaluated before selection:
- range-matched `eps=2^-153`, f64→f32: full-grid exact-zero loss **0**, distinct loss
  **32.18%**, gradient-magnitude correlation **−0.108**, worse local pair ties (5.66%),
  first-difference ties (0.109%), temporal Pearson 0.565 — rejected;
- signed sqrt-log1p f64→f32: exact-zero loss **0**, distinct loss **26.95%**, gradient
  magnitude correlation **0.038**, temporal Pearson 0.596, local pair ties 4.94% — rejected
  because it adds a power transform, degrades temporal/magnitude fidelity, and does not
  improve zero loss over the selected representation on observed local states;
- f64→f64 stable log1p: numerically faithful but incompatible with the frozen float32 PPO
  observation interface; frozen `sign_log` f32→f32: **51.47%** full-grid zero loss and
  **66.70%** distinct loss; raw f32 identity: **12.62%** zero loss.

### Q2. Are spatial/temporal semantics preserved?

**Yes, with quantified float32 ties, and markedly improved over the original normalizer.**
On identical frozen static/local states (Phase B replay; 128 episodes, 102,400 steps,
0 replay mismatches for observations, positions, post-usable labels and target state):

| Local metric (486,389 nonzero local memory values) | Original Stage 5 RunningNormalizer | Corrected memory |
|---|---:|---:|
| Exact-zero loss | 0 | 0 |
| Sign changed vs raw memory (normalized value) | 235,734 | 0 |
| 5-cell Spearman mean | 0.39365 | 0.98784 |
| Cross-cell pair opposite order | 343,455 / 1,021,076 (33.64%) | **0** |
| Cross-cell pair lost-to-tie | 297 (0.029%) | 49,154 (4.81%) |
| Self-neighbour opposite order | 119,727 | 0 |
| Temporal Pearson mean | 0.99259 | 0.67064 |
| Temporal Spearman mean | 0.97684 | ~1.0 |
| First-difference opposite sign | 0 | 0 |
| First-difference lost-to-tie | 67,905 (13.98%) | 66 (0.0136%) |
| Normalizer-clipped values | 8,269 | n/a (M bypasses normalizer) |

Non-memory fields are unchanged: raw and normalized non-memory values had 0 mismatches
over 21,600 checked values; observation dimension remained 32; block order
(self, N, S, W, E) and field order (activation, memory, fieldDepth, baseline,
structuralResistance, resource_norm) unchanged; no fields/dimensions added; action mapping
unchanged (6 actions); original deterministic action reproduction had 0 mismatches;
environment final state and resource exact-equal on identical actions. No target
coordinates, usability flags, hidden state, or privileged information were added.

### Q3. Did the correction actually improve the observation?

**Yes locally at the representation level, but only for target cells inside the existing
local window; no global observability improvement.** Phase C on the original A_H1
evaluation replay (102,400 steps, 90,100 pre-usable target cells):
- target in local window: only **208 / 90,100 usable decisions = 0.23%**;
- target outside local window: **89,892 / 90,100 = 99.77%** (prior broader corpus
  reference 96.77% outside).

When the target is in-window (895 steps; 208 usable / 687 unusable):
- corrected memory + original normalized activation rule: TP 208, FN 0, FP 0, TN 687
  (100% accuracy);
- corrected memory alone: TP 208, FP 687 (insufficient; unusable targets can have
  `M > 0.1` while `A >= 0.01`);
- original normalizer rule also reached 100% on this small in-window slice, but corrected
  memory removes 698 clipped target-memory normalizer values and yields 0 usable in-window
  memory zeros; no rule disagreements were observed in-window.

So the corrected M channel is a cleaner and semantically faithful observation when the
target is present locally, but it cannot observe target readiness outside the 5-cell cross.

### Q4. Could target readiness be recognized?

**Only when the target cell is already inside the local 5-cell observation window; not
globally.** In-window readiness `A < 0.01 AND M > 0.1` is perfectly discriminated by the
corrected M + unchanged normalized A rule on the available replay states. Globally, the
unchanged coverage means 99.77% of usable-target decision states are outside the window.
M-only inference is invalid (687 false positives in-window). No target flag or coverage
change was introduced. The target-readiness assessment is recorded separately in
`target_readiness_observability.json`.

### Q5. Was learned exploitation improved?

**No.** Matched training (8 independent seeds per arm, 24 episodes/seed, identical
original schedule, reward, PPO configuration, dynamics and snapshots) followed by
deterministic evaluation (8 configs × 8 seeds per dataset, 800-step episodes):

| Deterministic eval metric (mean per episode) | Original C1..C8 d6 CONTROL | Original C1..C8 d6 INTERVENTION | Held-out C1v..C8v d6 CONTROL | Held-out C1v..C8v d6 INTERVENTION |
|---|---:|---:|---:|---:|
| Total reward | 69.7960 | 74.3646 (+4.57; 3W/4L/1T) | 73.7412 | 73.2341 (−0.51; 3W/4L/1T) |
| Harvest reward | 61.5047 | 65.6500 | 65.3578 | 64.6578 |
| Recovery reward | 0.3041 | 0.7319 | 0.3970 | 0.5926 |
| Survival reward | 8.0000 | 8.0000 | 8.0000 | 8.0000 |
| Harvest frequency | 0.7688 | 0.8206 | 0.8170 | 0.8082 |
| Discovery episode fraction | 0.0156 (1/64) | **0.0 (0/64)** | 0.03125 (2/64) | **0.0 (0/64)** |
| Target occupancy rate | 0.0190 | 0.00012 | 0.0186 | 0.00336 |
| Usable-target occupancy rate | 1.95e-5 | 0.0 | 3.91e-5 | 0.0 |
| Harvest reward at usable target | **0.0** | **0.0** | **0.0** | **0.0** |
| Successful harvest episode fraction | 0.0 | 0.0 | 0.0 | 0.0 |
| Harvest steps at target | 969 (all unusable) | 0 | 946 (all unusable) | 163 (all unusable) |

- In both arms, harvest reward is overwhelmingly harvested **away** from the target;
  target harvest occurred only at unusable target steps (and zero in the intervention's
  original-config evaluation). The exploitation reward (harvest at a usable target) was
  **exactly 0.0** in every arm, seed and dataset.
- Mean time-to-first-discovery is only meaningful for the 1 control episode in original
  configs (step 283) and 2 control episodes in held-out configs (mean 291.5); the
  intervention had zero discoveries. Time-to-first-successful-harvest is undefined in
  both arms (0/64 successful episodes).
- Target occupancy occurred in 5/64 control vs 6/64 intervention episodes (original
  configs), and 7/64 vs 9/64 (held-out); per-seed occupancy difference was mixed
  (3W/2L/3T and 4W/1L/3T).
- The slight numerical total-reward difference on original configs is not consistent
  (3/8 seeds higher, 4/8 lower, 1 tie) and reverses sign on held-out configs; it comes from
  harvest away from the target and tiny recovery differences, not target exploitation.

This demonstrates explicitly that harvest frequency alone would be misleading: both arms
harvest around 77–82% of steps yet neither obtains a single unit of usable-target harvest
reward.

### Q6. Are effects consistent across independent seeds?

**No correction benefit is consistently supported.** For total reward on original configs:
intervention higher in 3/8 seeds, lower in 4/8, tied in 1/8. On held-out configs:
higher in 3/8, lower in 4/8, tied in 1/8. For usable-target harvest reward: identical
zero in 8/8 seeds on both datasets. Discovery rate: 0/8 seeds intervention vs 1/8 control
seeds (original) and 2/8 control seeds (held-out) had any discovered episode. Recovery
reward differences are driven by a small subset of seeds (e.g., seed 953007) and are
not target exploitation. Training reward means were also similar (control 49.84,
intervention 50.39 mean episode total reward across seeds).

### Q7. Does Stage 5 Gate C pass?

**No, under the pre-registered user primary total-return threshold ≥98.24 in ≥4
independent seeds: 0/8 seeds in both arms on both original and held-out configurations.
Gate C is NOT PASSED and no correction-driven Gate C claim is made.**

Threshold reconciliation (registered before training, not redefined after results):
- User-specified primary: total reward ≥ **98.24** (= 50% of harvest-capable oracle
  total 196.470075) in ≥4/8 independent seeds → **NOT_PASSED** (0/8 control, 0/8
  intervention; original and held-out).
- Preserved historical Stage 5 reference: total reward ≥ **78.11** (= 50% of historical
  Stage 4 OD-LGS oracle 156.22) in ≥4/8 seeds → met by control 5/8, intervention 6/8 on
  original configs (held-out 5/8 control, 4/8 intervention). This is reported separately
  and does **not** override the user primary threshold, nor does it demonstrate a
  correction effect (both arms meet it and it is driven by away-target harvest).
- Amended harvest-margin criterion: harvest reward ≥ **2.500** in ≥7/8 seeds → 8/8 in
  both arms on both datasets; again this reflects harvest away from target and is not
  evidence of target readiness or Gate C total-return attainment.
No Gate C claim is based on one seed, harvest frequency, recovery reward, privileged
information, scripted controllers, or training reward without held-out deterministic
evaluation.

### Q8. What is the next justified intervention?

The Phase A/B numerical correction is validated, but Phase C/D/E show the dominant
bottleneck is **observability coverage** (99.77% of usable-target decision states lie
outside the 5-cell local window), not float32 memory preprocessing. The next justified
intervention is therefore **not further tweaking of the memory numeric transform**.
A separately pre-registered experiment should test a local-coverage/exploration change
that preserves all other components: for example, an isolated coverage-expansion variant
(sensor radius or local observation footprint expanded behind a new experimental flag,
with no target coordinates/usability flags/hidden state) and/or an exploration policy
that brings the target inside the local window, with matched CONTROL vs intervention
arms, independent seeds, held-out configurations, deterministic evaluation, and the same
Gate C rules. Such a change requires explicit authorization and must not be conflated with
this numerical-correction result. Until then, the current evidence supports the
conclusion that numerical memory correction alone is insufficient.

## 3. Phase-by-phase record

- **Phase A** (`representation_validation.json`): status
  `PASS_WITH_QUANTIFIED_RESIDUAL_TAIL`; selected primary representation; alternatives
  evaluated and rejected with numbers above; residual tail explicitly quantified
  (6.5512% full-grid exact-zero tail, 0 observed local loss, 0 active-threshold loss).
- **Phase B** (`observation_semantics_validation.json`): status `PASS`; 128-episode
  frozen replay with 0 observation/position/post-usable/target-state mismatches; class-level
  semantics test passed (0 non-memory mismatches raw/normalized; corrected M expected
  values exact; original action reproduction exact; environment state exact; 6 actions).
- **Phase C** (`target_readiness_observability.json`): classification
  `TARGET_READINESS_OBSERVABLE_ONLY_IN_WINDOW_COVERAGE_LIMITATION_REMAINS`; 99.77% of
  pre-usable steps outside local window; in-window 895 steps (208 usable / 687 unusable)
  perfectly classified by corrected M + unchanged A; M-only insufficient (687 FP).
- **Phase D** matched training/evaluation: 16/16 training runs complete (24/24 episodes
  each, 0 errors, 384 raw episode traces), 32/32 deterministic evaluation runs complete
  (8 configs each, 256 episodes, 0 errors, raw traces + hashes verified). Seeds
  `953001..953008` independent and matched; evaluation RNG bases `971000` (original
  C1..C8 d6) and `972000` (held-out C1v..C8v d6), disjoint from training and prior
  experiments. Control uses unmodified original `Stage5Episode`/`ReceiverPolicy`; the
  only arm difference is the isolated corrected memory episode/policy.
- **Phase E** interpretation: no attribution of the absence of target exploitation solely
  to PPO; the observation channel alone cannot see out-of-window target readiness, and
  comparable arms show no consistent benefit from the numerical correction. All 640
  training+eval episodes are recorded in `per_episode_metrics.jsonl`; per-seed paired
  statistics in `per_seed_comparison.json`; learning comparison in
  `learning_performance_comparison.json`; Gate C assessment in
  `stage5_gate_c_assessment.json`; registry in `experiment_registry.json`.

## 4. Limitations

1. Full-grid Phase A figures are potential-operator measurements on 5,120 stride-20
   sampled frozen states, not the loss experienced at every condition/frame.
2. Phase B local metrics use H=1 latest-frame observations on original A_H1 evaluation
   trajectories; cross-cell float32 ties remain (4.81% of valid pairs), though no order
   direction reverses.
3. Phase C in-window accuracy is based on a small number of in-window steps (895 total;
   208 usable) because the original controller rarely approaches the target; it
   demonstrates channel sufficiency when the target is present, not frequent visitation.
4. The matched experiment covers 8 independent seeds, 24 training episodes/seed, and
   800-step deterministic evaluation on original and reflected held-out configs; it does
   not alter the original Stage 5 budget or reward objective.
5. The reported total-reward differences between arms are small, inconsistent in sign
   across datasets, and dominated by away-target harvest, not target exploitation.

# Phase 2 Failure Diagnosis

**Evidence basis:** Frozen Phase 2 outputs and artifacts under
`simulation_lab/marl_phase2/` (`results/eval_summary.json`,
`results/phase2_results_summary.json`, `results/training_summary.json`, per-seed
`results/eval/*.json`, `results/train/*.training.json`, checkpoints, trace banks, and
`Phase2SubstrateBridge.java`). Diagnostic statistics below were independently recomputed
from those files during Phase 3; no Phase 2 artifact was changed.

## 1. Executive diagnosis

Phase 2 establishes that all three policies learn competent headless combat (held-out kill
0.938–0.995), that B's policy function reads substrate input (zeroing/shuffling changes
actions), and that the Java substrate integration/controller path is operational. It does
**not** establish a held-out combat benefit from UTD conditioning:

- B held-out reward mean 18.060 (5 seeds) vs A 21.194 vs C 19.521.
- B−A seed-level difference −3.133, 95% CI [−6.727, 0.460], dz = −1.083; scenario-paired
  difference −3.133, CI [−4.797, −1.469].
- Selected B seed 2001 (20.225) is close to A's worst seed (20.393) and below A's mean; its
  main deficit is behavioral (retreat-heavy, lower fire rate in fire-ready LOS states), while
  the aggregate deficit is dominated by B seeds 2002/2005 collapsing into invalid repeated
  FIRE-without-LOS loops under greedy evaluation.

The underperformance is attributable to a combination of **confirmed Phase 2 training/
deployment and curriculum defects** and **experimental-design limitations**, not to a single
demonstrated intrinsic failure of UTD information:

1. **Confirmed policy/deployment defect:** deterministic greedy FIRE-without-LOS loops cause
   catastrophic blocked-action penalties in B seeds 2002/2005; stochastic training returns
   hid this (B seed 2002 last-100 stochastic reward 20.48 vs greedy replay on the same seeds
   14.29, with 171 FIRE-without-LOS requests and 205 blocked calls).
2. **Confirmed curriculum construct-validity defect:** synthetic exposure saturates at 1 for
   57.5% of train steps and 58.9% of held-out steps, has lag-1 autocorrelation 0.996, and is
   driven only by current activation; memory/field-depth/baseline/structural-resistance/
   positions/presence have no independent causal pathway to dynamics or reward.
3. **Confirmed observation/feature-use distortion:** substrate features are highly redundant
   (activation/depth/baseline correlations ~0.80–0.99); `resource_norm` is an all-zero
   sentinel; memory/field-depth/baseline are nearly unused by B policies (fixed-state ablation
   action-change ≤0.018), while B is most sensitive to `structural_resistance` and
   activation—not to historical/useful substrate channels. Twenty of 30 substrate feature
   scales hit the 50 clamp.
4. **Confirmed behavioral pathology in selected B model:** B_seed2001 chose RETREAT on 59.8%
   of decisions and FIRE on only 60.0% of LOS+fire-ready states, versus A 92.9% and C 90.4%;
   it takes more damage per held-out episode (5.576 vs A 5.374 for selected; B mean 7.457 vs
   A 5.374).
5. **Optimization/seed-variance hypothesis:** B is higher-dimensional, takes longer to train
   and has much larger held-out seed variance (sd 2.651 vs A 0.575/C 1.083) with higher
   policy entropy on held-out states (B 1.076–1.286 vs A 0.834–0.921). With only 5 seeds and
   one architecture/budget, this is consistent with optimization/credit-assignment difficulty,
   but not isolated as the sole cause.

## 2. Observation analysis

### 2.1 Trace and feature statistics

Train traces: 64 x 96; held-out traces: 40 x 96. Present chunk-samples were used for
correlations (train 23,808; held-out 15,360).

| Feature | Train mean / std | Train nonzero fraction | Held-out mean / std | Held-out nonzero fraction | Cross-feature pattern |
|---|---:|---:|---:|---:|---|
| activation | 0.04751 / 0.04065 | 0.774 | 0.04984 / 0.04016 | 0.799 | Correlates 0.82–0.84 with depth/base, 0.82 with exposure |
| memory | 0.00232 / 0.00491 | 0.354 | 0.00242 / 0.00492 | 0.375 | Sparse; correlates 0.87–0.88 with depth/base |
| field_depth | 0.00240 / 0.00279 | 0.767 | 0.00249 / 0.00275 | 0.792 | Correlates 0.99 with baseline |
| baseline | 0.00722 / 0.00835 | 0.766 | 0.00751 / 0.00821 | 0.791 | Redundant with field_depth |
| structural_resistance | 0.35484 / 0.21401 | 0.768 | 0.36493 / 0.20617 | 0.796 | Weakly negative (-0.20 to -0.34) with activation/exposure; mostly 0.5 or variable |
| resource_norm | 0.00000 / 0.00000 | 0.000 | 0.00000 / 0.00000 | 0.000 | Constant zero sentinel; wastes one dimension per chunk |

Presence masks are not constant: all-five-chunks present in 29.7% of train steps and 37.5%
of held-out steps; masks vary across traces/steps. `resource_norm` is always zero by design
(unsupported sentinel), but the policy input still allocates five dimensions to it.

### 2.2 Synthetic exposure saturation and history

`trace_exposure` in `phase2_core.py` is computed **only** from activation:
`signal = row0_activation + 0.5 * mean(activation of present chunks)`,
`exposure = clip((signal - 0.008) / (0.085 - 0.008), 0, 1)`.

| Trace bank | Exposure mean / std | Fraction == 0 | Fraction == 1 | Lag-1 autocorr (mean) | Per-trace mean range |
|---|---:|---:|---:|---:|---:|
| train | 0.7625 / 0.3518 | 0.063 | **0.575** | 0.99637 | 0.135–0.946 |
| held-out | 0.7844 / 0.3361 | 0.059 | **0.589** | 0.99629 | 0.355–0.910 |
| development eval | 0.7566 / 0.3419 | 0.069 | 0.547 | 0.99634 | 0.371–0.895 |

Consequences:

- Most decision steps are pinned at the maximum exposure regime (and most remaining steps
  near low/zero); the training signal is strongly saturated and slow-moving.
- The generator itself uses synthetic high/low regime impulses with regime lengths 8–24 steps
  (55% high-regime probability) plus occasional self-chunk impulses; this is a curriculum
  artifact, not a Minecraft UTD observation distribution.
- Train and held-out trace banks differ in per-trace exposure distribution (train includes
  low-exposure traces down to 0.135; held-out minimum trace mean is 0.355), presence-mask
  rate, and feature statistics, so held-out evaluation is not a clean matched distribution.

### 2.3 Predictive utility of substrate features for future exposure

Linear OLS on held-out trace rows predicts future exposure from current exposure alone versus
current exposure plus all five current substrate features:

| Horizon | Current exposure only R² | Current exposure + all substrate R² | Increment from substrate/history |
|---:|---:|---:|---:|
| 1 step | 0.994 | 0.994 | 0.000 |
| 5 steps | 0.914 | 0.920 | +0.006 |
| 20 steps | 0.357 | 0.363 | +0.006 |
| 40 steps | 0.119 | 0.137 | +0.018 |

Thus memory/history features add negligible predictive information about the only
substrate-coupled environmental quantity in the Phase 2 environment. Current activation
already dominates; there is little incentive or signal for the policy to learn historical
substrate use.

### 2.4 Normalization and dimensionality

For frozen B_seed2001:

- Combat indices 0..17: offset 0, scale 1 (identity).
- Substrate indices 18..47: nonzero offsets on 25/30 slots; all resource slots offset 0,
  scale 50. **20 of 30 substrate feature scales are clamped at 50** (all memory,
  field-depth, baseline, and resource slots); activation scales ~24.7–26.1; structural
  resistance scales ~4.1–6.1.
- Positions 48..49 and presence 50..54: offset 0, scale 1.
- Normalization is training-trace-only and preserves zero for masked condition C, so C's
  remove-obs control is valid (delta exactly 0). However, the 55-D input is mostly redundant
  and includes zero-information dimensions; B's 55-D policy has a larger optimization problem
  than A's 18-D input for little independent causal content.

### 2.5 Which features does the B policy actually use?

Fixed-state feature ablations on deterministic held-out B rollouts (~2.3k decisions/seed;
zero one feature slice while holding all else fixed; fraction of actions changed):

| Feature zeroed | B2001 | B2002 | B2003 | B2004 | B2005 |
|---|---:|---:|---:|---:|---:|
| all substrate+presence | 0.176 | 0.648 | 0.444 | 0.323 | 0.708 |
| activation | 0.193 | 0.238 | 0.308 | 0.302 | 0.445 |
| **memory** | **0.000** | **0.000** | **0.000** | **0.000** | **0.000** |
| **field_depth** | 0.002 | 0.003 | 0.003 | 0.005 | 0.002 |
| **baseline** | 0.005 | 0.018 | 0.008 | 0.013 | 0.004 |
| structural_resistance | 0.197 | **0.627** | 0.272 | 0.277 | 0.355 |
| positions | 0.035 | 0.088 | 0.038 | 0.078 | 0.070 |
| presence | 0.144 | 0.393 | 0.173 | 0.186 | 0.195 |

B policies demonstrably read some substrate input (sensitivity is real), but they
predominantly respond to `structural_resistance`, activation, and presence. Memory,
field-depth, and baseline are essentially ignored, and structural resistance has no
independent causal pathway into dynamics/reward in Phase 2. This is evidence of **input
sensitivity to non-causal or redundant features**, not evidence of extracting useful
historical information.

## 3. Policy behaviour analysis

### 3.1 Aggregate held-out behavior

| Condition | Held-out reward (mean) | Kill | Hit rate/shot | Damage taken | FIRE share | FIRE-no-LOS decisions (fixed rollout) |
|---|---:|---:|---:|---:|---:|---:|
| A (5 seeds) | 21.194 | 0.995 | 0.659 | 5.374 | 0.279 (seed 2001) | 0 all seeds |
| B (5 seeds) | 18.060 | 0.938 | 0.691 | 7.457 | 0.241 (seed 2001) | 253 total (206 B2002 + 47 B2005) |
| C (5 seeds) | 19.521 | 0.968 | 0.638 | 6.499 | 0.271 (seed 2001) | 0 all seeds |

All policies strongly avoid APPROACH (0% across all seeds; a curriculum/action-use
limitation). B is not worse at hitting when it fires (hit rate 0.691 vs A 0.659), but it
fires less efficiently/consistently, retreats/holds more, and takes substantially more damage
in aggregate.

### 3.2 State-conditioned fire behavior (LOS + fire-ready states)

| Model | Decisions | FIRE share given LOS+fire-ready | Non-FIRE choices in LOS+fire-ready |
|---|---:|---:|---|
| A_seed2001 | 675 | **0.929** | AIM 0.071 |
| A_seed2002 | 684 | 0.893 | RETREAT 0.037, AIM 0.070 |
| A_seed2003 | 671 | 0.896 | AIM 0.061, EVADE 0.043 |
| A_seed2004 | 683 | 0.925 | AIM 0.075 |
| A_seed2005 | 703 | 0.888 | RETREAT 0.040, AIM 0.073 |
| **B_seed2001 (selected)** | 927 | **0.600** | RETREAT 0.050, AIM 0.249, EVADE 0.101 |
| B_seed2002 | 946 | 0.501 | HOLD 0.303, REPOSITION 0.152, AIM 0.043 |
| B_seed2003 | 1000 | 0.514 | RETREAT 0.092, AIM 0.367, EVADE 0.027 |
| B_seed2004 | 784 | 0.756 | RETREAT 0.091, AIM 0.144, EVADE 0.009 |
| B_seed2005 | 882 | 0.667 | RETREAT 0.002, AIM 0.331 |
| C_seed2001 | 680 | 0.904 | AIM 0.065, EVADE 0.031 |
| C_seed2002 | 648 | 0.951 | AIM 0.049 |
| C_seed2003 | 661 | 0.995 | RETREAT 0.002, AIM 0.003 |
| C_seed2004 | 695 | 0.931 | AIM 0.069 |
| C_seed2005 | 686 | 0.988 | RETREAT 0.012, AIM 0.000 |

B's selected model fires on only 60.0% of clearly available LOS+fire-ready decisions; C and
A fire ~89–99% of the time in the same states. This is a concrete behavioral pathology in the
selected freezing policy, not merely a noisy scalar reward difference. B's entropy on held-out
states is also higher (mean entropy: B2001 1.076, B2002 1.286 vs A2001 0.834, A2002 0.921;
fraction of decisions with logit margin <0.1: B2001 9.1%, B2002 13.3% vs A2001 1.6%, A2002
0.6%), consistent with less decisive/degraded decision boundaries.

### 3.3 Catastrophic greedy FIRE-without-LOS loop (confirmed failure mode)

On deterministic held-out rollouts:

- `B_seed2002`: 2389 decisions, 681 FIRE requests, **206 FIRE requests with LOS false**;
  207 `LINE_OF_SIGHT_MISSING` blocked counts; worst episodes reached reward −92.94 (episode
  18, 83 LOS blocks) and −89.48 (episode 23, 80 LOS blocks); 10% deaths, 2.5% timeouts,
  held-out reward 13.782, kill 0.875.
- `B_seed2005`: 2394 decisions, 637 FIRE requests, **47 FIRE requests with LOS false**;
  47 `LINE_OF_SIGHT_MISSING` blocked counts; worst episode −53.35 (episode 2, 47 LOS blocks);
  held-out reward 17.320, kill 0.913.
- A and C seeds have **zero** FIRE-without-LOS requests on held-out fixed rollouts.

Because Java/headless validation rejects FIRE without LOS to safe HOLD with a `−1.0` blocked
penalty and does not start a cooldown on fallback, repeated deterministic FIRE-without-LOS
requests at every decision step produce a severe negative trap (up to ~−1.02 per decision).
This is a confirmed policy/deployment failure mode; the environment/controller contract is
faithfully mirrored from Java, but the headless training/evaluation protocol did not catch or
prevent it.

### 3.4 Training stochastic metric vs deployed greedy behavior (confirmed mismatch)

Replaying greedy actions on the same last-100 training episode seeds used for the reported
stochastic last-100 training metric:

| Model | Reported stochastic last-100 reward (kill) | Greedy same-seed reward | Greedy blocked calls | Greedy FIRE-no-LOS |
|---|---:|---:|---:|---:|
| A_seed2001 | 20.28 (0.97) | 20.87 | 50 | 0 |
| A_seed2002 | 21.26 (0.99) | 22.12 | 17 | 0 |
| B_seed2001 | 20.09 (0.99) | 18.73 | 127 | 0 |
| **B_seed2002** | **20.48 (0.99)** | **14.29** | **205** | **171** |
| B_seed2005 | 19.44 (0.96) | 18.76 | 142 | 7 |
| C_seed2002 | 20.85 (0.98) | 19.74 | 35 | 0 |
| C_seed2005 | 19.86 (0.98) | 17.98 | 168 | 0 |

The stochastic training metric masks deterministic policy collapse; B seed 2002 appears
fully trained under stochastic logging (20.48, kill 0.99) but is materially unstable
under greedily deployed evaluation (13.782 held-out reward; repeated FIRE-without-LOS).
This is a confirmed training/logging/evaluation-protocol defect (and a reason to log greedy
development performance and invalid-action rates during any future training).

## 4. Environment and reward analysis

### 4.1 Synthetic exposure-to-combat coupling

In `combat_env.py`, exposure is the only substrate-driven variable:

| Exposure | Hit probability (align 0.5, dist 8) | Arrow damage | Expected shot damage | Target speed | Melee damage | Target attack cooldown |
|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 0.335 | 0.50 | 0.17 | 0.35 | 1.50 | 20 ticks |
| 0.25 | 0.472 | 2.50 | 1.18 | 0.45 | 2.125 | 18 ticks |
| 0.50 | 0.610 | 4.50 | 2.75 | 0.55 | 2.75 | 16 ticks |
| 0.75 | 0.748 | 6.50 | 4.86 | 0.65 | 3.375 | 14 ticks |
| 1.00 | 0.885 | 8.50 | 7.52 | 0.75 | 4.00 | 12 ticks |

Higher exposure makes both arrow damage to the target and target aggression/movement higher.
It is a plausible simple curriculum coupling, but it is invented, not a Minecraft UTD
mechanic; it provides no pathway by which memory, field depth, baseline, structural
resistance, presence, or shared information from another agent can affect future
consequences. Current activation/exposure is nearly sufficient; historical features add
near-zero predictive value (Section 2.3).

### 4.2 Reward incentives and exploit check

Reward terms: `+1.0 * damage_dealt`, `+8.0` kill, `−0.5 * damage_taken`, `−8.0` death,
`−0.02` per step, `−1.0` per blocked/fallback action, `−0.20` per missed shot, `−0.02` per
movement action, `−0.01` AIM, `−8.0` timeout. Anti-exploit tests pass for HOLD/retreat/spam/
no-target/state-farming baselines. However:

- The reward gives no direct substrate-use bonus (correctly), but in this environment only
  current exposure has any substrate causal pathway, so there is no hidden extra reward to
  discover.
- The blocked penalty is the dominant pathological driver: it is necessary to penalize
  invalid requests, but deterministic repeated invalid requests can accumulate catastrophic
  negative returns (observed −90+ episodes). Action masking or explicit greedy validation
  during training is a candidate mitigation; not implemented in Phase 2.
- Reward is dominated by kill/damage outcomes that are near ceiling for A/C (kill ~0.97–1.00),
  leaving limited discrimination between conditions except through damage taken/steps/invalid
  actions; B's deficits show up strongly in damage taken and invalid-action outliers.

### 4.3 Exposure distribution and train/held-out differences

Exposure saturation (57.5% train / 58.9% held-out exactly 1), high temporal autocorrelation
(0.996), and mismatched per-trace ranges are confirmed properties of the synthetic trace
generator. This makes the environment a weak test of history-dependent information: the
current observation almost fully determines the near-future exposure state, and the policy
does not need memory. It also likely increases variance between seeds/training runs because
some traces spend almost all steps at saturation.

## 5. Intervention interpretation

The Phase 2 D interventions are necessary and useful diagnostic probes, but they answer
different questions. They must not be conflated.

| Intervention | What it manipulates | What it establishes | What it cannot establish |
|---|---|---|---|
| `D_remove_obs` (zero substrate+presence at inference; dynamics tied to true trace) | Policy input slice removed while environment still follows trace | B policy output/performance is sensitive to substrate input; removing input is harmful on some seeds (mean reward 4.000; paired −14.060, CI [−37.437, 9.316]) and helps slightly on B2005; fragility/heterogeneity | Not information extraction, not decision quality, not causal benefit of substrate information; zeroing is out-of-distribution for B and confounds missing input with policy instability |
| `D_shuffle_obs` (substrate replaced by next trace at same step; dynamics tied) | Content of substrate input mismatched to environment | Policy can be changed by substrate content (fixed-state change 28.2% mean) but performance is near baseline (18.200; paired +0.140, CI [−2.316, 2.595]) | Not useful information extraction; near-baseline shuffle performance argues against consistent exploitation of trace-specific actionable information |
| `D_env_decoupled_remove_obs` (zero substrate at inference **and** exposure=0 dynamics) | Both policy input and environment dynamics changed | Joint removal of substrate input and exposure-driven dynamics collapses reward (mean −30.037; paired −48.097, CI [−72.353, −23.842]; kill 0; deaths 0.735; timeouts 0.265) | Confounded intervention: cannot separate policy information loss from changed dynamics; not evidence that substrate information helps agents; collapse also includes invalid-action/LOS pathology under zero input and low-exposure combat |
| `C remove_obs control` (masked C policy under zero-substrate observation transform) | Observation transform applied to already-masked model | Transform is a true no-op for C: delta reward exactly 0, kill delta 0 all seeds | No evidence about B or about UTD information value |
| Fixed-state sensitivity (zero/shuffle same observation) | Counterfactual substrate content at identical combat state | Policy function reads substrate slice; zeroing changes 45.95% of actions (per-seed 17.6–70.8%), shuffle 28.22% (20.0–38.1%), TV distance mean 0.387/0.069 | Not decision quality, not information extraction, not consequential performance benefit |
| Feature-slice ablations | Counterfactual individual substrate feature removal | Memory/depth/baseline nearly unused; structural resistance/activation/presence dominate; B relies on features with weak/no independent causal relation to dynamics | Does not show the policy extracts useful historical/state information |

Separating the five claims:

1. **Substrate sensitivity:** **Established (headless).** Fixed-state interventions and D
   rollouts show B's policy function reads substrate features and changes actions.
2. **Causal dependence (input → action, Java path):** **Established at the subsystem level**
   by the Phase 2 Java headless causal-integration test. **Not established** for improved
   decisions/outcomes; D removal is mixed and confounded.
3. **Information extraction:** **Not established.** Memory/history features are essentially
   unused; shuffle performance is near baseline; predicted future exposure adds little beyond
   current exposure; no evidence of decoding useful latent/historical substrate state.
4. **Decision quality:** **Not established; evidence points negative.** B is lower on
   held-out reward/kill, selected model has reduced firing in fire-ready LOS states, and
   some seeds enter invalid FIRE loops.
5. **Consequential performance improvement:** **Not established.** B fails to beat A/C on
   held-out outcomes; seed-level CI crosses zero but point estimate and scenario-paired
   comparison are negative; C removal control is null.

## 6. Confirmed defects vs design limitations vs hypotheses vs genuine negative result

### Confirmed defects / failure modes (evidence-backed)

1. **Greedy invalid-action collapse:** B_seed2002/2005 request FIRE without LOS repeatedly;
   B_seed2002 last-100 stochastic vs greedy mismatch (20.48 vs 14.29; 171 FIRE-no-LOS, 205
   blocked) and catastrophic held-out episodes (−92.94, −89.48). A/C have zero such requests.
2. **Training-vs-deployment metric mismatch:** training summary reports stochastic last-100
   metrics; deployed evaluation is greedy; the mismatch hides deterministic collapse and makes
   training curves misleading.
3. **Synthetic exposure saturation and narrow causal pathway:** 57.5%/58.9% of train/held-out
   steps at exposure=1; lag-1 autocorr 0.996; only activation-derived exposure has any causal
   pathway; memory/depth/baseline/structural/presence/positions have no independent pathway.
4. **Observation redundancy / degenerate normalization:** highly correlated substrate
   features; all-zero `resource_norm` allocated five input dimensions; 20/30 substrate scales
   clamped to 50; memory/depth/baseline effectively unused by policy.
5. **Selected B behavior pathology:** B_seed2001 fires only 60.0% in LOS+fire-ready states
   vs A 92.9%/C 90.4%; retreat-heavy and lower fire share than A/C; selected model takes more
   damage than A's selected seed.
6. **Low discriminative ceiling / narrow curriculum:** A/C kill ~0.97–1.00, all policies avoid
   APPROACH, single fixed obstacle/arena, no multi-agent/history/shared-information mechanism.
   This is a design limitation but confirmed by behavior/output evidence.

### Design limitations of the Phase 2 experiment

- Synthetic 2-D combat and invented exposure coupling; not Minecraft physics or live AI.
- 55-D observation with redundant non-causal features increases optimization difficulty
  relative to 18-D A without supplying useful extra causal information.
- Only 5 training seeds per condition, 3000 episodes, one architecture/hyperparameter set;
  wide seed CIs and large B seed variance limit precision (B−A CI crosses zero at seed level
  even though scenario-paired CI is negative).
- Single held-out trace bank with distribution differences from training; no separate
  development-selected model beyond pre-registered seed 2001; no action-masking/robustness
  training against deterministic invalid loops.
- D interventions are coarse: zeroing/shuffling is out-of-distribution and decoupled dynamics
  confounds input and environment; no causal feature-subset or history-retention controls.
- No mechanism for other-agent information, time gaps, cleared/shuffled histories, collective
  objectives, or coordination.

### Hypotheses not yet confirmed

- Higher-dimensional redundant input and limited training budget/seeds caused B's optimization
  variance and boundary uncertainty (consistent with longer training time, higher entropy,
  larger seed spread; not isolated).
- A meaningful UTD feature/environment mapping (e.g., persistent history or shared-agent
  contribution with calibrated non-saturated dynamics) could yield positive single-agent or
  collective benefit; not tested by Phase 2.
- Action shielding or invalid-action cooldown handling during training would remove the
  greedy collapse and change B/A/C comparisons; plausible but untested.
- Structural-resistance sensitivity in B may be a spurious shortcut learned from training
  traces rather than useful state inference; consistent with correlation/no causal pathway but
  not proven as the sole cause of B_seed2002/2005 behavior.

### Genuine negative result established under the Phase 2 protocol

Under the Phase 2 headless environment, observation contract, reward, training budget, seeds,
and evaluation protocol, full UTD conditioning (B) did **not** outperform combat-only (A) or
masked (C) on held-out reward/kill; point estimates were lower and scenario-paired B−A was
negative. This is an established negative result **for that specific headless protocol**, not
evidence that UTD information cannot benefit agents in a valid environment. The current
evidence cannot disentangle a true intrinsic negative effect of UTD conditioning from the
confirmed curriculum/observation/deployment defects above.

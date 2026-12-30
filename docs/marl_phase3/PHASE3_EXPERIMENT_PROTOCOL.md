# Phase 3 Experiment Protocol (A–D)

**Status:** Protocol design only. No Phase 3 code, training, or experiments were run in this
task. This protocol is written for a future, separately authorized Phase 3 implementation
using the architecture in `PHASE3_IMPLEMENTATION_PLAN.md`.

**Core research question:** Does information carried by the authoritative Java UTD substrate
enable independently acting agents to make measurably better decisions and achieve
consequential collective benefits—not merely change actions?

**Preservation rule:** Phase 1/Phase 2 contracts, frozen model/checkpoints, historical Stage 5E
evidence, UTD equations/coefficients/integration order/state semantics, and production
substrate implementation remain unchanged. All new headless environments consume Java-generated
observations/traces via the production substrate pathway; no parallel Python UTD evolution is
allowed.

## 1. Common experimental standards (apply to A–D)

### 1.1 Frozen contracts and data separation

- New versioned Phase 3 observation/action/experiment contracts (for example
  `utd-minecraft-skeleton-phase3-multiagent-obs-v1` and a new action/experiment schema ID);
  Phase 1/2 schemas remain untouched.
- Java-authoritative trace/observation generation with recorded generator version, command,
  seeds, and SHA-256 hashes.
- Separate **train**, **development**, and **held-out** cohorts generated from distinct seeds
  and scenario families; never reuse held-out seeds/traces for training, hyperparameter
  selection, early stopping, or model selection. No held-out peeking.
- Record all hyperparameters, code hashes, environment contract IDs, normalization
  statistics (computed on training data only), checkpoints, and provenance.
- Preserve Phase 2 frozen model/checkpoints; any new models live under a distinct Phase 3
  namespace and are never overwritten by Phase 2/Phase 3 experiments.

### 1.2 Independent seeds, training budget, and model selection

- Minimum **10 independent training seeds per independently trained agent/policy**
  (`4001..4010`), matched across conditions; if compute permits, pre-register more before
  looking at any held-out data. Repeat/paired scenario seeds are matched across conditions.
- Same architecture, optimizer, observation dimension where applicable, reward, training
  budget (pre-register episodes/updates; suggested fixed 6000 episodes or a fixed step
  budget), and evaluation protocol across compared conditions. Only the manipulated
  information/mechanism differs.
- Select/freeze models **before** held-out evaluation using a predefined rule (for example
  final checkpoint at fixed budget, or development-set criterion pre-registered per seed);
  the deployment model may be the pre-registered first seed or a development-selected model,
  but never selected by held-out performance. Report all seeds, not just the selected one.
- Train/dev/held-out banks: pre-register sizes; suggested minimum training 96 traces x 96
  steps or equivalent multi-agent episodes, development 32 x 96, held-out 200 matched
  scenarios per condition (with scenario seeds fixed and disjoint from train/dev). Exact
  sizes must be frozen before training and justified by runtime feasibility.

### 1.3 Evaluation modes and anti-pathology instrumentation

- **Primary deployment metric:** deterministic greedy policy evaluation (the deployment
  mode), reported separately from stochastic training diagnostics.
- Log requested vs effective actions, every blocked reason, FIRE-without-LOS count/rate,
  death/timeout/kill rates, damage dealt/taken, shots/hits, mean episode return, worst-episode
  return, and catastrophic episode frequency (e.g., reward ≤ −25) for every seed and
  condition.
- Preserve Java action validation semantics. To avoid confounding UTD value with the Phase 2
  invalid-FIRE trap, either (a) pre-register a versioned policy-side valid-action mask
  (computed only from observable combat preconditions and identical across A/B/C/controls) as
  a safeguard, or (b) pre-register both masked and unmasked analyses with masked as primary
  for information-value comparisons. In either case report both and do not silently alter the
  action contract.
- Normalization: training-cohort-only statistics, exact transform recorded; avoid allocating
  dimensions to known all-zero features unless a control explicitly tests them; report
  offsets/scales/clamps.

### 1.4 Statistical analysis

- **Primary unit for inference:** independent training seed (n=10 per condition), paired
  across conditions using identical seeded scenarios. Report mean, standard deviation, 95%
  CI (paired t interval or bias-corrected bootstrap; pre-specify), and effect size (Cohen's
  dz for paired seed differences; standardized mean difference).
- Also report scenario-level paired descriptive statistics (all held-out scenarios), but do
  not treat thousands of scenarios as independent training replications; scenario-level CIs
  measure evaluation-set precision, not training-seed uncertainty.
- Pre-specify **one primary contrast** per experiment (e.g., B−A for Experiment A). Apply
  multiplicity control (Holm–Bonferroni or pre-registered hierarchical testing) to secondary
  contrasts. Report all outcomes, including negative/null results; do not omit failed seeds.
- Missing/invalid data are never silently treated as zero; report exclusions/failures and
  counts.
- Pre-register practical meaningful difference (MID) thresholds below; statistical
  significance alone does not establish a practical/consequential benefit. Required support
  = point estimate ≥ MID AND 95% CI lower bound > 0 for the primary contrast (and requirement
  vs stated controls), plus directional/non-inferiority criteria where specified.

## 2. Experiment A — UTD-conditioned single-agent combat performance

### 2.1 Objective and hypothesis

**H_A:** In an improved headless single-agent environment with calibrated, causally meaningful
UTD substrate features, a policy using UTD substrate information outperforms an otherwise
comparable combat-only policy and controls on held-out combat performance.

**H_A0 (falsification/null):** Full UTD conditioning does not beat combat-only/masked/
shuffled-irrelevant controls by the practical threshold.

### 2.2 Conditions and controls

All conditions use matched scenarios, seeds, architecture, reward, training budget, and
evaluation; only observation content/information differs.

| ID | Observation / condition | Purpose |
|---|---|---|
| A | Combat-only 18-D (reference policy) | Ordinary observation baseline |
| B | Full UTD 55-D (Java-authoritative substrate + presence + positions) | Shared/full UTD information |
| C | Same architecture, substrate/presence masked to zero during training/eval | Absent/disabled-substrate architecture control |
| B_shuf | Full-width observation with substrate shuffled/mismatched during training and/or evaluation (pre-register train-shuffled and eval-shuffled variants) | Shuffled/irrelevant-information control separating mere extra dimensions/regularization from information |
| B_clear | Policy trained on full UTD but evaluated with substrate cleared (zeroed); optionally cleared during training as robustness control | Cleared-substrate control |
| B_disable | Full UTD policy evaluated where causal substrate mechanism is disabled (environment still exposes feature values or cleared as pre-registered) | Disabled-contribution control |
| B_act | Activation-only / minimal-substrate subset (optional preregistered ablation) | Tests whether any gain is only current activation |
| B_mem | Memory/history-relevant substrate subset (optional preregistered ablation) | Tests whether gains come from persistent/history information |

For Experiment A, B must primarily beat **A** (primary contrast), **C**, **B_shuf**, and
**B_clear/B_disable** on the same held-out scenarios. Shuffled/irrelevant substrate must not
produce the gain (if B_shuf ≈ B, the gain is attributable to extra capacity/normalization or
generic input, not UTD information).

### 2.3 Procedure

1. Freeze improved single-agent environment/contract, causal mechanism mapping, calibration
   targets (e.g., no value/regime >25% of decision steps), train/dev/held-out trace banks,
   seeds, budgets, and thresholds before any training.
2. Train 10 seeds per condition (minimum A, B, C, B_shuf; add clear/disable/ablation controls
   as budget permits, pre-registered).
3. During training log both stochastic and periodic greedy development evaluations, invalid/
   blocked/LOS rates, and reward components; no held-out use.
4. Freeze final checkpoints/hashes; select deployment seed by pre-registered rule (not
   held-out).
5. Evaluate all frozen checkpoints on held-out scenarios in greedy mode; run intervention
   controls and fixed-state sensitivity/feature ablations as secondary diagnostics.
6. Analyze with paired seed-level primary contrast and scenario-paired descriptive stats.

### 2.4 Metrics

Primary: held-out mean episode reward (greedy). Key co-primary/secondary: kill rate,
damage taken, mean steps, hit rate, FIRE-without-LOS/blocked rate, catastrophic episode rate,
policy entropy/logit margin. Report CIs/effect sizes for B−A, B−C, B−B_shuf, and all controls.

### 2.5 Practical thresholds, decision rule, falsification

- **Practical threshold (MID):** B−A held-out mean reward ≥ **+1.5 reward points** (about
  +7% relative to Phase 2 A baseline 21.2; absolute threshold fixed a priori) **and** B's kill
  rate is non-inferior to A (mean difference ≥ −0.01, with 95% CI lower bound ≥ −0.03), with
  no increase in invalid-action/catastrophic rates over A's pre-registered acceptable bound.
- **Support H_A only if:** paired seed mean B−A ≥ +1.5 AND its 95% CI lower bound > 0;
  B−C and B−B_shuf point estimates also meet pre-registered positive margins (suggest
  ≥ +1.0 and ≥ +1.0 respectively with 95% CI lower > 0 after multiplicity control); kill
  non-inferiority holds; and the gain is not driven by fewer invalid/blocked actions alone
  (report outcome decomposition: damage dealt/taken, shots, steps, kills).
- **Falsify / fail to support H_A if:** B−A point estimate < +1.5, or 95% CI lower bound
  ≤ 0, or B fails to beat C/B_shuf, or kill-rate non-inferiority fails, or gains vanish when
  the causal substrate pathway is disabled/cleared. A null result is reported as **not
  established**, not as evidence that UTD can never help.

## 3. Experiment B — Cross-agent information transfer

### 3.1 Objective and hypothesis

**H_B:** Agent A can change the shared authoritative Java UTD substrate through the actual
production pathway; independently observing Agent B changes its behavior because of A's
contribution and achieves a measurable improvement in the collective objective without any
direct message passing or private-state sharing.

**H_B0:** B's behavior/outcome is unaffected by A's contribution beyond matched external
conditions, or any change does not improve collective outcome.

### 3.2 Architecture/task requirements

- Headless Java-authoritative multi-agent harness with real `ChunkTensionData` and production
  contribution seam; Agent A actions/contributions alter shared substrate via
  `ZombieSubstrateContributionService.applyCounts` (or documented production seam) →
  `integrateAllSubstrateStates` → publish → `MinecraftObservationAdapter` (or versioned
  wrapper).
- Agent A and Agent B are independent policies/agents: separate parameters/checkpoints,
  separate observations, no direct message passing, no shared private state, no hidden IDs/
  action channels. B observes only its ordinary observations plus the published substrate
  via the shared interface.
- Collective objective pre-registered (e.g., sum/mean of B's task reward and A's bounded
  contribution cost, or shared episode success/reward); report individual and collective
  outcomes separately.
- Observable causal-sensitive states: scenarios where A's contribution changes the published
  substrate in a way relevant to B's decision/outcome, matched across controls with identical
  combat scenario seeds/external events.

### 3.3 Conditions and controls

| ID | Agent A contribution | Agent B observation | Tests |
|---|---|---|---|
| Shared UTD | Enabled via production pathway | Full published UTD substrate + ordinary obs | Cross-agent transfer candidate |
| No-substrate baseline | Enabled | Ordinary combat obs only (no substrate slice) | Value of substrate vs ordinary observations |
| A-disabled | Contribution disabled | Full substrate observation (no A effect) | Separates A contribution from mere presence of substrate observation |
| Cleared | Enabled | Cleared/zeroed substrate observation | Information removal control |
| Shuffled | Enabled | Shuffled/mismatched substrate from another trace/agent/time | Content-specificity control |
| Irrelevant | Enabled | Irrelevant substrate information (constant/orthogonal/randomized independently of A) | Non-specific feature control |
| Common-external-state baseline | Disabled | Matched external conditions/ordinary obs | Separates coincidental response to exogenous state |

All controls hold external scenario seeds, initial states, reward, budget, and B policy
architecture matched. For train/heldout separation, train A and B independently on train
cohorts; evaluate on held-out scenarios with new seeds; freeze models before held-out.

### 3.4 Procedure and metrics

- 10 paired seeds per condition (or independently trained A/B pairs; pre-register exact
  pairing/factorial design), minimum 200 matched held-out scenarios per condition.
- Metrics:
  - **Identification/retrieval:** decoder/probe accuracy (and balanced accuracy) predicting
    A-produced substrate state/contribution from B's observation alone, compared with chance;
    do not feed hidden A info to B.
  - **Behavior change:** B action distribution change rate and total variation distance in
    A-contribution-sensitive states, conditioned on identical external state.
  - **Decision quality / collective outcome:** collective objective, B individual reward,
    kill/success rate, damage taken, invalid/blocked action rate, worst-case episodes.
  - **Causal specificity:** shared UTD vs A-disabled/cleared/shuffled/irrelevant differences;
    report action-change rate and reward deltas for all.
- Bootstrap/seed-level 95% CIs and effect sizes; permutation test for decoding vs chance.

### 3.5 Practical thresholds and falsification

- **Support H_B only if:** shared UTD collective reward exceeds the best matched control
  (No-substrate, A-disabled, cleared, shuffled, irrelevant) by ≥ **+1.5 reward points or
  ≥10% relative improvement** (pre-register which scale is primary; require both absolute
  ≥1.5 and relative ≥10% if baseline near 15–20) with paired 95% CI lower > 0 for
  shared-vs-primary-control and consistency across secondary controls; B behavior changes
  specifically in A-contribution-sensitive states (e.g., ≥10 percentage-point change rate
  over A-disabled with CI lower >0); identification/retrieval accuracy ≥0.75 (or
  pre-registered above-chance margin) for decodable state; and gains disappear when A's
  contribution is disabled/cleared/shuffled. No direct message passing/private sharing is
  verified by construction and tests.
- **Falsify / fail to support H_B if:** shared UTD does not exceed controls by threshold, CI
  includes 0, gains persist under A-disabled/cleared/shuffled/irrelevant, identification is
  not above chance, or behavior/outcome differences are explained by exogenous scenario
  conditions rather than A's contribution.

## 4. Experiment C — Environmental history and retention

### 4.1 Objective and hypothesis

**H_C:** Information produced by an earlier Agent A remains encoded in the authoritative Java
substrate after A leaves and time passes, can be retrieved by an independent Agent B, and
changes B's consequential decision/outcome in a retention-dependent manner; cleared, shuffled,
and ordinary-observation controls do not reproduce the benefit.

**H_C0:** B cannot reliably retrieve/use earlier A information, or outcomes are not improved
relative to controls, or any apparent effect is due to current observable state/exogenous
conditions.

**Non-assumption:** Longer retention is not assumed better; persistence/decay and task timing
must be measured across intervals.

### 4.2 Required sequence and conditions

For each matched scenario and retention interval Δ:

1. Agent A acts/contributes to the shared Java substrate through the production pathway
   (producing a distinguishable environmental trace/state; record A action/contribution).
2. A leaves/becomes inactive (no further A actions/contributions).
3. Time passes Δ ticks/steps via real Java integration/tick advancement; no direct B messages
   and no synthetic copying of A's private state.
4. Agent B independently observes the published substrate through the observer/adapter.
5. B takes a consequential action/decision whose outcome depends on the retained information
   (B's observation must not simply contain the current activation replaced by a trivial
   constant; task must distinguish past information from current external state).

Pre-register retention intervals: **Δ ∈ {0, 5, 10, 20, 40, 80, 160} steps** (or Java tick
equivalents) with a primary interval pre-declared (suggest Δ=20); report all intervals and
the full retention curve. Conditions at each Δ, matched scenarios/seeds:

| Condition | Description |
|---|---|
| History-retained UTD | A contribution enabled, B observes full substrate after Δ |
| Cleared | A contribution enabled but B observes cleared/zeroed substrate (or fresh cleared state, clearly labeled) |
| Shuffled | B observes substrate from mismatched history/scenario at same Δ |
| Irrelevant | B observes substrate orthogonal/independent of A's history |
| Ordinary observation | B sees combat/ordinary observations without substrate access |
| A-disabled / no-history | A contribution disabled; environment baseline/no past signal |
| Decoupled | Environment outcome ignores A history (causal pathway off) while B still observes substrate |

### 4.3 Procedure and metrics

- Train A/B (if learned) on train cohorts; freeze before held-out. Evaluate 10 seeds/condition
  on ≥200 held-out scenarios for each pre-registered Δ; same scenario set across intervals
  and controls.
- Metrics:
  - **Information identification:** classification/regression accuracy of past A state or
    event from B's observation at each Δ (vs chance and shuffled control).
  - **Retrieval accuracy:** correct recall/reconstruction or probe score; calibration if
    probabilities reported.
  - **Decision changes:** B action change rate relative to A-disabled/cleared/ordinary in
    matched states; total variation.
  - **Consequential outcomes:** B/collective task reward, success/kill rate, damage, invalid/
    blocked actions, catastrophic episodes.
  - **Retention-dependent performance curve:** reward and identification accuracy as a
    function of Δ; report all values and CIs, test for non-monotonicity/decay rather than
    assuming longer is better.
- Paired seed-level CIs/effect sizes; pre-register one primary contrast (e.g., retained vs
  cleared at primary Δ) with multiplicity control across intervals.

### 4.4 Practical thresholds and falsification

- **Support H_C only if at the pre-registered primary Δ:** retained UTD reward exceeds the
  best matched control (cleared/shuffled/ordinary/A-disabled/irrelevant) by ≥ **+1.5 reward
  points or ≥10% relative** with paired 95% CI lower >0, AND past-state identification
  accuracy ≥ **0.75** (or ≥0.25 above chance with 95% CI lower > chance) for retained vs
  shuffled/cleared, AND behavior/outcome advantage disappears under cleared/shuffled/
  decoupled controls. Report the full Δ curve; do not claim "longer retention is better"
  unless the curve supports it with CI separation. If benefit occurs only at some intervals,
  report it as interval-specific, not general.
- **Falsify / fail to support H_C if:** no pre-registered primary interval meets both
  identification and consequential thresholds; cleared/shuffled/irrelevant match retained;
  decoupled environment removes benefit; or only current external state explains decisions.

## 5. Experiment D — Multi-agent coordination

### 5.1 Objective and hypothesis

**H_D:** Shared UTD substrate information can produce coordinated behavior among multiple
independent agents without explicit communication, improving collective outcomes over
structured controls, and the coordination depends on the UTD-mediated information pathway
rather than coincidental simultaneous responses to shared external conditions.

**H_D0:** Agents behave independently/coincidentally given shared external conditions; shared
UTD does not improve coordinated collective outcomes beyond controls.

### 5.2 Design

- Extend the Java-authoritative headless harness to **N ≥ 3 independent agents** (define N
  and roles before implementation; suggested N=3–4) with separate policy parameters,
  observations, and no direct message passing/private-state sharing. Each agent can contribute
  to and/or observe the shared production UTD substrate; all interaction occurs through the
  authoritative Java substrate and shared task environment.
- Define a consequential collective task/objective requiring complementary or sequential
  decisions (e.g., agents cover/protect/trigger shared objectives where joint success depends
  on substrate-mediated information; avoid a task where every agent simply reacts identically
  to the same external cue). Pre-register collective reward = sum/mean of individual rewards
  plus any shared success bonus, and report individual returns, minimum/equity metrics, and
  collective return separately.
- Matched scenarios/seeds across conditions, 10 independent training seeds per condition,
  freeze before held-out, ≥200 held-out scenarios/condition.

### 5.3 Conditions and controls

| Condition | Shared UTD pathway | Purpose |
|---|---|---|
| Shared UTD | All agents observe/contribute via production substrate | Coordination candidate |
| No substrate / ordinary obs | Agents observe only ordinary observations/private state | Baseline without shared UTD |
| UTD disabled | Substrate contribution/publication disabled for all agents | Pathway-off control |
| Cleared | All agents receive cleared/zeroed substrate | Input-information removal |
| Shuffled | Agents receive mismatched/shuffled substrate | Content-specificity |
| Irrelevant | Agents receive irrelevant substrate (independent/constant) | Generic-feature/regularization control |
| Private/isolated substrate (optional) | Each agent observes only its own isolated substrate state, no shared channel | Shared-vs-private pathway control |
| Common-external-state baseline | Substrate disabled; identical exogenous conditions to shared UTD scenarios | Separates coincidental simultaneous responses to shared external conditions from UTD-mediated coordination |

All controls match initial states, seeded exogenous events, reward, budget, and agent
architecture; only the UTD pathway varies.

### 5.4 Metrics

- **Collective:** collective objective/return, joint task success rate, episode completion
  time, worst-agent return/minimum return (equity), invalid/blocked action rates.
- **Individual:** per-agent reward/behavior/action distributions, role specialization.
- **Coordination-specific (pre-registered):**
  - Joint outcome/complementarity beyond independent/exogenous baseline (e.g., joint success
    rate and collective reward vs Common-external-state baseline).
  - Behavioral contingency/role differentiation (e.g., conditional mutual information or
    transfer entropy between agents' actions conditioned on shared exogenous state/
    observations; action-sequence/lag contingency; permutation-test p-value vs time-shuffled
    controls). Require conditioning on common external state so shared reactions do not count
    as coordination.
  - Pathway-specificity: coordination metric and collective gain disappear under UTD
    disabled/cleared/shuffled/irrelevant and are higher under shared than private/isolated.
- Statistical protocol: paired seed-level primary contrast and 95% CIs/effect sizes;
  permutation tests for coordination metrics vs shuffled-agent/time controls; multiplicity
  control across secondary metrics.

### 5.5 Practical thresholds and falsification

- **Support H_D only if:** shared UTD collective reward exceeds the best matched control
  (No-substrate, UTD-disabled, cleared, shuffled, irrelevant, common-external-state) by
  ≥ **+2.0 reward points or ≥15% relative improvement** (pre-register primary scale; require
  practical threshold and 95% CI lower >0 vs primary control and supportive direction for
  secondary controls); joint task success improves by a pre-registered margin (e.g., ≥ +10
  percentage points with CI lower >0); a pre-registered coordination statistic (conditional
  mutual information/transfer entropy or role-complementarity score) is significantly above
  the common-external-state/time-shuffled permutation baseline (e.g., p < 0.01 after
  multiplicity control, CI separated); and the advantage vanishes when the UTD pathway is
  disabled/cleared/shuffled/irrelevant. No direct communication is permitted or present by
  construction/tests.
- **Falsify / fail to support H_D if:** collective outcome/coordination metric does not exceed
  common-external-state/no-substrate controls by threshold; any advantage persists with UTD
  disabled/cleared/shuffled/irrelevant or private-only substrate; coordination statistic is
  explained by shared exogenous state; or no pre-registered coordination metric passes.

## 6. Reporting and decision requirements for future Phase 3 experiments

- For each experiment report: protocol/config/seed hashes; train/dev/held-out split and
  hashes; per-seed raw results and summary statistics; CIs and effect sizes; all controls;
  failure modes/blocked/invalid counts; negative and null outcomes; deviations from protocol
  (with reasons, never silent).
- Claims must use explicit classifications and never conflate them: `IMPLEMENTED` (code
  exists), `TESTED` (unit/integration tests pass), `HEADLESS-VALIDATED` (headless experiment
  externally verified in Java/Python pipeline), `EMPIRICALLY SUPPORTED` (data support the
  hypothesis against stated controls/thresholds), `NOT ESTABLISHED` (insufficient/invalid/
  untested), `REQUIRES LIVE VALIDATION` (Minecraft behavior/transfer/consequential live
  benefit).
- **Overall Phase 3 success gate:** support for any claim requires the pre-registered primary
  contrast in the relevant experiment to meet its practical threshold with CI excluding 0
  and pass specificity controls. A positive Experiment A does not imply B/C/D; each claim is
  independent. Any live readiness recommendation requires subsequent live protocol,
  authorization, and testing; headless results alone never satisfy `REQUIRES LIVE VALIDATION`.

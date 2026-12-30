# Phase 4 Task Specifications (A–E)

All tasks run headlessly in Java through the real production substrate integration,
publication, observation adapter, and contribution seam. Canonical integration steps advance
5 ticks (`integrateAllSubstrateStates`). Coordinates are chunk coordinates `(x,z)`. One
contribution call uses 4 zombies through the production seam with test-scoped bounded config
(`perZombie=0.02`, `maxZombies=16`, `maxImpulse=0.32`, cooldown 0), i.e. `+0.08` impulse to the
target chunk; `D_INTERVENTION` uses 8 zombies (`+0.16`). Task families correspond to Phase 3
Tasks A–E. "Learned roles" are new Phase 4 policies; scripted roles are deterministic task
policies and are NOT claimed as learned agents.

## Task A — Spatial resource information

- **Hypothesis family:** UTD-conditioned agent uses substrate information about a remote
  resource to choose correctly where an ordinary observation gives no relevant cue.
- **Initial condition / role:** hidden bit `b∈{0,1}` from scenario seed. Source site `SITE_0=(-1,0)`
  if b=0, `SITE_1=(1,0)` if b=1. Scripted producer contributes at the source site for 5
  substeps. Receiver is an independent learned agent at `HUB=(0,0)`; candidates are HUB, SITE_0, SITE_1.
- **Observation:** ordinary 4-D (+ compact substrate 6-D in full conditions). Source W/E
  activation/memory diffuses to hub; ordinary cue is constant 0, so no hidden bit leaks.
- **Actions:** `NOOP`, `CHOOSE_0` (guess b=0 / W), `CHOOSE_1` (guess b=1 / E).
- **Contribution/retrieval:** producer contribution → production integration/publication →
  receiver observes hub substrate (W/E gradient) → action.
- **Objective/reward:** correct guess `+1`, wrong `-1`, NOOP `-0.2`, invalid `-1`. Success =
  correct non-NOOP guess. Episode = one decision.
- **Matched controls:** `A_BASELINE`, `C_ABLATION`, `D_INTERVENTION`, `C_CLEARED`,
  `C_SHUFFLED`, `C_IRRELEVANT`, `C_DELAYED`, `C_WRONG` (opposite site).

## Task B — Environmental hazard information

- **Hypothesis family:** local substrate signal informs whether current site is hazardous,
  enabling STAY/EVACUATE decisions from an independent observer.
- **Initial condition / role:** hidden bit `b` selects hazard chunk `HAZARD_0=(-3,0)` or
  `HAZARD_1=(3,0)`. Receiver independently occupies `receiverSite∈{0,1}` at `HAZARD_0` or
  `HAZARD_1`. Scripted producer contributes at the hidden hazard chunk for 5 substeps.
  Observation chunk is the receiver's local chunk; true action is `EVACUATE` iff
  `receiverSite == b` (local self activation elevated when hazard is at receiver).
- **Observation:** ordinary feature 2 is local receiver site (public); substrate SELF
  activation/memory reveals local hazard elevation via production adapter. No hidden bit label.
- **Actions:** `NOOP`, `STAY` (1), `EVACUATE` (2).
- **Contribution/retrieval:** hazard contribution → integration/publication → receiver local
  substrate self block → decision.
- **Objective/reward:** correct STAY/EVACUATE `+1`, wrong `-1`, NOOP `-0.2`, invalid `-1`.
  Success = correct STAY/EVACUATE. Episode = one decision.
- **Matched controls:** as common condition table (`C_ABLATION`, `C_CLEARED`, `C_SHUFFLED`
  uses independent opposite-hidden scenario, `C_IRRELEVANT`, `C_DELAYED`, `C_WRONG` opposite
  hazard site, `D_INTERVENTION`, `A_BASELINE`).

## Task C — Temporal persistence and decay across delays

- **Hypothesis family:** earlier Agent A information persists in the shared authoritative
  substrate after A is inactive, is retrievable by independent Agent B after delay Δ, and
  changes consequential decisions in a retention-dependent manner.
- **Initial condition / role:** hidden bit `b∈{0,1}` selects source `SITE_0` W / `SITE_1` E.
  Scripted producer executes 80 production-seam contribution substeps (5 ticks each), then
  becomes inactive. Independent learned receiver at `HUB=(0,0)` makes sequential decisions at
  retention intervals `Δ∈{0,5,10,20,40,80,160}` integration steps after producer stop; time
  advances only via real Java `integrateAllSubstrateStates` (no further contributions).
- **Observation:** ordinary feature 2 = `Δ/160`; substrate W/E/self activation+memory at hub.
  At each checkpoint one observation and action; 7 decisions per episode.
- **Actions:** `NOOP`, `CHOOSE_0` (guess b=0/W), `CHOOSE_1` (guess b=1/E) at every Δ.
- **Contribution/retrieval:** 80 pre-contributions → delayed checkpoints through production
  integration/publication → repeated receiver retrieval; no direct message.
- **Objective/reward:** per-Δ correct `+1`, wrong `-1`, NOOP `-0.2`, invalid `-1`. Primary
  episode reward = mean across checkpoints; per-Δ reward/success and retrieval accuracy are
  reported; no assumption that longer retention is better.
- **Matched controls:** `C_ABLATION`, `C_CLEARED`, `C_SHUFFLED` (independent opposite-hidden
  Java history with matching Δ curve), `C_IRRELEVANT`, `C_DELAYED` (all contributions occur
  after decisions), `C_WRONG` (opposite site), `D_INTERVENTION`, `A_BASELINE`.
- **Offsets:** retention_delta override exists for single-Δ diagnostics; primary evaluation
  uses the 7-checkpoint curve.

## Task D — Multi-agent repeated interaction (≥3 independent agents)

- **Hypothesis family:** information produced by Agent A0 is relayed by independent Agent A1
  through the authoritative substrate, observed by independent Agent A2, and consequentially
  used for a joint decision without direct messaging or shared private memory.
- **Agents (3):**
  - **A0 (scripted producer):** contributes at source `SITE_0=(-1,0)` if b=0 or
    `SITE_1=(1,0)` if b=1 for 5 substeps, then 2 settle substeps; deterministic task policy
    (not a learned policy; documented honestly).
  - **A1 (learned relay):** observes hub `(0,0)` source substrate, chooses `RELAY_0`/`RELAY_1`.
    Its action causes 4 production-seam contribution substeps at
    `RELAY_SITE_0=(10,0)` (action 1) or `RELAY_SITE_1=(12,0)` (action 2), then 2 settle
    substeps. Separate learned parameters/checkpoint (`A1` model).
  - **A2 (learned decider):** independently observes decider chunk `RELAY_DECIDER=(11,0)`
    whose W/E blocks are the two relay sites; chooses `CHOOSE_0`/`CHOOSE_1`. Separate learned
    parameters/checkpoint (`A2` model).
- **Observation:** phase 0 (A1) at hub `(0,0)`; phase 1 (A2) at `RELAY_DECIDER=(11,0)`;
  ordinary phase_norm distinguishes 0/1. Neither agent sees b, A0 action, or the other's
  private parameters/actions.
- **Actions:** phase 0 `NOOP`, `RELAY_0`, `RELAY_1`; phase 1 `NOOP`, `CHOOSE_0`, `CHOOSE_1`.
- **Repeated interaction/contribution:** A0→substrate→A1 decision→A1 relay contribution→
  production integration/publication→A2 observation/decision; two sequential learned decisions
  with distinct observations and distinct parameters.
- **Objective/reward:** A1 reward `+1/-1/-0.2` for correct/wrong/NOOP relay; A2 reward
  `+1/-1/-0.2` for correct/wrong/NOOP choice; joint success = both correct; collective reward =
  `A1_reward + A2_reward + 0.5` if joint success. Report individual and collective outcomes
  separately; collective claims are never inferred from one agent's reward alone.
- **Matched controls:** common table; `C_WRONG` contributes relay at opposite relay site;
  `C_DELAYED` delays A0/A1 contributions until after decisions; `C_CLEARED/SHUFFLED/
  IRRELEVANT` degrade A2 observation; `C_ABLATION` disables seam; `D_INTERVENTION` doubles
  contribution count; `A_BASELINE` ordinary-only.

## Task E — Spatial separation

- **Hypothesis family:** substrate information accessibility depends on spatial separation
  between producer event and independent receiver; receiver must decide whether to investigate
  or return based on non-local substrate state.
- **Initial condition / role:** hidden bit `b` denotes event present (`b=1`) at `HUB=(0,0)`;
  if present scripted producer contributes at HUB for 5 substeps; if absent no contribution.
  Independent learned receiver at `(d,0)` with `d∈{0,1,2,3}` scenario-drawn (or override).
- **Observation:** ordinary feature 2 = distance/3; substrate sampled at receiver chunk; at
  d=0 SELF sees hub; d=1 W neighbor sees hub; d≥2 only production diffusion/accessibility
  determines visibility. No direct event label.
- **Actions:** `NOOP`, `INVESTIGATE` (guess present), `RETURN` (guess absent).
- **Contribution/retrieval:** event contribution → production integration/publication →
  receiver spatial observation → action. Event-absent scenarios are matched negative controls.
- **Objective/reward:** `INVESTIGATE` correct iff present; `RETURN` correct iff absent;
  correct `+1`, wrong `-1`, NOOP `-0.2`, invalid `-1`. Report reward/success and retrieval by
  distance 0–3.
- **Matched controls:** common table; `C_WRONG` contributes at `(2,0)`; `C_DELAYED` delays
  contribution until after decision; `C_CLEARED/SHUFFLED/IRRELEVANT` remove/mismatch/constant
  info; `C_ABLATION` disabled seam; `D_INTERVENTION` 2× contribution; `A_BASELINE` no substrate.

## Common protocol controls and initial conditions

- Initial substrate is fresh per episode (no carry-over across episodes/environments).
- Scenario seeds are matched across conditions for evaluation; train/dev/held-out scenario
  seed bases are disjoint (`700000`-family train/calibration, `800000` dev, `900000` held-out).
- Reward, population/capability budget, action space, dimensions, duration, scenario
  distribution, and difficulty are matched across compared conditions; only the manipulated
  information/contribution/observation mechanism differs.
- Ablation/intervention integrity is asserted in `Phase4CausalPathwayTest` (disabled seam
  yields zero impulse; cleared observation zeroed while impulse remains; irrelevant constant;
  delayed zero before decision and positive after; wrong site reverses spatial profile;
  intervention impulse > 1.5× shared).
- Negative controls: absent event (Task E), disabled pathway (`C_ABLATION`), cleared,
  shuffled independent history, constant irrelevant, delayed, wrong site, baseline.

**Implemented / Tested:** all tasks and controls. **Headless-validated:** causal pathway and
control integrity tested headlessly. **Requires live Minecraft validation:** real mob/world
instantiation of tasks and any live gameplay claim.

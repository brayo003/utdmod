# Task D Control Redesign

## 1. Defect and required correction

Original Phase 4 Task D `C_WRONG` changed **both** the A0 producer source site
(`SITE_0(-1,0) <-> SITE_1(1,0)`) and the A1 relay contribution site
(`RELAY_SITE_0(10,0) <-> RELAY_SITE_1(12,0)`). The corrective environment separates these
manipulations into independent controls while preserving all original B_SHARED mechanics and
the frozen Phase 4 observation/action contracts.

## 2. Implemented conditions

Implemented in `com.utdmod.marl.phase4corrective.CorrectiveTaskEnvironment`:

| Condition | A0 source | A1 relay contribution | Receiver observation |
|---|---|---|---|
| `B_SHARED` | correct source `SITE_hidden` | correct action-selected relay site | normal production compact substrate |
| `D_SOURCE_WRONG` | opposite source site | unchanged correct relay rule | normal |
| `D_RELAY_WRONG` | correct source | opposite relay site | normal |
| `D_BOTH_WRONG` | opposite source site | opposite relay site | normal |
| `C_ABLATION` | contribution service `enabled=false` | `enabled=false` | actual published substrate (zero) |
| `C_RELAY_CLEARED` | correct source; A1 observation intact | correct relay contribution executes normally | A2 substrate observation slice zeroed |
| `C_RELAY_DELAYED` | correct source; normal timing | matching 4 calls × 4 counts at correct action-selected relay site executed after the A2 decision | no timely relay signal at A2 decision |
| `C_RELAY_IRRELEVANT` | correct source | symmetric split `{RELAY_SITE_0: 2, RELAY_SITE_1: 2}` per call (total 4 counts = same impulse magnitude) independent of hidden bit/action | symmetric, non-informative W/E signal |

The original Phase 4 classes, conditions, checkpoints and reports are untouched.

## 3. Primary isolation: B_SHARED vs D_RELAY_WRONG

Both conditions use the same scenario seed, hidden bit, A0 source site, A0 contribution count
(4 per call, 5 calls → total impulse 0.40), A0 timing (5 substeps + 2 integration steps
before A1), A1 pre-relay observation at `HUB`, A1 frozen policy parameters, A1 action space
`{NOOP, RELAY_0, RELAY_1}`, A1 decision timing, relay contribution count (4 per call, 4 calls
→ total impulse 0.32), integration steps, candidate chunks, initial substrate state, reward
structure, collective rule and seeds.

Only the actual relay contribution chunk differs: `D_RELAY_WRONG` maps action `RELAY_0`
(`RELAY_SITE_0(10,0)`) to `RELAY_SITE_1(12,0)` and vice versa. The receiver at
`RELAY_DECIDER(11,0)` observes the published production compact substrate containing SELF,
W and E blocks; therefore the correct and wrong relay locations produce mirror-swapped W/E
signals through the real production integration/publication/observation path.

## 4. Telemetry and independence verification

Each corrective episode records, in `info`:

- A0 planned/actual source target chunks, source contribution calls/total impulse and each
  contribution report (requested targets/counts, impulses by chunk, tick, enabled flag,
  published epoch before, pre-contribution published states and post-integration published
  states).
- A1 pre-relay observation (`a1_observation`), effective action, actual relay targets,
  relay calls/impulse, per-contribution timing and epochs.
- A2 observation (`a2_observation`), raw receiver substrate
  (`a2_receiver_published_substrate`, captured before any post-decision delayed contribution),
  A2 action, rewards, joint success and collective reward.
- Published epoch/tick identifiers and verbose candidate probes when requested.

Verification evidence on the 64-scenario development cohort (base 1,800,000) and 64-scenario
validation cohort (base 1,900,000):
`simulation_lab/marl_phase4_corrective/geometry/geometry_verification_{dev,validation}.json`.
All 64/64 checks passed per cohort for: expected source site, locked relay site for
`D_SOURCE_WRONG`, mirrored relay target for `D_RELAY_WRONG`, both flipped for
`D_BOTH_WRONG`, identical A1 observation and identical relay magnitude/call count for
`B_SHARED` vs `D_RELAY_WRONG`, different A2 observation under wrong relay location, ablation
zero substrate, relay-cleared zero observed slice with positive raw receiver signal, delayed
no timely relay impulse, and symmetric W/E signal for irrelevant relay. Java unit tests in
`CorrectiveCausalPathwayTest` additionally verify these properties, invalid action handling
and deterministic replay.

## 5. Policy handling

Observation and action contracts are unchanged (`utd-phase4-agent-obs-v1`,
`utd-phase4-action-v1`), B_SHARED Task D mechanics are identical to Phase 4, and no
contract reinterpretation is required. Therefore the corrective Task D evaluation reuses
the **frozen Phase 4 Task D B_SHARED A1/A2 checkpoints** (seeds 4101–4110, verified against
the original frozen model manifest hashes) without retraining or fine-tuning. All new
conditions are evaluation-only controls under those frozen policies. No held-out scenario is
used for policy or control selection.

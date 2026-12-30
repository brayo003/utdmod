# Phase 6B Task Outcome Report

## 1. Minecraft Objective Definition

This report defines the actual in-game objective that Task D's receiver action must affect. The objective is a **block collection task** at the relay chunk location.

### 1.1 Task Components

| Component | Description |
|---|---|
| **Producer role** | A0 entity that contributes bounded substrate impulse through `TaskDSubstrateContributionService.contributeCounts()` at a designated relay location |
| **Receiver role** | A2 entity that observes the 10-D Task D substrate and selects an action via frozen MLP policy |
| **Relay location** | SITE_0 (x=-1,z=0) or SITE_1 (x=1,z=0), determined by A1 action and experimental condition |
| **Defined objective** | Receiver's selected action must result in a block being mined/collected at the relay chunk |
| **Correct/incorrect conditions** | `B_SHARED` (correct source and relay), `D_RELAY_WRONG` (wrong relay location), `D_SOURCE_WRONG` (wrong source), etc. |
| **Measurable completion state** | Block was mined/collected from the relay chunk and removed from the world |
| **Measurable failure state** | No block at relay chunk, player not proximate, action resulted in no block change |

### 1.2 Task Workflow

```
1. Producer entity spawns; experiment harness triggers contribution
2. 5 substeps × 4 counts = 20 contribution calls; total impulse 0.40
3. Substrate published to epoch snapshot after integration
4. Receiver entity spawns; observation sampled from published substrate
5. 10-D observation constructed: [1.0, phaseNorm, publicCueA, publicNoise, self_act, self_mem, west_act, west_mem, east_act, east_mem]
6. Receiver policy infers action: NOOP/CHOOSE_0/CHOOSE_1 via greedy MLP
7. Action dispatched to receiver entity behavior
8. Block interaction at relay chunk: if block exists and player proximate → mined/collected
9. Episode ends; collective outcome computed from A1/A2 rewards + joint success bonus
```

### 1.3 Measurable Completion States

| State | Description |
|---|---|
| **COMPLETED** | Block was mined/collected from the relay chunk and removed from the world |
| **FAILED_NO_BLOCK** | No block existed at the relay chunk, or player was not proximate |
| **FAILED_INVALID_ACTION** | Receiver's action was NOOP (effective action = 0) |
| **FAILED_TIMEOUT** | Action execution exceeded time limit (not implemented in this phase) |

### 1.4 Failure States

| Failure Type | Cause | Recording |
|---|---|---|
| **Unavailable observation** | `TaskDObservationUnavailableException` → trial excluded | Recorded in telemetry, trial marked excluded |
| **Invalid action** | Receiver's effective action = 0 (NOOP) | A2 reward = -1.0; recorded in outcome |
| **No block at relay** | No block existed at the relay chunk position | Block mined = "none"; outcome = FAILED_NO_BLOCK |
| **Player not proximate** | Chunk not loaded by player proximity | Recorded in harness log; outcome = FAILED_NO_BLOCK |

## 2. Reward Structure

### 2.1 Per-Action Rewards

| Role | Action | Valid | Block Mined | Reward |
|---|---|---|---|---|
| A1 (relay) | NOOP (0) | no | N/A | -0.2 |
| A1 (relay) | RELAY_0 / CHOOSE_0 (1) | yes | yes → +1.0; no → -1.0 | +1.0 / -1.0 |
| A2 (decider) | NOOP (0) | no | N/A | -0.2 |
| A2 (decider) | CHOOSE_0 / CHOOSE_1 (1/2) | yes | block mined → +1.0; no → -1.0 | +1.0 / -1.0 |

### 2.2 Invalid Action

- If requested action outside [0,2]:
  - effective action = 0 (NOOP)
  - reward = -1.0
  - action valid = false

### 2.3 Collective Reward

```
collective = A1reward + A2reward + (a1Success && a2Success ? 0.5 : 0.0)
```

- The 0.5 bonus is awarded **only if both** A1 and A2 perform successfully
- A1 success: `guess == hiddenBit` where `guess = effectiveAction - 1` (for A1 actions CHOOSE_0/CHOOSE_1)
- A2 success: block was actually mined/collected at the relay chunk

### 2.4 Example Outcome Scenarios

| Scenario | A1 Action | A2 Action | Block Mined | A1 Success | A2 Success | Collective |
|---|---|---|---|---|---|---|
| **Success** | RELAY_0 | CHOOSE_0 | yes | yes (guess==hiddenBit) | yes (block mined) | -0.2 + 1.0 + 0.5 = 1.3 |
| **A1 only** | RELAY_0 | NOOP | no | yes | no | -0.2 + (-0.2) + 0 = -0.4 |
| **A2 only** | NOOP | CHOOSE_0 | no | N/A (A1 no contribution) | no | -0.2 + (-0.2) + 0 = -0.4 |
| **Failure** | NOOP | CHOOSE_0 | no | N/A | no | -0.2 + (-1.0) + 0 = -1.2 |

## 3. Condition-Specific Analysis

### 2.1 B_SHARED (Correct Source and Correct Relay)

- **Producer source**: correct (hiddenBit-selected site: SITE_0 if hiddenBit=0, SITE_1 if hiddenBit=1)
- **Relay contribution**: at action-selected site (e.g., RELAY_SITE_0 if A1 action=1)
- **A2 observation**: at RELAY_DECIDER chunk (phase 1)
- **Expected**: Both A1 and A2 can succeed if the policy's greedy action correlates with the correct relay site
- **Block at relay**: depends on whether the substrate impulse at the correct relay location results in a mineable block

### 2.2 D_RELAY_WRONG (Wrong Relay Location)

- **Producer source**: correct (same as B_SHARED)
- **Relay contribution**: at **opposite** of action-selected site (e.g., RELAY_SITE_1 if A1 action=1)
- **A2 observation**: at RELAY_DECIDER chunk (same as B_SHARED)
- **Expected**: A1 contributes at wrong site; A2 observes substrate at RELAY_DECIDER with different west/east values; block at relay chunk unlikely (wrong site)
- **Contrast**: `B_SHARED - D_RELAY_WRONG` in collective reward isolates the relay-placement variable

### 2.3 D_SOURCE_WRONG (Wrong Source)

- **Producer source**: opposite of correct (SITE_1 if hiddenBit=0)
- **Relay contribution**: at action-selected site
- **A2 observation**: at RELAY_DECIDER chunk
- **Expected**: Source location differs; block at relay chunk depends on correct source contribution

### 2.4 C_ABLATION (Contribution Disabled)

- **Producer source**: N/A (contribution disabled via `TaskDConfig.enabled = false`)
- **Relay contribution**: N/A (no impulse injected)
- **A2 observation**: full 10-D width; substrate slice zeroed by controlled override
- **Expected**: No block can be mined since no substrate impulse was injected; outcome = FAILED_NO_BLOCK

### 2.4 C_RELAY_CLEARED (A2 Substrate Zeroed)

- **Producer source**: correct
- **Relay contribution**: at action-selected site (normal)
- **A2 observation**: substrate slice explicitly zeroed via `withControlledSubstrateOverride("C_RELAY_CLEARED")`
- **Expected**: Block may be mined at relay chunk (physical contribution occurred), but A2's observation has zeroed substrate; outcome depends on physical block presence, not observation

## 3. Entity Action Mapping

### 3.1 Action Index to Behavior

| Action Index | Action Name | Effect |
|---|---|---|
| 0 | NOOP | Entity retains current behavior; no extra action |
| 1 | CHOOSE_0 / RELAY_0 | Move toward SITE_0 chunk region (x=-1,z=0); in full experiment: trigger block interaction at relay chunk |
| 2 | CHOOSE_1 / RELAY_1 | Move toward SITE_1 chunk region (x=1,z=0); in full experiment: trigger block interaction at relay chunk |

### 3.2 Block Interaction Logic

When the receiver entity executes action index 1 or 2:

```
1. Determine relay chunk: SITE_0 (action=1) or SITE_1 (action=2)
2. Check player proximity to relay chunk
3. If player proximate:
   a. Get block at relay chunk position
   b. If block exists:
      i. Remove block from world
      ii. Record block ID and position
      iii. Outcome: BLOCK_MINED
   c. If no block exists:
      i. Outcome: NO_BLOCK_EXISTS
4. If player not proximate:
   i. Outcome: CHUNK_NOT_LOADED (recorded as FAILED_NO_BLOCK)
```

### 3.3 Success/Failure Determination

| Condition | Outcome |
|---|---|
| Block mined/collected | COMPLETED |
| No block at relay chunk | FAILED_NO_BLOCK |
| Receiver's action was NOOP | FAILED_INVALID_ACTION (reward -1.0) |
| Player not proximate to chunk | FAILED_NO_BLOCK (chunk not loaded) |

## 4. Causal Integrity

The task design ensures that the only systematic variable difference between conditions is the specified experimental factor:

| Matched Across B_SHARED and D_RELAY_WRONG | Value |
|---|---|
| Seed | identical long seed |
| hiddenBit | same (determined by seed RNG) |
| Receiver entity entityId | same (or determined by same RNG consumption) |
| Policy checkpoint | same `marl_taskd_policy_seed` |
| Contribution counts | 5 substeps × 4 counts = 20 calls total |
| Tick spacing | `TICK_STEP = 5` between integration steps |
| Observation features | same `public_cue_a`, `public_noise` |
| Action spaces | identical for both A1 and A2 |
| Relay chunk position | differs: action-selected vs opposite |

Any measured outcome difference can be attributed to the relay-placement variable, subject to hidden-bit correlation with the source site (which is matched across conditions).

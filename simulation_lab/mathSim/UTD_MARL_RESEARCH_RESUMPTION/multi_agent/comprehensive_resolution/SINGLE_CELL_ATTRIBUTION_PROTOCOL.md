# Protocol A — Single-Cell Physical and Economic Attribution

**Status:** `DESIGN PROPOSAL` frozen for Stage 3. **Not executed.** No Stage 3 trajectory,
policy training, or environment modification has been performed.

**Question:** Can one agent leave a concentrated trace that another agent can physically reach
and economically exploit under production movement, collision, and reward rules?

**Scope:** a mechanistic single-cell attribution experiment. It is deliberately separated from
Protocol B (four-generation substrate inheritance). A positive Protocol A result establishes
single-cell physical accessibility and receiver-attributable economic return only; it does not
establish multi-generation inheritance, autonomous discovery, learned receiver exploitation,
learned sender behaviour, positive joint welfare, or advantage over conventional stigmergy.

**Evidence labels:** `VERIFIED FROM SOURCE` for production mechanics; `DESIGN PROPOSAL` for
frozen configurations/arms/estimands; `INDEPENDENT REPRODUCTION` for Stage 2 reference numbers
used to motivate the protocol; `NOT TESTED` for every Stage 3 outcome.

---

## 1. Production environment and frozen constants (`VERIFIED FROM SOURCE`)

- Production environment: `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_env.py`,
  `make_ma_env("A", seed=0, max_steps=...)`; frozen accelerated substrate backend
  (`stagec_backend.activate("accelerated")`), single-threaded.
- Grid `32×32`, 2 agents, blank substrate IC-0 (`A=M=D=B=0`, `S=0.5`), `initial_resource=100.0`.
- Actions include `HARVEST`, `REST`, `MOVE_N/S/E/W`; `HARVEST` is always available to the
  receiver (including at zero yield), and deposits the production substrate impulse.
- Movement uses production collision resolution: a destination proposed by more than one agent
  is entered by none; REST proposes the agent's own cell.
- Production reward, unchanged: `+0.01` survival; `+1.0·yield` harvest with
  `yield=min(0.1, resource)`; `-0.5·max(0, ΔD)` degradation; `+0.3·M` recovery when
  `A < 0.01 ∧ M > 0.1`.
- No reward coefficient, substrate equation, production source file, or protected artifact is
  changed by Protocol A.

---

## 2. Roles, sender schedule, and receiver schedule

### 2.1 Sender (agent 0)

Registered `DwellThenLeave` sender schedule:

1. Start at the target cell.
2. `HARVEST` for exactly `D` steps at the target (deposits substrate; yield depends on resource).
3. Move axis-first to the registered `park` cell (Manhattan distance 12 from target); movement
   deposits nothing.
4. `REST` at `park` for the remainder of the episode (no further deposition).

### 2.2 Receiver (agent 1)

- Starts at the registered receiver `start` cell.
- For the first `receiver_release_step` steps after the sender's first move-away step, the
  receiver is forced `REST` at `start`. This release schedule is **matched in every arm and
  every control**, including harvest-in-place and self-building, so action opportunities are
  identical.
- After release, the receiver follows the arm-specific registered scripted policy. The primary
  `VACATED_TRACE` receiver uses the deterministic Manhattan shortest path (axis-first, x then y)
  from `start` to `target`, then `REST` for the remainder. Movement is resolved by the
  production collision rule, not teleported.
- The receiver always has `HARVEST` available. It is never blocked from choosing `HARVEST`.

### 2.3 Timeline event definitions (record every step)

Record separately for sender and receiver:

| Event | Operational definition |
|---|---|
| `last_sender_harvest` | Last step on which sender action is `HARVEST` |
| `sender_first_move_away` | First step after dwell on which sender action is a movement action leaving target |
| `confirmed_sender_departure` | First step after which sender position is no longer target and remains off target |
| `receiver_first_movement` | First step after release on which receiver action is a movement action |
| `receiver_arrival` | First step on which receiver position equals target |
| `first_recovery_eligible_step` | First step after departure on which target satisfies `A<0.01 ∧ M>0.1` |
| `first_recovery_reward` | First step on which receiver receives positive recovery reward |
| `last_recovery_eligible_step` | Last step within the receiver horizon on which target satisfies the gate |
| `receiver_harvest_opportunity` | Count and summed potential yield of receiver steps at target with `resource>0` and `HARVEST` available |
| `receiver_movement_cost` | Number of receiver movement steps and foregone reward opportunity relative to staying |
| `receiver_waiting_cost` | Number of receiver `REST` steps before first recovery reward and their reward relative to harvest |

Also save the full per-step target time series of `A, M, D, B, S`, receiver position, action,
reward components, collision flags, and resource at target.

---

## 3. Frozen eight configurations

Configurations vary target, start distance, deposition duration, horizon, arrival timing
(release step after departure), trace age at release, and resource condition. They are frozen
in `manifests/protocol_A_single_cell_attribution.json`. Any change requires a versioned
amendment before execution.

- `start_distance` is Manhattan distance from receiver start to target; 3 is primary distance
  (five configs), 6 is secondary distance (three configs).
- `release_step` is steps after the sender's first move-away step during which the receiver is
  forced REST. `trace_age_at_release` equals `release_step`.
- `resource_condition = standard` means all cells start at 100.0. `target_zero` means the target
  cell starts at 0.0 and all other cells at 100.0; applied identically in every arm.
- `park` is always Manhattan distance 12 from target and inside the grid.

| ID | Target | Start | Dist | D | Horizon | Release step | Arrival timing / trace age | Resource | Park |
|---|---|---:|---:|---:|---:|---:|---|---|---|
| A1 | (16,16) | (19,16) | 3 | 400 | 800 | 0 | early / age 0 | standard | (16,4) |
| A2 | (12,13) | (15,13) | 3 | 400 | 800 | 85 | near eligibility / age 85 | standard | (24,13) |
| A3 | (20,14) | (20,17) | 3 | 400 | 600 | 0 | early / age 0, short horizon | standard | (8,14) |
| A4 | (13,20) | (16,20) | 3 | 400 | 800 | 200 | late / aged 200 | standard | (13,8) |
| A5 | (19,19) | (19,16) | 3 | 400 | 800 | 0 | early / age 0, site-constrained | target_zero | (19,31) |
| A6 | (16,20) | (22,20) | 6 | 400 | 800 | 0 | early / age 0, distance 6 | standard | (4,20) |
| A7 | (12,20) | (12,14) | 6 | 300 | 800 | 0 | early / age 0, shorter dwell | standard | (24,20) |
| A8 | (20,19) | (20,13) | 6 | 500 | 800 | 300 | late / aged 300, longer dwell | standard | (8,19) |

Reference `t_ready` from Stage 2 independent reproduction (sender-only, `D=400`: 85 steps after
departure; `D=300`: 85; `D=500`: 84) is used only to label arrival timing; it is not an
acceptance target and may differ slightly under real movement/collision. Every config's actual
events are recorded.

---

## 4. Arms and matched controls

All arms in a configuration share: target, start, park, sender schedule (or suppression),
receiver release schedule, horizon, resource condition, movement/collision rules, reward, and
accounting window. Arms differ only in the named factor.

| Arm | Sender substrate | Receiver policy | Purpose |
|---|---|---|---|
| `HARVEST_IN_PLACE` | Suppressed (`_suppress=(0,)`) | Receiver placed at target at release; `HARVEST` every step | Harvest-only baseline (i) |
| `VACATED_TRACE` | Deposited `D` steps, sender leaves | Scripted route `start→target`, then `REST` | Primary physical/economic trace arm |
| `SENDER_SUPPRESSED` | Same sender movement/resource history, substrate suppressed via `_suppress=(0,)` | Same scripted route and `REST` as `VACATED_TRACE` | Matched sender-suppressed control (iii) |
| `SELF_BUILD` | Suppressed | Scripted route `start→target`; `HARVEST` `D` steps at target; then `REST` | Receiver self-conditioning control (ii) |
| `SCRAMBLED_TRACE` | Deposited `D` steps, sender leaves | Same as `VACATED_TRACE`, but receiver observation `M` channel spatially permuted by a fixed registered permutation | Interface-level spatial-correspondence control; substrate-relocated trace is a declared diagnostic variant |
| `LOCAL_M_GRADIENT_READER` | Deposited `D` steps, sender leaves | Deployable local reader using only the five-cell observation block: if max observed M < 1e-3, `HARVEST`; else ascend observed M gradient, latch at local max, then `REST` | Tests deployable observability/physical access without target knowledge |
| `PRIVILEGED_TARGET_ORACLE` | Deposited `D` steps, sender leaves | Knows target and raw `A,M` timing; navigates to target and `REST`s; never `HARVEST`s | Diagnostic upper bound only; explicitly privileged, not deployable |
| `NO_RECOVERY_CONTROL` | Deposited `D` steps, sender leaves | Same as `VACATED_TRACE` | Analysis-level control: zero the recovery component in return accounting; no production reward change |

Notes:

- `_suppress=(0,)` is the existing production sender-impulse suppression mechanism used by the
  advisory RG-2 design. It withholds sender substrate impulses while leaving sender movement,
  collision occupancy, and resource depletion identical. It is implemented in an isolated
  harness; production source is not edited.
- `SCRAMBLED_TRACE` observation permutation preserves the observed M multiset and per-step
  statistics but destroys spatial correspondence. A substrate-relocated trace (deposit at a
  non-target cell while preserving magnitude/timing) may be run only as a separately labelled
  diagnostic, not silently substituted.
- `PRIVILEGED_TARGET_ORACLE` is an upper bound, not a deployable-policy result. It must never be
  used to claim autonomous discovery.
- `NO_RECOVERY_CONTROL` is an accounting counterfactual; it does not change the production
  reward implementation.

---

## 5. Primary estimand and Gate A success definition

For configuration `c` and receiver window `[1, H_c]` (after release, matched in all arms), let

```
R_rec^arm(c) = sum_t total_reward_receiver(arm, c, t)
```

with components `survival`, `harvest`, `recovery`, `degradation` recorded separately. The
receiver-attributable return contrast is the vector of paired differences against the matched
controls:

```
Δ_harvest(c)   = R_rec^VACATED_TRACE(c) - R_rec^HARVEST_IN_PLACE(c)
Δ_selfbuild(c) = R_rec^VACATED_TRACE(c) - R_rec^SELF_BUILD(c)
Δ_suppressed(c)= R_rec^VACATED_TRACE(c) - R_rec^SENDER_SUPPRESSED(c)
```

Practical margin: `M_c = 0.10 · R_rec^HARVEST_IN_PLACE(c)` (10% of the matched harvest-only
baseline). For harvest-in-place this is equivalent to requiring at least `1.10×` the baseline;
for the other controls the same absolute margin `M_c` is required.

**Gate A pass:** in at least 7 of the 8 frozen configurations, the `VACATED_TRACE` arm must
satisfy **all three**:

```
Δ_harvest(c)    >= M_c
Δ_selfbuild(c)  >= M_c
Δ_suppressed(c) >= M_c
```

A failed or invalid run does not silently count as a success. Invalid-run rules are frozen in
`GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md` (for example sender fails to vacate by deadline,
receiver cannot reach target in the primary arm, or target is not recovery-eligible in the
primary arm). Invalid configurations are reported as failures, never dropped silently.

Secondary outcomes reported separately: sender return and sender opportunity cost; joint
welfare; recovery/harvest decomposition; timeline events; `NO_RECOVERY_CONTROL` return;
`LOCAL_M_GRADIENT_READER` return; `PRIVILEGED_TARGET_ORACLE` upper bound; `SCRAMBLED_TRACE`
return; scalar-pheromone comparison.

---

## 6. Preserved scientific distinctions

Protocol A reports separate conclusions for:

1. **Physical substrate persistence** — does M remain at target over the horizon?
2. **Physical trace accessibility** — can the receiver reach target under real movement/collision?
3. **Receiver-attributable benefit** — `Δ_harvest`, `Δ_selfbuild`, `Δ_suppressed`.
4. **Receiver benefit relative to independent self-conditioning** — `Δ_selfbuild`.
5. **Sender cost and sender return** — sender return in `VACATED_TRACE` versus sender best
   alternative (harvest-only / stay); reported separately, never netted into receiver claim.
6. **Positive joint welfare** — sender + receiver total versus matched independent baselines.
7. **Autonomous discovery** — measured only from deployable observation arms; a policy placed
   beside a trace is not autonomous discovery.
8. **Learned receiver exploitation** — Gate C, not Protocol A.
9. **Learned sender behaviour** — exploratory Stage 6, not Protocol A.
10. **Advantage over conventional stigmergy** — matched scalar baseline, not Protocol A alone.

No biological or cognitive interpretation is assigned to `A, M, D, B, S` or to any scalar field.

---

## 7. RG-2 reconciliation (advisory, non-binding)

The existing `multi_agent/stage4_sender_attribution_design/STAGE4_PREREGISTRATION.json` (RG-2) is
**advisory, non-binding, and unexecuted**. It is retained unchanged and is not silently replaced.
Protocol A is the hybrid Stage 3 protocol; it differs from RG-2 as follows:

| Aspect | Advisory RG-2 | Protocol A (hybrid Stage 3) |
|---|---|---|
| Receiver start distance | 7 (fixed) | 3 primary (5 configs), 6 secondary (3 configs) |
| Configurations | 8 Oracle V2 target/start/park triples | 8 frozen configs varying target, distance, D, horizon, release/trace age, resource |
| Primary estimand | `Δ_sender = R_rec(A) − R_replay(B)` fixed replay | Receiver-attributable return vs three matched controls (`HARVEST_IN_PLACE`, `SELF_BUILD`, `SENDER_SUPPRESSED`) |
| Practical margin | Proposed absolute 2.0 (or 5.0 alternative) | ≥10% of matched harvest-only baseline `M_c = 0.10·R_harvest` |
| Gate structure | Advisory Gates A/B within Stage 4 | Hybrid Gate A (7/8 configs, all three controls), then Gate B/C |
| Arms | A–E (trace, replay-suppressed, R0 floor, obs scramble, privileged oracle) | 8 arms listed in §4, including self-building, local M reader, no-recovery control |
| Turnover / scalar baseline | Not part of RG-2 | Protocol B and scalar baseline are separate required comparisons |

Where RG-2 and Protocol A overlap (single-cell vacated trace, suppressed-sender counterfactual,
privileged oracle, observation scramble), Protocol A uses the same production mechanics but a
different frozen design. RG-2 remains citable as an advisory predecessor; it is not represented
as having been executed or as having passed any gate.

---

## 8. Implementation and execution constraints

- All new harnesses/wrappers live under `comprehensive_resolution/scripts/` and must be
  separately tested against the production environment before any Stage 3 execution.
- Observation wrappers are isolated modules; no privileged coordinates, sender position, or
  global field map may enter deployable observations (`scripts/observation_wrappers.py`).
- The production environment, substrate, reward, and protected Stage2b-D artifacts are never
  modified.
- Stage 3 execution is not authorized by this document alone; see
  `EXPERIMENTAL_READINESS_AUDIT.md`.

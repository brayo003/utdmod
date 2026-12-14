# Phase 12C — Stage 1 Natural Co-location and Inter-Agent Economic Feasibility Report

**Phase 12C, Stage 1 (targeted read-only feasibility audit).**
**Verdict: `SEQUENTIALLY AND ADJACENTLY FEASIBLE; SIMULTANEOUS SAME-CELL CO-LOCATION BLOCKED BY THE
MOVEMENT RULE; DWELL SCALE NOT REACHED BY ANY EXISTING NATURAL TRAJECTORY — Stage-2 scarcity
experiments are justified, scoped to sequential/adjacent sharing with explicit dwell accounting.**

No production equation, coefficient, reward, observation, adapter, or historical artifact was
modified. No PPO training update was executed. No Minecraft session was launched. Nothing was
committed. All new code and outputs live in `multi_agent/phase12c_feasibility_audit/`.

---

## 0. The question and the decision it feeds

> Can the inter-agent benefit discovered in Phase 12 (co-located joint deposition roughly
> doubling receiver recovery) emerge from agents interacting **naturally** with the frozen
> environment, rather than being imposed through experimental positioning?

The decision rubric fixed in advance:

- natural co-location feasible → proceed to controlled scarcity experiments;
- geometrically or economically blocked → identify the precise constraint;
- mechanism reachable only through imposed positioning → document it as controlled substrate
  interaction, not emergent cooperation.

The audit finds **a split verdict**: the reward mechanism permits both agents to benefit from
one shared deposition site (measured below, including in a configuration natural movement can
reach), but the *deposition phase* that Phase 12 needed (hundreds of harvest deposits on one
cell by both agents) has never once occurred in any existing natural trajectory, and the
movement rule makes same-cell co-occupancy unreachable from distinct starts.

---

## 1. What the environment permits (verified from frozen source)

Sources verified (SHA-256 recorded in the evidence manifest; the production four match the
Phase-12 manifest prefixes exactly):

- `scripts/faithful_marl_env.py` (production FaithfulMARLEnv)
- `scripts/java_faithful_substrate.py`, `scripts/phase8_stage3_env.py`, `multi_agent/ma_env.py`
- `multi_agent/self_conditioning_experiment/sce_env.py` (the env Phase 12 ran)
- `comparative_stigmergy/environment/comparative_environment.py`,
  `.../observation_adapter.py`, `.../models/utd_adapter.py` (Phase-12A harness)

### 1.1 Movement, navigation, collision, occupancy

- Action space is 6: `HARVEST, REST, MOVE_N/S/E/W` (all envs, identical encoding).
- Movement is resolved **simultaneously**: each agent proposes either its current cell
  (non-move actions) or a clamped von-Neumann neighbour (move actions). A proposal succeeds
  only if **no other agent proposed the same destination cell** (`counts[proposed[i]] == 1`).
  This exact rule is byte-identical in the production env, the SCE env, and the comparative
  env.
- Consequences (each verified empirically in §3–§4):
  1. **Two agents can never occupy the same cell at the same step if they start apart.**
     Any move into the other agent's current or contested cell is denied, and a stationary
     agent always "proposes" its own cell, so joining is always contested.
  2. Co-occupancy **does persist** if it is imposed at reset (both agents seeded on one cell
     and neither moves) — this is exactly how the Phase-12 joint arm worked.
  3. **Head-on corridor traversal deadlocks permanently.** Two agents moving toward each
     other's positions along a corridor propose the same middle cell every step; both are
     denied forever. Measured directly (§4.3): from t=600 to the end of the horizon both
     agents stayed frozen at `(16,15)` and `(16,13)`, each emitting the opposing move action.
     Turn-taking on a shared cell through the same corridor is therefore structurally
     fragile, not merely unlikely.
- There is **no navigation planner and no pathing**; policies emit one primitive action per
  step. Repeated visits require the policy itself to keep issuing moves toward a target.

### 1.2 Deposition (what counts as "leaving a trace")

- Only **HARVEST** deposits: `impulse_magnitude = 0.12` plus one extent block at the
  occupied cell, per step, per agent. REST deposits nothing. Movement deposits nothing.
- Deposition is **unconditional on yield** in the baseline/production mode: once a cell's
  resource is exhausted, harvesting still deposits impulse. Resource depletion therefore
  does not stop memory formation.
- Two agents harvesting the same cell (at the same step when co-seeded, or at different
  steps) both deposit into the shared cell state; the substrate is agent-agnostic.

### 1.3 Reward and recovery semantics (both-agent question)

- Reward is computed **per agent, at that agent's own cell**, from the **shared** substrate
  state: recovery `0.3 · M_here` is granted when `A_here < 0.01` and `M_here > 0.1`.
- Recovery is **non-consumptive and creator-agnostic**: it does not decrement M, does not
  depend on who deposited, and carries no exclusivity. Two agents standing on the same
  eligible cell both receive the full term.
- Recovery is **action-independent**: any action (REST, MOVE, HARVEST) receives it while the
  agent stands on an eligible cell.
- The gate `A < 0.01` makes **harvesting and recovery mutually exclusive per cell in time**:
  every HARVEST refreshes local activation, so a cell is recoverable only ~80 steps after
  harvesting there stops. An agent that keeps harvesting a cell keeps the recovery gate shut
  for everyone standing on it (measured in §4.2, arm C).

### 1.4 Observation (what a natural policy can even perceive)

- The observation contains local resource, the substrate channels, and the agent's own
  normalized position — **only**. There is no other-agent position, distance, or identity
  channel in any tier. Natural co-location can therefore be mediated **only** through the
  substrate fields or the resource field; there is no explicit social channel to exploit.

### 1.5 Resource scarcity and regeneration

- Default standing resource is 100 per cell with harvest yield capped at 0.1 per agent-step;
  a single agent cannot exhaust its own cell within the 800-step horizon. Scarcity as run
  historically is therefore weak.
- Two agents harvesting one shared cell drain at up to 0.2/step versus regeneration of at
  most 0.02/step (Tier-2 regeneration is further inhibited by `1/(1+A+D)` exactly where
  deposition is heavy), so **a shared harvest cell empties in roughly 500 steps** —
  after which yields go to zero but baseline deposition continues.
- Tier-2 regeneration inhibition is *anti-convergence at deposition sites*: the cells with
  the richest substrate memory are exactly the cells whose resource recovers slowest. The
  W2 coupling channel was already shown inert in Phase 12 and is not re-litigated here.

---

## 2. How Phase 12 imposed co-location, and what a natural policy must reproduce

`p12_joint_deposition.py` seeds **both agents at CENTER at reset**
(`sender_start=CENTER, receiver_start=CENTER`), has both agents HARVEST that cell for
D=400 steps (≈800 combined deposits), then vacates one agent and rests the other on the
co-built cell. Every economic number in the Phase-12 joint arm inherits that imposed
co-location. A natural emergence must reproduce, without scripting:

1. **Spatial convergence** of both agents onto one cell (blocked for simultaneous occupancy
   by the movement rule; possible only sequentially or adjacently);
2. **Combined deposition dwell on the shared cell of order ≥ 200 deposits** — the Phase-12
   break-even scale (single-sender dwell 200 crossing `M > 1/3`; the joint arm used ~800
   combined deposits) — delivered by both agents within the memory-formation window;
3. **Synchronized cessation of harvesting** on that cell (activation gate) while at least
   one agent remains on or adjacent to it;
4. For mutual benefit, a schedule in which each agent gets a conflict-free resting window
   on the site (§4.2 shows a conflicting window yields zero for the blocked agent).

---

## 3. Existing trajectory evidence: does natural co-location / joint deposition occur?

Method: exact reconstruction of positions and deposition events from the recorded action
streams using the frozen collision semantics. The reconstruction is **validated against the
stored records**: the stored `co_location_fraction` (fraction of steps with inter-agent
Chebyshev distance ≤ 1) matches the reconstruction with max absolute difference **0.0 over
all 360 records**, and stored per-agent HARVEST deposit counts match exactly for the 300
non-B records (model B additionally logs occupancy events by design). Full detail:
`results/phase12c_natural_colocation_scan.json`.

### 3.1 Phase-12A Stage-2 fixed-policy episodes (360 records: 5 policies × 3 scenarios ×
2 seeds × 2 observation modes × Tier-1 models + Tier-2 C)

| policy | episodes with ≥1 jointly harvested cell | joint cells total | max combined deposit steps on one joint cell | best single-agent consecutive HARVEST dwell | steps within distance 1 (mean fraction) | min inter-agent Chebyshev |
|---|---|---|---|---|---|---|
| harvest_in_place | 0 / 72 | 0 | 0 | 800 | 0.000 | 2 |
| harvest_rest_cycle | 0 / 72 | 0 | 0 | 40 | 0.000 | 2 |
| resource_forager | 24 / 72 (all `adjacent_start`) | 8064 | **2** | 2 | 0.000 | 2 |
| substrate_ascent | 0 / 72 | 0 | 0 | 800 | 0.000 | 2 |
| trace_follow_rest | 0 / 72 | 0 | 0 | 200 | 0.159 | 1 |

Reading:

- **Simultaneous same-cell occupancy: exactly zero steps across all 360 episodes** — the
  structural prediction of §1.1, now measured over every fixed-policy episode on record.
- **Adjacent co-location occurs** (trace_follow_rest: 15.9% of steps at Chebyshev distance
  1), i.e. proximity itself is reachable; the shared cell is not.
- **Jointly harvested cells exist but are dwell-free.** Under `resource_forager` with
  uniform resource and adjacent starts, both agents sweep overlapping regions and harvest
  thousands of the *same* cells — but at most **2 combined deposit steps** on any one joint
  cell, versus the ~200-deposit break-even scale. This is co-incidental spatial overlap,
  not joint deposition in the Phase-12 sense.
- **Long dwell exists but is solitary.** `harvest_in_place` and `substrate_ascent` dwell
  800 steps on a single cell — enough alone for break-even memory — but only ever one agent
  per cell, and `substrate_ascent` additionally deadlocks (Phase-12B finding, unchanged).
- **Scarcity does create convergence, but not co-deposition.** In the `center_patch`
  scenario both foragers converge from opposite edges toward the central patch: minimum
  inter-agent Chebyshev distance falls from 16 (`open_uniform`) to **3** — yet joint
  harvested cells remain **0**, because the contested-destination rule plus harvest-in-place
  behaviour leaves each agent farming its own cells of the shared patch side by side.
- `scarce_patch` and `two_patches` resource layouts exist in the frozen harness
  (`p12a_common.set_resource_field`) but were **never executed** in Stage 2 — an evidence
  gap Stage 2 can close cheaply.

### 3.2 Phase-13A mechanistic trajectories (128 episodes: backends A1/A2/B/C × policies
P2/P4 × environments E2/E3 × regens R2/R4 × seeds)

| group | episodes with ≥1 joint cell | joint cells total | max combined deposit steps on one joint cell | best consecutive HARVEST dwell | steps within distance 1 (mean) |
|---|---|---|---|---|---|
| A1/A2/B × P2 | 7 / 16 each | 93 / 73 / 93 | 38 / 12 / 38 | 9 | 0.013–0.087 |
| A1/A2/B × P4 | 16 / 16 each | 19 each | 50 | 10 | 0.000 |
| C × P2 | 1 / 16 | 23 | 11 | 10 | 0.024 |
| C × P4 | 11 / 16 | 96 | 26 | 10 | **0.412** |

Reading:

- Even in patchy/dynamic environments with revisitation policies designed around memory
  (P4), the **best combined deposition any joint cell ever received is 50 deposit steps**
  — a factor of ~4 below the 200-deposit single-sender break-even scale and ~16 below the
  joint arm's ~800. Best single-agent consecutive dwell is **10 steps**.
- **Adjacency around attractive sites is common** (C × P4: 41% of steps within one cell;
  E3_dynamic mean 8.8%), so *both agents do naturally idle next to the same attractive
  cells* — which matters because §4.2 shows adjacency is sufficient for shared recovery.
- Revisitation behaviour itself is abundant (tens of thousands of revisit events), so
  repeated returns to the same cells are natural; what is missing is the **dwell per visit**
  (10 steps) and the **inter-agent coordination of those visits on one shared cell**.
- The Phase-13A mechanistic subset covers E2/E3 only; E4-sparse trajectories are not stored
  (`episodes_main.jsonl` holds aggregates without positions), so sparse-geometry co-location
  is currently **unmeasured** — a second gap Stage 2 should close.

### 3.3 Historical campaign / oracle run summaries (169 aggregate records)

Across `campaign_runs`, `campaign_greedy_runs`, `campaign_preflight_runs`, and both
pre-B6 oracle directories:

- **Receiver-side recovery is essentially absent** in historical runs: positive in 2 of 169
  records (total 0.148 reward across all records), despite receiver training epochs that
  existed in that era.
- **Sender-side recovery is common** (24 records positive; total 1477.01) — senders resting
  on their own self-conditioned cells, consistent with Phase-12's one-sidedness and with
  the SCE self-conditioning finding.
- **Zero records end with both agents on the same or adjacent cells** (final positions
  Chebyshev ≥ 2 in every record with positions stored).

These are aggregate records (no per-step logs), so they cannot support deposition-dwell
scans; they are reported as coarse corroboration only.

---

## 4. Can both agents individually receive recovery from the same shared cell?

Instrumented frozen-env arms (`scripts/verify_shared_recovery.py`,
`results/phase12c_shared_recovery_check.json`), all with co-location imposed at reset for
the deposition phase exactly as Phase 12 did (this section measures **environmental
permission**, not natural emergence — that is §3's job):

| arm | schedule after the 400-step co-build | agent 0 recovery (eligible steps) | agent 1 recovery (eligible steps) | final M at CENTER |
|---|---|---|---|---|
| A — both rest on the shared cell | both REST at CENTER | **114.27** (303) | **114.27** (303) | 1.131 |
| B — sequential, conflicting | agent 0 rests CENTER [400,600) while agent 1 keeps harvesting it; then agent 1 rests CENTER [600,800) | 0.00 (0) | **57.76** (121) | 1.533 |
| B2 — sequential, partner vacates | partner harvests *elsewhere* during agent 0's window, then returns to rest | **56.22** (301) | 0.00 (0) | 1.131 |
| C — gate conflict | agent 0 rests while agent 1 harvests CENTER forever | 0.00 (0) | 0.00 (0) | 1.875 |
| D — single-builder control | agent 0 alone builds and rests; partner idles far away | **75.50** (316) | 0.00 (0) | 0.704 |
| E — adjacent rest around the shared cell | both rest at the cells immediately north/south of CENTER | **23.46** (300) | **23.46** (300) | 1.131 |

Findings:

1. **The reward mechanism permits simultaneous dual recovery.** Arm A: both agents on the
   co-built cell receive identical recovery (114.27 each, 303 eligible steps each). Recovery
   is non-rival; combined recovery 228.53 versus the single-builder's 75.50.
2. **Adjacent sharing works and is naturally reachable.** Arm E: with no same-cell
   occupancy at all, both agents resting on the two cells flanking the co-built site each
   accrue 23.46 recovery over 300 eligible steps. Strong joint deposition raises
   neighbour-cell memory above the `M > 0.1` gate, so a **shared deposition site can pay
   both agents simultaneously while they stand apart** — the one configuration the movement
   rule cannot block. Its economics at this dwell are still below break-even: 23.46/300 =
   0.078 recovery per step versus 0.1 harvest per step (neighbour-cell M ≈ 0.26 < 1/3);
   longer deposition dwell is the obvious lever Stage 2 must sweep.
3. **Sequential sharing works only with non-conflicting windows.** Arm B's second agent
   earns 57.76 resting on the co-built cell after harvesting ceased (gate latency ≈ 80
   steps, matching Phase-12 measurement); the first agent earns zero whenever the partner
   keeps harvesting the cell during its window (arms B and C both), because every HARVEST
   refreshes local activation above the `A < 0.01` gate.
4. **B2's zero for the returning agent is a movement-rule effect, not a memory effect.**
   The per-step trace (`results/phase12c_b2_debug_trace.json`) shows the shared cell
   eligible (`A ≈ 0.0018 < 0.01`, `M ≈ 1.30`) for the entire final 200 steps, while both
   agents stay frozen at `(16,15)`/`(16,13)` emitting opposing move actions — the §1.1
   head-on corridor deadlock. A returning agent needs an uncontested path or a detour;
   symmetric greedy approaches deadlock permanently.
5. **Harness cross-validation.** Arm D reproduces the Phase-12 suppress-arm receiver
   economics exactly (recovery 75.50029672807236; total 123.49585271088026 — identical to
   `results/phase12_joint_deposition.json`'s `C_suppress` receiver block), and arm A's
   per-agent totals are consistent with the recorded joint arm. The Phase-12 joint-regime
   economics therefore transfer unchanged to this audit's instrumentation.

---

## 5. Synthesis against the decision rubric

**What the environment permits**

- Both agents individually receiving recovery from one shared deposition site — **yes**,
  simultaneously when co-located, simultaneously when adjacent (measured), and sequentially
  with conflict-free windows (measured). The combined pair benefit of Phase 12 does not hide
  a hidden rivalry: recovery is non-consumptive.
- Natural adjacency around attractive cells — **yes** (measured: up to 41% of steps within
  one cell under memory-guided revisitation).
- Scarcity-driven spatial convergence — **yes, partial**: patchy resources draw foragers to
  the same patch (minimum distance 16 → 3), but convergence stops short of shared cells.

**What the environment blocks**

- Simultaneous same-cell occupancy from distinct starts — **always**, by the frozen
  contested-destination rule (0 steps across all 360 fixed-policy episodes; structural proof
  in §1.1).
- Turn-taking traversal through a corridor between two greedy movers — **deadlock**, proven
  by per-step trace.
- Recovery on a cell that anyone is still harvesting — blocked by the activation gate for
  ~80 steps after the last HARVEST there; joint exploitation therefore demands synchronized
  stop-and-rest behaviour.

**What no existing natural trajectory provides**

- The deposition phase Phase 12 needed: ≥ 200 combined deposit steps concentrated on **one
  shared** cell. Observed maxima: 50 combined (Phase-13A mechanistic), 2 (Stage-2
  resource_forager joint cells); best natural single-agent dwell 10 steps under
  revisitation policies, 800 steps only under stay-forever policies that never share a cell.

**Economic qualifiers carried forward**

- Adjacent dual recovery exists but sits below per-step break-even at the tested dwell
  (0.078 vs 0.1). Opportunity cost of movement, deposition, and resting must be measured,
  not assumed, in Stage 2.
- Sender-side payoff remains ≈ 0 architecturally (Phase 12, unchanged); historical campaign
  records show recovery accruing overwhelmingly to senders via self-conditioning (1477.01
  vs 0.148 summed receiver recovery across 169 records).

---

## 6. Verdict

`SEQUENTIALLY AND ADJACENTLY FEASIBLE; SIMULTANEOUS SAME-CELL CO-LOCATION BLOCKED BY THE
MOVEMENT RULE; DWELL SCALE NOT REACHED BY ANY EXISTING NATURAL TRAJECTORY.`

Per the pre-fixed rubric:

- Natural co-location **in the strict Phase-12 sense** (two agents co-depositing hundreds of
  steps on one shared cell) is **geometrically blocked for simultaneous occupancy** and
  **dwell-infeasible for every natural trajectory on record**. If Stage 2 cannot break the
  dwell barrier, the Phase-12 joint regime must be documented as a **controlled substrate
  interaction**, and must not be claimed as emergent cooperation.
- A **weaker but real natural mechanism is feasible and partially demonstrated already**:
  both agents converging adjacent to a heavily co-visited site and drawing simultaneous
  recovery from its memory halo. This is reachable by natural movement, requires no same-cell
  occupancy, and no deadlock. Its economics are currently sub-break-even at measured dwell —
  exactly what Stage 2 should test at scale.

**Stage-2 experiments justified (priority order), each mapped to the pre-registered plan:**

1. **Scarcity-induced co-location (Experiment 1)** — run the never-executed `scarce_patch`
   and `two_patches` layouts plus a bottleneck/shared-high-value geometry, with revisitation-
   capable policies (P4-class) and dwell-aware variants; measure co-location frequency
   (adjacency and sequential shared-cell visits separately), joint deposition **combined
   dwell per shared cell** (the decisive variable this audit identified), memory accumulation,
   per-agent recovery, and sender reward. Report negatives.
2. **Spatial geometry (Experiment 2)** — dispersed vs concentrated vs bottleneck vs shared
   high-value sites; explicitly include adjacency-halo sites (wide high-value patches) where
   adjacent resting is possible for both agents, since same-cell rest is structurally
   unreachable.
3. **Sender–receiver interaction without imposed positioning (Experiment 3)** — both agents
   tracked separately; test turn-taking schedules with uncontested return paths (detours),
   quantify the corridor-deadlock failure rate, and test whether the sender can ever obtain a
   conflict-free resting window on the co-built site (mutual benefit) without scripted
   coordination.
4. **Opportunity cost (Experiment 4)** — joint-deposition behaviour versus independent
   harvesting with movement/deposition/rest costs accounted per step; the adjacency arm's
   0.078 recovery/step vs 0.1 harvest/step is the baseline deficit Stage 2 must attempt to
   overturn with longer dwell or richer sites.
5. **Robustness (Experiment 5)** — successful conditions only, across seeds, resource levels
   (including the R = 1 regime already shown viable in Phase 12), and start positions.

**Explicitly postponed (unchanged from the plan):** no PPO campaign before Stage-2 evidence;
no production equation changes; no reward redesign. If Stage 2 confirms the dwell barrier is
unbreakable under existing physics, the sender-side payoff absence and the movement-rule
occupancy block become **documented architectural limitations** — candidates for an
architectural (not coefficient) change in a later phase, per Phase 12's recommendation.

---

## 7. Limitations

- Stage-1 trajectory coverage: Phase-12A Stage-2 (360 records, fixed policies, 3 scenarios)
  and Phase-13A mechanistic (128 episodes, E2/E3 only). E4-sparse and `scarce_patch`
  trajectories do not exist yet; historical campaign/oracle records are aggregate-only.
- All scanned episodes are deterministic configurations (seeds fixed by the prior phases);
  descriptive statistics only, no population inference — same standing as Phase 12/12A/12B.
- The §4 arms impose reset co-location for the deposition phase (as Phase 12 did); they
  measure environmental permission. Natural emergence claims rest on §3's trajectory scan
  only, and §3 found no qualifying natural joint deposition.
- The adjacency arm's break-even arithmetic assumes resource availability at the forgone
  harvesting site; Stage-2 opportunity-cost experiments must measure this directly.

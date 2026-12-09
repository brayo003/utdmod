# PHASE_AGENT_INTEGRATION_SPEC.md

**Project:** SXC-IGC / UTD
**Workstream:** UTD Agent Integration
**Status:** FROZEN (Rev 2.1) — design frozen; implementation and execution authorized separately by the owner.
**Execution authorization:** NOT AUTHORIZED
**Target milestone:** Stage B — Controlled Python-Agent Integration Smoke Test

**Revision log**

- **Rev 1** — initial draft.
- **Rev 2** — resolves nine implementation-contract ambiguities identified during review. Revisions are
  reconciled against the actual source of [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py)
  and [ppo_architecture.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/MARL_LEARNING/ppo_architecture.py):
  **(M-1)** action selection in B3–B5 and B6 is **scripted** — no stochastic PPO sampling in the smoke
  test, and the environment is **not** implied to consume random seeds (§4, §6, §8);
  **(M-2)** the agent implementation is identified by exact path + SHA-256 + constructor parameters
  (§2, §8); **(M-3)** the old-Gym four-value return contract is documented and its time-limit `done`
  maps to `terminated=False, truncated=True` in any compatibility adapter (§4, §6);
  **(M-4)** out-of-bounds neighbour zero-padding is documented as **structural padding** (§3.3, §8);
  **(M-5)** invalid-action behaviour is documented as **no validation / silent no-op**, not rejection
  (§4); **(M-6)** all environment configuration values are pinned explicitly (§6, §8);
  **(M-7)** the sixth local observation field is relabelled `Resource (harness, normalised)` and
  distinguished from substrate `transport` (§3.1); **(M-8)** a single artifact name `stageB_smoke.json`
  is fixed (§9); **(M-9)** the absence of any gym `spaces` object is documented (§4, §9).
  No substrate equation, coefficient, threshold, update order, physical parameter, reward, or the
  32-dimensional observation contract changes in Rev 2.
- **Rev 2.1 — owner corrections after Rev 2 review.** Three corrections:
  **(1)** §4 M-5 wording fixed — `REST = 1` is a **valid** action (it intentionally produces the resting
  behaviour); only integers outside `{0,1,2,3,4,5}` become silent no-ops;
  **(2)** §1.1, §6 and §7 now state explicitly that Stage B uses a **scripted controller** and verifies
  the agent–environment interaction contract, **not** PPO policy inference; successful completion does not
  establish that `PPOAgent.select_action()` operates correctly;
  **(3)** §6 B1 clarifies that PPO-network initialization is **optional** and only an
  interface-compatibility check — no policy inference is exercised.
  No other section changes.
- **Freeze** — owner applied the formal freeze at §12 step 3. The interface, the 32-dimensional
  observation contract, and the Stage B experiment boundaries are frozen at Rev 2.1. This freeze does
  **not** authorize Stage B implementation or execution; that requires separate explicit authorization
  (§12 step 4). No code, no smoke run, and no substrate change accompanies this freeze.

---

## 1. Purpose

This specification establishes the requirements for integrating a Python agent with the frozen UTD substrate.

The immediate objective is to establish that an agent can interact with the existing substrate through the available environment interface, receive observations, submit actions, and reproduce the resulting interaction under controlled conditions.

This is an engineering integration milestone, not a demonstration of agent intelligence, substrate utility, or theoretical validity.

The integration must preserve the frozen substrate implementation.

### 1.1 Primary objective

Demonstrate that:

1. The Python environment can initialize the frozen substrate.
2. The agent can receive valid observations.
3. The agent can submit valid actions.
4. The substrate processes those actions.
5. The environment returns valid subsequent observations and rewards.
6. The interaction is reproducible under identical initial conditions and deterministic execution settings.

**Scope of the action source [Rev 2.1].** Stage B uses a **scripted controller** as the action source.
It verifies the **agent–environment interaction contract**, not PPO policy inference or learned
decision-making. Successful completion does **not** establish that `PPOAgent.select_action()` operates
correctly, and does not establish that the PPO policy can select and submit actions. What Stage B does
establish is: environment initialization; observation delivery; action-interface compatibility; substrate
transitions; reward delivery; and deterministic execution.

### 1.2 Explicit non-objectives

Stage B does not attempt to establish:

- Improved agent performance.
- Learned behavioural adaptation.
- Causal benefits from substrate observations.
- N2 multi-field non-separability.
- N3 historical-information exploitation.
- Agent-level reconstruction of hidden accumulators.
- Superiority over a conventional environment.
- Live Minecraft integration.

These require subsequent experiments with separate specifications.

---

## 2. Existing technical foundation

The integration uses existing components.

| Component | Existing role |
|---|---|
| Frozen substrate | Defines the underlying UTD dynamics |
| `java_faithful_substrate.py` | Frozen Python implementation |
| `FaithfulMARLEnv` | Environment interface between agents and substrate |
| Custom PPO implementation | Existing agent-training infrastructure |
| Existing observation interface | Supplies the agent's current 32-dimensional observation |

Frozen substrate reference:

`simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py`

SHA-256:

`52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5`

Environment interface reference:

`simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py`
(class `FaithfulMARLEnv`).

Agent implementation reference **[Rev 2, M-2]**:

`simulation_lab/mathSim/MARL_LEARNING/ppo_architecture.py`
(classes `PPODiscreteActor`, `PPOCritic`, `PPOAgent`, `RolloutBuffer`).

SHA-256:

`24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9`

The implementation must be checked against these references before execution. The agent file is
identified by exact source path and SHA-256 because it resides **outside** the resumption `scripts/`
directory and outside the frozen-substrate directory; it must not be inferred or silently substituted.

No substrate equation, coefficient, threshold, update order, or physical parameter may be changed as part of integration.

---

## 3. Stage B observation contract

### 3.1 Baseline observation

Stage B uses the existing 32-dimensional observation.

Its documented composition is:

- Six present-state quantities from the agent's own cell:
  - Activation (A)
  - Memory (M)
  - Field depth (D)
  - Baseline (B)
  - Structural resistance (S)
  - **Resource (harness, normalised) [Rev 2, M-7]**
- Six quantities from each of the four von Neumann neighbours.
- Two positional quantities.

Total:

\[
6 + (4 \times 6) + 2 = 32
\]

The exact field ordering, normalization, data types, and positional encoding must be extracted from the existing implementation and recorded in the execution manifest. They must not be inferred or silently rearranged.

**Field-order and encoding record (extracted from source) [Rev 2].** For each agent at cell `(x, y)`:

- Local block, in order: `[activation, memory, fieldDepth, baseline, structuralResistance, res_norm]`.
- Neighbour blocks, in order von Neumann `N (0,-1), S (0,+1), W (-1,0), E (+1,0)`; an out-of-bounds
  neighbour contributes a zero block (see §3.3, M-4).
- Positional block: `[x / max(1, w-1), y / max(1, h-1)]`.
- Data type: `numpy.float32`.

**`Resource` disambiguation [Rev 2, M-7].** The sixth local quantity is the **harness** resource field,
normalised as `resource / initial_resource`, **not** the substrate `transport` field. It is a task-state
quantity, not a substrate present-state field. The manifest must record this distinction; `Resource`
must not be conflated with any substrate field.

### 3.2 Observation exclusions

The baseline observation does not expose:

- `stabilityTimerSeconds`
- `memoryTimerSeconds`
- `burstEwma`
- `activationExposure`
- `flowExposure`
- `extentE`

It also does not provide a general non-local substrate readout.

These exclusions must remain intact during Stage B.

The purpose is to test the existing interface, not redesign it.

### 3.3 Observation integrity

The implementation must verify:

- Observation dimensionality is exactly 32.
- Values have the expected numerical type.
- All values are finite.
- Field ordering is stable.
- Observation generation does not mutate the substrate.
- No prohibited hidden accumulator is exposed.
- Identical states produce identical observations under deterministic settings.

Any observation-contract violation is a Stage B failure.

**Boundary zero-padding is structural, not missing [Rev 2, M-4].** An agent adjacent to the grid
boundary receives a zero block for each out-of-bounds von Neumann neighbour. These zeros are
**structural padding** produced by the interface, not substrate measurements and not "missing values."
A zero value inside an in-bounds neighbour block may still be a genuine substrate reading, so the
interface does not, by itself, mark zeros as missing. The manifest must state this explicitly. The
Stage B implementation must not interpret every zero observation entry as a missing value, and must
not invoke the §8 "no missing value" rule against in-bounds zeros.

---

## 4. Action and reward contracts

The agent must interact through the existing `FaithfulMARLEnv` action interface.

Before execution, the implementation must document:

- Action-space dimensionality and representation. **[Rev 2, M-9]**
- Valid action values.
- Action-to-substrate mapping.
- Agent-to-substrate ownership mapping.
- Invalid-action handling. **[Rev 2.1, M-5]**
- Reward calculation and return structure.
- Episode termination and truncation conditions. **[Rev 2, M-3]**

These details must be extracted from the existing implementation rather than reconstructed from assumptions.

**Action representation [Rev 2, M-9].** `FaithfulMARLEnv` exposes **no gym/gymnasium `spaces` object**.
The action space is a bare integer per agent with `N_ACTIONS = 6`: `0 = HARVEST`, `1 = REST`,
`2 = MOVE_N`, `3 = MOVE_S`, `4 = MOVE_E`, `5 = MOVE_W`. `step(actions)` expects a length-`n_agents`
sequence of such integers. The observation is returned as a length-`n_agents` list of `numpy.float32`
vectors, not a single array, and is not wrapped in a `spaces.Box`.

**Invalid-action handling [Rev 2.1, M-5].** The environment performs no action validation. An integer
outside the valid action set `{0,1,2,3,4,5}` falls through both the movement branch and the harvest
branch and becomes a silent no-op, equivalent to resting in place. `REST = 1` is itself a valid action
and intentionally produces the resting behaviour. Unsupported integer values are not rejected or
signalled by an exception.

**Return contract and truncation mapping [Rev 2, M-3].** `step` returns an **old-Gym four-value tuple**
`(observations, rewards, dones, infos)` where `dones` is `[done] * n_agents`, `done = (t >= max_steps)`
is a **time-limit** condition, and `infos` is an empty dict. The interface does **not** distinguish
termination from truncation, and is not a gymnasium environment. Any compatibility adapter used by
Stage B must map this time-limit `done=True` to `terminated=False, truncated=True`, and must not
represent a time-limit exit as a genuine terminal state.

**Environment configuration must be pinned [Rev 2, M-6].** All constructor values — grid size, agent
count, maximum steps, observation mode, impulse magnitude, reward coefficients, resource parameters,
and seed — must be stated explicitly in the execution manifest. Defaults must not be relied upon
silently. (Note: the environment stores `seed` but does not consume it — see §6, M-1.)

### 4.1 Action integrity

The smoke test must establish that:

1. A valid action is accepted.
2. The action reaches the intended environment/substrate pathway.
3. The environment performs the expected update.
4. Invalid actions are handled according to the existing contract. **[Rev 2.1, M-5: no validation; an integer outside `{0,1,2,3,4,5}` is a silent no-op, and `REST = 1` is a valid action — see §4.]**
5. The resulting observation and reward are returned correctly.

No new action semantics are introduced.

### 4.2 Reward integrity

The existing reward implementation remains unchanged.

The smoke test records reward values and verifies their validity. It does not attempt to optimize them or establish that they encourage desirable behaviour.

---

## 5. Frozen-substrate invariants

The following invariants are mandatory.

| Invariant | Requirement |
|---|---|
| Substrate identity | SHA-256 matches the frozen reference |
| Equations | Unmodified |
| Coefficients | Unmodified |
| Thresholds | Unmodified |
| Update order | Unmodified |
| Existing dynamics | Unmodified |
| Observation interface | Existing 32-dimensional contract |
| Hidden accumulators | Not newly exposed |
| Reward function | Unmodified |
| Java reference | No modifications |
| Minecraft integration | Not part of Stage B |

The integration must occur around the substrate, not by altering its internal physical implementation.

Any necessary compatibility correction must be separately identified and reviewed. It must not be silently incorporated into the frozen substrate.

---

## 6. Stage B smoke-test procedure

Stage B is an integration test, not a training experiment.

**[Rev 2.1 — scripted controller]** Stage B uses a **scripted controller** as the action source. It
verifies the agent–environment interaction contract, **not** PPO policy inference or learned
decision-making. Successful completion does not establish that `PPOAgent.select_action()` operates
correctly.

### B1 — Initialization

- Load the frozen substrate.
- Initialize `FaithfulMARLEnv`.
- Initialize the agent interface without performing PPO optimization.
- Record environment configuration and random seeds.
- Verify substrate identity.

**[Rev 2.1, M-1 / PPO-initialization clarification]** The environment does **not** consume a random
seed (`seed` is stored but unused). No PPO optimization is performed, and **no policy inference is
exercised** because actions are scripted (B3). Initialization of the PPO networks is therefore
**optional**; if it is performed, it serves only as an **interface-compatibility check** (correct
construction and wiring) and does **not** test or imply that `PPOAgent.select_action()` produces valid
actions. If the networks are instantiated, they must use `observation_dim = 32`, `n_actions = 6`, and a
recorded `hidden_dim` (§2, M-2); any `torch`/`numpy` seed used for parameter initialization must be
recorded but is irrelevant to the action stream.

**[Rev 2, M-6]** All environment configuration values must be written to the manifest explicitly
(grid size, agent count, max steps, observation mode, impulse magnitude, reward coefficients, resource
parameters, seed). Defaults must not be assumed silently.

**Acceptance:** Environment and agent interface initialize without contract violations.

### B2 — Observation acquisition

- Reset the environment.
- Acquire the initial observation.
- Verify its dimensionality, numerical validity, and field ordering.
- Verify the observation does not expose excluded accumulators.

**[Rev 2, M-4]** Verification must treat out-of-bounds neighbour zero blocks as structural padding, not
as missing values, and must not raise a §8 "missing value" violation on them.

**Acceptance:** Valid 32-dimensional observation received.

### B3 — Action submission

- Submit a valid action through the existing agent interface.
- Verify that the environment accepts and processes it.
- Record the action and resulting substrate transition.

**[Rev 2, M-1]** Actions in B3–B5 (and B6) are **scripted** — a fixed, recorded integer sequence — not
sampled from the PPO policy. No stochastic policy sampling is used in the smoke test.

**Acceptance:** Action reaches the intended execution pathway.

### B4 — Transition and reward

- Obtain the subsequent observation.
- Obtain the corresponding reward.
- Record termination/truncation status.
- Verify numerical validity and correct interface structure.

**[Rev 2, M-3]** The environment returns a single time-limit `done` flag in an old-Gym four-value
tuple. Termination/truncation must be recorded using the documented mapping
(`done=True` from the time limit ⇒ `terminated=False, truncated=True`).

**Acceptance:** Complete observation-action-transition-reward cycle succeeds.

### B5 — Multi-step interaction

- Execute a bounded sequence of valid actions.
- Record observations, actions, rewards, and relevant substrate state.
- Verify that the environment remains operational throughout the sequence.

**[Rev 2, M-1]** The bounded sequence is the scripted action sequence from B3; it is not produced by
stochastic policy sampling.

**Acceptance:** No interface errors, invalid numerical values, or unintended state mutations.

### B6 — Determinism and reproducibility

Run the same interaction sequence twice using identical:

- Substrate initial state.
- Environment configuration.
- Random seeds.
- Agent initialization.
- Action sequence.
- Execution settings.

Compare the resulting trajectories.

**[Rev 2, M-1]** Because actions are **scripted** and the environment has **no internal RNG**, the
action stream is deterministic by construction and does not depend on a seed. The determinism test
therefore does not rely on, and must not imply, that the environment consumes random seeds.

Required comparisons:

- Observations.
- Actions.
- Rewards.
- Relevant substrate fields.
- Episode status.

**Acceptance:** Identical inputs produce identical recorded trajectories under the deterministic execution configuration.

If any discrepancy occurs, report the first divergence and its associated state. Do not silently relax the reproducibility requirement.

---

## 7. Acceptance criteria

Stage B passes only if all mandatory checks succeed.

| ID | Acceptance criterion |
|---|---|
| SB-01 | Frozen substrate identity verified |
| SB-02 | Environment initialization succeeds |
| SB-03 | Agent interface initializes |
| SB-04 | Observation shape is exactly 32 |
| SB-05 | Observation values are valid and finite |
| SB-06 | Observation contract and exclusions verified |
| SB-07 | Valid action accepted and processed |
| SB-08 | Environment transition completes |
| SB-09 | Reward returned and validated |
| SB-10 | Multi-step interaction completes |
| SB-11 | Repeated execution is deterministic |
| SB-12 | No substrate modifications occur |

A partial pass is not a complete Stage B pass.

Failure must be classified by the affected interface or invariant. It must not be interpreted as a failure of the UTD theory.

**[Rev 2.1 — Stage B acceptance limitation.]** Because actions are scripted (§6), the acceptance
criteria above verify the **agent–environment interaction contract only**. Their successful completion
does **not** establish that PPO policy inference works, that `PPOAgent.select_action()` operates
correctly, or that any learned decision-making has occurred. SB-03 ("Agent interface initializes")
therefore means **interface construction / wiring compatibility**, not policy-functionality validation;
PPO network instantiation is optional (§6, B1).

---

## 8. Reproducibility and evidence requirements

The Stage B execution must produce a reproducibility record containing:

1. Substrate SHA-256.
2. Environment implementation identity. **[Rev 2: path + SHA-256 of `faithful_marl_env.py`.]**
3. Agent implementation identity. **[Rev 2, M-2: path + SHA-256 of `ppo_architecture.py`; constructor parameters `observation_dim=32`, `hidden_dim`, `n_actions=6`.]**
4. Python and relevant dependency versions.
5. Environment configuration. **[Rev 2, M-6: every constructor value pinned explicitly.]**
6. Random seeds. **[Rev 2, M-1: recorded for completeness; note that the environment does not consume a seed and actions are scripted.]**
7. Observation contract and field ordering. **[Rev 2: local order, neighbour order N/S/W/E, positional block; `Resource` is a normalised harness quantity (M-7).]**
8. Action-space definition. **[Rev 2, M-9: bare integer `{0..5}`, no gym `spaces` object.]**
9. Executed action sequence.
10. Observation and reward records.
11. Relevant substrate trajectory records.
12. Determinism comparison.
13. Acceptance-test results.
14. Any deviations or failures.

The execution must be reproducible from the recorded configuration and artifacts.

No missing value should be silently treated as zero. **[Rev 2, M-4: this rule concerns genuinely absent values; it does not apply to the interface's documented structural boundary zero-padding.]**

---

## 9. Implementation boundaries

Stage B may require a dedicated smoke-test script, for example:

`scripts/run_agent_smoke.py`

A corresponding results artifact may be: **[Rev 2, M-8]**

`stageB_smoke.json`

This is the single canonical artifact name for Stage B results and supersedes any alternative placeholder
previously suggested (e.g. `stage6_smoke.json`).

These are proposed integration artifacts, not existing verified files.

The implementation must reuse the existing environment and agent interfaces wherever possible.

**[Rev 2, M-9]** Any adapter must document that the interface exposes no gym `spaces` object: actions
are bare integers and observations are lists of `numpy.float32` vectors.

It must not:

- Rewrite the substrate.
- Introduce a new physical model.
- Add new accumulator equations.
- Change reward semantics.
- Expand the observation contract.
- Train PPO.
- Launch Minecraft.
- Introduce third-party agent frameworks without separate review.
- Modify unrelated research artifacts.

Any code changes must be limited to the integration test and its directly necessary support.

---

## 10. Subsequent experimental stages

A successful Stage B establishes integration only.

It does not establish that agents benefit from the substrate.

### Stage C — Behavioural effect

**Question:** Does exposure to the substrate change learned agent behaviour?

This stage requires a separately reviewed experimental specification.

It must define:

- Experimental and comparison conditions.
- Observation contracts.
- Training budgets.
- Seeds and repetitions.
- Behavioural measurements.
- Statistical comparisons.
- Controls against implementation and training confounds.

Stage C is where agent training and behavioural comparisons become relevant.

### Stage D — Causal utility

**Question:** Do the observed behavioural changes produce a causal performance benefit?

This requires:

- Appropriate baselines.
- Controlled ablations.
- Matched training conditions.
- Predefined performance metrics.
- Replicated evaluations.
- Statistical evidence supporting the claimed benefit.

A Stage C behavioural difference is not automatically a Stage D utility result.

---

## 11. N1, N2 and N3 research boundaries

The agent integration workstream must not be blocked by unfinished research categories.

### N1

N1 has substantial characterization evidence.

N1-D remains inconclusive:

- The original timing-recovery design was inconclusive.
- The tested AE interpreter design demonstrated no extractable advantage.
- The final stability-timer feasibility pilot demonstrated timer retention but failed P-field convergence.

These results do not establish that UTD lacks historical information.

### N2

N2 is currently a research taxonomy category concerning multi-field non-separability and joint field readout.

It does not yet have an independently specified experimental acceptance framework.

It is not a Stage B prerequisite.

### N3

N3 concerns historical information and memory-dependent behaviour.

The existing baseline agent observation omits the hidden accumulators.

N3 therefore requires a separately specified memory-bearing receiver experiment and an explicit observation/action-history contract.

It is not a Stage B prerequisite.

---

## 12. Authorization boundaries

This document does not authorize execution.

The following sequence is mandatory:

1. Review this specification.
2. Resolve any material implementation-contract ambiguities. **[Rev 2: M-1…M-9 resolved. Rev 2.1: owner corrections applied.]**
3. Freeze the specification. **[Done — owner froze Rev 2.1.]**
4. Obtain separate explicit authorization for Stage B implementation and execution.
5. Execute the bounded smoke test.
6. Review the resulting evidence.
7. Decide whether Stage B has passed.

Stage B authorization does not automatically authorize:

- PPO training.
- Stage C experiments.
- Stage D causal-utility experiments.
- Observation expansion.
- Hidden-accumulator exposure.
- Minecraft launch or live-game testing.
- Substrate modifications.

Each requires its own authorization and applicable experimental specification.

---

## 13. Completion criterion

Stage B is complete when the frozen substrate and existing Python-agent environment have demonstrated a reproducible observation-action-transition-reward interaction under the existing 32-dimensional observation contract.

The result must be reported as:

**AGENT INTEGRATION VERIFIED**

or

**AGENT INTEGRATION NOT VERIFIED**

No stronger scientific conclusion follows from this milestone.

The next active research objective after successful Stage B is controlled agent experimentation, beginning with Stage C.

---

**End of frozen specification (Rev 2.1).**

**Current status:** FROZEN (Rev 2.1). The interface and the Stage B boundaries are agreed and frozen. Implementation and execution remain **NOT AUTHORIZED** pending separate explicit authorization (§12 step 4).

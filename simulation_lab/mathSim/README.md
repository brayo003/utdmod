# mathSim — UTD-MARL Exploration Line

A research sandbox for asking a single, open-ended question:

> **Can the nonlinear substrate dynamics that UTD already uses in-game also
> serve as a medium for learning and for indirect coordination between multiple
> agents?**

This directory is deliberately exploratory. It does not ship gameplay behaviour,
does not modify the production mod, and does not settle any question permanently.
It is a place to build small, reproducible experiments, record what happens, and
keep the door open for the next round of ideas.

---

## 1. What this is about

The UTD mod (see the main project) simulates a five-variable "substrate" per chunk
that responds to player activity and slowly relaxes back toward equilibrium. That
substrate is interesting on its own, but it also raises a research question:

- If several agents act on the same substrate, can changes one agent makes become
  *information* another agent can act on later?
- Can that happen without any explicit communication channel — i.e. purely through
  the persistent environment (a stigmergy-style coupling)?
- Is the substrate rich enough, and the state reachable enough, for a learning
  algorithm to discover and exploit such coupling?

"UTD-MARL" (Multi-Agent Validation of Nonlinear Substrate Dynamics) is the working
name for this line. `mathSim` is where the environment, the learning code, and the
supporting investigations live.

The framing is intentionally cautious: this is a *probe* into whether the substrate
architecture can carry agent-to-agent information, and if so under what conditions.
Different angles of the question have been opened as separate threads (see §5), and
each thread is meant to be extended and re-run rather than treated as closed.

---

## 2. The substrate model (the thing agents act on)

Agents do not act on a toy grid — they act on a Python reference implementation of
the UTD substrate. The five state variables per chunk are:

| Symbol | Name | Meaning |
|--------|------|---------|
| **A** | activation | short-term excitation from activity |
| **M** | memory | persistent record of sustained activation above threshold |
| **D** | field depth | long-term structural consolidation |
| **B** | baseline | slowly adapting equilibrium |
| **S** | structural resistance | resistance to new perturbation; grows when M and D are elevated |

Transport between neighbouring chunks is computed each step but is not a stored
state variable. Integration runs at `dt = 0.25 s` (every 5 server ticks), stepping
all derivatives simultaneously from a frozen snapshot (Euler, double-buffered).

The Python simulator mirrors the extracted production equations and parameter
values closely enough to be a faithful stand-in:

- `PRODUCTION_EQUATIONS_EXTRACTED.md` — authoritative equation/parameter extract
  (impulse catalogue, spatial stencil, all five derivatives, transport, gates).
- `utd_substrate_sim.py` — the reference simulator, with a `V0_PRODUCTION`
  variant plus V1–V5 retention-law variants.
- `utd_marl_env.py` — a PettingZoo `ParallelEnv` wrapper around the simulator.

Useful properties for research: the model is deterministic given a seed, runs fast
in pure Python, and keeps every intermediate quantity (A, M, D, B, S, transport)
observable — which makes it easy to instrument and re-run.

---

## 3. The learning stack

The learning side is intentionally small and self-contained so it can be swapped
or extended without touching substrate semantics.

- **`MARL_LEARNING/ppo_architecture.py`** — a PPO actor–critic:
  `PPODiscreteActor`, `PPOCritic`, a `RolloutBuffer` with advantage estimation, a
  `PPOAgent` training loop (clipping, entropy, value loss), and checkpoint
  save/load.
- **`MARL_LEARNING/tests/test_ppo_math.py`** — numerical checks on the PPO math
  (probabilities, log-probs, advantages, GAE edge cases, checkpoint round-trip).
- **`MARL_LEARNING/LEARNING_INTERFACE_SPEC.md`** — the environment/agent contract:
  reset/step signatures, observation layout, action set, reward decomposition, RNG
  and reproducibility rules.
- **`MARL_LEARNING/SOURCE_INVENTORY.md`** — what each file does and its status.

### Environment interface (summary)

- Grid: `4×4` chunks, `2` agents (both configurable).
- Action space: `Discrete(6)` — `HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W`.
- Observation: `Box(32,)` — local `[A, M, D, B, S, resource]`, four neighbours,
  and normalised position.
- Reward: `R = 1.0·resource − 0.5·degradation + 0.3·recovery + 0.01·survival`,
  with `degradation = max(0, D_post − D_pre)`.
- Episode: up to 500 steps, with a proper termination/truncation distinction.
- Scripted baselines included: `RandomPolicy`, `ScriptedHarvestPolicy`,
  `GreedyHarvestPolicy`.

Everything is seed-driven, with training and evaluation using separate RNG streams,
so runs can be reproduced and compared fairly.

---

## 4. How the experiments are framed (E1–E4)

`MARL_EXPERIMENT_PROTOCOL.md` lays out four complementary studies of the same
substrate, each probing a different mode of interaction. They are written as
reusable recipes (config, procedure, metrics, interpretation) rather than
one-off runs:

| ID | Theme | Question it opens |
|----|-------|-------------------|
| **E1** | Independent agents | Can agents acquire resources / adapt their behaviour with no coordination at all? |
| **E2** | Cooperation | Can structured division of labour change how the substrate evolves? |
| **E3** | Competition | How does shared, finite substrate behave under competing agents? |
| **E4** | Stigmergy | Does persistent substrate state carry information between agents across time? |

`MARL_EXPERIMENT_DESIGN_REVISION.md` and `MARL_SIMULATOR_FREEZE.md` record the
design refinements and the freeze point used to keep runs comparable.

---

## 5. Research threads in this directory

The question above was opened from several independent angles. Each thread has its
own scripts, reports, and evidence, and is meant to be extendable on its own:

| Directory | Focus |
|-----------|-------|
| `FOUNDATIONAL_SUBSTRATE_INVESTIGATION/` | Baseline behaviour of the substrate alone (autonomous evolution, single disturbance, spatial paths, persistence/recovery, repeated traversal, comparative analysis). |
| `FOUNDATIONAL_DYNAMICAL_MEMORY_EXPERIMENT/` | How memory (M) forms, persists, and decays under controlled inputs. |
| `SUBSTRATE_EVOLUTION_INVESTIGATION/` | Longer-horizon evolution of the substrate and its source/execution map. |
| `UTD_EXISTING_ARCHITECTURE_INVESTIGATION/` | Whether the *existing* architecture already contains an indirect-coordination pathway (workstreams A–E: A/D feedback, S modulation, spatial transport, implementation parity, agent interface). |
| `JAVA_PYTHON_FIDELITY_AUDIT/` | How faithfully the Python simulator matches the Java production implementation (spec, parity matrix, transition equivalence, fidelity decision). |
| `MARL_LEARNING/` | The learning stack and milestone-by-milestone progress (M4–M9), including substrate-mechanism, causal-pathway, and threshold-accessibility studies. |
| `MILESTONE_9/` | A focused study of the memory-mediated cross-agent pathway and its design space. |
| `E1_CAMPAIGN/` | Campaign manifests and summaries for the E-series runs. |
| `FINAL_UTD_MARL_VIABILITY_DECISION/` | A consolidated set of standalone reports (01–06) gathering the evidence collected across the threads. |

Top-level reports (`E1_VALIDITY_REPORT.md`, `E2_COOPERATION_REPORT.md`,
`E4_STIGMERGY_REPORT.md`, `DIFFERENTIAL_VALIDATION_REPORT.md`,
`MARL_*_AUDIT.md`, `MARL_LEARNING_VALIDATION.md`, …) sit alongside these
directories as intermediate write-ups.

Each thread's raw outputs are kept separate from its reports so results can be
re-examined without re-running, and so new experiments can be added without
overwriting earlier ones.

---

## 6. Running the line

The Python stack is used through a dedicated virtual environment:

```bash
source .venv-utd-marl/bin/activate
export PYTHONNOUSERSITE=1
```

Typical entry points:

```python
# Environment
from utd_marl_env import make_utd_env_v0prod_4x4_2agents
env = make_utd_env_v0prod_4x4_2agents(seed=42)

# Learning components
from MARL_LEARNING.ppo_architecture import PPODiscreteActor, PPOCritic, PPOAgent
```

Run the PPO math tests with:

```bash
python -m pytest MARL_LEARNING/tests/test_ppo_math.py
```

---

## 7. Where this could go next

The line is structured so it can be picked up and extended in several directions,
without committing to any single conclusion:

- **Wider learning horizons** — longer training runs, more agents, more seeds, and
  separate baseline comparisons against the scripted policies.
- **Alternative algorithms** — the interface spec is algorithm-agnostic; PPO is
  simply the first implementation, so others (or a centralized-critic CTDE setup)
  can be dropped in.
- **Richer substrates** — the V1–V5 retention-law variants exist precisely so
  different substrate rules can be compared under identical learning conditions.
- **Deeper instrumentation** — the simulator exposes every intermediate quantity,
  which makes attribution, sensitivity, and causal studies straightforward to add.
- **Bridges to production** — the Java/Python fidelity audit is the anchor for
  reasoning about how findings would (or would not) transfer to the live mod.

Because everything is seed-driven, isolated per experiment, and additive, new work
can build on the existing threads without disturbing what is already recorded.

---

## 8. Directory map (quick reference)

```
mathSim/
├── utd_marl_env.py                 # PettingZoo ParallelEnv wrapper
├── utd_substrate_sim.py (simulation_lab/)  # reference substrate simulator
├── PRODUCTION_EQUATIONS_EXTRACTED.md       # equation/parameter extract
├── MARL_EXPERIMENT_PROTOCOL.md     # E1–E4 recipes
├── MARL_LEARNING/                  # PPO stack, tests, interface spec, milestones
├── FOUNDATIONAL_SUBSTRATE_INVESTIGATION/   # substrate-alone behaviour
├── FOUNDATIONAL_DYNAMICAL_MEMORY_EXPERIMENT/
├── SUBSTRATE_EVOLUTION_INVESTIGATION/
├── UTD_EXISTING_ARCHITECTURE_INVESTIGATION/
├── JAVA_PYTHON_FIDELITY_AUDIT/
├── MILESTONE_9/
├── E1_CAMPAIGN/
└── FINAL_UTD_MARL_VIABILITY_DECISION/
```

---

*mathSim is an open exploration line: a substrate model, a learning stack, and a
set of threads that probe whether that substrate can carry coordination. Treat the
material here as a starting point to extend, not a finished result.*

# Agent Interface

Agents are deliberately separate from the environment. The package provides a
minimal protocol and three reference agents for examples/tests; it does not
bundle the historical PPO/linear training code or claim that these simple
agents reproduce historical receivers.

## Protocol

`utd_marl.interfaces.AgentProtocol` and `utd_marl.Agent`:

```python
class Agent:
    def reset(self) -> None: ...
    def act(self, observation: np.ndarray, info: dict | None = None) -> int: ...
    def metadata(self) -> dict: ...
```

- Input observation is the 32-D float32 local observation from the canonical
  environment (or any observation vector for custom environments).
- Output is an integer action in the environment's action space (`0..5` for
  UTD-MARL).
- `reset()` resets per-episode internal state (e.g. RNG or action cursor).
- `metadata()` returns JSON-friendly provenance for logging.

## Bundled agents

### `RandomAgent(seed=0, n_actions=6)`

Uses `numpy.random.RandomState(seed)`, reproducible after `reset()`. Useful for
interface smoke tests only; not a research policy.

### `ScriptedAgent(actions=None, policy=None)`

Either cycles through a fixed integer sequence or calls
`policy(observation, info) -> int`. Reset rewinds the sequence cursor. Useful
for deterministic schedules/tests.

### `RestAgent()`

Always returns `1` (`REST`). Used to keep a companion agent still while another
acts in the transfer example.

## Running a multi-agent episode

```python
from utd_marl import UTDEnvironment, RandomAgent

env = UTDEnvironment("reference", arm="A", grid_size=(8, 8), n_agents=2, max_steps=50)
agents = [RandomAgent(seed=10), RandomAgent(seed=11)]
obs = env.reset()
for agent in agents:
    agent.reset()
while True:
    actions = [a.act(o) for a, o in zip(agents, obs)]
    obs, rewards, dones, info = env.step(actions)
    if all(dones):
        break
```

## What is not provided

- The historical Stage 5/7 PPO/linear/two-head receivers and their training
  checkpoints are not included in this release.
- Stage 5C/5D/5E receiver policies are task-specific linear two-head policies
  documented in historical reports; see `docs/TRAINING_GUIDE.md` and
  `docs/EXTENSION_GUIDE.md` if you need to rebuild a trainer.
- No agent is claimed to possess awareness, memory, cognition, or general
  behavioral agency. Behavior is evaluated strictly through action/reward
  endpoints under frozen protocols.

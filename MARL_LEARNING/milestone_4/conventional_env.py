"""
Conventional MDP Environment for UTD-MARL Comparison
====================================================

Implements the same underlying harvesting task as the UTD V0_PRODUCTION environment
but without persistent substrate dynamics (A, M, D, B, S variables).

Same task structure:
- 2 agents on a 4x4 grid
- 6 actions: HARVEST, REST, MOVE_N/S/E/W
- Resource interaction: harvest when resources available
- Resource regeneration
- Episode duration: 500 steps
- Reward decomposition equivalent to UTD-approved decomposition

Note: This environment deliberately omits UTD's five-variable substrate (A, M, D, B, S)
to provide a direct comparison point for Milestone 4.
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field

# PettingZoo
from pettingzoo import ParallelEnv
from gymnasium import spaces


@dataclass
class ConventionalEnvConfig:
    """Configuration for the conventional MDP environment."""
    # Grid
    grid_size: Tuple[int, int] = (4, 4)           # (width, height) in chunks
    n_agents: int = 2                             # number of agents

    # Episode
    max_steps: int = 500                          # max steps per episode

    # Resource field (separate from substrate)
    initial_resource: float = 100.0               # resource units per chunk
    resource_regen_rate: float = 0.02             # per step
    harvest_yield: float = 10.0                   # base yield per harvest

    # Reward weights (equivalent to UTD-approved decomposition)
    reward_resource: float = 1.0                  # resource obtained
    reward_degradation: float = 0.0               # set to 0 in conventional (no substrate)
    reward_survival: float = 0.01                 # small per-step survival bonus
    reward_recovery: float = 0.0                  # set to 0 in conventional

    # Observation
    include_resource: bool = True                 # include resource in observation
    include_position: bool = True                 # include normalized position

    # Reproducibility
    seed: Optional[int] = None


# ---------------------------------------------------------------------------
# Conventional Parallel Environment
# ---------------------------------------------------------------------------

class ConventionalParallelEnv(ParallelEnv):
    """
    Conventional MDP environment for comparison with UTD-MARL.

    Observation space per agent:
        - Local chunk resource (1)
        - Normalized position (2) [x_norm, y_norm]
        - Total: 3

    Action space per agent:
        Discrete(6): HARVEST=0, REST=1, MOVE_N=2, MOVE_S=3, MOVE_E=4, MOVE_W=5

    Reward decomposition (equivalent to UTD, without substrate):
        R = r_resource × harvest_yield + r_survival
    """

    metadata = {
        "name": "conventional_mdp_v0",
        "render_modes": ["human", "rgb_array"],
        "is_parallelizable": True,
    }

    def __init__(self, config: Optional[ConventionalEnvConfig] = None):
        super().__init__()  # CRITICAL: must call parent init first
        self.config = config or ConventionalEnvConfig()
        self._setup_spaces()
        self._reset_state()

    def _setup_spaces(self):
        """Define observation and action spaces."""
        w, h = self.config.grid_size
        n_agents = self.config.n_agents

        # Agent IDs
        self.possible_agents = [f"agent_{i}" for i in range(n_agents)]

        # Action space: 6 discrete actions
        self._action_spaces = {
            agent: spaces.Discrete(6) for agent in self.possible_agents
        }

        # Observation space
        # Local resource (1) + position (2) = 3
        obs_dim = 1  # local chunk resource
        obs_dim += 2  # normalized position

        self._observation_spaces = {
            agent: spaces.Box(
                low=-np.inf, high=np.inf, shape=(obs_dim,), dtype=np.float32
            ) for agent in self.possible_agents
        }

    def _reset_state(self):
        """Reset all environment state."""
        w, h = self.config.grid_size
        n_agents = self.config.n_agents

        # Grid of chunk states
        self.chunks = np.empty((h, w), dtype=object)
        for y in range(h):
            for x in range(w):
                self.chunks[y, x] = type('Chunk', (), {
                    'resource': self.config.initial_resource,
                    'external_input': 0.0,
                })()

        # Agent state objects (internal)
        self._agent_states = {}
        for i, agent_id in enumerate(self.possible_agents):
            x = (i * w) // self.config.n_agents
            y = h // 2
            self._agent_states[agent_id] = type('_AgentState', (), {
                'agent_id': agent_id,
                'pos': (x, y),
                'last_action': 1,  # REST
                'resources_harvested': 0.0,
            })()

        # Active agent set
        self.active_agents = set(self.possible_agents)
        self.agents = list(self.possible_agents)

        # Episode tracking
        self.current_step = 0
        self.terminations = {a: False for a in self.possible_agents}
        self.truncations = {a: False for a in self.possible_agents}
        self.rewards = {a: 0.0 for a in self.possible_agents}
        self.infos = {a: {} for a in self.possible_agents}

        # RNG setup
        if self.config.seed is not None and isinstance(self.config.seed, int) and self.config.seed >= 0:
            self._root_seed = self.config.seed
        else:
            self._root_seed = None

        base_rng = np.random.default_rng(self._root_seed)
        self._agent_rngs = {}
        self._seed_counter = 0
        if self._root_seed is not None:
            for agent_id in self.possible_agents:
                agent_seed = int(base_rng.integers(2**31, 2**32 - 1))
                self._agent_rngs[agent_id] = np.random.default_rng(agent_seed)
                self._seed_counter += 1
        else:
            base_rng = np.random.default_rng()
            for agent_id in self.possible_agents:
                self._agent_rngs[agent_id] = base_rng
                self._seed_counter += 1

        # Environment-level RNG for internal use
        self.np_random = np.random.default_rng(
            self._root_seed if self._root_seed is not None else np.random.SeedSequence()
        )

    # -----------------------------------------------------------------
    # PettingZoo Required Methods
    # -----------------------------------------------------------------

    def reset(self, seed: Optional[int] = None, options: Optional[dict] = None):
        """Reset environment for new episode."""
        if seed is not None:
            self.config.seed = seed
        self._reset_state()

        # Return observations for all agents
        observations = {agent_id: self._get_obs(self._agent_states[agent_id]) for agent_id in self.agents}
        infos = {agent_id: {} for agent_id in self.agents}

        return observations, infos

    def step(self, actions: Dict[str, int]):
        """Execute one environment step for all agents.

        Per PettingZoo Parallel API: do not process actions from agents that
        have already terminated or been truncated. Return zero-valued observations
        and rewards for such agents.
        """
        # Clear rewards and infos
        self.rewards = {a: 0.0 for a in self.possible_agents}
        self.infos = {a: {} for a in self.possible_agents}

        # Determine which agents are active (not yet terminated or truncated)
        active_mask = {a: not (self.terminations[a] or self.truncations[a])
                       for a in self.possible_agents}

        # Process actions only for active agents
        agent_actions = {}
        for agent_id in self.possible_agents:
            if active_mask[agent_id]:
                if agent_id in actions:
                    agent_actions[agent_id] = actions[agent_id]
                else:
                    agent_actions[agent_id] = 1  # REST
            else:
                # Inactive agent: use REST action, no effect
                agent_actions[agent_id] = 1

        # Update last action for all agent states
        for agent_id in self.possible_agents:
            self._agent_states[agent_id].last_action = agent_actions[agent_id]

        # Resolve movements first (all agents move simultaneously)
        # Only active agents' movements affect the environment
        active_agent_ids = [a for a in self.possible_agents if active_mask[a]]
        self._resolve_movements(agent_actions, active_agent_ids=active_agent_ids)

        # Apply harvest/rest actions (resource tracking)
        # Reward computation is deferred so that regeneration is based on post-transition state
        self._apply_actions_resources(agent_actions, active_mask=active_mask)

        # Regenerate resources
        self._regenerate_resources()

        # Compute rewards after resource changes
        self._compute_rewards(agent_actions, active_mask=active_mask)

        # Check termination conditions
        self._check_terminations()

        # Increment step counter
        self.current_step += 1

        # Build observations: active agents get real observations,
        # inactive/terminated/truncated agents get zero-valued observations
        observations = {}
        for agent_id in self.possible_agents:
            if active_mask[agent_id]:
                observations[agent_id] = self._get_obs(self._agent_states[agent_id])
            else:
                # Zero-valued observation for terminated/truncated agent
                obs_dim = self.observation_space(agent_id).shape[0]
                observations[agent_id] = np.zeros(obs_dim, dtype=np.float32)

        # Remove terminated agents from active set
        self.active_agents = {a for a in self.possible_agents if not self.terminations[a]}

        return observations, self.rewards, self.terminations, self.truncations, self.infos

    def render(self, mode: str = "human"):
        """Render environment state."""
        if mode == "human":
            self._render_human()
        elif mode == "rgb_array":
            return self._render_rgb_array()

    def close(self):
        """Clean up resources."""
        pass

    def observation_space(self, agent: str) -> spaces.Space:
        return self._observation_spaces[agent]

    def action_space(self, agent: str) -> spaces.Space:
        return self._action_spaces[agent]

    # -----------------------------------------------------------------
    # Internal Methods
    # -----------------------------------------------------------------

    def _resolve_movements(self, agent_actions: Dict[str, int],
                           active_agent_ids: Optional[List[str]] = None):
        """Resolve simultaneous movements with collision handling."""
        w, h = self.config.grid_size
        proposed = {}

        # Collect proposed positions (only for active agents)
        all_agent_ids = active_agent_ids if active_agent_ids else self.agents
        for agent_id in all_agent_ids:
            agent = self._agent_states[agent_id]
            action = agent_actions[agent_id]
            if action == 2:  # MOVE_N
                new_x = max(0, min(w - 1, agent.pos[0] - 1))
                new_y = agent.pos[1]
            elif action == 3:  # MOVE_S
                new_x = max(0, min(w - 1, agent.pos[0] + 1))
                new_y = agent.pos[1]
            elif action == 4:  # MOVE_E
                new_x = agent.pos[0]
                new_y = max(0, min(h - 1, agent.pos[1] + 1))
            elif action == 5:  # MOVE_W
                new_x = agent.pos[0]
                new_y = max(0, min(h - 1, agent.pos[1] - 1))
            else:  # REST or HARVEST: stay in place
                new_x, new_y = agent.pos

            proposed[agent_id] = (new_x, new_y)

        # Detect collisions (multiple agents proposing same chunk)
        pos_to_agents = {}
        for aid, pos in proposed.items():
            pos_to_agents.setdefault(pos, []).append(aid)

        # Resolve: agents that collide stay in place
        resolve_agents = active_agent_ids if active_agent_ids else self.agents
        for agent_id in resolve_agents:
            agent = self._agent_states[agent_id]
            new_pos = proposed[agent_id]
            if len(pos_to_agents[new_pos]) == 1:
                agent.pos = new_pos
            # else: collision, agent stays put

    def _apply_actions_resources(self, agent_actions: Dict[str, int],
                                  active_mask: Optional[Dict[str, bool]] = None):
        """Apply HARVEST/REST actions and track resource changes.

        Does NOT compute rewards; reward computation is deferred so that
        regeneration is based on post-transition state.
        """
        w, h = self.config.grid_size
        agents_to_process = active_mask.keys() if active_mask else self.agents

        for agent_id in agents_to_process:
            if active_mask is not None and not active_mask[agent_id]:
                continue
            agent = self._agent_states[agent_id]
            action = agent_actions[agent_id]
            x, y = agent.pos
            chunk = self.chunks[y, x]

            if action == 0:  # HARVEST
                # Harvest resources
                yield_amount = min(self.config.harvest_yield, chunk.resource)
                chunk.resource -= yield_amount
                agent.resources_harvested += yield_amount
                agent.last_action = 0

            elif action == 1:  # REST
                # No harvest, but can recover
                agent.last_action = 1

            # MOVE actions: no direct resource impact (handled via position change)

    def _compute_rewards(self, agent_actions: Dict[str, int],
                          active_mask: Optional[Dict[str, bool]] = None):
        """Compute rewards after resource changes.

        Equivalent to UTD-approved decomposition but without substrate:
            R = r_resource × harvest_yield + r_survival
        """
        reward_resource = self.config.reward_resource
        reward_survival = self.config.reward_survival

        for agent_id in self.possible_agents:
            # Skip reward computation for inactive/terminated agents
            if active_mask is not None and not active_mask[agent_id]:
                self.rewards[agent_id] = 0.0
                self.infos[agent_id] = {}
                continue

            agent = self._agent_states[agent_id]
            action = agent_actions[agent_id]

            # Resource reward: only from HARVEST action
            resource_reward = 0.0
            if action == 0:  # HARVEST
                resource_reward = reward_resource * self.config.harvest_yield

            # Survival bonus (per-step)
            survival_bonus = reward_survival

            # Total reward
            self.rewards[agent_id] = resource_reward + survival_bonus

    def _regenerate_resources(self):
        """Regenerate resources in all chunks."""
        w, h = self.config.grid_size
        for y in range(h):
            for x in range(w):
                chunk = self.chunks[y, x]
                # Resource regeneration (simple rate, no substrate inhibition)
                regen = self.config.resource_regen_rate
                chunk.resource = min(self.config.initial_resource,
                                     chunk.resource + regen)

    def _check_terminations(self):
        """Check episode termination conditions."""
        # Max steps
        if self.current_step >= self.config.max_steps:
            for a in self.possible_agents:
                self.truncations[a] = True

    def _get_obs(self, agent_state) -> np.ndarray:
        """Construct observation for an agent."""
        x, y = agent_state.pos
        w, h = self.config.grid_size
        chunk = self.chunks[y, x]

        obs_parts = []

        # Local chunk resource
        obs_parts.append(np.array([chunk.resource], dtype=np.float32))

        # Normalized position
        obs_parts.append(np.array([x / max(1, w - 1), y / max(1, h - 1)],
                                   dtype=np.float32))

        return np.concatenate(obs_parts).astype(np.float32)

    def _render_human(self):
        """Text-based render."""
        w, h = self.config.grid_size
        print(f"\n=== Step {self.current_step} ===")
        for y in range(h):
            row = ""
            for x in range(w):
                chunk = self.chunks[y, x]
                agent_here = ""
                for agent_id in self.agents:
                    agent = self._agent_states[agent_id]
                    if agent.pos == (x, y):
                        agent_here = f"[{agent_id[6]}]"
                row += f" r={chunk.resource:.0f}{agent_here} "
            print(row)
        print(f"Rewards: {self.rewards}")

    def _render_rgb_array(self) -> np.ndarray:
        """Return RGB array for video recording."""
        w, h = self.config.grid_size
        img = np.zeros((h * 20, w * 20, 3), dtype=np.uint8)

        for y in range(h):
            for x in range(w):
                chunk = self.chunks[y, x]
                # Color by resource (blue)
                b = int(min(255, chunk.resource * 2.55))
                img[y*20:(y+1)*20, x*20:(x+1)*20] = [0, 0, b]

        # Draw agents
        for agent_id in self.agents:
            agent = self._agent_states[agent_id]
            x, y = agent.pos
            img[y*20+5:y*20+15, x*20+5:x*20+15] = [255, 255, 255]

        return img


# ---------------------------------------------------------------------------
# Environment Factory
# ---------------------------------------------------------------------------

def make_conventional_env(config: Optional[ConventionalEnvConfig] = None, **kwargs) -> ConventionalParallelEnv:
    """Factory function to create conventional MDP environment."""
    env = ConventionalParallelEnv(config)
    return env


def make_conventional_env_4x4_2agents(**kwargs) -> ConventionalParallelEnv:
    """Convenience: 4x4 grid, 2 agents, conventional MDP."""
    config = ConventionalEnvConfig(grid_size=(4, 4), n_agents=2, max_steps=500)
    return make_conventional_env(config, **kwargs)


# ---------------------------------------------------------------------------
# Quick Test / Demo
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("Testing Conventional MDP Environment")
    print("=" * 50)

    # Create environment
    env = make_conventional_env_4x4_2agents(seed=42)

    # Check spaces
    for agent in env.possible_agents:
        print(f"Agent: {agent}")
        print(f"  Obs space: {env.observation_space(agent)}")
        print(f"  Act space: {env.action_space(agent)}")

    # Run a few steps with random policies
    policies = {a: lambda obs, ap=env.action_space(a): ap.sample() for a in env.possible_agents}

    obs, infos = env.reset(seed=42)
    print(f"\nInitial obs shape: {obs[env.possible_agents[0]].shape}")

    total_rewards = {a: 0.0 for a in env.possible_agents}

    for step_idx in range(10):
        actions = {a: policies[a](obs[a]) for a in env.possible_agents}
        obs, rewards, terms, truncs, infos = env.step(actions)

        for a in env.possible_agents:
            total_rewards[a] += rewards[a]

        if step_idx % 3 == 0:
            env.render()

        if all(terms.values()) or all(truncs.values()):
            break

    print(f"\nTotal rewards: {total_rewards}")
    print("Test passed!")
    env.close()
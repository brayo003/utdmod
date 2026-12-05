"""
UTD-MARL PettingZoo Environment
================================
Parallel API wrapper around the UTD substrate simulator for multi-agent RL.

Architecture:
  MARL agents (independent policies / MAPPO)
       │
       ▼
  PettingZoo ParallelEnv
       │
       ▼
  Validated UTD headless simulator (utd_substrate_sim.py)
       │
       ▼
  UTD substrate dynamics: A, M, D, B, S + spatial transport
"""

import numpy as np
import math
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from copy import deepcopy

# PettingZoo
from pettingzoo import ParallelEnv
from pettingzoo.utils import wrappers
from gymnasium import spaces

# Local simulator — import with provenance verification
import os
import sys

# Resolve the mathSim directory relative to this file (no hard-coded machine paths)
_file_dir = os.path.dirname(os.path.abspath(__file__))
math_sim_dir = os.path.normpath(os.path.join(_file_dir, os.pardir))

# Insert the mathSim directory as the highest-priority path so the intended
# local utd_substrate_sim is found first, preventing accidental imports from
# another project directory or an installed package.
sys.path.insert(0, math_sim_dir)

# Verify the imported module is the intended local implementation, not a substitute
_simulator_path = os.path.join(math_sim_dir, 'utd_substrate_sim.py')
if not os.path.isfile(_simulator_path):
    raise ImportError(
        f"Could not find utd_substrate_sim.py at: {_simulator_path}. "
        "The expected simulator is not available in the expected location."
    )

# Double-check: ensure the file is not a different project's copy by verifying
# key attribute names exist
def _verify_simulator_integrity():
    """Check that the loaded simulator has the expected production-aligned API."""
    import utd_substrate_sim as _m
    # The production simulator must expose make_params and the V0_PRODUCTION variant
    required_attrs = ['make_params', 'step', 'retention', 'memory_decay_rate',
                      'EXPERIMENTS', 'VARIANTS']
    for attr in required_attrs:
        if not hasattr(_m, attr):
            return False
    # Verify VARIANTS includes V0_PRODUCTION (production-faithful indicator)
    if 'V0_PRODUCTION' not in getattr(_m, 'VARIANTS', []):
        return False
    return True

if not _verify_simulator_integrity():
    raise ImportError(
        f"The file {_simulator_path} does not appear to be the intended "
        "utd_substrate_sim.py implementation."
    )

from utd_substrate_sim import (
    Params, make_params, step, retention, memory_decay_rate,
    EXPERIMENTS, VARIANTS
)

# Record the resolved absolute path of the imported simulator for the experiment manifest
_IMPORTED_SIMULATOR_ABS_PATH = os.path.realpath(_simulator_path)


# ---------------------------------------------------------------------------
# Action Space Definition
# ---------------------------------------------------------------------------

class Action:
    """Discrete actions for UTD agents."""
    HARVEST = 0      # Extract resources, apply substrate disturbance
    REST = 1         # Allow recovery/stabilization processes
    MOVE_N = 2       # Move to north neighbor chunk
    MOVE_S = 3       # Move to south neighbor chunk
    MOVE_E = 4       # Move to east neighbor chunk
    MOVE_W = 5       # Move to west neighbor chunk

    @staticmethod
    def move_actions():
        return [Action.MOVE_N, Action.MOVE_S, Action.MOVE_E, Action.MOVE_W]

    @staticmethod
    def is_move(action: int) -> bool:
        return action in Action.move_actions()

    @staticmethod
    def move_delta(action: int) -> Tuple[int, int]:
        return {
            Action.MOVE_N: (0, -1),
            Action.MOVE_S: (0, 1),
            Action.MOVE_E: (1, 0),
            Action.MOVE_W: (-1, 0),
        }[action]


# ---------------------------------------------------------------------------
# Environment Configuration
# ---------------------------------------------------------------------------

@dataclass
class UTDEnvConfig:
    """Configuration for the UTD-MARL environment."""
    # Grid
    grid_size: Tuple[int, int] = (4, 4)           # (width, height) in chunks
    n_agents: int = 2                             # number of agents

    # Episode
    max_steps: int = 500                          # substrate integration steps per episode
    substrate_ticks_per_step: int = 1             # simulator steps per env step

    # Substrate (use validated variant)
    variant: str = "V0_PRODUCTION"              # V0_PRODUCTION = production substrate;
                                                   # V1-V5 are experimental variants
    impulse_magnitude: float = 0.042              # stone break equivalent

    # Reward weights
    reward_resource: float = 1.0                  # resource obtained
    reward_degradation: float = -0.5              # penalty for environmental degradation
    reward_recovery: float = 0.3                  # bonus for contributing to recovery
    reward_survival: float = 0.01                 # small per-step survival bonus

    # Observation
    obs_radius: int = 1                           # chunks of neighbors to observe
    include_neighbors: bool = True                # include neighbor states in obs
    include_global: bool = False                  # include global summary stats

    # Initial conditions
    init_activation: float = 0.0
    init_memory: float = 0.0
    init_depth: float = 0.0
    init_baseline: float = 0.0
    init_structural: float = 0.0

    # Resource field (separate from substrate)
    initial_resource: float = 100.0               # resource units per chunk
    resource_regen_rate: float = 0.02             # per substrate tick
    harvest_yield: float = 10.0                   # base yield per harvest

    # Termination
    terminate_on_depletion: bool = True           # end if all resources < threshold
    depletion_threshold: float = 1.0

    # Reproducibility
    seed: Optional[int] = None


# ---------------------------------------------------------------------------
# Chunk State
# ---------------------------------------------------------------------------

@dataclass
class ChunkState:
    """Substrate state for one chunk."""
    A: float = 0.0
    M: float = 0.0
    D: float = 0.0
    B: float = 0.0
    S: float = 0.0
    resource: float = 100.0
    external_input: float = 0.0
    # --- Persistent production gate state (Java SubstrateState history auxiliaries) ---
    mem_timer: float = 0.0    # seconds of continuous above-threshold A
    stab_timer: float = 0.0   # seconds of continuous stable A/M/D + low burst
    burst_ewma: float = 0.0   # EWMA of discrete impulse magnitude (τ=5s)

    def to_array(self) -> np.ndarray:
        return np.array([self.A, self.M, self.D, self.B, self.S, self.resource], dtype=np.float32)

    @classmethod
    def from_array(cls, arr: np.ndarray) -> "ChunkState":
        return cls(A=arr[0], M=arr[1], D=arr[2], B=arr[3], S=arr[4], resource=arr[5])


# ---------------------------------------------------------------------------
# Agent State
# ---------------------------------------------------------------------------

@dataclass
class AgentState:
    """Per-agent state."""
    agent_id: str
    pos: Tuple[int, int]                          # (x, y) chunk coordinates
    last_action: int = Action.REST
    cumulative_reward: float = 0.0
    resources_harvested: float = 0.0
    last_yield: float = 0.0                       # actual resource taken by the last HARVEST


# ---------------------------------------------------------------------------
# UTD Parallel Environment
# ---------------------------------------------------------------------------

class UTDParallelEnv(ParallelEnv):
    """
    PettingZoo Parallel Environment for UTD Multi-Agent RL.

    Observation space per agent:
        - Local chunk: [A, M, D, B, S, resource] (6)
        - Neighbor chunks (4 von Neumann): each [A, M, D, B, S, resource] (6×4=24)
        - Agent position: [x_norm, y_norm] (2)
        Total: 32 (with neighbors) or 8 (without)

    Action space per agent:
        Discrete(6): HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W

    Reward:
        R = α×resource_obtained - β×degradation + γ×recovery_contribution + δ×survival
    """

    metadata = {
        "name": "utd_marl_v0",
        "render_modes": ["human", "rgb_array"],
        "is_parallelizable": True,
    }

    def __init__(self, config: Optional[UTDEnvConfig] = None):
        super().__init__()
        self.config = config or UTDEnvConfig()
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
        # Local (6) + 4 neighbors (24) + position (2) = 32
        obs_dim = 6  # local chunk
        if self.config.include_neighbors:
            obs_dim += 6 * 4  # 4 von Neumann neighbors
        obs_dim += 2  # normalized position

        self._observation_spaces = {
            agent: spaces.Box(
                low=-np.inf, high=np.inf, shape=(obs_dim,), dtype=np.float32
            ) for agent in self.possible_agents
        }

    def _reset_state(self):
        """Reset all environment state."""
        w, h = self.config.grid_size

        # Substrate parameters
        self.params = make_params(self.config.variant)

        # Grid of chunk states
        self.chunks = np.empty((h, w), dtype=object)
        for y in range(h):
            for x in range(w):
                self.chunks[y, x] = ChunkState(
                    A=self.config.init_activation,
                    M=self.config.init_memory,
                    D=self.config.init_depth,
                    B=self.config.init_baseline,
                    S=self.config.init_structural,
                    resource=self.config.initial_resource,
                )

        # Agent state objects (internal)
        self._agent_states = {}
        for i, agent_id in enumerate(self.possible_agents):
            x = (i * w) // self.config.n_agents
            y = h // 2
            self._agent_states[agent_id] = AgentState(agent_id=agent_id, pos=(x, y))

        # PettingZoo API: self.agents must be list of agent ID strings
        self.agents = list(self.possible_agents)

        # Active agent set
        self.active_agents = set(self.possible_agents)

        # Episode tracking
        self.current_step = 0
        self.terminations = {a: False for a in self.possible_agents}
        self.truncations = {a: False for a in self.possible_agents}
        self.rewards = {a: 0.0 for a in self.possible_agents}
        self.infos = {a: {} for a in self.possible_agents}

        # RNG setup (using NumPy Generator for reproducible, independent streams)
        # Derive seed from config.seed; if None, use system entropy (non-reproducible)
        if self.config.seed is not None and isinstance(self.config.seed, int) and self.config.seed >= 0:
            self._root_seed = self.config.seed
        else:
            self._root_seed = None

        # Derive independent agent RNG streams from root seed
        self._agent_rngs = {}
        self._seed_counter = 0
        if self._root_seed is not None:
            base_rng = np.random.default_rng(self._root_seed)
            for agent_id in self.possible_agents:
                agent_seed = int(base_rng.integers(2**31, 2**32 - 1))
                self._agent_rngs[agent_id] = np.random.default_rng(agent_seed)
                self._seed_counter += 1
        else:
            # No root seed: all agents share a single unseeded RNG (non-reproducible)
            base_rng = np.random.default_rng()
            for agent_id in self.possible_agents:
                self._agent_rngs[agent_id] = base_rng
                self._seed_counter += 1

        # Environment-level RNG for internal use
        self.np_random = np.random.default_rng(
            self._root_seed if self._root_seed is not None else np.random.SeedSequence()
        )

    # -------------------------------------------------------------------------
    # PettingZoo Required Methods
    # -------------------------------------------------------------------------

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
                    agent_actions[agent_id] = Action.REST
            else:
                # Inactive agent: use REST action, no effect
                agent_actions[agent_id] = Action.REST

        # Update last action for all agent states
        for agent_id in self.possible_agents:
            self._agent_states[agent_id].last_action = agent_actions[agent_id]

        # Resolve movements first (all agents move simultaneously)
        # Only active agents' movements affect the environment
        active_agent_ids = [a for a in self.possible_agents if active_mask[a]]
        self._resolve_movements(agent_actions, active_agent_ids=active_agent_ids)

        # Capture pre-action substrate state for reward computation
        # (will be used to compute state changes after substrate step)
        pre_D = {}
        pre_A = {}
        for agent_id in active_mask:
            if active_mask[agent_id]:
                x, y = self._agent_states[agent_id].pos
                chunk = self.chunks[y, x]
                pre_D[agent_id] = chunk.D
                pre_A[agent_id] = chunk.A

        # Apply harvest/rest actions (resource tracking, external input)
        # Reward components (degradation, recovery) are computed after substrate step
        # to ensure they are based on post-transition state per production semantics.
        self._apply_actions_resources(agent_actions, active_mask=active_mask)

        # Step substrate simulation
        for _ in range(self.config.substrate_ticks_per_step):
            self._step_substrate()

        # Regenerate resources
        self._regenerate_resources()

        # Compute rewards after substrate step using post-transition state
        self._compute_rewards_after_substrate(agent_actions, pre_D, pre_A, active_mask=active_mask)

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

    # -------------------------------------------------------------------------
    # Internal Methods
    # -------------------------------------------------------------------------

    def _resolve_movements(self, agent_actions: Dict[str, int],
                           active_agent_ids: Optional[List[str]] = None):
        """Resolve simultaneous movements with collision handling.
        
        If active_agent_ids is provided, only movements from those agents are
        considered; inactive agents stay in place.
        """
        w, h = self.config.grid_size
        proposed = {}

        # Collect proposed positions (only for active agents)
        all_agent_ids = active_agent_ids if active_agent_ids else self.agents
        for agent_id in all_agent_ids:
            agent = self._agent_states[agent_id]
            action = agent_actions[agent_id]
            if Action.is_move(action):
                dx, dy = Action.move_delta(action)
                new_x = max(0, min(w - 1, agent.pos[0] + dx))
                new_y = max(0, min(h - 1, agent.pos[1] + dy))
                proposed[agent_id] = (new_x, new_y)
            else:
                proposed[agent_id] = agent.pos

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
        """Apply HARVEST/REST actions and track resource/external_input changes.
        
        Does NOT compute rewards; reward computation is deferred to after the
        substrate step so that degradation is based on post-transition state.
        
        If active_mask is provided, only harvest/rest actions from active agents
        are applied; inactive agents' actions are ignored.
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
            agent.last_yield = 0.0  # reset; only a genuine HARVEST sets a non-zero yield

            if action == Action.HARVEST:
                # Harvest resources — yield is bounded by what is actually present
                yield_amount = min(self.config.harvest_yield, chunk.resource)
                chunk.resource -= yield_amount
                agent.resources_harvested += yield_amount
                agent.last_yield = yield_amount

                # Apply substrate impulse (disturbance)
                chunk.external_input += self.config.impulse_magnitude

            elif action == Action.REST:
                # No harvest, but substrate can recover
                # Survival/recovery rewards computed after substrate step
                pass

            # Movement actions have no direct resource impact (handled via position change)

    def _compute_rewards_after_substrate(self, agent_actions: Dict[str, int],
                                          pre_D: Dict[str, float],
                                          pre_A: Dict[str, float],
                                          active_mask: Optional[Dict[str, bool]] = None):
        """Compute rewards after the substrate step using post-transition state.
        
        Degradation is computed as the change in depth (D) caused by the action,
        using a consistent time boundary: D_post - D_pre. This avoids charging
        agents for unrelated historical degradation and ensures the reward
        reflects the actual substrate state change from the current action.
        
        Resource rewards, survival bonuses, and recovery bonuses are also computed
        here with the correct time boundary.
        
        If active_mask is provided, only active agents receive non-zero rewards;
        inactive/terminated agents receive zero reward.
        """
        w, h = self.config.grid_size
        reward_resource = self.config.reward_resource
        reward_degradation = self.config.reward_degradation
        reward_recovery = self.config.reward_recovery
        reward_survival = self.config.reward_survival

        for agent_id in self.possible_agents:
            # Skip reward computation for inactive/terminated agents
            if active_mask is not None and not active_mask[agent_id]:
                self.rewards[agent_id] = 0.0
                self.infos[agent_id] = {}
                continue

            agent = self._agent_states[agent_id]
            action = agent_actions[agent_id]
            x, y = agent.pos
            chunk = self.chunks[y, x]

            # --- Resource reward ---
            # Reward actual resource obtained (per the class contract R = α×resource_obtained),
            # not a flat per-action bonus: harvesting a depleted chunk yields zero.
            resource_reward = 0.0
            if action == Action.HARVEST:
                resource_reward = reward_resource * agent.last_yield

            # --- Degradation penalty (post-transition state) ---
            # Degradation = change in depth caused by the action.
            # Using consistent time boundary: D_after - D_before.
            # pre_D was captured before the substrate step; chunk.D is after.
            delta_D = chunk.D - pre_D.get(agent_id, 0.0)
            # Only charge for positive depth increase (actual degradation)
            degradation = max(0.0, delta_D)
            degradation_penalty = reward_degradation * degradation
            
            # Record degradation components in info for transparency
            self.infos[agent_id]['degradation_delta_D'] = float(delta_D)
            self.infos[agent_id]['degradation'] = float(degradation)

            # --- Survival bonus (per-step) ---
            survival_bonus = reward_survival

            # --- Recovery bonus if substrate is recovering ---
            # Recovery: substrate is in a recovery state when A is low and M is positive
            # This check uses the post-transition state (after substrate step)
            recovery_bonus = 0.0
            if chunk.A < 0.01 and chunk.M > 0.1:
                recovery_bonus = reward_recovery * chunk.M

            # --- Assemble total reward ---
            self.rewards[agent_id] = (
                resource_reward
                + degradation_penalty
                + survival_bonus
                + recovery_bonus
            )

    def _step_substrate(self):
        """Step the UTD substrate simulation for all chunks."""
        w, h = self.config.grid_size

        # Build spatial stencils (need neighbor states)
        # For each chunk, compute incoming transport from neighbors
        incoming_transport = np.zeros((h, w), dtype=np.float32)

        for y in range(h):
            for x in range(w):
                center = self.chunks[y, x]
                transport = self._compute_incoming_transport(x, y, center)
                incoming_transport[y, x] = transport

        # Apply substrate step to each chunk (simultaneous update)
        # Double-buffer: compute all derivatives from pre-step snapshot, then update
        new_chunks = np.empty((h, w), dtype=object)
        for y in range(h):
            for x in range(w):
                chunk = self.chunks[y, x]
                ext = chunk.external_input
                chunk.external_input = 0.0  # reset after consumption

                # Production-faithful integration (ports Java FieldDerivative.computeUnified +
                # SubstrateState.update): sustained-exposure memory gate, S stability+coherence
                # gates, burst EWMA, and transport inside the A-derivative.
                new_chunks[y, x] = self._integrate_chunk(
                    x, y, ext, float(incoming_transport[y, x]), chunk
                )

        self.chunks = new_chunks

    # -------------------------------------------------------------------------
    # Production-faithful substrate integration (Java parity)
    # -------------------------------------------------------------------------

    # Production INTEGRATION_DT_SECONDS: the substrate integrates every 5 ticks.
    DT_SECONDS = 0.25

    def _vn_neighbors(self, x: int, y: int) -> List[ChunkState]:
        """Von Neumann (4) in-bounds neighbours of (x, y)."""
        w, h = self.config.grid_size
        out = []
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h:
                out.append(self.chunks[ny, nx])
        return out

    @staticmethod
    def _laplacian(center_val: float, neighbor_vals: List[float]) -> float:
        """Discrete Laplacian approximation (mean-neighbour minus centre); 0 with no neighbours."""
        if not neighbor_vals:
            return 0.0
        return (sum(neighbor_vals) / len(neighbor_vals)) - center_val

    @staticmethod
    def _ramp_gate(timer_seconds: float, qualify_seconds: float, ramp_seconds: float) -> float:
        """Java SubstrateState.rampGate: 0 until qualification, then linear ramp to 1."""
        if timer_seconds < qualify_seconds:
            return 0.0
        return min(1.0, (timer_seconds - qualify_seconds) / max(1e-6, ramp_seconds))

    def _integrate_chunk(self, x: int, y: int, ext: float,
                         incoming_transport: float, chunk: ChunkState) -> ChunkState:
        """Faithful port of Java FieldDerivative.computeUnified + SubstrateState.update.

        Corrects the prior Python divergences: (1) memory now forms only through a sustained
        above-threshold gate and is weighted by activation-peak strength; (2) elevated S builds
        only under the stability + coherence gates; (3) the deprecated sDecay term is removed;
        (4) burst rate uses a persistent EWMA; (5) transport enters the A-derivative.
        """
        p = self.params
        dt = self.DT_SECONDS

        A, M, D, B, S = chunk.A, chunk.M, chunk.D, chunk.B, chunk.S
        nbrs = self._vn_neighbors(x, y)
        lapA = self._laplacian(A, [n.A for n in nbrs])
        lapM = self._laplacian(M, [n.M for n in nbrs])

        # Coherence gate: 1 / (1 + disorder) from FieldDerivative.computeFieldErosion.
        disorder = 0.0
        if nbrs:
            mean_nA = sum(n.A for n in nbrs) / len(nbrs)
            local_disorder = min(1.0, abs(lapA) + abs(lapM))
            fragmentation = min(1.0, abs(mean_nA - A))
            rapid = min(1.0, abs(lapA))
            disorder = 0.45 * local_disorder + 0.35 * fragmentation + 0.20 * rapid
            disorder = max(0.0, min(1.0, disorder))
        coherence_gate = 1.0 / (1.0 + disorder)

        # Burst EWMA (persistent; tau = 5s, alpha = dt/tau = 0.05).
        impulse = max(0.0, ext)
        alpha = min(1.0, dt / max(1e-6, p.sBurstEwmaTauSeconds))
        burst = chunk.burst_ewma + (impulse - chunk.burst_ewma) * alpha

        # Sustained above-threshold memory qualification (uses pre-step A).
        mem_timer = (chunk.mem_timer + dt) if A >= p.memoryFormationThreshold else 0.0
        memory_gate = self._ramp_gate(mem_timer, p.memoryQualificationSeconds,
                                      p.memoryFormationRampSeconds)

        # S stability gate: continuous stable A/M/D with low burst.
        stable = (p.sStableActivationMin <= A <= p.sStableActivationMax
                  and M >= p.sStableMemoryMin
                  and D >= p.sStableDepthMin
                  and burst < p.sBurstRateThreshold)
        stab_timer = (chunk.stab_timer + dt) if stable else 0.0
        stability_gate = self._ramp_gate(stab_timer, p.sStabilityQualificationSeconds,
                                         p.sStabilityRampSeconds)

        # ---- A ----
        eff_ext = ext * (1.0 - p.sResistanceRho * S)
        mS = M / (1.0 + M)
        dS_ = D / (1.0 + D)
        bS = B / (1.0 + B)
        susceptibility = 0.15 + 0.35 * mS + 0.20 * dS_ + 0.20 * bS
        input_drive = eff_ext * susceptibility
        depth_mod = min(1.0, D / (D + p.v3FieldDepthEffectK)) if D > 0 else 0.0
        transport_term = incoming_transport * p.transportGain
        transport_term *= (1.0 - A / (1.0 + A))               # A-sink modifier
        transport_term *= (1.0 + p.v3DepthTransportGain * depth_mod)  # depth scaling
        transport_drive = transport_term + 0.35 * p.v3DepthTransportGain * lapA
        response_gain = 0.70 + 0.20 * mS + 0.15 * dS_
        dissipation = (0.015 + 0.025 * mS + 0.020 * dS_) * A + 0.04 * A * A
        dA = response_gain * input_drive + 0.75 * transport_drive - dissipation

        # ---- M ----
        activation_drive = max(0.0, A - p.memoryFormationThreshold)
        if activation_drive > 0.0:
            depth_mod_m = 1.0 + p.memoryDepthRetentionGain * min(1.0, D / (1.0 + D))
            norm_drive = activation_drive / (1.0 + activation_drive)
            formation_base = p.memoryFormationGain * norm_drive * depth_mod_m
        else:
            formation_base = 0.0
        peak_strength = max(0.0, -lapA) / (0.1 + abs(lapA))
        formation = formation_base * (0.30 + 0.70 * peak_strength) * memory_gate
        saturation = (1.0 - M / max(1e-9, p.memoryMaximum)) * formation
        activity_ff = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, A)))
        decay_shape = 0.3 + 0.7 * (1.0 - (M / max(1e-9, p.memoryMaximum)) ** 2)
        forgetting = -0.4 * memory_decay_rate(D, p) * M * activity_ff * decay_shape
        act_gate_m = A / (1.0 + A)
        anti_diffusion = -0.15 * p.memoryFormationGain * act_gate_m * lapM
        diffusion_m = 0.25 * p.memoryDiffusionGain * lapM
        dM = saturation + forgetting + anti_diffusion + diffusion_m

        # ---- D ---- (reference equations; unchanged by this correction)
        act_gate = A / (1.0 + A)
        mem_gate = M / (1.0 + M)
        dyn_dmax = p.depthMaximum + p.depthCapacityFromMemory * mem_gate
        growth_f = max(0.0, 1.0 - D / max(1e-9, dyn_dmax))
        organization = 0.75
        depth_growth = organization * act_gate * (p.v3FieldDepthGain + p.depthGrowthGain) * growth_f
        base_pers = 0.2 * act_gate + 0.8 * mem_gate
        coupling_d = (0.04 * act_gate * growth_f
                      + 0.02 * mem_gate * act_gate * growth_f
                      - p.depthSelfDamping * D
                      + 0.01 * bS * base_pers * growth_f)
        dD = coupling_d + depth_growth - p.depthDecay * D

        # ---- B ----
        coupling_in = 0.05 * act_gate + 0.02 * mS + 0.01 * dS_
        if p.variant == "V0_PRODUCTION":
            resting_org_gate = min(1.0, (mS + dS_) * 0.5)
            resting_recovery = p.baselineResting * (1.0 - B) * resting_org_gate
        else:
            resting_recovery = 0.0
        dB = coupling_in - 0.03 * B - p.baselineRelaxation * B + resting_recovery

        # ---- S ---- (production: elevated build gated; deprecated sDecay term removed)
        organisation = min(mS, dS_)
        impulse_excess = max(0.0, impulse - p.sImpulseThreshold)
        impulse_loss = p.sImpulseGain * impulse_excess * impulse_excess
        burst_excess = max(0.0, burst - p.sBurstRateThreshold)
        rate_loss = p.sBurstGain * burst_excess * burst_excess
        organization_build = (p.sBuildGain * organisation * stability_gate
                              * coherence_gate * (1.0 - S))
        recenter = -(S - p.sNeutral) * p.sRecenterRate
        dS = organization_build + recenter - impulse_loss - rate_loss

        def _clamp(v, hi):
            return max(0.0, min(hi, v))

        return ChunkState(
            A=_clamp(A + dA, p.clampMax),
            M=_clamp(M + dM, p.clampMax),
            D=_clamp(D + dD, p.clampMax),
            B=_clamp(B + dB, p.clampMax),
            S=_clamp(S + dS, 1.0),
            resource=chunk.resource,
            external_input=0.0,
            mem_timer=mem_timer,
            stab_timer=stab_timer,
            burst_ewma=burst,
        )

    def _compute_incoming_transport(self, x: int, y: int, center: ChunkState) -> float:
        """
        Compute incoming transport from von Neumann neighbors using the production
        pairwise net flux algorithm (SubstrateTransport.computeIncoming pattern).

        Returns the raw pairwise net flux before A-sink and depth scaling modifiers.
        The A-sink and depth scaling are applied in _step_substrate() per the
        production update ordering.
        """
        w, h = self.config.grid_size
        params = self.params

        A = center.A
        M = center.M
        D = center.D
        B = center.B

        # Production: v3FieldDepthRadius = 0.0 means effectively no spatial spread
        # The mutual radius is min(sourceRadius, destRadius) where each is
        # 1 + floor(v3FieldDepthRadius * depth / (depth + v3FieldDepthEffectK))
        # With v3FieldDepthRadius = 0.0, the radius is 1 (immediate neighbors only)
        max_radius = 1  # production: v3FieldDepthRadius = 0.0

        # Pairwise stimulus terms (matching Java SubstrateTransport.computePairwiseNetFlux)
        neighbor_stim = {}
        local_stim = {}

        for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h:
                neighbor = self.chunks[ny, nx]
                nA, nM, nD, nB = neighbor.A, neighbor.M, neighbor.D, neighbor.B

                # Neighbor stimulus: nA/(1+nA) * (1 + v2MemoryInfluence * nM/(nM + v2MemoryEffectK))
                n_stim = nA / (1.0 + nA) * (1.0 + params.v2MemoryInfluence * nM / (nM + params.v2MemoryEffectK))

                # Local stimulus: A/(1+A) * (1 + v2MemoryInfluence * M/(M + v2MemoryEffectK))
                l_stim = A / (1.0 + A) * (1.0 + params.v2MemoryInfluence * M / (M + params.v2MemoryEffectK))

                # Weight: exponential distance decay
                # v3DistanceDecay > 0: exp(-distance / v3DistanceDecay)
                # v3DistanceDecay = 0: 1 / (1 + distance)
                distance = 1.0  # von Neumann neighbor distance
                if params.v3DistanceDecay > 0:
                    weight = math.exp(-distance / params.v3DistanceDecay)
                else:
                    weight = 1.0 / (1.0 + distance)

                # Gradient boost: 1 + v3DepthGradientGain * (max(0,nC-C) + max(0,C-nC)) * 0.5
                # With single-cell/von Neumann and D comparison between neighbor and center
                grad_boost = 1.0 + params.v3DepthGradientGain * (max(0.0, nD - D) + max(0.0, D - nD)) * 0.5

                # State modifier (production computeTransportModifier logic):
                # localState = A + 0.35*M + 0.20*D + 0.15*B
                # neighborState = nA + 0.35*nM + 0.20*nD + 0.15*nB
                # stateCompatibility = 1 + 0.20 * tanh(neighborState - localState)
                local_energy_val = A + 0.35 * M + 0.20 * D + 0.15 * B
                neighbor_energy_val = nA + 0.35 * nM + 0.20 * nD + 0.15 * nB
                state_compatibility = 1.0 + 0.20 * math.tanh(neighbor_energy_val - local_energy_val)

                # State term: 0.20 + 0.20*localEnergy + 0.20*neighborEnergy + 0.10*stateCompatibility - 0.08*depthFeedback
                # depthFeedback = min(1, D / (D + v3FieldDepthEffectK))
                # Energies use the production saturating form x/(1+x) (bounded [0,1)); the
                # previous exp(...) form diverged from production and was unbounded.
                depth_feedback = min(1.0, D / (D + params.v3FieldDepthEffectK)) if D > 0 else 0.0
                local_energy = local_energy_val / (1.0 + max(0.0, local_energy_val))
                neighbor_energy = neighbor_energy_val / (1.0 + max(0.0, neighbor_energy_val))
                state_term = (0.20
                              + 0.20 * local_energy
                              + 0.20 * neighbor_energy
                              + 0.10 * state_compatibility
                              - 0.08 * depth_feedback)
                state_term = max(0.10, min(1.20, state_term))  # clamp to [0.10, 1.20]

                # Symmetric state modifier
                sym_state_mod = (state_term + state_term) * 0.5  # simplified: both same when using clamped term

                # Conductance: (neighborStim * weight * gradientBoost * symStateModifier
                #              + localStim    * weight * gradientBoost * symStateModifier) / 2
                # = weight * gradientBoost * symStateModifier * (neighborStim + localStim) / 2
                conductance = weight * grad_boost * sym_state_mod * (n_stim + l_stim) * 0.5

                # Flux: conductance * (nA - A)
                flux = conductance * (nA - A)

                neighbor_stim[(dx, dy)] = n_stim
                local_stim[(dx, dy)] = l_stim

                # Accumulate net flux
                # (We'll sum fluxes; the production algorithm notes sum_i F_i ≈ 0 for closed graph)
                if 'total' not in locals():
                    total = 0.0
                total += flux

        # Production note: over a closed loaded graph, sum_i F_i ≈ 0
        # For a finite grid with boundary handling, we return the accumulated flux
        if 'total' in locals():
            return total
        return 0.0

    def _regenerate_resources(self):
        """Regenerate resources in all chunks."""
        w, h = self.config.grid_size
        for y in range(h):
            for x in range(w):
                chunk = self.chunks[y, x]
                # Resource regeneration inhibited by high activation/depth
                inhibition = 1.0 / (1.0 + chunk.A + chunk.D)
                regen = self.config.resource_regen_rate * inhibition
                chunk.resource = min(self.config.initial_resource, chunk.resource + regen)

    def _check_terminations(self):
        """Check episode termination conditions."""
        # Max steps
        if self.current_step >= self.config.max_steps:
            for a in self.possible_agents:
                self.truncations[a] = True
            return

        # Resource depletion
        if self.config.terminate_on_depletion:
            total_resource = sum(c.resource for row in self.chunks for c in row)
            if total_resource < self.config.depletion_threshold:
                for a in self.possible_agents:
                    self.terminations[a] = True

    def _get_obs(self, agent: AgentState) -> np.ndarray:
        """Construct observation for an agent."""
        x, y = agent.pos
        w, h = self.config.grid_size
        chunk = self.chunks[y, x]

        obs_parts = []

        # Local chunk state
        obs_parts.append(chunk.to_array())

        # Neighbor chunks (von Neumann)
        if self.config.include_neighbors:
            for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h:
                    obs_parts.append(self.chunks[ny, nx].to_array())
                else:
                    # Padding for out of bounds
                    obs_parts.append(np.zeros(6, dtype=np.float32))

        # Normalized position
        obs_parts.append(np.array([x / max(1, w - 1), y / max(1, h - 1)], dtype=np.float32))

        return np.concatenate(obs_parts).astype(np.float32)

    def _render_human(self):
        """Text-based render."""
        w, h = self.config.grid_size
        print(f"\n=== Step {self.current_step} ===")
        for y in range(h):
            row = ""
            for x in range(w):
                chunk = self.chunks[y, x]
                # Check if agent here
                agent_here = ""
                for agent_id in self.agents:
                    agent = self._agent_states[agent_id]
                    if agent.pos == (x, y):
                        agent_here = f"[{agent.agent_id[6]}]"
                row += f" ({chunk.A:.2f},{chunk.M:.2f},{chunk.D:.2f},{chunk.resource:.0f}){agent_here} "
            print(row)
        print(f"Rewards: {self.rewards}")

    def _render_rgb_array(self) -> np.ndarray:
        """Return RGB array for video recording."""
        w, h = self.config.grid_size
        img = np.zeros((h * 20, w * 20, 3), dtype=np.uint8)

        for y in range(h):
            for x in range(w):
                chunk = self.chunks[y, x]
                # Color by activation (red), memory (green), depth (blue)
                r = int(min(255, chunk.A * 100))
                g = int(min(255, chunk.M * 100))
                b = int(min(255, chunk.D * 100))
                img[y*20:(y+1)*20, x*20:(x+1)*20] = [r, g, b]

        # Draw agents
        for agent_id in self.agents:
            agent = self._agent_states[agent_id]
            x, y = agent.pos
            img[y*20+5:y*20+15, x*20+5:x*20+15] = [255, 255, 255]

        return img


# ---------------------------------------------------------------------------
# Environment Factory & Wrappers
# ---------------------------------------------------------------------------

def make_utd_env(config: Optional[UTDEnvConfig] = None, **kwargs) -> ParallelEnv:
    """
    Factory function to create UTD-MARL environment.

    For Parallel API, use BaseParallelWrapper subclasses if needed.
    """
    env = UTDParallelEnv(config)
    return env


def make_utd_env_v0prod_4x4_2agents(**kwargs) -> ParallelEnv:
    """Convenience: 4×4 grid, 2 agents, V0_PRODUCTION (production substrate)."""
    config = UTDEnvConfig(
        grid_size=(4, 4),
        n_agents=2,
        variant="V0_PRODUCTION",
        max_steps=500,
    )
    return make_utd_env(config, **kwargs)


def make_utd_env_v0prod_8x8_4agents(**kwargs) -> ParallelEnv:
    """Convenience: 8×8 grid, 4 agents, V0_PRODUCTION (production substrate)."""
    config = UTDEnvConfig(
        grid_size=(8, 8),
        n_agents=4,
        variant="V0_PRODUCTION",
        max_steps=1000,
    )
    return make_utd_env(config, **kwargs)


def make_utd_env_v5_4x4_2agents(**kwargs) -> ParallelEnv:
    """Convenience: 4×4 grid, 2 agents, V5 substrate (experimental variant)."""
    config = UTDEnvConfig(
        grid_size=(4, 4),
        n_agents=2,
        variant="V5",
        max_steps=500,
    )
    return make_utd_env(config, **kwargs)


def make_utd_env_v5_8x8_4agents(**kwargs) -> ParallelEnv:
    """Convenience: 8×8 grid, 4 agents, V5 substrate (experimental variant)."""
    config = UTDEnvConfig(
        grid_size=(8, 8),
        n_agents=4,
        variant="V5",
        max_steps=1000,
    )
    return make_utd_env(config, **kwargs)


# ---------------------------------------------------------------------------
# Baseline Policies (for comparison)
# ---------------------------------------------------------------------------

class RandomPolicy:
    """Random action baseline."""

    def __init__(self, action_space: spaces.Discrete):
        self.action_space = action_space

    def __call__(self, obs: np.ndarray) -> int:
        return self.action_space.sample()


class ScriptedHarvestPolicy:
    """Scripted: harvest when resources available, otherwise rest/move."""

    def __init__(self, action_space: spaces.Discrete):
        self.action_space = action_space

    def __call__(self, obs: np.ndarray) -> int:
        # obs structure: [local(6), neighbors(24), pos(2)]
        local_resource = obs[5]  # resource in local chunk
        if local_resource > 5.0:
            return Action.HARVEST
        # Try to move toward resource
        # Check neighbors (indices 6-29, each 6 values, resource at offset 5)
        best_dir = Action.REST
        best_resource = local_resource
        for i, (dx, dy) in enumerate([(0,-1), (0,1), (-1,0), (1,0)]):
            neighbor_start = 6 + i * 6
            if neighbor_start + 5 < len(obs):
                n_resource = obs[neighbor_start + 5]
                if n_resource > best_resource:
                    best_resource = n_resource
                    best_dir = [Action.MOVE_N, Action.MOVE_S, Action.MOVE_W, Action.MOVE_E][i]
        return best_dir


class GreedyHarvestPolicy:
    """Always harvest if possible."""

    def __init__(self, action_space: spaces.Discrete):
        self.action_space = action_space

    def __call__(self, obs: np.ndarray) -> int:
        local_resource = obs[5]
        return Action.HARVEST if local_resource > 1.0 else Action.REST


# ---------------------------------------------------------------------------
# Quick Test / Demo
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("Testing UTD-MARL PettingZoo Environment")
    print("=" * 50)

    # Create environment
    env = make_utd_env_v5_4x4_2agents(seed=42)

    # Check spaces
    for agent in env.possible_agents:
        print(f"Agent: {agent}")
        print(f"  Obs space: {env.observation_space(agent)}")
        print(f"  Act space: {env.action_space(agent)}")

    # Run a few steps with random policies
    policies = {a: RandomPolicy(env.action_space(a)) for a in env.possible_agents}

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
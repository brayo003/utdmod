"""
Phase 14 simpler-memory comparison arm (NON-PRODUCTION).

This is not a second UTD. It is a deliberately simpler environmental-memory
system: one diffusing, evaporating scalar pheromone field, used both as the
observed memory channel and as the recovery substrate. Grid, resource
regeneration, harvest yield, movement, collision, observation width, reward
coefficients and training budget mirror the production arm as closely as the
substrate allows.

Differences from production, stated explicitly:
  * No activation gate on recovery (pheromone has no A field).
  * No field-depth degradation reward (pheromone has no D field).
  * Recovery is 0.3 * P when P > 0.1.
  * Deposit impulse equals the production impulse magnitude (0.12) so the
    reward scale is comparable, not amplified by a larger pheromone quantum.

The UTD training path never imports this module.
"""
from __future__ import annotations

import importlib.util
import os

import numpy as np

from phase14_env import (
    GRID, OBS_DIM, STEPS, H,
    RESOURCE_OBS, POS_OBS,
    REWARD_RESOURCE, REWARD_RECOVERY, REWARD_SURVIVAL,
)
from faithful_marl_env import (
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DIFFUSION = os.path.join(
    os.path.dirname(_HERE), "comparative_stigmergy", "models", "_diffusion.py")

_spec = importlib.util.spec_from_file_location("phase14_diffusion", _DIFFUSION)
_D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_D)

RHO = 0.05
DIFFUSION = 0.20
DEPOSIT_Q = 0.12          # matches the production impulse magnitude
HARVEST_YIELD = 0.1
REGEN = 0.02
GATE = 0.1
N_ACTIONS = 6


class PheromoneSession:
    """Production-shaped interface over a single scalar pheromone field."""

    production = False

    def __init__(self, *, n_agents: int = 1, obs_mode: str = "full",
                 scramble: bool = False, seed: int = 0, max_steps: int = STEPS,
                 initial_resource: float = 100.0):
        if obs_mode not in ("full", "m_ablation", "resource_only"):
            raise ValueError(obs_mode)
        self.w, self.h = GRID
        self.n_agents = int(n_agents)
        self.max_steps = int(max_steps)
        self.initial_resource = float(initial_resource)
        self.obs_mode = obs_mode
        self.scramble = bool(scramble)
        self.seed = int(seed)
        self.resource = np.zeros((self.h, self.w), dtype=np.float64)
        self.P = np.zeros((self.h, self.w), dtype=np.float64)
        self._pending = np.zeros((self.h, self.w), dtype=np.float64)
        self.pos = []
        self.t = 0
        self._suppress = frozenset()
        self._scr_perm_idx = None
        self._scr_cache = None
        self._scr_cache_t = -1

    # ---------------------------------------------------------------- view control
    def set_view(self, obs_mode: str, scramble: bool) -> None:
        if obs_mode not in ("full", "m_ablation", "resource_only"):
            raise ValueError(obs_mode)
        self.obs_mode = obs_mode
        self.scramble = bool(scramble)

    def set_suppress(self, agents) -> None:
        self._suppress = frozenset(int(a) for a in agents)

    # ---------------------------------------------------------------- lifecycle
    def reset(self, geometry: str, starts):
        starts = [tuple(p) for p in starts]
        if len(starts) != self.n_agents:
            raise ValueError(f"expected {self.n_agents} starts, got {starts}")
        self.resource[:, :] = 0.0
        H.apply_geometry(self, geometry)
        self.P[:] = 0.0
        self._pending[:] = 0.0
        self.pos = starts
        self.t = 0
        self._scr_cache = None
        self._scr_cache_t = -1
        self._scr_perm_idx = None
        return self.observations()

    # ---------------------------------------------------------------- observations
    def _obs_field(self) -> np.ndarray:
        if not (self.scramble and self.obs_mode == "full"):
            return self.P
        if self._scr_cache_t == self.t and self._scr_cache is not None:
            return self._scr_cache
        if self._scr_perm_idx is None:
            rng = np.random.RandomState(self.seed)
            self._scr_perm_idx = rng.permutation(self.P.size)
        self._scr_cache = self.P.flatten()[self._scr_perm_idx].reshape(self.P.shape)
        self._scr_cache_t = self.t
        return self._scr_cache

    def _block(self, field, x: int, y: int) -> np.ndarray:
        if not (0 <= x < self.w and 0 <= y < self.h):
            return np.zeros(6, dtype=np.float32)
        res_norm = float(self.resource[y, x]) / max(1.0, float(self.initial_resource))
        b = np.array([0.0, field[y, x], 0.0, 0.0, 0.0, res_norm], dtype=np.float32)
        if self.obs_mode == "m_ablation":
            b[1] = 0.0
        elif self.obs_mode == "resource_only":
            b[0] = b[1] = b[2] = b[3] = b[4] = 0.0
        return b

    def _obs_single(self, i: int) -> np.ndarray:
        x, y = self.pos[i]
        field = self._obs_field()
        parts = [self._block(field, x, y)]
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            parts.append(self._block(field, x + dx, y + dy))
        parts.append(np.array([x / max(1, self.w - 1), y / max(1, self.h - 1)],
                              dtype=np.float32))
        return np.concatenate(parts).astype(np.float32)

    def observations(self):
        obs = [self._obs_single(i) for i in range(self.n_agents)]
        for o in obs:
            if o.shape != (OBS_DIM,):
                raise AssertionError(f"pheromone observation dim {o.shape}")
        return obs

    def memory_field(self) -> np.ndarray:
        return np.array(self.P, dtype=np.float64, copy=True)

    # ---------------------------------------------------------------- step
    def step(self, actions):
        actions = [int(a) for a in actions]
        if len(actions) != self.n_agents:
            raise ValueError("action count does not match n_agents")
        w, h = self.w, self.h

        # movement (identical clamping and collision rule)
        proposed = {}
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            if a in MOVE_DELTA:
                dx, dy = MOVE_DELTA[a]
                proposed[i] = (max(0, min(w - 1, x + dx)), max(0, min(h - 1, y + dy)))
            else:
                proposed[i] = (x, y)
        counts = {}
        for p in proposed.values():
            counts[p] = counts.get(p, 0) + 1
        for i in range(self.n_agents):
            if counts[proposed[i]] == 1:
                self.pos[i] = proposed[i]

        # harvest + deposit
        pending = np.zeros_like(self.P)
        yields = [0.0] * self.n_agents
        for i, a in enumerate(actions):
            if a == HARVEST:
                x, y = self.pos[i]
                yv = min(HARVEST_YIELD, float(self.resource[y, x]))
                self.resource[y, x] -= yv
                yields[i] = yv
                if i not in self._suppress:
                    pending[y, x] += DEPOSIT_Q

        # evolve pheromone (diffusion + evaporation + deposit)
        self.P = _D.diffuse_evaporate_step(self.P, RHO, DIFFUSION, pending)
        self._pending = pending

        # regenerate resources (uninhibited; production inhibition has no counterpart here)
        np.minimum(self.initial_resource, self.resource + REGEN, out=self.resource)

        rewards = [0.0] * self.n_agents
        records = []
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            p = float(self.P[y, x])
            r_survival = REWARD_SURVIVAL
            r_harvest = REWARD_RESOURCE * yields[i] if a == HARVEST else 0.0
            r_degrade = 0.0
            eligible = p > GATE
            r_recovery = REWARD_RECOVERY * p if eligible else 0.0
            r = r_survival + r_harvest + r_degrade + r_recovery
            rewards[i] = r
            records.append({
                "agent": int(i), "action": int(a), "x": x, "y": y,
                "harvest": float(r_harvest), "degradation": float(r_degrade),
                "recovery": float(r_recovery), "survival": float(r_survival),
                "total": float(r), "yield": float(yields[i]),
                "res_here": float(self.resource[y, x]),
                "M_here": p, "A_here": 0.0,
                "recovery_eligible": bool(eligible),
                "recovery_full": float(r_recovery),
                "self_attributable_recovery": 0.0,
                "M_without_self": None,
            })
        self.t += 1
        done = self.t >= self.max_steps
        return self.observations(), rewards, [done] * self.n_agents, records


def run_comparison(*, updates: int, episodes_per_update: int, gamma: float, lam: float,
                   seed: int, start=(16, 16)) -> dict:
    """Train the simpler-memory arm under the UTD budget and evaluate intact vs zeroed."""
    from ppo_trainer import make_agent, train
    from evaluation import evaluate_view

    session = PheromoneSession(n_agents=1, obs_mode="full", seed=seed, max_steps=STEPS)
    agent = make_agent(obs_dim=OBS_DIM, n_actions=N_ACTIONS, gamma=gamma, lam=lam, seed=seed)
    trained = train(session, agent, updates=updates, episodes_per_update=episodes_per_update,
                    geometry="center_patch", starts=[tuple(start)])
    intact = evaluate_view(session, [agent], "center_patch", [tuple(start)],
                           "full", False, "pheromone_intact")
    zeroed = evaluate_view(session, [agent], "center_patch", [tuple(start)],
                           "resource_only", False, "pheromone_zeroed")
    return {
        "production": False,
        "kind": "single scalar diffusing/evaporating pheromone",
        "parameters": {"rho": RHO, "D": DIFFUSION, "deposit": DEPOSIT_Q,
                       "gate": GATE, "harvest_yield": HARVEST_YIELD,
                       "regen": REGEN, "reward_recovery": REWARD_RECOVERY},
        "history": trained["history"],
        "intact": intact,
        "zeroed_substrate": zeroed,
        "note": (
            "Non-production comparison. Same grid, movement, harvest yield, reward "
            "coefficients, observation width and update budget; recovery has no "
            "activation gate and there is no degradation term."
        ),
    }

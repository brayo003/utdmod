#!/usr/bin/env python3
"""Example 4: wrap the canonical Substrate in a small custom environment."""
from __future__ import annotations

from typing import Any, Dict, Sequence, Tuple

import numpy as np

from utd_marl import RandomAgent, Substrate
from utd_marl.interfaces import EnvironmentProtocol


class ProbeEnvironment:
    """A custom one-agent task: move and probe cells that carry substrate memory.

    This adapter shows the extension point; it does not alter the canonical
    UTD-MARL reward semantics and is not used as historical evidence.
    """

    def __init__(self, seed: int = 0, size: int = 6, max_steps: int = 20):
        self.rng = np.random.RandomState(seed)
        self.size = int(size)
        self.max_steps = int(max_steps)
        self.substrate = Substrate((self.size, self.size), backend="accelerated")
        self.pos = (1, 1)
        self.t = 0
        self.last_obs = np.zeros(6, dtype=np.float32)

    def _obs(self) -> np.ndarray:
        st = self.substrate.get_state(self.pos)
        return np.array([st["activation"], st["memory"], st["fieldDepth"],
                         st["baseline"], st["structuralResistance"],
                         self.pos[0] / max(1, self.size - 1)], dtype=np.float32)

    def reset(self) -> Sequence[np.ndarray]:
        self.substrate.reset()
        self.pos = (1, 1)
        self.t = 0
        self.last_obs = self._obs()
        return [self.last_obs]

    def step(self, actions: Sequence[int]) -> Tuple[Sequence[np.ndarray], Sequence[float], Sequence[bool], Dict[str, Any]]:
        a = int(actions[0]) % 4
        dx, dy = ((1, 0), (-1, 0), (0, 1), (0, -1))[a]
        x = min(self.size - 1, max(0, self.pos[0] + dx))
        y = min(self.size - 1, max(0, self.pos[1] + dy))
        self.pos = (x, y)
        # Probe = deposit small impulse on the current cell, then integrate.
        self.substrate.apply_interaction(self.pos, impulse=0.05, extent=1.0)
        st = self.substrate.get_state(self.pos)
        reward = float(st["memory"])
        self.t += 1
        self.last_obs = self._obs()
        done = self.t >= self.max_steps
        return [self.last_obs], [reward], [done], {"position": self.pos}

    def observe(self) -> Sequence[np.ndarray]:
        return [self.last_obs]

    def get_state(self) -> Dict[str, Any]:
        return {"t": self.t, "position": self.pos, "substrate": self.substrate.get_state(self.pos)}


def main() -> None:
    env = ProbeEnvironment(seed=0)
    assert isinstance(env, EnvironmentProtocol)
    agent = RandomAgent(seed=3, n_actions=4)
    obs = env.reset()
    agent.reset()
    total = 0.0
    while True:
        obs, rewards, dones, info = env.step([agent.act(obs[0])])
        total += float(rewards[0])
        if dones[0]:
            break
    print("custom environment steps:", env.get_state()["t"], "total custom reward:", round(total, 6))
    print("final local observation:", np.round(obs[0], 4).tolist())


if __name__ == "__main__":
    main()

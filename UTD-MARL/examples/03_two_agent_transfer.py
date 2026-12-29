#!/usr/bin/env python3
"""Example 3: scheduled depositor leaves a recoverable trace for a second agent.

This is a small interface demonstration, not a learned-policy result and not a
reproduction of historical Stage 5C/5D/5E campaigns.
"""
from __future__ import annotations

import numpy as np

from utd_marl import RestAgent, UTDEnvironment


def main() -> None:
    env = UTDEnvironment(
        config="reference", arm="A", seed=0,
        grid_size=(6, 6), n_agents=2, max_steps=400,
    )
    env.reset()
    raw = env.unwrapped
    # Advanced-use placement: depositor at (2,2), receiver adjacent at (3,2).
    raw.pos[0] = (2, 2)
    raw.pos[1] = (3, 2)
    raw.t = 0
    # Scheduled depositor harvests; receiver rests and watches its local view.
    for _ in range(200):
        obs, _, _, _ = env.step([0, 1])  # HARVEST, REST
    obs_after_deposit = np.asarray(obs[1], dtype=np.float64)
    # Receiver local blocks: self, N, S, W, E, then position.
    west_block = obs_after_deposit[18:24]
    print("after deposition: depositor cell memory =",
          round(raw.grid.states[(2, 2)].memory, 6),
          "receiver west-neighbour observed memory =", round(float(west_block[1]), 6))

    rest = RestAgent()
    for _ in range(120):
        obs, rewards, dones, _ = env.step([rest.act(obs[0]), rest.act(obs[1])])
        if dones[0]:
            break
    trace = raw.grid.states[(2, 2)]
    eligible = bool(trace.activation < 0.01 and trace.memory > 0.1)
    print("after rest: activation =", round(trace.activation, 6),
          "memory =", round(trace.memory, 6),
          "fieldDepth =", round(trace.fieldDepth, 6))
    print("recovery eligibility rule (A<0.01 & M>0.1):", eligible)
    assert eligible

    snap = env.snapshot()
    obs_before, _, _, _ = env.step([1, 1])
    env.restore(snap)
    obs_after, _, _, _ = env.step([1, 1])
    same = all(np.array_equal(a, b) for a, b in zip(obs_before, obs_after))
    print("environment snapshot replay exact:", same)
    assert same


if __name__ == "__main__":
    main()

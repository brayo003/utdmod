#!/usr/bin/env python3
"""Example 2: run a single-agent episode in the canonical environment."""
from __future__ import annotations

import numpy as np

from utd_marl import RandomAgent, UTDEnvironment


def main() -> None:
    env = UTDEnvironment(
        config="reference", arm="A", seed=0,
        grid_size=(8, 8), n_agents=1, max_steps=24,
    )
    agent = RandomAgent(seed=7)
    obs = env.reset()
    agent.reset()
    total_reward = 0.0
    assert len(obs) == 1 and obs[0].shape == (env.obs_dim,) == (32,)
    for _ in range(env.max_steps):
        action = agent.act(obs[0])
        obs, rewards, dones, info = env.step([action])
        total_reward += float(rewards[0])
        if dones[0]:
            break
    state = env.get_state()
    print("profile:", state["profile"], "arm:", state["arm"], "backend:", state["backend"])
    print("steps:", state["t"], "observation_dim:", env.obs_dim, "actions:", env.n_actions)
    print("episode total reward:", round(total_reward, 6))
    print("final position:", state["positions"][0])
    expected_shape = (state["grid_size"][1], state["grid_size"][0])
    assert np.asarray(state["resource"]).shape == expected_shape


if __name__ == "__main__":
    main()

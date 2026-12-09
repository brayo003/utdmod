"""
faithful_marl_env.py
====================

Isolated MARL environment for Phase 4 (learned exploitation of environmental memory).

ALL substrate dynamics are delegated to `java_faithful_substrate` (the port proven
bit-identical to the Java production core: max |Δ| = 0.0 across four scenarios). This env
therefore runs on zero-divergence physics. It CONTROLS the surrounding harness (actions,
observation, reward) to mirror `utd_marl_env.UTDParallelEnv` semantics:

  obs   : local [A,M,D,B,S,resource] + 4 von-Neumann neighbours + normalised position = 32
  act   : Discrete(6) = HARVEST, REST, MOVE_N/S/E/W
  reward: R = resource_reward·yield  +  reward_degradation·max(0,ΔD)
              + reward_survival  +  reward_recovery·M·[A<0.01 ∧ M>0.1]

The reward structure is NOT modified (per the experimental protocol). Only the OBSERVATION
is masked between conditions, so any behavioural difference is attributable to information,
not to a changed objective.

Observation modes:
  full           : all 32 features
  m_ablation     : the M entry of every chunk block is zeroed (keeps A,D,B,S,resource)
  resource_only  : all substrate entries zeroed; only resource + position remain
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from java_faithful_substrate import Grid, JParams  # noqa: E402

# Actions (identical encoding to utd_marl_env.Action)
HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W = 0, 1, 2, 3, 4, 5
N_ACTIONS = 6
MOVE_DELTA = {MOVE_N: (0, -1), MOVE_S: (0, 1), MOVE_E: (1, 0), MOVE_W: (-1, 0)}

OBS_MODES = ("full", "m_ablation", "resource_only")


class FaithfulMARLEnv:
    def __init__(self, grid_size=(4, 4), n_agents=2, max_steps=500,
                 impulse_magnitude=0.037, reward_resource=1.0, reward_degradation=-0.5,
                 reward_recovery=0.3, reward_survival=0.01,
                 initial_resource=100.0, resource_regen_rate=0.02, harvest_yield=10.0,
                 obs_mode="full", seed=0):
        assert obs_mode in OBS_MODES, obs_mode
        self.w, self.h = grid_size
        self.n_agents = n_agents
        self.max_steps = max_steps
        self.impulse_magnitude = impulse_magnitude
        self.reward_resource = reward_resource
        self.reward_degradation = reward_degradation
        self.reward_recovery = reward_recovery
        self.reward_survival = reward_survival
        self.initial_resource = initial_resource
        self.resource_regen_rate = resource_regen_rate
        self.harvest_yield = harvest_yield
        self.obs_mode = obs_mode
        self.seed = seed
        self.p = JParams()
        self.obs_dim = 6 + 6 * 4 + 2  # 32
        self.n_actions = N_ACTIONS
        # Non-invasive instrumentation: per-step reward decomposition (read-only side channel;
        # does NOT alter any returned reward, so Phase-4 results stay bit-reproducible).
        self.last_records = []
        self.reset()

    # ------------------------------------------------------------------
    def reset(self):
        coords = [(x, z) for x in range(self.w) for z in range(self.h)]
        self.grid = Grid(coords, self.p)
        self.resource = np.full((self.h, self.w), float(self.initial_resource), dtype=np.float64)
        self.pos = []
        for i in range(self.n_agents):
            x = (i * self.w) // max(1, self.n_agents)
            if x >= self.w:
                x = self.w - 1
            self.pos.append((x, self.h // 2))
        self.t = 0
        return self._obs_all()

    # ------------------------------------------------------------------
    def step(self, actions):
        w, h = self.w, self.h

        # 1) Resolve simultaneous movements (collision -> stay put).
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

        # 2) Harvest: deplete resource, accumulate substrate impulse + extent.
        ext, ext_blocks = {}, {}
        yields = [0.0] * self.n_agents
        for i, a in enumerate(actions):
            if a == HARVEST:
                x, y = self.pos[i]
                yv = min(self.harvest_yield, float(self.resource[y, x]))
                self.resource[y, x] -= yv
                yields[i] = yv
                ext[(x, y)] = ext.get((x, y), 0.0) + self.impulse_magnitude
                ext_blocks[(x, y)] = ext_blocks.get((x, y), 0.0) + 1.0

        # 3) Capture pre-step D for the degradation term.
        pre_D = []
        for i in range(self.n_agents):
            x, y = self.pos[i]
            pre_D.append(self.grid.states[(x, y)].fieldDepth)

        # 4) Integrate substrate via the zero-divergence port.
        self.grid.integrate(lambda p: ext.get(p, 0.0),
                           lambda p: ext_blocks.get(p, 0.0))

        # 5) Regenerate resources (inhibited by activation/depth).
        for yy in range(h):
            for xx in range(w):
                st = self.grid.states[(xx, yy)]
                inh = 1.0 / (1.0 + st.activation + st.fieldDepth)
                self.resource[yy, xx] = min(
                    self.initial_resource,
                    self.resource[yy, xx] + self.resource_regen_rate * inh)

        # 6) Rewards (production structure, unchanged across conditions).
        rewards = [0.0] * self.n_agents
        records = []
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            st = self.grid.states[(x, y)]
            r_survival = self.reward_survival
            r_harvest = self.reward_resource * yields[i] if a == HARVEST else 0.0
            r_degrade = self.reward_degradation * max(0.0, st.fieldDepth - pre_D[i])
            eligible = (st.activation < 0.01 and st.memory > 0.1)
            r_recovery = self.reward_recovery * st.memory if eligible else 0.0
            r = r_survival + r_harvest + r_degrade + r_recovery
            rewards[i] = r
            records.append({
                "agent": i, "action": int(a), "x": x, "y": y,
                "harvest": float(r_harvest), "degradation": float(r_degrade),
                "recovery": float(r_recovery), "survival": float(r_survival),
                "total": float(r), "yield": float(yields[i]),
                "res_here": float(self.resource[y, x]),
                "M_here": float(st.memory), "A_here": float(st.activation),
                "recovery_eligible": bool(eligible),
            })
        self.last_records = records

        self.t += 1
        done = self.t >= self.max_steps
        return self._obs_all(), rewards, [done] * self.n_agents, {}

    # ------------------------------------------------------------------
    def _block(self, x, y):
        st = self.grid.states[(x, y)]
        # Normalise resource to [0,1] so it is commensurate with the substrate fields;
        # raw resource (~100) otherwise dominates the network's first layer and saturates it.
        res_norm = float(self.resource[y, x]) / max(1.0, float(self.initial_resource))
        b = np.array([st.activation, st.memory, st.fieldDepth, st.baseline,
                      st.structuralResistance, res_norm], dtype=np.float32)
        if self.obs_mode == "m_ablation":
            b[1] = 0.0
        elif self.obs_mode == "resource_only":
            b[0] = b[1] = b[2] = b[3] = b[4] = 0.0
        return b

    def _obs_single(self, i):
        x, y = self.pos[i]
        parts = [self._block(x, y)]
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.w and 0 <= ny < self.h:
                parts.append(self._block(nx, ny))
            else:
                parts.append(np.zeros(6, dtype=np.float32))
        parts.append(np.array([x / max(1, self.w - 1), y / max(1, self.h - 1)], dtype=np.float32))
        return np.concatenate(parts).astype(np.float32)

    def _obs_all(self):
        return [self._obs_single(i) for i in range(self.n_agents)]

    def local_memory(self, i):
        x, y = self.pos[i]
        return self.grid.states[(x, y)].memory

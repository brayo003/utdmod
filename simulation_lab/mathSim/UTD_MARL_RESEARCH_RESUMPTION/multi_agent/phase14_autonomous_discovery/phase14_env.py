"""
Phase 14 production-environment adapter.

The learning loop calls the frozen SCE / Phase 12 BASELINE environment.
Substrate equations, harvest yield, regeneration, reward coefficients and the
observation layout are not redefined here. Observation ablations use the
existing modes (`full`, `m_ablation`, `resource_only`) and the existing
M-observation scramble flag.
"""
from __future__ import annotations

import importlib.util
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_MA = os.path.dirname(_HERE)
_RES = os.path.dirname(_MA)
_P12 = os.path.join(_MA, "phase12_substrate_economics")
_P12D = os.path.join(_MA, "phase12d_mutual_viability")
_PPO = os.path.join(
    _MA, "comparative_stigmergy", "phase12b_forensic_audit", "ppo_repair")
_DIFFUSION = os.path.join(
    _MA, "comparative_stigmergy", "models", "_diffusion.py")

for _p in (_P12, _PPO, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p12_common as P  # noqa: E402  (activates the production backend)
import sce_env as SE  # noqa: E402
from faithful_marl_env import (  # noqa: E402
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)

_spec = importlib.util.spec_from_file_location("phase12d_harness", os.path.join(_P12D, "harness.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)

STEPS = int(P.STEPS)
GRID = tuple(P.GRID)
OBS_DIM = int(P.OBS_DIM)
N_ACTIONS = 6
DWELL_REFERENCE = 500
M_OBS = (1, 7, 13, 19, 25)
SUBSTRATE_OBS = tuple(i for block in range(5) for i in range(6 * block, 6 * block + 5))
RESOURCE_OBS = tuple(6 * block + 5 for block in range(5))
POS_OBS = (30, 31)

# Registered production coefficients (read from the Phase 12 constants, not copied as a new reward).
REWARD_RESOURCE = float(P.REWARD_RESOURCE)
REWARD_RECOVERY = float(P.REWARD_RECOVERY)
REWARD_SURVIVAL = float(P.REWARD_SURVIVAL)
REWARD_DEGRADATION = float(P.REWARD_DEGRADATION)

GAMMA_GRID = (0.99, 0.995, 0.997, 0.999, 0.9995)
LAMBDA_GRID = (0.95, 0.99, 0.995, 0.997, 0.999, 1.0)
CREDIT_GEOMETRIES = ("center_patch", "uniform")
TRAIN_GEOMETRY = "center_patch"
HELD_OUT_GEOMETRIES = ("wide_patch", "two_patches", "scarce_patch")
SINGLE_START = ((16, 16),)
GAIN_EPS = 0.01
# A delayed reward 500 steps away must keep at least this fraction of its value
# for the discount to be meaningfully fitted to the real delay.
RETENTION_FLOOR = 0.05

ACTIONS = {
    "HARVEST": HARVEST,
    "REST": REST,
    "MOVE_N": MOVE_N,
    "MOVE_S": MOVE_S,
    "MOVE_E": MOVE_E,
    "MOVE_W": MOVE_W,
}


def layout_starts(geometry: str):
    """Phase 12D homes. Two distinct cells, no forced co-occupancy."""
    layout = H.layout_for(geometry)
    return layout, [tuple(p) for p in layout["homes"]]


class ProductionSession:
    """One frozen BASELINE environment. `reset` reapplies a resource layout and starts.

    `obs_mode` and `scramble_m_obs` are read on every observation, so an evaluation
    can remove or permute the M channel without rebuilding the substrate.
    """

    def __init__(self, *, n_agents: int = 1, obs_mode: str = "full",
                 scramble: bool = False, seed: int = 0, max_steps: int = STEPS,
                 initial_resource: float = P.INITIAL_RESOURCE,
                 suppress=()):
        if obs_mode not in ("full", "m_ablation", "resource_only"):
            raise ValueError(obs_mode)
        self.n_agents = int(n_agents)
        self.max_steps = int(max_steps)
        self.initial_resource = float(initial_resource)
        self.obs_mode = obs_mode
        self.scramble = bool(scramble)
        self.env = SE.make_sce_env(
            "BASELINE",
            seed=int(seed),
            obs_mode=obs_mode,
            scramble_m_obs=bool(scramble),
            suppress_agents=tuple(suppress),
            coupling=True,
            n_agents=self.n_agents,
            max_steps=self.max_steps,
        )
        self.geometry = None
        self.starts = None

    def set_view(self, obs_mode: str, scramble: bool) -> None:
        """Change what the policy is allowed to see. Does not touch the substrate."""
        if obs_mode not in ("full", "m_ablation", "resource_only"):
            raise ValueError(obs_mode)
        self.obs_mode = obs_mode
        self.scramble = bool(scramble)
        self.env.obs_mode = obs_mode
        self.env.scramble_m_obs = bool(scramble)

    def set_suppress(self, agents) -> None:
        """Withhold deposition impulses for the listed agents. Physics code is unchanged."""
        self.env._suppress = frozenset(int(a) for a in agents)

    def reset(self, geometry: str, starts):
        starts = [tuple(p) for p in starts]
        if len(starts) != self.n_agents:
            raise ValueError(f"expected {self.n_agents} starts, got {starts}")
        self.env.initial_resource = self.initial_resource
        self.env.reset()
        self.set_view(self.obs_mode, self.scramble)
        info = H.apply_geometry(self.env, geometry)
        self.env.pos = list(starts)
        self.geometry = geometry
        self.starts = starts
        self.layout_info = {
            "name": info["name"],
            "initial_resource": float(self.initial_resource),
            "support_cells": int(len(info["support"])),
        }
        return self.observations()

    def observations(self):
        obs = [np.array(o, dtype=np.float32, copy=True) for o in self.env._obs_all()]
        for o in obs:
            if o.shape != (OBS_DIM,):
                raise AssertionError(f"observation dim {o.shape}, expected {(OBS_DIM,)}")
        return obs

    def step(self, actions):
        actions = [int(a) for a in actions]
        if len(actions) != self.n_agents:
            raise ValueError("action count does not match n_agents")
        obs, rewards, dones, _ = self.env.step(actions)
        records = list(self.env.last_records)
        for rec, reward in zip(records, rewards):
            parts = (float(rec["harvest"]) + float(rec["degradation"])
                     + float(rec["recovery"]) + float(rec["survival"]))
            if abs(parts - float(rec["total"])) > 1e-5:
                raise AssertionError("reward components do not sum to the record total")
            if abs(float(rec["total"]) - float(reward)) > 1e-5:
                raise AssertionError("environment reward does not match the record total")
        done = bool(dones[0])
        if any(bool(d) != done for d in dones):
            raise AssertionError("agents disagree on episode termination")
        obs = [np.array(o, dtype=np.float32, copy=True) for o in obs]
        return obs, [float(r) for r in rewards], done, records

    def memory_field(self) -> np.ndarray:
        return np.array(self.env.real_M_field(), dtype=np.float64, copy=True)


def behaviour_metrics(records) -> dict:
    """Summarise one agent's recorded steps. `records` is a list of env record dicts."""
    harvest_steps = rest_steps = move_steps = 0
    total = harvest = recovery = survival = degradation = 0.0
    eligible = 0
    deposited = set()
    returned = 0
    own_recovery = 0.0
    away_since_deposit = False
    seen_deposit = False
    longest_stay = 0
    stay = 0
    prev = None
    for rec in records:
        action = int(rec["action"])
        cell = (int(rec["x"]), int(rec["y"]))
        total += float(rec["total"])
        harvest += float(rec["harvest"])
        recovery += float(rec["recovery"])
        survival += float(rec["survival"])
        degradation += float(rec["degradation"])
        if rec.get("recovery_eligible"):
            eligible += 1
        if action == HARVEST:
            harvest_steps += 1
        elif action == REST:
            rest_steps += 1
        elif action in MOVE_DELTA:
            move_steps += 1
        if float(rec["yield"]) > 0.0:
            deposited.add(cell)
            seen_deposit = True
        if prev is not None and cell != prev:
            away_since_deposit = seen_deposit
            stay = 0
        if action in MOVE_DELTA:
            stay = 0
        else:
            stay += 1
            longest_stay = max(longest_stay, stay)
        if away_since_deposit and cell in deposited and float(rec["recovery"]) > 0.0:
            returned += 1
            own_recovery += float(rec["recovery"])
        prev = cell
    return {
        "steps": int(len(records)),
        "total": float(total),
        "harvest": float(harvest),
        "recovery": float(recovery),
        "survival": float(survival),
        "degradation": float(degradation),
        "harvest_steps": int(harvest_steps),
        "rest_steps": int(rest_steps),
        "move_steps": int(move_steps),
        "eligible_steps": int(eligible),
        "deposit_cells": int(len(deposited)),
        "return_recovery_steps": int(returned),
        "recovery_on_return": float(own_recovery),
        "longest_nonmove_run": int(longest_stay),
    }


def partner_recovery_split(records_by_agent) -> dict:
    """Split recovery into own-deposit and partner-deposit components.

    A cell counts as deposited once an agent has taken a positive yield there.
    Recovery on a later visit is own if this agent deposited the cell, and
    partner-only if only the other agent did.
    """
    n = len(records_by_agent)
    deposited = [set() for _ in range(n)]
    steps = len(records_by_agent[0])
    own = [0.0] * n
    partner = [0.0] * n
    neither = [0.0] * n
    for t in range(steps):
        cells = []
        for i in range(n):
            rec = records_by_agent[i][t]
            cells.append((int(rec["x"]), int(rec["y"])))
            if float(rec["yield"]) > 0.0:
                deposited[i].add(cells[-1])
        for i in range(n):
            rec = records_by_agent[i][t]
            cell = cells[i]
            amount = float(rec["recovery"])
            if amount <= 0.0:
                continue
            mine = cell in deposited[i]
            theirs = any(cell in deposited[j] for j in range(n) if j != i)
            if mine:
                own[i] += amount
            elif theirs:
                partner[i] += amount
            else:
                neither[i] += amount
    return {
        "own_deposit_recovery": [float(x) for x in own],
        "partner_only_recovery": [float(x) for x in partner],
        "unattributed_recovery": [float(x) for x in neither],
    }

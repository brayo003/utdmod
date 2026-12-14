"""
environment/comparative_environment.py
======================================
The comparative environment: ONE harness, four substrate backends, two tiers
(check.txt §6-§7, as corrected by decision #1).

Tier 1 "common"  (primary substrate comparison)
-----------------------------------------------
  * identical movement / collision / harvesting / resource distribution and regeneration RULES;
  * NEUTRAL resource regeneration -- independent of substrate fields;
  * IDENTICAL common task reward for A/B/C/D;
  * each substrate keeps its own deposition / evolution / observation dynamics.
  Consequence (and a tested invariant): the task state (positions + resource) evolves
  IDENTICALLY across A/B/C/D for a fixed action sequence -- only the OBSERVATION differs.

Tier 2 "utd_native"  (UTD as an integrated architecture; UTD only)
-----------------------------------------------------------------
  * preserves the production resource-regeneration inhibition  inh = 1/(1 + A + D);
  * preserves the production substrate integration + reward semantics;
  * optional W2 "successional fertility" coupling (kappa_cap, kappa_regen, M_ref, input).
  Results from this tier MUST NOT be merged into the Tier-1 ranking.

The step order mirrors `FaithfulMARLEnv.step` exactly so that, for Model C in Tier-2 with no
coupling, this env is bit-identical to the frozen harness (tests/test_utd_parity.py).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

import cstig_common as C
from substrate_interface import Substrate
from utd_adapter import UTDSubstrate
from virtual_pheromone import VirtualPheromone
from environmental_stigmergy import EnvironmentalStigmergy
from no_substrate import NoSubstrate
from reward_adapter import common_task_reward, utd_native_reward
import observation_adapter as OA

MODELS = ("A", "B", "C", "D")
TIERS = ("common", "utd_native")
COUPLING_INPUTS = ("real", "zero", "shuffle", "uniform")


def make_substrate(model: str, *, variant: str = "A1_constant",
                   backend: str = "reference") -> Substrate:
    if model == "A":
        return VirtualPheromone(variant=variant)
    if model == "B":
        return EnvironmentalStigmergy()
    if model == "C":
        return UTDSubstrate(backend=backend)
    if model == "D":
        return NoSubstrate()
    raise ValueError(f"unknown model {model!r}; expected {MODELS}")


class ComparativeEnv:
    def __init__(self, model: str, *, tier: str = "common",
                 grid_size: Tuple[int, int] = C.GRID, n_agents: int = 2,
                 max_steps: int = C.STEPS, impulse_magnitude: float = C.IMPULSE,
                 resource_regen_rate: float = C.REGEN, harvest_yield: float = C.HARVEST_YIELD,
                 initial_resource: float = C.INITIAL_RESOURCE, seed: int = 0,
                 reward_survival: float = C.REWARD_SURVIVAL,
                 reward_resource: float = C.REWARD_RESOURCE,
                 reward_degradation: float = C.REWARD_DEGRADATION,
                 reward_recovery: float = C.REWARD_RECOVERY,
                 w2_coupling: bool = False, kappa_cap: float = 0.0, kappa_regen: float = 0.0,
                 M_ref: float = 0.05, coupling_input: str = "real",
                 coupling_shuffle_seed: int = 1,
                 variant: str = "A1_constant", backend: str = "reference",
                 substrate: Optional[Substrate] = None):
        assert model in MODELS, model
        assert tier in TIERS, tier
        assert coupling_input in COUPLING_INPUTS, coupling_input
        if tier == "utd_native":
            assert model == "C", "Tier-2 (utd_native) is UTD-only"
        self.model = model
        self.tier = tier
        self.w, self.h = int(grid_size[0]), int(grid_size[1])
        self.n_agents = int(n_agents)
        self.max_steps = int(max_steps)
        self.impulse_magnitude = float(impulse_magnitude)
        self.resource_regen_rate = float(resource_regen_rate)
        self.harvest_yield = float(harvest_yield)
        self.initial_resource = float(initial_resource)
        self.seed = int(seed)
        self.reward_survival = float(reward_survival)
        self.reward_resource = float(reward_resource)
        self.reward_degradation = float(reward_degradation)
        self.reward_recovery = float(reward_recovery)
        self.w2_coupling = bool(w2_coupling)
        self.kappa_cap = float(kappa_cap)
        self.kappa_regen = float(kappa_regen)
        self.M_ref = float(M_ref)
        self.coupling_input = coupling_input
        self.coupling_shuffle_seed = int(coupling_shuffle_seed)
        self._perm_idx = None
        self.substrate = substrate if substrate is not None else make_substrate(
            model, variant=variant, backend=backend)
        self._grid_size = (self.w, self.h)
        self.last_records: List[dict] = []
        self.reset()

    # ------------------------------------------------------------------ properties
    @property
    def coupling_active(self) -> bool:
        return self.tier == "utd_native" and self.w2_coupling

    # ------------------------------------------------------------------ lifecycle
    def reset(self):
        self.substrate.reset(seed=self.seed, grid_size=(self.w, self.h))
        self.resource = np.full((self.h, self.w), float(self.initial_resource), dtype=np.float64)
        self.pos: List[Tuple[int, int]] = []
        for i in range(self.n_agents):
            x = (i * self.w) // max(1, self.n_agents)
            if x >= self.w:
                x = self.w - 1
            self.pos.append((x, self.h // 2))
        self.t = 0
        return self.observe_all()

    # ------------------------------------------------------------------ coupling field
    def _coupling_m_eff(self) -> np.ndarray:
        real = self.substrate.memory_field()          # (H, W) float64
        if self.coupling_input == "real":
            return real
        if self.coupling_input == "zero":
            return np.zeros_like(real)
        if self.coupling_input == "uniform":
            return np.full_like(real, float(real.mean()))
        if self._perm_idx is None:
            rng = np.random.RandomState(self.coupling_shuffle_seed)
            self._perm_idx = rng.permutation(real.size)
        return real.flatten()[self._perm_idx].reshape(real.shape)

    # ------------------------------------------------------------------ step
    def step(self, actions: Sequence[int]):
        w, h = self.w, self.h

        # 1) simultaneous movement (collision -> stay put).           [identical to production]
        proposed: Dict[int, Tuple[int, int]] = {}
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            if a in C.MOVE_DELTA:
                dx, dy = C.MOVE_DELTA[a]
                proposed[i] = (max(0, min(w - 1, x + dx)), max(0, min(h - 1, y + dy)))
            else:
                proposed[i] = (x, y)
        counts: Dict[Tuple[int, int], int] = {}
        for p in proposed.values():
            counts[p] = counts.get(p, 0) + 1
        for i in range(self.n_agents):
            if counts[proposed[i]] == 1:
                self.pos[i] = proposed[i]

        # 2) harvest: deplete resource; route the action to the substrate.
        yields = [0.0] * self.n_agents
        for i, a in enumerate(actions):
            if a == C.HARVEST:
                x, y = self.pos[i]
                yv = min(self.harvest_yield, float(self.resource[y, x]))
                self.resource[y, x] -= yv
                yields[i] = yv
            self.substrate.deposit(i, self.pos[i], int(a), yields[i])

        # 3) capture pre-step field depth (Tier-2 reward only).
        pre_D: Optional[List[float]] = None
        if self.tier == "utd_native":
            pre_D = [self.substrate.value(x, y, "fieldDepth") for (x, y) in self.pos]

        # 4) integrate the substrate (one tick).
        self.substrate.evolve()

        # 5) regenerate resources.
        if self.tier == "common":
            # NEUTRAL: independent of substrate fields.
            for yy in range(h):
                for xx in range(w):
                    self.resource[yy, xx] = min(
                        self.initial_resource,
                        self.resource[yy, xx] + self.resource_regen_rate)
        else:
            if self.coupling_active:
                gg = C.g_saturating(self._coupling_m_eff(), self.M_ref)
                cap_boost = 1.0 + self.kappa_cap * gg
                regen_boost = 1.0 + self.kappa_regen * gg
                for yy in range(h):
                    for xx in range(w):
                        a_here, d_here = self.substrate.inhibition_fields(xx, yy)
                        inh = 1.0 / (1.0 + a_here + d_here)
                        cap = self.initial_resource * cap_boost[yy, xx]
                        add = self.resource_regen_rate * inh * regen_boost[yy, xx]
                        self.resource[yy, xx] = min(cap, self.resource[yy, xx] + add)
            else:
                for yy in range(h):
                    for xx in range(w):
                        a_here, d_here = self.substrate.inhibition_fields(xx, yy)
                        inh = 1.0 / (1.0 + a_here + d_here)
                        self.resource[yy, xx] = min(
                            self.initial_resource,
                            self.resource[yy, xx] + self.resource_regen_rate * inh)

        # 6) rewards.
        rewards = [0.0] * self.n_agents
        records = []
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            if self.tier == "common":
                r = common_task_reward(action=int(a), harvest_value=yields[i],
                                       reward_survival=self.reward_survival,
                                       reward_resource=self.reward_resource)
                records.append({"agent": i, "action": int(a), "x": x, "y": y,
                                "harvest": self.reward_resource * yields[i] if a == C.HARVEST else 0.0,
                                "degradation": 0.0, "recovery": 0.0,
                                "survival": self.reward_survival, "total": float(r),
                                "yield": float(yields[i])})
            else:
                d = utd_native_reward(
                    action=int(a), harvest_value=yields[i],
                    field_depth_post=self.substrate.value(x, y, "fieldDepth"),
                    field_depth_pre=pre_D[i],
                    activation_post=self.substrate.value(x, y, "activation"),
                    memory_post=self.substrate.value(x, y, "memory"),
                    reward_survival=self.reward_survival, reward_resource=self.reward_resource,
                    reward_degradation=self.reward_degradation,
                    reward_recovery=self.reward_recovery,
                    gate_a=C.GATE_A, gate_m=C.GATE_M)
                r = d["total"]
                records.append({"agent": i, "action": int(a), "x": x, "y": y,
                                "harvest": d["harvest"], "degradation": d["degradation"],
                                "recovery": d["recovery"], "survival": d["survival"],
                                "total": float(r), "yield": float(yields[i]),
                                "recovery_eligible": d["recovery_eligible"]})
            rewards[i] = r
        self.last_records = records

        self.t += 1
        done = self.t >= self.max_steps
        return self.observe_all(), rewards, [done] * self.n_agents, {}

    # ------------------------------------------------------------------ observation
    def observe(self, i: int, mode: str = "cc") -> np.ndarray:
        if mode == "cc":
            return OA.cc_observe(self, i)
        if mode == "native":
            return OA.native_observe(self, i)
        raise ValueError(mode)

    def observe_all(self, mode: str = "cc") -> List[np.ndarray]:
        return [self.observe(i, mode) for i in range(self.n_agents)]

    # ------------------------------------------------------------------ snapshot
    def snapshot(self) -> dict:
        return {"t": self.t,
                "pos": [list(p) for p in self.pos],
                "resource": self.resource.tolist()}

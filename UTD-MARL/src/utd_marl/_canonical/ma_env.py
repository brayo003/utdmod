"""
multi_agent/ma_env.py
=====================
Two-agent shared-substrate environment for the UTD-MARL **multi-agent milestone**
(Stage B, deliverable B1).

READ-ONLY w.r.t. every frozen source.  This module only SUBCLASSES the frozen
`phase8_stage3_env.Stage3Env` (which itself subclasses the zero-divergence
`faithful_marl_env.FaithfulMARLEnv`).  It never edits the substrate equations,
the numerical parameters, the threading configuration, the reward, the impulse
interface, or `java_faithful_substrate`.

What Stage3Env already gives us for free
----------------------------------------
* `n_agents = 2` with a SINGLE shared substrate integrated once per step
  (both agents' impulses accumulated into one `ext` map -> one `integrate`).
* A documented W2 "successional fertility" task coupling (M -> resource capacity /
  regen) that is bit-identical to the reference when off, and that exposes
  `coupling_input in {"real","zero","shuffle","uniform"}`.

Arms (see diagnostics/MULTI_AGENT_DESIGN.md §4)
----------------------------------------------
    A  shared full UTD              -> substrate_mode="shared", coupling_input="real"
    B  private substrates           -> substrate_mode="private" (one AccelGrid per agent)
    C  shared spatially scrambled   -> substrate_mode="shared", coupling_input="shuffle"
    D  sender-contribution removed  -> substrate_mode="shared", suppress_agents=(sender,)

FIDELITY CONTRACT
-----------------
With `substrate_mode="shared"`, no suppression, no shadow, and
`memory_coupling="off"`, `MATwoAgentEnv.step` is required to reproduce
`FaithfulMARLEnv.step` **bit-for-bit** (verified by `ma_verify.py`, Stage B3).

PROVISIONAL (finalised in B4)
-----------------------------
Private-substrate resource bookkeeping (which field drives resource inhibition /
the W2 coupling when two grids exist) and the Arm-D shadow (D1) observation
substitution are **provisional**: the mechanics are implemented here so the arm
is runnable and structurally testable, but their exact coupled semantics are
registered and calibrated in Stage B4.  These paths are NOT used by the B3
fidelity gate (which exercises the shared, coupling-off path only).
"""

from __future__ import annotations

import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

# ---------------------------------------------------------------------------- paths
_HERE = os.path.dirname(os.path.abspath(__file__))
_RES = os.path.dirname(_HERE)                                   # UTD_MARL_RESEARCH_RESUMPTION
_CAL = os.path.join(_RES, "UTD_STAGE_C_CALIBRATION", "scripts")
_CAL_ML = os.path.join(_CAL, "MARL_LEARNING")
_RES_SCRIPTS = os.path.join(_RES, "scripts")
_ACC = os.path.join(_RES, "accelerated_backend")

# Insert most-general-last so that _CAL wins resolution for `faithful_marl_env` /
# `java_faithful_substrate` (both directories ship byte-identical copies; the
# frozen harness resolves them from _CAL, so we match it exactly).
for _p in (_ACC, _CAL_ML, _RES_SCRIPTS, _CAL):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Import order matters: resolve `faithful_marl_env` (and the module-global `Grid`
# that `activate()` rebinds) BEFORE importing the phase8/ sham subclasses.
from faithful_marl_env import (  # noqa: E402
    FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)
from accelerated_substrate import AccelGrid  # noqa: E402
from phase8_stage3_env import Stage3Env, g_saturating  # noqa: E402

N_ACTIONS = 6
OBS_DIM = 6 + 6 * 4 + 2  # self + 4 von-Neumann neighbours + normalised position = 32
POS = Tuple[int, int]

# The five observation-block substrate fields, in order (A, M, D, B, S).
OBS_FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance")

# Arm -> configuration (see MULTI_AGENT_DESIGN.md §4).
ARM_SPECS = {
    "A": {"substrate_mode": "shared", "coupling_input": "real", "suppress_agents": ()},
    "B": {"substrate_mode": "private", "coupling_input": "real", "suppress_agents": ()},
    "C": {"substrate_mode": "shared", "coupling_input": "shuffle", "suppress_agents": ()},
    "D": {"substrate_mode": "shared", "coupling_input": "real", "suppress_agents": (0,)},
}


class MATwoAgentEnv(Stage3Env):
    """Two-agent shared/private substrate env.  Default == frozen reference."""

    def __init__(self, *args,
                 substrate_mode: str = "shared",
                 suppress_agents: Sequence[int] = (),
                 shadow_sender: bool = False,
                 **kwargs):
        assert substrate_mode in ("shared", "private"), substrate_mode
        self.substrate_mode = substrate_mode
        self._suppress = frozenset(int(a) for a in suppress_agents)
        self.shadow_sender = bool(shadow_sender)
        self._private_grids: Optional[List[AccelGrid]] = None
        self._shadow_grid: Optional[AccelGrid] = None
        super().__init__(*args, **kwargs)

    # ------------------------------------------------------------------ lifecycle
    def reset(self):
        self._private_grids = None
        self._shadow_grid = None
        return super().reset()

    # ------------------------------------------------------------------ grid access
    def _grid_for(self, i: int) -> AccelGrid:
        if self.substrate_mode == "private":
            if self._private_grids is None:
                self._materialize_private_grids()
            return self._private_grids[i]
        return self.grid

    def _materialize_private_grids(self) -> None:
        """Clone the current (restored) grid into one independent grid per agent."""
        coords = list(self.grid.coords)
        p = self.grid.p
        self._private_grids = [
            AccelGrid.from_states(coords, p, {k: v.copy() for k, v in self.grid.states.items()})
            for _ in range(self.n_agents)
        ]

    # ------------------------------------------------------------------ observation
    def _block_on(self, grid: AccelGrid, x: int, y: int) -> np.ndarray:
        st = grid.states[(x, y)]
        res_norm = float(self.resource[y, x]) / max(1.0, float(self.initial_resource))
        b = np.array([st.activation, st.memory, st.fieldDepth, st.baseline,
                      st.structuralResistance, res_norm], dtype=np.float32)
        if self.obs_mode == "m_ablation":
            b[1] = 0.0
        elif self.obs_mode == "resource_only":
            b[0] = b[1] = b[2] = b[3] = b[4] = 0.0
        return b

    def _obs_single(self, i: int) -> np.ndarray:
        g = self._grid_for(i)
        x, y = self.pos[i]
        parts = [self._block_on(g, x, y)]
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.w and 0 <= ny < self.h:
                parts.append(self._block_on(g, nx, ny))
            else:
                parts.append(np.zeros(6, dtype=np.float32))
        parts.append(np.array([x / max(1, self.w - 1), y / max(1, self.h - 1)],
                              dtype=np.float32))
        return np.concatenate(parts).astype(np.float32)

    # ------------------------------------------------------------------ coupling field
    def _coupling_m_eff(self) -> np.ndarray:
        """M_eff delivered to the W2 coupling.  Shared: as Stage3Env. Private: grid mean."""
        if self.substrate_mode != "private":
            return self.coupling_M_field()
        grids = self._private_grids or []
        if not grids:
            return np.zeros((self.h, self.w), dtype=np.float64)
        stacked = np.stack([
            np.array([[g.states[(x, y)].memory for x in range(self.w)]
                      for y in range(self.h)], dtype=np.float64)
            for g in grids], axis=0)
        real = stacked.mean(axis=0)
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

    def _regeneration_state(self, x: int, y: int) -> Tuple[float, float]:
        """(activation, fieldDepth) driving resource inhibition. Shared: as Stage3Env."""
        if self.substrate_mode != "private":
            st = self.grid.states[(x, y)]
            return float(st.activation), float(st.fieldDepth)
        a = np.mean([g.states[(x, y)].activation for g in self._private_grids])
        d = np.mean([g.states[(x, y)].fieldDepth for g in self._private_grids])
        return float(a), float(d)

    # ------------------------------------------------------------------ step
    def step(self, actions: Sequence[int]):
        w, h = self.w, self.h

        # 1) simultaneous movement (collision -> stay put).        [identical to base]
        proposed = {}
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            if a in MOVE_DELTA:
                dx, dy = MOVE_DELTA[a]
                proposed[i] = (max(0, min(w - 1, x + dx)), max(0, min(h - 1, y + dy)))
            else:
                proposed[i] = (x, y)
        counts: Dict[POS, int] = {}
        for p in proposed.values():
            counts[p] = counts.get(p, 0) + 1
        for i in range(self.n_agents):
            if counts[proposed[i]] == 1:
                self.pos[i] = proposed[i]

        # 2) harvest: deplete resource, accumulate per-agent impulse. [routing]
        ext: List[Dict[POS, float]] = [{} for _ in range(self.n_agents)]
        imp: List[Dict[POS, float]] = [{} for _ in range(self.n_agents)]
        yields = [0.0] * self.n_agents
        for i, a in enumerate(actions):
            if a == HARVEST:
                x, y = self.pos[i]
                yv = min(self.harvest_yield, float(self.resource[y, x]))
                self.resource[y, x] -= yv
                yields[i] = yv
                if i not in self._suppress:            # Arm D2: withhold sender impulse
                    ext[i][(x, y)] = ext[i].get((x, y), 0.0) + self.impulse_magnitude
                    imp[i][(x, y)] = imp[i].get((x, y), 0.0) + 1.0

        # 3) capture pre-step D per agent.                          [routing]
        pre_D = []
        for i in range(self.n_agents):
            g = self._grid_for(i)
            x, y = self.pos[i]
            pre_D.append(g.states[(x, y)].fieldDepth)

        # 4) integrate substrate (shared: once; private: per agent). [routing]
        if self.substrate_mode == "private":
            if self._private_grids is None:
                self._materialize_private_grids()
            for i in range(self.n_agents):
                g = self._private_grids[i]
                ei, ii = ext[i], imp[i]
                g.integrate(lambda p, ei=ei: ei.get(p, 0.0),
                            lambda p, ii=ii: ii.get(p, 0.0))
        else:
            E: Dict[POS, float] = {}
            B: Dict[POS, float] = {}
            for i in range(self.n_agents):
                if i in self._suppress:
                    continue
                for k, v in ext[i].items():
                    E[k] = E.get(k, 0.0) + v
                for k, v in imp[i].items():
                    B[k] = B.get(k, 0.0) + v
            self.grid.integrate(lambda p: E.get(p, 0.0), lambda p: B.get(p, 0.0))
            self._integrate_shadow(ext[0])

        # 5) regenerate resources, with optional W2 coupling.       [identical to base]
        if self.coupling_active:
            m_eff = self._coupling_m_eff()
            gg = g_saturating(m_eff, self.coupling_M_ref)
            cap_boost = 1.0 + self.coupling_kappa_cap * gg
            regen_boost = 1.0 + self.coupling_kappa_regen * gg
        else:
            cap_boost = np.ones((h, w))
            regen_boost = np.ones((h, w))
        for yy in range(h):
            for xx in range(w):
                a_here, d_here = self._regeneration_state(xx, yy)
                inh = 1.0 / (1.0 + a_here + d_here)
                cap = self.initial_resource * cap_boost[yy, xx]
                add = self.resource_regen_rate * inh * regen_boost[yy, xx]
                self.resource[yy, xx] = min(cap, self.resource[yy, xx] + add)

        # 6) rewards (production structure, unchanged across arms). [routing]
        rewards = [0.0] * self.n_agents
        records = []
        for i, a in enumerate(actions):
            g = self._grid_for(i)
            x, y = self.pos[i]
            st = g.states[(x, y)]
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

    # ------------------------------------------------------------------ Arm D1 (shadow)
    def _integrate_shadow(self, sender_ext: Dict[POS, float]) -> None:
        """Maintain a shadow substrate that receives ONLY the sender's impulses (D1)."""
        if not self.shadow_sender:
            return
        if self._shadow_grid is None:
            self._shadow_grid = AccelGrid.from_states(
                list(self.grid.coords), self.grid.p,
                {k: v.copy() for k, v in self.grid.states.items()})
        self._shadow_grid.integrate(lambda p: sender_ext.get(p, 0.0), lambda p: 0.0)

    def sender_residual_m(self) -> Optional[np.ndarray]:
        """shared M minus sender-only shadow M, per cell (None if shadow disabled)."""
        if self._shadow_grid is None:
            return None
        shared = np.array([[self.grid.states[(x, y)].memory for x in range(self.w)]
                           for y in range(self.h)], dtype=np.float64)
        shadow = np.array([[self._shadow_grid.states[(x, y)].memory for x in range(self.w)]
                           for y in range(self.h)], dtype=np.float64)
        return shared - shadow


# ============================================================================
# factory
# ============================================================================
def make_ma_env(arm: str, seed: int = 0,
                grid_size=(32, 32), n_agents: int = 2, max_steps: int = 800,
                impulse_magnitude: float = 0.12, resource_regen_rate: float = 0.02,
                harvest_yield: float = 0.1,
                coupling: bool = True, kappa_cap: float = 0.0, kappa_regen: float = 0.0,
                M_ref: float = 0.05, shadow_sender: bool = False,
                obs_mode: str = "full",
                suppress_agents: Optional[Sequence[int]] = None) -> MATwoAgentEnv:
    """Construct the two-agent env for a multi-agent arm (A/B/C/D).

    `coupling=False` (or kappa_cap=kappa_regen=0.0) reproduces the reference task.
    Kappa values are CALIBRATED in Stage B4; defaults here are OFF.

    `suppress_agents` overrides the arm's default (used by the runner to withhold the
    *actual sender's* impulse under role reversal for Arm D).  When None, the arm's
    registered suppression (ARM_SPECS) is used.
    """
    assert arm in ARM_SPECS, f"unknown arm {arm!r}; expected one of {sorted(ARM_SPECS)}"
    spec = ARM_SPECS[arm]
    suppress = spec["suppress_agents"] if suppress_agents is None else tuple(suppress_agents)
    return MATwoAgentEnv(
        grid_size=grid_size, n_agents=n_agents, max_steps=max_steps,
        impulse_magnitude=impulse_magnitude, resource_regen_rate=resource_regen_rate,
        harvest_yield=harvest_yield, obs_mode=obs_mode, seed=seed,
        substrate_mode=spec["substrate_mode"],
        suppress_agents=suppress,
        shadow_sender=shadow_sender,
        memory_coupling=("succession_fertility" if coupling else "off"),
        coupling_kappa_cap=kappa_cap, coupling_kappa_regen=kappa_regen, coupling_M_ref=M_ref,
        coupling_input=spec["coupling_input"],
    )

"""
phase8_interaction_env.py
=========================

PHASE 8 — configurable agent↔substrate INTERACTION layer (Stage 2).

This is a SUBCLASS of the frozen zero-divergence `FaithfulMARLEnv`. It NEVER touches the
substrate equations (all field dynamics still go through `java_faithful_substrate.Grid.integrate`).
It only exposes the interaction-model knobs specified in PHASE8_TWO_WORKSTREAM_DESIGN_SPEC.md:

  dwell_mode        : "baseline" | "travel_cost" | "renewable_site"
                      travel_cost      -> subtract `move_cost` from an agent's reward when it moves
                      renewable_site   -> designated cells regenerate `renewable_rate` per step WHILE OCCUPIED
  move_cost         : float >= 0                       (default 0.0  => baseline)
  renewable_fraction: float in [0,1]                   (default 0.0  => baseline)
  renewable_rate    : float >= 0                       (default 0.0  => baseline)

  impulse_mode      : "baseline" | "yield_proportional" | "sustained_accrual"
                      baseline           -> impulse_magnitude (0.037) unconditionally on HARVEST
                      yield_proportional -> impulse_per_yield * extracted_yield (0 when depleted)
                      sustained_accrual  -> impulse_magnitude * min(cap, 1 + accrual * consecutive_harvests)
  impulse_per_yield : float (default = impulse_magnitude / harvest_yield)
  impulse_accrual   : float >= 0                       (default 0.0)
  impulse_cap       : float (default 4.0)

  memory_coupling   : "off" (Stage 2 ONLY — W2 succession fertility is NOT implemented here)

INVARIANT: with every knob at its default, `Phase8Env.step` reproduces `FaithfulMARLEnv.step`
bit-for-bit (verified by `verify_baseline_equivalence()`). The production reward TERMS
(harvest / degradation / survival / recovery) are unchanged; the single optional addition is
`-move_cost` per actual movement (a travel COST, not a bonus).
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import (  # noqa: E402
    FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)

_MOVES = ((MOVE_N, (0, -1)), (MOVE_S, (0, 1)), (MOVE_E, (1, 0)), (MOVE_W, (-1, 0)))


def _renewable_cells(w: int, h: int, fraction: float):
    """Deterministic selection of renewable cells (stable across processes)."""
    coords = [(x, y) for x in range(w) for y in range(h)]
    if fraction <= 0.0:
        return set()
    order = sorted(coords, key=lambda c: (c[0] * 2654435761 + c[1] * 40503) % (2 ** 32))
    k = max(1, int(round(fraction * len(coords))))
    return set(order[:k])


class Phase8Env(FaithfulMARLEnv):
    def __init__(self, *args,
                 dwell_mode: str = "baseline", move_cost: float = 0.0,
                 renewable_fraction: float = 0.0, renewable_rate: float = 0.0,
                 impulse_mode: str = "baseline", impulse_per_yield: float | None = None,
                 impulse_accrual: float = 0.0, impulse_cap: float = 4.0,
                 memory_coupling: str = "off", **kwargs):
        super().__init__(*args, **kwargs)
        self.dwell_mode = dwell_mode
        self.move_cost = float(move_cost)
        self.renewable_fraction = float(renewable_fraction)
        self.renewable_rate = float(renewable_rate)
        self.impulse_mode = impulse_mode
        self.impulse_per_yield = (float(impulse_per_yield) if impulse_per_yield is not None
                                  else self.impulse_magnitude / max(1e-9, self.harvest_yield))
        self.impulse_accrual = float(impulse_accrual)
        self.impulse_cap = float(impulse_cap)
        self.memory_coupling = memory_coupling  # Stage 2: always "off"
        assert memory_coupling == "off", "Stage 2 forbids W2 coupling"
        self.renewable_cells = _renewable_cells(self.w, self.h, self.renewable_fraction)
        self._streak = [0] * self.n_agents          # consecutive HARVESTs at the same cell
        self._last_cell = [None] * self.n_agents

    # ------------------------------------------------------------------
    def _impulse_for(self, i: int, yv: float) -> float:
        if self.impulse_mode == "yield_proportional":
            return self.impulse_per_yield * yv
        if self.impulse_mode == "sustained_accrual":
            k = min(self.impulse_cap, 1.0 + self.impulse_accrual * self._streak[i])
            return self.impulse_magnitude * k
        return self.impulse_magnitude

    # ------------------------------------------------------------------
    def step(self, actions):
        w, h = self.w, self.h

        # 1) Resolve simultaneous movements (collision -> stay put).  [identical to base]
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
        moved = [False] * self.n_agents
        for i in range(self.n_agents):
            if counts[proposed[i]] == 1:
                if proposed[i] != self.pos[i]:
                    moved[i] = True
                self.pos[i] = proposed[i]

        # 2) Harvest: deplete resource, accumulate substrate impulse + extent.
        ext, ext_blocks = {}, {}
        yields = [0.0] * self.n_agents
        for i, a in enumerate(actions):
            if a == HARVEST:
                x, y = self.pos[i]
                if self._last_cell[i] == (x, y):
                    self._streak[i] += 1
                else:
                    self._streak[i] = 1
                self._last_cell[i] = (x, y)
                yv = min(self.harvest_yield, float(self.resource[y, x]))
                self.resource[y, x] -= yv
                yields[i] = yv
                ext[(x, y)] = ext.get((x, y), 0.0) + self._impulse_for(i, yv)
                ext_blocks[(x, y)] = ext_blocks.get((x, y), 0.0) + 1.0
            else:
                self._streak[i] = 0
                self._last_cell[i] = None

        # 3) Capture pre-step D for the degradation term.  [identical to base]
        pre_D = []
        for i in range(self.n_agents):
            x, y = self.pos[i]
            pre_D.append(self.grid.states[(x, y)].fieldDepth)

        # 4) Integrate substrate via the zero-divergence port.  [identical to base]
        self.grid.integrate(lambda p: ext.get(p, 0.0),
                            lambda p: ext_blocks.get(p, 0.0))

        # 5) Regenerate resources (inhibited by activation/depth) [+ optional renewable flow].
        occupied = set(self.pos)
        renewable = (self.dwell_mode == "renewable_site")
        for yy in range(h):
            for xx in range(w):
                st = self.grid.states[(xx, yy)]
                inh = 1.0 / (1.0 + st.activation + st.fieldDepth)
                add = self.resource_regen_rate * inh
                if renewable and (xx, yy) in self.renewable_cells and (xx, yy) in occupied:
                    add += self.renewable_rate
                self.resource[yy, xx] = min(self.initial_resource, self.resource[yy, xx] + add)

        # 6) Rewards (production terms unchanged; optional -move_cost travel term).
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
            r_move = -self.move_cost if moved[i] else 0.0
            r = r_survival + r_harvest + r_degrade + r_recovery + r_move
            rewards[i] = r
            records.append({
                "agent": i, "action": int(a), "x": x, "y": y,
                "harvest": float(r_harvest), "degradation": float(r_degrade),
                "recovery": float(r_recovery), "survival": float(r_survival),
                "move": float(r_move), "total": float(r), "yield": float(yields[i]),
                "res_here": float(self.resource[y, x]),
                "M_here": float(st.memory), "A_here": float(st.activation),
                "recovery_eligible": bool(eligible),
            })
        self.last_records = records

        self.t += 1
        done = self.t >= self.max_steps
        return self._obs_all(), rewards, [done] * self.n_agents, {}


# ------------------------------------------------------------------------------------------------
# Baseline-equivalence proof (AC-V): all-off Phase8Env must equal FaithfulMARLEnv bit-for-bit.
# ------------------------------------------------------------------------------------------------
def verify_baseline_equivalence(n_steps: int = 300, seed: int = 12345) -> dict:
    rng = np.random.RandomState(seed)
    actions = [int(rng.randint(0, 6)) for _ in range(n_steps)]

    a = FaithfulMARLEnv(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0)
    b = Phase8Env(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0)
    a.reset(); b.reset()

    max_field_diff = 0.0
    max_reward_diff = 0.0
    max_res_diff = 0.0
    for t in range(n_steps):
        _, ra, _, _ = a.step([actions[t]])
        _, rb, _, _ = b.step([actions[t]])
        max_reward_diff = max(max_reward_diff, abs(ra[0] - rb[0]))
        max_res_diff = max(max_res_diff, float(np.max(np.abs(a.resource - b.resource))))
        for pos in a.grid.states:
            sa, sb = a.grid.states[pos], b.grid.states[pos]
            for f in ("activation", "memory", "fieldDepth", "baseline", "structuralResistance",
                      "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
                      "activationExposure", "flowExposure", "extentE"):
                max_field_diff = max(max_field_diff, abs(getattr(sa, f) - getattr(sb, f)))
    return {
        "n_steps": n_steps,
        "max_field_diff": max_field_diff,
        "max_reward_diff": max_reward_diff,
        "max_resource_diff": max_res_diff,
        "bit_identical": (max_field_diff == 0.0 and max_reward_diff == 0.0 and max_res_diff == 0.0),
    }


if __name__ == "__main__":
    print(verify_baseline_equivalence())

"""
phase8_stage3_env.py
====================

PHASE 8 — Stage 3: W2 SUCCESSIONAL FERTILITY coupling.

A subclass of the frozen zero-divergence `FaithfulMARLEnv`.  It NEVER touches the substrate
equations: all five field dynamics still go through `java_faithful_substrate.Grid.integrate`.
It only replaces the HARNESS resource-bookkeeping step (env step 5 — regeneration), which is
NOT part of the substrate.  The reward structure and the impulse interface are also unchanged.

Extension (default OFF => reference behaviour, bit-identical to FaithfulMARLEnv):

    memory_coupling      : "off" | "succession_fertility"
    coupling_kappa_cap   : kappa_M  >= 0   # capacity boost
                            resource_capacity(x,y) = initial_resource * (1 + kappa_M * g(M_eff))
    coupling_kappa_regen : kappa_R  >= 0   # regeneration-rate boost
                            regen(x,y) = resource_regen_rate * inh * (1 + kappa_R * g(M_eff))
                            inh = 1/(1 + A + D)
    coupling_M_ref       : M_ref > 0       # saturation scale
                            g(M) = M / (M + M_ref)     (g(0)=0, monotone, bounded by 1)
    coupling_input       : "real" | "zero" | "shuffle" | "uniform"
                            real    -> M_eff = real substrate M            (INTACT)
                            zero    -> M_eff = 0                           (M-ABLATION)
                            shuffle -> M_eff = fixed spatial permutation of real M
                                       (SHAM-M: identical value multiset, pattern destroyed)
                            uniform -> M_eff = field mean of real M        (RESOURCE-MATCHED surrogate)
    coupling_shuffle_seed: int   # the fixed layout used for the "shuffle" surrogate

Ecological basis: SECONDARY SUCCESSION.  Ground that has been disturbed/worked (which is exactly
what raises M) recovers faster and to a higher carrying capacity once rested.  The trace IS the
marker of prior disturbance.  The agent still earns only the task reward (harvest); M's influence
is ENVIRONMENTAL (where/how fast food returns).  With kappa_M = kappa_R = 0 the environment is
identical to the reference.

Boundedness (pre-registered): g() is saturating, so standing resource per cell is bounded by
`initial_resource * (1 + kappa_M)` and the regen rate by `resource_regen_rate * (1 + kappa_R)`.
The coupling therefore cannot act as an unbounded resource faucet.

INVARIANT: with every knob at its default (memory_coupling="off"), `Stage3Env.step` reproduces
`FaithfulMARLEnv.step` bit-for-bit (verified by `verify_baseline_equivalence_stage3()`).
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import (  # noqa: E402
    FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)

COUPLING_MODES = ("off", "succession_fertility")
COUPLING_INPUTS = ("real", "zero", "shuffle", "uniform")


def g_saturating(m: np.ndarray, m_ref: float) -> np.ndarray:
    """g(M) = M / (M + M_ref) elementwise; g(0)=0; monotone increasing; bounded by 1."""
    return m / (m + m_ref) if m_ref > 0.0 else np.zeros_like(m)


class Stage3Env(FaithfulMARLEnv):
    def __init__(self, *args,
                 memory_coupling: str = "off",
                 coupling_kappa_cap: float = 0.0,
                 coupling_kappa_regen: float = 0.0,
                 coupling_M_ref: float = 0.05,
                 coupling_input: str = "real",
                 coupling_shuffle_seed: int = 1,
                 **kwargs):
        super().__init__(*args, **kwargs)
        assert memory_coupling in COUPLING_MODES, memory_coupling
        assert coupling_input in COUPLING_INPUTS, coupling_input
        assert coupling_M_ref > 0.0, "M_ref must be > 0"
        self.memory_coupling = memory_coupling
        self.coupling_kappa_cap = float(coupling_kappa_cap)
        self.coupling_kappa_regen = float(coupling_kappa_regen)
        self.coupling_M_ref = float(coupling_M_ref)
        self.coupling_input = coupling_input
        self.coupling_shuffle_seed = int(coupling_shuffle_seed)
        self._perm_idx = None       # fixed layout for the "shuffle" surrogate

    # ------------------------------------------------------------------
    @property
    def coupling_active(self) -> bool:
        return self.memory_coupling == "succession_fertility"

    def real_M_field(self) -> np.ndarray:
        """Real substrate memory M per cell as an (H, W) array."""
        return np.array([[self.grid.states[(x, y)].memory for x in range(self.w)]
                         for y in range(self.h)], dtype=np.float64)

    def coupling_M_field(self) -> np.ndarray:
        """The M field actually delivered to the ecological coupling (M_eff)."""
        real = self.real_M_field()
        if self.coupling_input == "real":
            return real
        if self.coupling_input == "zero":
            return np.zeros_like(real)
        if self.coupling_input == "uniform":
            return np.full_like(real, float(real.mean()))
        # shuffle: fixed spatial permutation -> same multiset, pattern destroyed
        if self._perm_idx is None:
            rng = np.random.RandomState(self.coupling_shuffle_seed)
            self._perm_idx = rng.permutation(real.size)
        return real.flatten()[self._perm_idx].reshape(real.shape)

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
        for i in range(self.n_agents):
            if counts[proposed[i]] == 1:
                self.pos[i] = proposed[i]

        # 2) Harvest: deplete resource, accumulate substrate impulse + extent.  [identical to base]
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

        # 3) Capture pre-step D for the degradation term.  [identical to base]
        pre_D = []
        for i in range(self.n_agents):
            x, y = self.pos[i]
            pre_D.append(self.grid.states[(x, y)].fieldDepth)

        # 4) Integrate substrate via the zero-divergence port.  [identical to base]
        self.grid.integrate(lambda p: ext.get(p, 0.0),
                            lambda p: ext_blocks.get(p, 0.0))

        # 5) Regenerate resources  [HARNESS step — optional W2 succession coupling].
        if self.coupling_active:
            m_eff = self.coupling_M_field()
            gg = g_saturating(m_eff, self.coupling_M_ref)
            cap_boost = 1.0 + self.coupling_kappa_cap * gg
            regen_boost = 1.0 + self.coupling_kappa_regen * gg
        else:
            cap_boost = np.ones((h, w))
            regen_boost = np.ones((h, w))
        for yy in range(h):
            for xx in range(w):
                st = self.grid.states[(xx, yy)]
                inh = 1.0 / (1.0 + st.activation + st.fieldDepth)
                cap = self.initial_resource * cap_boost[yy, xx]
                add = self.resource_regen_rate * inh * regen_boost[yy, xx]
                self.resource[yy, xx] = min(cap, self.resource[yy, xx] + add)

        # 6) Rewards (production structure, unchanged across conditions).  [identical to base]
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


# ------------------------------------------------------------------------------------------------
# AC-V: all-off Stage3Env must equal FaithfulMARLEnv bit-for-bit.
# ------------------------------------------------------------------------------------------------
def verify_baseline_equivalence_stage3(n_steps: int = 300, seed: int = 12345) -> dict:
    rng = np.random.RandomState(seed)
    actions = [int(rng.randint(0, 6)) for _ in range(n_steps)]

    a = FaithfulMARLEnv(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0)
    b = Stage3Env(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0)   # all defaults = off
    # also prove that "succession_fertility" with kappa=0 == reference
    c = Stage3Env(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0,
                  memory_coupling="succession_fertility", coupling_input="real")
    a.reset(); b.reset(); c.reset()

    max_field_diff = max_reward_diff = max_res_diff = 0.0
    max_field_diff_c = max_reward_diff_c = max_res_diff_c = 0.0
    for t in range(n_steps):
        _, ra, _, _ = a.step([actions[t]])
        _, rb, _, _ = b.step([actions[t]])
        _, rc, _, _ = c.step([actions[t]])
        max_reward_diff = max(max_reward_diff, abs(ra[0] - rb[0]))
        max_res_diff = max(max_res_diff, float(np.max(np.abs(a.resource - b.resource))))
        max_reward_diff_c = max(max_reward_diff_c, abs(ra[0] - rc[0]))
        max_res_diff_c = max(max_res_diff_c, float(np.max(np.abs(a.resource - c.resource))))
        for pos in a.grid.states:
            sa, sb, sc = a.grid.states[pos], b.grid.states[pos], c.grid.states[pos]
            for f in ("activation", "memory", "fieldDepth", "baseline", "structuralResistance",
                      "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
                      "activationExposure", "flowExposure", "extentE"):
                max_field_diff = max(max_field_diff, abs(getattr(sa, f) - getattr(sb, f)))
                max_field_diff_c = max(max_field_diff_c, abs(getattr(sa, f) - getattr(sc, f)))
    return {
        "n_steps": n_steps,
        "all_off": {"max_field_diff": max_field_diff, "max_reward_diff": max_reward_diff,
                    "max_resource_diff": max_res_diff,
                    "bit_identical": (max_field_diff == 0.0 and max_reward_diff == 0.0
                                      and max_res_diff == 0.0)},
        "coupling_on_kappa0": {"max_field_diff": max_field_diff_c,
                               "max_reward_diff": max_reward_diff_c,
                               "max_resource_diff": max_res_diff_c,
                               "bit_identical": (max_field_diff_c == 0.0 and max_reward_diff_c == 0.0
                                                 and max_res_diff_c == 0.0)},
    }


if __name__ == "__main__":
    print(verify_baseline_equivalence_stage3())

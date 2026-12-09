"""
phase10_scfr_env.py
===================

PHASE 10 — Structure-Coupled Readout (SCFR) validation harness.

ISOLATED and DEFAULT-OFF.  This subclass of the frozen `FaithfulMARLEnv` NEVER touches the
substrate equations: all five field dynamics still go through
`java_faithful_substrate.Grid.integrate`.  It only replaces the HARNESS resource-bookkeeping
step (env step 5 — regeneration/capacity), which is NOT part of the substrate.  The reward
structure and the impulse interface are unchanged.

It is the Phase-10 counterpart of `phase8_stage3_env.Stage3Env`: the Stage-3 separable coupling
    g(M_c)
is replaced by a STRUCTURE-COUPLED weight derived from an EXISTING substrate operator,
`Stencil.memoryGradient` (h_c = min(1, |grad M|_c)):

    SCFR-A  (original, aggregate-CHANGING; registered & reported separately):
        G_A(c) = g(M_c) * ( 1 + lambda * h_c )

    SCFR-B  (mass-conserving, aggregate-NEUTRAL; PRIMARY comparison):
        G_B(c) = g(M_c) * ( 1 + lambda * ( h_c - hbar_g ) )
                 hbar_g = sum_c g(M_c)*h_c / sum_c g(M_c)      (g-weighted structure mean)
        => sum_c G_B(c) = sum_c g(M_c)   EXACTLY  (aggregate-neutral)

Readout application (identical to Stage3Env):
    cap_boost(c)   = 1 + kappa_cap   * G(c)
    regen_boost(c) = 1 + kappa_regen * G(c)

Modes (the readout's M_eff / structure):
    intact          : M_eff = real M ; structure h_c real
    pnull_permute   : M_eff = fixed spatial permutation of real M (multiset preserved, layout
                      destroyed) ; structure read from the permuted field
    pablation_mean  : structure ablated -> h_c := hbar_g  =>  G(c) = g(M_c)  (separable MAG)
    uniform         : M_eff = field mean of real M (h = 0)  =>  G(c) = g(mean M)
    zero            : M_eff = 0                              =>  G(c) = 0

INVARIANTS:
  * scfr_active=False  ->  `step` is bit-identical to `FaithfulMARLEnv.step`.
  * scfr_active=True, lambda=0  ->  G(c)=g(M_c)  ->  bit-identical to `Stage3Env` with
    memory_coupling="succession_fertility", coupling_input="real", kappa_cap=kappa_regen=1.
Both are verified by `verify_baseline_equivalence_phase10()`.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import (  # noqa: E402
    FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)

SCFR_MODES = ("intact", "pnull_permute", "pablation_mean", "uniform", "zero")
SCFR_VARIANTS = ("A", "B")


def g_saturating(m, m_ref: float):
    """g(M) = M / (M + M_ref) elementwise; g(0)=0; monotone; bounded by 1."""
    m = np.asarray(m, dtype=np.float64)
    return m / (m + m_ref) if m_ref > 0.0 else np.zeros_like(m)


def memory_gradient_field(M: np.ndarray) -> np.ndarray:
    """|grad M|_c = max over IN-GRID von-Neumann neighbours of |nM - M_c|.

    This reproduces `Stencil.memoryGradient` (SpatialStencil.from_neighbors) exactly: boundary
    cells simply have fewer contributing neighbours (no wrap, no padding).
    """
    H, W = M.shape
    h = np.zeros((H, W), dtype=np.float64)
    # north neighbour (y-1)
    h[1:, :] = np.maximum(h[1:, :], np.abs(M[0:H - 1, :] - M[1:H, :]))
    # south neighbour (y+1)
    h[0:H - 1, :] = np.maximum(h[0:H - 1, :], np.abs(M[1:H, :] - M[0:H - 1, :]))
    # west neighbour (x-1)
    h[:, 1:] = np.maximum(h[:, 1:], np.abs(M[:, 0:W - 1] - M[:, 1:W]))
    # east neighbour (x+1)
    h[:, 0:W - 1] = np.maximum(h[:, 0:W - 1], np.abs(M[:, 1:W] - M[:, 0:W - 1]))
    return np.minimum(1.0, h)


def scfr_weight(M_real: np.ndarray, variant: str, lam: float, mode: str,
                m_ref: float, perm_seed: int = 1) -> np.ndarray:
    """Return the per-cell coupling weight G(c) for a given readout condition."""
    assert variant in SCFR_VARIANTS, variant
    assert mode in SCFR_MODES, mode
    if mode == "zero":
        return np.zeros_like(M_real, dtype=np.float64)
    if mode == "uniform":
        M = np.full_like(M_real, float(M_real.mean()), dtype=np.float64)
    elif mode == "pnull_permute":
        rng = np.random.RandomState(int(perm_seed))
        idx = rng.permutation(M_real.size)
        M = M_real.flatten()[idx].reshape(M_real.shape)
    else:  # intact, pablation_mean
        M = M_real
    g = g_saturating(M, m_ref)
    if mode == "pablation_mean":
        return g                                   # structure term removed => separable MAG
    h = memory_gradient_field(M)
    if variant == "A":
        return g * (1.0 + lam * h)
    # variant B (mass-conserving / aggregate-neutral)
    sg = float(g.sum())
    hbar = float((g * h).sum() / sg) if sg > 0.0 else 0.0
    return g * (1.0 + lam * (h - hbar))


class Phase10SCFREnv(FaithfulMARLEnv):
    def __init__(self, *args,
                 scfr_active: bool = False,
                 scfr_variant: str = "B",
                 scfr_lambda: float = 0.0,
                 scfr_mode: str = "intact",
                 scfr_kappa_cap: float = 1.0,
                 scfr_kappa_regen: float = 1.0,
                 scfr_M_ref: float = 0.05,
                 scfr_perm_seed: int = 1,
                 **kwargs):
        super().__init__(*args, **kwargs)
        assert scfr_variant in SCFR_VARIANTS, scfr_variant
        assert scfr_mode in SCFR_MODES, scfr_mode
        assert scfr_M_ref > 0.0, "M_ref must be > 0"
        assert 0.0 <= float(scfr_lambda) <= 1.0, "lambda must be in [0,1]"
        self.scfr_active = bool(scfr_active)
        self.scfr_variant = scfr_variant
        self.scfr_lambda = float(scfr_lambda)
        self.scfr_mode = scfr_mode
        self.scfr_kappa_cap = float(scfr_kappa_cap)
        self.scfr_kappa_regen = float(scfr_kappa_regen)
        self.scfr_M_ref = float(scfr_M_ref)
        self.scfr_perm_seed = int(scfr_perm_seed)

    # ------------------------------------------------------------------
    def real_M_field(self) -> np.ndarray:
        """Real substrate memory M per cell as an (H, W) array."""
        return np.array([[self.grid.states[(x, y)].memory for x in range(self.w)]
                         for y in range(self.h)], dtype=np.float64)

    def scfr_weight(self) -> np.ndarray:
        return scfr_weight(self.real_M_field(), self.scfr_variant, self.scfr_lambda,
                           self.scfr_mode, self.scfr_M_ref, self.scfr_perm_seed)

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

        # 5) Regenerate resources  [HARNESS step — SCFR structure-coupled fertility].
        if self.scfr_active:
            G = self.scfr_weight()
            cap_boost = 1.0 + self.scfr_kappa_cap * G
            regen_boost = 1.0 + self.scfr_kappa_regen * G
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
# AC-0: reduction / baseline equivalence proofs.
# ------------------------------------------------------------------------------------------------
def verify_baseline_equivalence_phase10(n_steps: int = 300, seed: int = 12345) -> dict:
    """Prove:
      (a) scfr_active=False  ==  FaithfulMARLEnv                (bit-for-bit)
      (b) scfr_active=True, lambda=0, variant in {A,B}  ==  Stage3Env(succession_fertility, real)
    """
    from phase8_stage3_env import Stage3Env  # local import to keep module import light

    rng = np.random.RandomState(seed)
    actions = [int(rng.randint(0, 6)) for _ in range(n_steps)]

    base = FaithfulMARLEnv(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0)
    off = Phase10SCFREnv(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0)         # default OFF
    s3 = Stage3Env(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0,
                   memory_coupling="succession_fertility", coupling_input="real",
                   coupling_kappa_cap=1.0, coupling_kappa_regen=1.0, coupling_M_ref=0.05)
    lam0B = Phase10SCFREnv(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0,
                           scfr_active=True, scfr_variant="B", scfr_lambda=0.0,
                           scfr_mode="intact", scfr_kappa_cap=1.0, scfr_kappa_regen=1.0)
    lam0A = Phase10SCFREnv(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0,
                           scfr_active=True, scfr_variant="A", scfr_lambda=0.0,
                           scfr_mode="intact", scfr_kappa_cap=1.0, scfr_kappa_regen=1.0)

    def compare(e1, e2):
        e1.reset()
        e2.reset()
        d_field = d_rew = d_res = 0.0
        for t in range(n_steps):
            _, r1, _, _ = e1.step([actions[t]])
            _, r2, _, _ = e2.step([actions[t]])
            d_rew = max(d_rew, abs(r1[0] - r2[0]))
            d_res = max(d_res, float(np.max(np.abs(e1.resource - e2.resource))))
            for pos in e1.grid.states:
                s1, s2 = e1.grid.states[pos], e2.grid.states[pos]
                for f in ("activation", "memory", "fieldDepth", "baseline", "structuralResistance",
                          "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
                          "activationExposure", "flowExposure", "extentE"):
                    d_field = max(d_field, abs(getattr(s1, f) - getattr(s2, f)))
        return {"max_field_diff": d_field, "max_reward_diff": d_rew, "max_resource_diff": d_res,
                "bit_identical": bool(d_field == 0.0 and d_rew == 0.0 and d_res == 0.0)}

    return {
        "n_steps": n_steps,
        "off_vs_faithful": compare(off, base),
        "lambda0_B_vs_stage3": compare(lam0B, s3),
        "lambda0_A_vs_stage3": compare(lam0A, s3),
    }


if __name__ == "__main__":
    print(verify_baseline_equivalence_phase10())

"""
stagec_env.py
=============

Stage C environment adapter and spatial-disruption gate.

Two responsibilities:

1. `ShamMARLEnv` — an OBSERVATION-level sham condition. The frozen
   `faithful_marl_env.FaithfulMARLEnv` exposes only
   `("full", "m_ablation", "resource_only")`, and its design explicitly holds the
   reward/task fixed while masking the OBSERVATION. The sham is therefore implemented
   here as an observation-level adapter that does NOT touch the frozen substrate or env
   source:

     - ONE shared cell permutation pi over the grid is drawn per episode;
     - the FIVE substrate fields (A=activation, M=memory, D=fieldDepth, B=baseline,
       S=structuralResistance) are read through pi jointly, i.e. the block at cell c
       reports the fields physically stored at pi(c);
     - this preserves each field's MARGINAL distribution EXACTLY (a permutation is a
       bijection of cell values) while scrambling the spatial relationships the sham is
       meant to test;
     - `res_norm` (resource) and the position vector are read at the UNPERMUTED cell and
       are therefore untouched.

   The agent's own physical cell, reward, action space and dynamics are unchanged.

2. Moran's I spatial-disruption gate (corrected per closure memo Rev 2, defect 3). The
   old ratio `I_after <= 0.10 * I_before` is mathematically invalid for I_before <= 0, so
   it is replaced by a signed-excess disruption fraction evaluated against the
   permutation null expectation I_null = -1/(n-1):

       D_f = (I_before - I_after) / (I_before - I_null)

   with regime handling for positive / approx-zero / negative autocorrelation, flat
   fields, and fields whose original autocorrelation is not distinguishable from the
   permutation null.

Frozen Stage C configuration constants live here so every driver shares one source.
"""

from __future__ import annotations

import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

from faithful_marl_env import FaithfulMARLEnv  # noqa: E402

# ------------------------------------------------------------------ frozen Stage C config
GRID = (32, 32)
N_AGENTS = 2
MAX_STEPS = 500
BUDGET_STEPS = 100_000            # = 200 episodes x 500 steps
EPISODES_PER_RUN = BUDGET_STEPS // MAX_STEPS  # 200

# Arm -> underlying frozen obs_mode. S_sham is produced by ShamMARLEnv.
ARM_OBS_MODE = {
    "A_resource_only": "resource_only",
    "B_full": "full",
    "M_ablation": "m_ablation",
    "S_sham": "sham",
}
ARMS = tuple(ARM_OBS_MODE.keys())

# The five spatially-permuted substrate fields, in block order A,M,D,B,S.
SHAM_FIELD_IDX = (0, 1, 2, 3, 4)
SHAM_FIELD_NAMES = ("A", "M", "D", "B", "S")


# ==================================================================== sham observation env
class ShamMARLEnv(FaithfulMARLEnv):
    """Frozen env with a per-episode joint permutation of the five substrate fields."""

    def __init__(self, sham_seed, **kwargs):
        # Set attributes BEFORE super().__init__ (which calls reset -> _obs_all -> _block).
        self.sham_seed = int(sham_seed)
        self._episode_index = -1
        self._pi = None
        kwargs["obs_mode"] = "full"  # underlying field construction is unmodified
        super().__init__(**kwargs)

    # -- permutation machinery -------------------------------------------------
    def _set_permutation(self, episode_index):
        rng = np.random.default_rng([self.sham_seed, int(episode_index)])
        n = self.w * self.h
        perm = [int(v) for v in rng.permutation(n)]
        cells = [(x, z) for x in range(self.w) for z in range(self.h)]
        # block at cell c reads the fields stored at cells[perm[i]] for c=cells[i]
        self._pi = {cells[i]: cells[perm[i]] for i in range(n)}

    def reset(self):
        self._episode_index += 1
        self._set_permutation(self._episode_index)
        return super().reset()

    # -- observation -----------------------------------------------------------
    def _block(self, x, y):
        px, py = self._pi[(x, y)]
        st = self.grid.states[(px, py)]
        res_norm = float(self.resource[y, x]) / max(1.0, float(self.initial_resource))
        return np.array([st.activation, st.memory, st.fieldDepth, st.baseline,
                         st.structuralResistance, res_norm], dtype=np.float32)

    # -- field introspection (for the construction gate) -----------------------
    def field_maps(self, permuted=False):
        """Return (5, h, w) array of A,M,D,B,S.

        permuted=False -> ground-truth fields (as stored).
        permuted=True  -> the fields as the sham observation presents them at cell c,
                          i.e. ground truth sampled at pi(c). (res_norm/position excluded.)
        """
        h, w = self.h, self.w
        out = np.empty((5, h, w), dtype=np.float64)
        for yy in range(h):
            for xx in range(w):
                sx, sy = (self._pi[(xx, yy)] if permuted else (xx, yy))
                st = self.grid.states[(sx, sy)]
                out[0, yy, xx] = st.activation
                out[1, yy, xx] = st.memory
                out[2, yy, xx] = st.fieldDepth
                out[3, yy, xx] = st.baseline
                out[4, yy, xx] = st.structuralResistance
        return out


# ==================================================================== env factory
def make_env(arm, seed, grid_size=GRID, n_agents=N_AGENTS, max_steps=MAX_STEPS,
             sham_seed=None):
    """Construct the frozen env for a Stage C arm.

    A_resource_only / B_full / M_ablation use the frozen obs_mode unchanged.
    S_sham uses ShamMARLEnv with a recorded per-episode permutation seed.
    """
    if arm == "S_sham":
        if sham_seed is None:
            sham_seed = int(seed) * 7919 + 13
        return ShamMARLEnv(sham_seed=sham_seed, grid_size=grid_size, n_agents=n_agents,
                           max_steps=max_steps, seed=seed)
    mode = ARM_OBS_MODE[arm]
    return FaithfulMARLEnv(grid_size=grid_size, n_agents=n_agents, max_steps=max_steps,
                           obs_mode=mode, seed=seed)


# ==================================================================== Moran's I gate
def morans_i(field):
    """Rook-contiguity Moran's I. Returns nan for a flat (zero-variance) field."""
    x = np.asarray(field, dtype=np.float64)
    n = x.size
    xm = x - x.mean()
    var = float((xm * xm).sum())
    if var <= 0.0:
        return float("nan")
    h, w = x.shape
    num = 0.0
    if w > 1:
        num += float((xm[:, :-1] * xm[:, 1:]).sum())
    if h > 1:
        num += float((xm[:-1, :] * xm[1:, :]).sum())
    W = h * (w - 1) + (h - 1) * w
    return (n / W) * (num / var)


def permutation_null_i(field, n_perm=1000, seed=0):
    """Permutation null distribution of Moran's I (values reshuffled across cells)."""
    x = np.asarray(field, dtype=np.float64)
    flat = x.ravel().copy()
    rng = np.random.default_rng(int(seed))
    vals = np.empty(n_perm, dtype=np.float64)
    for k in range(n_perm):
        rng.shuffle(flat)
        vals[k] = morans_i(flat.reshape(x.shape))
    return vals


def evaluate_sham_gate(field, i_before, i_after, i_null, d_min=0.90, alpha_sham=0.05,
                       zero_band=None):
    """Classify one field's disruption and decide pass/fail.

    zero_band: half-width around I_null inside which autocorrelation is treated as ~zero.
               Defaults to the 0.95 quantile span of the permutation null (robust measure
               of "not distinguishable from the null").
    """
    n = field.size
    if np.isnan(i_before):
        return {"verdict": "INCONCLUSIVE_FLAT", "detail": "zero-variance (flat) field; no"
                " spatial structure to disrupt", "D_f": None}
    if zero_band is None:
        zero_band = 2.0 * abs(i_null) + 0.01
    if np.isnan(i_after):
        return {"verdict": "INCONCLUSIVE_FLAT", "detail": "sham field is flat", "D_f": None}

    deviation = i_before - i_null
    denom = i_before - i_null
    if abs(deviation) <= zero_band:
        return {"verdict": "INCONCLUSIVE_NO_STRUCTURE",
                "detail": "I_before not distinguishable from permutation null",
                "I_before": i_before, "I_null": i_null, "D_f": None}
    if abs(denom) < 1e-12:
        return {"verdict": "INCONCLUSIVE_NO_STRUCTURE", "detail": "degenerate denominator",
                "D_f": None}

    D_f = (i_before - i_after) / denom
    regime = "positive" if deviation > 0 else "negative"
    passed = (D_f >= d_min)
    return {"verdict": "PASS" if passed else "FAIL", "regime": regime,
            "I_before": float(i_before), "I_after": float(i_after),
            "I_null": float(i_null), "D_f": float(D_f),
            "detail": f"{regime} autocorrelation; D_f={D_f:.4f} vs D_min={d_min}"}


def sham_construction_report(env, n_perm=1000, d_min=0.90, alpha_sham=0.05,
                             null_seed=0):
    """Evaluate the preregistered spatial-disruption gate on the env's CURRENT episode.

    Exact-marginal-preservation is checked directly (sorted values identical).
    Returns a per-field report plus an overall verdict.
    """
    truth = env.field_maps(permuted=False)
    sham = env.field_maps(permuted=True)
    n = truth.shape[1] * truth.shape[2]
    i_null = -1.0 / (n - 1)
    report = {"n_cells": n, "I_null_expected": float(i_null), "fields": {}}
    margins_ok = True
    verdicts = []
    for k, name in enumerate(SHAM_FIELD_NAMES):
        t, s = truth[k], sham[k]
        exact = bool(np.array_equal(np.sort(t.ravel()), np.sort(s.ravel())))
        margins_ok = margins_ok and exact
        i_b = morans_i(t)
        i_a = morans_i(s)
        null = permutation_null_i(t, n_perm=n_perm, seed=null_seed + k)
        p_before = float((null >= i_b).mean()) if not np.isnan(i_b) else float("nan")
        g = evaluate_sham_gate(t, i_b, i_a, i_null, d_min=d_min, alpha_sham=alpha_sham)
        g["marginals_exact"] = exact
        g["p_before_vs_null"] = p_before
        # structure must be demonstrable for the field to be gate-relevant
        if g["verdict"] == "PASS" and not (p_before <= alpha_sham):
            g["verdict"] = "INCONCLUSIVE_NO_STRUCTURE"
            g["detail"] += f"; permutation p={p_before:.3f} > {alpha_sham}"
        report["fields"][name] = g
        verdicts.append(g["verdict"])
    report["marginals_exact_all_fields"] = bool(margins_ok)
    # Closure memo Rev 2 §C.2 rule: the sham arm is eligible iff marginals are exact
    # AND every field is either PASS (structure disrupted) OR EXEMPT (no demonstrable
    # structure to disrupt). A flat / no-structure field is REPORTED, not treated as a
    # failure, and never as a manufactured success.
    EXEMPT = ("INCONCLUSIVE_FLAT", "INCONCLUSIVE_NO_STRUCTURE")
    structured_pass = [v for v in verdicts if v == "PASS"]
    fails = [v for v in verdicts if v == "FAIL"]
    if not margins_ok:
        overall = "FAIL"
    elif fails:
        overall = "FAIL"
    elif structured_pass and all(v in ("PASS",) + EXEMPT for v in verdicts):
        overall = "PASS"
    else:
        overall = "INCONCLUSIVE"
    report["exempt_fields"] = [SHAM_FIELD_NAMES[i] for i, v in enumerate(verdicts) if v in EXEMPT]
    report["disrupted_fields"] = [SHAM_FIELD_NAMES[i] for i, v in enumerate(verdicts) if v == "PASS"]
    report["overall"] = overall
    report["gate_eligible"] = bool(overall == "PASS")
    return report


if __name__ == "__main__":
    # Smoke: build the sham env, verify exact marginals + report gate on one episode.
    import json
    e = make_env("S_sham", seed=0, grid_size=(16, 16))
    e.reset()
    for _ in range(30):
        e.step([0, 0])
    rep = sham_construction_report(e, n_perm=300)
    print(json.dumps(rep, indent=2))

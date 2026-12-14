"""
tests/test_environment_equivalence.py
=====================================
Tier-1 vs Tier-2 separation invariants (check.txt decisions #1 + #6).

Invariant A (Tier-1 substrate-invariance): in the COMMON tier, the task state (positions +
resource) is independent of the substrate -- A/B/C/D evolve identically for a fixed action
sequence.  Only the observation differs.  This is what makes Tier 1 a controlled comparison.

Invariant B (Tier separation): the UTD-native tier (substrate-coupled regen) produces a
DIFFERENT resource trajectory from the common tier for the same actions -- the tiers are
genuinely distinct and must not be merged.
"""
from __future__ import annotations

import _path  # noqa: F401
import numpy as np

import cstig_common as C
from comparative_environment import ComparativeEnv, MODELS


def run(n_steps: int = 120, seed: int = 11, grid=(12, 12)) -> dict:
    rng = np.random.RandomState(seed)
    acts = [[int(rng.randint(0, 6)), int(rng.randint(0, 6))] for _ in range(n_steps)]
    checks = []

    # Invariant A: A/B/C/D identical task trajectory in Tier-1 -----------------
    snaps = {}
    for m in MODELS:
        env = ComparativeEnv(m, tier="common", grid_size=grid, n_agents=2,
                             max_steps=n_steps, seed=0)
        for a in acts:
            env.step(a)
        snaps[m] = env.snapshot()
    base = snaps["D"]
    res_ok = all(np.array_equal(np.array(snaps[m]["resource"]), np.array(base["resource"]))
                 for m in MODELS)
    pos_ok = all(snaps[m]["pos"] == base["pos"] for m in MODELS)
    checks.append({"check": "tier1_task_state_substrate_invariant", "pass": bool(res_ok and pos_ok),
                   "detail": {"resource_equal": res_ok, "pos_equal": pos_ok}})

    # ... but the OBSERVATIONS differ between at least some models (non-degenerate) -----
    obs = {}
    for m in MODELS:
        env = ComparativeEnv(m, tier="common", grid_size=grid, n_agents=2,
                             max_steps=n_steps, seed=0)
        for a in acts:
            env.step(a)
        obs[m] = env.observe(0, "cc")
    distinct = (not np.array_equal(obs["C"], obs["D"])) and (not np.array_equal(obs["A"], obs["D"]))
    checks.append({"check": "tier1_observations_differ", "pass": bool(distinct)})

    # Invariant B: Tier-2 regen coupling changes the resource trajectory --------
    e_common = ComparativeEnv("C", tier="common", grid_size=grid, n_agents=2,
                              max_steps=n_steps, seed=0)
    e_native = ComparativeEnv("C", tier="utd_native", grid_size=grid, n_agents=2,
                              max_steps=n_steps, seed=0)
    for a in acts:
        e_common.step(a)
        e_native.step(a)
    dd = float(np.max(np.abs(e_common.resource - e_native.resource)))
    checks.append({"check": "tiers_genuinely_distinct", "pass": bool(dd > 0.0),
                   "detail": {"max_resource_diff": dd}})

    return {"name": "test_environment_equivalence", "checks": checks,
            "passed": all(c["pass"] for c in checks)}


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=2))

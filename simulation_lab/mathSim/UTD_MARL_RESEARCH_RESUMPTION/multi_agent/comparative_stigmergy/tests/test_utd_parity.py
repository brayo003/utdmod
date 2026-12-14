"""
tests/test_utd_parity.py
========================
Bit-parity of the Model-C UTD adapter (inside `ComparativeEnv`) against the production
harnesses, established SEPARATELY for each (check.txt final authorization boundary):

  1. `FaithfulMARLEnv`         -- the zero-divergence base harness.
  2. `MATwoAgentEnv` (shared)  -- the multi-agent shared-substrate harness, coupling off.
  3. `Stage3Env` (W2 ON)       -- the successional-fertility coupled Phase-8 harness.

Passing parity against one does NOT imply parity against another; each is tested on its own
reference conditions.  Gate: max|delta| == 0.0 across all 13 substrate fields, reward and
resource over >= 300 steps on the production multi-agent configuration.
"""
from __future__ import annotations

import dataclasses

import _path  # noqa: F401
import numpy as np

import cstig_common as C
from faithful_marl_env import FaithfulMARLEnv
from phase8_stage3_env import Stage3Env
from ma_env import make_ma_env
from comparative_environment import ComparativeEnv

from java_faithful_substrate import State

STATE_FIELDS = [f.name for f in dataclasses.fields(State)]

# Production multi-agent configuration (initial_resource defaults to 100.0 everywhere).
MA = dict(grid_size=(32, 32), n_agents=2, impulse_magnitude=0.12,
          resource_regen_rate=0.02, harvest_yield=0.1)


def _grid_of(env):
    return env.grid if hasattr(env, "grid") else env.substrate.grid


def _fields(grid) -> dict:
    return {pos: [getattr(st, f) for f in STATE_FIELDS] for pos, st in grid.states.items()}


def _parity(ref, new, actions) -> dict:
    maxf = maxr = maxres = 0.0
    for a in actions:
        _, rr, _, _ = ref.step(a)
        _, rn, _, _ = new.step(a)
        maxr = max(maxr, max(abs(x - y) for x, y in zip(rr, rn)))
        maxres = max(maxres, float(np.max(np.abs(ref.resource - new.resource))))
        fr, fn = _fields(_grid_of(ref)), _fields(_grid_of(new))
        for pos in fr:
            maxf = max(maxf, max(abs(x - y) for x, y in zip(fr[pos], fn[pos])))
    return {"max_field_diff": maxf, "max_reward_diff": maxr, "max_resource_diff": maxres,
            "bit_identical": (maxf == 0.0 and maxr == 0.0 and maxres == 0.0)}


def run(steps: int = 300, seed: int = 2024) -> dict:
    rng = np.random.RandomState(seed)
    acts = [[int(rng.randint(0, 6)), int(rng.randint(0, 6))] for _ in range(steps)]
    checks = []

    # 1) FaithfulMARLEnv -----------------------------------------------------
    ref = FaithfulMARLEnv(**MA); ref.reset()
    new = ComparativeEnv("C", tier="utd_native", **MA, seed=0, backend="reference"); new.reset()
    r1 = _parity(ref, new, acts)
    checks.append({"check": "parity_vs_FaithfulMARLEnv", "pass": r1["bit_identical"], "detail": r1})

    # 2) MATwoAgentEnv (arm A: shared, coupling off via kappa=0) -------------
    ref2 = make_ma_env("A", seed=0, coupling=True, kappa_cap=0.0, kappa_regen=0.0,
                       **MA); ref2.reset()
    new2 = ComparativeEnv("C", tier="utd_native", **MA, seed=0, backend="reference"); new2.reset()
    r2 = _parity(ref2, new2, acts)
    checks.append({"check": "parity_vs_MATwoAgentEnv_shared", "pass": r2["bit_identical"], "detail": r2})

    # 3) Stage3Env with W2 coupling ON --------------------------------------
    COPY = dict(MA)
    ref3 = Stage3Env(**COPY, memory_coupling="succession_fertility", coupling_kappa_cap=0.5,
                     coupling_kappa_regen=1.0, coupling_M_ref=0.05, coupling_input="real")
    ref3.reset()
    new3 = ComparativeEnv("C", tier="utd_native", **MA, seed=0, backend="reference",
                          w2_coupling=True, kappa_cap=0.5, kappa_regen=1.0,
                          M_ref=0.05, coupling_input="real"); new3.reset()
    r3 = _parity(ref3, new3, acts)
    checks.append({"check": "parity_vs_Stage3Env_W2_coupled", "pass": r3["bit_identical"], "detail": r3})

    return {"name": "test_utd_parity", "steps": steps, "checks": checks,
            "passed": all(c["pass"] for c in checks)}


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=2))

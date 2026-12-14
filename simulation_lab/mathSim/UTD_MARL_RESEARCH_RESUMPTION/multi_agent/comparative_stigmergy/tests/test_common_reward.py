"""
tests/test_common_reward.py
===========================
Reward-architecture separation (check.txt decision #6).

  * The COMMON task reward is EXACTLY the same for every backend A/B/C/D in the common tier.
  * Deposition is NOT a reward; the native UTD reward is a separate configuration whose
    structure matches the production formula.
"""
from __future__ import annotations

import _path  # noqa: F401
import numpy as np

import cstig_common as C
from comparative_environment import ComparativeEnv, MODELS
from reward_adapter import (common_task_reward, utd_native_reward, REWARD_MECHANISMS,
                            NATIVE_EQUALS_COMMON)


def run(n_steps: int = 120, seed: int = 5, grid=(12, 12)) -> dict:
    rng = np.random.RandomState(seed)
    acts = [[int(rng.randint(0, 6)), int(rng.randint(0, 6))] for _ in range(n_steps)]
    checks = []

    # Common reward identical across A/B/C/D ----------------------------------
    reward_traces = {}
    for m in MODELS:
        env = ComparativeEnv(m, tier="common", grid_size=grid, n_agents=2,
                             max_steps=n_steps, seed=0)
        tr = []
        for a in acts:
            _, r, _, _ = env.step(a)
            tr.append(tuple(r))
        reward_traces[m] = tr
    base = reward_traces["D"]
    same = all(reward_traces[m] == base for m in MODELS)
    checks.append({"check": "common_reward_identical_all_models", "pass": bool(same)})
    # and the common reward must be non-trivial (harvest reward present)
    any_reward = any(abs(x) > 0 for t in base for x in t)
    checks.append({"check": "common_reward_nontrivial", "pass": bool(any_reward)})

    # common_task_reward formula ----------------------------------------------
    r = common_task_reward(action=0, harvest_value=0.1, reward_survival=0.01,
                           reward_resource=1.0)
    checks.append({"check": "common_reward_harvest", "pass": abs(r - 0.11) < 1e-12, "detail": r})
    r0 = common_task_reward(action=1, harvest_value=0.0, reward_survival=0.01,
                            reward_resource=1.0)
    checks.append({"check": "common_reward_rest", "pass": abs(r0 - 0.01) < 1e-12, "detail": r0})

    # native UTD reward structure (eligible) ----------------------------------
    d = utd_native_reward(action=0, harvest_value=0.1, field_depth_post=1.0, field_depth_pre=0.5,
                          activation_post=0.0, memory_post=0.2, reward_survival=0.01,
                          reward_resource=1.0, reward_degradation=-0.5, reward_recovery=0.3)
    expect = 0.01 + 0.1 + (-0.5 * 0.5) + (0.3 * 0.2)
    checks.append({"check": "native_reward_eligible_total", "pass": abs(d["total"] - expect) < 1e-12,
                   "detail": {"total": d["total"], "expect": expect,
                              "eligible": d["recovery_eligible"]}})
    # native UTD reward structure (ineligible: activation gate fails) ----------
    d2 = utd_native_reward(action=1, harvest_value=0.0, field_depth_post=0.5, field_depth_pre=0.5,
                           activation_post=0.05, memory_post=0.2, reward_survival=0.01,
                           reward_resource=1.0, reward_degradation=-0.5, reward_recovery=0.3)
    checks.append({"check": "native_reward_ineligible_recovery_zero",
                   "pass": (d2["recovery"] == 0.0 and not d2["recovery_eligible"]),
                   "detail": d2})

    # documentation present ---------------------------------------------------
    checks.append({"check": "four_mechanisms_documented", "pass": len(REWARD_MECHANISMS) == 4})
    checks.append({"check": "native_equals_common_declared",
                   "pass": set(NATIVE_EQUALS_COMMON) == {"A", "B", "D"}})

    return {"name": "test_common_reward", "checks": checks,
            "passed": all(c["pass"] for c in checks)}


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=2))

"""
environment/reward_adapter.py
=============================
Reward architecture for the comparative benchmark (check.txt decision #6).

Four mechanisms that MUST NOT be conflated
------------------------------------------
  1. Substrate deposition  -- an AGENT ACTION modifies the environment (a substrate call).
  2. Substrate evolution   -- the modification persists / spreads / decays (substrate call).
  3. Agent reward          -- the agent receives an OPTIMISATION SIGNAL (this module).
  4. Policy learning       -- the agent changes behaviour in response to experience (policy).

A pheromone deposit is NOT automatically a reward.  Likewise UTD's recovery reward is NOT
equivalent to substrate deposition -- it is a separate reinforcement term.  This module keeps
the two reward configurations strictly apart:

  * `common_task_reward`  -- substrate-INDEPENDENT task reward (survival + harvest).  Used
                             identically for every backend A/B/C/D in the Tier-1 comparison.
  * `utd_native_reward`   -- the production UTD reward (survival + harvest + degradation +
                             recovery).  Used ONLY for Model C in the Tier-2 (utd_native) tier.
                             Models A/B/D have no substrate-intrinsic reinforcement term; their
                             "native" configuration is the common task reward (documented, not
                             silently equal).
"""
from __future__ import annotations

from typing import Optional

# The four mechanisms, carried into manifests/reports as documentation.
REWARD_MECHANISMS = {
    "substrate_deposition": "an agent ACTION modifies the environment (substrate.deposit)",
    "substrate_evolution": "the modification persists/spreads/decays (substrate.evolve)",
    "agent_reward": "the agent receives an optimisation signal (this module)",
    "policy_learning": "the agent changes behaviour from experience (out of scope; no training)",
}

# Models whose native reinforcement term is the common task reward (no substrate-intrinsic term).
NATIVE_EQUALS_COMMON = ("A", "B", "D")


def common_task_reward(*, action: int, harvest_value: float,
                       reward_survival: float, reward_resource: float) -> float:
    """Substrate-independent task reward: survival + harvest-yield reward."""
    r = reward_survival
    if action == 0:  # HARVEST
        r += reward_resource * harvest_value
    return r


def utd_native_reward(*, action: int, harvest_value: float,
                      field_depth_post: float, field_depth_pre: float,
                      activation_post: float, memory_post: float,
                      reward_survival: float, reward_resource: float,
                      reward_degradation: float, reward_recovery: float,
                      gate_a: float = 0.01, gate_m: float = 0.1) -> dict:
    """Production UTD reward (exact structure of `FaithfulMARLEnv.step` step 6)."""
    r_survival = reward_survival
    r_harvest = reward_resource * harvest_value if action == 0 else 0.0
    r_degrade = reward_degradation * max(0.0, field_depth_post - field_depth_pre)
    eligible = (activation_post < gate_a and memory_post > gate_m)
    r_recovery = reward_recovery * memory_post if eligible else 0.0
    total = r_survival + r_harvest + r_degrade + r_recovery
    return {"total": total, "harvest": r_harvest, "degradation": r_degrade,
            "recovery": r_recovery, "survival": r_survival, "recovery_eligible": eligible}

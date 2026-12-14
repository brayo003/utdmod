"""
calibrate_observation.py
========================
Pre-main observation calibration.  The purpose is to place each backend's scalar
substrate trace on a comparable dynamic range before any main comparison, not to
choose a policy outcome.

Pilot design (fixed before execution):
  backends A1, A2, B, C
  environments E2_patchy, E3_dynamic
  regeneration R3_intermediate
  policy P3_explore_revisit
  pilot seeds 12901, 12902, 12903
  horizon 400

For each backend we record the 99.9th percentile of positive raw trace values over
all cells and all pilot steps.  That value becomes the observation saturation
constant.  D has no trace and uses 1.0 (its channel is structurally zero).
"""
from __future__ import annotations

import json
import os

import numpy as np

import phase13a_common as P
import phase13a_env as E
import phase13a_policies as POL

PILOT_SEEDS = (12901, 12902, 12903)
PILOT_ENVS = ("E2_patchy", "E3_dynamic")


def run():
    out = {}
    for b in ("A1", "A2", "B", "C", "D"):
        vals = []
        for env_name in PILOT_ENVS:
            for seed in PILOT_SEEDS:
                env = E.ForagingEnv(b, env_name, "R3_intermediate", seed, horizon=400)
                for _ in range(400):
                    env.step([POL.act("P3_explore_revisit", env.observe(i))
                              for i in range(env.n_agents)])
                if b == "A1" or b == "A2":
                    arr = env.substrate.P
                elif b == "B":
                    arr = env.substrate.Tp
                elif b == "C":
                    arr = env.substrate.field_array("memory")
                else:
                    arr = np.zeros(1)
                pos = arr[arr > 1e-12]
                if pos.size:
                    vals.append(float(np.quantile(pos, 0.999)))
        if b == "D":
            scale = 1.0
        else:
            scale = max(1e-6, float(np.max(vals)) if vals else 1.0)
        out[b] = {
            "trace_saturation": scale,
            "pilot_seeds": list(PILOT_SEEDS),
            "pilot_environments": list(PILOT_ENVS),
            "pilot_policy": "P3_explore_revisit",
            "pilot_horizon": 400,
            "statistic": "max over pilots of the 99.9th percentile of positive raw trace",
        }
        print(b, scale)
    path = os.path.join(P.CONFIG_DIR, "trace_calibration.json")
    P.atomic_json(path, out)
    print("wrote", path)
    return out


if __name__ == "__main__":
    run()

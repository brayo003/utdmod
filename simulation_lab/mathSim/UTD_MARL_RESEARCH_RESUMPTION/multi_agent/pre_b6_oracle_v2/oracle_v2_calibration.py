"""
multi_agent/pre_b6_oracle_v2/oracle_v2_calibration.py
=====================================================
ORACLE V2 — Stage 2.5 trace calibration (sender alone, no receiver, outcome-independent).

Runs the dwell-then-rest sender alone on IC-0 for each of the eight frozen configurations and
each registered dwell value T_dwell ∈ {100, 200, 300, 400}.  Records, per step, A and M at every
cell within Manhattan radius 3 of the target.  Applies the registered viability criterion:

    a dwell value is viable if, at some step t_ready <= 500, at least 4 cells within radius 3
    of the target satisfy A < 0.01 and M >= 0.5, in at least 7 of 8 configurations.

Selection: T_dwell* = the smallest viable value; if none is viable, STOP and report Outcome O0
(receiver arms are not run).  No receiver result may influence T_dwell*.

The receiver (agent 1) is pinned to REST for the whole calibration episode so the sender is the
only substrate writer.

READ-ONLY w.r.t. production.
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import oracle_v2_common as OC          # noqa: E402
import ma_runner as R                  # noqa: E402
from faithful_marl_env import REST  # noqa: E402

T_DWELL_GRID = [100, 200, 300, 400]
T_READY_MAX = 500
MIN_ELIGIBLE_CELLS = 4
MIN_VIABLE_CONFIGS = 7
M_THRESH = 0.5
A_THRESH = OC.A_LOW                    # 0.01


def _eligible_count(env, cells) -> int:
    n = 0
    for (x, y) in cells:
        st = env.grid.states[(x, y)]
        if st.activation < A_THRESH and st.memory >= M_THRESH:
            n += 1
    return n


def calibrate_config(config: dict, t_dwell: int, steps: int = 800) -> dict:
    """Run the sender alone on IC-0 for one configuration and one dwell value."""
    target = (int(config["target"][0]), int(config["target"][1]))
    rstart = (int(config["receiver_start"][0]), int(config["receiver_start"][1]))
    cells = OC.radius_cells(target, 3)

    env = OC.make_v2_env("A", 0)
    OC.init_ic0(env, [OC.CENTER, rstart])
    sender = OC.DwellThenRestSender(target, t_dwell)

    counts = []
    t_ready = None
    start_block_max_series = []
    for t in range(steps):
        a_send = sender.act(env.pos[0])
        obs, _r, _d, _ = env.step([a_send, REST])
        c = _eligible_count(env, cells)
        counts.append(int(c))
        if t_ready is None and t < T_READY_MAX and c >= MIN_ELIGIBLE_CELLS:
            t_ready = t + 1
        recv_block = np.asarray(obs[1])[list(OC.M_OBS)]
        start_block_max_series.append(float(max(recv_block)))

    mf = OC.m_field(env)
    af = OC.a_field(env)
    final_cells = [{"x": x, "y": y, "A": float(af[y, x]), "M": float(mf[y, x])}
                   for (x, y) in cells]
    return {
        "config_id": config["id"], "target": [target[0], target[1]],
        "receiver_start": [rstart[0], rstart[1]], "t_dwell": int(t_dwell),
        "n_radius3_cells": len(cells),
        "eligible_count_by_step": counts,
        "t_ready": t_ready,
        "viable": bool(t_ready is not None),
        "max_eligible_count": int(max(counts)) if counts else 0,
        "observed_M_at_start_max": float(max(start_block_max_series)) if start_block_max_series else 0.0,
        "observed_M_at_start_at_t_ready": (float(start_block_max_series[t_ready - 1])
                                           if t_ready else None),
        "M_field_sum": float(mf.sum()),
        "M_field_max": float(mf.max()),
        "M_at_target_final": float(mf[target[1], target[0]]),
        "final_radius3_cells": final_cells,
        "final_state_hash": OC.B._env_state_hash(env),
    }


def run_all(steps: int = 800) -> dict:
    R.configure_runtime()
    t0 = time.time()
    per = []
    for cfg in OC.CONFIGURATIONS:
        for td in T_DWELL_GRID:
            rec = calibrate_config(cfg, td, steps=steps)
            per.append(rec)
            print(f"[{cfg['id']}] T_dwell={td} t_ready={rec['t_ready']} "
                  f"maxElig={rec['max_eligible_count']} Mmax={rec['M_field_max']:.3f} "
                  f"MstartMax={rec['observed_M_at_start_max']:.3e}", flush=True)

    # viability aggregation
    viability = {}
    for td in T_DWELL_GRID:
        rows = [r for r in per if r["t_dwell"] == td]
        n_viable = sum(1 for r in rows if r["viable"])
        viability[str(td)] = {"n_viable_configs": int(n_viable),
                              "viable": bool(n_viable >= MIN_VIABLE_CONFIGS)}
    viable_dwells = [td for td in T_DWELL_GRID if viability[str(td)]["viable"]]
    t_dwell_star = min(viable_dwells) if viable_dwells else None
    t_ready_by_config = {}
    if t_dwell_star is not None:
        for r in per:
            if r["t_dwell"] == t_dwell_star:
                t_ready_by_config[r["config_id"]] = r["t_ready"]

    outcome = "O0" if t_dwell_star is None else "proceed"
    out = {
        "artifact": "ORACLE_V2_CALIBRATION",
        "stage": "2.5",
        "date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "t_dwell_grid": T_DWELL_GRID,
        "criteria": {"t_ready_max": T_READY_MAX, "min_eligible_cells": MIN_ELIGIBLE_CELLS,
                     "min_viable_configs": MIN_VIABLE_CONFIGS, "M_thresh": M_THRESH,
                     "A_thresh": A_THRESH, "radius": 3},
        "viability": viability,
        "viable_dwells": viable_dwells,
        "T_dwell_star": t_dwell_star,
        "t_ready_by_config": t_ready_by_config,
        "outcome": outcome,
        "per_config_dwell": per,
        "elapsed_s": round(time.time() - t0, 3),
    }
    OC.write_json_atomic(os.path.join(_HERE, "ORACLE_V2_CALIBRATION.json"), out)
    return out


if __name__ == "__main__":
    res = run_all()
    print("-" * 70)
    print("viability:", res["viability"])
    print("T_dwell_star:", res["T_dwell_star"])
    print("outcome:", res["outcome"])
    print("elapsed_s:", res["elapsed_s"])

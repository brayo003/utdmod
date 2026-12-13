"""
b6_gate_e_diagnostic.py
=======================
Single-config instrumented diagnostic for the Gate E failure
(E=48.4 vs B=80.0, zero recovery-eligible steps despite M_final=0.7041).

What this script measures (one registered configuration, no training):
  1. Arm E episode with the V2-faithful sender placement (sender starts at CENTER and
     walks axis-first before dwelling), R3 privileged oracle instrumented to log:
       - the cell R3 latched onto (_choose) and when it committed to REST,
       - receiver trajectory tail,
       - per-step A/M at the sender target cell and its four von-Neumann neighbours,
       - per-step grid-wide eligible-cell count (A<0.01 & M>0.1), the best recoverable
         0.3*M among eligible cells EXCLUDING the sender's occupied cell, and that cell.
  2. Arm B (RestSender) "self-trace" oracle probes: a receiver that HARVESTs at its own
     start cell until t_switch then RESTs, for several t_switch values. This bounds the
     receiver-side economic opportunity that exists WITHOUT any sender (a receiver can
     build its own M by harvesting and then resting), which the registered Gate E must
     subtract before attributing any advantage to the sender's trace.

Everything stays inside b6_trace_transfer_v1/. No frozen source is touched.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import b6_common as B6                      # noqa: E402  (activates accelerated backend)
import oracle_v2_common as V2C              # noqa: E402
from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402

OUT = os.path.join(_HERE, "gate_e_diagnostic.json")
CENTER = B6.C.CENTER
MOVES = (MOVE_N, MOVE_S, MOVE_E, MOVE_W)


# --------------------------------------------------------------------------- helpers
def fields(env):
    A = V2C.a_field(env)
    M = V2C.m_field(env)
    return A, M


def eligible_mask(A, M):
    return (A < V2C.A_LOW) & (M > V2C.M_REC)


def cell(A, M, x, y):
    return float(A[y, x]), float(M[y, x])


class LoggedR3(V2C.R3EconomicBound):
    """R3 with instrumentation: record the chosen cell and the commit step."""

    def __init__(self, t_ready):
        super().__init__(t_ready)
        self.chosen_cell = None
        self.choose_step = None

    def _choose(self, env):
        self.chosen_step = int(env.t)
        c = super()._choose(env)
        self.chosen_cell = tuple(c)
        return c


class RestAfter:
    """Privileged-style no-sender oracle probe: HARVEST at start until t_switch, then REST."""

    name = "RestAfter"

    def __init__(self, t_switch: int):
        self.t_switch = int(t_switch)

    def act(self, env, obs) -> int:
        return HARVEST if int(env.t) < self.t_switch else REST


# --------------------------------------------------------------------------- arm E run
def run_arm_e(config, t_dwell=400, t_ready=484, seed=0):
    target = tuple(config["target"])
    recv0 = tuple(config["receiver_start"])
    env = B6.make_b6_env("E", seed=seed, t_dwell=t_dwell)
    # V2-faithful placement: sender starts at CENTER (walks before dwelling).
    obs = B6.init_ic0(env, sender_pos=CENTER, receiver_pos=recv0)
    sender = B6.make_sender("E", target=target, t_dwell=t_dwell)
    r3 = LoggedR3(t_ready=t_ready)

    log = []
    r_h = r_rec = 0.0
    elig_steps = 0
    first_elig = None
    recv_traj = []
    for t in range(B6.STEPS):
        a_s = sender.act(tuple(env.pos[0]))
        a_r = int(r3.act(env, obs[1]))
        obs, _rw, _dn, _ = env.step([a_s, a_r])
        rec = env.last_records[1]
        r_h += float(rec["harvest"])
        r_rec += float(rec["recovery"])
        if rec["recovery_eligible"]:
            elig_steps += 1
            if first_elig is None:
                first_elig = t + 1
        recv_traj.append([int(env.pos[1][0]), int(env.pos[1][1])])

        A, M = fields(env)
        em = eligible_mask(A, M)
        # exclude the sender's occupied cell: the receiver can never co-locate
        sx, sy = int(env.pos[0][0]), int(env.pos[0][1])
        em2 = em.copy()
        em2[sy, sx] = False
        n_elig_total = int(em.sum())
        if em2.any():
            vals = np.where(em2, 0.3 * M, -np.inf)
            iy, ix = np.unravel_index(int(np.argmax(vals)), vals.shape)
            best_cell, best_v = [int(ix), int(iy)], float(vals[iy, ix])
        else:
            best_cell, best_v = None, float("nan")
        tx, ty = target
        row = {
            "t": t + 1,
            "recv": list(env.pos[1]),
            "a_r": int(a_r),
            "A_t": float(A[ty, tx]), "M_t": float(M[ty, tx]),
            "A_nb": [float(M[ty + dy, tx]) * 0 + float(A[ty + dy, tx]) if 0 <= ty + dy < env.h else None
                     for dy in (-1, 1)],
            "A_nbwe": [float(A[ty, tx + dx]) if 0 <= tx + dx < env.w else None for dx in (-1, 1)],
            "M_nbns": [float(M[ty + dy, tx]) if 0 <= ty + dy < env.h else None for dy in (-1, 1)],
            "M_nbwe": [float(M[ty, tx + dx]) if 0 <= tx + dx < env.w else None for dx in (-1, 1)],
            "recv_A": float(rec["A_here"]), "recv_M": float(rec["M_here"]),
            "recv_elig": bool(rec["recovery_eligible"]),
            "n_elig_total": n_elig_total,
            "best_avail_cell": best_cell, "best_avail_v": best_v,
        }
        log.append(row)

    return {
        "config_id": config.get("config_id", config.get("id")),
        "target": list(target), "receiver_start": list(recv0),
        "t_dwell": t_dwell, "t_ready": t_ready,
        "r3_chosen_cell": list(r3.chosen_cell) if r3.chosen_cell else None,
        "r3_choose_step": r3.chosen_step,
        "r3_committed_at": r3.committed_at,
        "receiver_final_pos": list(env.pos[1]),
        "sender_final_pos": list(env.pos[0]),
        "sender_harvests": int(sender.harvests),
        "r_harvest": round(r_h, 6), "r_recovery": round(r_rec, 6),
        "r_total": round(r_h + r_rec, 6),
        "eligible_steps": elig_steps, "first_eligible_step": first_elig,
        "receiver_move_steps": int(sum(1 for r in log if r["a_r"] in MOVES)),
        "receiver_rest_steps": int(sum(1 for r in log if r["a_r"] == REST)),
        "receiver_harvest_steps": int(sum(1 for r in log if r["a_r"] == HARVEST)),
        "steps": log,
    }


# --------------------------------------------------------------------------- arm B probes
def run_arm_b_probe(config, t_switch, t_dwell=400, seed=0):
    recv0 = tuple(config["receiver_start"])
    env = B6.make_b6_env("B", seed=seed, t_dwell=t_dwell)
    obs = B6.init_ic0(env, sender_pos=CENTER, receiver_pos=recv0)
    sender = B6.make_sender("B", target=tuple(config["target"]), t_dwell=t_dwell)
    pol = RestAfter(t_switch)
    r_h = r_rec = 0.0
    elig = 0
    for _t in range(B6.STEPS):
        a_s = sender.act(tuple(env.pos[0]))
        a_r = int(pol.act(env, obs[1]))
        obs, _rw, _dn, _ = env.step([a_s, a_r])
        rec = env.last_records[1]
        r_h += float(rec["harvest"])
        r_rec += float(rec["recovery"])
        elig += int(bool(rec["recovery_eligible"]))
    A, M = fields(env)
    x, y = env.pos[1]
    return {
        "t_switch": t_switch,
        "r_harvest": round(r_h, 6), "r_recovery": round(r_rec, 6),
        "r_total": round(r_h + r_rec, 6),
        "eligible_steps": elig,
        "recv_final": list(env.pos[1]),
        "recv_final_M": float(M[y, x]), "recv_final_A": float(A[y, x]),
    }


# --------------------------------------------------------------------------- main
def main():
    t0 = time.time()
    cfg = B6.CONFIGURATIONS[0]
    print(f"config: {cfg.get('config_id', cfg.get('id'))} target={cfg['target']} "
          f"recv_start={cfg['receiver_start']}  (sender starts at CENTER={CENTER})")

    print("running instrumented Arm E episode ...")
    arm_e = run_arm_e(cfg, t_dwell=400, t_ready=484, seed=0)
    print(f"  R3 chose cell {arm_e['r3_chosen_cell']} at step {arm_e['r3_choose_step']}, "
          f"committed at {arm_e['r3_committed_at']}")
    print(f"  receiver final pos {arm_e['receiver_final_pos']}, sender final {arm_e['sender_final_pos']}, "
          f"sender harvests {arm_e['sender_harvests']}")
    print(f"  r_total={arm_e['r_total']}  harvest={arm_e['r_harvest']}  recovery={arm_e['r_recovery']}"
          f"  elig_steps={arm_e['eligible_steps']}  first_elig={arm_e['first_eligible_step']}")

    # summarize the eligible landscape from the per-step log
    best_v_series = [r["best_avail_v"] for r in arm_e["steps"] if r["best_avail_v"] == r["best_avail_v"]]
    n_elig_series = [r["n_elig_total"] for r in arm_e["steps"]]
    print(f"  grid-wide eligible cells: max={max(n_elig_series)} "
          f"steps_with_any={sum(1 for n in n_elig_series if n > 0)}")
    if best_v_series:
        print(f"  best available (sender-cell-excluded) recovery rate/step: "
              f"max={max(best_v_series):.4f} last={best_v_series[-1]:.4f}")
    # neighbour M around target, final step
    last = arm_e["steps"][-1]
    print(f"  final target A/M: {last['A_t']:.4f}/{last['M_t']:.4f}")
    print(f"  final neighbour M (N,S,W,E): {last['M_nbns']} {last['M_nbwe']}")
    # receiver self-cell substrate at end
    print(f"  receiver final-cell A/M: {last['recv_A']:.4f}/{last['recv_M']:.4f}")

    print("running Arm B self-trace oracle probes ...")
    probes = []
    for ts in (200, 300, 400, 500, 600):
        p = run_arm_b_probe(cfg, ts)
        probes.append(p)
        print(f"  t_switch={ts}: total={p['r_total']} harvest={p['r_harvest']} "
              f"recovery={p['r_recovery']} elig={p['eligible_steps']} "
              f"finalM={p['recv_final_M']:.4f} finalA={p['recv_final_A']:.4f}")

    out = {"arm_e_single_config": arm_e, "arm_b_self_trace_probes": probes,
           "elapsed_sec": round(time.time() - t0, 1)}
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2)
    print(f"written: {OUT}  elapsed={out['elapsed_sec']}s")


if __name__ == "__main__":
    main()

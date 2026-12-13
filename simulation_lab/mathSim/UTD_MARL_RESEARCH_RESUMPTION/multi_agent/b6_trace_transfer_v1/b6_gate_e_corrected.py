"""
b6_gate_e_corrected.py
======================
Corrected Gate E: privileged-oracle economic feasibility, evaluated as the
SENDER-CAUSED increment rather than the conflated oracle-vs-harvest-baseline delta.

Registered stop rule (B6_TRACE_TRANSFER_SPEC.md §7):
    If the privileged oracle cannot obtain a productive advantage over the matched
    no-sender baseline, STOP — the task has no demonstrated economic opportunity
    under this trace.

The matched comparison is therefore:
    delta_sender = oracle_best(arm A, sender trace present)
                 - oracle_best(arm B, no sender footprint at all)
using the SAME privileged receiver controller and matched configurations/seeds.

Privileged receiver controller used: RestAfter(t_switch) — harvest in place until
t_switch, then REST.  The single-config diagnostic (gate_e_diagnostic.json) showed
this is where the recoverable value lies: the receiver's own harvest-built M
(self-trace), worth ~0.28/step while resting, versus at most ~0.041/step on the
sender's trace-adjacent cells (dominated by ordinary harvest at 0.1/step), with the
sender's high-M target cell permanently occupied by the resting sender.

Also recorded per configuration (arm A): M/A at the sender target cell and its four
neighbours at episode end, to verify the neighbour-domination argument config by
config, and the receiver's final self-cell M/A.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import b6_common as B6                      # noqa: E402
import oracle_v2_common as V2C              # noqa: E402
from faithful_marl_env import HARVEST, REST  # noqa: E402

OUT = os.path.join(_HERE, "gate_e_corrected.json")
CENTER = B6.C.CENTER
T_SWITCH = 500            # best probe from the single-config diagnostic sweep
CEILING = 80.0            # harvest-only ceiling: 800 steps x 0.1 yield


class RestAfter:
    name = "RestAfter"

    def __init__(self, t_switch: int):
        self.t_switch = int(t_switch)

    def act(self, env, obs) -> int:
        return HARVEST if int(env.t) < self.t_switch else REST


def run_episode(arm: str, config, t_switch: int, seed: int = 0):
    target = tuple(config["target"])
    recv0 = tuple(config["receiver_start"])
    env = B6.make_b6_env(arm, seed=seed, t_dwell=400)
    obs = B6.init_ic0(env, sender_pos=CENTER, receiver_pos=recv0)
    sender = B6.make_sender(arm, target=target, t_dwell=400)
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
    A = V2C.a_field(env)
    M = V2C.m_field(env)
    tx, ty = target
    rx, ry = env.pos[1]
    nb = {}
    for label, (nx, ny) in {"N": (tx, ty - 1), "S": (tx, ty + 1),
                            "W": (tx - 1, ty), "E": (tx + 1, ty)}.items():
        if 0 <= nx < env.w and 0 <= ny < env.h:
            nb[label] = {"A": float(A[ny, nx]), "M": float(M[ny, nx])}
    return {
        "arm": arm, "t_switch": t_switch,
        "r_harvest": round(r_h, 6), "r_recovery": round(r_rec, 6),
        "r_total": round(r_h + r_rec, 6),
        "eligible_steps": elig,
        "target_final": {"A": float(A[ty, tx]), "M": float(M[ty, tx])},
        "target_neighbours_final": nb,
        "neighbour_max_M": round(max((v["M"] for v in nb.values()), default=0.0), 6),
        "neighbour_max_recovery_rate": round(
            0.3 * max((v["M"] for v in nb.values()), default=0.0), 6),
        "receiver_final_pos": list(env.pos[1]),
        "receiver_final_cell": {"A": float(A[ry, rx]), "M": float(M[ry, rx])},
        "sender_harvests": int(getattr(sender, "harvests", 0)),
    }


def run_r0_baseline(arm: str, config, seed: int = 0):
    target = tuple(config["target"])
    recv0 = tuple(config["receiver_start"])
    env = B6.make_b6_env(arm, seed=seed, t_dwell=400)
    obs = B6.init_ic0(env, sender_pos=CENTER, receiver_pos=recv0)
    sender = B6.make_sender(arm, target=target, t_dwell=400)
    pol = V2C.R0LocalHarvest()
    r_h = r_rec = 0.0
    for _t in range(B6.STEPS):
        a_s = sender.act(tuple(env.pos[0]))
        a_r = int(pol.act(env, obs[1]))
        obs, _rw, _dn, _ = env.step([a_s, a_r])
        rec = env.last_records[1]
        r_h += float(rec["harvest"])
        r_rec += float(rec["recovery"])
    return {"arm": arm, "r_harvest": round(r_h, 6), "r_recovery": round(r_rec, 6),
            "r_total": round(r_h + r_rec, 6)}


def main():
    t0 = time.time()
    chk = B6.verify_sources()
    assert chk["all_ok"], "source integrity FAILED before corrected Gate E"

    per_config = []
    deltas = []
    self_trace_deltas = []
    for cfg in B6.CONFIGURATIONS:
        cid = cfg.get("config_id", cfg.get("id"))
        a = run_episode("A", cfg, T_SWITCH)
        b = run_episode("B", cfg, T_SWITCH)
        r0b = run_r0_baseline("B", cfg)
        r0a = run_r0_baseline("A", cfg)
        d = round(a["r_total"] - b["r_total"], 6)
        deltas.append(d)
        self_trace_deltas.append(round(b["r_total"] - r0b["r_total"], 6))
        per_config.append({
            "config_id": cid, "target": cfg["target"],
            "receiver_start": cfg["receiver_start"],
            "oracle_A": a, "oracle_B": b,
            "r0_baseline_A": r0a, "r0_baseline_B": r0b,
            "delta_sender_caused": d,
            "delta_self_trace_B": round(b["r_total"] - r0b["r_total"], 6),
        })
        print(f"{cid}: oracleA={a['r_total']:.3f} oracleB={b['r_total']:.3f} "
              f"delta_sender={d:+.3f}  r0A={r0a['r_total']:.3f} r0B={r0b['r_total']:.3f} "
              f"selftraceB={b['r_total']-r0b['r_total']:+.3f}  "
              f"nbMaxM={a['neighbour_max_M']:.4f} nbRate={a['neighbour_max_recovery_rate']:.4f}")

    mean_delta = float(np.mean(deltas))
    n_pos = int(sum(1 for d in deltas if d > 0))
    mean_self = float(np.mean(self_trace_deltas))
    gate_pass = (mean_delta >= 5.0) and (n_pos >= 5)
    nb_rate_max = max(p["oracle_A"]["neighbour_max_recovery_rate"] for p in per_config)

    summary = {
        "gate": "E_corrected",
        "comparison": "privileged RestAfter(500) oracle in arm A (sender trace present) "
                      "minus the same oracle in arm B (RestSender, no footprint)",
        "t_switch": T_SWITCH,
        "mean_delta_sender_caused": round(mean_delta, 6),
        "n_positive_configs": n_pos,
        "n_configs": len(B6.CONFIGURATIONS),
        "threshold_mean_delta": 5.0,
        "threshold_n_positive": 5,
        "gate_pass": gate_pass,
        "mean_self_trace_advantage_arm_B": round(mean_self, 6),
        "harvest_ceiling": CEILING,
        "max_target_neighbour_recovery_rate": round(nb_rate_max, 6),
        "harvest_rate": 0.1,
        "neighbour_rate_dominated_by_harvest": bool(nb_rate_max < 0.1),
        "per_config": per_config,
        "source_integrity_pre": {"all_ok": True, "n_sources": len(chk["checks"])},
        "elapsed_sec": round(time.time() - t0, 1),
    }
    print()
    print(f"mean sender-caused delta = {mean_delta:+.4f} (threshold >= 5.0), "
          f"positive in {n_pos}/{len(B6.CONFIGURATIONS)} configs")
    print(f"mean arm-B self-trace advantage over R0 baseline = {mean_self:+.4f}")
    print(f"max sender-trace neighbour recovery rate = {nb_rate_max:.4f} "
          f"(harvest rate = 0.1) dominated={nb_rate_max < 0.1}")
    print(f"GATE E (corrected): {'PASS' if gate_pass else 'FAIL'}")

    with open(OUT, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"written: {OUT}  elapsed={summary['elapsed_sec']}s")


if __name__ == "__main__":
    main()

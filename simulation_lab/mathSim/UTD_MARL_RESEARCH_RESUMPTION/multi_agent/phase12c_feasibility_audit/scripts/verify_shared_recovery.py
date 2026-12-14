"""
PHASE 12C — Stage 1 empirical verification: can BOTH agents individually receive recovery
reward from the SAME shared (co-built) cell under the frozen environment?

This is the audit question Phase 12C must answer before any Stage-2 controlled experiment:
a combined pair benefit does not automatically imply both agents can individually benefit.

Method (identical in kind to the Phase-12 economics audit):
  * frozen env through `p12_common.run_episode` (SCE baseline arithmetic, read-only),
  * co-location is imposed at reset exactly as the Phase-12 joint-deposition arm did
    (both agents seeded at CENTER) — Stage 1 measures the ENVIRONMENT'S permission, not the
    natural emergence of co-location (which the trajectory scan measures separately),
  * four arms:
      A_both_rest     — co-harvest CENTER 400 steps, then BOTH agents rest on CENTER.
                        Tests simultaneous shared-cell recovery (co-seeded occupancy).
      B_sequential    — co-harvest 400; agent 0 rests CENTER t in [400,600), then vacates
                        and rests elsewhere; agent 1 keeps harvesting until t=600, then rests
                        CENTER. Tests SEQUENTIAL shared-cell recovery by both agents — the
                        arrangement that is reachable by natural movement (agents take turns).
      C_gate_conflict — co-harvest 400; agent 0 rests CENTER for the rest of the horizon
                        while agent 1 CONTINUES harvesting CENTER. Tests whether ongoing
                        harvesting at the shared cell blocks the resting agent's recovery
                        gate (activation A < 0.01).
      D_self_single   — single-agent control: agent 0 alone builds CENTER (agent 1 rests
                        far away at (16,4) without depositing) for 400 steps, then rests
                        CENTER. Gives the single-sender recovery scale for comparison.

Outputs per arm: each agent's total reward, recovery component, eligible steps, and the
final M at CENTER. Written to results/phase12c_shared_recovery_check.json.
"""
from __future__ import annotations

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_P12 = os.path.join(os.path.dirname(os.path.dirname(_HERE)), "phase12_substrate_economics")
for _p in (_P12, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p12_common as P                                   # noqa: E402
from faithful_marl_env import HARVEST, REST              # noqa: E402

CENTER = P.CENTER
FAR = (16, 4)
D = 400
RESULTS = os.path.join(os.path.dirname(_HERE), "results")
os.makedirs(RESULTS, exist_ok=True)


def at(target, action):
    """Policy: move toward `target`, then emit `action` forever."""
    def fn(t, pos, env):
        if tuple(pos) != target:
            return P.move_toward(pos, target)
        return action
    return fn


def until(t_switch, inner, after):
    def fn(t, pos, env):
        return inner(t, pos, env) if t < t_switch else after(t, pos, env)
    return fn


def summarize(ep):
    a0, a1 = ep["agents"][0], ep["agents"][1]
    return {
        "agent0": {"total": a0["total"], "recovery": a0["recovery"],
                   "eligible_steps": a0["eligible_steps"], "harvest": a0["harvest"]},
        "agent1": {"total": a1["total"], "recovery": a1["recovery"],
                   "eligible_steps": a1["eligible_steps"], "harvest": a1["harvest"]},
        "combined_total": a0["total"] + a1["total"],
        "combined_recovery": a0["recovery"] + a1["recovery"],
        "combined_eligible_steps": a0["eligible_steps"] + a1["eligible_steps"],
        "final_M_center": ep["final_M_center"],
    }


def main():
    src = P.verify_sources()
    out = {"meta": {"phase": "12C-stage1", "module": "shared_recovery_verification",
                    "source_integrity_all_ok": src["all_ok"], "dwell": D,
                    "note": "frozen env; co-location imposed at reset exactly as the "
                            "Phase-12 joint-deposition arm; measures environmental permission, "
                            "not natural emergence"}}

    # Arm A: both rest on the co-built cell simultaneously (co-seeded occupancy).
    epA = P.run_episode(until(D, at(CENTER, HARVEST), at(CENTER, REST)),
                        until(D, at(CENTER, HARVEST), at(CENTER, REST)),
                        initial_resource=100.0,
                        sender_start=CENTER, receiver_start=CENTER)
    out["A_both_rest_on_shared_cell"] = summarize(epA)

    # Arm B: sequential rest on the same co-built cell (naturally reachable arrangement:
    # agent 0 rests first, vacates; agent 1 rests afterwards).
    a0_seq = until(D, at(CENTER, HARVEST),
                   until(D + 200, at(CENTER, REST), at((16, 12), REST)))
    a1_seq = until(D + 200, at(CENTER, HARVEST), at(CENTER, REST))

    epB = P.run_episode(a0_seq, a1_seq, initial_resource=100.0,
                        sender_start=CENTER, receiver_start=CENTER)
    out["B_sequential_rest_on_shared_cell"] = summarize(epB)

    # Arm B2: CLEAN sequential sharing — during agent 0's resting window the partner vacates
    # and harvests ELSEWHERE, so no HARVEST occurs at the shared cell until agent 1's own
    # resting window. This isolates sequential dual recovery from gate blocking.
    a0_b2 = until(D, at(CENTER, HARVEST),
                 until(D + 200, at(CENTER, REST), at((16, 12), REST)))
    a1_b2 = until(D, at(CENTER, HARVEST),
                 until(D + 200, at((16, 12), HARVEST), at(CENTER, REST)))
    epB2 = P.run_episode(a0_b2, a1_b2, initial_resource=100.0,
                         sender_start=CENTER, receiver_start=CENTER)
    out["B2_clean_sequential_rest_on_shared_cell"] = summarize(epB2)

    # Arm C: resting agent shares the cell with an agent that keeps harvesting it.
    epC = P.run_episode(until(D, at(CENTER, HARVEST), at(CENTER, REST)),
                        at(CENTER, HARVEST),
                        initial_resource=100.0,
                        sender_start=CENTER, receiver_start=CENTER)
    out["C_rest_while_other_keeps_harvesting"] = summarize(epC)

    # Arm E: ADJACENCY sharing — both agents vacate the co-built cell to the two cells
    # immediately north/south of it and rest there. This is the configuration that natural
    # movement CAN reach (no same-cell occupancy, no corridor crossing): it tests whether
    # strong joint deposition raises neighbour-cell M above the recovery gate so that BOTH
    # agents draw recovery from the same deposition site simultaneously.
    a0_e = until(D, at(CENTER, HARVEST), at((16, 15), REST))
    a1_e = until(D, at(CENTER, HARVEST), at((16, 17), REST))
    epE = P.run_episode(a0_e, a1_e, initial_resource=100.0,
                        sender_start=CENTER, receiver_start=CENTER)
    out["E_adjacent_rest_around_shared_cell"] = summarize(epE)

    # Arm D: single-builder control (agent 1 rests far away, deposits nothing).
    epD = P.run_episode(until(D, at(CENTER, HARVEST), at(CENTER, REST)), at(FAR, REST),
                        initial_resource=100.0,
                        sender_start=CENTER, receiver_start=FAR)
    out["D_single_builder_control"] = summarize(epD)

    out["_derived"] = {
        "both_agents_recovered_simultaneous_arm":
            bool(out["A_both_rest_on_shared_cell"]["agent0"]["recovery"] > 0.0 and
                 out["A_both_rest_on_shared_cell"]["agent1"]["recovery"] > 0.0),
        "both_agents_recovered_sequential_arm":
            bool(out["B2_clean_sequential_rest_on_shared_cell"]["agent0"]["recovery"] > 0.0 and
                 out["B2_clean_sequential_rest_on_shared_cell"]["agent1"]["recovery"] > 0.0),
        "resting_blocked_while_other_harvests":
            (out["C_rest_while_other_keeps_harvesting"]["agent0"]["eligible_steps"]
             < out["A_both_rest_on_shared_cell"]["agent0"]["eligible_steps"]),
        "adjacency_dual_recovery_both_agents":
            bool(out["E_adjacent_rest_around_shared_cell"]["agent0"]["recovery"] > 0.0 and
                 out["E_adjacent_rest_around_shared_cell"]["agent1"]["recovery"] > 0.0),
        "recovery_per_agent_joint_minus_singlebuilder": {
            "agent0": out["A_both_rest_on_shared_cell"]["agent0"]["recovery"]
                      - out["D_single_builder_control"]["agent0"]["recovery"],
            "agent1": out["A_both_rest_on_shared_cell"]["agent1"]["recovery"]
                      - out["D_single_builder_control"]["agent1"]["recovery"],
        },
    }

    path = os.path.join(RESULTS, "phase12c_shared_recovery_check.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print("wrote", path)
    print(json.dumps({k: v for k, v in out.items() if not k.startswith("_")}, indent=1)[:2000])
    print("derived:", json.dumps(out["_derived"], indent=1))
    return out


if __name__ == "__main__":
    main()

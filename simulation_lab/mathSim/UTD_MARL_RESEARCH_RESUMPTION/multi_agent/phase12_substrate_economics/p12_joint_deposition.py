"""
p12_joint_deposition.py
=======================
PHASE 12 — Phase-E supplementary: the STRONGEST possible inter-agent regime.

The crux sweep showed that when the sender dwells (t_d) SHORTER than the receiver harvests,
the receiver's own (self-built) M at its cell is >= the sender's trace M, so the sender's
marginal value is a small activation-timing effect (+4.76).  Structurally the receiver must
harvest >= t_d steps (it must arrive after the sender vacates), so single-depositor
self-conditioning is always competitive.

This script tests the one regime that could break that bound: JOINT deposition.  Two agents
harvest the SAME cell together, so the shared cell accumulates M ~1.5-2x faster than either
could alone.  One agent then vacates and continues (selfish), the other rests on the co-built
cell.  We ask: (i) does the resting agent beat its own-alone alternative, and (ii) do BOTH
agents benefit relative to the both-harvest baseline?

Read-only w.r.t. all frozen production sources.  Writes results/phase12_joint_deposition.json.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p12_common as P                                    # noqa: E402
from faithful_marl_env import HARVEST, REST               # noqa: E402

CENTER = P.CENTER
RCV = P.RECEIVER_START
VACATE_TO = (16, 12)
D = 400


def harvest_at(target, t_switch, after):
    """HARVEST at `target` until t_switch, then do `after(pos)`."""
    def fn(t, pos, env):
        if t < t_switch:
            if tuple(pos) != target:
                return P.move_toward(pos, target)
            return HARVEST
        return after(pos)
    return fn


def rest_after_move(target):
    def after(pos):
        if tuple(pos) != target:
            return P.move_toward(pos, target)
        return REST
    return after


def harvest_forever():
    return lambda pos: HARVEST


def harvest_at_new(target):
    def after(pos):
        if tuple(pos) != target:
            return P.move_toward(pos, target)
        return HARVEST
    return after


def _both(ep):
    return {"sender": ep["agents"][0], "receiver": ep["agents"][1],
            "combined_total": ep["agents"][0]["total"] + ep["agents"][1]["total"]}


def run(a0fn, a1fn, R, sup=()):
    return P.run_episode(a0fn, a1fn, steps=P.STEPS, initial_resource=R, suppress=sup,
                         sender_start=CENTER, receiver_start=CENTER)


def main():
    src = P.verify_sources()
    out = {"meta": {"phase": 12, "module": "joint_deposition",
                    "source_integrity_all_ok": src["all_ok"], "dwell": D,
                    "note": "both agents co-harvest CENTER for D steps; the interaction is what "
                            "happens after (one vacates, one rests on the co-built cell)"}}

    for R in (100.0, 1.0):
        rlab = str(R)
        block = {}
        # baseline: each agent harvests its OWN cell for the full horizon
        ep_bl = P.run_episode(lambda t, pos, env: HARVEST, lambda t, pos, env: HARVEST,
                              steps=P.STEPS, initial_resource=R,
                              sender_start=CENTER, receiver_start=RCV)
        block["both_local_baseline"] = _both(ep_bl)

        # joint regime A: agent0 vacates & keeps harvesting; agent1 rests on co-built CENTER
        epA = run(harvest_at(CENTER, D, harvest_at_new(VACATE_TO)),
                  harvest_at(CENTER, D, rest_after_move(CENTER)), R)
        block["A_sender_harvests_receiver_rests"] = _both(epA)

        # joint regime B: agent0 vacates & rests; agent1 rests on co-built CENTER
        epB = run(harvest_at(CENTER, D, rest_after_move(VACATE_TO)),
                  harvest_at(CENTER, D, rest_after_move(CENTER)), R)
        block["B_sender_rests_receiver_rests"] = _both(epB)

        # control: co-harvest with agent0 impulse suppressed (agent1 rests on a NO-trace cell)
        epC = run(harvest_at(CENTER, D, harvest_at_new(VACATE_TO)),
                  harvest_at(CENTER, D, rest_after_move(CENTER)), R, sup=(0,))
        block["C_suppress_receiver_rests"] = _both(epC)

        # reference: agent1 alone (no joint deposition): harvest own cell D, then rest there
        epS = P.run_episode(harvest_at(CENTER, D, rest_after_move(VACATE_TO)),
                            harvest_at(RCV, D, rest_after_move(RCV)),
                            steps=P.STEPS, initial_resource=R,
                            sender_start=CENTER, receiver_start=RCV)
        block["S_receiver_self_conditions"] = _both(epS)

        r_trace = block["A_sender_harvests_receiver_rests"]["receiver"]["total"]
        r_supp = block["C_suppress_receiver_rests"]["receiver"]["total"]
        r_self = block["S_receiver_self_conditions"]["receiver"]["total"]
        block["_derived"] = {
            "receiver_joint_minus_suppress": r_trace - r_supp,
            "receiver_joint_minus_self": r_trace - r_self,
            "receiver_joint_minus_local": r_trace - block["both_local_baseline"]["receiver"]["total"],
            "combined_jointA_minus_both_local":
                block["A_sender_harvests_receiver_rests"]["combined_total"]
                - block["both_local_baseline"]["combined_total"],
            "combined_jointB_minus_both_local":
                block["B_sender_rests_receiver_rests"]["combined_total"]
                - block["both_local_baseline"]["combined_total"],
        }
        out[rlab] = block

    outp = os.path.join(P.out_dir("results"), "phase12_joint_deposition.json")
    P.write_json_atomic(outp, out)
    print(f"wrote {outp} ({os.path.getsize(outp)} bytes)")
    for R in ("100.0", "1.0"):
        d = out[R]["_derived"]
        print(f"R={R}: recv joint-self={d['receiver_joint_minus_self']:+.4f} "
              f"joint-local={d['receiver_joint_minus_local']:+.4f} "
              f"combA-bothlocal={d['combined_jointA_minus_both_local']:+.4f} "
              f"combB-bothlocal={d['combined_jointB_minus_both_local']:+.4f}")
    return out


if __name__ == "__main__":
    main()

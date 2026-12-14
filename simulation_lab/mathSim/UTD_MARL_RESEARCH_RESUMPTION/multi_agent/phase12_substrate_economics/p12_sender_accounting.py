"""
p12_sender_accounting.py
========================
PHASE 12 — supplementary Phase-E accounting: the SENDER's own return.

`p12_experiments.phase_D2` stored only the receiver's aggregates.  Phase E additionally needs the
SENDER's return, to test whether the trace regime is (a) receiver-favourable only, (b) combined-
favourable, or (c) mutually favourable.  This script runs the *same* frozen episodes as D2 but
records BOTH agents, under two sender schedules that differ ONLY in what the sender does after it
vacates the trace cell:

    sender_rest      : dwell at CENTER for td, vacate to (16,12), then REST   (D2 schedule)
    sender_continue  : dwell at CENTER for td, vacate to (16,12), then HARVEST (selfish continuation)

The sender_continue schedule bounds the sender's true opportunity cost of "making" a trace: if the
sender can keep harvesting at a fresh full cell, its only cost is the 4-step relocation.

Read-only w.r.t. all frozen production sources.  No coefficients, equations, rewards, observations
or actions are modified.  Writes results/phase12_sender_accounting.json.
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
TD = 400
T_MOVE = TD + 90


def sender_rest(t_dwell):
    def fn(t, pos, env):
        if t < t_dwell:
            return HARVEST
        if tuple(pos) != VACATE_TO:
            return P.move_toward(pos, VACATE_TO)
        return REST
    return fn


def sender_continue(t_dwell):
    def fn(t, pos, env):
        if t < t_dwell:
            return HARVEST
        if tuple(pos) != VACATE_TO:
            return P.move_toward(pos, VACATE_TO)
        return HARVEST
    return fn


def receiver_local():
    return lambda t, pos, env: HARVEST


def receiver_harvest_then_rest(t_move):
    def fn(t, pos, env):
        if t < t_move:
            return HARVEST
        if tuple(pos) != CENTER:
            return P.move_toward(pos, CENTER)
        return REST
    return fn


def _both(ep):
    return {"sender": ep["agents"][0], "receiver": ep["agents"][1],
            "combined_total": ep["agents"][0]["total"] + ep["agents"][1]["total"]}


def run(sfn, rfn, R, sup=()):
    return P.run_episode(sfn, rfn, steps=P.STEPS, initial_resource=R, suppress=sup,
                         sender_start=CENTER, receiver_start=RCV)


def main():
    src = P.verify_sources()
    out = {"meta": {"phase": 12, "module": "sender_receiver_accounting",
                    "source_integrity_all_ok": src["all_ok"], "t_dwell": TD, "t_move": T_MOVE,
                    "note": ("both agents recorded; sender schedules differ only after vacating "
                             "the trace cell")}}

    for R in (100.0, 1.0):
        rlab = str(R)
        block = {}
        # combined BOTH-LOCAL baseline (each agent harvests its own cell for the full horizon)
        ep_bl = run(receiver_local(), receiver_local(), R)
        block["both_local_baseline"] = _both(ep_bl)

        for sname, sfn in (("rest", sender_rest(TD)), ("continue", sender_continue(TD))):
            sres = {}
            ep_loc = run(sfn, receiver_local(), R)
            sres["receiver_local"] = _both(ep_loc)
            ep_tr = run(sfn, receiver_harvest_then_rest(T_MOVE), R)
            sres["receiver_trace"] = _both(ep_tr)
            ep_sup = run(sfn, receiver_harvest_then_rest(T_MOVE), R, sup=(0,))
            sres["receiver_trace_suppress"] = _both(ep_sup)
            block[f"sender_{sname}"] = sres

        # paired accounting
        for sname in ("rest", "continue"):
            b = block[f"sender_{sname}"]
            block[f"accounting_sender_{sname}"] = {
                "sender_return": b["receiver_trace"]["sender"]["total"],
                "receiver_trace_return": b["receiver_trace"]["receiver"]["total"],
                "receiver_local_return": b["receiver_local"]["receiver"]["total"],
                "combined_trace": b["receiver_trace"]["combined_total"],
                "combined_local": b["receiver_local"]["combined_total"],
                "both_local_combined": block["both_local_baseline"]["combined_total"],
                "receiver_gain_vs_local": (b["receiver_trace"]["receiver"]["total"]
                                           - b["receiver_local"]["receiver"]["total"]),
                "sender_gain_vs_local": (b["receiver_trace"]["sender"]["total"]
                                         - b["receiver_local"]["sender"]["total"]),
                "combined_gain_vs_local": (b["receiver_trace"]["combined_total"]
                                           - b["receiver_local"]["combined_total"]),
                "combined_gain_vs_both_local": (b["receiver_trace"]["combined_total"]
                                                - block["both_local_baseline"]["combined_total"]),
                "sender_marginal_recovery": (b["receiver_trace"]["receiver"]["recovery"]
                                             - b["receiver_trace_suppress"]["receiver"]["recovery"]),
            }
        out[rlab] = block

    outp = os.path.join(P.out_dir("results"), "phase12_sender_accounting.json")
    P.write_json_atomic(outp, out)
    print(f"wrote {outp} ({os.path.getsize(outp)} bytes)")
    return out


if __name__ == "__main__":
    main()

"""
p12_selfcondition_control.py
============================
PHASE 12 — decisive "avoid false positive" control (spec §5).

The crux sweep (p12_experiments.phase_D2) showed the non-idle TRACE arm (receiver harvests
locally, then relocates to the sender's trace cell and RESTs) beats the best LOCAL baseline.
That comparison ALONE does not establish a *substrate-mediated* benefit: the receiver also
deposits M at its OWN cell while harvesting, so it might reproduce the gain by resting at its
own cell (SELF-CONDITIONING) — the confound the previous audit flagged.

This script isolates the sender's *spatial* contribution by adding the missing arm:

    self_own : receiver harvests RCV for T_MOVE steps, then RESTs at RCV (its own self-trace)
    trace_hrest : receiver harvests RCV for T_MOVE steps, then relocates to CENTER (sender cell) and RESTs
    trace_hrest_suppress : as trace_hrest but sender impulse withheld (attribution)
    local_stat : receiver harvests RCV for the whole horizon (no-rest LOCAL baseline)

If self_own ~= trace_hrest, the sender's trace is REDUNDANT (self-conditioning explains the gain).
If self_own << trace_hrest, the sender's *separate, pre-aged* trace cell is the source of value.

Also records the receiver's own-cell (RCV) and sender-cell (CENTER) field traces for the self arm.

Read-only w.r.t. all frozen production sources.  No coefficients/equations/rewards/observations
or actions are modified.  Writes results/phase12_selfcondition_control.json.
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


def sender_dwell(t_dwell):
    def fn(t, pos, env):
        if t < t_dwell:
            return HARVEST
        if tuple(pos) != VACATE_TO:
            return P.move_toward(pos, VACATE_TO)
        return REST
    return fn


def receiver_local():
    return lambda t, pos, env: HARVEST


def receiver_harvest_then_rest_at(t_move, target):
    """Harvest in place until t_move, then relocate to `target` and REST."""
    def fn(t, pos, env):
        if t < t_move:
            return HARVEST
        if tuple(pos) != target:
            return P.move_toward(pos, target)
        return REST
    return fn


def receiver_harvest_then_rest_here(t_move):
    """Harvest in place until t_move, then REST at the SAME cell (self-conditioning)."""
    def fn(t, pos, env):
        if t < t_move:
            return HARVEST
        return REST
    return fn


def run(sfn, rfn, R, sup=(), rec=None):
    return P.run_episode(sfn, rfn, steps=P.STEPS, initial_resource=R, suppress=sup,
                         sender_start=CENTER, receiver_start=RCV,
                         record_positions=rec, record_every=1)


def agg(ep, i=1):
    return ep["agents"][i]


def main():
    src = P.verify_sources()
    out = {"meta": {"phase": 12, "module": "selfcondition_control",
                    "source_integrity_all_ok": src["all_ok"], "t_dwell": TD, "t_move": T_MOVE,
                    "note": ("isolates the sender's SPATIAL contribution: staying at the own cell "
                             "(self-conditioning) vs relocating to the sender's pre-aged trace cell")}}

    for R in (100.0, 10.0, 1.0):
        rlab = str(R)
        sfn = sender_dwell(TD)
        block = {}
        block["local_stat"] = agg(run(sfn, receiver_local(), R))
        block["trace_hrest"] = agg(run(sfn, receiver_harvest_then_rest_at(T_MOVE, CENTER), R,
                                        rec=[CENTER, RCV]))
        block["trace_hrest_suppress"] = agg(run(sfn, receiver_harvest_then_rest_at(T_MOVE, CENTER),
                                                R, sup=(0,)))
        block["self_own"] = agg(run(sfn, receiver_harvest_then_rest_here(T_MOVE), R,
                                    rec=[CENTER, RCV]))
        # reference: rest at own cell from t=0 (no harvest at all)
        block["self_own_rest_only"] = agg(run(sfn, (lambda t, pos, env: REST), R))

        # derived
        blk = block
        blk["_derived"] = {
            "sender_marginal_recovery":
                blk["trace_hrest"]["recovery"] - blk["trace_hrest_suppress"]["recovery"],
            "trace_hrest_minus_local":
                blk["trace_hrest"]["total"] - blk["local_stat"]["total"],
            "self_own_minus_local":
                blk["self_own"]["total"] - blk["local_stat"]["total"],
            "trace_hrest_minus_self_own":
                blk["trace_hrest"]["total"] - blk["self_own"]["total"],
            "sender_trace_added_value_over_self":
                blk["trace_hrest"]["total"] - blk["self_own"]["total"],
        }
        out[rlab] = blk

    outp = os.path.join(P.out_dir("results"), "phase12_selfcondition_control.json")
    P.write_json_atomic(outp, out)
    print(f"wrote {outp} ({os.path.getsize(outp)} bytes)")
    for R in ("100.0", "10.0", "1.0"):
        d = out[R]
        print(f"R={R}: local={d['local_stat']['total']:.4f} "
              f"trace_hrest={d['trace_hrest']['total']:.4f} "
              f"self_own={d['self_own']['total']:.4f} "
              f"self_rest_only={d['self_own_rest_only']['total']:.4f} "
              f"[trace-self={d['trace_hrest']['total']-d['self_own']['total']:+.4f}]")
    return out


if __name__ == "__main__":
    main()

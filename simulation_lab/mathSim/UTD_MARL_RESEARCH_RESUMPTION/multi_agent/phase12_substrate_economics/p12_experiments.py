"""
p12_experiments.py
==================
PHASE 12 — Substrate Interaction Economics and Viability Audit.

Independent, read-only analysis + new instrumented episodes on the FROZEN research
environment.  No production coefficient, equation, reward, observation or action is changed.

Phases
------
A  reward / opportunity-cost model reconstruction (analytic + empirical verification)
B  spatial-temporal accessibility (trace profile, persistence, distance, arrival, eligibility)
C  economic break-even analysis (analytic derivation + numeric table)
D  existing-regime viability search (dwell/depositor sweep + LOCAL/TRACE/SELF head-to-head)
E  sender / receiver economic accounting (sender marginal value vs self-generated trace)
F  causal & measurement integrity (coupling-off repeat + matched-condition checks)

Output: results/phase12_results.json  (all raw numbers; every claim traceable to this file).
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p12_common as P                                   # noqa: E402
from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA  # noqa: E402

STEPS = P.STEPS
CENTER = P.CENTER
RCV = P.RECEIVER_START
T_DWELL = 150
HARVEST_LEN = 150            # self-trace build length
VACATE_TO = (16, 12)
REC_POS = [CENTER, (16, 17), (16, 18), (16, 19), (16, 20), (16, 23)]   # distance 0..4,7 along column


# ---------------------------------------------------------------------------- policies
def sender_dwell(t, pos, env, t_dwell=T_DWELL):
    """Agent 0: HARVEST at its cell for `t_dwell` steps, then vacate N to (16,12), then REST."""
    if t < t_dwell:
        return HARVEST
    if pos != VACATE_TO:
        return P.move_toward(pos, VACATE_TO)
    return REST


def make_receiver(kind, t_arrive=T_DWELL, harvest_len=HARVEST_LEN):
    """Agent-1 receiver policy factory.  `kind` in
    {local_stat, local_rot, trace, self}."""
    st = {"arrived": None}

    def fn(t, pos, env):
        if kind == "local_stat":
            return HARVEST
        if kind == "local_rot":
            # harvest 19 steps, move 1 (east) so a fresh full cell is always harvested.
            return HARVEST if (t % 20) < 19 else MOVE_E
        # navigate to CENTER (opportunity / trace cell)
        if tuple(pos) != CENTER:
            if t < t_arrive:
                return REST
            return P.move_toward(pos, CENTER)
        if st["arrived"] is None:
            st["arrived"] = t
        if kind == "trace":
            return REST
        if kind == "self":
            return HARVEST if (t - st["arrived"]) < harvest_len else REST
        raise ValueError(kind)

    return fn


def _agg(ep):
    return ep["agents"][1]


# ============================================================================ PHASE A
def phase_A():
    """Reconstruct the reward functional from source and verify it empirically."""
    # Empirical verification: mixed-action episode, check the per-step reward identity and gates.
    seq = [HARVEST, REST, MOVE_E, MOVE_W, REST, HARVEST, MOVE_N]
    checks = {"n_records": 0, "identity_ok": True, "harvest_ok": True, "recovery_ok": True,
              "survival_ok": True, "degrade_ok": True, "max_abs_residual": 0.0}

    env = P.make_env("BASELINE", steps=60)
    env.pos = [CENTER, RCV]
    for t in range(60):
        a = [seq[t % len(seq)], seq[(t + 3) % len(seq)]]
        _, rewards, _, _ = env.step(a)
        for i in range(2):
            r = env.last_records[i]
            checks["n_records"] += 1
            resid = abs(r["total"] - (r["survival"] + r["harvest"] + r["degradation"] + r["recovery"]))
            checks["max_abs_residual"] = max(checks["max_abs_residual"], resid)
            checks["identity_ok"] &= (resid < 1e-12)
            checks["survival_ok"] &= (abs(r["survival"] - P.REWARD_SURVIVAL) < 1e-15)
            # harvest = 1.0 * yield iff action == HARVEST
            exp_h = P.REWARD_RESOURCE * r["yield"] if r["action"] == HARVEST else 0.0
            checks["harvest_ok"] &= (abs(r["harvest"] - exp_h) < 1e-12)
            # recovery = 0.3*M iff (A<0.01 and M>0.1)
            elig = (r["A_here"] < P.GATE_A) and (r["M_here"] > P.GATE_M)
            checks["recovery_ok"] &= (r["recovery_eligible"] == elig)
            exp_r = P.REWARD_RECOVERY * r["M_here"] if elig else 0.0
            checks["recovery_ok"] &= (abs(r["recovery"] - exp_r) < 1e-12)
            checks["degrade_ok"] &= (r["degradation"] <= 1e-15)

    model = {
        "reward_equation": ("r_i(t) = 0.01*survival + 1.0*min(0.1, res_i)*[HARVEST] "
                            "- 0.5*max(0, D_post - D_pre) "
                            "+ 0.3*M_i(t)*[A_i(t) < 0.01 and M_i(t) > 0.1]"),
        "constants": {"reward_survival": P.REWARD_SURVIVAL, "reward_resource": P.REWARD_RESOURCE,
                      "harvest_yield": P.HARVEST_YIELD, "reward_degradation": P.REWARD_DEGRADATION,
                      "reward_recovery": P.REWARD_RECOVERY, "gate_A": P.GATE_A, "gate_M": P.GATE_M},
        "per_action_decomposition": {
            "HARVEST": {
                "immediate": "1.0 * min(0.1, res_here)", "delayed": "raises A (impulse) -> closes "
                "recovery gate here for subsequent steps; deposits M", "opportunity_cost":
                "forgoes recovery at this cell this step (mutual exclusion via A-gate)",
                "state_deps": "res_here", "eligibility": "yield>0 to earn harvest reward"},
            "REST": {
                "immediate": "0.3*M_here if (A<0.01 and M>0.1) else 0", "delayed": "none "
                "(deposits nothing; A decays -> gate opens over time)", "opportunity_cost":
                "forgoes 1.0*min(0.1,res) harvest", "state_deps": "M_here, A_here",
                "eligibility": "A<0.01 AND M>0.1"},
            "MOVE_*": {
                "immediate": "0.3*M_dest if (A_dest<0.01 and M_dest>0.1) else 0", "delayed":
                "changes access to other cells' traces", "opportunity_cost": "forgoes harvest "
                "AND recovery at origin", "state_deps": "destination M,A", "eligibility":
                "destination A<0.01 AND M>0.1"},
        },
        "exclusivity": ("harvest raises A at the harvesting cell (impulse->activation), so the "
                        "recovery gate A<0.01 is closed there for the harvest step; harvest and "
                        "recovery are therefore mutually exclusive at a cell in a step."),
        "empirical_verification": checks,
    }
    return model


# ============================================================================ PHASE B
def phase_B():
    """One sender-dwell episode; record the trace field profile at distance 0..7 over time."""
    ep = P.run_episode(sender_dwell, make_receiver("local_stat"), steps=STEPS,
                       sender_start=CENTER, receiver_start=(16, 28),   # parked away
                       record_positions=REC_POS, record_every=1)
    M = {p: ep["traces"][p]["M"] for p in REC_POS}
    A = {p: ep["traces"][p]["A"] for p in REC_POS}

    def peak(seq):
        return float(max(seq)) if seq else 0.0

    # persistence at CENTER after the sender stops depositing (t = T_DWELL)
    m_center = M[CENTER]
    m_at_leave = m_center[T_DWELL]
    # time (in steps after t_dwell) until M_center first falls below 0.1 (gate_M)
    below = None
    for k in range(T_DWELL, len(m_center)):
        if m_center[k] <= P.GATE_M:
            below = k - T_DWELL
            break
    # eligible window at CENTER (A<0.01 and M>0.1) after t_dwell
    elig = sum(1 for k in range(T_DWELL, len(m_center))
               if A[CENTER][k] < P.GATE_A and m_center[k] > P.GATE_M)
    # first eligible step after t_dwell
    first_elig = None
    for k in range(T_DWELL, len(m_center)):
        if A[CENTER][k] < P.GATE_A and m_center[k] > P.GATE_M:
            first_elig = k - T_DWELL
            break

    dist_profile = {}
    for d, p in zip((0, 1, 2, 3, 4, 7), REC_POS):
        dist_profile[int(d)] = {
            "peak_M": peak(M[p]),
            "M_at_t_dwell": float(M[p][T_DWELL]),
            "M_final": float(M[p][-1]),
            "peak_A": peak(A[p]),
        }

    return {
        "geometry": {"sender_start": CENTER, "receiver_parked": [16, 28],
                     "t_dwell": T_DWELL, "vacate_to": list(VACATE_TO)},
        "record_positions": {"d0": CENTER, "d1": (16, 17), "d2": (16, 18), "d3": (16, 19),
                             "d4": (16, 20), "d7": (16, 23)},
        "center_peak_M": peak(m_center),
        "center_M_at_leave": float(m_at_leave),
        "center_M_final": float(m_center[-1]),
        "center_steps_to_drop_below_gate_M": below,
        "center_eligible_window_steps_after_leave": elig,
        "center_first_eligible_offset_after_leave": first_elig,
        "distance_profile": dist_profile,
        # keep full CENTER series (rounded) for the break-even numeric table
        "center_M_series": m_center,
        "center_A_series": A[CENTER],
        "receiver_total": _agg(ep)["total"],
    }


# ============================================================================ PHASE C
def phase_C(B, dwell_sweep, D2):
    """Corrected analytic break-even derivation + numeric verification.

    The receiver picks, per step and per cell, between two mutually-exclusive income sources:
        HARVEST -> 1.0 * min(0.1, res_here)      (at a full cell: 0.1 / step)
        REST    -> 0.3 * M_here                  (eligible: A<0.01 and M>0.1)
    Harvesting raises A at the cell (impulse), which CLOSES the recovery gate there, so the two
    cannot both be collected at a cell in a step.

    Per-step break-even (abundant resource):   0.3*M > 0.1   <=>   M > 1/3.

    The earlier (single short-dwell) framing required a total sum_M = 0.1*N/0.3 = 266.67 and
    concluded the horizon was too short.  That framing silently assumed the receiver could NOT
    harvest during non-rest steps.  It can: movement/waiting steps are spent harvesting at
    0.1/step, so they incur no per-step opportunity loss while resource remains.  The binding
    condition is therefore purely the per-step comparison M > 1/3 at the trace cell whenever the
    receiver rests there.
    """
    harvest = P.HARVEST_YIELD          # 0.1 per step at a full cell
    gain = P.REWARD_RECOVERY           # 0.3
    M_break = harvest / gain           # 1/3 : per-step break-even
    N = STEPS

    k1 = sorted([s for s in dwell_sweep if s["k_depositors"] == 1], key=lambda s: s["t_dwell"])
    k2 = sorted([s for s in dwell_sweep if s["k_depositors"] == 2], key=lambda s: s["t_dwell"])
    best_M = max(s["peak_M"] for s in dwell_sweep)
    xover = next((s["t_dwell"] for s in k1 if s["peak_M"] > M_break), None)

    m_series, a_series = B["center_M_series"], B["center_A_series"]
    elig_M = [m_series[k] for k in range(T_DWELL, len(m_series))
              if a_series[k] < P.GATE_A and m_series[k] > P.GATE_M]
    m_avg_elig = float(np.mean(elig_M)) if elig_M else 0.0

    # numeric verification from the D2 crux sweep: does the non-idle trace arm beat LOCAL?
    verify = {}
    for rlab, blk in D2.items():
        loc_best = max(blk["local"]["local_stat"]["total"], blk["local"]["local_rot"]["total"])
        best_trace_td = max(blk["sweep"].items(),
                            key=lambda kv: kv[1]["trace_hrest"]["total"])
        best_trace = best_trace_td[1]["trace_hrest"]["total"]
        verify[rlab] = {
            "local_best": loc_best,
            "local_stat": blk["local"]["local_stat"]["total"],
            "local_rot": blk["local"]["local_rot"]["total"],
            "trace_best": best_trace,
            "trace_best_at_dwell": int(best_trace_td[0]),
            "trace_minus_local": best_trace - loc_best,
            "viable": bool(best_trace > loc_best),
        }

    return {
        "harvest_rate_function": "1.0 * min(0.1, res_here)   when action == HARVEST",
        "recovery_rate_function": "0.3 * M_here   when (A_here<0.01 and M_here>0.1)",
        "per_step_break_even": {
            "condition": "0.3*M_here > 1.0*min(0.1,res)   at the SAME cell/step",
            "abundant_resource_M_threshold": float(M_break),
            "note": ("harvest and recovery are mutually exclusive at a cell in a step; the "
                     "receiver chooses the larger income source per step."),
        },
        "measured_trace_state_short_dwell": {
            "t_dwell": T_DWELL, "M_peak": B["center_peak_M"], "M_avg_while_eligible": m_avg_elig,
            "eligible_steps_after_leave": B["center_eligible_window_steps_after_leave"],
            "first_eligible_offset_after_leave": B["center_first_eligible_offset_after_leave"],
            "achieved_recovery_rate_at_M_peak": gain * B["center_peak_M"],
        },
        "achievable_M_vs_dwell": {"single_sender": k1, "two_depositors": k2,
                                  "best_achievable_M": best_M,
                                  "memoryMaximum_bound": 2.0},
        "single_sender_dwell_first_exceeding_break_even": xover,
        "question_1_required_recovery_to_compensate_forgone_harvest": {
            "abundant_res_harvest_rate_per_step": harvest,
            "required_recovery_rate_per_step": harvest,
            "required_M": float(M_break),
            "achieved_recovery_rate_at_best_M": gain * best_M,
        },
        "question_2_eligible_steps_to_break_even": {
            "framing": ("with a productive harvest alternative available during non-rest steps, "
                        "break-even is a PER-STEP condition (M>1/3); no minimum eligible-step "
                        "count is required once M>1/3, because each resting step is individually "
                        "profitable versus the forgone harvest step."),
            "legacy_full_horizon_frame_sumM": (harvest * N) / gain,
        },
        "question_3_max_tolerable_overhead": {
            "framing": ("non-rest steps (moves + waiting) can be spent harvesting at 0.1/step, so "
                        "movement/waiting adds no per-step opportunity cost while any resource "
                        "remains elsewhere; overhead is therefore NOT the binding constraint "
                        "when M>1/3."),
            "binding_constraint": "M > 1/3 at the trace cell while resting",
        },
        "question_7_competitive_without_coefficient_change": bool(best_M > M_break),
        "decisive_gap_corrected": {
            "M_break_even": float(M_break),
            "M_achievable_best": best_M,
            "M_achievable_short_dwell_150": B["center_peak_M"],
            "short_dwell_is_below_break_even": bool(B["center_peak_M"] < M_break),
            "long_dwell_exceeds_break_even": bool(best_M > M_break),
        },
        "numeric_verification_crux_sweep": verify,
    }


# ============================================================================ PHASE D
def _dwell_maxM(t_dwell, k_depositors):
    """Peak M achievable at CENTER for k depositors harvesting for t_dwell steps."""
    sfn = (lambda t, pos, env: HARVEST if t < t_dwell else REST)
    if k_depositors == 2:
        rfn = (lambda t, pos, env: HARVEST if t < t_dwell else REST)
    else:
        rfn = (lambda t, pos, env: REST)
    ep = P.run_episode(sfn, rfn, steps=STEPS, sender_start=CENTER, receiver_start=CENTER,
                       record_positions=[CENTER], record_every=1)
    series = ep["traces"][CENTER]["M"]
    return {"t_dwell": t_dwell, "k_depositors": k_depositors,
            "peak_M": float(max(series)),
            "M_at_leave": float(series[min(t_dwell, len(series) - 1)]),
            "M_final": float(series[-1])}


def phase_D():
    sweep = [_dwell_maxM(td, k) for k in (1, 2) for td in (150, 200, 250, 300, 400, 800)]
    # best achievable M over all naturally-permitted dwell/depositor configurations
    best = max(s["peak_M"] for s in sweep)

    regimes = {}
    for r0 in (100.0, 10.0, 1.0):
        arms = {}
        for arm, rfn, sup in (("local_stat", make_receiver("local_stat"), ()),
                              ("local_rot", make_receiver("local_rot"), ()),
                              ("trace", make_receiver("trace"), ()),
                              ("trace_suppress", make_receiver("trace"), (0,)),
                              ("self_suppress", make_receiver("self"), (0,))):
            ep = P.run_episode(sender_dwell, rfn, steps=STEPS, initial_resource=r0,
                               suppress=sup, sender_start=CENTER, receiver_start=RCV)
            arms[arm] = _agg(ep)
        regimes[f"{r0}"] = arms
    return {"dwell_depositor_sweep": sweep, "best_achievable_M": float(best),
            "regimes": regimes}


# ============================================================================ PHASE D2 (crux)
def _sender_dwell(t_dwell):
    """Agent 0: HARVEST at CENTER for `t_dwell` steps, then vacate N to (16,12), then REST."""
    def fn(t, pos, env):
        if t < t_dwell:
            return HARVEST
        if tuple(pos) != VACATE_TO:
            return P.move_toward(pos, VACATE_TO)
        return REST
    return fn


def _receiver_harvest_then_rest(t_move):
    """Economically-informed receiver: HARVEST locally until `t_move`, then relocate to the
    trace cell (CENTER) and REST to draw substrate memory.

    No communication channel is used: the schedule is a fixed, documented action plan, and the
    relocation target is a fixed cell.  This is the *non-idle* counterpart of the original
    `trace` arm (which spent the whole wait resting and therefore wasted the horizon)."""
    def fn(t, pos, env):
        if t < t_move:
            return HARVEST
        if tuple(pos) != CENTER:
            return P.move_toward(pos, CENTER)
        return REST
    return fn


def phase_D2():
    """Crux sweep: does a longer sender dwell (M crossing the 1/3 break-even) open a viable
    trace regime?

    For each (initial resource R, sender dwell t_d) the receiver is compared under matched
    initial conditions and an identical horizon:
      local_stat / local_rot   independent harvesting (sender-independent baselines)
      trace_idle               rest from t=0, then relocate & rest  (ORIGINAL wasteful arm)
      trace_hrest              harvest locally until t_d+90, then relocate & rest (non-idle)
      trace_hrest_suppress     same as trace_hrest but sender impulse withheld (attribution)
    """
    out = {}
    for R in (100.0, 10.0, 1.0):
        rlab = str(R)
        base = {}
        for name, rfn in (("local_stat", make_receiver("local_stat")),
                          ("local_rot", make_receiver("local_rot"))):
            ep = P.run_episode(_sender_dwell(150), rfn, steps=STEPS, initial_resource=R,
                               sender_start=CENTER, receiver_start=RCV)
            base[name] = _agg(ep)
        rows = {}
        for td in (150, 200, 300, 400):
            ep_idle = P.run_episode(_sender_dwell(td), make_receiver("trace", t_arrive=td),
                                    steps=STEPS, initial_resource=R,
                                    sender_start=CENTER, receiver_start=RCV)
            ep_h = P.run_episode(_sender_dwell(td), _receiver_harvest_then_rest(td + 90),
                                 steps=STEPS, initial_resource=R,
                                 sender_start=CENTER, receiver_start=RCV,
                                 record_positions=[CENTER], record_every=1)
            ep_h_sup = P.run_episode(_sender_dwell(td), _receiver_harvest_then_rest(td + 90),
                                     steps=STEPS, initial_resource=R, suppress=(0,),
                                     sender_start=CENTER, receiver_start=RCV)
            rows[str(td)] = {
                "trace_idle": _agg(ep_idle),
                "trace_hrest": _agg(ep_h),
                "trace_hrest_suppress": _agg(ep_h_sup),
                "M_peak_at_center": float(max(ep_h["traces"][CENTER]["M"])),
            }
        out[rlab] = {"local": base, "sweep": rows}
    return out


# ============================================================================ PHASE E
def phase_E(D):
    """Sender marginal value = trace - trace_suppress; self-trace comparison; combined."""
    out = {}
    for rlabel, arms in D["regimes"].items():
        t_ = arms["trace"]["total"]
        ts = arms["trace_suppress"]["total"]
        ss = arms["self_suppress"]["total"]
        ls = arms["local_stat"]["total"]
        lr = arms["local_rot"]["total"]
        out[rlabel] = {
            "receiver_trace_total": t_, "receiver_trace_suppress_total": ts,
            "sender_marginal_recovery": arms["trace"]["recovery"] - arms["trace_suppress"]["recovery"],
            "sender_marginal_total": t_ - ts,
            "self_generated_trace_total": ss,
            "self_vs_sender_marginal": ss - ts,
            "local_stat_total": ls, "local_rot_total": lr,
            "trace_vs_local_stat": t_ - ls, "trace_vs_local_rot": t_ - lr,
            "positive_receiver_benefit": bool(t_ > ts),
            "positive_sender_benefit": None,   # sender is scripted; no direct sender reward gain
            "positive_combined_benefit": bool((t_ - ts) > 0),
        }
    out["_note"] = ("the sender is a scripted trace generator (PHASE-12 constraint: no learned "
                    "protocol); 'sender benefit' is therefore not a reward the sender optimises. "
                    "The distinct conditions (receiver-only / sender-only / combined / both) are "
                    "reported structurally in the accounting report.")
    return out


# ============================================================================ PHASE F
def phase_F():
    """Coupling-off repeat (resource/W2 channel ablation) at the reference regime."""
    out = {}
    for coup in (True, False):
        arms = {}
        for arm, rfn, sup in (("local_stat", make_receiver("local_stat"), ()),
                              ("trace", make_receiver("trace"), ()),
                              ("trace_suppress", make_receiver("trace"), (0,))):
            ep = P.run_episode(sender_dwell, rfn, steps=STEPS, coupling=coup,
                               suppress=sup, sender_start=CENTER, receiver_start=RCV)
            arms[arm] = _agg(ep)
        out[f"coupling_{coup}"] = arms
    # matched-condition integrity checks
    out["checks"] = {
        "trace_recovery_delta_coupling_on":
            out["coupling_True"]["trace"]["recovery"] - out["coupling_True"]["trace_suppress"]["recovery"],
        "trace_recovery_delta_coupling_off":
            out["coupling_False"]["trace"]["recovery"] - out["coupling_False"]["trace_suppress"]["recovery"],
    }
    return out


# ============================================================================ main
def main():
    t0 = time.time()
    src = P.verify_sources()
    results = {"meta": {
        "phase": 12, "title": "Substrate Interaction Economics and Viability Audit",
        "git_commit": "e85124f4f4a00077bba9a9f4eee0b6326952835c",
        "branch": "defect-correction-baseline",
        "production_config": {"grid": P.GRID, "steps": STEPS, "impulse": P.IMPULSE,
                              "harvest_yield": P.HARVEST_YIELD, "regen": P.REGEN,
                              "initial_resource": P.INITIAL_RESOURCE, "W2": P.W2},
        "source_integrity": src,
    }}

    print("[A] reward model reconstruction ...")
    results["phase_A"] = phase_A()
    print("[B] spatial-temporal accessibility ...")
    results["phase_B"] = phase_B()
    print("[D] dwell/depositor sweep (for C) + regime head-to-head ...")
    results["phase_D"] = phase_D()
    print("[D2] crux regime sweep (dwell x resource, non-idle receiver) ...")
    results["phase_D2"] = phase_D2()
    print("[C] break-even analysis ...")
    results["phase_C"] = phase_C(results["phase_B"], results["phase_D"]["dwell_depositor_sweep"],
                                 results["phase_D2"])
    print("[E] sender/receiver accounting ...")
    results["phase_E"] = phase_E(results["phase_D"])
    print("[F] coupling-off causal repeat ...")
    results["phase_F"] = phase_F()

    results["meta"]["runtime_s"] = round(time.time() - t0, 2)
    outp = os.path.join(P.out_dir("results"), "phase12_results.json")
    P.write_json_atomic(outp, results)
    print(f"wrote {outp}  ({os.path.getsize(outp)} bytes)")
    # headline
    print("M_max_achievable =", results["phase_D"]["best_achievable_M"],
          " break_even_M =", round(P.HARVEST_YIELD / P.REWARD_RECOVERY, 4))
    return results


if __name__ == "__main__":
    main()

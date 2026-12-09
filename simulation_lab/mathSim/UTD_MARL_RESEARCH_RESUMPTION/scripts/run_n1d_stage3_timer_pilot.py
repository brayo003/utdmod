"""
run_n1d_stage3_timer_pilot.py
=============================

PHASE N1-D — STAGE 3 — STABILITY-TIMER INTERRUPTION FEASIBILITY PILOT (EXECUTION).

Governing artifact (FROZEN):
    PHASE_N1D_STAGE2_STABILITY_TIMER_INTERRUPTION_PAIR_DESIGN.md  (Rev 3.1)

Scope (tightly bounded, per the owner's Stage-3 authorization 2026-12-09):
    1. Generate B1 (burst-reset) and B2 (state-reset) interruption schedules as SEPARATE families.
    2. Use the Rev 3.1 §4.3 timing framework (T = Q + I + R + C), subject to feasibility constraints.
    3. Verify ACTUAL timer resets, stability-band sustainability, and subsequent P-field convergence.
    4. Measure hidden-state differences, timer retention, P-field residuals, and independent
       schedule-level generation yield.
    5. Report DISTRIBUTIONS and FEASIBILITY results only.

Explicit exclusions (do NOT do here):
    * no rerun of run_n1d_pilot.py (superseded F1-F4 investigation);
    * no run_n1_estimator.py / run_n1_observer.py (earlier N1 interpretation work);
    * no interpreter, no confirmatory D2, no agent training;
    * no modification of the frozen substrate / equations / coefficients / thresholds / update order.

Stage 3 does NOT assign clean/confounded labels (§3.3.1), does NOT derive `Delta_min` (a separate
Stage-5 input), and does NOT prove the temporal-information hypothesis. It measures whether the
required pairs can be generated, and at what yield.

Outputs (written next to this script):
    n1d_stage3_timer_pilot.json
    n1d_stage3_timer_pilot.log
    n1d_stage3_timer_pilot_endpoints.npz

The substrate is imported READ-ONLY; the P-only matcher is imported from run_n1d_pilot.py so the
matching metric is byte-identical to the frozen apparatus.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

_THIS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _THIS)

from java_faithful_substrate import Grid, JParams, ramp_gate          # noqa: E402
from run_n1d_pilot import (p_only_match, provisional_pass,            # noqa: E402
                           test_matcher_blindness, _digest, _rss_mb,
                           P_FIELDS, X_FIELDS, INTERIOR, W, H)

# --------------------------------------------------------------------------------------------------
# Frozen apparatus constants
# --------------------------------------------------------------------------------------------------
DT = 0.25                                   # INTEGRATION_DT_SECONDS (frozen)
IMPULSE = 0.037                             # frozen harvest amplitude (just below 0.04)
CENTER = (8, 8)                             # well-interior probe cell (uniform harvest => representative)

QUALIFY_SECONDS = 120.0
RAMP_SECONDS = 180.0
BURST_THRESHOLD = 0.04
STABLE_A_MIN, STABLE_A_MAX = 0.08, 1.0
STABLE_M_MIN = 0.03
STABLE_D_MIN = 0.05

# §4.3 worked-budget anchors adapted to the measured band build-up (BAND_BUILD_STEPS = 284): total
# T (steps) and common-tail C (steps) per regime class.
#   Regime I-a bound is t_meas = T - build < 480 (120 s), i.e. T < ~764 steps (NOT 480): the build-up
#   consumes the start, so the §4.3 "T < 480" corollary (which assumed qualification from step 0)
#   is replaced by the build-aware bound.
REGIMES = {
    "I-a": {"T": 700,  "C": 200},   # t_meas_cont = 416 steps = 104 s (< 120 s => both gates 0)
    "II":  {"T": 900,  "C": 200},   # gate-live crossing regime (secondary)
    "I-b": {"T": 1600, "C": 200},   # saturated regime (>= 300 s => both gates 1)
}

# Measured band build-up: with uniform harvest at IMPULSE the stability band only holds once
# `fieldDepth >= 0.05`, which first occurs at step ~284 (71 s). The interruption (tau_pre = Q) must
# therefore sit AFTER the build-up, else there is no accumulated timer to reset. A margin is added.
BAND_BUILD_STEPS = 284
Q_PRE_MIN = 300                      # >= build-up + margin (safety margin above 284)

# tau_pre (Q_int) upper bounds so each member lands in its regime band (§4.2):
#   I-a : INT timer = (T - Q) < 480 (< 120 s) => Q > T - 480 = 220  (loose; keep Q < body - margin)
#   II  : INT timer = (T - Q) < 480 (< 120 s) => Q > T - 480 = 420.
#   I-b : INT timer = (T - Q) >= 1200 (>= 300 s) => Q <= T - 1200 = 400.
Q_PRE_MAX = {"I-a": 480, "II": 700, "I-b": 380}

# §3.5 short C4 probe (Regime I-a only): tau_probe < 120 s - max t_meas; provisional <= 60 steps.
C4_PROBE_STEPS = 60                          # 15 s (< the 20 s I-a bound)

# Regime I-a is the preferred / primary regime; yields below are reported per (family, regime).
FAMILIES = ("B1", "B2")


# --------------------------------------------------------------------------------------------------
# Schedule generation — fixed, pre-registered grid + fixed seed (§6). Experimental unit = schedule.
# --------------------------------------------------------------------------------------------------
def _rng(family: str, regime: str) -> np.random.Generator:
    tag = int.from_bytes(f"{family}|{regime}".encode(), "little") % (2 ** 32)
    return np.random.default_rng(tag)


def gen_schedules(family: str, regime: str, n: int):
    """Return `n` independent schedules. A schedule is the tuple
    (family, regime, Q_int, I, R, amplitude); the CONT member is fully determined by (T, C, a).

    Independent variation is in the interruption characteristics (timing `Q_int`, duration `I`);
    R is pinned by Q_int + I + R = T - C and the amplitude is the frozen harness impulse. `Q_int`
    is drawn from a fixed grid **above the band build-up** so the interruption actually resets an
    accumulated timer (a measured feasibility constraint, §4.3/§4.4). B1 and B2 are separate families.
    """
    T, C = REGIMES[regime]["T"], REGIMES[regime]["C"]
    body = T - C
    rng = _rng(family, regime)

    if family == "B1":
        i_grid = np.array([3, 4, 5, 6, 8, 10])          # need I*a >= ~0.097 to cross burst threshold
    elif family == "B2":
        i_grid = np.array([35, 40, 45, 50, 60, 70])     # drought long enough to drive A < 0.08
    else:
        raise ValueError(family)

    a = IMPULSE                                         # frozen harness amplitude (single value)
    q_lo = Q_PRE_MIN
    q_hi = min(Q_PRE_MAX[regime], body - 20)

    out = []
    for _ in range(n):
        I = int(i_grid[rng.integers(len(i_grid))])
        hi = max(q_lo + 1, q_hi - I)
        Q_int = int(rng.integers(q_lo, hi))
        R = body - Q_int - I
        if R <= 0:
            Q_int = max(q_lo, body - I - 10)
            R = body - Q_int - I
        out.append({"family": family, "regime": regime, "T": T, "C": C, "Q_int": Q_int,
                    "I": I, "R": R, "amplitude": a})
    return out


# --------------------------------------------------------------------------------------------------
# Member input builders
# --------------------------------------------------------------------------------------------------
def build_member_inputs(sched: dict, member: str):
    """Return (impulse_by_step, total_inventory) for one member.

    CONT: harvest at `a` over the whole horizon [0, T) (body + common tail).
    INT : harvest at `a` over [0, Q_int) and [Q_int+I, T) (recovery + common tail); the
          interruption window [Q_int, Q_int+I) is family-specific:
             B1 -> inventory-conserving burst (total a*I concentrated so burstEwma crosses 0.04);
             B2 -> drought (zero impulse; A decays below 0.08).  Inventory divergence is recorded.
    The common tail [T-C, T) is byte-identical for both members.
    """
    T, C, a = sched["T"], sched["C"], sched["amplitude"]
    Q, I = sched["Q_int"], sched["I"]
    imp = {}
    if member == "CONT":
        for si in range(T):
            imp[si] = a
    elif member == "INT":
        for si in range(0, Q):
            imp[si] = a
        # interruption window [Q, Q+I)
        if sched["family"] == "B1":
            burst = a * I                              # inventory-conserving: same total as a*I
            imp[Q] = burst                             # single concentrated step (crosses 0.04)
            for si in range(Q + 1, Q + I):
                imp[si] = 0.0
        else:                                          # B2 drought
            for si in range(Q, Q + I):
                imp[si] = 0.0
        for si in range(Q + I, T):                     # recovery + common tail
            imp[si] = a
    else:
        raise ValueError(member)
    inventory = float(sum(imp.values()))
    return imp, inventory


# --------------------------------------------------------------------------------------------------
# Simulation with per-step trace at the interior center cell
# --------------------------------------------------------------------------------------------------
def _snap(grid: Grid):
    st = grid.states[CENTER]
    return {"A": st.activation, "M": st.memory, "D": st.fieldDepth, "B": st.baseline,
            "S": st.structuralResistance, "burst": st.burstEwma,
            "timer": st.stabilityTimerSeconds,
            "gate": ramp_gate(st.stabilityTimerSeconds, QUALIFY_SECONDS, RAMP_SECONDS),
            "memTimer": st.memoryTimerSeconds, "aExp": st.activationExposure,
            "fExp": st.flowExposure, "extentE": st.extentE}


def simulate_member(impulse_by_step: dict, horizon: int):
    """Integrate one member over `horizon` steps (uniform full-grid impulse). Returns (grid, trace).
    `trace[k]` is the state AFTER step k (trace[0] = initial)."""
    coords = [(x, y) for x in range(W) for y in range(H)]
    grid = Grid(coords, JParams())
    trace = [_snap(grid)]
    for si in range(horizon):
        imp = float(impulse_by_step.get(si, 0.0))
        ext = 1.0 if imp > 0.0 else 0.0
        grid.integrate(lambda p, imp=imp: imp, lambda p, ext=ext: ext)
        trace.append(_snap(grid))
    return grid, trace


def endpoint_fields(grid: Grid):
    P = {f: np.array([[getattr(grid.states[(x, y)], f) for x in range(W)] for y in range(H)],
                      dtype=np.float64) for f in P_FIELDS}
    X = {f: np.array([[getattr(grid.states[(x, y)], f) for x in range(W)] for y in range(H)],
                      dtype=np.float64) for f in X_FIELDS}
    return P, X


# --------------------------------------------------------------------------------------------------
# Reset / band / retention analysis from a trace (§2.1, §4.1, §7)
# --------------------------------------------------------------------------------------------------
def _is_stable(prev: dict, cur: dict) -> bool:
    return (STABLE_A_MIN <= prev["A"] <= STABLE_A_MAX
            and prev["M"] >= STABLE_M_MIN
            and prev["D"] >= STABLE_D_MIN
            and cur["burst"] < BURST_THRESHOLD)


def _reset_causes(prev: dict, cur: dict):
    c = []
    if not (prev["A"] >= STABLE_A_MIN):
        c.append("A<0.08")
    if not (prev["A"] <= STABLE_A_MAX):
        c.append("A>1.0")
    if not (prev["M"] >= STABLE_M_MIN):
        c.append("M<0.03")
    if not (prev["D"] >= STABLE_D_MIN):
        c.append("D<0.05")
    if not (cur["burst"] < BURST_THRESHOLD):
        c.append("burst>=0.04")
    return c


def analyse_trace(trace, sched: dict, member: str):
    T, C = sched["T"], sched["C"]
    Q, I = sched["Q_int"], sched["I"]

    # stabilise/timer statistics over the full horizon
    max_timer = max(t["timer"] for t in trace)
    first_stable_step = next((k for k in range(1, len(trace)) if trace[k]["timer"] > 0.0), None)

    # continuous band run ending at measurement (needed for retention)
    run = 0
    for k in range(1, len(trace)):
        if _is_stable(trace[k - 1], trace[k]):
            run += 1
        else:
            run = 0
    tail_run = 0                                         # steps stable within the common tail
    for k in range(T - C + 1, T + 1):
        if _is_stable(trace[k - 1], trace[k]):
            tail_run += 1
    tail_stable = (tail_run == C)

    # reset events (timer drops to 0 after having been > 0)
    resets = []
    for k in range(1, len(trace)):
        if trace[k]["timer"] == 0.0 and trace[k - 1]["timer"] > 0.0:
            causes = _reset_causes(trace[k - 1], trace[k])
            resets.append({"step": k, "causes": causes,
                           "in_interruption_window": (member == "INT" and Q <= k <= Q + I),
                           "burst_after": trace[k]["burst"]})

    # B1 requirement checklist (INT member only)
    b1 = None
    if member == "INT" and sched["family"] == "B1":
        win = range(Q + 1, Q + I + 1)
        burst_cross = any(trace[k]["burst"] >= BURST_THRESHOLD for k in win)
        reset_in_win = any(r["in_interruption_window"] for r in resets)
        post_int = trace[min(Q + I, T)]
        fell_back = post_int["burst"] < BURST_THRESHOLD
        restore = trace[T - C]                            # start of the common tail
        conjuncts_ok = (STABLE_A_MIN <= restore["A"] <= STABLE_A_MAX and restore["M"] >= STABLE_M_MIN
                        and restore["D"] >= STABLE_D_MIN)
        b1 = {"B1-1_burst_crosses": bool(burst_cross), "B1-2_reset_in_window": bool(reset_in_win),
              "B1-3_burst_falls_back": bool(fell_back), "B1-4_conjuncts_restored": bool(conjuncts_ok)}
        b1["B1_all"] = all(v for k, v in b1.items() if k.startswith("B1-"))

    # B2 requirement checklist (INT member only)
    b2 = None
    if member == "INT" and sched["family"] == "B2":
        win = range(Q + 1, Q + I + 1)
        state_cause = any(any(c in ("A<0.08", "M<0.03", "D<0.05") for c in r["causes"])
                          for r in resets if r["in_interruption_window"])
        reset_in_win = any(r["in_interruption_window"] for r in resets)
        restore = trace[T - C]                            # start of the common tail
        conjuncts_ok = (STABLE_A_MIN <= restore["A"] <= STABLE_A_MAX and restore["M"] >= STABLE_M_MIN
                        and restore["D"] >= STABLE_D_MIN)
        b2 = {"B2-1_state_conjunct_fires": bool(state_cause),
              "B2-2_reset_in_window": bool(reset_in_win),
              "B2-3_conjuncts_restored": bool(conjuncts_ok)}
        b2["B2_all"] = all(v for k, v in b2.items() if k.startswith("B2-"))

    end = trace[T]
    return {"member": member, "max_timer": float(max_timer),
            "first_stable_step": first_stable_step,
            "tail_stable": bool(tail_stable), "continuous_run_end": int(run),
            "n_resets": len(resets), "resets": resets[:6],
            "t_meas": float(end["timer"]), "gate_meas": float(end["gate"]),
            "burst_meas": float(end["burst"]),
            "X_meas": {"burstEwma": end["burst"], "activationExposure": end["aExp"],
                       "flowExposure": end["fExp"], "extentE": end["extentE"],
                       "memoryTimerSeconds": end["memTimer"],
                       "stabilityTimerSeconds": end["timer"]},
            "A_meas": end["A"], "M_meas": end["M"], "D_meas": end["D"],
            "B1_checklist": b1, "B2_checklist": b2}


# --------------------------------------------------------------------------------------------------
# C4 short probe (§3.5) — Regime I-a only: shared continuation, compare per-field derivatives
# --------------------------------------------------------------------------------------------------
def run_c4_probe(sched: dict, g1: Grid, g2: Grid):
    """Continue both members' step-T grids with an identical harvest for C4_PROBE_STEPS; return
    per-field max |Delta P_1 - Delta P_2| at the center cell (a derivative-disagreement residual)."""
    a = sched["amplitude"]
    s1, s2 = _snap(g1), _snap(g2)
    resid = {f: 0.0 for f in ("A", "M", "D", "B", "S")}
    for _ in range(C4_PROBE_STEPS):
        g1.integrate(lambda p, a=a: a, lambda p: 1.0)
        g2.integrate(lambda p, a=a: a, lambda p: 1.0)
        n1, n2 = _snap(g1), _snap(g2)
        for k in resid:
            d1 = n1[k] - s1[k]
            d2 = n2[k] - s2[k]
            resid[k] = max(resid[k], abs(d1 - d2))
        s1, s2 = n1, n2
    return resid


# --------------------------------------------------------------------------------------------------
# One schedule (both members) — worker entry point
# --------------------------------------------------------------------------------------------------
def run_schedule(sched: dict):
    family, regime = sched["family"], sched["regime"]
    imp_cont, inv_cont = build_member_inputs(sched, "CONT")
    imp_int, inv_int = build_member_inputs(sched, "INT")

    g_cont, tr_cont = simulate_member(imp_cont, sched["T"])
    g_int, tr_int = simulate_member(imp_int, sched["T"])

    PA, XA = endpoint_fields(g_cont)
    PB, XB = endpoint_fields(g_int)

    a_cont = analyse_trace(tr_cont, sched, "CONT")
    a_int = analyse_trace(tr_int, sched, "INT")

    c4 = run_c4_probe(sched, g_cont, g_int) if regime == "I-a" else None

    return {"family": family, "regime": regime, "schedule": sched,
            "inventory": {"cont": inv_cont, "int": inv_int, "abs_diff": abs(inv_cont - inv_int)},
            "cont": a_cont, "int": a_int,
            "timer_diff": a_cont["t_meas"] - a_int["t_meas"],
            "c4_residual": c4,
            "digest_cont": _digest(g_cont), "digest_int": _digest(g_int),
            "PA": PA, "PB": PB, "XA": XA, "XB": XB}


def _worker(task):
    return run_schedule(task)


# --------------------------------------------------------------------------------------------------
# Aggregation & reporting — distributions + feasibility ONLY (§3.3.1, §6.1)
# --------------------------------------------------------------------------------------------------
def _regime_band_ok(regime: str, tc: float, ti: float) -> bool:
    lo, hi = min(tc, ti), max(tc, ti)
    if regime == "I-a":
        return hi < QUALIFY_SECONDS and lo >= 0.0
    if regime == "I-b":
        return lo >= QUALIFY_SECONDS + RAMP_SECONDS
    if regime == "II":
        return lo < QUALIFY_SECONDS <= hi
    return False


def aggregate(rows, scales):
    fam = {}
    for r in rows:
        P_m = p_only_match(r["PA"], r["PB"], scales)
        p_pass = provisional_pass(P_m)
        tc, ti = r["cont"]["t_meas"], r["int"]["t_meas"]
        reset_fired = r["int"]["n_resets"] > 0 and any(x["in_interruption_window"]
                                                       for x in r["int"]["resets"])
        band_ok = _regime_band_ok(r["regime"], tc, ti)
        tail_ok = r["cont"]["tail_stable"] and r["int"]["tail_stable"]
        structural = bool(reset_fired and band_ok and p_pass and tail_ok)

        r["p_match"] = {"provisional_pass": bool(p_pass), "joint_norm": P_m["joint_norm"],
                        "raw": P_m["raw"], "norm": P_m["norm"]}
        r["flags"] = {"reset_fired": bool(reset_fired), "band_ok": bool(band_ok),
                      "p_pass": bool(p_pass), "tail_stable": bool(tail_ok),
                      "structural_qualifying": structural}
        fam.setdefault(r["family"], {}).setdefault(r["regime"], []).append(r)

    summary = {}
    for family, regs in fam.items():
        summary[family] = {}
        for regime, sub in regs.items():
            n = len(sub)
            yld = sum(1 for r in sub if r["flags"]["structural_qualifying"]) / max(1, n)
            td = np.array([r["timer_diff"] for r in sub])
            reset_rate = sum(1 for r in sub if r["flags"]["reset_fired"]) / max(1, n)
            band_rate = sum(1 for r in sub if r["flags"]["band_ok"]) / max(1, n)
            p_rate = sum(1 for r in sub if r["flags"]["p_pass"]) / max(1, n)
            tail_rate = sum(1 for r in sub if r["flags"]["tail_stable"]) / max(1, n)
            invdiff = np.array([r["inventory"]["abs_diff"] for r in sub])
            med_res = {f: float(np.median([r["p_match"]["raw"][f]["cell"] for r in sub]))
                       for f in P_FIELDS}
            # hidden-variable values at measurement across schedules (for C3 spreads / Stage-5 MAD)
            x_meas = {f: np.array([r["int"]["X_meas"][f] for r in sub] + [r["cont"]["X_meas"][f]
                       for r in sub]) for f in X_FIELDS}
            mad = {f: float(np.median(np.abs(x_meas[f] - np.median(x_meas[f])))) for f in X_FIELDS}
            c4 = [r["c4_residual"] for r in sub if r["c4_residual"] is not None]
            c4_med = ({f: float(np.median([c[f] for c in c4])) for f in ("A", "M", "D", "B", "S")}
                      if c4 else None)
            summary[family][regime] = {
                "n_schedules": n, "yield": yld,
                "reset_rate": reset_rate, "band_rate": band_rate,
                "p_match_rate": p_rate, "tail_stable_rate": tail_rate,
                "timer_diff": {"min": float(td.min()), "median": float(np.median(td)),
                               "max": float(td.max()), "values": [float(x) for x in td]},
                "t_meas_cont": [r["cont"]["t_meas"] for r in sub],
                "t_meas_int": [r["int"]["t_meas"] for r in sub],
                "inventory_abs_diff": {"median": float(np.median(invdiff)),
                                       "max": float(invdiff.max())},
                "median_P_residual_cell": med_res,
                "hidden_MAD_across_schedules": mad,
                "c4_residual_median": c4_med,
            }
    return summary


def main():
    t0 = time.time()
    ap = argparse.ArgumentParser()
    ap.add_argument("--regimes", type=str, default="I-a,II,I-b")
    ap.add_argument("--n-ia", type=int, default=8)
    ap.add_argument("--n-ii", type=int, default=5)
    ap.add_argument("--n-ib", type=int, default=4)
    ap.add_argument("--jobs", type=int, default=1, help="worker processes (1 = serial)")
    ap.add_argument("--families", type=str, default="B1,B2")
    args = ap.parse_args()

    regimes = [x.strip() for x in args.regimes.split(",") if x.strip()]
    families = tuple(x.strip() for x in args.families.split(",") if x.strip())
    n_by_regime = {"I-a": args.n_ia, "II": args.n_ii, "I-b": args.n_ib}

    log_lines = []

    def log(s=""):
        print(s, flush=True)
        log_lines.append(s)

    log("=" * 118)
    log("PHASE N1-D — STAGE 3 — stability-timer interruption feasibility pilot (frozen substrate; P-only matcher)")
    log("=" * 118)
    log(f"  regime anchors (T steps, C steps): " + json.dumps(REGIMES))
    log(f"  families={families}  n(schedules/regime)={n_by_regime}  jobs={args.jobs}")
    log(f"  impulse={IMPULSE}  dt={DT}  harvest=uniform 16x16  probe cell={CENTER}")
    log(f"  C4 probe (I-a only) = {C4_PROBE_STEPS} steps ({C4_PROBE_STEPS*DT:.0f}s)")

    guard = test_matcher_blindness()
    log(f"  matcher blindness guard: {json.dumps(guard)}")

    # ---- build schedules (deterministic) -----------------------------------------------------------
    schedules = []
    for family in families:
        for regime in regimes:
            schedules.extend(gen_schedules(family, regime, n_by_regime.get(regime, 0)))
    log(f"\n[PLAN] {len(schedules)} independent schedules "
        f"({len(schedules)*2} member runs).")

    # ---- run (parallel across cores) ---------------------------------------------------------------
    log(f"\n[RUN] integrating schedules (jobs={args.jobs}) ...")
    results = []
    if args.jobs and args.jobs > 1:
        import multiprocessing as mp
        ctx = mp.get_context("fork")
        with ctx.Pool(processes=args.jobs) as pool:
            for i, res in enumerate(pool.imap_unordered(_worker, schedules, chunksize=1), 1):
                results.append(res)
                if i % 2 == 0 or i == len(schedules):
                    log(f"    [gen] {i}/{len(schedules)} schedules  ({time.time()-t0:.1f}s, "
                        f"rss={_rss_mb():.0f}MB)")
    else:
        for i, s in enumerate(schedules, 1):
            results.append(_worker(s))
            log(f"    [gen] {i}/{len(schedules)} schedules  ({time.time()-t0:.1f}s, rss={_rss_mb():.0f}MB)")

    # restore deterministic order
    results.sort(key=lambda r: (families.index(r["family"]), regimes.index(r["regime"]),
                                schedules.index(r["schedule"])))

    # ---- per-field reference scales (median interior max|dP| over all schedules) — P only ----------
    scales = {}
    for f in P_FIELDS:
        vals = [float(np.max(np.abs(r["PA"][f][INTERIOR] - r["PB"][f][INTERIOR]))) for r in results]
        scales[f] = max(1e-6, float(np.median(vals)))
    log("  pilot-derived s_f (median interior max|dP|): "
        + ", ".join(f"{f}={scales[f]:.6g}" for f in P_FIELDS))

    summary = aggregate(results, scales)

    # ---- report: distributions + feasibility -------------------------------------------------------
    log("\n" + "-" * 118)
    log("STAGE-3 FEASIBILITY SUMMARY  (distributions only; no clean/confounded labelling)")
    log("-" * 118)
    log(f"  {'family':6} {'regime':6} {'n':>3} {'yield':>6} {'reset':>6} {'band':>6} "
        f"{'Pmatch':>7} {'tailOk':>7} | timer_diff(min/med/max s)")
    for family in families:
        for regime in regimes:
            d = summary.get(family, {}).get(regime)
            if not d:
                continue
            td = d["timer_diff"]
            log(f"  {family:6} {regime:6} {d['n_schedules']:>3} {d['yield']:>6.2f} "
                f"{d['reset_rate']:>6.2f} {d['band_rate']:>6.2f} {d['p_match_rate']:>7.2f} "
                f"{d['tail_stable_rate']:>7.2f} | {td['min']:.2f}/{td['median']:.2f}/{td['max']:.2f}")

    log("\n" + "-" * 118)
    log("RESET CHECKLISTS  (per schedule; INT member)")
    log("-" * 118)
    for r in results:
        s = r["schedule"]
        chk = r["int"]["B1_checklist"] or r["int"]["B2_checklist"] or {}
        log(f"  {r['family']:3} {r['regime']:4} Q={s['Q_int']:>4} I={s['I']:>3} a={s['amplitude']:.3f} "
            f"| resets={r['int']['n_resets']} causes={r['int']['resets'][:1]} "
            f"| chk={json.dumps(chk) if chk else '-'}")

    log("\n" + "-" * 118)
    log("HIDDEN-VARIABLE SPREAD (median absolute deviation across schedules)  ->  Stage-5 tau_X evidence")
    log("-" * 118)
    for family in families:
        for regime in regimes:
            d = summary.get(family, {}).get(regime)
            if not d:
                continue
            log(f"  {family:3} {regime:4}: " + ", ".join(f"{f}={d['hidden_MAD_across_schedules'][f]:.3e}"
                                                        for f in X_FIELDS))

    log("\n" + "-" * 118)
    log("PER-FIELD MEDIAN P RESIDUAL (raw interior max|dP|)")
    log("-" * 118)
    for family in families:
        for regime in regimes:
            d = summary.get(family, {}).get(regime)
            if not d:
                continue
            log(f"  {family:3} {regime:4}: " + ", ".join(f"{f}={d['median_P_residual_cell'][f]:.3e}"
                                                        for f in P_FIELDS))

    log("\n" + "-" * 118)
    log("C4 SHORT-PROBE residual (I-a only; median per-field max|dP1-dP2| over the probe)")
    log("-" * 118)
    for family in families:
        d = summary.get(family, {}).get("I-a")
        if not d or not d.get("c4_residual_median"):
            continue
        log(f"  {family:3} I-a: " + ", ".join(f"{f}={d['c4_residual_median'][f]:.3e}"
                                              for f in ("A", "M", "D", "B", "S")))

    log("\n" + "-" * 118)
    log("INVENTORY DIVERGENCE (per-site cumulative input; INT vs CONT)")
    log("-" * 118)
    for family in families:
        for regime in regimes:
            d = summary.get(family, {}).get(regime)
            if not d:
                continue
            log(f"  {family:3} {regime:4}: median|diff|={d['inventory_abs_diff']['median']:.4f} "
                f"max|diff|={d['inventory_abs_diff']['max']:.4f}")

    # ---- write outputs -----------------------------------------------------------------------------
    out = {
        "protocol": "PHASE_N1D_STAGE2_STABILITY_TIMER_INTERRUPTION_PAIR_DESIGN.md (Rev 3.1, FROZEN)",
        "stage": "Stage-3 stability-timer interruption feasibility pilot",
        "scope": "distributions + feasibility only; no clean/confounded labels; no Delta_min; no interpreter",
        "apparatus": {"grid": [W, H], "dt": DT, "impulse": IMPULSE, "harvest": "uniform",
                      "center_probe_cell": list(CENTER), "c4_probe_steps": C4_PROBE_STEPS,
                      "quantify_seconds": QUALIFY_SECONDS, "ramp_seconds": RAMP_SECONDS,
                      "P_fields": list(P_FIELDS), "X_fields": list(X_FIELDS)},
        "regime_anchors": REGIMES,
        "matcher_blindness_guard": guard,
        "pilot_scales_sf": scales,
        "summary": summary,
        "schedules": [r["schedule"] for r in results],
        "rows": [{k: v for k, v in r.items() if k not in ("PA", "PB", "XA", "XB")} for r in results],
        "digests": [{"family": r["family"], "regime": r["regime"],
                     "digest_cont": r["digest_cont"], "digest_int": r["digest_int"]}
                    for r in results],
    }
    with open(os.path.join(_THIS, "n1d_stage3_timer_pilot.json"), "w") as fh:
        json.dump(out, fh, indent=2, default=float)

    np.savez_compressed(
        os.path.join(_THIS, "n1d_stage3_timer_pilot_endpoints.npz"),
        PA=np.stack([np.stack([r["PA"][f] for f in P_FIELDS]) for r in results]),
        PB=np.stack([np.stack([r["PB"][f] for f in P_FIELDS]) for r in results]),
        XA=np.stack([np.stack([r["XA"][f] for f in X_FIELDS]) for r in results]),
        XB=np.stack([np.stack([r["XB"][f] for f in X_FIELDS]) for r in results]),
        meta=np.array([f"{r['family']}|{r['regime']}|Q{r['schedule']['Q_int']}|I{r['schedule']['I']}"
                       for r in results]),
        p_fields=np.array(P_FIELDS), x_fields=np.array(X_FIELDS),
    )

    log("\n  wrote n1d_stage3_timer_pilot.json + .log + _endpoints.npz")
    log(f"  total elapsed {time.time()-t0:.1f}s  (peak rss={_rss_mb():.0f}MB)")

    with open(os.path.join(_THIS, "n1d_stage3_timer_pilot.log"), "w") as fh:
        fh.write("\n".join(log_lines) + "\n")


if __name__ == "__main__":
    main()

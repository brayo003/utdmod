#!/usr/bin/env python3
"""
burst_and_qualification.py
==========================
S-CHANNEL ENVIRONMENTAL ACCESSIBILITY AUDIT  (§4 burst-EWMA accessibility,
§5 joint simultaneous qualification).

READ-ONLY. Reuses the verbatim Java single-cell reference step from the prior
audit harness (S_CHANNEL_REFERENCE_AUDIT/harness/S_REFERENCE_TESTS.py) so that no
production equation, coefficient, threshold, timer or gate is altered here.

The point of this module:
  * keep the INSTANTANEOUS impulse separate from the BURST-EWMA threshold;
  * compute the 5 s EWMA response with the REAL timestep (dt=0.25 s) and the
    REAL per-step impulse sequence (not a single event vs a rate threshold);
  * ask whether any existing environmental action (or combination) can hold the
    four-condition stability conjunction for 120 s of game time.

Outputs:
  ../results/burst_ewma_accessibility.json
  ../results/joint_qualification.json
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent
RESULTS = AUDIT / "results"
RESULTS.mkdir(parents=True, exist_ok=True)

# Reuse the verbatim Java reference step (read-only import).
REF_HARNESS = Path(
    "/home/lenovo/Git/new_world/analysis/S_CHANNEL_REFERENCE_AUDIT/harness"
)
sys.path.insert(0, str(REF_HARNESS))
from S_REFERENCE_TESTS import java_step, State, J  # noqa: E402

DT = 0.25                    # ParameterSet.INTEGRATION_DT_SECONDS (5 ticks)
ALPHA = DT / J.sBurstEwmaTauSeconds   # 0.05
BURST_T = J.sBurstRateThreshold       # 0.04
A_MIN, A_MAX = J.sStableActivationMin, J.sStableActivationMax  # 0.08, 1.0
M_MIN, D_MIN = J.sStableMemoryMin, J.sStableDepthMin          # 0.03, 0.05


# ---------------------------------------------------------------------------
# Pure burst-EWMA recurrence (no other substrate coupling) — isolates §4.
# ---------------------------------------------------------------------------
def ewma_trace(impulses):
    burst = 0.0
    out = []
    for imp in impulses:
        burst = burst + (max(0.0, imp) - burst) * ALPHA
        out.append(burst)
    return out


def steps_to_fall_below(peak, target=BURST_T):
    """Steps for an EWMA decaying with factor (1-alpha) to drop below target."""
    if peak <= target:
        return 0
    return math.ceil(math.log(target / peak) / math.log(1.0 - ALPHA))


def steps_to_rise_above(m, target=BURST_T):
    """Steps for a constant impulse m applied every step to first exceed target.
    burst_n = m*(1-(1-alpha)^n).  Solve for n."""
    if m <= target:
        return None
    return math.ceil(math.log(1.0 - target / m) / math.log(1.0 - ALPHA))


def burst_section():
    out = {"alpha": ALPHA, "tau_seconds": J.sBurstEwmaTauSeconds,
           "burst_threshold": BURST_T, "dt_seconds": DT}

    # --- (A) single impulse from a zero baseline -----------------------------
    single = []
    for m in [0.0010, 0.0015, 0.0036, 0.0044, 0.015, 0.025, 0.042, 0.078,
              0.25, 0.50, 0.80, 1.045]:
        peak = ALPHA * m
        single.append({
            "impulse": m,
            "peak_burst": peak,
            "exceeds_threshold": peak >= BURST_T,
            "steps_below_after_peak": steps_to_fall_below(peak),
        })
    out["A_single_impulse"] = single
    out["A_note"] = (
        "A single impulse sets burst = alpha*impulse = 0.05*impulse.  An impulse "
        "must exceed 0.80 to push a SINGLE event's EWMA past 0.04.  The instantaneous "
        "impulse (any magnitude) is NOT the same quantity as the EWMA threshold."
    )

    # --- (B) repeated impulses at a fixed interval ---------------------------
    repeated = []
    for m in [0.0036, 0.015, 0.042, 0.078, 0.25, 1.045]:
        for period in [1, 5, 20]:   # every step, every 5 steps (1.25s), every 20 steps (5s)
            imps = []
            for k in range(4000):
                imps.append(m if (k % period == 0) else 0.0)
            tr = ewma_trace(imps)
            peak = max(tr)
            repeated.append({
                "impulse": m, "period_steps": period,
                "peak_burst": peak, "exceeds_threshold": peak >= BURST_T,
                "steady_burst": tr[-1],
            })
    out["B_repeated_impulses"] = repeated
    out["B_note"] = (
        "For a CONSTANT impulse every step the EWMA converges to the impulse "
        "magnitude itself.  Hence a sustained per-step impulse >= 0.04 eventually "
        "pushes burst above threshold; the crossing time is longest for the smallest "
        "impulse and shortest for amplified mining impulses."
    )

    # --- (C) sustained per-step impulse: crossing and recovery ---------------
    sustained = []
    for m in [0.0036, 0.0100, 0.0180, 0.0300, 0.0390, 0.0400, 0.0420, 0.0780, 1.0450]:
        n_cross = steps_to_rise_above(m)
        sustained.append({
            "impulse": m,
            "steady_burst": m,
            "steps_to_exceed": n_cross,
            "seconds_to_exceed": None if n_cross is None else n_cross * DT,
        })
    out["C_sustained_step_impulse"] = sustained

    # --- (E) recovery windows after activity stops ---------------------------
    recovery = []
    for peak in [0.042, 0.078, 0.25, 0.50, 1.045]:
        recovery.append({
            "burst_peak": peak,
            "steps_to_lt_0.04": steps_to_fall_below(peak),
            "seconds_to_lt_0.04": steps_to_fall_below(peak) * DT,
        })
    out["E_recovery_from_peak"] = recovery
    out["E_note"] = (
        "Recovery uses the unhealthy (peak) burst as the starting point.  A single "
        "stone break (0.042) peaks burst at 0.0021 (already < 0.04).  Only amplified/"
        "aggregated mining can start recovery from above 0.04."
    )

    # half-life
    out["half_life_steps"] = math.log(0.5) / math.log(1.0 - ALPHA)
    out["half_life_seconds"] = out["half_life_steps"] * DT
    return out


# ---------------------------------------------------------------------------
# §5 joint qualification with the verbatim Java substrate step.
# ---------------------------------------------------------------------------
def run_seq(inputs, init=None, collect=False):
    s = init if init is not None else State()
    rows = []
    for t, ext in enumerate(inputs):
        s, d = java_step(s, ext)
        if collect:
            r = {"t": t, "A": s.A, "M": s.M, "D": s.D, "burst": s.burst,
                 "S": s.S, "stab_timer": s.stab_timer, "stable": d["stable"],
                 "stability_gate": d["stability_gate"]}
            rows.append(r)
    return s, rows


def steady_state(ext, n=20000):
    s, _ = run_seq([ext] * n)
    stable = (A_MIN <= s.A <= A_MAX and s.M >= M_MIN and s.D >= D_MIN
              and s.burst < BURST_T)
    return {"input_per_step": ext, "A": s.A, "M": s.M, "D": s.D, "B": s.B,
            "burst": s.burst, "S": s.S, "stable_at_steady": stable}


def qualification_section():
    out = {}

    # (1) constant-input sweep: which per-step impulse (if any) satisfies the
    # conjunction at steady state?
    sweep = []
    qualifying = []
    for i in range(0, 121):
        ext = 0.0005 + (0.06 - 0.0005) * i / 120.0
        r = steady_state(ext)
        if r["stable_at_steady"]:
            qualifying.append(r)
        sweep.append({"ext": round(ext, 5),
                      "A": round(r["A"], 5), "M": round(r["M"], 5),
                      "D": round(r["D"], 5), "burst": round(r["burst"], 5),
                      "stable": r["stable_at_steady"]})
    out["constant_input_sweep"] = sweep
    out["qualifying_constant_inputs"] = qualifying
    if qualifying:
        lo = qualifying[0]["input_per_step"]
        hi = qualifying[-1]["input_per_step"]
        out["qualifying_input_window"] = {"min": lo, "max": hi}
        # full 120 s continuous run at the middle of the window
        mid = (lo + hi) / 2.0
        inputs = [mid] * int(700 / DT)   # 700 s
        s, rows = run_seq(inputs, collect=True)
        t_gate_pos = next((r["t"] for r in rows if r["stability_gate"] > 0), None)
        t_gate_full = next((r["t"] for r in rows if r["stability_gate"] >= 1.0), None)
        t_S_rise = next((r["t"] for r in rows if r["S"] > 0.5 + 1e-9), None)
        out["constant_mid_run"] = {
            "input_per_step": mid,
            "seconds": len(inputs) * DT,
            "first_stable_tick": next((r["t"] for r in rows if r["stable"]), None),
            "first_gate_positive_tick": t_gate_pos,
            "first_gate_full_tick": t_gate_full,
            "first_S_above_neutral_tick": t_S_rise,
            "S_max": max(r["S"] for r in rows),
            "S_final": s.S,
            "stab_timer_max_s": max(r["stab_timer"] for r in rows),
        }

    # (2) environmental-magnitude constant impulses (what gameplay actually emits).
    env_constants = []
    labels = {
        "movement_walk_per_event": 0.0030,
        "movement_elytra_per_event": 0.0070,
        "deep_mining_event": 0.0015,
        "exploration_event": 0.0010,
        "forestry_sapling": 0.015,
        "forestry_mature": 0.025,
        "portal": 0.05,
    }
    for name, m in labels.items():
        env_constants.append(dict(name=name, **steady_state(m)))
    # stone mining base and amplified mining as constant per-step inputs
    for label, m in [("mining_stone_base", 0.042),
                     ("mining_amplified_5x", 0.042 * 6.0),
                     ("mining_amplified_24.88x", 0.042 * 25.88)]:
        env_constants.append(dict(name=label, **steady_state(m)))
    out["environmental_constant_inputs"] = env_constants

    # (3) realistic MINING burst pattern: rate-multiplier growth then decay.
    #     Base stone 0.042, rate increments +1 per break, *0.98 decay per step.
    def mining_sequence(n_breaks, inter_break_steps, total_steps):
        rate = 0.0
        imps = []
        since = 0
        breaks_done = 0
        for k in range(total_steps):
            rate *= 0.98
            if rate < 0.01:
                rate = 0.0
            if breaks_done < n_breaks and since >= inter_break_steps:
                applied = 0.042 * (1.0 + rate * 0.12)
                imps.append(applied)
                rate += 1.0
                since = 0
                breaks_done += 1
            else:
                imps.append(0.0)
            since += 1
        return imps

    sequences = {
        # fast mining: one stone break per step (rate multiplier grows)
        "fast_mining_1_per_step": mining_sequence(1200, 1, 2400),
        # moderate: one break per 0.5 s
        "mining_1_per_2_steps": mining_sequence(600, 2, 2400),
        # slow: one break per 2 s
        "mining_1_per_8_steps": mining_sequence(300, 8, 2400),
    }
    seq_results = {}
    for name, imps in sequences.items():
        s, rows = run_seq(imps, collect=True)
        seq_results[name] = {
            "n_breaks": sum(1 for i in imps if i > 0),
            "impulse_max": max(imps),
            "burst_max": max(r["burst"] for r in rows),
            "burst_final": s.burst,
            "A_max": max(r["A"] for r in rows),
            "M_max": max(r["M"] for r in rows),
            "D_max": max(r["D"] for r in rows),
            "stab_timer_max_s": max(r["stab_timer"] for r in rows),
            "stable_fraction": sum(r["stable"] for r in rows) / len(rows),
            "S_max": max(r["S"] for r in rows),
            "S_final": s.S,
        }
    out["mining_burst_sequences"] = seq_results

    # (4) MIXED: movement every step (keeps A warm) + isolated mining burst.
    #     Movement magnitude per integration step (accumulated over the 5-tick
    #     window): the low end uses the per-event value, the high end a 5x
    #     accumulation representative of continuous walking.
    mixed = {}
    for move in [0.0036, 0.018]:
        base = [move] * 2400
        for k in range(200, 260):   # 15 s burst of stone mining
            base[k] += 0.042
        s, rows = run_seq(base, collect=True)
        mixed[f"movement_{move}_plus_stoneburst"] = {
            "burst_max": max(r["burst"] for r in rows),
            "stab_timer_max_s": max(r["stab_timer"] for r in rows),
            "stable_fraction": sum(r["stable"] for r in rows) / len(rows),
            "A_max": max(r["A"] for r in rows),
            "A_final": s.A, "M_max": max(r["M"] for r in rows),
            "D_max": max(r["D"] for r in rows),
            "S_max": max(r["S"] for r in rows),
        }
    out["mixed_sequences"] = mixed

    return out


def main():
    burst = burst_section()
    qual = qualification_section()
    with open(RESULTS / "burst_ewma_accessibility.json", "w") as f:
        json.dump(burst, f, indent=2)
    with open(RESULTS / "joint_qualification.json", "w") as f:
        json.dump(qual, f, indent=2)

    print("=== burst EWMA ===")
    print(f"alpha={ALPHA} threshold={BURST_T} half-life={burst['half_life_seconds']:.3f}s")
    print("single stone 0.042 -> peak burst",
          next(x["peak_burst"] for x in burst["A_single_impulse"] if x["impulse"] == 0.042))
    print("=== qualification ===")
    q = qual.get("qualifying_constant_inputs", [])
    if q:
        print(f"qualifying constant per-step input window: "
              f"{qual['qualifying_input_window']}")
        print("mid run:", qual["constant_mid_run"])
    else:
        print("NO qualifying constant input found")
    print("mining sequences:")
    for k, v in qual["mining_burst_sequences"].items():
        print(f"  {k}: burst_max={v['burst_max']:.4f} stab_max={v['stab_timer_max_s']:.2f} "
              f"stable_frac={v['stable_fraction']:.4f} S_max={v['S_max']:.4f}")
    print("mixed:")
    for k, v in qual["mixed_sequences"].items():
        print(f"  {k}: burst_max={v['burst_max']:.4f} stab_max={v['stab_timer_max_s']:.2f} "
              f"stable_frac={v['stable_fraction']:.4f}")
    print("=== DONE ===")


if __name__ == "__main__":
    main()

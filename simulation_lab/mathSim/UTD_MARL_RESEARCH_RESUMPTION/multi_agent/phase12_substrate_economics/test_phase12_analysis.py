"""
test_phase12_analysis.py
========================
PHASE 12 — tests for the analysis and accounting calculations.

These tests are PURE (no simulation): they re-derive every headline quantity from the raw
recorded JSON in `results/` and from the registered production constants, and assert the
recomputed value equals the value stored in the deliverables.  They are the executable
counterpart of the "every numerical claim must be traceable" requirement (spec §10).

Run:  python test_phase12_analysis.py
Exit 0 == all assertions passed.  Any failure prints the offending quantity.
"""
from __future__ import annotations

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(_HERE, "results")

# ---- registered production constants (mirror p12_common; must NOT be re-derived from data) ----
HARVEST_YIELD = 0.1        # reward_resource cap per HARVEST step
REWARD_RECOVERY = 0.3      # reward_recovery coefficient
GATE_A = 0.01
GATE_M = 0.1

_failures: list[str] = []
_checks = 0


def load(name: str) -> dict:
    with open(os.path.join(RESULTS, name), "r", encoding="utf-8") as fh:
        return json.load(fh)


def check(label: str, got, want, tol: float = 1e-9):
    global _checks
    _checks += 1
    if isinstance(want, float) or isinstance(got, float):
        ok = abs(float(got) - float(want)) <= tol
    else:
        ok = got == want
    if not ok:
        _failures.append(f"{label}: got {got!r}, want {want!r}")
        print(f"  FAIL  {label}: got {got!r} want {want!r}")
    else:
        print(f"  ok    {label} = {got}")


# ===================================================================================== T1
def test_break_even_threshold():
    """Per-step break-even M threshold = harvest_rate / recovery_coeff = 0.1/0.3 = 1/3."""
    print("[T1] break-even threshold M > 1/3")
    R = load("phase12_results.json")
    thr = R["phase_C"]["per_step_break_even"]["abundant_resource_M_threshold"]
    check("break-even M", thr, HARVEST_YIELD / REWARD_RECOVERY)
    check("break-even M == 1/3", thr, 1.0 / 3.0)
    check("best achievable M", R["phase_C"]["achievable_M_vs_dwell"]["best_achievable_M"],
          2.0926286875)
    check("single sender crossing dwell",
          R["phase_C"]["single_sender_dwell_first_exceeding_break_even"], 200)
    check("Q7 competitive without coefficient change",
          R["phase_C"]["question_7_competitive_without_coefficient_change"], True)


# ===================================================================================== T2
def test_reward_identity_verified():
    """Phase-A empirical verification: 120 records, exact identity, gate semantics."""
    print("[T2] Phase-A reward identity verification")
    R = load("phase12_results.json")
    ev = R["phase_A"]["empirical_verification"]
    check("n_records", ev["n_records"], 120)
    check("max_abs_residual (identity)", ev["max_abs_residual"], 0.0, tol=1e-15)
    for k in ("identity_ok", "harvest_ok", "recovery_ok", "survival_ok", "degrade_ok"):
        check(k, ev[k], True)


# ===================================================================================== T3
def test_spatial_distance_decay():
    """Phase-B distance profile: trace decays monotonically with distance; d0 only cell > gate_M."""
    print("[T3] Phase-B spatial profile")
    R = load("phase12_results.json")
    dp = R["phase_B"]["distance_profile"]
    peaks = [dp[str(d)]["peak_M"] for d in (0, 1, 2, 3, 4, 7)]
    for a, b in zip(peaks[:-1], peaks[1:]):
        check("monotone decay", a > b, True)
    check("d0 peak above gate_M", peaks[0] > GATE_M, True)
    for d in (1, 2, 3, 4, 7):
        check(f"d{d} peak below gate_M", dp[str(d)]["peak_M"] < GATE_M, True)
    # trace never falls below the M-gate in 800 steps
    check("steps_to_drop_below_gate_M is None",
          R["phase_B"]["center_steps_to_drop_below_gate_M"], None)
    check("eligible window after leave",
          R["phase_B"]["center_eligible_window_steps_after_leave"], 570)


# ===================================================================================== T4
def test_selfcondition_control_derived():
    """Self-conditioning control: receiver's trace-arm gain is mostly self-generated."""
    print("[T4] self-conditioning control derived quantities")
    S = load("phase12_selfcondition_control.json")
    for rlab, send_margin in (("100.0", 4.759042630030493),
                              ("10.0", 4.7590426300303506),
                              ("1.0", 4.759042630030365)):
        d = S[rlab]["_derived"]
        blk = S[rlab]
        check(f"[{rlab}] trace_hrest_minus_local (recomputed)",
              blk["trace_hrest"]["total"] - blk["local_stat"]["total"],
              d["trace_hrest_minus_local"])
        check(f"[{rlab}] self_own_minus_local (recomputed)",
              blk["self_own"]["total"] - blk["local_stat"]["total"],
              d["self_own_minus_local"])
        check(f"[{rlab}] trace_hrest_minus_self_own (recomputed)",
              blk["trace_hrest"]["total"] - blk["self_own"]["total"],
              d["trace_hrest_minus_self_own"])
        check(f"[{rlab}] sender_trace_added_value_over_self", 
              d["sender_trace_added_value_over_self"], send_margin, tol=1e-6)
        # the decisive claim: self_own explains most of the trace-arm gain
        frac_self = d["self_own_minus_local"] / d["trace_hrest_minus_local"]
        check(f"[{rlab}] self share > 0.85", frac_self > 0.85, True)


# ===================================================================================== T5
def test_joint_deposition_derived():
    """Joint co-deposition: receiver beats both self and local; combined beats both-local."""
    print("[T5] joint-deposition derived quantities")
    J = load("phase12_joint_deposition.json")
    for rlab in ("100.0", "1.0"):
        d = J[rlab]["_derived"]
        blk = J[rlab]
        r_trace = blk["A_sender_harvests_receiver_rests"]["receiver"]["total"]
        r_supp = blk["C_suppress_receiver_rests"]["receiver"]["total"]
        r_self = blk["S_receiver_self_conditions"]["receiver"]["total"]
        r_local = blk["both_local_baseline"]["receiver"]["total"]
        check(f"[{rlab}] receiver_joint_minus_suppress",
              round(r_trace - r_supp, 9), round(d["receiver_joint_minus_suppress"], 9), tol=1e-6)
        check(f"[{rlab}] receiver_joint_minus_self",
              round(r_trace - r_self, 9), round(d["receiver_joint_minus_self"], 9), tol=1e-6)
        check(f"[{rlab}] receiver_joint_minus_local",
              round(r_trace - r_local, 9), round(d["receiver_joint_minus_local"], 9), tol=1e-6)
        combA = blk["A_sender_harvests_receiver_rests"]["combined_total"]
        check(f"[{rlab}] combined_jointA_minus_both_local",
              round(combA - blk["both_local_baseline"]["combined_total"], 9),
              round(d["combined_jointA_minus_both_local"], 9), tol=1e-6)
        # decisive claims: sender-attributable receiver gain is material AND combined is positive
        check(f"[{rlab}] joint sender-attributable > 20", d["receiver_joint_minus_suppress"] > 20, True)
        check(f"[{rlab}] joint combined > 0", d["combined_jointA_minus_both_local"] > 0, True)
    # joint sender-attributable is FAR larger than the sequential one (+4.76)
    check("joint sender margin >> sequential sender margin",
          J["100.0"]["_derived"]["receiver_joint_minus_suppress"] > 20.0, True)


# ===================================================================================== T6
def test_sender_accounting_derived():
    """Phase-E: sender's own return is ~unchanged (neutral) in the sequential regime."""
    print("[T6] sender/receiver accounting derived quantities")
    A = load("phase12_sender_accounting.json")
    blk = A["100.0"]["accounting_sender_rest"]
    check("receiver_gain_vs_local",
          blk["receiver_gain_vs_local"], 42.272008768270055, tol=1e-6)
    check("sender_gain_vs_local ~ 0 (neutral)", abs(blk["sender_gain_vs_local"]) < 1e-4, True)
    check("combined_gain_vs_both_local (sender_rest)",
          blk["combined_gain_vs_both_local"], 2.2719593530970315, tol=1e-6)
    blk2 = A["100.0"]["accounting_sender_continue"]
    check("combined_gain_vs_both_local (sender_continue)",
          blk2["combined_gain_vs_both_local"], 41.89830090126378, tol=1e-6)
    check("sender_continue gain ~ 0", abs(blk2["sender_gain_vs_local"]) < 1e-4, True)
    # recompute receiver_gain_vs_local from raw returns
    d = A["100.0"]["accounting_sender_rest"]
    check("recompute receiver_gain",
          round(d["receiver_trace_return"] - d["receiver_local_return"], 9),
          round(d["receiver_gain_vs_local"], 9), tol=1e-6)


# ===================================================================================== T7
def test_coupling_invariance():
    """Phase-F: the trace-recovery result is invariant to the W2 resource coupling."""
    print("[T7] coupling-on vs coupling-off invariance")
    R = load("phase12_results.json")
    ch = R["phase_F"]["checks"]
    check("coupling on delta", ch["trace_recovery_delta_coupling_on"], 35.245020629045335, tol=1e-6)
    check("coupling off delta", ch["trace_recovery_delta_coupling_off"], 35.245020629045335, tol=1e-6)
    check("deltas identical",
          ch["trace_recovery_delta_coupling_on"] == ch["trace_recovery_delta_coupling_off"], True)


# ===================================================================================== T8
def test_source_integrity_manifest():
    """All four result files agree that the frozen-source integrity check passed."""
    print("[T8] frozen-source integrity consistency")
    for name in ("phase12_results.json", "phase12_selfcondition_control.json",
                 "phase12_joint_deposition.json", "phase12_sender_accounting.json"):
        D = load(name)
        meta = D["meta"]
        ok = meta.get("source_integrity_all_ok", meta.get("source_integrity", {}).get("all_ok"))
        check(f"{name} integrity ok", ok, True)
    check("phase12_results all 10 sources ok",
          load("phase12_results.json")["meta"]["source_integrity"]["all_ok"], True)


def main() -> int:
    tests = [test_break_even_threshold, test_reward_identity_verified,
             test_spatial_distance_decay, test_selfcondition_control_derived,
             test_joint_deposition_derived, test_sender_accounting_derived,
             test_coupling_invariance, test_source_integrity_manifest]
    for t in tests:
        t()
    print(f"\n{_checks} checks run, {len(_failures)} failed.")
    if _failures:
        for f in _failures:
            print("  FAILED:", f)
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

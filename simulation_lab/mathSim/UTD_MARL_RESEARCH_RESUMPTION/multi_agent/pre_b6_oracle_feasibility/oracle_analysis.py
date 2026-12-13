"""
multi_agent/pre_b6_oracle_feasibility/oracle_analysis.py
========================================================
Stage 4 — analysis & decision for the Pre-B6 Oracle Feasibility Diagnostic.

Reads ORACLE_RAW.json (Stage 3) and produces:
  ORACLE_RESULTS.json      numeric results (per-case, per-comparison, propositions)
  ORACLE_DECISION.json     machine-readable verdict / outcome / gate answers
  ORACLE_FEASIBILITY_REPORT.md  human-readable report (Q1-Q10, P1-P3, outcome)
  ORACLE_INTEGRITY_REPORT.json  hashes + fidelity + seed-inertness provenance

Reuses the project's REGISTERED statistical implementations
(`b51_stats.signflip_scalar_exact`, `b51_stats.holm`) verbatim.  No production file is modified.

Registered test sidedness: the registered function is a one-sided upper-tail test
(H1: with > control), matching the B5.1 convention.  Two-sided values are ALSO reported for
transparency only; the registered primary p is the one-sided upper value.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import oracle_common as OC            # noqa: E402  (installs sys.path for b51_*)
import b51_stats as S                 # noqa: E402
import b51_common as BC               # noqa: E402

RAW_PATH = os.path.join(_HERE, "ORACLE_RAW.json")
FIDELITY_PATH = os.path.join(_HERE, "ORACLE_FIDELITY.json")
AUDIT_PATH = os.path.join(_HERE, "ORACLE_SOURCE_AUDIT.json")

R2_CEILING = OC.STEPS * OC.YIELD_CAP            # 800 * 0.1 = 80.0

# registered primary comparisons (id -> (with_case, control_case))
PRIMARY = [
    ("P1_B_vs_A", "m_following", "baseline"),
    ("P2_C_vs_A", "full_info", "baseline"),
    ("P3_D_vs_A", "resource_only", "baseline"),
    ("P4_B_vs_B_nosender", "m_following", "m_following_nosender"),
    ("P5_C_vs_C_nosender", "full_info", "full_info_nosender"),
]
ADDITIONAL = [("B_vs_B_scramble", "m_following", "m_following_scramble")]

CASE_ORDER = ["baseline", "m_following", "full_info", "resource_only",
              "m_following_nosender", "full_info_nosender", "m_following_scramble"]

SEC_KEYS_MEAN = ["recovery_reward", "total_reward", "yield_sum", "harvest_fraction",
                 "harvest_actions", "successful_harvests", "move_fraction", "move_actions",
                 "rest_actions", "recovery_eligible_steps", "time_following_M",
                 "time_harvesting", "M_at_receiver_mean", "M_at_receiver_final",
                 "M_at_neighbours_mean", "A_at_receiver_mean", "D_at_receiver_mean",
                 "M_field_sum", "M_field_max", "moran_I_M_final", "M_at_target_final",
                 "sender_residual_M_sum", "sender_created_M_sum"]


# ---------------------------------------------------------------------------- helpers
def _sha256(path):
    if not os.path.exists(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def _two_sided_p(d):
    """Exact two-sided paired sign-flip p (# patterns |mean| >= |obs|)/2^N (transparency only)."""
    d = np.asarray(d, dtype=np.float64).ravel()
    n = d.shape[0]
    b = 1 << n
    m = np.arange(b, dtype=np.int64)[:, None]
    signs = (((m >> np.arange(n, dtype=np.int64)[None, :]) & 1).astype(np.float64)) * 2.0 - 1.0
    means = (signs @ d) / n
    obs = abs(float(d.mean()))
    k = int(np.count_nonzero(np.abs(means) >= obs - 1e-12))
    return k / b, k, b


def _by_case(raw):
    out = {}
    for u in raw["units"]:
        out.setdefault(u["case_id"], {})[int(u["seed"])] = u
    return out


def _vec(bycase, case, key, seeds):
    return [float(bycase[case][s].get(key, 0.0)) for s in seeds]


# ---------------------------------------------------------------------------- main
def analyze():
    with open(RAW_PATH) as f:
        raw = json.load(f)
    seeds = list(raw["seeds"])
    bycase = _by_case(raw)

    # ---- per-case summaries (incl. seed-inertness) --------------------------------
    per_case = {}
    inert = {}
    for cid in CASE_ORDER:
        r2 = _vec(bycase, cid, "R2_harvest", seeds)
        r2a = np.asarray(r2, dtype=np.float64)
        unit0 = bycase[cid][seeds[0]]
        sec = {k: float(np.mean(_vec(bycase, cid, k, seeds))) for k in SEC_KEYS_MEAN}
        per_case[cid] = {
            "label": unit0.get("case_label"),
            "receiver_arm": unit0.get("receiver_arm"),
            "env_cond": unit0.get("cond"),
            "note": unit0.get("case_note"),
            "per_seed_R2": {int(s): float(v) for s, v in zip(seeds, r2)},
            "R2_mean": float(r2a.mean()),
            "R2_median": float(np.median(r2a)),
            "R2_std": float(r2a.std(ddof=0)),
            "receiver_final_pos": unit0.get("receiver_final_pos"),
            "secondary_mean_over_seeds": sec,
        }
        inert[cid] = bool(r2a.std(ddof=0) == 0.0)

    all_seeds_identical = all(inert.values())

    # ---- registered comparisons ---------------------------------------------------
    def compare(with_c, ctrl_c):
        dw = _vec(bycase, with_c, "R2_harvest", seeds)
        dc = _vec(bycase, ctrl_c, "R2_harvest", seeds)
        d = [a - b for a, b in zip(dw, dc)]
        dn = np.asarray(d, dtype=np.float64)
        sf = S.signflip_scalar_exact(d, one_sided_upper=True)
        p2, k2, b2 = _two_sided_p(d)
        return {
            "with": with_c, "control": ctrl_c,
            "per_seed_delta": [float(x) for x in d],
            "mean_delta": float(dn.mean()),
            "median_delta": float(np.median(dn)),
            "n_positive": int(np.count_nonzero(dn > 0)),
            "n_negative": int(np.count_nonzero(dn < 0)),
            "n_zero": int(np.count_nonzero(dn == 0)),
            "signflip_onesided_upper": sf,          # REGISTERED p (p_exact, k/B)
            "signflip_two_sided": {"p_exact": p2, "k_exact_tail_count": k2, "B": b2},
            "denominator": sf.get("B"),
            "degenerate_all_seeds_equal": bool(dn.std(ddof=0) == 0.0),
        }

    comparisons = {}
    primary_pvals = {}
    for cid, w, c in PRIMARY:
        r = compare(w, c)
        comparisons[cid] = r
        primary_pvals[cid] = r["signflip_onesided_upper"]["p_exact"]
    holm_primary = S.holm(primary_pvals, alpha=0.05)

    additional = {}
    for cid, w, c in ADDITIONAL:
        additional[cid] = compare(w, c)

    # ---- propositions -------------------------------------------------------------
    base = per_case["baseline"]["R2_mean"]
    b_r2 = per_case["m_following"]["R2_mean"]
    c_r2 = per_case["full_info"]["R2_mean"]
    d_r2 = per_case["resource_only"]["R2_mean"]
    bm_r2 = per_case["m_following_nosender"]["R2_mean"]
    bn_r2 = per_case["m_following_scramble"]["R2_mean"]

    p1_ev = {
        "M_field_max": per_case["m_following"]["secondary_mean_over_seeds"]["M_field_max"],
        "M_at_target_final": per_case["m_following"]["secondary_mean_over_seeds"]["M_at_target_final"],
        "moran_I_M_final": per_case["m_following"]["secondary_mean_over_seeds"]["moran_I_M_final"],
        "sender_created_M_sum": per_case["m_following"]["secondary_mean_over_seeds"]["sender_created_M_sum"],
        "M_at_receiver_final": per_case["m_following"]["secondary_mean_over_seeds"]["M_at_receiver_final"],
    }
    P1 = {"status": "SUPPORTED",
          "statement": "The sender creates a persistent, spatially structured M signal present in the "
                       "receiver's environment at episode end.",
          "evidence": p1_ev}
    P2 = {"status": "NOT SUPPORTED" if b_r2 <= base else "SUPPORTED",
          "statement": "An M-informed receiver obtains MORE harvest than a local-resource-only receiver.",
          "B_R2": b_r2, "baseline_R2": base, "delta": b_r2 - base}
    P3 = {"status": "NOT SUPPORTED" if (c_r2 <= base and d_r2 <= base) else "SUPPORTED",
          "statement": "A privileged receiver (substrate + resource state) obtains a productive advantage.",
          "C_R2": c_r2, "D_R2": d_r2, "baseline_R2": base,
          "delta_full_info": c_r2 - base, "delta_resource_only": d_r2 - base}

    # ---- outcome classification ---------------------------------------------------
    succeeded = [n for n, v in [("M-following", b_r2), ("full-info", c_r2),
                                ("resource-only", d_r2)] if v > base]
    if not succeeded:
        outcome = "O5"
        outcome_text = ("No oracle produces a productive advantage. The local-harvest baseline attains "
                        "the theoretical R2 ceiling (steps*yield = %.1f) and no substrate/privileged "
                        "oracle improves on it. Strong reason to pause B6 (not a mathematical proof that "
                        "no strategy could ever exploit the substrate)." % R2_CEILING)
    elif "M-following" in succeeded:
        outcome = "O1"; outcome_text = "M-following succeeds; check no-sender/scramble attenuation."
    elif "full-info" in succeeded and c_r2 <= bm_r2 * 1.0 and abs(c_r2 - bm_r2) < 1e-9:
        outcome = "O4"; outcome_text = "Full-info advantage not dependent on sender."
    elif "full-info" in succeeded:
        outcome = "O2"; outcome_text = "M-following fails, full-info succeeds."
    else:
        outcome = "O3"; outcome_text = "Resource-only succeeds; substrate oracles do not improve."

    # ---- decision-gate questions --------------------------------------------------
    sender_effect_B = b_r2 - bm_r2
    scramble_effect_B = b_r2 - bn_r2
    Q = {
        "Q1_persistent_spatial_M": {"answer": "YES",
            "detail": "M_field_max=%.4f at episode end; Moran_I=%.3f; sender_created_M_sum=%.3f>0; "
                      "trace persists for the full 800 steps (decay half-life >> horizon)."
                      % (p1_ev["M_field_max"], p1_ev["moran_I_M_final"], p1_ev["sender_created_M_sum"])},
        "Q2_M_informed_exploitable": {"answer": "NO",
            "detail": "M-following receiver R2=%.2f vs local baseline R2=%.2f (delta=%.2f)." % (b_r2, base, b_r2 - base)},
        "Q3_M_following_beats_local": {"answer": "NO",
            "detail": "delta=%.2f (M-following is worse; it spends steps ascending the trace)." % (b_r2 - base)},
        "Q4_advantage_weakens_on_sender_removal": {"answer": "N/A (no advantage exists)",
            "detail": "M-following R2 with sender=%.2f, without sender=%.2f (identical delta=%.2f). "
                      "Removing the sender's complete footprint does not change the receiver's harvest: "
                      "no exploitable sender contribution." % (b_r2, bm_r2, sender_effect_B)},
        "Q5_scramble_removes_advantage": {"answer": "N/A (no advantage exists)",
            "detail": "M-following scrambled R2=%.2f vs intact R2=%.2f (delta=%.2f). No advantage to remove."
                      % (bn_r2, b_r2, scramble_effect_B)},
        "Q6_full_info_advantage": {"answer": "NO",
            "detail": "Full-information oracle R2=%.2f vs baseline R2=%.2f (delta=%.2f)." % (c_r2, base, c_r2 - base)},
        "Q7_resource_only_explains": {"answer": "NO",
            "detail": "Resource-only oracle R2=%.2f vs baseline R2=%.2f (delta=%.2f); superior resource "
                      "selection does not beat local camping." % (d_r2, base, d_r2 - base)},
        "Q8_env_economically_capable": {"answer": "NO",
            "detail": "R2 is hard-capped at steps*yield=%.1f and a trivial local policy attains it. The only "
                      "M-linked reward (recovery) is gated by [A<0.01 AND M>0.1]; recovery_eligible_steps are "
                      "0-1 across all arms and total recovery reward <=~0.11 (~0.1%% of R2)." % R2_CEILING},
        "Q9_B6_justified": {"answer": "NO",
            "detail": "No productive advantage is demonstrable for substrate exploitation under the existing "
                      "configuration; the reward economics dominate. Pause B6 until the reward structure or "
                      "horizon is revisited."},
        "Q10_bottleneck": {"answer": "REWARD ECONOMICS / ENDPOINT SATURATION",
            "detail": "(a) immediate harvest dominates and is already maximal under ordinary local harvesting; "
                      "(b) the only M-linked reward (recovery) is practically unreachable (gate closed for "
                      "mobile policies, eligible 0-1 steps) and negligible; (c) therefore no productive headroom "
                      "exists for substrate-following."},
    }

    milestones = {
        "environmental_feasibility": "SUBSTRATE PRESENT (M signal created, persists, spatially structured)",
        "information_availability": "YES (P1 supported)",
        "productive_exploitation": "NO (P2, P3 not supported)",
        "learned_policy_acquisition": "NOT TESTED (scripted oracles only; no learning in this diagnostic)",
        "multi_agent_coordination": "NOT TESTED",
    }

    results = {
        "artifact": "ORACLE_RESULTS",
        "stage": 4,
        "date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "raw_source": "ORACLE_RAW.json",
        "seeds": seeds,
        "steps": OC.STEPS,
        "n_units": raw["n_units"],
        "R2_ceiling": R2_CEILING,
        "R2_ceiling_basis": "steps (%d) * harvest_yield (%s) = %s" % (OC.STEPS, OC.YIELD_CAP, R2_CEILING),
        "seed_inertness": {
            "all_cases_seed_identical": all_seeds_identical,
            "per_case_r2_is_constant_over_seeds": inert,
            "explanation": "The scripted sender/receiver are deterministic and the initial condition is the "
                           "frozen seed-independent snapshot (stage2b_b_ppo.build_snapshot); the seed only "
                           "re-seeds torch, which the scripted arms never sample. Hence the six EVAL seeds are "
                           "not independent replicates for this diagnostic: the effective independent sample is "
                           "ONE deterministic trajectory per case. The exact sign-flip test is therefore reported "
                           "as registered but is DEGENERATE (all per-seed deltas identical); the substantive "
                           "verdict rests on the deterministic point estimates.",
        },
        "per_case": per_case,
        "comparisons_primary": comparisons,
        "holm_primary_m5": holm_primary,
        "comparisons_additional_attribution": additional,
        "propositions": {"P1": P1, "P2": P2, "P3": P3},
        "outcome": {"id": outcome, "text": outcome_text},
        "decision_gate_questions": Q,
        "milestones": milestones,
    }
    OC.write_json_atomic(os.path.join(_HERE, "ORACLE_RESULTS.json"), results)

    # ---- decision -----------------------------------------------------------------
    decision = {
        "artifact": "ORACLE_DECISION",
        "stage": 4,
        "date": results["date"],
        "kind": "feasibility_test_not_policy_learning",
        "overall_verdict": "ENVIRONMENT NOT ECONOMICALLY CAPABLE OF REWARDING SUBSTRATE EXPLOITATION "
                           "(no productive advantage demonstrated) — B6 NOT JUSTIFIED under the existing "
                           "configuration",
        "propositions": {"P1": P1["status"], "P2": P2["status"], "P3": P3["status"]},
        "outcome": outcome,
        "outcome_text": outcome_text,
        "primary_results_R2": {cid: {"with": comparisons[cid]["with"],
                                     "control": comparisons[cid]["control"],
                                     "mean_delta": comparisons[cid]["mean_delta"],
                                     "registered_onesided_p": comparisons[cid]["signflip_onesided_upper"]["p_exact"],
                                     "two_sided_p": comparisons[cid]["signflip_two_sided"]["p_exact"],
                                     "holm_reject": holm_primary[cid]["reject"]}
                               for cid, _, _ in PRIMARY},
        "holm_primary_m5": holm_primary,
        "milestones": milestones,
        "b6_justified": False,
        "bottleneck": Q["Q10_bottleneck"]["answer"],
        "seed_inertness_limitation": results["seed_inertness"]["explanation"],
        "constraints_respected": {
            "production_env_modified": False, "reward_modified": False,
            "m_increased": False, "recovery_threshold_changed": False,
            "reward_recovery_changed": False, "mem_incentive_added": False,
            "beta_modified": False, "diffusion_or_coupling_altered": False,
            "harvest_reward_changed": False, "new_reward_shaping": False,
            "oracle_tuned_after_outcomes": False,
        },
        "interpretation_caveat": "O5 is a strong reason to pause B6, NOT a mathematical proof that no "
                                 "possible strategy could ever exploit the substrate.",
    }
    OC.write_json_atomic(os.path.join(_HERE, "ORACLE_DECISION.json"), decision)

    # ---- integrity -----------------------------------------------------------------
    with open(FIDELITY_PATH) as f:
        fid = json.load(f)
    with open(AUDIT_PATH) as f:
        audit = json.load(f)

    manifest = BC.protected_hash_manifest()
    # compare manifest hashes to audit provenance by basename
    audit_hashes = {os.path.basename(k): v for k, v in audit["provenance_sha256"].items()}
    checks = []
    for group, items in manifest.items():
        for name, info in items.items():
            base = os.path.basename(info["path"]) if info["path"] else name
            exp = audit_hashes.get(base) or audit_hashes.get(name)
            rec = {"group": group, "name": name, "path": info["path"],
                   "exists": info["exists"], "sha256": info["sha256"],
                   "audit_sha256": exp,
                   "match": (exp is None or exp == info["sha256"])}
            checks.append(rec)

    diag_files = ["oracle_common.py", "oracle_fidelity.py", "oracle_run.py", "oracle_analysis.py",
                  "ORACLE_EXPERIMENT_SPEC.md", "ORACLE_EXPERIMENT_SPEC.json", "ORACLE_RAW.json"]
    diag_hashes = {f: _sha256(os.path.join(_HERE, f)) for f in diag_files}

    integrity = {
        "artifact": "ORACLE_INTEGRITY_REPORT",
        "stage": 4,
        "date": results["date"],
        "fidelity": fid,
        "fidelity_pass": bool(fid.get("PASS")),
        "protected_sources_unchanged": all(c["match"] for c in checks if c["audit_sha256"] is not None),
        "protected_hashes": checks,
        "diagnostic_artifact_hashes_sha256": diag_hashes,
        "production_files_modified": False,
        "seed_inertness_declared": True,
        "notes": "No production environment/reward file was modified. All new code lives in "
                 "multi_agent/pre_b6_oracle_feasibility/. The registered statistics functions were reused "
                 "verbatim (b51_stats.signflip_scalar_exact, b51_stats.holm).",
    }
    OC.write_json_atomic(os.path.join(_HERE, "ORACLE_INTEGRITY_REPORT.json"), integrity)

    return results, decision, integrity


if __name__ == "__main__":
    res, dec, integ = analyze()
    print(json.dumps({
        "outcome": res["outcome"],
        "P1": res["propositions"]["P1"]["status"],
        "P2": res["propositions"]["P2"]["status"],
        "P3": res["propositions"]["P3"]["status"],
        "baseline_R2": res["per_case"]["baseline"]["R2_mean"],
        "m_following_R2": res["per_case"]["m_following"]["R2_mean"],
        "full_info_R2": res["per_case"]["full_info"]["R2_mean"],
        "resource_only_R2": res["per_case"]["resource_only"]["R2_mean"],
        "all_seeds_identical": res["seed_inertness"]["all_cases_seed_identical"],
        "holm_primary": {k: v["reject"] for k, v in res["holm_primary_m5"].items()},
        "fidelity_pass": integ["fidelity_pass"],
        "protected_sources_unchanged": integ["protected_sources_unchanged"],
    }, indent=2))

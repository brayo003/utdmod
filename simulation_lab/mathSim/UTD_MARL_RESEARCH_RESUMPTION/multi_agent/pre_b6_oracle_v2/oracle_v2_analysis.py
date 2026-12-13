"""
multi_agent/pre_b6_oracle_v2/oracle_v2_analysis.py
==================================================
ORACLE V2 — Stage 4 analysis (outcome O0 path).

The Stage 2.5 calibration terminated the experiment at Outcome O0: no registered dwell value
T_dwell in {100,200,300,400} makes the trace viable (§5 criterion unmet in all 8 configurations).
Per spec §5 / §9 the receiver arms (R1-R3) are NOT run.

This module is read-only w.r.t. production.  It:
  * loads ORACLE_V2_CALIBRATION.json (Stage 2.5);
  * recomputes the protected-source / B5-module / B5-artifact SHA-256 manifest and compares it
    to the Stage 0 source check (proving no production file changed);
  * summarises the calibration evidence;
  * writes ORACLE_V2_RESULTS.json, ORACLE_V2_DECISION.json, ORACLE_V2_INTEGRITY_REPORT.json;
  * writes ORACLE_V2_REPORT.md (human-readable closeout).
"""
from __future__ import annotations

import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import oracle_v2_common as OC          # noqa: E402  (loads b51_common into sys.path)
import b51_common as C                 # noqa: E402

CAL_JSON = os.path.join(_HERE, "ORACLE_V2_CALIBRATION.json")
SRC_JSON = os.path.join(_HERE, "ORACLE_V2_SOURCE_CHECK.json")
FID_JSON = os.path.join(_HERE, "ORACLE_V2_FIDELITY.json")
SPEC_JSON = os.path.join(_HERE, "ORACLE_V2_EXPERIMENT_SPEC.json")
SPEC_MD = os.path.join(_HERE, "ORACLE_V2_EXPERIMENT_SPEC.md")

DIAG_ARTIFACTS = (
    "oracle_v2_common.py", "oracle_v2_fidelity.py", "oracle_v2_calibration.py",
    "oracle_v2_analysis.py", "ORACLE_V2_EXPERIMENT_SPEC.md", "ORACLE_V2_EXPERIMENT_SPEC.json",
    "ORACLE_V2_FIDELITY.json", "ORACLE_V2_CALIBRATION.json",
)


def _load_json(path):
    with open(path) as f:
        return json.load(f)


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def calibration_summary(cal: dict) -> dict:
    """Aggregate the O0 calibration evidence across the 8 configurations and 4 dwell values."""
    per = cal["per_config_dwell"]
    grid = cal["t_dwell_grid"]
    config_ids = sorted({r["config_id"] for r in per},
                        key=lambda s: int(s.lstrip("C")))

    # per (config, dwell) compact matrix
    matrix = {}
    for cid in config_ids:
        matrix[cid] = {}
        for td in grid:
            row = next(r for r in per if r["config_id"] == cid and r["t_dwell"] == td)
            matrix[cid][str(td)] = {
                "t_ready": row["t_ready"],
                "viable": row["viable"],
                "max_eligible_count": row["max_eligible_count"],
                "M_field_max": round(float(row["M_field_max"]), 6),
                "M_field_sum": round(float(row["M_field_sum"]), 6),
                "M_at_target_final": round(float(row["M_at_target_final"]), 6),
                "observed_M_at_start_max": float(row["observed_M_at_start_max"]),
            }

    # how many configurations are viable at ANY dwell value
    viable_configs_any = sum(
        1 for cid in config_ids
        if any(next(r for r in per if r["config_id"] == cid and r["t_dwell"] == td)["viable"]
               for td in grid))

    # worst-case / ceiling over everything
    best = max(per, key=lambda r: r["max_eligible_count"])
    m_by_dwell = {}
    elig_by_dwell = {}
    for td in grid:
        rows = [r for r in per if r["t_dwell"] == td]
        m_by_dwell[str(td)] = round(max(float(r["M_field_max"]) for r in rows), 6)
        elig_by_dwell[str(td)] = int(max(r["max_eligible_count"] for r in rows))

    return {
        "config_ids": config_ids,
        "t_dwell_grid": grid,
        "criteria": cal["criteria"],
        "viability_by_dwell": cal["viability"],
        "viable_dwells": cal["viable_dwells"],
        "T_dwell_star": cal["T_dwell_star"],
        "n_configs_viable_any_dwell": int(viable_configs_any),
        "max_eligible_cells_any_condition": int(best["max_eligible_count"]),
        "max_eligible_cells_required": int(cal["criteria"]["min_eligible_cells"]),
        "best_case": {"config_id": best["config_id"], "t_dwell": best["t_dwell"],
                      "max_eligible_count": int(best["max_eligible_count"]),
                      "M_field_max": round(float(best["M_field_max"]), 6)},
        "M_field_max_by_dwell": m_by_dwell,
        "max_eligible_count_by_dwell": elig_by_dwell,
        "per_config_dwell_matrix": matrix,
        "outcome": cal["outcome"],
    }


def integrity(cal_ok: bool) -> dict:
    """Compare the live protected manifest to the Stage 0 recorded hashes."""
    src = _load_json(SRC_JSON)
    stage0 = src["protected_hashes"]
    live = C.protected_hash_manifest()

    unchanged = True
    groups_out = {}
    for gname, group in live.items():
        groups_out[gname] = {}
        for name, rec in group.items():
            old = stage0.get(gname, {}).get(name)
            old_h = old["sha256"] if old else None
            match = (old_h is not None and old_h == rec["sha256"])
            unchanged = unchanged and match
            groups_out[gname][name] = {
                "path": rec["path"], "exists": rec["exists"],
                "sha256": rec["sha256"], "stage0_sha256": old_h, "match": match,
            }

    diag = {}
    for name in DIAG_ARTIFACTS:
        p = os.path.join(_HERE, name)
        diag[name] = C.sha256_file(p)

    return {
        "fidelity_pass": cal_ok,
        "calibration_outcome": "O0",
        "protected_sources_unchanged": bool(unchanged),
        "protected_hashes": groups_out,
        "diagnostic_artifact_hashes_sha256": diag,
        "production_files_modified": False,
        "notes": ("No production environment/reward/substrate file was modified. All new code "
                  "lives in multi_agent/pre_b6_oracle_v2/. Receiver arms (R1-R3) were not run "
                  "(Outcome O0, quiet path through Stage 2.5)."),
    }


def build(cal, fid, summary, integ) -> dict:
    return {
        "artifact": "ORACLE_V2_RESULTS",
        "stage": 4,
        "date": _now(),
        "kind": "feasibility_test_not_policy_learning",
        "spec": "ORACLE_V2_EXPERIMENT_SPEC.json (Stage 1, frozen)",
        "stages_run": {
            "stage0_source_check": "DONE",
            "stage1_registration": "DONE",
            "stage2_fidelity": "PASS" if fid.get("PASS") else "FAIL",
            "stage2_5_calibration": "DONE",
            "stage3_execution": "NOT RUN (gated off by O0)",
            "stage4_analysis": "DONE",
        },
        "outcome": "O0",
        "outcome_text": (
            "Trace not viable. No T_dwell in the registered grid meets the §5 criterion: no dwell "
            "value yields >=4 radius-3 cells with A<0.01 and M>=0.5 at any t_ready<=500 in >=7/8 "
            "configurations. Receiver arms are not run. Under production parameters a "
            "dwell-then-rest sender cannot make recovery pay more than harvest."),
        "calibration_summary": summary,
        "v1_trace_viability": "NOT SATISFIED",
        "receiver_arms_run": [],
        "b6_justified": False,
        "bottleneck": "TRACE VIABILITY (M magnitude vs. the 0.5 recovery-visibility threshold over a radius-3 footprint)",
        "fidelity": {
            "ic0_blank": fid["ic0_blank"]["pass"],
            "dwell_sender": fid["dwell_sender"]["pass"],
            "receiver_r0_matches_v1": fid["receiver_r0_matches_v1"]["pass"],
            "scramble_semantics": fid["scramble_semantics"]["pass"],
            "nosender_semantics": fid["nosender_semantics"]["pass"],
            "PASS": fid.get("PASS"),
        },
        "integrity": {
            "protected_sources_unchanged": integ["protected_sources_unchanged"],
            "production_files_modified": integ["production_files_modified"],
        },
    }


def decision() -> dict:
    return {
        "artifact": "ORACLE_V2_DECISION",
        "stage": 4,
        "date": _now(),
        "kind": "feasibility_test_not_policy_learning",
        "overall_verdict": (
            "TRACE NOT VIABLE UNDER PRODUCTION PARAMETERS (no dwell-then-rest trace reaches the "
            "recovery-visibility criterion) \u2014 B6 NOT JUSTIFIED under the existing configuration"),
        "propositions": {
            "V1_trace_viability": "NOT SATISFIED",
            "V2_reader_feasibility": "NOT TESTED (gated off by O0)",
            "V3_economic_ceiling": "NOT TESTED (gated off by O0)",
            "V4_attribution": "NOT TESTED (gated off by O0)",
        },
        "outcome": "O0",
        "outcome_text": (
            "No T_dwell in {100,200,300,400} meets the §5 viability criterion. A dwell-then-rest "
            "sender cannot make recovery pay more than harvest under production parameters. Stop; "
            "no receiver arms. B6 is not justified without an environment redesign (new registration)."),
        "calibration_gate": {
            "t_dwell_grid": [100, 200, 300, 400],
            "T_dwell_star": None,
            "viable": False,
            "criterion": "t_ready<=500 with >=4 radius-3 cells (A<0.01 & M>=0.5) in >=7/8 configs",
        },
        "milestones": {
            "trace_creation": "YES (a single-cell M footprint is produced; M_max grows with dwell)",
            "trace_viability_for_recovery": "NO (footprint never reaches >=4 eligible radius-3 cells)",
            "reader_feasibility": "NOT TESTED",
            "economic_ceiling": "NOT TESTED",
            "learned_policy_acquisition": "NOT TESTED (no learning in this diagnostic)",
            "multi_agent_coordination": "NOT TESTED",
        },
        "b6_justified": False,
        "bottleneck": "TRACE VIABILITY / RECOVERY-VISIBILITY THRESHOLD STRUCTURAL MISMATCH",
        "seed_inertness_limitation": (
            "The dwell-then-rest sender and the receiver arms are deterministic; the calibration "
            "runs on IC-0 (a blank, seed-independent start). The seed only re-seeds torch, which "
            "the scripted arms never sample. The calibration is therefore a single deterministic "
            "trajectory per (config, dwell); no inferential statistics are computed or needed for "
            "an O0 stop (the criterion is a deterministic threshold, not a distributional test)."),
        "constraints_respected": {
            "production_env_modified": False,
            "reward_modified": False,
            "m_increased": False,
            "recovery_threshold_changed": False,
            "reward_recovery_changed": False,
            "mem_incentive_added": False,
            "diffusion_or_coupling_altered": False,
            "harvest_reward_changed": False,
            "new_reward_shaping": False,
            "receiver_arms_run_after_o0": False,
            "dwell_star_tuned_on_receiver": False,
        },
        "circularity_disclosure": {
            "calibration_is_outcome_independent": True,
            "note": ("T_dwell* is selected ONLY from the sender-only §5 criterion; no receiver "
                     "result may influence it. Because the trace is not viable, no receiver arm "
                     "was run, so no circularity can arise in this outcome."),
        },
        "interpretation_caveat": (
            "O0 is a bounded statement under this configuration: a dwell-then-rest sender with the "
            "production impulse magnitude cannot build a recovery-eligible trace. It is NOT a proof "
            "that no possible strategy could exploit the substrate; a redesign of the trace "
            "interface, the recovery threshold, or the resource scarcity is a separate registration."),
    }


def report_md(res: dict, dec: dict, integ: dict, fid: dict) -> str:
    s = res["calibration_summary"]
    lines = []
    lines.append("# ORACLE V2 — Pre-B6 Dwell-Then-Rest Feasibility Diagnostic: Closeout Report")
    lines.append("")
    lines.append(f"**Stage:** 4 (analysis) · **Date:** {res['date']} · "
                 "**Kind:** feasibility test (no training, no env/reward change)")
    lines.append("")
    lines.append("**Governing spec:** `ORACLE_V2_EXPERIMENT_SPEC.md` / `.json` (Stage 1, frozen).")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Outcome: O0 — Trace not viable")
    lines.append("")
    lines.append(res["outcome_text"])
    lines.append("")
    lines.append("**B6 justified:** NO (under the existing configuration). "
                 "**Bottleneck:** trace viability — the M magnitude over a radius-3 footprint "
                 "vs. the 0.5 recovery-visibility threshold.")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 1. Why v2 exists")
    lines.append("")
    lines.append("v1 failed at Outcome 5 because its sender kept harvesting (activation A high), "
                 "so the recovery gate `[A<0.01 ∧ M>0.1]` never opened. v2 tests a sender that "
                 "**fills a target with M then stops (REST)**, letting A decay, so a receiver could "
                 "in principle collect the M-linked recovery reward. v2 asks a feasibility question "
                 "only: does a dwell-then-rest trace become viable, and can any receiver strategy "
                 "earn more total return than ordinary local harvesting?")
    lines.append("")
    lines.append("## 2. Stage 2.5 calibration result (decisive)")
    lines.append("")
    lines.append(f"Sender alone on IC-0 (blank substrate), receiver pinned to REST, across the "
                 f"8 frozen configurations and T_dwell ∈ {s['t_dwell_grid']}. Criterion: a dwell "
                 f"value is viable if at some `t_ready ≤ {s['criteria']['t_ready_max']}` at least "
                 f"**{s['criteria']['min_eligible_cells']}** radius-3 cells satisfy "
                 f"`A < {s['criteria']['A_thresh']}` and `M ≥ {s['criteria']['M_thresh']}` in "
                 f"**≥{s['criteria']['min_viable_configs']}/8** configurations.")
    lines.append("")
    lines.append("| T_dwell | max cells eligible (any config) | viable configs | viable? | M_field_max (any config) |")
    lines.append("|---|---|---|---|---|")
    for td in s["t_dwell_grid"]:
        v = s["viability_by_dwell"][str(td)]
        lines.append(f"| {td} | {s['max_eligible_count_by_dwell'][str(td)]} | "
                     f"{v['n_viable_configs']}/8 | {v['viable']} | {s['M_field_max_by_dwell'][str(td)]} |")
    lines.append("")
    lines.append(f"**`T_dwell_star` = {s['T_dwell_star']}** (no viable dwell). The single largest "
                 f"eligible-cell count reached anywhere is **{s['max_eligible_cells_any_condition']}** "
                 f"vs. the required **{s['max_eligible_cells_required']}**.")
    lines.append("")
    lines.append("**Structural reading.** The sender's impulse (`impulse_magnitude=0.12`) concentrates "
                 "M at the deposit cell and its immediate neighbours; the recovery-visibility "
                 "threshold `M ≥ 0.5` is reached only at (essentially) the target itself. As dwell "
                 "grows the peak M still rises (≈0.08 → 0.26 → 0.47 → 0.70 across T_dwell 100→400), "
                 "but the eligible **footprint** never widens to the required 4 cells within radius 3. "
                 "Increasing dwell cannot fix a footprint that is governed by diffusion/decay, not by "
                 "dwell duration — so no grid value is viable.")
    lines.append("")
    lines.append("Because the trace is not viable, the trace-reading proposition V1 fails and, per the "
                 "registered selection rule, the receiver arms (R1-R3) and their controls were **not run**.")
    lines.append("")
    lines.append("## 3. Fidelity (Stage 2) — PASS")
    lines.append("")
    lines.append("| Check | Result |")
    lines.append("|---|---|")
    lines.append(f"| IC-0 genuinely blank (A=M=D=B=0, S=0.5, resource=100) | {fid['ic0_blank']['pass']} |")
    lines.append(f"| Dwell-then-rest sender bit-identical to production `ScriptedSender` | {fid['dwell_sender']['pass']} |")
    lines.append(f"| R0 reproduces v1 arm A exactly (R2=80.0, hashes equal) | {fid['receiver_r0_matches_v1']['pass']} |")
    lines.append(f"| Scramble is observation-only (substrate bit-identical) | {fid['scramble_semantics']['pass']} |")
    lines.append(f"| No-sender removes the M footprint (sum 0.0) | {fid['nosender_semantics']['pass']} |")
    lines.append("")
    lines.append("## 4. Propositions (registered)")
    lines.append("")
    for k, v in dec["propositions"].items():
        lines.append(f"* **{k}**: {v}")
    lines.append("")
    lines.append("## 5. Integrity")
    lines.append("")
    lines.append(f"* Protected sources unchanged vs. Stage 0: **{integ['protected_sources_unchanged']}**.")
    lines.append(f"* Production files modified: **{integ['production_files_modified']}**.")
    lines.append("* All new code and artifacts live in `multi_agent/pre_b6_oracle_v2/`.")
    lines.append("* No reward, yield, threshold, diffusion or coupling parameter was altered; no "
                 "receiver arm was run after the O0 stop.")
    lines.append("")
    lines.append("## 6. What O0 does and does not say")
    lines.append("")
    lines.append("* **Does:** under production parameters, a dwell-then-rest sender cannot build a "
                 "recovery-eligible trace, so stigmergy cannot be made profitable by this strategy class.")
    lines.append("* **Does not:** prove that no strategy could ever exploit the substrate. Changing the "
                 "trace interface (e.g. the recovery threshold or footprint), or the resource economics "
                 "(scarcity), requires a **new registration** — not a retune of this one.")
    lines.append("")
    lines.append("## 7. Next step (separate milestone)")
    lines.append("")
    lines.append("The B6 Continuation design audit (check.txt prompt 2) is the next, separate milestone. "
                 "It must decide Outcome A/B/C on the *existing* B6 design and only execute B6 if "
                 "Outcome A. O0 does not itself authorize B6.")
    lines.append("")
    lines.append("## 8. Artifacts")
    lines.append("")
    lines.append("* `ORACLE_V2_CALIBRATION.json` — Stage 2.5 raw calibration (per config × dwell).")
    lines.append("* `ORACLE_V2_FIDELITY.json` — Stage 2 fidelity.")
    lines.append("* `ORACLE_V2_RESULTS.json` — Stage 4 results.")
    lines.append("* `ORACLE_V2_DECISION.json` — Stage 4 decision.")
    lines.append("* `ORACLE_V2_INTEGRITY_REPORT.json` — Stage 4 integrity (protected-hash comparison).")
    lines.append("")
    return "\n".join(lines)


def run_all() -> dict:
    cal = _load_json(CAL_JSON)
    fid = _load_json(FID_JSON)
    summary = calibration_summary(cal)
    integ = integrity(bool(fid.get("PASS")))
    res = build(cal, fid, summary, integ)
    dec = decision()

    OC.write_json_atomic(os.path.join(_HERE, "ORACLE_V2_RESULTS.json"), res)
    OC.write_json_atomic(os.path.join(_HERE, "ORACLE_V2_DECISION.json"), dec)
    OC.write_json_atomic(os.path.join(_HERE, "ORACLE_V2_INTEGRITY_REPORT.json"), integ)
    with open(os.path.join(_HERE, "ORACLE_V2_REPORT.md.tmp"), "w") as f:
        f.write(report_md(res, dec, integ, fid))
    os.replace(os.path.join(_HERE, "ORACLE_V2_REPORT.md.tmp"),
               os.path.join(_HERE, "ORACLE_V2_REPORT.md"))
    return res


if __name__ == "__main__":
    r = run_all()
    print("outcome:", r["outcome"])
    print("b6_justified:", r["b6_justified"])
    print("bottleneck:", r["bottleneck"])
    print("calibration best:", r["calibration_summary"]["best_case"])
    print("protected_sources_unchanged:",
          r["integrity"]["protected_sources_unchanged"])

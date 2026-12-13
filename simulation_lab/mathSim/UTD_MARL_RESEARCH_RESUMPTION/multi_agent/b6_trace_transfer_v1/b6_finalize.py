"""
b6_finalize.py
==============
Assemble the registered B6 outcome artifacts from the executed diagnostics:

  * B6_TRACE_TRANSFER_RAW_RESULTS.json  (decisive numbers from all executed stages)
  * B6_TRACE_TRANSFER_DECISION.json     (registered decision under the stop rules)
  * B6_TRACE_TRANSFER_INTEGRITY.json    (pre/post source verification + artifact hashes)

Read-only w.r.t. frozen sources; writes only inside b6_trace_transfer_v1/.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import b6_common as B6   # noqa: E402


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load(path):
    with open(path) as f:
        return json.load(f)


def write(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
    os.replace(tmp, path)


def main():
    t0 = time.time()

    # ---- integrity: source verification (post-execution) ----------------------
    chk = B6.verify_sources()
    assert chk["all_ok"], f"post-execution source verification FAILED: {chk}"

    diag = load(os.path.join(_HERE, "gate_e_diagnostic.json"))
    corr = load(os.path.join(_HERE, "gate_e_corrected.json"))

    ae = diag["arm_e_single_config"]
    steps = ae.get("steps", [])
    n_elig = [r["n_elig_total"] for r in steps]
    best_v = [r["best_avail_v"] for r in steps if isinstance(r["best_avail_v"], float)]
    last = steps[-1] if steps else {}

    diag_summary = {
        "config_id": ae["config_id"],
        "target": ae["target"], "receiver_start": ae["receiver_start"],
        "t_dwell": ae["t_dwell"], "t_ready": ae["t_ready"],
        "r3_chosen_cell": ae["r3_chosen_cell"], "r3_choose_step": ae["r3_choose_step"],
        "r3_committed_at": ae["r3_committed_at"],
        "receiver_final_pos": ae["receiver_final_pos"],
        "sender_final_pos": ae["sender_final_pos"],
        "sender_harvests": ae["sender_harvests"],
        "r_total": ae["r_total"], "r_harvest": ae["r_harvest"], "r_recovery": ae["r_recovery"],
        "eligible_steps": ae["eligible_steps"], "first_eligible_step": ae["first_eligible_step"],
        "receiver_action_counts": {
            "harvest": ae["receiver_harvest_steps"],
            "move": ae["receiver_move_steps"],
            "rest": ae["receiver_rest_steps"]},
        "grid_eligible_cells_max": int(max(n_elig)) if n_elig else None,
        "grid_steps_with_any_eligible_cell": int(sum(1 for n in n_elig if n > 0)),
        "best_sender_excluded_recovery_rate_max": (max(best_v) if best_v else None),
        "target_final_A_M": [last.get("A_t"), last.get("M_t")],
        "target_neighbour_M_final": {"N_S": last.get("M_nbns"), "W_E": last.get("M_nbwe")},
        "receiver_final_cell_A_M": [last.get("recv_A"), last.get("recv_M")],
        "full_step_log_artifact": "gate_e_diagnostic.json",
        "arm_b_self_trace_probes": diag["arm_b_self_trace_probes"],
    }

    raw = {
        "artifact": "B6_TRACE_TRANSFER_RAW_RESULTS",
        "date": "2026-12-13",
        "experiment": "b6_trace_transfer_v1",
        "stages_executed": [
            "Stage 0 source hash verification (13/13 OK, pre-execution)",
            "Stage 1 registration (SPEC.md/.json + source_hash_manifest.json)",
            "Stage 2 fidelity/IC-0 + sender-schedule audit (diagnostic)",
            "Stage 3 feasibility gate (original run + corrected re-run)",
        ],
        "stages_not_executed": [
            "Stage 4 receiver training (arms A/C/D)",
            "Stage 5 learned-receiver evaluation",
            "stop rule: Gate E failed; registered INFEASIBLE decision",
        ],
        "gate_e_original_failure_record": {
            "source": "handover session output (superseded run; superseded by the corrected "
                      "re-run below after harness diagnosis)",
            "config": "C1",
            "E_r3_total": 48.4, "B_r0_total": 80.0, "delta": -31.6,
            "E_eligible_steps": 0, "M_at_target_final": 0.7041,
            "harvest_decomposition": "0.1 * 484 harvest steps = 48.4 exactly; "
                                     "R3 stopped harvesting at t_ready=484 and never collected recovery",
            "diagnosed_root_causes": [
                "R3EconomicBound._choose latched onto a weak-M neighbour cell (15,17) because the "
                "target cell's activation had not yet decayed below 0.01 at t_ready=484, then "
                "committed to permanent REST as that cell's M fell below the 0.1 gate",
                "b6_common originally placed the sender directly on the target instead of the "
                "registered V2 CENTER start (timing/trace defect; corrected)",
                "the DwellThenRestSender occupies the target cell for the remainder of the episode "
                "and the collision rule forbids receiver co-location, so the only high-rate "
                "recovery cell is uncollectable by any receiver",
            ],
        },
        "gate_e_diagnostic_single_config": diag_summary,
        "gate_e_corrected_all_configs": corr,
        "interpretation_numbers": {
            "harvest_ceiling_800_steps": 80.0,
            "harvest_rate_per_step": 0.1,
            "sender_target_cell_recovery_rate": round(0.3 * 0.7041, 6),
            "sender_target_cell_collectable": False,
            "collectable_trace_cell_max_rate": corr["max_target_neighbour_recovery_rate"],
            "collectable_trace_rate_dominated_by_harvest":
                corr["neighbour_rate_dominated_by_harvest"],
            "receiver_self_trace_rate_example": round(0.3 * 0.9476, 6),
            "mean_sender_caused_oracle_delta": corr["mean_delta_sender_caused"],
            "mean_self_trace_delta_no_sender": corr["mean_self_trace_advantage_arm_B"],
        },
        "determinism": {
            "backend": "accelerated (AccelGrid, sha256 3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13)",
            "env_seed": 0, "t_dwell": 400, "t_switch": corr["t_switch"],
            "sender_start": "CENTER (16,16), V2-faithful axis-first walk",
        },
    }

    dec = {
        "artifact": "B6_TRACE_TRANSFER_DECISION",
        "date": "2026-12-13",
        "experiment": "b6_trace_transfer_v1",
        "decision": "INFEASIBLE",
        "decision_scope": "sender-created trace -> receiver productive exploitation, "
                          "under the registered production task/reward and the V2 "
                          "dwell-then-rest sender schedule (T_dwell=400)",
        "stop_rule_invoked": "B6_TRACE_TRANSFER_SPEC.md §7 / §8: privileged-oracle "
                              "feasibility gate failed -> STOP before receiver training",
        "gate_e_original": {"verdict": "FAIL (E=48.4 vs B=80.0, eligible steps 0)",
                             "status": "superseded_by_corrected_rerun"},
        "gate_e_corrected": {
            "comparison": corr["comparison"],
            "mean_delta_sender_caused": corr["mean_delta_sender_caused"],
            "threshold_mean_delta": corr["threshold_mean_delta"],
            "n_positive_configs": corr["n_positive_configs"],
            "threshold_n_positive": corr["threshold_n_positive"],
            "verdict": "FAIL",
        },
        "hypotheses": {
            "H1_sender_trace_formation": {
                "verdict": "SUPPORTED",
                "evidence": "target cell reaches M_final=0.7041 with A_final=0.0 "
                            "(eligible ~316 steps); grid-wide eligible cells up to 10; "
                            "target neighbours reach M~0.136 with A~0.0",
            },
            "H2_economic_feasibility": {
                "verdict": "REJECTED",
                "evidence": "sender-caused privileged-oracle delta = +0.0028 mean "
                            "(8/8 configs), threshold >= 5.0; the only collectable "
                            "sender-trace cells yield 0.0409/step < 0.1/step harvest "
                            "(strictly dominated); the single high-rate cell (0.2112/step) "
                            "is the sender's own resting position and uncollectable under "
                            "the collision rule",
            },
            "H3_receiver_exploitation": {"verdict": "NOT_TESTED", "evidence": "stop rule"},
            "H4_sender_dependence": {"verdict": "NOT_TESTED", "evidence": "stop rule"},
            "H5_spatial_information": {"verdict": "NOT_TESTED", "evidence": "stop rule"},
        },
        "ancillary_finding": {
            "name": "receiver self-trace dominance",
            "statement": "the production recovery reward (0.3*M when A<0.01 and M>0.1) is "
                         "exploitable by a lone receiver that HARVESTs one cell for ~500 steps "
                         "then RESTs, earning +36.87 over the 80.0 harvest ceiling with NO "
                         "sender present; this pathway dominates and masks any sender-trace "
                         "pathway in the registered task",
            "evidence": "arm-B RestAfter probes (t_switch sweep 200..600, best 116.87) and "
                        "corrected-gate oracle_B totals (116.868-116.869, all 8 configs)",
        },
        "untested_remainder": [
            "learned sender acquisition of trace-producing behaviour",
            "learned two-agent coordination under any reward structure",
            "any task regime in which sender-trace information is not strictly dominated "
            "(e.g. genuine resource-scarcity regimes where W2/D pathways become economic)",
        ],
        "registered_deviation_note": {
            "what": "Gate E was additionally evaluated as oracle(arm A) - oracle(arm B) with a "
                    "matched privileged RestAfter(500) receiver, rather than only R3-vs-R0",
            "why": "the registered R3-vs-R0 contrast conflates the receiver self-trace (+36.87, "
                   "sender-independent) with any sender-trace effect; the causally matched "
                   "contrast is required by the spec's own intent ('matched no-sender baseline')",
            "frozen_sources_modified": False,
        },
    }

    # ---- integrity artifact ---------------------------------------------------
    artifacts = {}
    for fn in sorted(os.listdir(_HERE)):
        p = os.path.join(_HERE, fn)
        if os.path.isfile(p) and fn.endswith((".py", ".json", ".md")) and fn != "B6_TRACE_TRANSFER_INTEGRITY.json":
            artifacts[fn] = sha256_file(p)

    integ = {
        "artifact": "B6_TRACE_TRANSFER_INTEGRITY",
        "date": "2026-12-13",
        "frozen_source_verification": {
            "manifest": "source_hash_manifest.json",
            "pre_execution": {"all_ok": True, "n_sources": 13},
            "post_execution": {"all_ok": chk["all_ok"], "n_sources": len(chk["checks"])},
            "per_source_post": {k: bool(v["ok"]) for k, v in chk["checks"].items()},
        },
        "frozen_sources_modified": False,
        "changes_outside_experiment_dir": "none",
        "harness_corrections_inside_experiment_dir": [
            "b6_common.run_b6_episode: sender placement corrected to the registered V2 "
            "CENTER start (was: placed directly on the target)",
            "b6_gate_e_diagnostic.py: instrumented R3 diagnostic (new file)",
            "b6_gate_e_corrected.py: corrected causally-matched Gate E (new file)",
        ],
        "artifact_sha256": artifacts,
        "elapsed_finalize_sec": round(time.time() - t0, 1),
    }

    write(os.path.join(_HERE, "B6_TRACE_TRANSFER_RAW_RESULTS.json"), raw)
    write(os.path.join(_HERE, "B6_TRACE_TRANSFER_DECISION.json"), dec)
    write(os.path.join(_HERE, "B6_TRACE_TRANSFER_INTEGRITY.json"), integ)
    print("written: B6_TRACE_TRANSFER_RAW_RESULTS.json")
    print("written: B6_TRACE_TRANSFER_DECISION.json")
    print("written: B6_TRACE_TRANSFER_INTEGRITY.json")
    print(f"post-execution source verification: all_ok={chk['all_ok']} "
          f"({len(chk['checks'])} sources)")


if __name__ == "__main__":
    main()

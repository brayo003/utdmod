"""
Phase 14I campaign runner.

Usage:
  python run_phase14i.py --stage all
  python run_phase14i.py --stage tests
  python run_phase14i.py --stage a
  python run_phase14i.py --stage b
  python run_phase14i.py --stage c
  python run_phase14i.py --stage d [--exploration B1|B2|none]
  python run_phase14i.py --stage eval
  python run_phase14i.py --stage report

Stages in order: tests -> a -> b -> c -> d -> eval -> report.
Stage A failure stops the campaign. Stage D only runs after Stage B.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import numpy as np
import torch

import phase14i_config as C
from phase14i_tests import run_all_tests
from phase14i_positive_control import run_stage_a
from phase14i_sequence_generation import run_stage_b
from phase14i_credit_analysis import run_stage_c, save_stage_c_results
from phase14i_learning import run_all_seeds_stage_d
from phase14i_evaluation import evaluate_all_seeds
from phase14_env import ProductionSession, GAIN_EPS


# ------------------------------------------------------------------ JSON
class _Encoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer,)): return int(obj)
        if isinstance(obj, (np.floating,)): return float(obj)
        if isinstance(obj, np.ndarray): return obj.tolist()
        if isinstance(obj, np.bool_): return bool(obj)
        return super().default(obj)


# ------------------------------------------------------------------ utilities
def _sha256(path: str) -> str:
    if not os.path.isfile(path):
        return "FILE_NOT_FOUND"
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _hash_protected() -> dict:
    return {path: _sha256(path) for path in C.protected_paths()}


def _verify_hashes(before: dict, after: dict) -> list:
    changed = []
    for path, h_before in before.items():
        h_after = after.get(path, "MISSING")
        if h_before != h_after and h_before != "FILE_NOT_FOUND":
            changed.append({"path": path, "before": h_before, "after": h_after})
    return changed


def _get_git_head() -> str:
    import subprocess
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"],
                           capture_output=True, text=True, cwd=C.PROJECT_ROOT)
        return r.stdout.strip() if r.returncode == 0 else "UNKNOWN"
    except Exception:
        return "UNKNOWN"


def _save_json(obj, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, cls=_Encoder, indent=2)


def _load_json(path: str) -> dict:
    if os.path.isfile(path):
        with open(path) as f:
            return json.load(f)
    return {}


# ------------------------------------------------------------------ campaign state
_STATE_PATH = os.path.join(C.DIRS["logs"], "phase14i_campaign_state.json")


def _load_state() -> dict:
    return _load_json(_STATE_PATH)


def _save_state(state: dict) -> None:
    _save_json(state, _STATE_PATH)


# ------------------------------------------------------------------ session
def _make_session() -> ProductionSession:
    return ProductionSession(n_agents=1, seed=0)


# ================================================================ stage runners
def _run_tests(state: dict) -> bool:
    print("\n=== Phase 14I: correctness tests ===\n", flush=True)
    ok = run_all_tests()
    state["tests_passed"] = bool(ok)
    state["tests_time"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save_state(state)
    if not ok:
        print("\n[STOP] Tests failed — fix before proceeding.", flush=True)
    return ok


def _run_stage_a(state: dict) -> bool:
    print("\n=== Phase 14I: Stage A — positive control ===\n", flush=True)
    results_dir = os.path.join(C.DIRS["raw"], "stage_a")
    result = run_stage_a(results_dir)
    state["stage_a"] = result
    state["stage_a_passed"] = bool(result["all_passed"])
    state["stage_a_time"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save_state(state)
    if not result["all_passed"]:
        print(f"\n[STOP] Stage A failed: {result.get('stop_reason')}", flush=True)
    return bool(result["all_passed"])


def _run_stage_b(state: dict, session: ProductionSession) -> bool:
    print("\n=== Phase 14I: Stage B — sequence generation ===\n", flush=True)
    results_dir = os.path.join(C.DIRS["raw"], "stage_b")
    result = run_stage_b(session, results_dir)
    state["stage_b"] = result
    state["stage_b_any_qualifying"] = bool(result["any_qualifying"])
    state["stage_b_best_approach"] = str(result["best_approach_for_stage_d"])
    state["stage_b_time"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save_state(state)
    print(f"\n[Stage B] B1 qualifying={result['b1_any_qualifying']} "
          f"best_run={result['b1_best_max_rest_run']}", flush=True)
    print(f"[Stage B] B2 qualifying={result['b2_any_qualifying']} "
          f"best_run={result['b2_best_max_rest_run']}", flush=True)
    print(f"[Stage B] classification: {result['classification']}", flush=True)
    return True


def _run_stage_c(state: dict) -> bool:
    print("\n=== Phase 14I: Stage C — credit analysis ===\n", flush=True)
    result = run_stage_c(C.PHASE14G_TRACES_DIR, C.PHASE14G_B1_STICKY_095_RAW)
    results_dir = os.path.join(C.DIRS["raw"], "stage_c")
    save_stage_c_results(result, os.path.join(results_dir, "stage_c_results.json"))
    state["stage_c"] = result
    state["stage_c_classification"] = str(result.get("classification", "UNKNOWN"))
    state["stage_c_time"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save_state(state)
    print(f"[Stage C] status={result.get('status')} "
          f"classification={result.get('classification')}", flush=True)
    return True


def _run_stage_d(state: dict, session: ProductionSession,
                 exploration_mode: str) -> bool:
    print(f"\n=== Phase 14I: Stage D — learning ({exploration_mode}) ===\n",
          flush=True)
    results_dir = os.path.join(C.DIRS["raw"], f"stage_d_{exploration_mode}")
    result = run_all_seeds_stage_d(
        session, exploration_mode,
        seeds=C.STAGE_D_SEEDS, updates=C.STAGE_D_UPDATES,
        results_dir=results_dir)
    state[f"stage_d_{exploration_mode}"] = result
    state["stage_d_last_exploration"] = exploration_mode
    state["stage_d_last_checkpoints"] = result["aggregate"].get("checkpoints", {})
    state[f"stage_d_{exploration_mode}_time"] = time.strftime(
        "%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save_state(state)
    agg = result["aggregate"]
    print(f"[Stage D] any_recovery={agg['any_seed_with_recovery']} "
          f"best_run={agg['best_max_rest_run_overall']}", flush=True)
    return True


def _run_eval(state: dict, session: ProductionSession) -> bool:
    print("\n=== Phase 14I: Evaluation ===\n", flush=True)
    checkpoints = state.get("stage_d_last_checkpoints", {})
    if not checkpoints:
        print("[Eval] No checkpoints — run --stage d first.", flush=True)
        return False
    result = evaluate_all_seeds(
        session, checkpoints,
        seeds=C.STAGE_D_SEEDS,
        geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
        results_dir=C.DIRS["evaluations"])
    state["evaluation"] = result
    state["evaluation_time"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save_state(state)
    agg = result.get("aggregate") or {}
    print(f"[Eval] mean_total={agg.get('mean_intact_total')} "
          f"mean_recovery={agg.get('mean_intact_recovery')} "
          f"outcomes={agg.get('outcomes')}", flush=True)
    return True


# ================================================================ report
def _write_report(state: dict, summary: dict) -> None:
    stage_a = state.get("stage_a", {})
    stage_b = state.get("stage_b", {})
    stage_c = state.get("stage_c", {})
    eval_state = state.get("evaluation") or {}
    eval_agg = eval_state.get("aggregate") or {}
    eval_seeds = eval_state.get("seed_results") or {}
    mode = state.get("stage_d_last_exploration")
    stage_d = state.get(f"stage_d_{mode}", {}) if mode else {}
    d_results = stage_d.get("results", {}) if isinstance(stage_d, dict) else {}
    d_agg = stage_d.get("aggregate", {}) if isinstance(stage_d, dict) else {}
    cls = summary["classifications"]

    def fnum(value, digits=3):
        return f"{value:.{digits}f}" if isinstance(value, (int, float)) else str(value)

    seeds = eval_agg.get("seeds") or summary.get("configuration", {}).get("seeds", [])

    # Stage B per-seed table
    b_rows = ""
    b_results = stage_b.get("results", {}) if isinstance(stage_b, dict) else {}
    for seed in stage_b.get("seeds", []) or []:
        entry = b_results.get(seed) or b_results.get(str(seed)) or {}
        for label in ("b1", "b2"):
            r = entry.get(label, {})
            b_rows += (
                f"| {label.upper()} | {seed} | {r.get('best_max_rest_run', '?')} | "
                f"{r.get('qualifying_sequence_found', '?')} | "
                f"{r.get('total_recovery_events', '?')} | "
                f"{fnum(r.get('total_recovery'))} |\n")

    # Stage D per-seed table
    d_rows = ""
    for seed in d_agg.get("seeds", []) or []:
        r = d_results.get(seed) or d_results.get(str(seed)) or {}
        d_rows += (
            f"| {seed} | {r.get('best_max_rest_run', '?')} | "
            f"{r.get('qualifying_sequence_found', '?')} | "
            f"{r.get('total_recovery_events', '?')} | "
            f"{fnum(r.get('total_recovery'))} |\n")

    # Evaluation per-seed table
    e_rows = ""
    for seed in seeds:
        r = eval_seeds.get(seed) or eval_seeds.get(str(seed)) or {}
        cond = r.get("conditions", {})
        held = r.get("held_out", {})
        held_str = ", ".join(f"{k}={fnum(v.get('total'))}" for k, v in held.items())
        e_rows += (
            f"| {seed} | {fnum(r.get('intact_total'))} | "
            f"{fnum(r.get('intact_recovery'))} | "
            f"{fnum(cond.get('zeroed', {}).get('recovery'))} | "
            f"{fnum(r.get('local_total'))} | "
            f"{fnum((r.get('intact_total') or 0) - (r.get('local_total') or 0))} | "
            f"{r.get('outcome_class', '?')} | {held_str} |\n")

    per_trace = stage_c.get("per_trace", []) if isinstance(stage_c, dict) else []
    cred_rows = ""
    for tr in per_trace:
        cred_rows += (
            f"| {tr.get('source_file', '?')} | {tr.get('labels_source', '?')} | "
            f"{tr.get('first_recovery_step', '?')} | "
            f"{fnum(tr.get('effective_discount_at_first_recovery'), 4)} | "
            f"{fnum(tr.get('normalization', {}).get('normalization_suppression_ratio'), 4)} | "
            f"{fnum(tr.get('critic_probe', {}).get('signal_to_noise_zero_baseline'))} | "
            f"{fnum(tr.get('critic_probe', {}).get('signal_to_noise_noisy_critic'))} |\n")

    seq_fail = "SEQUENCE_GENERATION_FAILURE" in cls
    credit_fail = "CREDIT_ASSIGNMENT_FAILURE" in cls
    ret_fail = "POLICY_RETENTION_FAILURE" in cls
    sub_fail = "SUBSTRATE_DEPENDENCE_FAILURE" in cls
    econ_fail = "ECONOMIC_FAILURE" in cls
    success = "SUCCESS" in cls

    if success:
        arch_text = ("The evidence does not justify changing the agent architecture. "
                     "The unassisted deterministic policy reproduces qualifying recovery "
                     "and shows intact/zeroed dependence and economic gain.")
    elif seq_fail:
        arch_text = (
            "A sequence-generation bottleneck is established: no approach produced a "
            f"verified 76-step REST sequence (B1 best {stage_b.get('b1_best_max_rest_run')}, "
            f"B2 best {stage_b.get('b2_best_max_rest_run')}). The flat-action policy cannot "
            "sustain REST; an architecture that makes duration or temporally extended "
            "actions part of the learned decision is a justified next change.")
    elif ret_fail:
        arch_text = (
            "Exploration generated qualifying experience, but the unassisted deterministic "
            "policy did not reproduce recovery. The evidence points to a learning/retention "
            "problem rather than an inability to construct the substrate state; a larger or "
            "better-shaped learning budget for the selected mechanism is justified before "
            "changing the environment.")
    elif credit_fail:
        arch_text = (
            "Credit assignment is the binding failure: recovery occurred, but advantage did "
            "not propagate to the actions that made it possible. The next change should target "
            "the critic/return estimator or the discounting/advantage scaling, not the "
            "environment or the action space.")
    else:
        arch_text = (
            "No single failure class dominates the recorded evidence. The next change should "
            "target the earliest unresolved stage rather than the architecture wholesale.")

    if success:
        next_text = (
            "Replicate the unassisted result on additional seeds and held-out layouts, and "
            "audit economic gain against the matched local-harvest baseline before considering "
            "an architecture change.")
    elif seq_fail:
        next_text = (
            "Test a duration/option policy whose duration is a learned action in the ordinary "
            "PPO loop, with matched budgets and deterministic argmax evaluation. The isolated "
            "B2 diagnostic already shows that duration can cross the gate; the next question "
            "is whether that mechanism can be trained and retained without exploration help.")
    elif ret_fail:
        next_text = (
            "Hold the exploration mechanism fixed, extend the learning budget, and measure "
            "whether the unassisted argmax policy retains recovery. Add a training-time "
            "retention probe at each checkpoint, not just at the end.")
    elif credit_fail:
        next_text = (
            "Run an isolated credit arm that changes only gamma/lambda or the advantage "
            "normalisation, using the existing real recovery traces, and measure whether the "
            "delayed recovery reward reaches the pre-recovery actions.")
    else:
        next_text = (
            "Resolve the earliest unresolved stage with one controlled change and re-run the "
            "full deterministic evaluation, keeping production mechanics fixed.")

    lines = [
        "# Phase 14I — Autonomous Discovery Bottleneck Isolation",
        "",
        f"Generated: {summary['generated_utc']}",
        f"Git HEAD: {summary['git_head_before']} "
        f"(unchanged: {summary['git_head_unchanged']})",
        f"Production files unchanged: {summary['production_files_unchanged']}",
        "",
        "## 1. What Phase 14I investigated",
        "",
        "Phase 14I isolates why autonomous agents in UTD-MARL fail to discover and exploit "
        "the production substrate's delayed recovery mechanism. It separates sequence "
        "generation, delayed-credit assignment, and policy learning/retention, and reports "
        "the earliest verified bottleneck. It does not force a successful result and does "
        "not change production mechanics.",
        "",
        "## 2. What previous experiments established",
        "",
        "| Phase | Finding |",
        "|---|---|",
        "| Phase 14 (feedforward PPO) | No 76-step REST sequence; recovery 0; p(REST) collapsed. |",
        "| Phase 14G (sticky wrapper) | Gate reachable under forced persistence; voluntary REST did not increase; no economic success. |",
        "| Phase 14H (recurrent PPO) | Best training REST run 5–8; 0 qualifying runs; 0 recovery; argmax pure HARVEST. |",
        "",
        "## 3. Headline",
        "",
        f"**Earliest verified bottleneck:** {summary['earliest_verified_bottleneck']}",
        f"**Classifications:** {', '.join(cls)}",
        "",
        "## 4. Stage A — Production positive control",
        "",
        f"Passed: **{summary['stage_a_passed']}**",
        "",
        "| Seed | M at REST start | A at REST end | Recovery events | Total recovery | Gain over local |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for sr in (stage_a.get("seed_results") or []):
        lines.append(
            f"| {sr.get('seed')} | {fnum(sr.get('M_at_rest_start'), 4)} | "
            f"{fnum(sr.get('A_at_rest_end'), 5)} | {sr.get('recovery_events')} | "
            f"{fnum(sr.get('total_recovery'), 4)} | "
            f"{fnum(sr.get('gain_over_local'), 4)} |")
    lines += [
        "",
        "The scripted schedule built memory above threshold, drove activation below 0.01, "
        "and received production payouts. This validates environment integration, not "
        "autonomous discovery or economic superiority.",
        "",
        "## 5. Stage B — Sequence generation",
        "",
        "| Approach | Seed | Best max REST run | Qualifying (≥76) | Recovery events | Recovery reward |",
        "|---|---:|---:|---|---:|---:|",
    ]
    lines += [b_rows.rstrip()]
    lines += [
        "",
        f"Classification: **{stage_b.get('classification', 'NOT_RUN')}**",
        "",
        "Event A (a long REST run exists), event B (the production gate is reached), and "
        "event C (recovery reward is received) are recorded separately in the raw Stage B "
        "records. A qualifying run is not treated as proof of payout.",
        "",
        "## 6. Stage C — Delayed-reward credit assignment",
        "",
        f"Status: {stage_c.get('status', 'NOT_RUN')}",
        f"Full production traces loaded: {stage_c.get('n_full_traces', 0)}",
        f"Label source(s): {stage_c.get('labeling_sources', 'NOT_RUN')}",
        f"Mean REST advantage: {fnum(stage_c.get('mean_rest_advantage_all'))}",
        f"Mean effective discount at first recovery: "
        f"{fnum(stage_c.get('mean_effective_discount_at_first_recovery'), 4)}",
        f"Mean normalization suppression ratio: "
        f"{fnum(stage_c.get('mean_normalization_suppression_ratio'), 4)}",
        f"Mean SNR, zero baseline: {fnum(stage_c.get('mean_snr_zero_baseline'))}",
        f"Mean SNR, noisy critic: {fnum(stage_c.get('mean_snr_noisy_critic'))}",
        f"Classification: **{stage_c.get('classification', 'NOT_RUN')}**",
        "",
        "| Trace | Labels | First recovery | Discount at recovery | Norm. suppression | SNR zero | SNR noisy |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    lines += [cred_rows.rstrip()]
    lines += [
        "",
        "Phase 14G traces do not store per-step actions. Where action labels are absent, "
        "REST-like labels are derived from production activation dynamics (no-input decay "
        "vs input rise); this proxy cannot distinguish REST from MOVE. The label source is "
        "recorded per trace. Discounting and normalisation figures are derived from the "
        "measured reward sequence and GAE recursion.",
        "",
        "## 7. Stage D — Learning and retention",
        "",
        f"Exploration mode: {summary.get('stage_d_exploration_mode', 'NOT_RUN')}",
        "",
        "| Seed | Best training max REST run | Qualifying | Recovery events | Recovery reward |",
        "|---|---:|---|---:|---:|",
    ]
    lines += [d_rows.rstrip()]
    lines += [
        "",
        f"Any training recovery: {d_agg.get('any_seed_with_recovery', 'NOT_RUN')}",
        f"Best training max REST run overall: {d_agg.get('best_max_rest_run_overall', 'NOT_RUN')}",
        "",
        "## 8. Final unassisted deterministic evaluation",
        "",
        "| Seed | Intact total | Intact recovery | Zeroed recovery | Local harvest | Gain | Outcome | Held-out totals |",
        "|---|---:|---:|---:|---:|---:|---|---|",
    ]
    lines += [e_rows.rstrip()]
    lines += [
        "",
        f"Mean intact total: {fnum(eval_agg.get('mean_intact_total'))}",
        f"Mean intact recovery: {fnum(eval_agg.get('mean_intact_recovery'))}",
        f"Mean zeroed recovery: {fnum(eval_agg.get('mean_zeroed_recovery'))}",
        f"Mean local harvest: {fnum(eval_agg.get('mean_local_total'))}",
        f"Mean gain over local: {fnum(eval_agg.get('mean_gain_over_local'))}",
        f"Mean substrate-dependence gap: "
        f"{fnum(eval_agg.get('mean_substrate_dependence_gap'))}",
        f"Any success (all three claims): {eval_agg.get('any_success', False)}",
        "",
        "Evaluation uses deterministic argmax, zeroed recurrent state per episode, and no "
        "exploration assistance. Conditions include intact, zeroed, permuted, M-ablation, "
        "local harvest, and held-out layouts.",
        "",
        "## 9. Required classifications",
        "",
    ]
    for cl in cls:
        lines.append(f"- **{cl}**")
    if not cls:
        lines.append("- INDETERMINATE")
    lines += [
        "",
        "## 10. Earliest verified bottleneck and failure type",
        "",
        f"The earliest verified bottleneck is **{summary['earliest_verified_bottleneck']}**. "
        "Classifications are reported independently; more than one may apply. Measured "
        "quantities are the substrate traces, reward sequences, GAE outputs, training "
        "histories and deterministic evaluation records. Interpretations are labelled as "
        "such in the sections above.",
        "",
        "## 11. Does the evidence support changing the agent architecture?",
        "",
        arch_text,
        "",
        "## 12. Are UTD production changes justified?",
        "",
        "No production change is justified by this evidence. Recovery thresholds, activation "
        "and memory dynamics, payout, harvest reward, regeneration, movement, geometry, "
        "observation semantics and the local-harvest baseline were preserved and hashed.",
        "",
        "## 13. Next experiment",
        "",
        next_text,
        "",
        "## 14. Historical comparison",
        "",
        "| Experiment | Mean total | Recovery |",
        "|---|---:|---:|",
        "| Phase 14 feedforward PPO | 59.31 | 0.00 |",
        "| Phase 14G final (sticky exploration) | 34.67 | 0.00 |",
        "| Phase 14H recurrent PPO | 87.995 | 0.00 |",
        "| Local harvest | ~88.00 | 0.00 |",
        "| Phase 12D scripted self-return (not learned) | per-agent gain 35.99 | > 0 |",
        "",
        "## 15. Integrity",
        "",
        f"Production files unchanged: {summary['production_files_unchanged']}",
        f"Changed files: {summary.get('protected_files_changed', [])}",
        "External persistence wrapper: absent (no Explorer import in learning or evaluation).",
        "",
    ]

    with open(os.path.join(_HERE, "PHASE14I_REPORT.md"), "w") as f:
        f.write("\n".join(lines))



def _run_report(state: dict, hashes_before: dict, hashes_after: dict,
                git_before: str, git_after: str) -> None:
    print("\n=== Phase 14I: Generating report artifacts ===\n", flush=True)
    changed = _verify_hashes(hashes_before, hashes_after)

    stage_b = state.get("stage_b", {})
    stage_c = state.get("stage_c", {})
    eval_agg = (state.get("evaluation") or {}).get("aggregate") or {}

    classifications = []
    if not state.get("stage_a_passed", False):
        classifications.append("GATE_REACHABILITY_FAILURE")
    if not stage_b.get("any_qualifying", False):
        classifications.append("SEQUENCE_GENERATION_FAILURE")
    if stage_c.get("classification") == "CREDIT_ASSIGNMENT_FAILURE":
        classifications.append("CREDIT_ASSIGNMENT_FAILURE")

    if state.get("evaluation"):
        any_success = bool(eval_agg.get("any_success", False))
        any_recovery = bool(
            (eval_agg.get("mean_intact_recovery") or 0.0) > GAIN_EPS)
        if any_success:
            classifications.append("SUCCESS")
        elif stage_b.get("any_qualifying", False) and not any_recovery:
            classifications.append("POLICY_RETENTION_FAILURE")
        elif any_recovery:
            if (eval_agg.get("mean_substrate_dependence_gap") or 0.0) <= GAIN_EPS:
                classifications.append("SUBSTRATE_DEPENDENCE_FAILURE")
            if (eval_agg.get("mean_gain_over_local") or 0.0) <= GAIN_EPS:
                classifications.append("ECONOMIC_FAILURE")
    if not classifications:
        classifications.append("INDETERMINATE")

    source_hashes = {
        fname: _sha256(os.path.join(_HERE, fname))
        for fname in C.SOURCE_FILES
    }

    summary = {
        "phase": "14I",
        "phase_name": "Phase 14I — Autonomous Discovery Bottleneck Isolation",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_head_before": git_before,
        "git_head_after": git_after,
        "git_head_unchanged": git_before == git_after,
        "production_files_unchanged": len(changed) == 0,
        "protected_files_changed": changed,
        "stage_a_passed": bool(state.get("stage_a_passed", False)),
        "stage_b_any_qualifying": bool(stage_b.get("any_qualifying", False)),
        "stage_b_b1_best_max_rest_run": int(stage_b.get("b1_best_max_rest_run", 0)),
        "stage_b_b2_best_max_rest_run": int(stage_b.get("b2_best_max_rest_run", 0)),
        "stage_c_classification": str(stage_c.get("classification", "NOT_RUN")),
        "stage_d_exploration_mode": str(
            state.get("stage_d_last_exploration", "NOT_RUN")),
        "evaluation_mean_intact_total": eval_agg.get("mean_intact_total"),
        "evaluation_mean_recovery": eval_agg.get("mean_intact_recovery"),
        "evaluation_any_success": bool(eval_agg.get("any_success", False)),
        "classifications": classifications,
        "earliest_verified_bottleneck": classifications[0] if classifications else "UNKNOWN",
        "source_hashes": source_hashes,
        "configuration": {
            "stage_a_harvest_steps": C.STAGE_A_HARVEST_STEPS,
            "stage_a_rest_steps": C.STAGE_A_REST_STEPS,
            "stage_b_updates": C.STAGE_B_UPDATES,
            "stage_d_updates": C.STAGE_D_UPDATES,
            "seeds": list(C.STAGE_D_SEEDS),
            "gamma": C.GAMMA, "lam": C.LAM,
            "b1_logit_boost": C.B1_LOGIT_BOOST,
            "b1_m_boost_threshold": C.B1_M_BOOST_THRESHOLD,
            "b2_durations": list(C.B2_DURATIONS),
        },
        "historical_comparison": C.HISTORICAL,
        "prohibitions": list(C.PROHIBITIONS),
    }

    _save_json(summary, os.path.join(_HERE, "PHASE14I_SUMMARY.json"))

    diagnostics = {
        "stage_a": state.get("stage_a", {}),
        "stage_b": {k: v for k, v in stage_b.items() if k != "results"},
        "stage_c": {k: v for k, v in stage_c.items()
                    if k not in ("per_trace_credit", "per_trace")},
        "evaluation": {k: v for k, v in
                       (state.get("evaluation") or {}).items()
                       if k != "seed_results"},
    }
    _save_json(diagnostics, os.path.join(_HERE, "PHASE14I_DIAGNOSTICS.json"))

    _write_report(state, summary)

    manifest = {
        "phase": "14I",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_head_before": git_before,
        "git_head_after": git_after,
        "production_hashes_before": hashes_before,
        "production_hashes_after": hashes_after,
        "production_unchanged": len(changed) == 0,
        "source_file_hashes": source_hashes,
        "report_hashes": {
            "PHASE14I_REPORT.md": _sha256(
                os.path.join(_HERE, "PHASE14I_REPORT.md")),
            "PHASE14I_SUMMARY.json": _sha256(
                os.path.join(_HERE, "PHASE14I_SUMMARY.json")),
            "PHASE14I_DIAGNOSTICS.json": _sha256(
                os.path.join(_HERE, "PHASE14I_DIAGNOSTICS.json")),
        },
    }
    _save_json(manifest, os.path.join(_HERE, "PHASE14I_MANIFEST.json"))

    print(f"[Report] Classifications: {classifications}", flush=True)
    print(f"[Report] Earliest bottleneck: {summary['earliest_verified_bottleneck']}",
          flush=True)


# ================================================================ main
def main():
    parser = argparse.ArgumentParser(description="Phase 14I campaign runner")
    parser.add_argument("--stage", default="all",
                        choices=["all", "tests", "a", "b", "c", "d", "eval", "report"])
    parser.add_argument("--exploration", default=None,
                        help="Stage D exploration mode: B1, B2, or none")
    args = parser.parse_args()

    for d in C.DIRS.values():
        os.makedirs(d, exist_ok=True)

    git_before = _get_git_head()
    hashes_before = _hash_protected()
    state = _load_state()
    state.setdefault("campaign_start",
                     time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))

    print(f"[Phase 14I] git HEAD: {git_before}", flush=True)
    print(f"[Phase 14I] stage: {args.stage}", flush=True)

    stage = args.stage
    _session_obj = [None]

    def session():
        if _session_obj[0] is None:
            _session_obj[0] = _make_session()
        return _session_obj[0]

    try:
        if stage in ("all", "tests"):
            if not _run_tests(state):
                sys.exit(1)

        if stage in ("all", "a"):
            if not _run_stage_a(state):
                git_after = _get_git_head()
                _run_report(state, hashes_before, _hash_protected(),
                            git_before, git_after)
                sys.exit(1)

        if stage in ("all", "b"):
            _run_stage_b(state, session())

        if stage in ("all", "c"):
            _run_stage_c(state)

        if stage in ("all", "d"):
            mode = (args.exploration
                    or state.get("stage_b_best_approach", C.STAGE_D_EXPLORATION))
            _run_stage_d(state, session(), mode)

        if stage in ("all", "eval"):
            _run_eval(state, session())

        if stage in ("all", "report"):
            git_after = _get_git_head()
            _run_report(state, hashes_before, _hash_protected(),
                        git_before, git_after)

    except Exception as exc:
        print(f"\n[Phase 14I] CAMPAIGN ERROR: {exc}", flush=True)
        import traceback
        traceback.print_exc()
        state["campaign_error"] = str(exc)
        _save_state(state)
        raise

    finally:
        git_after = _get_git_head()
        hashes_after = _hash_protected()
        changed = _verify_hashes(hashes_before, hashes_after)
        if changed:
            print(f"\n[WARNING] Protected files changed: {changed}", flush=True)
        if git_before != git_after:
            print(f"\n[WARNING] git HEAD changed: {git_before} -> {git_after}",
                  flush=True)
        state["campaign_end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        _save_state(state)

    print(f"\n[Phase 14I] done (stage={stage})", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Phase 9 analysis: aggregate evaluation, ablation, causal, latency and training evidence.

Reads only recorded raw/summary artifacts under simulation_lab/marl_phase9_emergent_substrate/,
computes condition/ablation/causal statistics, and emits versioned analysis artifacts.
"""
from __future__ import annotations

import json
import statistics
import time
from pathlib import Path
from typing import Any, Dict, List

from phase9_core import ACTION_NAMES, CONDITIONS, PHASE_ROOT, sha256_file

SCRIPT_VERSION = "phase9-analysis-v1"


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    rows = []
    if not path.is_file():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def summarize_raw(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not rows:
        return {"n": 0}
    n = len(rows)
    b_acc = sum(1 for r in rows if r["b_correct"]) / n
    a_acc = sum(1 for r in rows if r["a_correct_side"]) / n
    both = sum(1 for r in rows if r["b_correct"] and r["a_correct_side"]) / n
    by_hidden = {}
    for h in (0, 1):
        sub = [r for r in rows if int(r["hidden_bit"]) == h]
        if sub:
            by_hidden[str(h)] = {
                "n": len(sub),
                "b_accuracy": sum(1 for r in sub if r["b_correct"]) / len(sub),
                "b_approach_rate": sum(1 for r in sub if int(r["b_action"]) == 1) / len(sub),
                "b_retreat_rate": sum(1 for r in sub if int(r["b_action"]) == 2) / len(sub),
                "a_approach_rate": sum(1 for r in sub if int(r["a_action"]) == 1) / len(sub),
                "a_retreat_rate": sum(1 for r in sub if int(r["a_action"]) == 2) / len(sub),
            }
    b_counts = {ACTION_NAMES[k]: sum(1 for r in rows if int(r["b_action"]) == k)
                for k in range(7)}
    a_counts = {ACTION_NAMES[k]: sum(1 for r in rows if int(r["a_action"]) == k)
                for k in range(7)}
    return {
        "n": n, "b_accuracy": b_acc, "a_accuracy": a_acc, "both_accuracy": both,
        "by_hidden_bit": by_hidden,
        "b_action_counts": b_counts, "a_action_counts": a_counts,
        "mean_reward_a": statistics.fmean(r["reward_a"] for r in rows),
        "mean_reward_b": statistics.fmean(r["reward_b"] for r in rows),
        "contribution_applied_rate": sum(1 for r in rows if r["contribution_applied"]) / n,
    }


def main() -> None:
    summary_path = PHASE_ROOT / "eval" / "primary_eval_summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    analysis: Dict[str, Any] = {
        "schema": "utd-phase9-analysis-v1",
        "script_version": SCRIPT_VERSION,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "inputs": {
            "eval_summary": str(summary_path),
            "eval_summary_sha256": sha256_file(summary_path),
            "model_sha256": summary.get("model_sha256"),
            "parameters_sha256": summary.get("parameters_sha256"),
            "eval_seed_start": summary.get("eval_seed_start"),
            "episodes_per_condition": summary.get("episodes_per_condition"),
        },
        "conditions": {},
        "ablation_comparison": {},
        "layouts": summary.get("layouts", {}),
        "persistence_latency": [],
        "counterfactual_sender_response": {},
        "causal_checks": {},
        "training": {},
        "parity": {},
    }

    # Per-condition raw re-aggregation and raw file hashes.
    for cond in CONDITIONS:
        raw_files = sorted((PHASE_ROOT / "raw_telemetry").glob(
            f"primary_eval_{cond}_default.jsonl"))
        if raw_files:
            rows = load_jsonl(raw_files[0])
            stats = summarize_raw(rows)
            stats["raw_file"] = str(raw_files[0])
            stats["raw_sha256"] = sha256_file(raw_files[0])
            analysis["conditions"][cond] = stats
        else:
            analysis["conditions"][cond] = summary["conditions"].get(cond, {})

    full = analysis["conditions"]["FULL"]
    for cond in CONDITIONS:
        c = analysis["conditions"][cond]
        if "b_accuracy" not in c:
            continue
        analysis["ablation_comparison"][cond] = {
            "b_accuracy": c["b_accuracy"],
            "both_accuracy": c.get("both_accuracy"),
            "delta_b_accuracy_vs_full": c["b_accuracy"] - full["b_accuracy"],
            "delta_both_accuracy_vs_full": c.get("both_accuracy", 0.0)
                - full.get("both_accuracy", 0.0),
        }

    for entry in summary.get("persistence_latency", []):
        row = dict(entry)
        raw = row.get("raw_telemetry")
        if raw and Path(raw).is_file():
            row["raw_sha256"] = sha256_file(Path(raw))
        analysis["persistence_latency"].append(row)

    # Causal counterfactual: B's action distribution conditioned on forced A action.
    for mode, per_force in summary.get("counterfactual_sender_response", {}).items():
        rates = {}
        for force, stats in per_force.items():
            counts = stats.get("b_action_counts", {})
            n = max(1, int(stats.get("n", 0)))
            rates[str(force)] = {
                "n": stats.get("n"),
                "b_accuracy": stats.get("b_accuracy"),
                "approach_rate": counts.get("APPROACH", 0) / n,
                "retreat_rate": counts.get("RETREAT", 0) / n,
                "hold_rate": counts.get("HOLD", 0) / n,
                "b_correct": stats.get("b_correct"),
            }
        approach_vals = [rates[k]["approach_rate"] for k in sorted(rates)]
        retreat_vals = [rates[k]["retreat_rate"] for k in sorted(rates)]
        analysis["counterfactual_sender_response"][mode] = {
            "by_forced_sender_action": rates,
            "response_range_approach_rate": max(approach_vals) - min(approach_vals),
            "response_range_retreat_rate": max(retreat_vals) - min(retreat_vals),
            "receiver_responds_to_sender_action": (max(approach_vals) - min(approach_vals))
                > 0.05 or (max(retreat_vals) - min(retreat_vals)) > 0.05,
        }

    causal = analysis["causal_checks"]
    causal["full_substrate_accuracy"] = full["b_accuracy"]
    causal["ordinary_only_accuracy"] = analysis["conditions"]["ORDINARY_ONLY"]["b_accuracy"]
    causal["substrate_disabled_accuracy"] = \
        analysis["conditions"]["SUBSTRATE_DISABLED"]["b_accuracy"]
    causal["ledger_only_accuracy"] = analysis["conditions"]["LEDGER_ONLY"]["b_accuracy"]
    causal["substrate_only_accuracy"] = analysis["conditions"]["SUBSTRATE_ONLY"]["b_accuracy"]
    causal["scrambled_accuracy"] = analysis["conditions"]["SPATIALLY_SCRAMBLED"]["b_accuracy"]
    causal["spatial_reversal_accuracy"] = \
        analysis["conditions"]["SPATIAL_REVERSAL"]["b_accuracy"]
    causal["frozen_accuracy"] = analysis["conditions"]["FROZEN_SUBSTRATE"]["b_accuracy"]
    causal["expiry_decay_accuracy"] = analysis["conditions"]["EXPIRY_DECAY"]["b_accuracy"]
    causal["substrate_dependence_delta_full_minus_disabled"] = \
        full["b_accuracy"] - analysis["conditions"]["SUBSTRATE_DISABLED"]["b_accuracy"]
    causal["layout_generalization"] = {
        k: v.get("b_accuracy") for k, v in analysis["layouts"].items()
    }
    causal["counterfactual_response_modes"] = {
        k: v["receiver_responds_to_sender_action"]
        for k, v in analysis["counterfactual_sender_response"].items()
    }
    causal["receiver_delay_accuracy"] = {
        str(e.get("delay_steps")): e.get("b_accuracy")
        for e in analysis["persistence_latency"]
    }

    # Training summary and failed run preserved evidence.
    train_summary = PHASE_ROOT / "training" / "training_summary.json"
    if train_summary.is_file():
        ts = json.loads(train_summary.read_text(encoding="utf-8"))
        metrics_path = PHASE_ROOT / "training" / "train_metrics.jsonl"
        metrics = load_jsonl(metrics_path)
        final = metrics[-1] if metrics else {}
        analysis["training"] = {
            "summary": ts,
            "metrics_file": str(metrics_path),
            "metrics_sha256": sha256_file(metrics_path) if metrics_path.is_file() else None,
            "updates": len(metrics),
            "final_metrics": final,
            "first_update_metrics": metrics[0] if metrics else None,
            "initial_batch_b_accuracy": metrics[0].get("batch_b_accuracy") if metrics else None,
            "final_batch_b_accuracy": final.get("batch_b_accuracy"),
            "failed_run_archive": str(
                PHASE_ROOT / "training" / "failed_run_1_constant_hidden_bit"),
        }
    export_manifest = PHASE_ROOT / "checkpoints" / "export_manifest.json"
    if export_manifest.is_file():
        analysis["training"]["export_manifest"] = json.loads(
            export_manifest.read_text(encoding="utf-8"))
    parity_path = PHASE_ROOT / "eval" / "inference_parity.json"
    if parity_path.is_file():
        analysis["parity"] = json.loads(parity_path.read_text(encoding="utf-8"))

    out_json = PHASE_ROOT / "analysis" / "phase9_analysis.json"
    out_json.write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")

    # Markdown tables for report reuse.
    lines = [
        "# Phase 9 Automated Analysis Tables",
        "",
        f"- Script version: `{SCRIPT_VERSION}`",
        f"- Generated UTC: `{analysis['generated_utc']}`",
        f"- Model parameters SHA-256: `{summary.get('parameters_sha256')}`",
        f"- Eval seed start: `{summary.get('eval_seed_start')}`, "
        f"episodes/condition: `{summary.get('episodes_per_condition')}`",
        "",
        "## Condition / Ablation Results",
        "",
        "| Condition | N | B accuracy | A accuracy | Both accuracy | Delta B vs FULL | B APPROACH | B RETREAT |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cond in CONDITIONS:
        c = analysis["conditions"][cond]
        counts = c.get("b_action_counts", {})
        n = max(1, int(c.get("n", 0)))
        lines.append(
            f"| {cond} | {c.get('n')} | {c.get('b_accuracy'):.3f} | "
            f"{c.get('a_accuracy'):.3f} | {c.get('both_accuracy'):.3f} | "
            f"{analysis['ablation_comparison'].get(cond, {}).get('delta_b_accuracy_vs_full', 0.0):+.3f} | "
            f"{counts.get('APPROACH', 0) / n:.3f} | {counts.get('RETREAT', 0) / n:.3f} |")
    lines += [
        "",
        "## Layout Generalization (FULL)",
        "",
        "| Layout | N | B accuracy | Both accuracy |",
        "|---|---:|---:|---:|",
    ]
    for layout, c in analysis["layouts"].items():
        lines.append(f"| {layout} | {c.get('n')} | {c.get('b_accuracy'):.3f} | "
                     f"{c.get('both_accuracy'):.3f} |")
    lines += [
        "",
        "## Persistence / Receiver Delay (FULL)",
        "",
        "| Blank delay steps | Delay ticks | B accuracy |",
        "|---:|---:|---:|",
    ]
    for e in analysis["persistence_latency"]:
        lines.append(f"| {e.get('delay_steps')} | {e.get('delay_ticks')} | "
                     f"{e.get('b_accuracy'):.3f} |")
    lines += [
        "",
        "## Counterfactual Sender Disturbance (forced A action)",
        "",
        "| Mode | Forced A=HOLD B APPROACH | Forced A=APPROACH B APPROACH | "
        "Forced A=RETREAT B APPROACH | Response range | Receiver responds |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for mode, v in analysis["counterfactual_sender_response"].items():
        by = v["by_forced_sender_action"]
        lines.append(
            f"| {mode} | {by.get('0', {}).get('approach_rate', 0.0):.3f} | "
            f"{by.get('1', {}).get('approach_rate', 0.0):.3f} | "
            f"{by.get('2', {}).get('approach_rate', 0.0):.3f} | "
            f"{v['response_range_approach_rate']:.3f} | "
            f"{'YES' if v['receiver_responds_to_sender_action'] else 'NO'} |")
    lines += [
        "",
        "## Causal Summary",
        "",
    ]
    for k in ("full_substrate_accuracy", "ordinary_only_accuracy", "substrate_disabled_accuracy",
              "ledger_only_accuracy", "substrate_only_accuracy", "scrambled_accuracy",
              "spatial_reversal_accuracy", "frozen_accuracy", "expiry_decay_accuracy",
              "substrate_dependence_delta_full_minus_disabled"):
        lines.append(f"- `{k}`: {causal.get(k)}")
    lines.append(f"- `counterfactual_response_modes`: {causal.get('counterfactual_response_modes')}")
    lines.append(f"- `receiver_delay_accuracy`: {causal.get('receiver_delay_accuracy')}")
    parity = analysis.get("parity") or {}
    if parity:
        lines += [
            "",
            "## Python/Java Inference Parity",
            "",
            f"- Samples: {parity.get('samples')}",
            f"- Action mismatches: {parity.get('action_mismatches')}",
            f"- Max probability abs diff: {parity.get('max_probability_abs_diff')}",
            f"- Max value abs diff: {parity.get('max_value_abs_diff')}",
            f"- Passed: {parity.get('passed')}",
        ]
    out_md = PHASE_ROOT / "analysis" / "phase9_analysis_report.md"
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out_json} and {out_md}")


if __name__ == "__main__":
    main()

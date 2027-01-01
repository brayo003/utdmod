#!/usr/bin/env python3
"""Build the Phase 9 experiment manifest with provenance and raw-evidence pointers."""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path
from typing import Any, Dict

ROOT = Path("/home/lenovo/Git/new_world")
PHASE = ROOT / "simulation_lab/marl_phase9_emergent_substrate"
REPORTS = PHASE / "reports"
VERSION = "phase9-manifest-v1"


def sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def git_state() -> Dict[str, Any]:
    def run(args):
        return subprocess.run(args, cwd=str(ROOT), capture_output=True, text=True,
                              check=False).stdout
    return {
        "head": run(["git", "rev-parse", "HEAD"]).strip(),
        "branch": run(["git", "branch", "--show-current"]).strip(),
        "status_short": run(["git", "status", "--short"]),
        "note": "Phase 9 changes are uncommitted on this branch by requirement.",
    }


def main() -> None:
    gs = git_state()
    jar = ROOT / "build/libs/utdmod-1.4.0-road-ecology.jar"
    model_primary = PHASE / "checkpoints/phase9_primary.model.json"
    model_failed = PHASE / "checkpoints/failed_run_1_constant_hidden_bit/phase9_primary.model.json"
    export_manifest = read_json(PHASE / "checkpoints/export_manifest.json")
    eval_summary = read_json(PHASE / "eval/primary_eval_summary.json")
    failed_eval = read_json(PHASE / "eval/failed_run_1_constant_hidden_bit_eval_summary.json")
    train_summary = read_json(PHASE / "training/training_summary.json")
    failed_train_summary = read_json(
        PHASE / "training/failed_run_1_constant_hidden_bit/training_summary.json")
    train_config = read_json(PHASE / "configs/phase9_training_config.json")
    live = read_json(PHASE / "analysis/phase9_live_analysis.json")
    live_script_hash = sha256(PHASE / "scripts/analyze_phase9_live.py")
    eval_script_hash = sha256(PHASE / "scripts/analyze_phase9.py")

    common = {
        "git": gs,
        "built_jar": str(jar),
        "built_jar_sha256": sha256(jar),
        "analysis_script_versions": {
            "headless": "phase9-analysis-v1",
            "live": "phase9-live-analysis-v1",
            "manifest": VERSION,
        },
    }

    experiments = []
    experiments.append({
        **common,
        "experiment_id": "phase9-initial-audit",
        "kind": "pre_change_audit",
        "started_utc": "2027-01-01T11:44:23Z",
        "config": {"path": str(REPORTS / "PHASE9_INITIAL_AUDIT.md")},
        "seed": None,
        "model_checkpoint": None,
        "environment_layout": "repository audit before any Phase 9 source modifications",
        "substrate_mode": "existing Phase 2/8 substrate baseline",
        "coordination_mode": "existing Phase 8 deterministic coordination default OFF",
        "agent_identities": [],
        "raw_evidence_locations": [
            str(REPORTS / "PHASE9_INITIAL_AUDIT.md"),
            str(REPORTS / "audit_timestamp_utc.txt"),
            str(REPORTS / "git_head_initial.txt"),
            str(REPORTS / "git_status_initial.txt"),
            str(REPORTS / "jar_hash_initial.txt"),
        ],
        "notes": "Completed before Phase 9 source changes; pre-Phase-9 JAR SHA-256 "
                 "7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19.",
    })
    experiments.append({
        **common,
        "experiment_id": "phase9-train-failed-1-constant-hidden-bit",
        "kind": "training_failed_run_preserved",
        "status": "FAILED_DIAGNOSTIC",
        "config": {
            "path": str(PHASE / "training/failed_run_1_constant_hidden_bit/"
                              "effective_training_config.json"),
            "sha256": sha256(PHASE / "training/failed_run_1_constant_hidden_bit/"
                                     "effective_training_config.json"),
        },
        "seed": {"training_seed": 9001, "train_seed_start": 9100000,
                 "eval_seed_start": 9400000},
        "model_checkpoint": {
            "path": str(model_failed),
            "sha256": sha256(model_failed),
        },
        "environment_layout": "headless two-agent shared Java-authoritative substrate "
                              "environment (default layout)",
        "substrate_mode": "FULL training condition",
        "coordination_mode": "Phase 9 deterministic override disabled",
        "agent_identities": ["A sender (shared policy)", "B receiver (shared policy)"],
        "raw_evidence_locations": [
            str(PHASE / "training/failed_run_1_constant_hidden_bit/train_metrics.jsonl"),
            str(PHASE / "training/failed_run_1_constant_hidden_bit/train_episodes.jsonl"),
            str(PHASE / "eval/failed_run_1_constant_hidden_bit_eval_summary.json"),
        ],
        "notes": "Preserved failed run: hidden bit was constant across episodes so all "
                 "ablations (including ORDINARY_ONLY/SUBSTRATE_DISABLED) appeared perfect; "
                 "detected before retraining and preserved as negative evidence.",
        "observed_failed_eval": {
            "FULL_b_accuracy": failed_eval.get("conditions", {}).get("FULL", {}).get("b_accuracy"),
            "ORDINARY_ONLY_b_accuracy": failed_eval.get("conditions", {}).get(
                "ORDINARY_ONLY", {}).get("b_accuracy"),
            "summary": failed_train_summary,
        },
    })
    experiments.append({
        **common,
        "experiment_id": "phase9-train-primary",
        "kind": "training",
        "status": "COMPLETED",
        "started_utc": export_manifest.get("metadata", {}).get("training_start_utc"),
        "ended_utc": "2027-01-01T12:01:19Z",
        "config": {
            "path": str(PHASE / "configs/phase9_training_config.json"),
            "sha256": sha256(PHASE / "configs/phase9_training_config.json"),
            "effective_path": str(PHASE / "training/effective_training_config.json"),
            "effective_sha256": sha256(PHASE / "training/effective_training_config.json"),
            "effective": train_config,
        },
        "seed": {"training_seed": 9001, "train_seed_start": 9100000,
                 "layout_cycle": ["default", "translated", "rotated"]},
        "model_checkpoint": {
            "path": str(model_primary),
            "sha256": sha256(model_primary),
            "parameters_sha256": export_manifest.get("parameters_sha256"),
            "model_id": "phase9_shared_mlp_tanh_softmax",
            "model_version": "phase9-v1",
            "observation_schema_id": "utd-minecraft-skeleton-phase9-full-obs-v1",
            "hidden_size": 32,
            "checkpoints": sorted(str(p) for p in (PHASE / "checkpoints").glob("phase9_shared_*.json")),
        },
        "environment_layout": "headless two-agent shared Java-authoritative substrate; "
                              "train layouts default/translated/rotated cycle",
        "substrate_mode": "FULL (ordinary + published substrate + published ledger channels)",
        "coordination_mode": "Phase 9 deterministic override disabled",
        "agent_identities": ["A target-signal sender", "B receiver (shared PPO MLP policy)"],
        "raw_evidence_locations": [
            str(PHASE / "training/train_metrics.jsonl"),
            str(PHASE / "training/train_episodes.jsonl"),
            str(PHASE / "training/training_summary.json"),
        ],
        "notes": "120 PPO updates, 64 episodes/update, 7680 episodes; final batch B/A/both "
                 "accuracy 1.0 after fixing seed-derived hidden bit.",
        "summary": train_summary,
    })
    experiments.append({
        **common,
        "experiment_id": "phase9-export-and-parity",
        "kind": "export_and_inference_parity",
        "config": {"model_path": str(model_primary)},
        "seed": {"eval_seed_start": 9400000, "parity_rng_seed": 9400001, "samples": 200},
        "model_checkpoint": {
            "path": str(model_primary), "sha256": sha256(model_primary),
            "parameters_sha256": export_manifest.get("parameters_sha256"),
            "export_manifest": str(PHASE / "checkpoints/export_manifest.json"),
            "export_manifest_sha256": sha256(PHASE / "checkpoints/export_manifest.json"),
        },
        "environment_layout": "Python numpy inference parity vs Java bridge on bundled model",
        "substrate_mode": "not applicable (inference only)",
        "coordination_mode": "not applicable",
        "agent_identities": ["offline observation vectors"],
        "raw_evidence_locations": [
            str(PHASE / "eval/inference_parity.json"),
            str(PHASE / "scripts/check_phase9_parity.py"),
        ],
        "notes": "0 action mismatches; max probability abs diff 6.49e-15; max value abs diff "
                 "1.64e-14; all rows within 1e-12 tolerance.",
        "summary": read_json(PHASE / "eval/inference_parity.json"),
    })

    # Eval condition experiments (all use primary model and eval seeds 9400000+).
    for cond, rec in eval_summary.get("conditions", {}).items():
        experiments.append({
            **common,
            "experiment_id": f"phase9-eval-condition-{cond}",
            "kind": "headless_evaluation_condition",
            "config": {
                "condition": cond, "layout": "default", "delay_steps": 0,
                "episodes_per_condition": eval_summary.get("episodes_per_condition"),
                "eval_script_sha256": sha256(PHASE / "scripts/evaluate_phase9.py"),
            },
            "seed": {"eval_seed_start": eval_summary.get("eval_seed_start"),
                     "episodes": rec.get("n")},
            "model_checkpoint": {
                "path": str(model_primary), "sha256": sha256(model_primary),
                "parameters_sha256": eval_summary.get("parameters_sha256"),
            },
            "environment_layout": "headless two-agent shared environment default layout",
            "substrate_mode": cond,
            "coordination_mode": "Phase 9 deterministic override disabled",
            "agent_identities": ["A sender", "B receiver (shared model)"],
            "raw_evidence_locations": [
                rec.get("raw_telemetry"),
                str(PHASE / "eval/primary_eval_summary.json"),
            ],
            "raw_sha256": rec.get("raw_sha256"),
            "observed": {
                "n": rec.get("n"), "b_accuracy": rec.get("b_accuracy"),
                "a_accuracy": rec.get("a_accuracy"),
                "both_accuracy": rec.get("both_accuracy"),
                "b_action_counts": rec.get("b_action_counts"),
            },
        })
    for layout, rec in eval_summary.get("layouts", {}).items():
        experiments.append({
            **common,
            "experiment_id": f"phase9-eval-layout-{layout}",
            "kind": "headless_evaluation_layout_generalization",
            "config": {"condition": "FULL", "layout": layout,
                       "episodes_per_condition": eval_summary.get("episodes_per_condition")},
            "seed": {"eval_seed_start": eval_summary.get("eval_seed_start"),
                     "episodes": rec.get("n")},
            "model_checkpoint": {
                "path": str(model_primary), "sha256": sha256(model_primary),
                "parameters_sha256": eval_summary.get("parameters_sha256"),
            },
            "environment_layout": f"headless shared environment layout={layout}",
            "substrate_mode": "FULL",
            "coordination_mode": "Phase 9 deterministic override disabled",
            "agent_identities": ["A sender", "B receiver (shared model)"],
            "raw_evidence_locations": [rec.get("raw_telemetry"),
                                       str(PHASE / "eval/primary_eval_summary.json")],
            "raw_sha256": rec.get("raw_sha256"),
            "observed": {"n": rec.get("n"), "b_accuracy": rec.get("b_accuracy"),
                         "both_accuracy": rec.get("both_accuracy")},
        })
    for rec in eval_summary.get("persistence_latency", []):
        delay = rec.get("delay_steps")
        experiments.append({
            **common,
            "experiment_id": f"phase9-eval-persistence-delay{delay}",
            "kind": "headless_evaluation_persistence_latency",
            "config": {"condition": "FULL", "layout": "default", "delay_steps": delay,
                       "delay_ticks": rec.get("delay_ticks")},
            "seed": {"eval_seed_start": eval_summary.get("eval_seed_start"),
                     "episodes": rec.get("n")},
            "model_checkpoint": {
                "path": str(model_primary), "sha256": sha256(model_primary),
                "parameters_sha256": eval_summary.get("parameters_sha256"),
            },
            "environment_layout": "headless shared environment delay sweep",
            "substrate_mode": "FULL with blank observation delay",
            "coordination_mode": "Phase 9 deterministic override disabled",
            "agent_identities": ["A sender", "B receiver (shared model)"],
            "raw_evidence_locations": [rec.get("raw_telemetry"),
                                       str(PHASE / "eval/primary_eval_summary.json")],
            "raw_sha256": rec.get("raw_sha256"),
            "observed": {"n": rec.get("n"), "b_accuracy": rec.get("b_accuracy")},
        })
    cf = eval_summary.get("counterfactual_sender_response", {})
    if cf:
        experiments.append({
            **common,
            "experiment_id": "phase9-eval-counterfactual-sender-disturbance",
            "kind": "headless_causal_counterfactual_suite",
            "config": {"force_a_actions": ["HOLD", "APPROACH", "RETREAT"],
                       "modes": list(cf.keys())},
            "seed": {"eval_seed_start": eval_summary.get("eval_seed_start"),
                     "episodes_per_forced_action_per_mode": 100},
            "model_checkpoint": {
                "path": str(model_primary), "sha256": sha256(model_primary),
                "parameters_sha256": eval_summary.get("parameters_sha256"),
            },
            "environment_layout": "headless shared environment; sender A action forced",
            "substrate_mode": "FULL, LEDGER_ONLY, SUBSTRATE_ONLY, SUBSTRATE_DISABLED, "
                              "ORDINARY_ONLY",
            "coordination_mode": "Phase 9 deterministic override disabled",
            "agent_identities": ["A sender (forced action)", "B receiver (learned response)"],
            "raw_evidence_locations": [
                str(PHASE / "eval/primary_eval_summary.json"),
                str(PHASE / "analysis/phase9_live_analysis.json"),
                str(PHASE / "analysis/phase9_analysis.json"),
            ],
            "observed": cf,
            "note": "Raw per-episode counterfactual telemetry is summarized in the retained "
                    "eval summary; engine invocation is deterministic from script.",
        })

    # Live sessions: include all preserved runs, primary marked analysis_role.
    live_sessions = []
    for meta_path in sorted((PHASE / "live/sessions").glob("*_metadata.json")):
        if meta_path.name.endswith("_config_metadata.json"):
            continue
        meta = read_json(meta_path)
        session = meta.get("session") or meta_path.name.replace("_metadata.json", "")
        marker_path = PHASE / "live/sessions" / f"{session}_setup_marker.json"
        marker = read_json(marker_path)
        role = "primary_9f" if session in (
            "FULL_substrate_enabled_final2", "SUBSTRATE_DISABLED_final2") else (
            "superseded_diagnostic")
        live_sessions.append({
            **common,
            "experiment_id": meta.get("experiment_id") or f"phase9-live-{session}",
            "kind": "live_minecraft_9f_session",
            "analysis_role": role,
            "session": session,
            "config": {
                "path": meta.get("overlay", {}).get("saved_overlay"),
                "sha256": meta.get("overlay", {}).get("overlay_sha256"),
                "properties": meta.get("overlay", {}).get("properties"),
            },
            "seed": {"world_seed": meta.get("world_seed"),
                     "model_training_seed": 9001},
            "model_checkpoint": {
                "path": str(model_primary), "sha256": sha256(model_primary),
                "parameters_sha256": export_manifest.get("parameters_sha256"),
            },
            "environment_layout": {
                "world": meta.get("world"),
                "arena": "flat stone platform at y=63 with air above; Dev at (24.5,64,24.5); "
                         "4 skeletons at +/-4 x/z around center",
                "task_zone": {"center": [24.0, 64.0, 24.0], "radius": 8.0},
                "setup_marker": marker,
            },
            "substrate_mode": "enabled" if meta.get("substrate_enabled") else "disabled",
            "coordination_mode": meta.get("coordination_mode"),
            "agent_identities": marker.get("entity_uuids_parsed", []),
            "noai": meta.get("noai"),
            "started_utc": meta.get("started_utc"),
            "ended_utc": meta.get("ended_utc"),
            "raw_evidence_locations": [
                *(v.get("copied") for v in meta.get("artifacts", {}).values()),
                meta.get("rcon_commands"),
                *(meta.get("screenshots") or []),
                str(marker_path) if marker_path.is_file() else None,
            ],
            "artifact_hashes": {k: v.get("sha256") for k, v in
                                meta.get("artifacts", {}).items()},
            "notes": meta.get("notes"),
        })
    experiments.extend(live_sessions)

    # Probe raw evidence records.
    for key, probe in live.get("probes", {}).items():
        experiments.append({
            **common,
            "experiment_id": f"phase9-live-{probe.get('session')}",
            "kind": "live_minecraft_mobility_probe",
            "analysis_role": "diagnostic_control",
            "config": {"path": str(PHASE / "live/sessions" /
                                   f"{probe.get('session')}_overlay.properties")},
            "seed": {"world_seed": "20270109 (initial Phase 9 disposable world)",
                     "model_training_seed": 9001},
            "model_checkpoint": {
                "path": str(model_primary), "sha256": sha256(model_primary),
                "parameters_sha256": export_manifest.get("parameters_sha256"),
            },
            "environment_layout": "Phase 9 initial disposable flat world; 4 tagged skeletons "
                                  "in chunk (1,1)",
            "substrate_mode": "enabled",
            "coordination_mode": "disabled_phase9_override_disabled",
            "agent_identities": "tagged probe skeletons (diagnostic; pre-marker)",
            "raw_evidence_locations": [
                probe.get("raw_phase9", {}).get("path"),
                probe.get("raw_phase8", {}).get("path"),
                str(PHASE / "logs/probes" /
                    f"phase9_{probe.get('session')}_server.log"),
                str(PHASE / "screenshots" / f"{probe.get('session')}_probe.png"),
            ],
            "notes": probe.get("known_limitation"),
            "observed": {"events": probe.get("raw_phase9", {}).get("events"),
                         "command_accepted_true": probe.get("command_accepted_true"),
                         "command_accepted_false": probe.get("command_accepted_false"),
                         "physical_state_counts": probe.get("physical_state_counts")},
        })

    manifest = {
        "schema": "utd-phase9-experiment-manifest-v1",
        "script_version": VERSION,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git": gs,
        "artifact": {
            "path": str(jar), "sha256": sha256(jar),
            "bundled_model_sha256": sha256(
                ROOT / "src/main/resources/com/utdmod/marl/phase9/phase9_primary.model.json"),
            "parameters_sha256": export_manifest.get("parameters_sha256"),
        },
        "analysis": {
            "headless_analysis_path": str(PHASE / "analysis/phase9_analysis.json"),
            "headless_analysis_sha256": sha256(PHASE / "analysis/phase9_analysis.json"),
            "headless_script_sha256": eval_script_hash,
            "live_analysis_path": str(PHASE / "analysis/phase9_live_analysis.json"),
            "live_analysis_sha256": sha256(PHASE / "analysis/phase9_live_analysis.json"),
            "live_script_sha256": live_script_hash,
        },
        "primary_live_sessions": [
            "FULL_substrate_enabled_final2", "SUBSTRATE_DISABLED_final2"],
        "experiments": experiments,
    }
    out = REPORTS / "phase9_experiment_manifest.json"
    out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out} with {len(experiments)} experiment records")


if __name__ == "__main__":
    main()

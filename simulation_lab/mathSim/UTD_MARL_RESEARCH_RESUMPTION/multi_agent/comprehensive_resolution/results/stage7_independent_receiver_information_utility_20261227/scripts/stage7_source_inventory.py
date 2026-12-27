"""Generate Stage 7 source inventory referencing Stage 6 evidence."""
from __future__ import annotations

import json
from pathlib import Path

from stage6_common import EXPERIMENT_DIR, RES_ROOT, sha256_file

REPO_ROOT = RES_ROOT.parents[2]

def _read_lines(path: Path) -> List[str]:
    with open(path, "r", encoding="utf-8") as f:
        return f.read().splitlines()

def ref(entry_id: str, rel_path: str, root: Path, start: int, end: int,
        symbol: str, description: str, category: str) -> Dict[str, Any]:
    p = root / rel_path
    lines = _read_lines(p)
    if end > len(lines):
        end = len(lines)
    excerpt = "\n".join(lines[start - 1:end])
    if len(excerpt) > 900:
        excerpt = excerpt[:900] + "\n...[truncated]"
    return {
        "id": entry_id,
        "category": category,
        "file": str(p.relative_to(REPO_ROOT)),
        "line_start": int(start),
        "line_end": int(end),
        "symbol": symbol,
        "description": description,
        "excerpt": excerpt,
        "file_sha256": sha256_file(p),
    }

def main() -> None:
    entries: List[Dict[str, Any]] = []

    # Stage 6 evidence references
    baseline = json.load(open(EXPERIMENT_DIR / "baseline_repo_state.json"))

    entries.append(ref(
        "S6_PRODUCTION_RESULTS", "results/stage6_substrate_information_content_20261227/production_results.json",
        RES_ROOT, 1, 50, "production aggregates", "Production verdict and seed-level contrasts for P vs N/S at offset 0",
        "stage6_evidence"))

    entries.append(ref(
        "S6_PERSISTENCE_RESULTS", "results/stage6_substrate_information_content_20261227/persistence_results.json",
        RES_ROOT, 1, 50, "persistence aggregates", "Mean memory retention across follow-up offsets 0,25,50,100,200,400",
        "stage6_evidence"))

    entries.append(ref(
        "S6_DECODER_RESULTS", "results/stage6_substrate_information_content_20261227/decoder_results.json",
        RES_ROOT, 1, 100, "decoder metrics", "Balanced accuracy, AUC, log loss, Brier, ECE for T1 logistic A/B/C decoders; verdicts",
        "stage6_evidence"))

    entries.append(ref(
        "S6_RUN_LOG", "results/stage6_substrate_information_content_20261227/raw_results/run_log.json",
        RES_ROOT, 1, 30, "run log", "144/144 completed episodes, 0 failed, elapsed 370s",
        "stage6_evidence"))

    entries.append(ref(
        "S6_VERIFICATION_REPORT", "results/stage6_substrate_information_content_20261227/raw_results/verification_report.json",
        RES_ROOT, 1, 50, "verification report", "76/76 integrity checks passed, 13/13 tests passed",
        "stage6_evidence"))

    entries.append(ref(
        "S6_TEST_RESULTS", "results/stage6_substrate_information_content_20261227/raw_results/test_results.json",
        RES_ROOT, 1, 30, "test results", "13 tests all passed",
        "stage6_evidence"))

    entries.append(ref(
        "S6_INTEGRITY_MANIFEST", "results/stage6_substrate_information_content_20261227/integrity_manifest.json",
        RES_ROOT, 1, 30, "integrity manifest", "SHA-256 hashes of 317 files, self-verifies",
        "stage6_evidence"))

    entries.append(ref(
        "S6_FINAL_REPORT", "results/stage6_substrate_information_content_20261227/FINAL_REPORT.md",
        RES_ROOT, 1, 100, "final report", "Nine scientific questions, verdicts, limitations, user-visible conclusions",
        "stage6_evidence"))

    entries.append(ref(
        "S6_RAW_EPISODES", "results/stage6_substrate_information_content_20261227/raw_results/episodes/",
        RES_ROOT, 1, 5, "raw episodes dir", "144 npz + 144 json files; seed×condition per file",
        "stage6_evidence"))

    entries.append(ref(
        "S6_DATASET_T1", "results/stage6_substrate_information_content_20261227/raw_results/dataset_T1.npz",
        RES_ROOT, 1, 20, "T1 dataset", "X_ordinary, X_substrate, y_train/test, seeds/train/test split",
        "stage6_evidence"))

    # Core substrate observation pathway
    entries.append(ref(
        "OBS_WRAPPER_CONST", "multi_agent/comprehensive_resolution/preflight/scalar_observation_wrapper.py",
        RES_ROOT, 22, 39, "UTD observation constants", "Registered 32-D production observation order: 5 blocks x [A,M,D,B,S,resource] + position; block order self,N,S,W,E; frozen SCRAMBLED permutation (2,0,4,1,3)",
        "observation_definitions"))

    entries.append(ref(
        "OBS_WRAPPER_PARSE", "multi_agent/comprehensive_resolution/preflight/scalar_observation_wrapper.py",
        RES_ROOT, 143, 168, "parse_utd_observation", "Parses 32-D obs into blocks[5,6] and position[2]; local M channel helper",
        "observation_definitions"))

    entries.append(ref(
        "SUBSTRATE_FEATURES", "results/stage6_substrate_information_content_20261227/scripts/stage6_analysis_lib.py",
        RES_ROOT, 1, 50, "substrate_features_from_obs", "Flattens A,M,D,B,S over 5 local cells for selected observation times: 5 fields x 5 cells x 5 times = 125 values",
        "feature_construction"))

    entries.append(ref(
        "ORDINARY_FEATURES", "results/stage6_substrate_information_content_20261227/scripts/stage6_analysis_lib.py",
        RES_ROOT, 95, 115, "ordinary_features_from_obs", "Flattens local resource_norm over 5 cells + normalised probe position: 35 values",
        "feature_construction"))

    entries.append(ref(
        "DECODER_TIME_OFFSETS", "results/stage6_substrate_information_content_20261227/scripts/stage6_common.py",
        RES_ROOT, 1, 30, "decoder temporal offsets", "[0,50,100,200,400] — 5 observation snapshots after interaction for decoder training/evaluation",
        "feature_construction"))

    entries.append(ref(
        "FOLLOW_OFFSETS", "results/stage6_substrate_information_content_20261227/scripts/stage6_common.py",
        RES_ROOT, 1, 30, "follow-up snapshot offsets", "[0,25,50,100,200,400] — 6 snapshots (initial + 5 follow-up) after interaction phase",
        "feature_construction"))

    entries.append(ref(
        "PROBE_FIXED", "results/stage6_substrate_information_content_20261227/scripts/stage6_run_episodes.py",
        RES_ROOT, 1, 30, "probe at (16,16)", "Receiver/probe fixed at (16,16); interacting agent 0 at variable target",
        "experiment_design"))

    entries.append(ref(
        "CONDS_P_S_N", "results/stage6_substrate_information_content_20261227/scripts/stage6_common.py",
        RES_ROOT, 1, 30, "conditions P,S,N", "P=HARVEST with substrate impulse; S=HARVEST with suppress_agents=(0,); N=REST no interaction",
        "experiment_design"))

    baseline = json.load(open(EXPERIMENT_DIR / "baseline_repo_state.json"))
    git_state = baseline["git"]

    inventory = {
        "artifact": "stage7_source_inventory",
        "date": "2026-12-27",
        "git_state_at_baseline": git_state,
        "stage6_evidence_references": entries,
        "preexisting_working_tree": {
            "modified": [
                "simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/results/stage5_receiver_action_selection_audit_20261226/FEASIBILITY_REPORT.md"
            ],
            "untracked_dirs_preserved": [
                "results/stage5_receiver_action_selection_exploitation_investigation_20261227/",
                "results/stage5_receiver_exploitation_acquisition_learning_exposure_20261227/",
                "results/stage5_receiver_info_utility_feasibility_20261227/",
                "results/stage5_receiver_information_access_action_selection_20261227/",
                "results/stage5_receiver_usability_information_intervention_20261227/",
                "slim/four_tests_step1_2/",
                "slim/four_tests_step3_4/",
            ],
            "baseline_git_status_porcelain": git_state["status_porcelain"],
            "note": "Stage 6 directory preserved read-only; only new Stage 7 files added.",
        },
        "authoritative_substrate_summary": {
            "state_fields": ["activation","memory","transport","fieldDepth","baseline","externalInput",
                            "structuralResistance","memoryTimerSeconds","stabilityTimerSeconds",
                            "burstEwma","activationExposure","flowExposure","extentE"],
            "observable_production_receiver_fields": ["A","M","D","B","S","resource_norm"],
            "decoder_feature_dims": {"ordinary": 35, "substrate": 125, "combined": 160},
            "temporal_offsets": [0,50,100,200,400],
            "follow_offsets": [0,25,50,100,200,400],
            "probe": [16,16],
            "grid": [32,32],
            "key_evidence": "Substrate-only logistic decoder BA=1.0 on held-out test (16 seeds x P/S); ordinary-only BA=0.5; combined BA=1.0; ablation returns BA=0.5",
        },
        "stage6_vaulted_verdicts": {
            "production": "INTERACTION_TRACE_PRODUCTION_ESTABLISHED",
            "information_content": "SUBSTRATE_INFORMATION_CONTENT_ESTABLISHED",
            "incremental_information": "INCREMENTAL_SUBSTRATE_INFORMATION_ESTABLISHED",
            "structural_attribution": "SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED",
        },
    }
    write_json(EXPERIMENT_DIR / "source_inventory.json", inventory)
    print("wrote source_inventory.json with", len(entries), "Stage 6 refs")

if __name__ == "__main__":
    main()

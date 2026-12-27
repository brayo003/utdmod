"""Generate source_inventory.json with exact file/line references (Phase 0)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from stage6_common import (
    EXPERIMENT_DIR, RES_ROOT, RAW_DIR, DATE, sha256_file, read_json, write_json,
)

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

    # ---- substrate equations / parameters / production backend ----
    entries.append(ref(
        "SUB_PARAMS_PY", "scripts/java_faithful_substrate.py", RES_ROOT, 40, 117,
        "JParams", "Frozen production substrate parameter defaults, including transport, "
        "memory formation/decay, depth, structural resistance, exposure ledgers and dt=0.25s.",
        "substrate_equations"))
    entries.append(ref(
        "SUB_RAMP_PY", "scripts/java_faithful_substrate.py", RES_ROOT, 129, 137,
        "ramp_gate", "Qualification/ramp gate used for memory formation and stability gates.",
        "substrate_equations"))
    entries.append(ref(
        "SUB_TRANSPORT_PY", "scripts/java_faithful_substrate.py", RES_ROOT, 217, 321,
        "compute_incoming / compute_absolute_throughput", "Spatial transport flux over four "
        "neighbours (radius 1 because v3FieldDepthRadius=0), edge conductance, depth modulation.",
        "substrate_equations"))
    entries.append(ref(
        "SUB_DERIV_PY", "scripts/java_faithful_substrate.py", RES_ROOT, 348, 365,
        "_memory_formation / _memory_decay_rate", "Memory formation threshold/depth modulation "
        "and depth-dependent forgetting rate.",
        "substrate_equations"))
    entries.append(ref(
        "SUB_UNIFIED_PY", "scripts/java_faithful_substrate.py", RES_ROOT, 371, 466,
        "compute_unified", "Coupled A/M/D/B/S derivatives; external input attenuated by "
        "(1 - sResistanceRho*S); impulse loss and organization build in S.",
        "substrate_equations"))
    entries.append(ref(
        "SUB_STATE_STEP_PY", "scripts/java_faithful_substrate.py", RES_ROOT, 528, 590,
        "State.apply_unified_field_step", "Per-step state update: burst/exposure EWMA, timers, "
        "gates, derivative application, clamps; state fields are updated synchronously.",
        "substrate_equations"))
    entries.append(ref(
        "SUB_GRID_PY", "scripts/java_faithful_substrate.py", RES_ROOT, 612, 630,
        "Grid.integrate", "Synchronous grid integration; impulse_fn supplies external_input, "
        "extent_fn supplies extent accrued blocks; frozen snapshot avoids partial-neighbour reads.",
        "interaction_pathway"))

    entries.append(ref(
        "JAVA_PARAMS", "scripts/java_ref/src/com/utdmod/tension/ParameterSet.java", RES_ROOT, 34, 137,
        "ParameterSet", "Authoritative Java parameter declarations/defaults and dt=0.25; "
        "includes sResistanceRho=0.60, sImpulseGain=12.0, sImpulseThreshold=0.060.",
        "substrate_equations"))
    entries.append(ref(
        "JAVA_DERIV", "scripts/java_ref/src/com/utdmod/tension/FieldDerivative.java", RES_ROOT,
        117, 256, "FieldDerivative.computeUnified", "Authoritative Java A/M/D/B/S derivative "
        "equations mirrored by java_faithful_substrate.compute_unified.",
        "substrate_equations"))
    entries.append(ref(
        "JAVA_STATE", "scripts/java_ref/src/com/utdmod/tension/SubstrateState.java", RES_ROOT,
        247, 340, "SubstrateState.applyUnifiedFieldStep", "Authoritative Java state update and "
        "gating; Java fields include transport/externalInput/diagnostic timers beyond A/M/D/B/S.",
        "substrate_equations"))
    entries.append(ref(
        "JAVA_TRANSPORT", "scripts/java_ref/src/com/utdmod/tension/SubstrateTransport.java", RES_ROOT,
        40, 70, "SubstrateTransport", "Authoritative Java transport integration and v2TransportGain.",
        "substrate_equations"))
    entries.append(ref(
        "ACCEL_FIELDS", "accelerated_backend/accelerated_substrate.py", RES_ROOT, 54, 56,
        "F_* / NF", "Packed 13-field state layout used by accelerated backend: activation, memory, "
        "transport, fieldDepth, baseline, externalInput, structuralResistance, timers, "
        "burstEwma, activationExposure, flowExposure, extentE.",
        "backend_implementation"))
    entries.append(ref(
        "ACCEL_CELLSTEP", "accelerated_backend/accelerated_substrate.py", RES_ROOT, 203, 512,
        "_cell_step", "Numba-accelerated mirror of frozen equations; updates all 13 packed fields.",
        "backend_implementation"))
    entries.append(ref(
        "ACCEL_INTEGRATE", "accelerated_backend/accelerated_substrate.py", RES_ROOT, 518, 529,
        "integrate_step / integrate_step_serial", "Parallel/serial per-step kernel dispatch.",
        "backend_implementation"))
    entries.append(ref(
        "ACCEL_GRID", "accelerated_backend/accelerated_substrate.py", RES_ROOT, 539, 608,
        "AccelGrid", "Drop-in AccelGrid for Grid; state_matrix returns (13,W,H) source array; "
        "integrate fills _imp/_ext from impulse_fn/extent_fn and swaps _src/_dst.",
        "backend_implementation"))
    entries.append(ref(
        "ACCEL_BIND", "accelerated_backend/stagec_backend.py", RES_ROOT, 173, 225,
        "activate", "Production backend binding; pins accelerated_substrate SHA-256 and binds "
        "faithful_marl_env.Grid = AccelGrid.",
        "backend_implementation"))

    # ---- interaction / impulse pathway and observation ----
    entries.append(ref(
        "ENV_FAITHFUL_INIT", "scripts/faithful_marl_env.py", RES_ROOT, 46, 78,
        "FaithfulMARLEnv.__init__ / reset", "Production env defaults: impulse_magnitude=0.037 "
        "(overridden to 0.12 by ma_env factory), harvest_yield default 10.0 (overridden to 0.1), "
        "blank substrate grid and resource=100 initial state, agent positions.",
        "environment_config"))
    entries.append(ref(
        "ENV_FAITHFUL_STEP", "scripts/faithful_marl_env.py", RES_ROOT, 89, 157,
        "FaithfulMARLEnv.step", "Actions: movement then HARVEST resource depletion + substrate "
        "impulse/extent accumulation; substrate integrate; resource regeneration inhibited by "
        "1/(1+A+D); reward decomposition.",
        "interaction_pathway"))
    entries.append(ref(
        "ENV_FAITHFUL_OBS", "scripts/faithful_marl_env.py", RES_ROOT, 168, 189,
        "FaithfulMARLEnv._block / _obs_single", "32-D local observation: self + 4 von Neumann "
        "neighbours, each [A,M,D,B,S,resource_norm], plus normalised position. obs_mode "
        "m_ablation zeros M, resource_only zeros all five substrate fields.",
        "observation_definitions"))
    entries.append(ref(
        "STAGE3_COUPLING", "scripts/phase8_stage3_env.py", RES_ROOT, 113, 170,
        "Stage3Env.step", "W2 succession coupling optional; with kappa=0 or memory_coupling off "
        "resource update is identical to FaithfulMARLEnv except explicit coupling branch; "
        "ma_env passes coupling=False in Stage 6 so W2 is off.",
        "environment_config"))
    entries.append(ref(
        "MA_ENV_INIT", "multi_agent/ma_env.py", RES_ROOT, 76, 154,
        "MATwoAgentEnv.__init__ / _block_on / _obs_single", "Multi-agent production wrapper: "
        "shared/private substrate modes, suppress_agents, 32-D observation fields A,M,D,B,S + "
        "resource_norm at self+4 neighbours+position; resource_only/m_ablation modes.",
        "observation_definitions"))
    entries.append(ref(
        "MA_ENV_STEP", "multi_agent/ma_env.py", RES_ROOT, 190, 296,
        "MATwoAgentEnv.step", "Exact interaction pathway: HARVEST depletes resource and adds "
        "impulse_magnitude to ext and 1.0 to extent map only if agent not in _suppress; suppressed "
        "agent still depletes resource; shared grid.integrate(ext_map, extent_map); resource "
        "regeneration inhibited by A+D; reward records saved in last_records.",
        "interaction_pathway"))
    entries.append(ref(
        "MA_ENV_FACTORY", "multi_agent/ma_env.py", RES_ROOT, 323, 353,
        "make_ma_env", "Factory defaults: grid 32x32, 2 agents, impulse_magnitude=0.12, "
        "resource_regen_rate=0.02, harvest_yield=0.1, coupling True with kappa 0 default; "
        "suppress_agents override enables matched S condition.",
        "environment_config"))
    entries.append(ref(
        "OBS_WRAPPER_CONST", "multi_agent/comprehensive_resolution/preflight/scalar_observation_wrapper.py",
        RES_ROOT, 22, 39, "UTD observation constants", "Registered 32-D production observation "
        "order: 5 blocks x [A,M,D,B,S,resource] + position; block order self,N,S,W,E; frozen "
        "SCRAMBLED permutation (2,0,4,1,3).",
        "observation_definitions"))
    entries.append(ref(
        "OBS_WRAPPER_TRANSFORM", "multi_agent/comprehensive_resolution/preflight/scalar_observation_wrapper.py",
        RES_ROOT, 50, 90, "transform_utd_observation", "RAW / LOG / BLIND / single-field / "
        "SCRAMBLED transforms; BLIND zeroes all five substrate fields and retains resource+position.",
        "observation_definitions"))
    entries.append(ref(
        "OBS_WRAPPER_PARSE", "multi_agent/comprehensive_resolution/preflight/scalar_observation_wrapper.py",
        RES_ROOT, 143, 168, "parse_utd_observation / local_m_values", "Parses 32-D obs into "
        "blocks[5,6] and position[2]; local M channel helper.",
        "observation_definitions"))
    entries.append(ref(
        "STAGE5_ENV", "multi_agent/comprehensive_resolution/stage5/env_wrapper.py", RES_ROOT,
        113, 240, "build_snapshot / restore_env / Stage5Episode", "Historical Stage 5 frozen "
        "snapshot restore (global step 400), sender DwellThenLeave schedule (DWELL=400), "
        "condition observation frames; Stage 6 does not modify or call receiver policy.",
        "historical_stage5"))
    entries.append(ref(
        "JAVA_OBS_MODEL", "scripts/java_ref/src/com/utdmod/tension/SubstrateObservationModel.java",
        RES_ROOT, 16, 61, "SubstrateObservationModel", "Java observation-model class exposes "
        "derived local tension/readiness/potential/danger scalars (A/M/D functions), not raw "
        "grid arrays; raw A/M/D/B/S exposure is via the Python production observation path above.",
        "observation_definitions"))
    entries.append(ref(
        "JAVA_STATE_FIELDS", "scripts/java_ref/src/com/utdmod/tension/SubstrateState.java", RES_ROOT,
        14, 47, "SubstrateState fields", "Complete Java State field set: A,M,transport,D,B,"
        "externalInput,readiness,radius,capacity,peakActivation,convergence,S,timers,burstEwma,"
        "activationExposure,flowExposure,extentE.",
        "substrate_equations"))
    entries.append(ref(
        "JAVA_GETTERS", "scripts/java_ref/src/com/utdmod/tension/SubstrateState.java", RES_ROOT,
        539, 557, "SubstrateState getters", "All 13 production Python state fields have Java "
        "getters; readiness/radius/capacity etc. are additional Java bookkeeping not packed in "
        "AccelGrid.",
        "substrate_equations"))

    # ---- Stage 6 experiment implementation references (new files) ----
    entries.append(ref(
        "S6_COMMON", "results/stage6_substrate_information_content_20261227/scripts/stage6_common.py",
        RES_ROOT / "multi_agent" / "comprehensive_resolution", 1, 180,
        "stage6_common constants", "Stage 6 predefined grid/probe/seed configs, condition "
        "semantics, snapshot offsets, feature extraction helpers.",
        "stage6_implementation"))
    entries.append(ref(
        "S6_RUN", "results/stage6_substrate_information_content_20261227/scripts/stage6_run_episodes.py",
        RES_ROOT / "multi_agent" / "comprehensive_resolution", 1, 260,
        "stage6_run_episodes", "Stage 6 controlled episode execution; P/S/N conditions matched "
        "by seed config, saves full raw state/resource/obs snapshots and failure log.",
        "stage6_implementation"))

    baseline = read_json(RAW_DIR / "baseline_repo_state.json")
    git_state = baseline["git"]

    # ---- historical evidence (Stage 5 latest, Stage 6/B6 historical, Stage 4 diagnostics) ----
    evidence = []
    hist_files = [
        ("STAGE5_20261227_REPORT",
         "results/stage5_receiver_exploitation_acquisition_learning_exposure_20261227/FINAL_REPORT.md",
         "Primary verdict LEARNING_FAILURE_PERSISTS; supporting EXPOSURE_INSUFFICIENT_TO_EXPLAIN_FAILURE, "
         "EXPLOITATION_NOT_DEMONSTRATED; Gate C NOT PASSED; preserved read-only."),
        ("B6_TRACE_TRANSFER_REPORT",
         "multi_agent/b6_trace_transfer_v1/B6_TRACE_TRANSFER_REPORT.md",
         "Historical Stage 6/B6 trace-transfer experiment: sender trace forms (target M~0.7041) "
         "but privileged oracle sender-caused delta +0.0028 vs threshold >=5.0; Gate E FAIL, "
         "receiver training not run; preserved read-only."),
        ("B6_TRACE_TRANSFER_DECISION",
         "multi_agent/b6_trace_transfer_v1/B6_TRACE_TRANSFER_DECISION.json",
         "Decision INFEASIBLE under registered stop rule; H1 trace formation supported, H2 "
         "economic feasibility rejected; preserved read-only."),
        ("STAGE4_MECHANISTIC_DIAGNOSTICS",
         "results/stage4_mechanistic_diagnostics.json",
         "Historical Stage 4 substrate mechanistic diagnostic evidence; preserved read-only."),
        ("STAGE4_SCALAR_PERSISTENCE",
         "results/stage4_scalar_persistence_validation.json",
         "Historical Stage 4 scalar persistence comparison; preserved read-only."),
    ]
    for hid, rel, note in hist_files:
        p = RES_ROOT / "multi_agent" / "comprehensive_resolution" / rel if rel.startswith("results/") else RES_ROOT / rel
        evidence.append({
            "id": hid,
            "file": str(p.relative_to(REPO_ROOT)),
            "file_sha256": sha256_file(p),
            "finding_summary": note,
        })

    inventory = {
        "artifact": "stage6_source_inventory",
        "date": DATE,
        "git_state_at_baseline": git_state,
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
            "note": "All Stage 6 files are added only inside the new results/stage6_substrate_information_content_20261227/ directory.",
        },
        "authoritative_substrate_summary": {
            "state_fields_python_accel": [
                "activation", "memory", "transport", "fieldDepth", "baseline", "externalInput",
                "structuralResistance", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
                "activationExposure", "flowExposure", "extentE",
            ],
            "observable_production_receiver_fields": ["A", "M", "D", "B", "S", "resource_norm"],
            "externally_produced_fields": ["activation", "memory", "fieldDepth", "baseline", "structuralResistance"],
            "diagnostic_or_flux_fields": ["transport", "externalInput", "memoryTimerSeconds",
                                          "stabilityTimerSeconds", "burstEwma", "activationExposure",
                                          "flowExposure", "extentE"],
            "spatial_resolution": "32x32 grid; observation is 5 cells (self + N,S,W,E) at one-cell "
                                  "von Neumann resolution; substrate transport/diffusion stencil radius 1 "
                                  "with v3FieldDepthRadius=0.0",
            "temporal_resolution": "integration dt = 0.25 s per environment step; one synchronous grid "
                                   "integration per env.step; memory qualification 10 s (40 steps), "
                                   "ramp 5 s (20 steps)",
            "interaction_input_semantics": "HARVEST adds impulse_magnitude=0.12 to externalInput and 1.0 "
                                           "to extent accrued blocks at the harvested cell through "
                                           "faithful_marl_env/ma_env step; S controls use suppress_agents=(0,) "
                                           "which withholds both maps while preserving resource depletion",
            "backend_availability": "AccelGrid exposes state_matrix() with all 13 packed fields; production "
                                    "receiver observation exposes A,M,D,B,S,resource_norm locally; Java "
                                    "SubstrateObservationModel exposes derived composites; no hidden raw "
                                    "field array is used by Stage 6 decoders",
        },
        "source_references": entries,
        "historical_evidence": evidence,
    }
    write_json(EXPERIMENT_DIR / "source_inventory.json", inventory)
    print("wrote source_inventory.json with", len(entries), "source refs and", len(evidence), "historical refs")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Freeze the protocol-selected Stage 5E policy into versioned JSON artifacts.

This script NEVER trains, retrains, or selects a policy by test return. The single
candidate is fixed by the frozen Stage 5E protocol convention:

    experiment A (primary pre-registered campaign)
    first pre-registered training seed (2000)
    condition B (full UTD field observation channel)
    receiver policy artifact receiver_seed2000_B.npz

It reads the original NPZ read-only, verifies its SHA-256 against the frozen
expectation, emits the model artifact, schemas, provenance and a deterministic
Python reference corpus. The original historical file is never modified.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PHASE_ROOT = HERE.parent
REPO_ROOT = PHASE_ROOT.parents[1]
STAGE5E = (
    REPO_ROOT
    / "simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/"
      "comprehensive_resolution/results/stage5e_prepublication_validation_20261228"
)
SOURCE_NPZ = STAGE5E / "checkpoints/A/receiver_seed2000_B.npz"
EXPECTED_SHA256 = "0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc"
ARTIFACTS = PHASE_ROOT / "artifacts"
CORPUS = PHASE_ROOT / "corpus"

MODEL_ID = "stage5e_A_seed2000_B_receiver_two_head_v1"
OBSERVATION_SCHEMA_ID = "utd-marl-historical-obs-v1"
ACTION_SCHEMA_ID = "utd-marl-historical-action-v1"
MINECRAFT_OBSERVATION_SCHEMA_ID = "utd-minecraft-skeleton-obs-v1"
MINECRAFT_ACTION_SCHEMA_ID = "utd-minecraft-skeleton-action-v1"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def historical_obs_schema() -> dict:
    return {
        "schema_id": OBSERVATION_SCHEMA_ID,
        "schema_version": 1,
        "dimension": 32,
        "dtype": "float32-in-historical-env; policy arithmetic float64",
        "layout": {
            "blocks": [
                {"name": "SELF", "dx": 0, "dy": 0},
                {"name": "N", "dx": 0, "dy": -1},
                {"name": "S", "dx": 0, "dy": 1},
                {"name": "W", "dx": -1, "dy": 0},
                {"name": "E", "dx": 1, "dy": 0},
            ],
            "features_per_block": [
                "activation", "memory", "field_depth", "baseline",
                "structural_resistance", "resource_norm",
            ],
            "position_slice": {
                "indices": [30, 31],
                "formula": ["x / max(1, width - 1)", "y / max(1, height - 1)"],
                "domain": "32x32 historical grid",
            },
        },
        "feature_semantics": {
            "resource_norm": (
                "resource[y][x] / max(1, initial_resource) in the historical "
                "foraging environment. There is no Java/Minecraft substrate "
                "equivalent; adapters must not silently substitute a value."
            ),
            "position": (
                "Normalised historical grid coordinates. Chunk coordinates and "
                "local in-chunk positions are NOT the same feature semantics."
            ),
        },
        "condition_B": "Full 32-D observation; apply_condition(B) is identity.",
        "provenance": "simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py::_obs_single/_block",
    }


def historical_action_schema() -> dict:
    return {
        "schema_id": ACTION_SCHEMA_ID,
        "schema_version": 1,
        "type": "two independent linear softmax heads over one 32-D observation",
        "direction_head": {
            "size": 4,
            "indices": [0, 1, 2, 3],
            "index_to_name": ["N", "S", "E", "W"],
            "index_to_environment_action": [2, 3, 4, 5],
            "greedy_tie_break": "lowest index wins (numpy argmax semantics)",
        },
        "exploit_head": {
            "size": 2,
            "indices": [0, 1],
            "index_to_name": ["HARVEST", "REST"],
            "index_to_environment_action": [0, 1],
            "greedy_tie_break": "lowest index wins (numpy argmax semantics)",
        },
        "environment_actions": {
            "0": "HARVEST", "1": "REST", "2": "MOVE_N",
            "3": "MOVE_S", "4": "MOVE_E", "5": "MOVE_W",
        },
        "action_selection_note": (
            "Stage 5E rolls out one committed direction move (MOVE_*) then a "
            "repeated exploit action (HARVEST/REST) for EXPLOIT_STEPS. The two "
            "heads are sampled/selected sequentially by the Stage 5D receiver "
            "rollout; no targeting, line-of-sight, aim, draw, fire or evade "
            "action exists."
        ),
        "provenance": "stage5d_core.py::TwoHeadPolicy and faithful_marl_env.py action constants",
    }


def minecraft_obs_schema() -> dict:
    return {
        "schema_id": MINECRAFT_OBSERVATION_SCHEMA_ID,
        "schema_version": 1,
        "source": "ChunkTensionData.getPublishedSubstrateView() only",
        "dimension": 32,
        "layout": {
            "blocks": [
                {"name": "SELF", "chunk_dx": 0, "chunk_dz": 0},
                {"name": "N", "chunk_dx": 0, "chunk_dz": -1},
                {"name": "S", "chunk_dx": 0, "chunk_dz": 1},
                {"name": "W", "chunk_dx": -1, "chunk_dz": 0},
                {"name": "E", "chunk_dx": 1, "chunk_dz": 0},
            ],
            "features_per_block": [
                "activation", "memory", "field_depth", "baseline",
                "structural_resistance", "resource_norm",
            ],
            "position_slice": {
                "indices": [30, 31],
                "formula": [
                    "(entity_x - chunk_start_x) / 16.0",
                    "(entity_z - chunk_start_z) / 16.0",
                ],
                "note": "Local in-chunk position, not historical grid position.",
            },
        },
        "missing_chunk": "All six features for an absent/unpublished cardinal chunk are 0.0; presence is also recorded in metadata.",
        "resource_norm": {
            "supported": False,
            "wire_value": 0.0,
            "meaning": "UNSUPPORTED_SENTINEL; the Java substrate has no resource field. A zero here must not be interpreted as a depleted resource.",
        },
        "finite_validation": "Non-finite substrate values or entity coordinates are rejected with an explicit fallback status; no action is emitted.",
        "metadata": [
            "schema_id", "published_epoch_id", "published_world_tick", "chunk_x", "chunk_z",
            "entity_x", "entity_z", "chunk_presence_mask", "resource_supported=false",
        ],
        "compatibility": {
            "compatible_with_historical_policy": False,
            "reasons": [
                "resource_norm is unsupported and fixed to a sentinel (historical values were in [0,1])",
                "position uses local in-chunk block coordinates rather than 32x32 grid coordinates",
                "published substrate snapshot is the authoritative Java source",
            ],
        },
    }


def minecraft_action_schema() -> dict:
    return {
        "schema_id": MINECRAFT_ACTION_SCHEMA_ID,
        "schema_version": 1,
        "actions": [
            {"id": 0, "name": "HOLD", "description": "Stop issuing controller movement."},
            {"id": 1, "name": "APPROACH", "description": "Move toward current valid target."},
            {"id": 2, "name": "RETREAT", "description": "Move away from current valid target."},
            {"id": 3, "name": "REPOSITION", "description": "Strafe/relocate while retaining target."},
            {"id": 4, "name": "AIM", "description": "Face the current valid target without firing."},
            {"id": 5, "name": "FIRE", "description": "Release one bow shot when validation passes."},
            {"id": 6, "name": "EVADE", "description": "Break line of sight/move defensively."},
        ],
        "preconditions": {
            "targeted_actions": ["APPROACH", "RETREAT", "REPOSITION", "AIM", "FIRE", "EVADE"],
            "requires_target_for": ["APPROACH", "AIM", "FIRE"],
            "requires_line_of_sight_for": ["AIM", "FIRE"],
            "requires_bow_for": ["AIM", "FIRE"],
            "fire_cooldown_ticks": 20,
            "global_decision_cooldown_ticks": 5,
            "fallback_action": "HOLD",
        },
        "validation_failure_rules": [
            "target missing/null -> HOLD (no targetless combat action)",
            "AIM/FIRE without line of sight -> HOLD",
            "AIM/FIRE without bow -> HOLD",
            "FIRE while fire cooldown active -> HOLD",
            "FIRE with no target -> HOLD",
            "any action requested during decision cooldown -> HOLD",
            "navigation unavailable for movement action -> HOLD with NAVIGATION_UNAVAILABLE status",
            "non-finite or schema-incompatible observation -> HOLD with fallback status",
        ],
        "vanilla_goal_arbitration": (
            "The controller is a separate, opt-in layer. It never injects or clears targets and "
            "never removes vanilla goals. When vanilla is actively attacking/using an item or "
            "a vanilla goal owns navigation/target, controller actions are advisory/suppressed "
            "unless the live adapter explicitly reports idle ownership. Default disabled."
        ),
        "compatibility": {
            "compatible_with_historical_policy": False,
            "reasons": [
                "historical action space has only HARVEST/REST/MOVE_N/S/E/W",
                "no action maps to target selection, AIM, FIRE, line-of-sight or EVADE",
                "relabeling grid moves as combat actions would fabricate policy semantics",
            ],
        },
    }


def corpus_observations() -> list[dict]:
    rng = np.random.RandomState(20261228)
    cases: list[dict] = []

    def add(name, obs):
        arr = np.asarray(obs, dtype=np.float64)
        if arr.shape != (32,):
            raise ValueError(name)
        if not np.all(np.isfinite(arr)):
            raise ValueError(name)
        cases.append({"name": name, "observation": [float(v) for v in arr]})

    add("zero", np.zeros(32, dtype=np.float64))
    add("ones_small", np.full(32, 0.01, dtype=np.float64))
    add("boundary_low", np.full(32, -1.0, dtype=np.float64))
    add("boundary_high", np.full(32, 10.0, dtype=np.float64))
    add("mixed_boundary", np.array([0.0, -1.0, 1.0, 2.0] * 8, dtype=np.float64))
    add("extreme_positive", np.full(32, 1e6, dtype=np.float64))
    add("extreme_negative", np.full(32, -1e6, dtype=np.float64))
    add("extreme_mixed", np.array([1e6, -1e6] * 16, dtype=np.float64))
    add("single_feature", np.eye(32, dtype=np.float64)[7])
    add("position_left_top", np.concatenate([np.zeros(30), [0.0, 0.0]]))
    add("position_right_bottom", np.concatenate([np.zeros(30), [1.0, 1.0]]))
    # Valid physical-like field blocks with resource and position.
    for i in range(12):
        blocks = rng.uniform(0.0, 1.5, size=(5, 6)).astype(np.float64)
        blocks[:, 4] = rng.uniform(0.0, 1.0, size=5)  # structural resistance [0,1]
        blocks[:, 5] = rng.uniform(0.0, 1.0, size=5)  # normalised resource
        pos = rng.uniform(0.0, 1.0, size=2)
        add(f"random_{i:02d}", np.concatenate([blocks.reshape(-1), pos]))
    return cases


def main() -> int:
    if not SOURCE_NPZ.is_file():
        print(f"missing source checkpoint: {SOURCE_NPZ}", file=sys.stderr)
        return 2
    source_bytes = SOURCE_NPZ.read_bytes()
    actual_sha = sha256_bytes(source_bytes)
    if actual_sha != EXPECTED_SHA256:
        print(
            f"checkpoint SHA-256 mismatch: expected {EXPECTED_SHA256}, got {actual_sha}",
            file=sys.stderr,
        )
        return 3

    data = np.load(SOURCE_NPZ, allow_pickle=False)
    required = {"Wd", "bd", "We", "be", "baseline", "seen", "seed"}
    if set(data.files) != required:
        print(f"unexpected NPZ keys: {sorted(data.files)}", file=sys.stderr)
        return 4
    Wd = np.asarray(data["Wd"], dtype=np.float64)
    bd = np.asarray(data["bd"], dtype=np.float64)
    We = np.asarray(data["We"], dtype=np.float64)
    be = np.asarray(data["be"], dtype=np.float64)
    if Wd.shape != (4, 32) or We.shape != (2, 32) or bd.shape != (4,) or be.shape != (2,):
        print("unexpected model shapes", file=sys.stderr)
        return 5

    metadata = {
        "model_id": MODEL_ID,
        "source_checkpoint": str(SOURCE_NPZ.relative_to(REPO_ROOT)),
        "source_sha256": actual_sha,
        "experiment": "A",
        "training_seed": int(np.asarray(data["seed"]).reshape(-1)[0]),
        "condition": "B",
        "agent_role": "receiver",
        "selection_rule": (
            "Protocol-defined: experiment A primary campaign, first pre-registered "
            "training seed (2000), condition B full UTD observation, receiver policy. "
            "Selected by protocol position, NOT by highest test return."
        ),
        "protocol_seeds": [2000, 2100, 2200, 2300, 2400, 2500, 2600, 2700],
        "baseline_value": float(np.asarray(data["baseline"]).reshape(-1)[0]),
        "seen_updates": int(np.asarray(data["seen"]).reshape(-1)[0]),
        "historical_environment": "faithful_marl_env.FaithfulMARLEnv (32-D grid foraging/stigmergy)",
        "training_script": str((STAGE5E / "scripts/stage5e_run.py").relative_to(REPO_ROOT)),
        "policy_class": str(
            (STAGE5E.parents[1] / "stage5d_replication_stigmergy_chain_20261228/scripts/stage5d_core.py")
            .relative_to(REPO_ROOT)
        ) + "::TwoHeadPolicy",
        "extraction_note": (
            "Weights/biases copied without modification from the frozen NPZ. No "
            "fine-tuning, retraining, recalibration, or parameter changes performed."
        ),
    }

    model_doc = {
        "schema": "utd-marl-model-v1",
        "schema_version": 1,
        "model_id": MODEL_ID,
        "model_type": "two_head_linear_softmax",
        "observation_schema_id": OBSERVATION_SCHEMA_ID,
        "action_schema_id": ACTION_SCHEMA_ID,
        "observation_dimension": 32,
        "direction_head_size": 4,
        "exploit_head_size": 2,
        "weights_direction": Wd.tolist(),
        "bias_direction": bd.tolist(),
        "weights_exploit": We.tolist(),
        "bias_exploit": be.tolist(),
        "numeric_dtype": "float64",
        "inference_rule": {
            "head_softmax": "z = W @ obs + b; z = z - max(z); e = exp(clip(z, -20, 20)); p = e / sum(e)",
            "greedy_selection": "argmax with lowest-index tie break",
        },
        "metadata": metadata,
    }

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    CORPUS.mkdir(parents=True, exist_ok=True)
    write_json(ARTIFACTS / "receiver_seed2000_B.model.json", model_doc)
    write_json(ARTIFACTS / "receiver_seed2000_B.metadata.json", metadata)
    write_json(ARTIFACTS / "observation_schema_historical_v1.json", historical_obs_schema())
    write_json(ARTIFACTS / "action_schema_historical_v1.json", historical_action_schema())
    write_json(ARTIFACTS / "observation_schema_minecraft_v1.json", minecraft_obs_schema())
    write_json(ARTIFACTS / "action_schema_minecraft_v1.json", minecraft_action_schema())

    def expected_for(obs, wd, bd, we, be):
        z_d = wd @ obs + bd
        zd = z_d - z_d.max()
        ed = np.exp(np.clip(zd, -20.0, 20.0))
        pd = ed / ed.sum()
        z_e = we @ obs + be
        ze = z_e - z_e.max()
        ee = np.exp(np.clip(ze, -20.0, 20.0))
        pe = ee / ee.sum()
        return {
            "dir_logits": [float(v) for v in z_d],
            "exploit_logits": [float(v) for v in z_e],
            "dir_probabilities": [float(v) for v in pd],
            "exploit_probabilities": [float(v) for v in pe],
            "dir_action": int(np.argmax(pd)),
            "exploit_action": int(np.argmax(pe)),
        }

    recovered_cases = []
    for case in corpus_observations():
        obs = np.asarray(case["observation"], dtype=np.float64)
        entry = dict(case)
        entry.update(expected_for(obs, Wd, bd, We, be))
        recovered_cases.append(entry)

    # Explicit synthetic tie fixture model (NOT the recovered policy): identical
    # rows in each head force exact ties and exercise lowest-index argmax.
    tie_model = {
        "weights_direction": [[0.25] * 32 for _ in range(4)],
        "bias_direction": [0.5, 0.5, 0.5, 0.5],
        "weights_exploit": [[-0.1] * 32 for _ in range(2)],
        "bias_exploit": [0.0, 0.0],
    }
    tie_obs = np.asarray(corpus_observations()[12]["observation"], dtype=np.float64)
    tie_cases = []
    for name, obs in [
        ("tie_positive", np.ones(32, dtype=np.float64)),
        ("tie_negative", -np.ones(32, dtype=np.float64)),
        ("tie_zero", np.zeros(32, dtype=np.float64)),
        ("tie_random", tie_obs),
    ]:
        e = {
            "name": name,
            "observation": [float(v) for v in obs],
            "dir_logits": [0.5 + 0.25 * float(obs.sum())] * 4,
            "exploit_logits": [-0.1 * float(obs.sum())] * 2,
            "dir_probabilities": [0.25, 0.25, 0.25, 0.25],
            "exploit_probabilities": [0.5, 0.5],
            "dir_action": 0,
            "exploit_action": 0,
        }
        tie_cases.append(e)

    corpus_doc = {
        "schema": "utd-marl-reference-corpus-v1",
        "schema_version": 1,
        "model_id": MODEL_ID,
        "model_sha256": sha256_bytes(
            (ARTIFACTS / "receiver_seed2000_B.model.json").read_bytes()
        ),
        "tolerance": 1e-9,
        "note": (
            "Expected values computed from the frozen model using the historical "
            "NumPy formula. tie_fixture_model is synthetic test input, not a "
            "recovered/trained policy."
        ),
        "recovered_model_cases": recovered_cases,
        "tie_fixture_model": tie_model,
        "tie_fixture_cases": tie_cases,
    }
    write_json(CORPUS / "reference_corpus.json", corpus_doc)

    # Stable resource copy packaged with the Java mod (byte-identical to artifact).
    resource_copy = (
        REPO_ROOT / "src/main/resources/com/utdmod/marl/receiver_seed2000_B.model.json"
    )
    resource_copy.parent.mkdir(parents=True, exist_ok=True)
    resource_copy.write_bytes((ARTIFACTS / "receiver_seed2000_B.model.json").read_bytes())

    generated = sorted(ARTIFACTS.glob("*.json")) + sorted(CORPUS.glob("*.json"))
    provenance = {
        "schema": "utd-marl-provenance-v1",
        "schema_version": 1,
        "generated_by": str(Path(__file__).relative_to(REPO_ROOT)),
        "source": {
            "path": metadata["source_checkpoint"],
            "sha256": actual_sha,
            "size_bytes": len(source_bytes),
        },
        "selection_rule": metadata["selection_rule"],
        "artifacts": [
            {
                "path": str(p.relative_to(REPO_ROOT)),
                "sha256": sha256_bytes(p.read_bytes()),
                "size_bytes": p.stat().st_size,
            }
            for p in generated
        ],
        "java_resource": {
            "path": str(resource_copy.relative_to(REPO_ROOT)),
            "sha256": sha256_bytes(resource_copy.read_bytes()),
        },
        "constraints": {
            "policy_fine_tuned": False,
            "historical_data_modified": False,
            "utd_equations_modified": False,
            "microsoft_minecraft_launched": False,
        },
    }
    write_json(ARTIFACTS / "provenance.json", provenance)
    print(f"frozen model -> {ARTIFACTS / 'receiver_seed2000_B.model.json'}")
    print(f"corpus ({len(recovered_cases)} recovered cases, {len(tie_cases)} tie cases)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Freeze the pre-registered Phase 2 policy artifact and parity corpus.

Pre-registered selection rule (fixed before held-out evaluation):
condition B, first training seed (2001), final checkpoint after the fixed
3000-episode training budget. Selection is by protocol position, NOT by
held-out performance.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from phase2_core import (
    ACTION_NAMES,
    ACTION_SCHEMA_ID,
    COMBAT_SCHEMA_ID,
    FULL_SCHEMA_ID,
    MODEL_SCHEMA,
    MODEL_SCHEMA_VERSION,
    MODEL_TYPE,
    PHASE_ROOT,
    REPO_ROOT,
    action_schema_document,
    combat_observation_schema_document,
    full_observation_schema_document,
    infer_model_doc,
    load_model_doc,
    load_trace_bank,
    sha256_bytes,
    sha256_file,
    validate_model_doc,
)
from combat_env import CombatEnv, MAX_STEPS
from train_policy import load_config

SELECTED_CONDITION = "B"
SELECTED_SEED = 2001


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def collect_rollout_observations(model_doc: Dict[str, Any], traces: List[Dict[str, Any]],
                                 condition: str, scenarios: List[Dict[str, Any]],
                                 max_obs: int) -> List[Dict[str, Any]]:
    env = CombatEnv(traces, condition=condition, max_steps=MAX_STEPS)
    out: List[Dict[str, Any]] = []
    for sc in scenarios:
        obs = env.reset(seed=sc["seed"], trace_index=sc["trace_index"],
                        trace_offset=sc["trace_offset"])
        done = False
        while not done and len(out) < max_obs:
            out.append({
                "source": sc["label"],
                "scenario_seed": sc["seed"],
                "trace_index": sc["trace_index"],
                "step": env.step_count,
                "observation": [float(v) for v in obs],
            })
            action = infer_model_doc(model_doc, obs)["action"]
            obs, _, done, _ = env.step(action)
        if len(out) >= max_obs:
            break
    return out


def main() -> int:
    cfg_path = PHASE_ROOT / "configs/training_config.json"
    config, config_ref = load_config(cfg_path)
    ckpt_path = PHASE_ROOT / f"results/checkpoints/{SELECTED_CONDITION}_seed{SELECTED_SEED}.model.json"
    if not ckpt_path.is_file():
        raise SystemExit(f"missing selected checkpoint: {ckpt_path}")
    checkpoint_bytes = ckpt_path.read_bytes()
    checkpoint_sha = sha256_bytes(checkpoint_bytes)
    base_doc = json.loads(checkpoint_bytes.decode("utf-8"))
    validate_model_doc(base_doc)

    train_trace_path = REPO_ROOT / config["training_trace_file"]
    eval_trace_path = REPO_ROOT / config["evaluation"]["eval_trace_file"]
    train_doc = load_trace_bank(train_trace_path)
    eval_doc = load_trace_bank(eval_trace_path)

    # Frozen artifact: preserve model parameters and add provenance metadata.
    artifact_doc = json.loads(json.dumps(base_doc))
    artifact_doc["model_version"] = "phase2-v1"
    artifact_doc["training_config_ref"] = config_ref
    artifact_doc["training_config_sha256"] = sha256_file(cfg_path)
    artifact_doc["selection_rationale"] = (
        "Protocol-defined before held-out evaluation: condition B (UTD-conditioned), "
        "first pre-registered training seed 2001, final checkpoint after the fixed "
        "3000-episode PPO budget. Selected by protocol position, never by held-out return."
    )
    artifact_doc["provenance"] = {
        "source_checkpoint": str(ckpt_path.relative_to(REPO_ROOT)),
        "source_checkpoint_sha256": checkpoint_sha,
        "training_trace_file": config["training_trace_file"],
        "training_trace_sha256": sha256_file(train_trace_path),
        "training_trace_schema": train_doc["schema"],
        "training_trace_generator": train_doc["generator"],
        "training_script": "simulation_lab/marl_phase2/scripts/train_policy.py",
        "export_script": "simulation_lab/marl_phase2/scripts/export_phase2_model.py",
        "stage5e_parameters_used": False,
        "stage5e_policy_modified": False,
        "utd_equations_modified": False,
        "minecraft_launched": False,
    }
    barrier = {
        "W1": artifact_doc["W1"], "b1": artifact_doc["b1"],
        "W2": artifact_doc["W2"], "b2": artifact_doc["b2"],
        "Wv": artifact_doc["Wv"], "bv": artifact_doc["bv"],
        "input_offset": artifact_doc["input_offset"],
        "input_scale": artifact_doc["input_scale"],
    }
    canonical = json.dumps(barrier, sort_keys=True, separators=(",", ":")).encode("utf-8")
    artifact_doc["parameters_sha256"] = sha256_bytes(canonical)
    validate_model_doc(artifact_doc)

    artifacts = PHASE_ROOT / "artifacts"
    corpus_dir = PHASE_ROOT / "corpus"
    artifacts.mkdir(parents=True, exist_ok=True)
    corpus_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifacts / "phase2_B_seed2001.model.json"
    write_json(artifact_path, artifact_doc)
    artifact_sha = sha256_file(artifact_path)
    model_doc = load_model_doc(artifact_path)

    # Schema documents.
    write_json(artifacts / "observation_schema_phase2_combat_v1.json",
               combat_observation_schema_document())
    write_json(artifacts / "observation_schema_phase2_full_v1.json",
               full_observation_schema_document())
    action_doc = action_schema_document()
    action_doc["source"] = "Phase 1 Java SkeletonAction / SkeletonActionContract (preserved unchanged)"
    write_json(artifacts / "action_schema_phase1_v1.json", action_doc)
    write_json(artifacts / "model_metadata.json", {
        "model_id": model_doc["model_id"],
        "model_version": model_doc["model_version"],
        "artifact_path": str(artifact_path.relative_to(REPO_ROOT)),
        "artifact_sha256": artifact_sha,
        "parameters_sha256": model_doc["parameters_sha256"],
        "observation_schema_id": model_doc["observation_schema_id"],
        "action_schema_id": model_doc["action_schema_id"],
        "hidden_size": model_doc["hidden_size"],
        "observation_dimension": model_doc["observation_dimension"],
        "numeric_dtype": model_doc["numeric_dtype"],
        "training_seed": model_doc["metadata"]["training_seed"],
        "condition": model_doc["metadata"]["condition"],
        "training_config_ref": model_doc["training_config_ref"],
        "selection_rationale": model_doc["selection_rationale"],
        "provenance": model_doc["provenance"],
    })

    # Build deterministic reference corpus.
    train_scenarios = []
    for j in range(8):
        train_scenarios.append({
            "label": "training_rollout",
            "seed": 200100000 + j,
            "trace_index": j % len(train_doc["traces"]),
            "trace_offset": 0,
        })
    heldout_scenarios = []
    n_eval = len(eval_doc["traces"])
    for j in range(8):
        heldout_scenarios.append({
            "label": "heldout_rollout",
            "seed": int(config["evaluation"]["scenario_seed_base"]) + j,
            "trace_index": j % n_eval,
            "trace_offset": 0,
        })
    cases: List[Dict[str, Any]] = []
    cases.extend(collect_rollout_observations(model_doc, train_doc["traces"], "B",
                                              train_scenarios, 18))
    cases.extend(collect_rollout_observations(model_doc, eval_doc["traces"], "B",
                                              heldout_scenarios, 18))

    def add_named(name: str, obs, schema_id: str = FULL_SCHEMA_ID):
        obs_list = [float(v) for v in obs]
        out = infer_model_doc(model_doc, obs_list, schema_id=schema_id)
        cases.append({
            "name": name,
            "observation": obs_list,
            "schema_id": schema_id,
            "expected": out,
        })

    dim = FULL_SCHEMA_ID
    # Add expected to rollout cases.
    for c in cases:
        if "expected" not in c:
            out = infer_model_doc(model_doc, c["observation"], schema_id=dim)
            c["schema_id"] = dim
            c["expected"] = out

    add_named("boundary_zero", np.zeros(55, dtype=np.float64))
    add_named("boundary_ones", np.ones(55, dtype=np.float64))
    add_named("boundary_negative_ones", -np.ones(55, dtype=np.float64))
    add_named("extreme_positive", np.full(55, 1e6, dtype=np.float64))
    add_named("extreme_negative", np.full(55, -1e6, dtype=np.float64))
    add_named("extreme_mixed", np.asarray([1e6 if i % 2 == 0 else -1e6 for i in range(55)],
                                          dtype=np.float64))
    add_named("masked_substrate_zero", np.concatenate([np.ones(18), np.zeros(37)]))
    rng = np.random.RandomState(20262010)
    for i in range(8):
        obs = rng.uniform(0.0, 1.0, size=55)
        # Make combat/position/presence physically plausible.
        obs[0:2] = 1.0
        obs[6] = 1.0
        obs[8] = 1.0
        obs[10:12] = 1.0
        obs[30:48] = 0.0  # avoid invalid feature fields? values still valid finite
        obs[48:50] = rng.uniform(0.0, 1.0, size=2)
        obs[50:55] = rng.randint(0, 2, size=5).astype(float)
        add_named(f"random_valid_{i:02d}", obs)
    # Missing-chunk masked observation (only SELF present).
    miss = np.zeros(55, dtype=np.float64)
    miss[0] = miss[1] = miss[6] = miss[8] = miss[10] = miss[11] = 1.0
    miss[2] = 0.25
    miss[14] = 1.0
    miss[15] = 0.8
    miss[16] = 1.0
    miss[18] = 0.04  # SELF activation
    miss[48] = 0.5
    miss[49] = 0.5
    miss[50] = 1.0  # presence SELF only
    add_named("missing_chunks_self_only", miss)

    # Synthetic tie fixture (NOT the trained policy): all action rows identical
    # so logits are exactly tied and lowest action id (HOLD=0) must win.
    tie_doc = json.loads(json.dumps(artifact_doc))
    # Exact all-equal logits (all rows/bias zero) guarantee an exact tie even
    # under differing floating-point summation orders.
    hidden = int(tie_doc["hidden_size"])
    tie_doc["W2"] = [[0.0] * hidden for _ in range(7)]
    tie_doc["b2"] = [0.0] * 7
    tie_cases = []
    for i, obs in enumerate([
        np.zeros(55), np.ones(55), np.full(55, -1.0),
        np.asarray(cases[0]["observation"], dtype=np.float64),
    ]):
        res = infer_model_doc(tie_doc, obs)
        assert res["action"] == 0
        tie_cases.append({
            "name": f"tie_{i}",
            "observation": [float(v) for v in obs],
            "expected": res,
        })

    # Invalid input cases: Python and Java must reject rather than emit an action.
    bad_nan = [0.0] * 55
    bad_nan[7] = float("nan")
    bad_inf = [0.0] * 55
    bad_inf[3] = float("inf")
    invalid_cases = [
        {"name": "wrong_dimension_18", "kind": "wrong_dimension",
         "observation": [0.0] * 18, "schema_id": FULL_SCHEMA_ID},
        {"name": "wrong_dimension_54", "kind": "wrong_dimension",
         "observation": [0.0] * 54, "schema_id": FULL_SCHEMA_ID},
        {"name": "schema_mismatch_combat", "kind": "schema_mismatch",
         "observation": [0.0] * 55, "schema_id": COMBAT_SCHEMA_ID},
        {"name": "non_finite_nan", "kind": "non_finite",
         "observation": bad_nan, "schema_id": FULL_SCHEMA_ID},
        {"name": "non_finite_inf", "kind": "non_finite",
         "observation": bad_inf, "schema_id": FULL_SCHEMA_ID},
    ]
    corpus_doc = {
        "schema": "utd-phase2-reference-corpus-v1",
        "schema_version": 1,
        "model_id": model_doc["model_id"],
        "model_artifact_sha256": artifact_sha,
        "tolerance": 1e-9,
        "logit_relative_tolerance": 1e-9,
        "tolerance_justification": (
            "Java and Python both evaluate float64 tanh/linear/softmax formulas; "
            "observed differences are at floating-point summation-order scale. "
            "Abs 1e-9 on probabilities and abs/rel 1e-9 on logits are many orders "
            "above expected rounding and far below meaningful decision margins."
        ),
        "valid_cases": cases,
        "tie_fixture_override": {
            "W2": tie_doc["W2"],
            "b2": tie_doc["b2"],
        },
        "tie_fixture_cases": tie_cases,
        "invalid_cases": invalid_cases,
    }
    corpus_path = corpus_dir / "reference_corpus.json"
    write_json(corpus_path, corpus_doc)

    # Byte-identical packaged resource for the Java mod.
    resource_path = (REPO_ROOT / "src/main/resources/com/utdmod/marl/phase2/"
                     "phase2_B_seed2001.model.json")
    resource_path.parent.mkdir(parents=True, exist_ok=True)
    resource_path.write_bytes(artifact_path.read_bytes())

    provenance = {
        "schema": "utd-phase2-provenance-v1",
        "schema_version": 1,
        "generated_by": "simulation_lab/marl_phase2/scripts/export_phase2_model.py",
        "selection_rule": artifact_doc["selection_rationale"],
        "artifacts": [
            {
                "path": str(p.relative_to(REPO_ROOT)),
                "sha256": sha256_file(p),
                "size_bytes": p.stat().st_size,
            }
            for p in sorted(artifacts.glob("*.json"))
        ],
        "corpus": {
            "path": str(corpus_path.relative_to(REPO_ROOT)),
            "sha256": sha256_file(corpus_path),
            "size_bytes": corpus_path.stat().st_size,
        },
        "java_resource": {
            "path": str(resource_path.relative_to(REPO_ROOT)),
            "sha256": sha256_file(resource_path),
        },
        "training_traces": {
            "path": str(train_trace_path.relative_to(REPO_ROOT)),
            "sha256": sha256_file(train_trace_path),
        },
        "heldout_traces": {
            "path": str(eval_trace_path.relative_to(REPO_ROOT)),
            "sha256": sha256_file(eval_trace_path),
        },
        "constraints": {
            "stage5e_policy_modified": False,
            "stage5e_parameters_used": False,
            "utd_equations_modified": False,
            "minecraft_launched": False,
            "python_utd_substrate_evolved": False,
        },
    }
    write_json(artifacts / "provenance.json", provenance)
    print(f"frozen artifact: {artifact_path}")
    print(f"artifact_sha256={artifact_sha}")
    print(f"parameters_sha256={artifact_doc['parameters_sha256']}")
    print(f"corpus cases: valid={len(cases)} tie={len(tie_cases)} invalid={len(invalid_cases)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

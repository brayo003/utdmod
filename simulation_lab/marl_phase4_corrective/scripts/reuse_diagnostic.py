#!/usr/bin/env python3
"""Labelled reuse diagnostic: original frozen Phase 4 Task E B_SHARED policies evaluated on
the corrective mirrored geometry over the validation cohort (base 1,900,000, 64 scenarios),
separately at each distance d0..d3. Not used for confirmatory conclusions or selection."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from phase4c_core import (
    ORDINARY_DIM, PHASE_ROOT, REPO_ROOT, JavaBridge, forward, load_model_doc,
    normalize_obs, params_from_doc, sha256_file, softmax,
)

PHASE4_ROOT = REPO_ROOT / "simulation_lab" / "marl_phase4"


def main() -> None:
    seeds = [1900000 + i for i in range(64)]
    models = {}
    for seed in range(4101, 4111):
        p = PHASE4_ROOT / "results" / "checkpoints" / f"E_B_SHARED_seed{seed}.model.json"
        models[seed] = (p, load_model_doc(p))
    bridge = JavaBridge()
    out: Dict[str, Any] = {
        "diagnostic": "phase4_task_e_B_SHARED_policies_on_corrective_geometry",
        "cohort": "validation", "cohort_base": 1900000, "scenarios": len(seeds),
        "mode": "greedy", "policy_seeds": list(range(4101, 4111)),
        "models": {}, "results": {},
    }
    try:
        for seed, (p, doc) in models.items():
            out["models"][str(seed)] = {
                "path": str(p.relative_to(REPO_ROOT)), "sha256": sha256_file(p),
                "schema": doc.get("schema"),
            }
        for d in range(4):
            cond = "B_SHARED"
            per_seed = {}
            for seed, (_, doc) in models.items():
                resets = bridge.reset_batch("E", cond, seeds, {"distance": d})
                params = params_from_doc(doc)
                offset = np.asarray(doc["input_offset"], dtype=np.float64)
                scale = np.asarray(doc["input_scale"], dtype=np.float64)
                actions = []
                for r in resets:
                    logits, _, _ = forward(params, normalize_obs(
                        np.asarray(r["obs"], dtype=np.float64), offset, scale))
                    actions.append(int(np.argmax(softmax(logits))))
                steps = bridge.step_batch(actions, cond, "E")
                rewards = [float(s["reward"]) for s in steps]
                successes = [bool(s["info"]["success"]) for s in steps]
                per_seed[str(seed)] = {
                    "mean_reward": float(np.mean(rewards)),
                    "mean_success": float(np.mean(successes)),
                    "action_distribution": {
                        str(a): float(np.mean([x == a for x in actions])) for a in (0, 1, 2)
                    },
                }
            rewards = np.asarray([v["mean_reward"] for v in per_seed.values()])
            succ = np.asarray([v["mean_success"] for v in per_seed.values()])
            out["results"][f"d{d}"] = {
                "per_seed": per_seed,
                "mean_reward": float(rewards.mean()),
                "std_reward": float(rewards.std(ddof=1)),
                "mean_success": float(succ.mean()),
                "std_success": float(succ.std(ddof=1)),
            }
            print(f"[reuse] d{d}: reward={rewards.mean():.4f} success={succ.mean():.4f}", flush=True)
    finally:
        bridge.close()
    out_dir = PHASE_ROOT / "results" / "reuse_diagnostic"
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / "phase4_task_e_on_corrective_geometry.json"
    p.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"[reuse] wrote {p} sha256={sha256_file(p)}")


if __name__ == "__main__":
    main()

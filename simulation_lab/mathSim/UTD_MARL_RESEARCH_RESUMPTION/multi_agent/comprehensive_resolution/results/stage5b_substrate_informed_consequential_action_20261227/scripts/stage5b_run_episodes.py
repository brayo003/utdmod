"""Run controlled Stage 5B substrate-informed consequential action episodes.

Each episode uses only frozen production code read-only.  Raw full-grid states,
resources and production 32-D receiver-local observations are saved per episode.
"""
from __future__ import annotations

import argparse
import json
import time
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

from stage7_common import (  # adjust path as needed
    EXPERIMENT_DIR, RAW_DIR, EPISODE_DIR, PROBE, FOLLOW_OFFSETS,
    SEED_BY_ID, CONDITIONS, EPISODE_DIR, local_observation_from_env,
    sha256_file, write_json,
)
# Arrange production imports
if COMP_DIR not in sys.path:
    import sys as _sys
    from pathlib import Path as _Path
    _comp_dir = _Path(__file__).resolve().parent.parent
    if str(_comp_dir) not in _sys.path:
        _sys.path.insert(0, str(_comp_dir))
from preflight.common import init_production_backend

_MA_ENV = None
_BACKEND_INFO: Dict[str, Any] = {}


def _init_worker() -> None:
    global _MA_ENV, _BACKEND_INFO
    if _MA_ENV is None:
        _MA_ENV = init_production_backend()


def _snapshot(env) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    state = np.asarray(env.grid.state_matrix(), dtype=np.float64).copy()
    resource = np.asarray(env.resource, dtype=np.float64).copy()
    obs = local_observation_from_env(env, 1)
    return state, resource, obs


def run_episode(task: Dict[str, Any]) -> Dict[str, Any]:
    _init_worker()
    t0 = time.time()
    seed = int(task["seed"])
    cond = str(task["condition"])
    out_dir = Path(task["out_dir"])
    cfg = SEED_BY_ID[seed]
    ma_env = _MA_ENV
    HARVEST, REST = ma_env.HARVEST, ma_env.REST
    dwell = int(cfg["dwell"])
    target = tuple(int(v) for v in cfg["target"])
    probe = tuple(int(v) for v in PROBE)
    suppress = (0,) if cond == "S" else ()
    total_steps = dwell + max(FOLLOW_OFFSETS)

    env = ma_env.make_ma_env(
        "A", seed=seed, max_steps=total_steps, coupling=False,
        suppress_agents=suppress,
    )
    env.reset()
    env.pos[0] = target
    env.pos[1] = probe
    env.t = 0
    env.last_records = []

    states: List[np.ndarray] = []
    resources: List[np.ndarray] = []
    local_obs: List[np.ndarray] = []
    t_values: List[int] = []
    offsets: List[int] = []

    init_state, init_resource, init_obs = _snapshot(env)
    action0_interaction = HARVEST if cond in ("P", "S") else REST

    # Interaction phase
    for step in range(1, dwell + 1):
        env.step([action0_interaction, REST])
    if env.t != dwell:
        raise RuntimeError(f"expected t={dwell} after interaction, got {env.t}")
    states.append(_snapshot(env)[0])
    resources.append(_snapshot(env)[1])
    local_obs.append(_snapshot(env)[2])
    t_values.append(dwell)
    offsets.append(0)

    # Follow-up phase: all agents REST; record at predefined offsets.
    follow_set = set(FOLLOW_OFFSETS[1:])
    for step in range(1, max(FOLLOW_OFFSETS) + 1):
        env.step([REST, REST])
        if step in follow_set:
            s, r, o = _snapshot(env)
            states.append(s)
            resources.append(r)
            local_obs.append(o)
            t_values.append(dwell + step)
            offsets.append(step)

    if offsets != FOLLOW_OFFSETS:
        raise RuntimeError(f"snapshot offsets mismatch: {offsets} vs {FOLLOW_OFFSETS}")

    out_file = out_dir / f"seed_{seed}_{cond}.npz"
    np.savez_compressed(
        out_file,
        init_state=init_state,
        init_resource=init_resource,
        init_local_obs=init_obs,
        states=np.stack(states, axis=0),
        resources=np.stack(resources, axis=0),
        local_obs=np.stack(local_obs, axis=0),
        t_values=np.asarray(t_values, dtype=np.int64),
        offsets=np.asarray(offsets, dtype=np.int64),
        field_names=np.asarray([
            "activation", "memory", "transport", "fieldDepth", "baseline",
            "externalInput", "structuralResistance", "memoryTimerSeconds",
            "stabilityTimerSeconds", "burstEwma", "activationExposure",
            "flowExposure", "extentE",
        ]),
        grid_shape=np.asarray([32, 32], dtype=np.int64),
    )
    elapsed = time.time() - t0
    meta = {
        "seed": seed,
        "condition": cond,
        "split": cfg["split"],
        "config": cfg,
        "target": list(target),
        "probe": list(probe),
        "dwell": dwell,
        "total_steps": total_steps,
        "suppress_agents": list(suppress),
        "interaction_action": int(action0_interaction),
        "follow_action": int(REST),
        "follow_offsets": FOLLOW_OFFSETS,
        "backend": _BACKEND_INFO,
        "raw_file": str(out_file.resolve()),
        "raw_sha256": sha256_file(out_file),
        "raw_bytes": out_file.stat().st_size,
        "elapsed_seconds": round(elapsed, 4),
        "completed": True,
    }
    meta_file = out_file.with_suffix(".json")
    write_json(meta_file, meta)
    return meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--seed-limit", type=int, default=0, help="debug: first N seeds only")
    ap.add_argument("--out-dir", type=str, default=str(EPISODE_DIR))
    ap.add_argument("--log-json", type=str, default="")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = Path(args.log_json) if args.log_json else (out_dir.parent / "run_log.json")
    log_path.parent.mkdir(parents=True, exist_ok=True)

    configs = [{"seed": s, "condition": c} for s in [61001 + i for i in range(32)] + [61049, 61050] for c in ["P", "S", "N"]]
    tasks = [{"seed": c["seed"], "condition": c, "out_dir": str(out_dir)} for c in ["P", "S", "N"] for c in [{"seed": s, "split": "train" if s in [61001 + i for i in range(32)] + [61049, 61050] else "test"} for s in [61001, 61006, 61007, 61012, 61013, 61018, 61019, 61024, 61025, 61026, 61032, 61033, 61037, 61038, 61042, 61043, 61048]]  # simplified
    # Actually use the proper train/test split from stage7_common
    from stage7_common import TRAIN_SEEDS, TEST_SEEDS
    train_seeds = TRAIN_SEEDS
    test_seeds = TEST_SEEDS
    tasks = [{"seed": c["seed"], "condition": cond, "out_dir": str(out_dir)}
             for c in ["P", "S", "N"]
             for seed in (TRAIN_SEEDS + TEST_SEEDS)]
    
    started = time.time()
    completed: List[Dict[str, Any]] = []
    failed: List[Dict[str, Any]] = []
    print(f"[stage5b] starting {len(tasks)} episodes with {args.workers} worker(s)", flush=True)
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_episode, t): t for t in tasks}
        for i, fut in enumerate(as_completed(futs), start=1):
            task = futs[fut]
            try:
                meta = fut.result()
                completed.append(meta)
                if i % 6 == 0 or i == len(tasks):
                    print(f"[stage5b] {i}/{len(tasks)} done (last seed={meta['seed']} {meta['condition']} "
                          f"{meta['elapsed_seconds']}s)", flush=True)
            except Exception as exc:
                failed.append({
                    "seed": task["seed"], "condition": task["condition"],
                    "error": repr(exc), "traceback": traceback.format_exc(),
                })
                print(f"[stage5b] FAILED seed={task['seed']} cond={task['condition']}: {exc}", flush=True)

    completed.sort(key=lambda m: (m["seed"], m["condition"]))
    run_log = {
        "artifact": "stage5b_run_log",
        "experiment_id": "stage5b_substrate_informed_consequential_action_20261227",
        "out_dir": str(out_dir),
        "attempted_episodes": len(tasks),
        "completed_episodes": len(completed),
        "failed_episodes": len(failed),
        "failures": failed,
        "elapsed_seconds": round(time.time() - started, 3),
        "episodes": completed,
        "backend": completed[0]["backend"] if completed else {},
        "notes": "All episodes attempted; failures listed explicitly and excluded from analysis.",
    }
    write_json(log_path, run_log)
    print(f"[stage5b] done completed={len(completed)} failed={len(failed)} elapsed={run_log['elapsed_seconds']}s", flush=True)


if __name__ == "__main__":
    main()
PY
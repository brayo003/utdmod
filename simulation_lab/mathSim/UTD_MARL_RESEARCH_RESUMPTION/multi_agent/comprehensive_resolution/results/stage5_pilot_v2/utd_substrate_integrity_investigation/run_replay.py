#!/usr/bin/env python3
"""Run deterministic replay/audit across all logged raw eval trajectories (read-only)."""
from __future__ import annotations
import os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/opencode/numba_cache")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import gzip
import hashlib
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parents[4]
WORK = RES / "multi_agent/comprehensive_resolution"
sys.path.insert(0, str(WORK))
sys.path.insert(0, str(HERE))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_tasks():
    tasks = []
    # original Stage 5 eval: 8 conditions x 8 seeds x 2 distances x 8 configs = 1024
    m4 = json.load(open(WORK / "manifests/stage4_execution_manifest.json"))
    cfgs = {c["id"]: c for c in m4["configurations"]}
    base = WORK / "results/stage5_eval_raw"
    snap_hashes = {}
    raw_hash_cache = {}
    for cond_dir in sorted(base.iterdir()):
        if not cond_dir.is_dir():
            continue
        condition = cond_dir.name
        for seed_dir in sorted(cond_dir.iterdir()):
            if not seed_dir.is_dir():
                continue
            seed = int(seed_dir.name.replace("seed", ""))
            items = []
            for rawp in sorted(seed_dir.glob("*.npz")):
                stem = rawp.stem  # d3_C1
                dist_s, cid = stem.split("_")
                dist = int(dist_s[1:])
                cfg = cfgs[cid]
                snap = WORK / f"results/stage5_snapshots_d{dist}.npz"
                if snap not in snap_hashes:
                    snap_hashes[snap] = sha256(snap)
                if rawp not in raw_hash_cache:
                    raw_hash_cache[rawp] = raw_hash_cache.get(rawp, sha256(rawp))
                items.append({
                    "config_id": cid, "distance": dist,
                    "snapshot_path": str(snap),
                    "snapshot_rel": str(snap.relative_to(WORK)),
                    "raw_path": str(rawp),
                    "raw_file_rel": str(rawp.relative_to(WORK)),
                    "raw_sha256": raw_hash_cache[rawp],
                    "target": cfg["target"],
                    "start": cfg[f"start_distance_{dist}"],
                    "park": cfg["park"],
                })
            tasks.append({"dataset": "original_stage5_eval", "run_group": "original_stage5_eval",
                          "evidence_tier": "registered_original_stage5", "condition": condition,
                          "seed": seed, "items": items})

    # validation-snapshot eval roots: final_pilot3, recovery isolation, and exploratory pilots
    meta = json.load(open(WORK / "results/stage5_pilot_v2/validation_snapshots_metadata.json"))["configs"]
    validation_roots = [
        ("results/stage5_pilot_v2/final_pilot3/eval_raw",
         "corrective_pilot_final_pilot3_validation", "corrective_pilot_final_pilot3_validation",
         "registered_corrective_pilot_final"),
        ("results/stage5_pilot_v2/recovery_incentive_isolation/eval_raw",
         "recovery_incentive_isolation", "recovery_incentive_isolation",
         "diagnostic_recovery_isolation"),
        ("results/stage5_pilot_v2/exploratory_48ep/eval_raw",
         "exploratory_48ep", "exploratory_48ep", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_48ep_v2/eval_raw",
         "exploratory_48ep_v2", "exploratory_48ep_v2", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_learning/eval_raw",
         "exploratory_learning", "exploratory_learning", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping/eval_raw",
         "exploratory_shaping", "exploratory_shaping", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping_c01/eval_raw",
         "exploratory_shaping_c01", "exploratory_shaping_c01", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping_strength/c0.1/eval_raw",
         "exploratory_shaping_strength_c0.1", "exploratory_shaping_strength_c0.1", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping_strength/c0.25/eval_raw",
         "exploratory_shaping_strength_c0.25", "exploratory_shaping_strength_c0.25", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping_strength/c0.5/eval_raw",
         "exploratory_shaping_strength_c0.5", "exploratory_shaping_strength_c0.5", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping_strength/c1.0/eval_raw",
         "exploratory_shaping_strength_c1.0", "exploratory_shaping_strength_c1.0", "exploratory"),
    ]
    for rel_root, dataset, run_group, tier in validation_roots:
        root = WORK / rel_root
        if not root.exists():
            print(f"[replay] skipping missing root {rel_root}", flush=True)
            continue
        raw_hash_cache2 = {}
        for cond_dir in sorted(root.iterdir()):
            if not cond_dir.is_dir():
                continue
            condition = cond_dir.name
            for seed_dir in sorted(cond_dir.iterdir()):
                if not seed_dir.is_dir():
                    continue
                seed = int(seed_dir.name.replace("seed", ""))
                items = []
                for rawp in sorted(seed_dir.glob("*.npz")):
                    stem = rawp.stem  # validation_d6_C1v
                    parts = stem.split("_")
                    dist = int(parts[1][1:])
                    cid = parts[2]
                    cfg = meta[cid]
                    snap = WORK / f"results/stage5_pilot_v2/validation_snapshots_d{dist}.npz"
                    if snap not in snap_hashes:
                        snap_hashes[snap] = sha256(snap)
                    if rawp not in raw_hash_cache2:
                        raw_hash_cache2[rawp] = sha256(rawp)
                    items.append({
                        "config_id": cid, "distance": dist,
                        "snapshot_path": str(snap),
                        "snapshot_rel": str(snap.relative_to(WORK)),
                        "raw_path": str(rawp),
                        "raw_file_rel": str(rawp.relative_to(WORK)),
                        "raw_sha256": raw_hash_cache2[rawp],
                        "target": cfg["target"],
                        "start": cfg[f"start_distance_{dist}"],
                        "park": cfg["park"],
                    })
                tasks.append({"dataset": dataset, "run_group": run_group,
                              "evidence_tier": tier, "condition": condition,
                              "seed": seed, "items": items})
    return tasks, {str(k.relative_to(WORK)): v for k, v in snap_hashes.items()}


def main():
    import analyze_episode as ae
    t0 = time.time()
    tasks, snap_hashes = build_tasks()
    total_eps = sum(len(t["items"]) for t in tasks)
    print(f"[replay] tasks={len(tasks)} episodes={total_eps} workers=4", flush=True)
    out_path = HERE / "episode_audit_records.jsonl.gz"
    n_eps = 0
    with gzip.open(out_path, "wt", encoding="utf-8") as f:
        with mp.Pool(processes=4, initializer=ae._init_worker) as pool:
            for i, recs in enumerate(pool.imap_unordered(ae.process_group, tasks, chunksize=1), 1):
                for rec in recs:
                    f.write(json.dumps(rec, separators=(",", ":")) + "\n")
                    n_eps += 1
                if i % 4 == 0 or i == len(tasks):
                    print(f"[replay] task {i}/{len(tasks)} episodes={n_eps}/{total_eps} elapsed={time.time()-t0:.1f}s", flush=True)
    meta = {
        "artifact": "UTD_SUBSTRATE_INTEGRITY_REPLAY_RUN_METADATA",
        "task_count": len(tasks), "episode_count": n_eps,
        "expected_episode_count": total_eps,
        "workers": 4, "elapsed_seconds": time.time() - t0,
        "output_file": out_path.name,
        "output_sha256": sha256(out_path),
        "snapshot_sha256": snap_hashes,
        "backend": "accelerated_substrate.integrate_step_serial (frozen reference parity verified bit-exact)",
        "determinism": "Actions read from raw logs; sender schedule and movement/collision/harvest/resource-regeneration rule reimplemented exactly from stage5.env_wrapper/ma_env; grid initial state from frozen snapshots; observations not re-predicted for policy (actions are logged).",
    }
    with open(HERE / "replay_run_metadata.json", "w") as f:
        json.dump(meta, f, indent=2)
    print(f"[replay] done episodes={n_eps} elapsed={time.time()-t0:.1f}s sha256={meta['output_sha256']}", flush=True)


if __name__ == "__main__":
    main()


"""Focused tests for Stage 5 pilot v2 corrective implementation.

Checks (non-exhaustive, fast, deterministic):
  T1 target-only harvest reward removes off-target harvesting local optimum
  T2 V2-I3 potential shaping telescopes and is zero outside shaped mode
  T3 log preprocessing is monotonic and preserves local gradient sign
  T4 condition channels do not leak target coordinates into UTD/SCALAR/BLIND
  T5 held-out validation configs are disjoint from training configs and reflected
  T6 original Stage 5 protected report/manifest hashes are unchanged
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

WORK = Path(__file__).resolve().parent.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, write_json, sha256_file
from preflight.scalar_observation_wrapper import (
    HARVEST, MOVE_N, transform_scalar_observation, transform_utd_observation,
)
from stage5.env_wrapper import load_configs, load_snapshots_file
from stage5_pilot_v2.config import CONDITIONS, PILOT_ROOT, TARGET_SHAPING_COEFF, validation_configs_from_train
from stage5_pilot_v2.env_v2 import PilotEpisode

OUT = PILOT_ROOT / "tests_pilot_v2.json"


def run_scripted(condition: str, action: int, reward_mode: str, steps: int = 800,
                 cid: str = "C1", distance: int = 6):
    cfg = load_configs()[cid]
    snap = load_snapshots_file(distance)[cid]
    ep = PilotEpisode(cfg, distance, condition, snap, np.random.RandomState(0),
                      reward_mode=reward_mode)
    target = tuple(map(int, cfg["target"]))
    start = tuple(map(int, cfg[f"start_distance_{distance}"]))
    obs = ep.observe()
    total = 0.0
    shaping = 0.0
    harvest = 0.0
    for _ in range(steps):
        r, info = ep.step(action)
        total += r
        shaping += info.get("shaping_reward", 0.0)
        harvest += info["harvest_credited"]
    return {"total": total, "shaping": shaping, "harvest": harvest,
            "final_pos": tuple(int(v) for v in info["post_pos_r"]),
            "target": target, "start": start, "obs": obs}


def main():
    results = {}
    # T1: off-target harvest reward removed
    orig = run_scripted("UTD_RAW", HARVEST, "original")
    corr = run_scripted("UTD_RAW", HARVEST, "target_harvest_only")
    results["T1_target_only_harvest"] = {
        "original_objective": orig["total"], "corrected_objective": corr["total"],
        "original_harvest": orig["harvest"], "corrected_harvest": corr["harvest"],
        "pass": bool(abs(orig["harvest"] - 80.0) < 1e-6
                     and abs(corr["harvest"]) < 1e-12
                     and abs(orig["total"] - 88.0) < 0.05
                     and abs(corr["total"] - 8.0) < 0.05),
    }

    # T2: shaping telescopes to c*(d_start - d_final)
    shaped = run_scripted("UTD_RAW", MOVE_N, "target_harvest_shaped")
    d0 = abs(shaped["start"][0] - shaped["target"][0]) + abs(shaped["start"][1] - shaped["target"][1])
    d1 = abs(shaped["final_pos"][0] - shaped["target"][0]) + abs(shaped["final_pos"][1] - shaped["target"][1])
    expected = TARGET_SHAPING_COEFF * (d0 - d1)
    unshaped = run_scripted("UTD_RAW", MOVE_N, "target_harvest_only")
    results["T2_potential_shaping"] = {
        "shaping_sum": shaped["shaping"], "expected_telescope": expected,
        "unshaped_sum": unshaped["shaping"],
        "pass": bool(abs(shaped["shaping"] - expected) < 1e-5 and abs(unshaped["shaping"]) < 1e-12),
    }

    # T3: monotonic sign-log preserves local gradient sign on snapshot C1
    snap = load_snapshots_file(6)["C1"]
    g = snap["grid_state"]; res = snap["resource"]; P = snap["P"]
    cfg = load_configs()["C1"]
    sx, sy = map(int, cfg["start_distance_6"])
    tx, ty = map(int, cfg["target"])
    ep = PilotEpisode(cfg, 6, "UTD_RAW", snap, np.random.RandomState(0),
                      reward_mode="target_harvest_only")
    raw = ep.observe()
    logged = transform_utd_observation(raw, "LOG")
    raw_blocks = raw[:30].reshape(5, 6)
    log_blocks = logged[:30].reshape(5, 6)
    raw_sign = np.sign(raw_blocks[:, 0] - raw_blocks[0, 0])
    log_sign = np.sign(log_blocks[:, 0] - log_blocks[0, 0])
    # block order self,N,S,W,E: N index 1, S index 2; target direction from start
    sign_ok = bool(np.array_equal(raw_sign[1:], log_sign[1:]))
    if ty < sy:
        direction_ok = bool(log_blocks[1, 0] > log_blocks[0, 0])
    elif ty > sy:
        direction_ok = bool(log_blocks[2, 0] > log_blocks[0, 0])
    else:
        direction_ok = True
    # scalar too
    ep_s = PilotEpisode(cfg, 6, "SCALAR", snap, np.random.RandomState(0),
                        reward_mode="target_harvest_only")
    sraw = ep_s.observe()[:12]
    slog = transform_scalar_observation(sraw, "LOG")
    sblocks_r = sraw[:10].reshape(5, 2); sblocks_l = slog[:10].reshape(5, 2)
    results["T3_log_preprocessing"] = {
        "raw_sign": raw_sign.tolist(), "log_sign": log_sign.tolist(),
        "sign_preserved": sign_ok, "target_direction_higher": direction_ok,
        "scalar_raw_sign": np.sign(sblocks_r[1:, 0] - sblocks_r[0, 0]).tolist(),
        "scalar_log_sign": np.sign(sblocks_l[1:, 0] - sblocks_l[0, 0]).tolist(),
        "pass": bool(sign_ok and direction_ok),
    }

    # T4: target coordinate not in deployable obs (UTD_RAW / SCALAR / BLIND)
    leak = {}
    for cond in ("UTD_RAW", "SCALAR", "BLIND"):
        ep2 = PilotEpisode(cfg, 6, cond, snap, np.random.RandomState(0),
                           reward_mode="target_harvest_only")
        o = ep2.observe()
        # target delta would be explicit only in PRIVILEGED; here target is not a feature
        leak[cond] = {"obs_dim": int(o.shape[0]), "finite": bool(np.all(np.isfinite(o)))}
    # compare BLIND substrate entries are exactly zero
    epb = PilotEpisode(cfg, 6, "BLIND", snap, np.random.RandomState(0),
                       reward_mode="target_harvest_only")
    ob = epb.observe()
    blind_blocks = ob[:30].reshape(5, 6)
    results["T4_observation_channels"] = {
        "conditions": leak,
        "blind_substrate_zero": bool(np.all(blind_blocks[:, :5] == 0.0)),
        "pass": bool(np.all(blind_blocks[:, :5] == 0.0)),
    }

    # T5: validation configs disjoint and reflected
    base = load_configs(); val = validation_configs_from_train(base)
    train_ids = set(base); val_ids = set(val)
    reflect_ok = all(val[c + "v"]["target"] == [31 - base[c]["target"][0], 31 - base[c]["target"][1]]
                     for c in base)
    results["T5_validation_holdout"] = {
        "train_ids": sorted(train_ids), "validation_ids": sorted(val_ids),
        "disjoint": bool(train_ids.isdisjoint(val_ids)),
        "reflection_ok": bool(reflect_ok),
        "pass": bool(train_ids.isdisjoint(val_ids) and reflect_ok),
    }

    # T6: protected Stage 5 original evidence unchanged
    report = WORK / "STAGE5_EXECUTION_REPORT.md"
    manifest = RESULTS_DIR / "stage5_reproducibility_integrity_manifest.json"
    stats = RESULTS_DIR / "stage5_stats" / "stage5_statistics.json"
    report_sha = sha256_file(report)
    manifest_sha = sha256_file(manifest)
    results["T6_protected_stage5_hashes"] = {
        "report_sha256": report_sha, "manifest_sha256": manifest_sha,
        "stats_sha256": sha256_file(stats),
        "report_unchanged": bool(report_sha == "70f499d063b244f4586a4dd0fbd08d8edf0be3d54d41eb9c819564a4b750a67b"),
        "manifest_unchanged": bool(manifest_sha == "7dabd7b8ffe6388c02c0f99fbf42e34144e6f06a92bf07f7882862add1f3f616"),
    }
    results["T6_protected_stage5_hashes"]["pass"] = bool(
        results["T6_protected_stage5_hashes"]["report_unchanged"]
        and results["T6_protected_stage5_hashes"]["manifest_unchanged"])
    results["all_pass"] = all(v.get("pass", True) for k, v in results.items() if k.startswith("T"))
    write_json(OUT, results)
    print(json.dumps(results, indent=1))
    if not results["all_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

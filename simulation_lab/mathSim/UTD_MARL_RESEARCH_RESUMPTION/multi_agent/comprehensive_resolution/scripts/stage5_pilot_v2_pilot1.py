"""Pilot 1 - functional isolation of corrected observation/reward interface.

Scripted (non-learned) policies test whether:
  - corrected preprocessing exposes target-directed local gradient (UTD_RAW, SCALAR)
  - target-only harvest reward changes incentives vs local harvesting
  - privileged oracle reaches target and earns target exploitation reward
  - BLIND / random scramble lack target direction; fixed scramble is a relabeling
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

WORK = Path(__file__).resolve().parent.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import write_json
from preflight.scalar_observation_wrapper import (
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_W, MOVE_E,
    transform_scalar_observation, transform_utd_observation,
)
from stage5.env_wrapper import load_configs, load_snapshots_file, SCRAMBLE_PERM
from stage5_pilot_v2.config import PILOT_ROOT
from stage5_pilot_v2.env_v2 import PilotEpisode

NEIGH_ACTIONS = (MOVE_N, MOVE_S, MOVE_W, MOVE_E)


def gradient_action(obs: np.ndarray, kind: str, eps: float = 1e-9) -> int:
    if kind == "utd":
        blocks = obs[:30].reshape(5, 6)
        vals = blocks[:, 0].astype(np.float64)  # field A
    elif kind == "scalar":
        blocks = obs[:10].reshape(5, 2)
        vals = blocks[:, 0].astype(np.float64)  # P
    else:
        raise ValueError(kind)
    diffs = vals[1:] - vals[0]
    best = int(np.argmax(diffs))
    if float(diffs[best]) > eps:
        return NEIGH_ACTIONS[best]
    return REST


def unpermute_fixed_scramble(obs: np.ndarray) -> np.ndarray:
    o = np.asarray(obs, dtype=np.float32).copy()
    blocks = o[:30].reshape(5, 6).copy()
    inv = np.argsort(np.array(SCRAMBLE_PERM))
    # out[b] = in[perm[b]]  -> in[j] = out[inv[j]]
    in_blocks = blocks[inv]
    out = o.copy(); out[:30] = in_blocks.reshape(-1)
    return out


def run_episode(condition: str, policy: str, cid: str, reward_mode: str,
                distance: int = 6) -> dict:
    configs = load_configs()
    c = configs[cid]
    snap = load_snapshots_file(distance)[cid]
    rng = np.random.RandomState(12345)
    ep = PilotEpisode(c, distance, condition, snap, rng, reward_mode=reward_mode)
    target = tuple(map(int, c["target"]))
    harvest_count = 0
    total_obj = total_orig = harvest_cred = harvest_orig = recovery = survival = 0.0
    harvest_at_target = harvest_away = 0.0
    harvest_at_target_steps = at_target_steps = harvest_steps = 0
    discovered = False; first_disc = first_arrival = first_elig = None
    moves = toward = away = 0
    prev = tuple(int(x) for x in ep.env.pos[1])
    for h in range(800):
        pos = tuple(int(x) for x in ep.env.pos[1])
        raw = ep.observe()
        if policy == "harvest_in_place":
            a = HARVEST
        elif policy == "rest_in_place":
            a = REST
        elif policy == "random_walk":
            a = int(rng.choice([HARVEST, REST, MOVE_N, MOVE_S, MOVE_W, MOVE_E]))
        elif policy in ("gradient_rest", "gradient_rest_unpermute"):
            if condition == "UTD_RAW":
                o = transform_utd_observation(raw, "LOG")
                a = gradient_action(o, "utd")
            elif condition == "SCALAR":
                o12 = transform_scalar_observation(raw[:12], "LOG")
                a = gradient_action(o12, "scalar")
            elif condition == "SCRAMBLED" and policy == "gradient_rest_unpermute":
                o = unpermute_fixed_scramble(raw)
                o = transform_utd_observation(o, "LOG")
                a = gradient_action(o, "utd")
            elif condition == "SCRAMBLED":
                o = transform_utd_observation(raw, "LOG")
                a = gradient_action(o, "utd")
            elif condition == "BLIND":
                a = REST
            else:
                a = REST
        elif policy in ("oracle_rest", "oracle_harvest_k250"):
            if pos != target:
                x, y = pos; tx, ty = target
                if x < tx: a = MOVE_E
                elif x > tx: a = MOVE_W
                elif y < ty: a = MOVE_S
                elif y > ty: a = MOVE_N
                else: a = REST
            else:
                if policy == "oracle_rest":
                    a = REST
                else:
                    a = HARVEST if harvest_count < 250 else REST
        else:
            raise ValueError(policy)
        r, info = ep.step(int(a))
        rec = info["record"]
        total_obj += r; total_orig += info["reward_original"]
        harvest_cred += info["harvest_credited"]; harvest_orig += info["harvest_original"]
        recovery += rec["recovery"]; survival += rec["survival"]
        post = tuple(int(x) for x in info["post_pos_r"])
        if a == HARVEST:
            harvest_steps += 1; harvest_count += 1
            if info["at_target"]: harvest_at_target_steps += 1; harvest_at_target += info["harvest_credited"]
            else: harvest_away += info["harvest_original"]
        if info["at_target"]:
            at_target_steps += 1
            if first_arrival is None: first_arrival = h + 1
            if info["target_usable"] and not discovered:
                discovered = True; first_disc = h + 1
        if info["target_usable"] and first_elig is None:
            first_elig = h + 1
        if post != pos:
            moves += 1
            dprev = abs(pos[0] - target[0]) + abs(pos[1] - target[1])
            dpost = abs(post[0] - target[0]) + abs(post[1] - target[1])
            if dpost < dprev: toward += 1
            elif dpost > dprev: away += 1
    return {
        "condition": condition, "policy": policy, "config": cid,
        "reward_mode": reward_mode, "distance": int(distance),
        "reward_objective": total_obj, "reward_original": total_orig,
        "harvest_credited": harvest_cred, "harvest_original": harvest_orig,
        "recovery_reward": recovery, "survival_reward": survival,
        "harvest_at_target_reward": harvest_at_target,
        "harvest_away_original_reward": harvest_away,
        "harvest_steps": harvest_steps,
        "harvest_at_target_steps": harvest_at_target_steps,
        "at_target_steps": at_target_steps,
        "discovered": discovered, "first_discovery_step": first_disc,
        "first_arrival_step": first_arrival, "first_eligible_step": first_elig,
        "moves_effective": moves, "moves_toward": toward, "moves_away": away,
    }


def _run_task(t):
    return run_episode(*t)


def main():
    rows = []
    specs = [
        ("UTD_RAW", "gradient_rest"),
        ("SCALAR", "gradient_rest"),
        ("BLIND", "gradient_rest"),
        ("SCRAMBLED", "gradient_rest"),
        ("SCRAMBLED", "gradient_rest_unpermute"),
        ("SCRAMBLED_RANDOM", "gradient_rest"),
        ("UTD_RAW", "harvest_in_place"),
        ("UTD_RAW", "rest_in_place"),
        ("UTD_RAW", "random_walk"),
        ("PRIVILEGED", "oracle_rest"),
        ("PRIVILEGED", "oracle_harvest_k250"),
    ]
    tasks = []
    for condition, policy in specs:
        for reward_mode in ("original", "target_harvest_only"):
            for cid in sorted(load_configs()):
                tasks.append((condition, policy, cid, reward_mode))
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(_run_task, t) for t in tasks]
        rows = [f.result() for f in futs]
    agg = {}
    for r in rows:
        key = f"{r['condition']}|{r['policy']}|{r['reward_mode']}"
        agg.setdefault(key, []).append(r)
    summary = {}
    for key, rs in agg.items():
        summary[key] = {
            "n": len(rs),
            "reward_objective": float(np.mean([x["reward_objective"] for x in rs])),
            "reward_original": float(np.mean([x["reward_original"] for x in rs])),
            "harvest_credited": float(np.mean([x["harvest_credited"] for x in rs])),
            "harvest_original": float(np.mean([x["harvest_original"] for x in rs])),
            "recovery_reward": float(np.mean([x["recovery_reward"] for x in rs])),
            "harvest_at_target_reward": float(np.mean([x["harvest_at_target_reward"] for x in rs])),
            "harvest_away_original_reward": float(np.mean([x["harvest_away_original_reward"] for x in rs])),
            "harvest_at_target_steps": float(np.mean([x["harvest_at_target_steps"] for x in rs])),
            "at_target_steps": float(np.mean([x["at_target_steps"] for x in rs])),
            "discovery_rate": float(np.mean([x["discovered"] for x in rs])),
            "mean_first_discovery_step": (float(np.mean([x["first_discovery_step"] for x in rs if x["first_discovery_step"] is not None]))
                                          if any(x["first_discovery_step"] is not None for x in rs) else None),
            "moves_toward": float(np.mean([x["moves_toward"] for x in rs])),
            "moves_away": float(np.mean([x["moves_away"] for x in rs])),
        }
    out = {
        "artifact": "STAGE5_PILOT_V2_PILOT1_FUNCTIONAL_ISOLATION",
        "version": "2.0",
        "rows": rows,
        "summary": summary,
    }
    write_json(PILOT_ROOT / "pilot1_functional_isolation.json", out)
    for k in sorted(summary):
        s = summary[k]
        print(f"{k}: obj={s['reward_objective']:.2f} orig={s['reward_original']:.2f} "
              f"hcred={s['harvest_credited']:.2f} rec={s['recovery_reward']:.2f} "
              f"disc={s['discovery_rate']:.2f} at_t={s['at_target_steps']:.1f} "
              f"hat_steps={s['harvest_at_target_steps']:.1f} toward={s['moves_toward']:.1f} away={s['moves_away']:.1f}")


if __name__ == "__main__":
    main()

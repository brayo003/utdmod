"""
stage2b_d_audit.py -- Stage 2b-D targeted design audit + task validation.

READ-ONLY with respect to the frozen sources (`java_faithful_substrate.py`, `faithful_marl_env.py`)
and to all archived Stage 2b-B / 2b-C artifacts. This script only *measures* properties of the
existing harness; it trains nothing against the spatial task, changes no coefficient, and writes to
a new file `stage2b_d_audit.json`.

Parts:
  1. Observation pipeline map -- exactly which features reach each arm (A/B/C/D) and whether a
     positional shortcut survives the masking.
  2. Memory detectability -- the observation "information footprint" of the patch: the set of cells
     from which the local (self + 4 neighbours) observation carries a recovery-eligible memory
     signal, and the horizon at which it vanishes.
  3. PPO training pipeline -- static facts (update frequency, minibatch coverage, greedy-only eval)
     plus two runtime checks: fixed-action replay determinism, and a 5-context bandit learnability
     probe of the unmodified PPO implementation.
  4. Randomized-location opportunity window -- blind-walk discovery versus start distance, for
     calibrating the Stage 2b-D Gate-2 start distribution.

Usage:  python3 stage2b_d_audit.py
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import json
import sys
import time

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import stage2b_b_ppo as B  # validated, unmodified implementation

OUT = os.path.join(HERE, "stage2b_d_audit.json")
W, H = B.GRID
CENTER = B.CENTER
M_REC = B.M_REC          # 0.1  (recovery eligibility memory threshold)
A_LOW = B.A_LOW          # 0.01 (recovery eligibility activation threshold)
REC_COEF = B.RECOVERY_COEF

# observation layout (from faithful_marl_env._obs_single): self(6), N(6), S(6), W(6), E(6), pos(2)
BLOCK_NAMES = ["self", "N", "S", "W", "E"]
FIELD_NAMES = ["A", "M", "D", "B", "S", "res"]
POS_IDX = [30, 31]


def _write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
    os.replace(tmp, path)


# ----------------------------------------------------------------------------- Part 1
def part1_observation_map(snap):
    """Dump the observation vector of every arm at one start; map feature presence."""
    start = B.TRAIN_STARTS[0]
    out = {"start": list(start), "layout": {
        "blocks": BLOCK_NAMES, "fields_per_block": FIELD_NAMES,
        "pos_indices": POS_IDX, "obs_dim": 32}, "arms": {}}
    presence = {}
    for arm in B.ARMS:
        env = B.make_kind_env(arm, 0)
        obs = B.restore_episode(env, snap, start, 0, 900)
        v = np.asarray(obs[1], dtype=np.float64)
        blocks = v[:30].reshape(5, 6)
        # per-field "present" = nonzero somewhere in that block
        field_present = {FIELD_NAMES[k]: bool(np.any(blocks[:, k] != 0.0)) for k in range(6)}
        pos_present = bool(np.any(v[POS_IDX] != 0.0))
        presence[arm] = {"field_present": field_present, "pos_present": pos_present,
                         "pos_value": [float(v[30]), float(v[31])]}
        out["arms"][arm] = {"obs_self_block": [round(float(x), 6) for x in blocks[0]],
                            "nonzero_fields": [FIELD_NAMES[k] for k in range(6)
                                               if field_present[FIELD_NAMES[k]]],
                            "pos_present": pos_present}
    # positional-shortcut verdict: position is present in *every* arm
    pos_all = all(presence[a]["pos_present"] for a in B.ARMS)
    out["position_present_in_all_arms"] = bool(pos_all)
    out["positional_shortcut"] = bool(pos_all)
    out["comment"] = ("Every arm (A resource_only, B full, C sham, D m_ablation) retains the "
                      "normalised absolute position vector (idx 30-31). With a fixed patch and "
                      "fixed starts, position alone can identify the target; position can therefore "
                      "explain behaviour the experiment intends to attribute to memory.")
    return out


# ----------------------------------------------------------------------------- Part 2
def _field_from_snap(snap, attr):
    return np.array([[float(getattr(snap["states"][(x, y)], attr)) for x in range(W)]
                     for y in range(H)], dtype=np.float64)


def part2_detectability(snap):
    """Observation information footprint of the patch under the frozen snapshot."""
    M = _field_from_snap(snap, "memory")
    A = _field_from_snap(snap, "activation")

    # cells a standing agent can "see": itself + 4 von-Neumann neighbours
    local_maxM = M.copy()
    local_maxM[:-1, :] = np.maximum(local_maxM[:-1, :], M[1:, :])
    local_maxM[1:, :] = np.maximum(local_maxM[1:, :], M[:-1, :])
    local_maxM[:, :-1] = np.maximum(local_maxM[:, :-1], M[:, 1:])
    local_maxM[:, 1:] = np.maximum(local_maxM[:, 1:], M[:, :-1])

    cx, cy = CENTER
    ys, xs = np.mgrid[0:H, 0:W]
    manh = np.abs(xs - cx) + np.abs(ys - cy)
    cheb = np.maximum(np.abs(xs - cx), np.abs(ys - cy))

    detectable = local_maxM >= M_REC
    # cells from which an agent's observation shows a recovery-eligible memory signal
    visible_signal = detectable
    d_manh = manh[visible_signal]
    d_cheb = cheb[visible_signal]

    # radial memory profile along +x at y=center and along the diagonal
    ray_x = [float(M[cy, cx + k]) for k in range(0, 12) if cx + k < W]
    diag = [float(M[cy + k, cx + k]) for k in range(0, 12) if cx + k < W and cy + k < H]

    # eligible cells: A<A_LOW and M>M_REC
    eligible = (A < A_LOW) & (M > M_REC)
    out = {
        "patch_center": list(CENTER),
        "m_rec": M_REC, "a_low": A_LOW,
        "max_memory_in_field": float(M.max()),
        "memory_at_center": float(M[cy, cx]),
        "ray_+x_memory": ray_x,
        "diag_memory": diag,
        "comment": ("The observation is local (self + 4 von-Neumann neighbours = Chebyshev radius "
                    "1). An agent can only read the recovery-eligible memory signal once it is "
                    "within ~1 cell of an eligible cell."),
        "n_eligible_cells": int(eligible.sum()),
        "observable_signal_footprint": {
            "n_cells": int(visible_signal.sum()),
            "max_manhattan_from_center": int(d_manh.max()) if d_manh.size else None,
            "max_chebyshev_from_center": int(d_cheb.max()) if d_cheb.size else None,
        },
    }
    # For each integer start distance d, does the agent (placed at Manhattan distance d on the +x
    # ray) observe any eligible memory? This is the "information-access" horizon for a start ring.
    ring = []
    for d in range(0, 14):
        x = min(W - 1, cx + d)
        y = cy
        local = M[y, x]
        for dy, dx in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < H and 0 <= nx < W:
                local = max(local, M[ny, nx])
        ring.append({"manhattan_d": d, "local_max_memory": round(float(local), 5),
                     "observable_eligible_signal": bool(local >= M_REC)})
    out["start_ring_observability"] = ring
    first_invisible = next((r["manhattan_d"] for r in ring
                            if not r["observable_eligible_signal"]), None)
    out["signal_horizon_manhattan"] = first_invisible
    return out


# ----------------------------------------------------------------------------- Part 3
def part3_ppo_pipeline():
    """Static facts + replay determinism + 5-context bandit learnability."""
    static = {
        "train_eps": B.TRAIN_EPS, "steps_per_episode": B.STEPS,
        "updates_per_episode": 1,
        "update_call": "policy.update(buf, epochs=4, mini_batch_size=128)",
        "minibatches_per_epoch": B.STEPS // 128,                 # 6
        "gradient_updates_per_episode": (B.STEPS // 128) * 4,    # 24
        "gradient_updates_total": (B.STEPS // 128) * 4 * B.TRAIN_EPS,
        "transitions_dropped_per_epoch": B.STEPS - (B.STEPS // 128) * 128,  # 32 of 800
        "eval_policy": "greedy argmax only (no sampled-policy evaluation)",
        "obs_dim": 32, "n_actions": 5, "action_map": B.ACT_MAP,
        "ppo_kwargs": B.PPO_KW,
    }

    # --- replay determinism: identical fixed-action rollout across two env constructions ---
    snap, snap_h = B.build_snapshot()
    start = B.TRAIN_STARTS[0]
    acts = [1, 2, 3, 4, 2, 1, 0, 3, 4, 1, 2, 0, 3, 1, 4, 2, 0, 1, 3, 2] * 10  # 200 steps
    hashes = []
    for _ in range(2):
        env = B.make_kind_env("B", 0)
        B.restore_episode(env, snap, start, 0, 901)
        for a5 in acts:
            env.step([B.REST, B.ACT_MAP[a5]])
        hashes.append(B._env_state_hash(env))
    replay = {"n_steps": len(acts), "state_hashes": hashes,
              "deterministic": bool(hashes[0] == hashes[1])}

    # --- 5-context bandit learnability of the unmodified PPOAgent ---
    best = {0: 2, 1: 0, 2: 4, 3: 1, 4: 3}   # best action per context
    policy = B.make_policy(0)
    rng = np.random.default_rng(12345)
    curve = []
    rounds = 80
    for rnd in range(rounds):
        buf = B.RolloutBuffer(32, 5, 256, gamma=0.99, lam=0.95, estimator="one_step_td")
        for _ in range(256):
            ctx = int(rng.integers(0, 5))
            oh = np.zeros(32, dtype=np.float32)
            oh[ctx] = 1.0
            a, logp = policy.select_action(oh)
            val = float(policy.critic(oh).reshape(-1)[0].item())
            r = 1.0 if a == best[ctx] else 0.0
            buf.add(oh, a, logp, r, val, done=True, agent_id=0, episode_id=rnd)
        policy.update(buf, epochs=4, mini_batch_size=64)
        if rnd in (0, 4, 9, 19, 39, 79):
            acc = 0
            for ctx in range(5):
                oh = np.zeros(32, dtype=np.float32)
                oh[ctx] = 1.0
                with torch.no_grad():
                    a = int(torch.argmax(policy.actor(oh)).item())
                acc += int(a == best[ctx])
            curve.append({"round": rnd, "greedy_accuracy": acc / 5.0})
    final_acc = curve[-1]["greedy_accuracy"]
    bandit = {"contexts": 5, "best_action": best, "rounds": rounds,
              "accuracy_curve": curve, "final_greedy_accuracy": final_acc,
              "learned": bool(final_acc >= 0.8)}

    return {"static": static, "replay_determinism": replay, "bandit_learnability": bandit}


# ----------------------------------------------------------------------------- Part 4
def part4_opportunity_window(snap):
    """Blind-walk discovery versus start distance (the information-gathering feasibility map)."""
    As, Ms = B.precompute_fields(snap)
    cx, cy = CENTER

    def blind_discovery(start, reps=200, rng_seed=99):
        rng = np.random.default_rng(rng_seed)
        discs, recs = [], []
        for _ in range(reps):
            pos = tuple(start)
            disc = None
            rec = 0.0
            for s in range(B.STEPS):
                act = [B.REST, B.MOVE_N, B.MOVE_S, B.MOVE_E, B.MOVE_W][int(rng.integers(0, 5))]
                pos = B.apply_move(pos, act)
                A = As[s + 1]
                M = Ms[s + 1]
                x, y = pos
                if A[y, x] < A_LOW and M[y, x] > M_REC:
                    rec += REC_COEF * float(M[y, x])
                if disc is None and pos in B.ARM_CELLS:
                    disc = s + 1
            discs.append(1 if disc is not None else 0)
            recs.append(rec)
        return float(np.mean(discs)), float(np.mean(recs))

    rows = []
    for d in (2, 4, 6, 8, 10, 12):
        start = (min(W - 2, cx + d), cy)
        dr, rc = blind_discovery(start)
        rows.append({"start": list(start), "manhattan_d": d,
                     "blind_discovery_rate": dr, "blind_recovery_mean": rc})
    return {"steps": B.STEPS, "reps": 200, "rows": rows,
            "comment": ("Blind random-walk discovery probability as a function of start distance "
                        "on the fixed-centre snapshot. Combined with the Part-2 signal horizon, "
                        "this brackets the start distances at which a randomized-patch task is "
                        "learnable rather than information-starved.")}


def main():
    t0 = time.time()
    activate = B.activate
    activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    snap, snap_h = B.build_snapshot()
    payload = {"stage": "2b-D-audit", "snapshot_hash": snap_h}
    payload["part1_observation_pipeline"] = part1_observation_map(snap)
    payload["part2_memory_detectability"] = part2_detectability(snap)
    payload["part3_ppo_pipeline"] = part3_ppo_pipeline()
    payload["part4_opportunity_window"] = part4_opportunity_window(snap)
    payload["wall_seconds"] = round(time.time() - t0, 2)
    _write_json(OUT, payload)

    print(json.dumps(payload["part1_observation_pipeline"], indent=2))
    print(json.dumps(payload["part2_memory_detectability"], indent=2))
    print(json.dumps(payload["part3_ppo_pipeline"], indent=2))
    print(json.dumps(payload["part4_opportunity_window"], indent=2))
    print(f"[stage2b-d-audit] -> {OUT} ({payload['wall_seconds']}s)")


if __name__ == "__main__":
    main()

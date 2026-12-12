"""
stage2b_d_gate2_common.py
=========================

Shared, READ-ONLY primitives for the Stage 2b-D **Gate 2** randomized-location campaign
(preregistration amendment Rev 4, §10). Imports the registered harness ``stage2b_b_ppo``
UNMODIFIED and defines only what §10 registers:

  * the frozen train / held-out centre set and the even/odd offset sets (§10.2–§10.4);
  * the deterministic, arm-coupled, resumable per-episode geometry schedule (§10.5–§10.6);
  * a randomized-centre snapshot translation + episode restore (§10.2);
  * a Gate-2 episode loop that mirrors ``stage2b_b_ppo.run_episode`` exactly, except that the
    patch centre is drawn (not fixed) and discovery is measured on the centre-relative cells.

No substrate equation, coefficient, reward, observation, action, hyperparameter, seed, geometry
value or episode budget is defined or changed here beyond §10.
"""
from __future__ import annotations

import hashlib
import os
import sys

import numpy as np
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import stage2b_b_ppo as B          # noqa: E402  registered harness, imported UNMODIFIED

# ---------------------------------------------------------------- §10.2 frozen centres
CENTRES = [(16, 16), (12, 13), (20, 14), (13, 20), (19, 19)]     # Stage 2b-D-A validated set
TRAIN_CENTRES = [(16, 16), (12, 13), (20, 14), (13, 20)]         # §10.4  4 training centres
HOLDOUT_CENTRE = (19, 19)                                        # §10.4  1 held-out centre
R_WINDOW = 7                                                     # §10.2

# ---------------------------------------------------------------- §10.3 offset sets
D4_EVEN = [(4, 0), (0, 4), (-4, 0), (0, -4), (2, 2), (2, -2), (-2, 2), (-2, -2)]        # training
D4_ODD = [(3, 1), (1, 3), (-1, 3), (-3, 1), (-3, -1), (-1, -3), (1, -3), (3, -1)]       # held-out

# ---------------------------------------------------------------- §10.5 schedule constants
CENTRE_BASE = 700000            # distinct from ACTION/SHAM/NP/EVAL/POLICY_INIT bases
TARGET_EPS = 500                # §10: registered episode budget (>= 500 floor)
SEEDS = [0, 1, 2, 3, 4, 5]      # §10.7: n = 6
EVAL_BASE = 600000              # reuse the Gate-1 eval RNG base
CURVE_EPS = (16, 64, 128, 256, 500)


def _clamp(v, lo, hi):
    return max(lo, min(hi, int(v)))


def start_for(centre, offset):
    """Start cell (agent 1) = clamp(centre + offset) per axis."""
    return (_clamp(centre[0] + offset[0], 0, B.W - 1),
            _clamp(centre[1] + offset[1], 0, B.H - 1))


def patch_cells(centre):
    """Centre-relative recovery-eligible neighbour cells P(centre) (§10.8)."""
    cx, cy = centre
    return {(cx, cy - 1), (cx, cy + 1), (cx - 1, cy), (cx + 1, cy)}


# ---------------------------------------------------------------- §10.5 geometry schedule
def training_pool():
    """G = T x D4_EVEN, in a fixed deterministic order."""
    return [(c, o) for c in TRAIN_CENTRES for o in D4_EVEN]


def geometry_for(seed, e):
    """Deterministic, balanced, arm-independent geometry for training episode ``e`` (§10.5).

    Pure function of (seed, e): blocks of |G| episodes are a fresh permutation of the pool, so
    each geometry appears exactly once per block, order randomized, and the mapping is
    reconstructible from (seed, episodes_done) on resume with no extra checkpoint state.
    """
    pool = training_pool()
    L = len(pool)
    b = int(e) // L
    k = int(e) % L
    perm = np.random.default_rng([CENTRE_BASE, int(seed), b]).permutation(L)
    return pool[int(perm[k])]


def eval_sets():
    """Two-tier held-out evaluation sets (§10.8)."""
    e_prim = [(c, o) for c in TRAIN_CENTRES for o in D4_ODD]     # 32 geometries
    e_gen = [(HOLDOUT_CENTRE, o) for o in D4_EVEN]               # 8 geometries
    return e_prim, e_gen


# ---------------------------------------------------------------- §10.2 randomized-centre restore
def translate_snapshot(snap, centre):
    """Return a snapshot with the localized patch window moved from CENTER to ``centre``."""
    cx, cy = centre
    ox, oy = B.CENTER
    base = snap["states"][(0, 0)]
    states = {p: base.copy() for p in [(x, y) for x in range(B.W) for y in range(B.H)]}
    resource = np.full((B.H, B.W), float(snap["resource"][0, 0]), dtype=np.float64)
    for dy in range(-R_WINDOW, R_WINDOW + 1):
        for dx in range(-R_WINDOW, R_WINDOW + 1):
            sx, sy = ox + dx, oy + dy
            tx, ty = cx + dx, cy + dy
            if 0 <= sx < B.W and 0 <= sy < B.H and 0 <= tx < B.W and 0 <= ty < B.H:
                states[(tx, ty)] = snap["states"][(sx, sy)].copy()
                resource[ty, tx] = snap["resource"][sy, sx]
    return {"states": states, "resource": resource}


def build_snap_cache(snap):
    """Translate the base snapshot to every frozen centre once."""
    return {c: translate_snapshot(snap, c) for c in CENTRES}


def restore_at(env, snap2, centre, start, seed, ep_key, rng_base=None):
    """Deterministic env reset + translated-snapshot restore + position set + torch seed.

    Mirrors ``stage2b_b_ppo.restore_episode`` except that the farm (agent 0) is placed at the
    drawn ``centre`` (agent 1 at ``start``) and the grid/resource come from the translated
    snapshot. ``rng_base`` defaults to the registered ACTION_BASE (training); evaluation passes
    EVAL_BASE.
    """
    rb = B.ACTION_BASE if rng_base is None else int(rng_base)
    env.reset()
    env.grid = B.AccelGrid.from_states(
        env.grid.coords, env.grid.p, {p: st.copy() for p, st in snap2["states"].items()})
    env.resource = snap2["resource"].copy()
    env.pos = [tuple(centre), tuple(start)]
    env.t = 0
    env.last_records = []
    torch.manual_seed(rb + 10_000 * int(seed) + int(ep_key))
    return env._obs_all()


# ---------------------------------------------------------------- §10.8 episode loop
def run_episode_g2(env, policy, snap2, centre, start, seed, ep_key, mode, rng_base=None):
    """Gate-2 episode loop (mirror of ``stage2b_b_ppo.run_episode``).

    ``mode`` in {"train", "sampled", "greedy"}: train = sample + buffer; sampled = sample, no
    buffer (primary eval); greedy = argmax (secondary eval). Discovery is measured on the
    centre-relative cells ``P(centre)``.
    """
    assert mode in ("train", "sampled", "greedy"), mode
    obs = restore_at(env, snap2, centre, start, seed, ep_key, rng_base=rng_base)
    init_hash = B._env_state_hash(env)
    buf = (B.RolloutBuffer(32, 5, B.STEPS, gamma=0.99, lam=0.95, estimator="gae")
           if mode == "train" else None)

    cells = patch_cells(centre)
    rec = 0.0
    elig = 0
    patch_steps = 0
    disc = None
    a_counts = np.zeros(5, dtype=np.int64)
    ent_sum = 0.0
    ent_n = 0
    harvest_used = 0

    for t in range(B.STEPS):
        with torch.no_grad():
            logits = policy.actor(obs[1])
            ent = float(torch.distributions.Categorical(logits=logits).entropy())
            if mode == "greedy":
                a5 = int(torch.argmax(logits).item())
                logp = 0.0
                val = 0.0
            else:
                a5, logp = policy.select_action(obs[1])
                val = float(policy.critic(obs[1]).reshape(-1)[0].item())
        prev = obs
        env_act = [B.REST, B.ACT_MAP[a5]]
        if env_act[0] == B.HARVEST or env_act[1] == B.HARVEST:
            harvest_used += 1
        obs, rews, dones, _ = env.step(env_act)
        a_counts[a5] += 1
        ent_sum += ent
        ent_n += 1

        rec1 = [r for r in env.last_records if r["agent"] == 1][0]
        rec += float(rec1["recovery"])
        elig += int(rec1["recovery_eligible"])
        pos = env.pos[1]
        if pos in cells:
            patch_steps += 1
            if disc is None:
                disc = t + 1

        if buf is not None:
            buf.add(prev[1], a5, logp, float(rews[1]), val,
                    done=False, truncated=bool(dones[1]), agent_id=1, episode_id=ep_key)

    out = {
        "centre": [int(centre[0]), int(centre[1])],
        "start": [int(start[0]), int(start[1])],
        "steps": B.STEPS,
        "recovery": rec,
        "eligible_steps": int(elig),
        "steps_on_patch": int(patch_steps),
        "occupancy_ratio": (float(elig) / patch_steps) if patch_steps > 0 else 0.0,
        "discovered": disc is not None,
        "time_to_discovery": disc,
        "action_counts": a_counts.tolist(),
        "entropy_mean": (ent_sum / ent_n) if ent_n else 0.0,
        "harvest_used": int(harvest_used),
        "initial_hash": init_hash,
        "final_state_hash": B._env_state_hash(env),
        "final_resource_hash": B._resource_hash(env),
    }
    return out, buf


def summarize(records):
    """Aggregate Gate-2 eval records (recovery / discovery / entropy / action dist)."""
    if not records:
        return None
    acts = np.sum([np.asarray(e["action_counts"]) for e in records], axis=0).astype(float)
    tot = acts.sum()
    return {
        "n": len(records),
        "recovery_mean": float(np.mean([e["recovery"] for e in records])),
        "recovery_per_geom": [e["recovery"] for e in records],
        "discovery_rate": float(np.mean([1.0 if e["discovered"] else 0.0 for e in records])),
        "discovery_by_geom": [bool(e["discovered"]) for e in records],
        "eligible_mean": float(np.mean([e["eligible_steps"] for e in records])),
        "patch_mean": float(np.mean([e["steps_on_patch"] for e in records])),
        "occupancy_ratio_mean": float(np.mean([e["occupancy_ratio"] for e in records])),
        "entropy_mean": float(np.mean([e["entropy_mean"] for e in records])),
        "action_dist": (acts / tot).tolist() if tot > 0 else None,
        "harvest_used_total": int(sum(e["harvest_used"] for e in records)),
    }


def runner_sha16():
    """SHA-256 (16 hex) of this module's source, for run metadata."""
    with open(os.path.abspath(__file__), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]

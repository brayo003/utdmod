"""
stage2b_b_ppo.py  --  Stage 2b-B: Opportunity-Validated PPO Discovery (READ-ONLY w.r.t. frozen sources).

Implements the frozen plan/preregistration:
  STAGE2B_B_IMPLEMENTATION_PLAN.md, STAGE2B_B_PREREGISTRATION.md

Design (fixed): 3 seeds {0,1,2} x 4 arms {A,B,C,D} x 16 training episodes x 800 steps;
centre (16,16); D=6; cyclic 8-compass training starts (episode e -> start e mod 8);
3 cardinal eval starts [N,E,S]; harvesting structurally disabled; 4 single-threaded workers.

Arms: A resource_only, B full, C spatially permuted sham, D m_ablation.

Boundaries: frozen substrate/env/reward/hyperparameters untouched; no Git; no tuning.
Execution: benchmark one arm-B run; projected = bench_B * (1 + ceil(11/4)); abort if >560 s;
hard ceiling 600 s. Atomic per-run writes; runs classified completed/failed/skipped.
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import hashlib
import json
import math
import sys
import time
import traceback

import numpy as np
import torch

RES = "/home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION"
BUNDLE = os.path.join(RES, "UTD_STAGE_C_CALIBRATION")
for _p in (os.path.join(BUNDLE, "scripts"),
           os.path.join(BUNDLE, "scripts", "MARL_LEARNING"),
           os.path.join(RES, "accelerated_backend")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from stagec_backend import activate, limit_threads  # noqa: E402
from faithful_marl_env import (  # noqa: E402
    FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
)
from stagec_env import ShamMARLEnv  # noqa: E402
from accelerated_substrate import AccelGrid, F_ACT, F_MEM  # noqa: E402
from ppo_architecture import PPOAgent, PPODiscreteActor, PPOCritic, RolloutBuffer  # noqa: E402

# ---------------------------------------------------------------- frozen config
GRID = (32, 32)
W, H = GRID
N_AGENTS = 2
IMPULSE = 0.12
YIELD = 0.1
REGEN = 0.02
FARM_DWELL = 140
COOLDOWN = 160
CENTER = (16, 16)
SEEDS = [0, 1, 2]
ARMS = ["A", "B", "C", "D"]
TRAIN_EPS = 16
STEPS = 800
EVAL_EPS = 3

A_LOW = 0.01
M_REC = 0.1
RECOVERY_COEF = 0.3

# fixed cyclic compass starts (preregistered order)
TRAIN_STARTS = [(16, 10), (20, 12), (22, 16), (20, 20),
                (16, 22), (12, 20), (10, 16), (12, 12)]
EVAL_IDX = [0, 2, 4]
EVAL_STARTS = [TRAIN_STARTS[i] for i in EVAL_IDX]

FARMER = CENTER
PATCH = [(16, 16), (16, 15), (16, 17), (15, 16), (17, 16)]
ARM_CELLS = {(16, 15), (16, 17), (15, 16), (17, 16)}

MOVE_DELTA = {MOVE_N: (0, -1), MOVE_S: (0, 1), MOVE_E: (1, 0), MOVE_W: (-1, 0)}
MOVE_ACTIONS = [MOVE_N, MOVE_S, MOVE_E, MOVE_W]
ACT_MAP = [REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W]  # 5 actions, HARVEST excluded
ARM_IDX = {a: i for i, a in enumerate(ARMS)}

POLICY_INIT_BASE = 100000
ACTION_BASE = 200000
SHAM_BASE = 300000
NP_BASE = 500000

PPO_KW = dict(lr=3e-4, gamma=0.99, lam=0.95, clip_epsilon=0.2,
              entropy_coeff=0.01, value_coeff=0.5, grad_clip=0.5)

STATE_FIELDS = ("activation", "memory", "transport", "fieldDepth", "baseline",
                "externalInput", "structuralResistance", "memoryTimerSeconds",
                "stabilityTimerSeconds", "burstEwma", "activationExposure",
                "flowExposure", "extentE")

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_DIR = os.path.join(HERE, "stage2b_b_runs")
OUT = os.path.join(HERE, "stage2b_b_ppo.json")
CEILING_S = 600.0
GATE_S = 560.0
DEADLINE_S = float(os.environ.get("STAGE2B_B_DEADLINE_S", str(CEILING_S - 5.0)))
VALIDATE_ONLY = os.environ.get("STAGE2B_B_VALIDATE_ONLY", "0") == "1"


# ---------------------------------------------------------------- helpers
def _write_json_atomic(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
    os.replace(tmp, path)


def _sha_module(module):
    h = hashlib.sha256()
    sd = module.state_dict()
    for k in sorted(sd.keys()):
        h.update(k.encode())
        h.update(sd[k].detach().cpu().numpy().tobytes())
    return h.hexdigest()[:16]


def _env_state_hash(env):
    sm = env.grid.state_matrix()
    h = hashlib.sha256()
    h.update(np.asarray(sm, dtype=np.float64).tobytes())
    h.update(np.asarray(env.resource, dtype=np.float64).tobytes())
    return h.hexdigest()[:16]


def _resource_hash(env):
    return hashlib.sha256(np.asarray(env.resource, dtype=np.float64).tobytes()).hexdigest()[:16]


def _snap_hash(snap):
    h = hashlib.sha256()
    for pos in sorted(snap["states"]):
        st = snap["states"][pos]
        for f in STATE_FIELDS:
            h.update(np.float64(getattr(st, f)).tobytes())
    h.update(np.asarray(snap["resource"], dtype=np.float64).tobytes())
    return h.hexdigest()[:16]


def make_env(seed=0, max_steps=STEPS):
    return FaithfulMARLEnv(grid_size=GRID, n_agents=N_AGENTS, max_steps=max_steps,
                           impulse_magnitude=IMPULSE, resource_regen_rate=REGEN,
                           harvest_yield=YIELD, obs_mode="full", seed=seed)


def make_kind_env(arm, seed, max_steps=STEPS):
    common = dict(grid_size=GRID, n_agents=N_AGENTS, max_steps=max_steps,
                  impulse_magnitude=IMPULSE, resource_regen_rate=REGEN,
                  harvest_yield=YIELD, seed=seed)
    if arm == "C":
        return ShamMARLEnv(sham_seed=SHAM_BASE + seed, **common)
    mode = {"A": "resource_only", "B": "full", "D": "m_ablation"}[arm]
    return FaithfulMARLEnv(obs_mode=mode, **common)


def build_snapshot():
    """Identical Stage 1b/2b-A farmer snapshot at (16,16)."""
    env = make_env(seed=0, max_steps=4000)
    env.pos = [PATCH[0], (0, 0)]
    env.t = 0
    env._obs_all()
    for cell in PATCH:
        env.pos[0] = cell
        for _ in range(FARM_DWELL):
            env.step([HARVEST, REST])
    for _ in range(COOLDOWN):
        env.step([REST, REST])
    snap = {"states": {p: st.copy() for p, st in env.grid.states.items()},
            "resource": env.resource.copy()}
    return snap, _snap_hash(snap)


def restore_episode(env, snap, start, seed, ep_key):
    env.reset()
    env.grid = AccelGrid.from_states(
        env.grid.coords, env.grid.p,
        {p: st.copy() for p, st in snap["states"].items()})
    env.resource = snap["resource"].copy()
    env.pos = [tuple(FARMER), tuple(start)]
    env.t = 0
    env.last_records = []
    torch.manual_seed(ACTION_BASE + 10_000 * int(seed) + int(ep_key))
    return env._obs_all()


def make_policy(seed):
    torch.manual_seed(POLICY_INIT_BASE + int(seed))
    actor = PPODiscreteActor(observation_dim=32, hidden_dim=64, n_actions=5)
    critic = PPOCritic(observation_dim=32, hidden_dim=64)
    return PPOAgent(actor_critic=(actor, critic), **PPO_KW)


def _l2_actor_delta(agent, init_state):
    s = 0.0
    for k, v in agent.actor.state_dict().items():
        s += float(((v.detach().cpu() - init_state[k]) ** 2).sum())
    return math.sqrt(s)


# ---------------------------------------------------------------- integrity checks
def observation_integrity(env, arm, obs):
    """Verify the arm's observation masking / sham marginals at episode start."""
    out = {"arm": arm}
    if arm == "C":
        truth = env.field_maps(permuted=False)
        sham = env.field_maps(permuted=True)
        exact = bool(all(np.array_equal(np.sort(truth[k].ravel()), np.sort(sham[k].ravel()))
                         for k in range(5)))
        fixed = 0
        for (x, y), (px, py) in env._pi.items():
            if (x, y) == (px, py):
                fixed += 1
        out["sham_marginals_exact"] = exact
        out["sham_fixed_fraction"] = fixed / (W * H)
        return out
    blocks = np.asarray(obs[1], dtype=np.float32)[:30].reshape(5, 6)
    if arm == "A":
        out["substrate_fields_zero"] = bool(np.all(blocks[:, 0:5] == 0.0))
    elif arm == "D":
        out["memory_fields_zero"] = bool(np.all(blocks[:, 1] == 0.0))
    else:
        out["full_observation"] = True
    return out


# ---------------------------------------------------------------- rollout
def run_episode(env, policy, snap, start, seed, ep_key, mode):
    obs = restore_episode(env, snap, start, seed, ep_key)
    init_hash = _env_state_hash(env)
    buf = (RolloutBuffer(32, 5, STEPS, gamma=0.99, lam=0.95, estimator="gae")
           if mode == "train" else None)

    rec = 0.0
    elig = 0
    patch_steps = 0
    disc = None
    a_counts = np.zeros(5, dtype=np.int64)
    ent_sum = 0.0
    ent_n = 0
    harvest_used = 0

    for t in range(STEPS):
        with torch.no_grad():
            logits = policy.actor(obs[1])
            ent = float(torch.distributions.Categorical(logits=logits).entropy())
            if mode == "train":
                a5, logp = policy.select_action(obs[1])
                val = float(policy.critic(obs[1]).reshape(-1)[0].item())
            else:
                a5 = int(torch.argmax(logits).item())
                logp = 0.0
                val = 0.0
        prev = obs
        if a5 == 0:  # index 0 maps to REST, never HARVEST
            pass
        env_act = [REST, ACT_MAP[a5]]
        if env_act[0] == HARVEST or env_act[1] == HARVEST:
            harvest_used += 1
        obs, rews, dones, _ = env.step(env_act)
        a_counts[a5] += 1
        ent_sum += ent
        ent_n += 1

        rec1 = [r for r in env.last_records if r["agent"] == 1][0]
        rec += float(rec1["recovery"])
        elig += int(rec1["recovery_eligible"])
        pos = env.pos[1]
        if pos in ARM_CELLS:
            patch_steps += 1
            if disc is None:
                disc = t + 1

        if buf is not None:
            buf.add(prev[1], a5, logp, float(rews[1]), val,
                    done=False, truncated=bool(dones[1]), agent_id=1, episode_id=ep_key)

    steps = STEPS
    out = {
        "start": [int(start[0]), int(start[1])],
        "steps": steps,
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
        "final_state_hash": _env_state_hash(env),
        "final_resource_hash": _resource_hash(env),
    }
    return out, buf


# ---------------------------------------------------------------- one job
def run_job(job):
    seed = int(job["seed"])
    arm = job["arm"]
    deadline = float(job["deadline"])
    run_dir = job.get("run_dir", RUN_DIR)
    expected_snap = job.get("expected_snapshot_hash")
    os.makedirs(run_dir, exist_ok=True)
    path = os.path.join(run_dir, f"{seed}_{arm}.json")
    t_job = time.time()

    result = {"seed": seed, "arm": arm, "status": "error", "error": None,
              "skipped_by_deadline": 0, "wall_seconds": 0.0,
              "snapshot_hash": None, "snapshot_hash_matches_parent": None,
              "rng": None, "integrity": None,
              "train": [], "eval": [], "initial": []}
    try:
        activate("accelerated")
        limit_threads(1)
        torch.set_num_threads(1)
        np.random.seed(NP_BASE + 10 * seed + ARM_IDX[arm])

        snap, snap_h = build_snapshot()
        result["snapshot_hash"] = snap_h
        result["snapshot_hash_matches_parent"] = (expected_snap is None or snap_h == expected_snap)
        if expected_snap is not None and snap_h != expected_snap:
            raise RuntimeError(f"snapshot hash mismatch: worker {snap_h} vs parent {expected_snap}")

        env = make_kind_env(arm, seed)
        policy = make_policy(seed)
        init_hash = _sha_module(policy.actor)
        init_hash_critic = _sha_module(policy.critic)
        init_state = {k: v.detach().cpu().clone() for k, v in policy.actor.state_dict().items()}

        first_obs = restore_episode(env, snap, TRAIN_STARTS[0], seed, 900)
        integrity = observation_integrity(env, arm, first_obs)

        result["rng"] = {
            "policy_init_seed": POLICY_INIT_BASE + seed,
            "policy_init_actor_hash": init_hash,
            "policy_init_critic_hash": init_hash_critic,
            "np_seed": NP_BASE + 10 * seed + ARM_IDX[arm],
            "action_base": ACTION_BASE + 10_000 * seed,
            "sham_seed": (SHAM_BASE + seed) if arm == "C" else None,
        }
        result["integrity"] = integrity

        skipped = 0
        # ---- initial-policy baseline (arm B only) ----
        initial = []
        if arm == "B":
            for j, start in enumerate(EVAL_STARTS):
                if time.time() > deadline:
                    skipped += EVAL_EPS - j
                    break
                r, _ = run_episode(env, policy, snap, start, seed, 500 + j, "greedy")
                r["eval_index"] = j
                initial.append(r)

        # ---- training ----
        train = []
        for e in range(TRAIN_EPS):
            if time.time() > deadline:
                skipped += TRAIN_EPS - e
                break
            start = TRAIN_STARTS[e % len(TRAIN_STARTS)]
            r, buf = run_episode(env, policy, snap, start, seed, e, "train")
            policy.update(buf, epochs=4, mini_batch_size=128)
            r["weight_delta"] = _l2_actor_delta(policy, init_state)
            r["episode"] = e
            train.append(r)

        # ---- evaluation ----
        ev = []
        for j, start in enumerate(EVAL_STARTS):
            if time.time() > deadline:
                skipped += EVAL_EPS - j
                break
            r, _ = run_episode(env, policy, snap, start, seed, 1000 + j, "greedy")
            r["eval_index"] = j
            ev.append(r)

        complete = (len(train) == TRAIN_EPS and len(ev) == EVAL_EPS
                    and (arm != "B" or len(initial) == EVAL_EPS) and skipped == 0)
        result.update({
            "status": "completed" if complete else "partial",
            "skipped_by_deadline": skipped,
            "train": train,
            "eval": ev,
            "initial": initial,
        })
    except Exception:
        result["error"] = traceback.format_exc()
        result["status"] = "error"

    result["wall_seconds"] = round(time.time() - t_job, 2)
    _write_json_atomic(path, result)
    return result


# ---------------------------------------------------------------- harness validation
def validate_harness(snap, snap_h):
    """Pre-PPO validation of matched init, RNG, restoration, sham/ablation, invariance."""
    start = TRAIN_STARTS[0]
    report = {"snapshot_hash": snap_h}

    hashes, integrity = {}, {}
    for arm in ARMS:
        env = make_kind_env(arm, 0)
        obs = restore_episode(env, snap, start, 0, 900)
        hashes[arm] = _env_state_hash(env)
        integrity[arm] = observation_integrity(env, arm, obs)
    report["initial_state_identical"] = len(set(hashes.values())) == 1
    report["initial_state_hashes"] = hashes
    report["integrity"] = integrity

    ph = {arm: _sha_module(make_policy(0).actor) for arm in ARMS}
    report["actor_init_hashes"] = ph
    report["actor_init_matched"] = len(set(ph.values())) == 1
    p0a = make_policy(0)
    p0b = make_policy(0)
    p1 = make_policy(1)
    report["policy_reproducible_same_seed"] = _sha_module(p0a.actor) == _sha_module(p0b.actor)
    report["policy_differs_across_seeds"] = _sha_module(p0a.actor) != _sha_module(p1.actor)

    acts = [0, 1, 2, 3, 4, 0, 0, 3, 1, 2, 4, 0, 1, 3, 2, 0, 4, 1, 0, 3]
    final, harvest = {}, 0
    for arm in ARMS:
        env = make_kind_env(arm, 0)
        restore_episode(env, snap, start, 0, 901)
        for a5 in acts:
            env_act = [REST, ACT_MAP[a5]]
            if env_act[0] == HARVEST or env_act[1] == HARVEST:
                harvest += 1
            env.step(env_act)
        final[arm] = _env_state_hash(env)
    report["physics_action_invariant"] = len(set(final.values())) == 1
    report["final_state_hashes"] = final
    report["harvest_actions"] = int(harvest)

    report["pass"] = bool(
        report["initial_state_identical"] and report["actor_init_matched"]
        and report["policy_reproducible_same_seed"] and report["policy_differs_across_seeds"]
        and report["physics_action_invariant"] and harvest == 0
        and integrity["A"].get("substrate_fields_zero") is True
        and integrity["D"].get("memory_fields_zero") is True
        and integrity["C"].get("sham_marginals_exact") is True
    )
    return report


# ---------------------------------------------------------------- random baseline
def apply_move(pos, act):
    if act in MOVE_DELTA:
        x, y = pos
        dx, dy = MOVE_DELTA[act]
        nx = max(0, min(W - 1, x + dx))
        ny = max(0, min(H - 1, y + dy))
        if (nx, ny) == FARMER:
            return pos
        return (nx, ny)
    return pos


def precompute_fields(snap):
    env = make_env(seed=0, max_steps=STEPS + 5)
    restore_episode(env, snap, (0, 0), 0, 900)
    A0 = np.array(env.grid.state_matrix()[F_ACT].T)
    M0 = np.array(env.grid.state_matrix()[F_MEM].T)
    As, Ms = [A0], [M0]
    for _ in range(STEPS):
        env.step([REST, REST])
        As.append(np.array(env.grid.state_matrix()[F_ACT].T))
        Ms.append(np.array(env.grid.state_matrix()[F_MEM].T))
    return np.stack(As), np.stack(Ms)


def random_baseline(fields, reps=100):
    As, Ms = fields
    out = {}
    for si, start in enumerate(TRAIN_STARTS):
        rng = np.random.default_rng([777000 + si, reps])
        recs, discs = [], []
        for _ in range(reps):
            pos = tuple(start)
            rec = 0.0
            disc = None
            for s in range(STEPS):
                act = [REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W][int(rng.integers(0, 5))]
                pos = apply_move(pos, act)
                A = As[s + 1]
                M = Ms[s + 1]
                x, y = pos
                if A[y, x] < A_LOW and M[y, x] > M_REC:
                    rec += RECOVERY_COEF * float(M[y, x])
                if disc is None and pos in ARM_CELLS:
                    disc = s + 1
            recs.append(rec)
            discs.append(1 if disc is not None else 0)
        out[str(si)] = {
            "start": list(start),
            "recovery_mean": float(np.mean(recs)),
            "recovery_sd": float(np.std(recs, ddof=1)),
            "discovery_rate": float(np.mean(discs)),
            "n_reps": reps,
        }
    eval_keys = [str(i) for i in EVAL_IDX]
    out["eval_starts"] = {
        "indices": EVAL_IDX,
        "recovery_mean": float(np.mean([out[k]["recovery_mean"] for k in eval_keys])),
        "discovery_rate": float(np.mean([out[k]["discovery_rate"] for k in eval_keys])),
    }
    out["all_starts"] = {
        "recovery_mean": float(np.mean([out[str(i)]["recovery_mean"] for i in range(8)])),
        "discovery_rate": float(np.mean([out[str(i)]["discovery_rate"] for i in range(8)])),
    }
    return out


# ---------------------------------------------------------------- aggregation
def _mean(xs):
    xs = [x for x in xs if x is not None]
    return float(np.mean(xs)) if xs else None


def summarize_episodes(eps):
    if not eps:
        return None
    acts = np.sum([np.asarray(e["action_counts"]) for e in eps], axis=0).astype(float)
    tot = acts.sum()
    return {
        "recovery_mean": _mean([e["recovery"] for e in eps]),
        "recovery_per_start": {str(e.get("eval_index", i)): e["recovery"] for i, e in enumerate(eps)},
        "discovery_by_start": {str(e.get("eval_index", i)): bool(e["discovered"])
                               for i, e in enumerate(eps)},
        "discovery_rate": _mean([1.0 if e["discovered"] else 0.0 for e in eps]),
        "eligible_mean": _mean([e["eligible_steps"] for e in eps]),
        "patch_mean": _mean([e["steps_on_patch"] for e in eps]),
        "occupancy_ratio_mean": _mean([e["occupancy_ratio"] for e in eps]),
        "entropy_mean": _mean([e["entropy_mean"] for e in eps]),
        "action_dist": (acts / tot).tolist() if tot > 0 else None,
        "harvest_used_total": int(sum(e["harvest_used"] for e in eps)),
    }


def summarize_run(r):
    out = {
        "seed": r["seed"], "arm": r["arm"], "status": r.get("status"),
        "initial": None, "eval": None, "train": None,
    }
    if r.get("train"):
        acts = np.sum([np.asarray(e["action_counts"]) for e in r["train"]], axis=0).astype(float)
        tot = acts.sum()
        out["train"] = {
            "recovery_mean": _mean([e["recovery"] for e in r["train"]]),
            "recovery_last3": _mean([e["recovery"] for e in r["train"][-3:]]),
            "entropy_first": r["train"][0]["entropy_mean"],
            "entropy_last": r["train"][-1]["entropy_mean"],
            "weight_delta_final": r["train"][-1].get("weight_delta"),
            "action_dist": (acts / tot).tolist() if tot > 0 else None,
        }
    if r.get("initial"):
        out["initial"] = summarize_episodes(r["initial"])
    if r.get("eval"):
        out["eval"] = summarize_episodes(r["eval"])
    return out


def _tv(p, q):
    if p is None or q is None:
        return None
    p = np.asarray(p, dtype=np.float64)
    q = np.asarray(q, dtype=np.float64)
    return float(0.5 * np.abs(p - q).sum())


def divergence_controls(runs):
    """Compare full state+resource hashes across arms per (seed, episode)."""
    by = {}
    for r in runs:
        by.setdefault(r["seed"], {})[r["arm"]] = r
    checks = {}
    for seed, arms in by.items():
        if not all(a in arms and arms[a].get("status") == "completed" for a in ARMS):
            checks[str(seed)] = {"skipped": "not all arms completed"}
            continue
        train_zero = True
        eval_zero = True
        n_train = min(len(arms[a]["train"]) for a in ARMS)
        n_eval = min(len(arms[a]["eval"]) for a in ARMS)
        for e in range(n_train):
            hashes = {arms[a]["train"][e]["final_state_hash"] for a in ARMS}
            rhashes = {arms[a]["train"][e]["final_resource_hash"] for a in ARMS}
            if len(hashes) != 1 or len(rhashes) != 1:
                train_zero = False
        for e in range(n_eval):
            hashes = {arms[a]["eval"][e]["final_state_hash"] for a in ARMS}
            rhashes = {arms[a]["eval"][e]["final_resource_hash"] for a in ARMS}
            if len(hashes) != 1 or len(rhashes) != 1:
                eval_zero = False
        init_zero = True
        for e in range(n_train):
            if len({arms[a]["train"][e]["initial_hash"] for a in ARMS}) != 1:
                init_zero = False
        for e in range(n_eval):
            if len({arms[a]["eval"][e]["initial_hash"] for a in ARMS}) != 1:
                init_zero = False
        checks[str(seed)] = {
            "initial_state_identical": bool(init_zero),
            "train_final_identical": bool(train_zero),
            "eval_final_identical": bool(eval_zero),
            "divergence_zero": bool(train_zero and eval_zero),
        }
    return checks


def evaluate_gate(per_seed, random_bl):
    seeds = [str(s) for s in SEEDS]
    controls = ["A", "C", "D"]
    L = {}

    # L1
    l1_seed = {s: (per_seed[s]["B"]["eval"]["discovery_rate"] >= 0.50) for s in seeds}
    L["L1"] = {"by_seed": l1_seed, "pass": sum(l1_seed.values()) >= 2}

    # L2
    agg = {a: _mean([per_seed[s][a]["eval"]["recovery_mean"] for s in seeds]) for a in ARMS}
    l2_agg = {X: bool(agg["B"] > agg[X]) for X in controls}
    l2_seed = {X: {s: bool(per_seed[s]["B"]["eval"]["recovery_mean"]
                          > per_seed[s][X]["eval"]["recovery_mean"]) for s in seeds}
               for X in controls}
    L["L2"] = {"aggregate": {a: agg[a] for a in ARMS},
               "aggregate_B_gt": l2_agg,
               "by_seed": l2_seed,
               "pass": bool(all(l2_agg.values()) and
                            all(sum(l2_seed[X].values()) >= 2 for X in controls))}

    # L3
    init_rec = {s: per_seed[s]["B"]["initial"]["recovery_mean"] for s in seeds}
    rnd_rec = random_bl["eval_starts"]["recovery_mean"]
    l3_init = {s: bool(per_seed[s]["B"]["eval"]["recovery_mean"] > init_rec[s]) for s in seeds}
    l3_rand = {s: bool(per_seed[s]["B"]["eval"]["recovery_mean"] > rnd_rec) for s in seeds}
    L["L3"] = {"initial_baseline": init_rec, "random_baseline": rnd_rec,
               "B_gt_initial_by_seed": l3_init, "B_gt_random_by_seed": l3_rand,
               "pass": bool(sum(l3_init.values()) >= 2 and sum(l3_rand.values()) >= 2)}

    # L4
    l4_seed = {}
    for s in seeds:
        B = per_seed[s]["B"]["eval"]
        ctrl_elig = max(per_seed[s][X]["eval"]["eligible_mean"] for X in controls)
        ctrl_patch = max(per_seed[s][X]["eval"]["patch_mean"] for X in controls)
        init = per_seed[s]["B"]["initial"]
        l4_seed[s] = {
            "eligible_gt_controls": bool(B["eligible_mean"] > ctrl_elig),
            "patch_gt_controls": bool(B["patch_mean"] > ctrl_patch),
            "eligible_gt_initial": bool(B["eligible_mean"] > init["eligible_mean"]),
            "patch_gt_initial": bool(B["patch_mean"] > init["patch_mean"]),
        }
        l4_seed[s]["pass"] = all(l4_seed[s].values())
    L["L4"] = {"by_seed": l4_seed, "pass": sum(v["pass"] for v in l4_seed.values()) >= 2}

    # L5
    below_all = {s: bool(per_seed[s]["B"]["eval"]["recovery_mean"]
                         < min(per_seed[s][X]["eval"]["recovery_mean"] for X in controls))
                 for s in seeds}
    L["L5"] = {"below_all_controls_by_seed": below_all,
               "pass": bool(L["L2"]["pass"] and L["L3"]["pass"] and L["L4"]["pass"]
                            and not any(below_all.values()))}

    # policy shift (strong)
    agg_eval = np.asarray(per_seed[seeds[0]]["B"]["eval"]["action_dist"]) * 0
    for s in seeds:
        agg_eval = agg_eval + np.asarray(per_seed[s]["B"]["eval"]["action_dist"] or np.zeros(5))
    agg_eval = agg_eval / len(seeds)
    agg_init = np.asarray(sum((np.asarray(per_seed[s]["B"]["initial"]["action_dist"] or np.zeros(5))
                               for s in seeds), np.zeros(5))) / len(seeds)
    tv = _tv(agg_eval, agg_init)
    L["policy_shift"] = {"B_eval_action_dist": agg_eval.tolist(),
                         "B_initial_action_dist": agg_init.tolist(),
                         "tv_distance": tv,
                         "threshold": 0.10,
                         "pass": bool(tv is not None and tv >= 0.10)}

    prelim = bool(L["L1"]["pass"] and L["L2"]["pass"] and L["L3"]["pass"]
                  and L["L4"]["pass"] and L["L5"]["pass"])
    all_seed_234 = bool(all(sum(l2_seed[X].values()) == 3 for X in controls)
                        and sum(l4_seed[s]["pass"] for s in seeds) == 3
                        and all(l3_init.values()) and all(l3_rand.values()))
    strong = bool(prelim and all_seed_234 and L["policy_shift"]["pass"])
    if prelim:
        label = "STRONG PRELIMINARY POSITIVE" if strong else "PRELIMINARY POSITIVE"
    elif L["L1"]["pass"]:
        label = "PARTIAL / AMBIGUOUS"
    else:
        label = "NO EVIDENCE"
    return {"criteria": L, "preliminary_positive": prelim,
            "strong_preliminary_positive": strong, "label": label}


def _resource_check():
    cpu = os.cpu_count() or 1
    mem_mb = None
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    mem_mb = int(line.split()[1]) / 1024.0
                    break
    except Exception:
        pass
    return cpu, mem_mb


# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    absolute_deadline = t0 + DEADLINE_S
    os.makedirs(RUN_DIR, exist_ok=True)
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor, as_completed
    ctx = mp.get_context("spawn")

    cpu, mem_mb = _resource_check()
    workers = min(4, max(1, cpu))
    if mem_mb is not None and mem_mb < 700:
        workers = 1
    print(f"[stage2b-b] cpu={cpu} mem_available={mem_mb if mem_mb is None else round(mem_mb)}MB "
          f"-> workers={workers}", flush=True)

    activate("accelerated")
    limit_threads(1)
    torch.set_num_threads(1)

    # Parent snapshot + action-independent field (for the non-PPO random baseline)
    snap, snap_h = build_snapshot()
    print(f"[stage2b-b] snapshot hash={snap_h}", flush=True)

    validation = validate_harness(snap, snap_h)
    print(f"[stage2b-b] harness validation pass={validation['pass']}", flush=True)
    if not validation["pass"]:
        payload = {"config": {"seeds": SEEDS, "arms": ARMS, "train_eps": TRAIN_EPS,
                              "steps": STEPS}, "wall_seconds": round(time.time() - t0, 1),
                   "validation": validation, "aborted": True,
                   "interpretation_gate": {"label": "INCONCLUSIVE",
                                           "inconclusive_reason":
                                           "harness validation failed before any PPO"}}
        _write_json_atomic(OUT, payload)
        print("[stage2b-b] ABORT: harness validation failed; no PPO executed.", flush=True)
        return

    if VALIDATE_ONLY:
        payload = {"config": {"seeds": SEEDS, "arms": ARMS, "train_eps": TRAIN_EPS,
                              "steps": STEPS}, "wall_seconds": round(time.time() - t0, 1),
                   "validation": validation, "validate_only": True}
        _write_json_atomic(OUT.replace(".json", "_validation.json"), payload)
        print("[stage2b-b] VALIDATE_ONLY: validation complete; no PPO executed.", flush=True)
        return

    fields = precompute_fields(snap)
    rand_bl = random_baseline(fields, reps=100)
    print(f"[stage2b-b] random baseline (eval starts): "
          f"recovery={rand_bl['eval_starts']['recovery_mean']:.4f} "
          f"discovery={rand_bl['eval_starts']['discovery_rate']:.2f}; "
          f"all-starts discovery={rand_bl['all_starts']['discovery_rate']:.3f}", flush=True)

    all_jobs = {(s, a): {"seed": s, "arm": a, "deadline": absolute_deadline,
                         "run_dir": RUN_DIR, "expected_snapshot_hash": snap_h}
                for s in SEEDS for a in ARMS}
    results = {}

    # ---- benchmark: one arm-B run ----
    bench_key = (0, "B")
    tb = time.time()
    print("[stage2b-b] benchmarking one arm-B run...", flush=True)
    with ProcessPoolExecutor(max_workers=1, mp_context=ctx) as ex:
        try:
            results[bench_key] = ex.submit(run_job, all_jobs[bench_key]).result()
        except Exception:
            results[bench_key] = {"seed": 0, "arm": "B", "status": "error",
                                  "error": traceback.format_exc(), "skipped_by_deadline": 0,
                                  "train": [], "eval": [], "initial": []}
    bench_wall = time.time() - tb
    remaining = len(all_jobs) - 1
    waves = math.ceil(remaining / max(1, workers))
    projected = bench_wall * (1 + waves) + 5
    print(f"[stage2b-b] benchmark wall={bench_wall:.1f}s projected_total~={projected:.0f}s "
          f"(gate {GATE_S:.0f}s, ceiling {CEILING_S:.0f}s)", flush=True)

    aborted = bool(projected > GATE_S)
    if aborted:
        print("[stage2b-b] ABORT: projected runtime exceeds 560 s gate; campaign NOT launched.",
              flush=True)
    else:
        rest = [k for k in all_jobs if k != bench_key]
        with ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as ex:
            futs = {ex.submit(run_job, all_jobs[k]): k for k in rest}
            for fut in as_completed(futs):
                k = futs[fut]
                try:
                    results[k] = fut.result()
                except Exception:
                    results[k] = {"seed": k[0], "arm": k[1], "status": "error",
                                  "error": traceback.format_exc(),
                                  "skipped_by_deadline": 0,
                                  "train": [], "eval": [], "initial": []}
                print(f"[stage2b-b] finished seed={k[0]} arm={k[1]} "
                      f"status={results[k].get('status')} wall={results[k].get('wall_seconds')}s",
                      flush=True)

    # load any atomically written files not present
    for (s, a) in all_jobs:
        if (s, a) in results:
            continue
        p = os.path.join(RUN_DIR, f"{s}_{a}.json")
        if os.path.exists(p):
            try:
                with open(p) as f:
                    results[(s, a)] = json.load(f)
            except Exception:
                pass

    runs = [results[k] for k in sorted(results.keys())]
    # attach final state/resource hashes for divergence check: recompute not stored per episode
    # -> run_job stores them in each episode dict; summarize below.

    run_status = []
    for r in runs:
        run_status.append({
            "seed": r["seed"], "arm": r["arm"], "status": r.get("status"),
            "train_done": len(r.get("train", [])), "eval_done": len(r.get("eval", [])),
            "initial_done": len(r.get("initial", [])),
            "skipped_by_deadline": r.get("skipped_by_deadline", 0),
            "wall_seconds": r.get("wall_seconds"),
            "error": (r.get("error") or "")[:400],
        })

    all_completed = all(r.get("status") == "completed" for r in runs) and len(runs) == len(all_jobs)
    by_seed = {}
    for r in runs:
        if r.get("status") != "completed":
            continue
        by_seed.setdefault(r["seed"], {})[r["arm"]] = summarize_run(r)

    per_seed = {}
    for s in SEEDS:
        if s in by_seed and all(a in by_seed[s] for a in ARMS):
            per_seed[str(s)] = by_seed[s]

    div = divergence_controls(runs)

    controls = {
        "all_runs_completed": bool(all_completed),
        "snapshot_hash_parent": snap_h,
        "snapshot_hash_all_match": all(r.get("snapshot_hash") == snap_h
                                       for r in runs if r.get("snapshot_hash")),
        "actor_init_hash_by_seed": {
            str(s): {a: (results.get((s, a), {}).get("rng", {}) or {}).get("policy_init_actor_hash")
                     for a in ARMS} for s in SEEDS},
        "actor_init_matched_by_seed": {
            str(s): len({(results.get((s, a), {}).get("rng", {}) or {}).get("policy_init_actor_hash")
                         for a in ARMS}) == 1 for s in SEEDS},
        "divergence": div,
        "harvest_actions_total": int(sum(e.get("harvest_used", 0)
                                         for r in runs for e in r.get("train", []) + r.get("eval", []))),
        "integrity_by_run": {f"{r['seed']}_{r['arm']}": r.get("integrity") for r in runs},
    }
    controls_ok = bool(all_completed and controls["snapshot_hash_all_match"]
                       and all(controls["actor_init_matched_by_seed"].values())
                       and all(v.get("divergence_zero", False)
                               for v in div.values() if isinstance(v, dict))
                       and controls["harvest_actions_total"] == 0)

    gate = None
    if len(per_seed) == len(SEEDS) and not aborted:
        gate = evaluate_gate(per_seed, rand_bl)
        if not controls_ok:
            gate = dict(gate)
            gate["label"] = "INCONCLUSIVE"
            gate["inconclusive_reason"] = "a required control is invalid or runs incomplete"
    elif aborted:
        gate = {"label": "INCONCLUSIVE", "inconclusive_reason":
                "benchmark gate aborted the campaign (projected > 560 s)"}
    else:
        gate = {"label": "INCONCLUSIVE", "inconclusive_reason":
                "not all runs completed"}

    payload = {
        "config": {
            "grid": GRID, "center": list(CENTER), "patch": [list(c) for c in PATCH],
            "arm_cells": [list(c) for c in sorted(ARM_CELLS)],
            "impulse": IMPULSE, "harvest_yield": YIELD, "regen": REGEN,
            "farm_dwell": FARM_DWELL, "cooldown": COOLDOWN,
            "seeds": SEEDS, "arms": ARMS, "train_eps": TRAIN_EPS, "steps": STEPS,
            "eval_eps": EVAL_EPS, "train_starts": [list(c) for c in TRAIN_STARTS],
            "eval_starts": [list(c) for c in EVAL_STARTS],
            "harvest_disabled": True, "action_map": ACT_MAP,
            "ppo_kwargs": PPO_KW, "workers": workers,
            "frozen_equations": True, "reward_coefficients_frozen": True,
            "hyperparameter_tuning": False, "training": True,
        },
        "wall_seconds": round(time.time() - t0, 1),
        "benchmark_worker_seconds": round(bench_wall, 1),
        "projected_total_seconds": round(projected, 1),
        "gate_threshold_seconds": GATE_S,
        "ceiling_seconds": CEILING_S,
        "aborted_by_benchmark_gate": aborted,
        "run_status": run_status,
        "validation": validation,
        "controls": controls,
        "controls_ok": controls_ok,
        "random_baseline": rand_bl,
        "per_seed": per_seed,
        "per_start": {
            str(s): {a: ({"recovery": per_seed[str(s)][a]["eval"]["recovery_per_start"],
                          "discovery": per_seed[str(s)][a]["eval"]["discovery_by_start"]}
                         if str(s) in per_seed and a in per_seed[str(s)] else None)
                     for a in ARMS} for s in SEEDS},
        "interpretation_gate": gate,
        "runs": runs,
    }
    _write_json_atomic(OUT, payload)

    print(f"\n[stage2b-b] wall={payload['wall_seconds']}s -> {OUT}")
    print("run status:")
    for r in run_status:
        print(f"  seed={r['seed']} arm={r['arm']} {r['status']} "
              f"train={r['train_done']}/{TRAIN_EPS} eval={r['eval_done']}/{EVAL_EPS} "
              f"init={r['initial_done']} skipped={r['skipped_by_deadline']}")
    print(f"controls_ok={controls_ok}")
    if gate:
        print(f"\n=== INTERPRETATION GATE ===\n{json.dumps(gate, indent=2)}")


if __name__ == "__main__":
    main()

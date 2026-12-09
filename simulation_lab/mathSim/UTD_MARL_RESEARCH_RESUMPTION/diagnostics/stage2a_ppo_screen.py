"""
stage2a_ppo_screen.py  --  Stage 2a PPO discovery screen (read-only).

Question: from a FIXED farmer-generated UTD snapshot, with harvesting STRUCTURALLY DISABLED,
can PPO discover/exploit an existing memory field, and does that depend on genuine spatial
information (true vs marginal-preserving sham vs resource-only vs M-ablation)?

Boundaries: frozen substrate/env/reward untouched; no hyperparameter tuning; no Git ops.
Frozen files imported read-only. Runtime hard-capped (580 s deadline; 600 s ceiling).

Execution (P1): independent single-threaded parallel worker PROCESSES (<=4), one per (seed,arm).
Safeguards:
  * CPU/memory checked before launch.
  * ONE worker benchmarked first; projected campaign time computed; abort if > ceiling.
  * Each run writes its own atomic result file (no shared mutable state).
  * Per-process, per-episode RNG reseeding; matched across arms; recorded.
  * Initial-state equality asserted via hash; subsequent divergence measured separately.
Run status is classified as completed / partial / error; skipped counts are reported.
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
from accelerated_substrate import AccelGrid  # noqa: E402
from ppo_architecture import PPOAgent, PPODiscreteActor, PPOCritic, RolloutBuffer  # noqa: E402

# ------------------------------------------------------------------ fixed config
GRID = (32, 32)
N_AGENTS = 2
STEPS = 500
EPISODES = 10
SEEDS = [0, 1]
ARMS = ["A", "B", "C", "D"]
IMPULSE = 0.12
YIELD = 0.1
REGEN = 0.02
FARM_DWELL = 140
COOLDOWN = 160
EVAL_EPS = 3
RANDOM_EPS = 2
HARVEST_DISABLED = True
DEADLINE_S = float(os.environ.get("STAGE2A_DEADLINE_S", "580"))

ACT_MAP = [REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W]

POLICY_INIT_BASE = 100000
ACTION_BASE = 200000
SHAM_BASE = 300000
BASELINE_BASE = 400000

PPO_KW = dict(lr=3e-4, gamma=0.99, lam=0.95, clip_epsilon=0.2,
              entropy_coeff=0.01, value_coeff=0.5, grad_clip=0.5)

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_DIR = os.path.join(HERE, "stage2a_runs")
OUT = os.path.join(HERE, "stage2a_ppo_screen.json")


# ------------------------------------------------------------------ helpers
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


def _state_hash(env):
    sm = env.grid.state_matrix()
    h = hashlib.sha256()
    h.update(np.asarray(sm, dtype=np.float64).tobytes())
    h.update(np.asarray(env.resource, dtype=np.float64).tobytes())
    return h.hexdigest()[:16]


def _state_sample(env):
    sm = env.grid.state_matrix()
    return {
        "A": [[round(float(v), 6) for v in row] for row in sm[0]],
        "M": [[round(float(v), 6) for v in row] for row in sm[1]],
        "res": [[round(float(v), 6) for v in row] for row in env.resource],
    }


def make_kind_env(arm, seed, max_steps=STEPS):
    common = dict(grid_size=GRID, n_agents=N_AGENTS, max_steps=max_steps,
                  impulse_magnitude=IMPULSE, resource_regen_rate=REGEN,
                  harvest_yield=YIELD, seed=seed)
    if arm == "C":
        return ShamMARLEnv(sham_seed=SHAM_BASE + seed, **common)
    mode = {"A": "resource_only", "B": "full", "D": "m_ablation"}[arm]
    return FaithfulMARLEnv(obs_mode=mode, **common)


def build_snapshot(seed):
    centers = [(16, 16), (10, 16), (16, 10), (10, 10)]
    cx, cy = centers[seed % len(centers)]
    patch = [(cx, cy), (cx, cy - 1), (cx, cy + 1), (cx - 1, cy), (cx + 1, cy)]
    patch = [c for c in patch if 0 <= c[0] < GRID[0] and 0 <= c[1] < GRID[1]]
    farmer_start = patch[0]
    sx = 2 if cx >= 16 else GRID[0] - 3
    sy = 2 if cy >= 16 else GRID[1] - 3
    seeker_start = (sx, sy)

    env = FaithfulMARLEnv(grid_size=GRID, n_agents=N_AGENTS, max_steps=4000,
                          impulse_magnitude=IMPULSE, resource_regen_rate=REGEN,
                          harvest_yield=YIELD, obs_mode="full", seed=seed)
    env.pos = [farmer_start, seeker_start]
    env.t = 0
    env._obs_all()
    for cell in patch:
        env.pos[0] = cell
        for _ in range(FARM_DWELL):
            env.step([HARVEST, REST])
    for _ in range(COOLDOWN):
        env.step([REST, REST])

    snap = {"states": {p: st.copy() for p, st in env.grid.states.items()},
            "resource": env.resource.copy()}
    A = np.array([snap["states"][p].activation for p in snap["states"]])
    M = np.array([snap["states"][p].memory for p in snap["states"]])
    nav = {"peakM": float(M.max()), "peakA": float(A.max()),
           "eligible_cells": int(((A < 0.01) & (M > 0.1)).sum()),
           "econ_cells": int(((A < 0.01) & (M > 0.333)).sum())}
    return snap, patch, farmer_start, seeker_start, nav


def restore_episode(env, snap, farmer_start, seeker_start, seed, ep_seed):
    env.reset()  # advances sham permutation (C); harmless for A/B/D
    env.grid = AccelGrid.from_states(
        env.grid.coords, env.grid.p,
        {p: st.copy() for p, st in snap["states"].items()})
    env.resource = snap["resource"].copy()
    env.pos = [tuple(farmer_start), tuple(seeker_start)]
    env.t = 0
    env.last_records = []
    torch.manual_seed(ACTION_BASE + 10_000 * int(seed) + int(ep_seed))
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


def rollout(env, policy, snap, fs, ss, patch, seed, ep_seed, mode, rng):
    obs = restore_episode(env, snap, fs, ss, seed, ep_seed)
    init_hash = _state_hash(env)
    buf = (RolloutBuffer(32, 5, STEPS, gamma=0.99, lam=0.95, estimator="gae")
           if mode == "train" else None)

    rec = elig = totret = 0.0
    steps_on_patch = 0
    disc = None
    a_counts = np.zeros(5, dtype=np.int64)
    ent_sum = 0.0
    ent_n = 0
    samples = {}
    t = 0
    for t in range(STEPS):
        with torch.no_grad():
            logits = policy.actor(obs[1])
            if mode == "train":
                a5, logp = policy.select_action(obs[1])
                val = float(policy.critic(obs[1]).reshape(-1)[0].item())
                ent_sum += float(torch.distributions.Categorical(logits=logits).entropy())
                ent_n += 1
            elif mode == "greedy":
                a5 = int(torch.argmax(logits).item())
                logp = 0.0
            else:
                a5 = int(rng.integers(0, 5))
                logp = 0.0
        prev = obs
        env_act = [REST, ACT_MAP[a5]]
        obs, rews, dones, _ = env.step(env_act)
        a_counts[a5] += 1

        rec1 = [r for r in env.last_records if r["agent"] == 1][0]
        rec += float(rec1["recovery"])
        elig += int(rec1["recovery_eligible"])
        totret += float(rec1["total"])
        sx, sy = env.pos[1]
        d = min(math.hypot(sx - px, sy - py) for (px, py) in patch)
        if d == 0.0:
            steps_on_patch += 1
            if disc is None:
                disc = t + 1

        if buf is not None:
            buf.add(prev[1], a5, logp, float(rews[1]), val,
                    done=False, truncated=bool(dones[1]))
        if t == STEPS // 2 - 1:
            samples["mid"] = _state_sample(env)
        if dones[0]:
            break

    samples["end"] = _state_sample(env)
    out = {
        "mode": mode, "steps_done": t + 1, "initial_hash": init_hash,
        "recovery": rec, "eligible_steps": int(elig), "total_return": totret,
        "steps_on_patch": int(steps_on_patch), "discovered": disc is not None,
        "time_to_discovery": disc,
        "action_counts": a_counts.tolist(),
        "entropy_mean": (ent_sum / ent_n) if ent_n else 0.0,
        "samples": samples,
    }
    return out, buf


def run_job(job):
    seed = int(job["seed"])
    arm = job["arm"]
    deadline = float(job["deadline"])
    run_dir = job.get("run_dir", RUN_DIR)
    path = os.path.join(run_dir, f"{seed}_{arm}.json")
    result = {"seed": seed, "arm": arm, "status": "error", "error": None,
              "skipped_by_deadline": 0, "episodes": [], "eval": [], "random": [],
              "nav": None, "rng": None}
    try:
        activate("accelerated")
        limit_threads(1)
        torch.set_num_threads(1)

        snap, patch, fs, ss, nav = build_snapshot(seed)
        env = make_kind_env(arm, seed)
        policy = make_policy(seed)
        init_hash = _sha_module(policy.actor)
        init_state = {k: v.detach().cpu().clone() for k, v in policy.actor.state_dict().items()}

        episodes = []
        skipped = 0
        for ep in range(EPISODES):
            if time.time() > deadline:
                skipped += EPISODES - ep
                break
            rec, buf = rollout(env, policy, snap, fs, ss, patch, seed, ep, "train", None)
            policy.update(buf, epochs=4, mini_batch_size=128)
            rec["weight_delta"] = _l2_actor_delta(policy, init_state)
            rec["episode"] = ep
            episodes.append(rec)

        eval_rng = np.random.default_rng([BASELINE_BASE + 1, seed, 0])
        eval_eps = []
        for j in range(EVAL_EPS):
            if time.time() > deadline:
                skipped += EVAL_EPS - j
                break
            r, _ = rollout(env, policy, snap, fs, ss, patch, seed, 1000 + j, "greedy", eval_rng)
            eval_eps.append(r)

        rand_rng = np.random.default_rng([BASELINE_BASE, seed, 0])
        rand_eps = []
        for j in range(RANDOM_EPS):
            if time.time() > deadline:
                skipped += RANDOM_EPS - j
                break
            r, _ = rollout(env, policy, snap, fs, ss, patch, seed, 2000 + j, "random", rand_rng)
            rand_eps.append(r)

        complete = (len(episodes) == EPISODES and len(eval_eps) == EVAL_EPS
                    and len(rand_eps) == RANDOM_EPS and skipped == 0)
        result = {
            "seed": seed, "arm": arm,
            "status": "completed" if complete else "partial",
            "error": None, "skipped_by_deadline": skipped,
            "nav": nav,
            "rng": {"policy_init_seed": POLICY_INIT_BASE + seed,
                    "policy_init_actor_hash": init_hash,
                    "action_base": ACTION_BASE + 10_000 * seed,
                    "sham_seed": (SHAM_BASE + seed) if arm == "C" else None,
                    "baseline_seed": BASELINE_BASE + seed},
            "episodes": episodes, "eval": eval_eps, "random": rand_eps,
        }
    except Exception:
        result["error"] = traceback.format_exc()
        result["status"] = "error"

    _write_json_atomic(path, result)  # atomic per-run write
    return result


# ------------------------------------------------------------------ aggregation
def _arr(x):
    return np.asarray(x, dtype=np.float64)


def divergence_summary(runs):
    by = {}
    for r in runs:
        by.setdefault(r["seed"], {})[r["arm"]] = r
    out = {}
    for seed, arms in by.items():
        if not all(a in arms and arms[a].get("status") == "completed" for a in ARMS):
            out[str(seed)] = {"skipped": "not all four arms completed"}
            continue
        n_ep = min(len(arms[a]["episodes"]) for a in ARMS)
        per_pair = {f"B-{x}": {"A": [], "M": [], "res": []} for x in ("A", "C", "D")}
        for e in range(n_ep):
            for key in ("mid", "end"):
                sb = arms["B"]["episodes"][e]["samples"].get(key)
                if sb is None:
                    continue
                for x in ("A", "C", "D"):
                    sx = arms[x]["episodes"][e]["samples"].get(key)
                    if sx is None:
                        continue
                    for fld in ("A", "M", "res"):
                        d = _arr(sb[fld]) - _arr(sx[fld])
                        per_pair[f"B-{x}"][fld].append(
                            {"max_abs": float(np.abs(d).max()),
                             "l2": float(np.sqrt((d ** 2).sum())),
                             "sample": key, "episode": e})
        summ = {}
        for pair, fields in per_pair.items():
            summ[pair] = {}
            for fld, rows in fields.items():
                if not rows:
                    summ[pair][fld] = None
                    continue
                end = [r for r in rows if r["sample"] == "end"]
                summ[pair][fld] = {
                    "end_mean_max_abs": float(np.mean([r["max_abs"] for r in end])) if end else None,
                    "peak_max_abs": float(np.max([r["max_abs"] for r in rows])),
                    "end_mean_l2": float(np.mean([r["l2"] for r in end])) if end else None,
                    "n": len(rows),
                }
        out[str(seed)] = summ
    return out


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return float(np.mean(xs)) if xs else None


def condition_summary(runs):
    completed = [r for r in runs if r.get("status") == "completed"]
    by_arm = {a: [r for r in completed if r["arm"] == a] for a in ARMS}
    out = {}
    for a, rs in by_arm.items():
        if not rs:
            out[a] = {k: None for k in (
                "train_recovery_mean", "train_recovery_last3", "initial_recovery_ep0",
                "eval_recovery", "eval_eligible_steps", "eval_discovery_rate",
                "eval_mean_time_to_discovery", "eval_steps_on_patch", "random_recovery",
                "random_discovery_rate", "entropy_first", "entropy_last",
                "actor_weight_delta_final", "action_dist")}
            continue
        train_rec = [ep["recovery"] for r in rs for ep in r["episodes"]]
        last_rec = [ep["recovery"] for r in rs for ep in r["episodes"][-3:]]
        eval_rec = [e["recovery"] for r in rs for e in r["eval"]]
        eval_elig = [e["eligible_steps"] for r in rs for e in r["eval"]]
        eval_disc = [e["discovered"] for r in rs for e in r["eval"]]
        eval_ttp = [e["time_to_discovery"] for r in rs for e in r["eval"]
                    if e["time_to_discovery"] is not None]
        eval_patch = [e["steps_on_patch"] for r in rs for e in r["eval"]]
        rand_rec = [e["recovery"] for r in rs for e in r["random"]]
        rand_disc = [e["discovered"] for r in rs for e in r["random"]]
        init_rec = [r["episodes"][0]["recovery"] for r in rs if r["episodes"]]
        ent_first = _mean([r["episodes"][0]["entropy_mean"] for r in rs if r["episodes"]])
        ent_last = _mean([r["episodes"][-1]["entropy_mean"] for r in rs if r["episodes"]])
        wd = _mean([r["episodes"][-1]["weight_delta"] for r in rs if r["episodes"]])
        acts = np.sum([np.asarray(r["episodes"][e]["action_counts"])
                       for r in rs for e in range(len(r["episodes"]))], axis=0)
        out[a] = {
            "train_recovery_mean": _mean(train_rec),
            "train_recovery_last3": _mean(last_rec),
            "initial_recovery_ep0": _mean(init_rec),
            "eval_recovery": _mean(eval_rec),
            "eval_eligible_steps": _mean(eval_elig),
            "eval_discovery_rate": _mean(eval_disc),
            "eval_mean_time_to_discovery": _mean(eval_ttp),
            "eval_steps_on_patch": _mean(eval_patch),
            "random_recovery": _mean(rand_rec),
            "random_discovery_rate": _mean(rand_disc),
            "entropy_first": ent_first,
            "entropy_last": ent_last,
            "actor_weight_delta_final": wd,
            "action_dist": (acts / acts.sum()).tolist() if acts.sum() > 0 else None,
        }
    return out


def apply_gate(cond):
    B = cond["B"]
    others = [cond["A"], cond["C"], cond["D"]]
    if any(o["eval_recovery"] is None for o in [B] + others):
        return {"label": "INCONCLUSIVE (missing completed runs)", "opportunity": None,
                "learning_evidence": None, "B_beats_A_C_D_on_eval_recovery": None,
                "B_beats_random_baseline": None}
    opportunity = bool((B["random_discovery_rate"] or 0) > 0 or (B["initial_recovery_ep0"] or 0) > 0)
    entropy_drop = (B["entropy_first"] is not None and B["entropy_last"] is not None
                    and B["entropy_last"] < B["entropy_first"])
    weight_changed = (B["actor_weight_delta_final"] or 0) > 0
    learning_evidence = bool(entropy_drop or weight_changed)
    b_eval = B["eval_recovery"] or 0.0
    beats_others = all(b_eval > (o["eval_recovery"] or 0.0) for o in others)
    beats_baseline = b_eval > (B["random_recovery"] or 0.0)
    positive = bool(opportunity and learning_evidence and beats_others and beats_baseline)
    if positive:
        label = "PRELIMINARY POSITIVE (screen only; not generalization)"
    elif not opportunity:
        label = "INCONCLUSIVE (task not demonstrably reachable by controls)"
    else:
        label = "INCONCLUSIVE / NO CLEAR SIGNAL (screen too short)"
    return {"opportunity": opportunity, "learning_evidence": learning_evidence,
            "entropy_drop_B": entropy_drop, "weight_changed_B": weight_changed,
            "B_beats_A_C_D_on_eval_recovery": beats_others,
            "B_beats_random_baseline": beats_baseline, "label": label}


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


def main():
    t0 = time.time()
    deadline = t0 + DEADLINE_S
    os.makedirs(RUN_DIR, exist_ok=True)
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor, as_completed
    ctx = mp.get_context("spawn")

    cpu, mem_mb = _resource_check()
    workers = min(4, max(1, cpu))
    if mem_mb is not None and mem_mb < 600:
        workers = 1
    print(f"[stage2a] cpu={cpu} mem_available={mem_mb if mem_mb is None else round(mem_mb)}MB "
          f"-> workers={workers}", flush=True)

    all_jobs = {(s, a): {"seed": s, "arm": a, "deadline": deadline, "run_dir": RUN_DIR}
                for s in SEEDS for a in ARMS}
    results = {}

    # ---- benchmark one worker first ----
    bench_key = (0, "B")
    tb = time.time()
    print(f"[stage2a] benchmarking one worker (seed0/armB)...", flush=True)
    with ProcessPoolExecutor(max_workers=1, mp_context=ctx) as ex:
        try:
            results[bench_key] = ex.submit(run_job, all_jobs[bench_key]).result()
        except Exception:
            results[bench_key] = {"seed": 0, "arm": "B", "status": "error",
                                  "error": traceback.format_exc(),
                                  "skipped_by_deadline": 0,
                                  "episodes": [], "eval": [], "random": []}
    bench_wall = time.time() - tb
    remaining = len(all_jobs) - 1
    waves = math.ceil(remaining / max(1, workers))
    projected = bench_wall * (1 + waves) + 10
    print(f"[stage2a] benchmark wall={bench_wall:.1f}s projected_total~={projected:.0f}s "
          f"(ceiling {DEADLINE_S:.0f}s)", flush=True)

    if projected > DEADLINE_S:
        print("[stage2a] ABORT: projected completion exceeds ceiling; launching no further "
              "workers. Reporting benchmark run only.", flush=True)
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
                                  "episodes": [], "eval": [], "random": []}
                print(f"[stage2a] finished seed={k[0]} arm={k[1]} "
                      f"status={results[k].get('status')}", flush=True)

    # fallback: load any atomically-written run files not present in results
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

    # initial-state equality per (seed, episode)
    init_ok = {}
    for seed in SEEDS:
        rr = {r["arm"]: r for r in runs if r["seed"] == seed and r.get("status") == "completed"}
        if not all(a in rr for a in ARMS):
            init_ok[str(seed)] = False
            continue
        n_ep = min(len(rr[a]["episodes"]) for a in ARMS)
        ok = True
        for e in range(n_ep):
            if len({rr[a]["episodes"][e]["initial_hash"] for a in ARMS}) != 1:
                ok = False
        init_ok[str(seed)] = ok

    div = divergence_summary(runs)
    cond = condition_summary(runs)
    gate = apply_gate(cond)

    run_status = [{"seed": r["seed"], "arm": r["arm"], "status": r.get("status"),
                   "episodes_done": len(r.get("episodes", [])),
                   "eval_done": len(r.get("eval", [])),
                   "random_done": len(r.get("random", [])),
                   "skipped_by_deadline": r.get("skipped_by_deadline", 0),
                   "error": (r.get("error") or "")[:400]}
                  for r in runs]

    payload = {
        "config": {"grid": GRID, "n_agents": N_AGENTS, "steps": STEPS,
                   "episodes": EPISODES, "seeds": SEEDS, "arms": ARMS,
                   "impulse": IMPULSE, "harvest_yield": YIELD, "regen": REGEN,
                   "harvest_disabled": HARVEST_DISABLED, "action_map": ACT_MAP,
                   "eval_eps": EVAL_EPS, "random_eps": RANDOM_EPS,
                   "deadline_s": DEADLINE_S, "workers": workers,
                   "execution": "P1 parallel workers",
                   "frozen_equations": True, "reward_coefficients_frozen": True,
                   "hyperparameter_tuning": False},
        "wall_seconds": round(time.time() - t0, 1),
        "benchmark_worker_seconds": round(bench_wall, 1),
        "projected_total_seconds": round(projected, 1),
        "run_status": run_status,
        "initial_state_identical_across_arms": init_ok,
        "subsequent_divergence_B_vs_controls": div,
        "condition_summary": cond,
        "interpretation_gate": gate,
        "runs": runs,
    }
    _write_json_atomic(OUT, payload)

    print(f"\n[stage2a] wall={payload['wall_seconds']}s -> {OUT}")
    print("run status:")
    for r in run_status:
        print(f"  seed={r['seed']} arm={r['arm']} {r['status']} "
              f"ep={r['episodes_done']}/{EPISODES} eval={r['eval_done']}/{EVAL_EPS} "
              f"rand={r['random_done']}/{RANDOM_EPS} skipped={r['skipped_by_deadline']}")
    print(f"initial state identical across arms: {init_ok}")
    print("\n=== CONDITION SUMMARY (completed runs only) ===")
    print("arm  trainRec last3  evalRec evalElig discRate  ttp  patch  randRec ent0->ent1 wDelta")
    for a in ARMS:
        c = cond[a]
        ttp = c["eval_mean_time_to_discovery"]
        print(f"{a}   {(c['train_recovery_mean'] or 0):7.3f} {(c['train_recovery_last3'] or 0):6.3f}"
              f"  {(c['eval_recovery'] or 0):7.3f} {(c['eval_eligible_steps'] or 0):8.1f}"
              f" {(c['eval_discovery_rate'] or 0):7.2f} {('-' if ttp is None else '%.0f' % ttp):>4}"
              f" {(c['eval_steps_on_patch'] or 0):6.1f} {(c['random_recovery'] or 0):7.3f}"
              f"  {('%.2f' % (c['entropy_first'] or 0))}->{('%.2f' % (c['entropy_last'] or 0))}"
              f" {(c['actor_weight_delta_final'] or 0):.3f}")
    print(f"\n=== INTERPRETATION GATE ===\n{json.dumps(gate, indent=2)}")


if __name__ == "__main__":
    main()

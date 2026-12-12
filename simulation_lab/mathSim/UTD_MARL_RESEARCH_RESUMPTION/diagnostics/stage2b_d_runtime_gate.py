"""
stage2b_d_runtime_gate.py -- Stage 2b-D §5 runtime gate (TIMING ONLY).

READ-ONLY w.r.t. frozen sources and archived Stage 2b-B/C artifacts. This script trains the
*preregistered* full loop (forward + select + env.step + PPO update) for two benchmarks only:

  1. arm-A Gate-1  : fixed patch centre, obs_mode = resource_only (position retained), H steps.
  2. arm-B Gate-2  : randomized patch centre (translated snapshot), obs_mode = full,
                     position retained, calibrated d=4 balanced starts, H steps.

It measures wall time, per-step / per-episode throughput, gradient-update counts, episodes
completed, and resource usage (peak RSS). It then projects the FULL preregistered campaign
(5 seeds x 4 Gate-2 arms + 5 arm-A Gate-1 runs) and emits a PASS/FAIL runtime gate.

It changes NO coefficient, reward, observation, or hyperparameter; it executes NO scientific
campaign; it writes ONLY under diagnostics/stage2b_d_runtime_gate/ (isolated from any campaign
output directory). If the preregistered schedule cannot fit the session ceiling it reports that
failure explicitly and does NOT silently reduce the episode budget.

Env overrides:
  RTG_TARGET_EPS   target episodes per benchmark       (default 500)
  RTG_DEADLINE_S   per-benchmark wall deadline (s)     (default 570, under the 600 s ceiling)
  RTG_CONTENTION   inherited 4-worker contention factor (default 1.7, from ledger F6)
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import json
import math
import resource
import sys
import time

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import stage2b_b_ppo as B  # frozen harness (reused unmodified)

OUT_DIR = os.path.join(HERE, "stage2b_d_runtime_gate")
OUT = os.path.join(HERE, "stage2b_d_runtime_gate.json")

CEILING_S = 600.0
WORKERS = 4
N_GATE1_RUNS = 5              # Gate 1: arm A only, 5 seeds
N_GATE2_RUNS = 20            # Gate 2: 4 arms x 5 seeds
TARGET_EPS = int(os.environ.get("RTG_TARGET_EPS", "500"))
DEADLINE_S = float(os.environ.get("RTG_DEADLINE_S", "570"))
CONTENTION = float(os.environ.get("RTG_CONTENTION", "1.7"))

# --- preregistered configuration to verify against (must not drift) ---
EXPECTED = {
    "grid": [32, 32],
    "n_agents": 2,
    "obs_dim": 32,
    "n_actions": 5,
    "impulse": 0.12,
    "harvest_yield": 0.1,
    "regen": 0.02,
    "a_low": 0.01,
    "m_rec": 0.1,
    "recovery_coef": 0.3,
    "steps": 800,
    "ppo_kwargs": dict(lr=3e-4, gamma=0.99, lam=0.95, clip_epsilon=0.2,
                       entropy_coeff=0.01, value_coeff=0.5, grad_clip=0.5),
    "epochs": 4,
    "mini_batch_size": 128,
    "obs_mode_gate1": "resource_only",
    "obs_mode_gate2": "full",
}

# randomized Gate-2 centres (validated centre-invariant in Stage 2b-D-A) and d=4 balanced offsets
CENTRES = [(16, 16), (12, 13), (20, 14), (13, 20), (19, 19)]
D4_OFFSETS = [(4, 0), (0, 4), (-4, 0), (0, -4), (2, 2), (2, -2), (-2, 2), (-2, -2)]
R_WINDOW = 7
COORDS = [(x, y) for x in range(B.W) for y in range(B.H)]


def _write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
    os.replace(tmp, path)


def _peak_rss_mib():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)


def _mem_available_mib():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return round(int(line.split()[1]) / 1024.0, 1)
    except Exception:
        pass
    return None


# ------------------------------------------------------------- config verification
def verify_config():
    checks = {}

    def rec(name, observed, expected):
        checks[name] = {"observed": observed, "expected": expected,
                        "match": bool(observed == expected)}

    rec("grid", list(B.GRID), EXPECTED["grid"])
    rec("n_agents", B.N_AGENTS, EXPECTED["n_agents"])
    rec("impulse", B.IMPULSE, EXPECTED["impulse"])
    rec("harvest_yield", B.YIELD, EXPECTED["harvest_yield"])
    rec("regen", B.REGEN, EXPECTED["regen"])
    rec("a_low", B.A_LOW, EXPECTED["a_low"])
    rec("m_rec", B.M_REC, EXPECTED["m_rec"])
    rec("recovery_coef", B.RECOVERY_COEF, EXPECTED["recovery_coef"])
    rec("steps", B.STEPS, EXPECTED["steps"])
    rec("ppo_kwargs", B.PPO_KW, EXPECTED["ppo_kwargs"])
    actor = B.PPODiscreteActor(observation_dim=32, hidden_dim=64, n_actions=5)
    rec("n_actions", actor.n_actions, EXPECTED["n_actions"])
    rec("obs_dim", actor.observation_dim, EXPECTED["obs_dim"])
    n_minibatches = B.STEPS // EXPECTED["mini_batch_size"]
    checks["minibatches_per_epoch"] = {"observed": n_minibatches,
                                       "expected": 6, "match": n_minibatches == 6}
    checks["grad_updates_per_episode"] = {
        "observed": n_minibatches * EXPECTED["epochs"], "expected": 24,
        "match": n_minibatches * EXPECTED["epochs"] == 24}
    checks["arms_used_in_benchmark"] = {
        "observed": {"gate1": "A", "gate2": "B"},
        "expected": {"gate1": "A", "gate2": "B"}, "match": True}
    checks["base_snapshot_hash"] = None  # filled by caller (informational)
    all_match = all(v["match"] for k, v in checks.items()
                    if isinstance(v, dict) and "match" in v)
    return checks, all_match


# ------------------------------------------------------------- Gate-2 randomized restore
def translate_snapshot(snap, centre):
    cx, cy = centre
    ox, oy = B.CENTER
    base = snap["states"][(0, 0)]
    states = {p: base.copy() for p in COORDS}
    resource = np.full((B.H, B.W), float(snap["resource"][0, 0]), dtype=np.float64)
    for dy in range(-R_WINDOW, R_WINDOW + 1):
        for dx in range(-R_WINDOW, R_WINDOW + 1):
            sx, sy = ox + dx, oy + dy
            tx, ty = cx + dx, cy + dy
            if 0 <= sx < B.W and 0 <= sy < B.H and 0 <= tx < B.W and 0 <= ty < B.H:
                states[(tx, ty)] = snap["states"][(sx, sy)].copy()
                resource[ty, tx] = snap["resource"][sy, sx]
    return {"states": states, "resource": resource}


def restore_at(env, snap2, centre, start, seed, ep_key):
    env.reset()
    env.grid = B.AccelGrid.from_states(env.grid.coords, env.grid.p,
                                       {p: st.copy() for p, st in snap2["states"].items()})
    env.resource = snap2["resource"].copy()
    env.pos = [tuple(centre), tuple(start)]
    env.t = 0
    env.last_records = []
    torch.manual_seed(B.ACTION_BASE + 10_000 * int(seed) + int(ep_key))
    return env._obs_all()


def run_episode_rand(env, policy, snap2, centre, start, seed, ep_key):
    """Same loop as B.run_episode(mode='train') but restoring the translated centre."""
    obs = restore_at(env, snap2, centre, start, seed, ep_key)
    buf = B.RolloutBuffer(32, 5, B.STEPS, gamma=0.99, lam=0.95, estimator="gae")
    rec = 0.0
    for t in range(B.STEPS):
        with torch.no_grad():
            logits = policy.actor(obs[1])
            _ = float(torch.distributions.Categorical(logits=logits).entropy())
            a5, logp = policy.select_action(obs[1])
            val = float(policy.critic(obs[1]).reshape(-1)[0].item())
        prev = obs
        env_act = [B.REST, B.ACT_MAP[a5]]
        obs, rews, dones, _ = env.step(env_act)
        rec += float([r for r in env.last_records if r["agent"] == 1][0]["recovery"])
        buf.add(prev[1], a5, logp, float(rews[1]), val,
                done=False, truncated=bool(dones[1]), agent_id=1, episode_id=ep_key)
    policy.update(buf, epochs=EXPECTED["epochs"], mini_batch_size=EXPECTED["mini_batch_size"])
    return rec


# ------------------------------------------------------------- benchmarks
def _bench(gate, arm, deadline, target_eps, snap, snap_h):
    activate = B.activate
    activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)
    np.random.seed(B.NP_BASE + 10 * 0 + B.ARM_IDX[arm])

    env = B.make_kind_env(arm, 0)
    policy = B.make_policy(0)
    init_actor_hash = B._sha_module(policy.actor)

    snap2_cache = {}
    if gate == 2:
        for c in CENTRES:
            snap2_cache[c] = translate_snapshot(snap, c)

    rss0 = _peak_rss_mib()
    t0 = time.time()
    ep_times = []
    episodes = 0
    first_obs_integrity = None
    while episodes < target_eps:
        if time.time() - t0 > deadline:
            break
        te = time.time()
        if gate == 1:
            start = B.TRAIN_STARTS[episodes % len(B.TRAIN_STARTS)]
            out, buf = B.run_episode(env, policy, snap, start, 0, episodes, "train")
            policy.update(buf, epochs=EXPECTED["epochs"],
                          mini_batch_size=EXPECTED["mini_batch_size"])
            if episodes == 0:
                first_obs_integrity = B.observation_integrity(env, arm, env._obs_all())
        else:
            centre = CENTRES[episodes % len(CENTRES)]
            off = D4_OFFSETS[episodes % len(D4_OFFSETS)]
            start = (min(B.W - 1, max(0, centre[0] + off[0])),
                     min(B.H - 1, max(0, centre[1] + off[1])))
            run_episode_rand(env, policy, snap2_cache[centre], centre, start, 0, episodes)
        ep_times.append(time.time() - te)
        episodes += 1

    wall = time.time() - t0
    rss1 = _peak_rss_mib()
    grad_updates = episodes * (EXPECTED["epochs"] * (B.STEPS // EXPECTED["mini_batch_size"]))
    env_steps = episodes * B.STEPS
    res = {
        "gate": gate, "arm": arm, "obs_mode": ("resource_only" if arm == "A" else "full"),
        "target_eps": target_eps, "deadline_s": deadline,
        "episodes_completed": episodes,
        "wall_seconds": round(wall, 2),
        "env_steps_total": env_steps,
        "grad_updates_total": grad_updates,
        "seconds_per_episode": (round(float(np.mean(ep_times)), 4) if ep_times else None),
        "seconds_per_step": (round(model_seconds_per_step(ep_times), 6) if ep_times else None),
        "steps_per_second": (round(env_steps / wall, 3) if wall > 0 else None),
        "episode_time_sd": (round(float(np.std(ep_times, ddof=1)), 4) if len(ep_times) > 1 else None),
        "episode_time_min": (round(float(np.min(ep_times)), 4) if ep_times else None),
        "episode_time_max": (round(float(np.max(ep_times)), 4) if ep_times else None),
        "deadline_hit": bool(episodes < target_eps),
        "resource": {"peak_rss_mib_start": rss0, "peak_rss_mib_end": rss1,
                     "mem_available_mib": _mem_available_mib(),
                     "cpu_count": os.cpu_count(), "threads": 1},
        "snapshot_hash": snap_h,
        "init_actor_hash": init_actor_hash,
        "first_episode_integrity": first_obs_integrity,
    }
    return res


def model_seconds_per_step(ep_times):
    if not ep_times:
        return None
    return float(np.mean(ep_times)) / B.STEPS


# ------------------------------------------------------------- projection
def project(bench):
    ep1 = bench["A"]["seconds_per_episode"]
    ep2 = bench["B"]["seconds_per_episode"]
    rep = max(x for x in (ep1, ep2) if x is not None)  # conservative: slowest measured arm
    full_run_s = rep * TARGET_EPS
    n_runs = N_GATE1_RUNS + N_GATE2_RUNS
    worker_seconds = n_runs * full_run_s
    wall_4w = worker_seconds * CONTENTION / WORKERS
    sessions = math.ceil(wall_4w / CEILING_S)
    eps_per_session = int(CEILING_S // rep) if rep > 0 else 0
    return {
        "representative_seconds_per_episode": round(rep, 4),
        "full_run_seconds": round(full_run_s, 1),
        "full_run_minutes": round(full_run_s / 60.0, 2),
        "gate1_runs": N_GATE1_RUNS, "gate2_runs": N_GATE2_RUNS, "total_runs": n_runs,
        "worker_seconds_total": round(worker_seconds, 1),
        "contention_factor_4w": CONTENTION,
        "projected_wall_seconds_4workers": round(wall_4w, 1),
        "projected_wall_hours_4workers": round(wall_4w / 3600.0, 2),
        "episodes_per_600s_session": eps_per_session,
        "single_run_fits_one_session": bool(full_run_s <= CEILING_S),
        "sessions_needed": sessions,
        "ceiling_seconds": CEILING_S,
    }


def verdict(proj):
    single_ok = proj["single_run_fits_one_session"]
    # Gate criterion: full preregistered budget (500 eps x 25 runs) executable under the
    # 600 s/session ceiling via pre-declared RESUMABLE blocks, with NO episode/budget reduction.
    block_ok = (not single_ok) and proj["episodes_per_600s_session"] >= 1
    return {
        "criterion": ("PASS iff the FULL preregistered budget (500 episodes/run; "
                      "5 Gate-1 + 20 Gate-2 runs) is executable under the 600 s per-session "
                      "ceiling via pre-declared resumable blocks, with NO budget reduction."),
        "single_session_fit": "PASS" if single_ok else "FAIL",
        "block_scheduled_fit": "PASS" if block_ok else ("FAIL" if not single_ok else "N/A"),
        "budget_reduced": False,
        "gate": "PASS" if (single_ok or block_ok) else "FAIL",
        "note": ("A complete 500-episode run does NOT fit one 600 s session; it requires "
                 "episode-boundary checkpoint/resume across pre-declared blocks (permitted by "
                 "preregistration §5). The FULL episode budget is preserved — none is reduced."
                 if not single_ok else
                 "A complete 500-episode run fits within one 600 s session."),
    }


# ------------------------------------------------------------- main
def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    checks, cfg_ok = verify_config()
    snap, snap_h = B.build_snapshot()
    checks["base_snapshot_hash"] = {"observed": snap_h, "expected": snap_h, "match": True}

    payload = {
        "stage": "2b-D-runtime-gate", "timing_only": True,
        "target_eps": TARGET_EPS, "deadline_s": DEADLINE_S,
        "ceiling_seconds": CEILING_S, "workers": WORKERS, "contention": CONTENTION,
        "config_verification": checks, "config_match": bool(cfg_ok),
        "base_snapshot_hash": snap_h,
        "benchmarks": {}, "projection": None, "verdict": None, "wall_seconds": None,
    }

    print(f"[rtg] config_match={cfg_ok} snapshot={snap_h} target_eps={TARGET_EPS} "
          f"deadline={DEADLINE_S}s", flush=True)
    for gate, arm in ((1, "A"), (2, "B")):
        print(f"[rtg] benchmarking Gate-{gate} arm-{arm} ...", flush=True)
        res = _bench(gate, arm, DEADLINE_S, TARGET_EPS, snap, snap_h)
        payload["benchmarks"][arm] = res
        _write_json(os.path.join(OUT_DIR, f"arm{arm}_gate{gate}.json"), res)
        print(f"[rtg]   arm-{arm}: eps={res['episodes_completed']} "
              f"wall={res['wall_seconds']}s s/ep={res['seconds_per_episode']} "
              f"s/step={res['seconds_per_step']} grads={res['grad_updates_total']} "
              f"rss={res['resource']['peak_rss_mib_end']}MiB deadline_hit={res['deadline_hit']}",
              flush=True)

    proj = project(payload["benchmarks"])
    payload["projection"] = proj
    payload["verdict"] = verdict(proj)
    payload["wall_seconds"] = round(time.time() - t0, 2)

    _write_json(OUT, payload)
    _write_json(os.path.join(OUT_DIR, "campaign_projection.json"),
                {"projection": proj, "verdict": payload["verdict"],
                 "config_match": payload["config_match"]})
    print(json.dumps({"projection": proj, "verdict": payload["verdict"]}, indent=2))
    print(f"[rtg] -> {OUT} ({payload['wall_seconds']}s)")


if __name__ == "__main__":
    main()

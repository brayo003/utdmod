"""
memory_training_probe.py  --  READ-ONLY training-time instrumented probe.

Question: during ACTUAL PPO training, does nonzero memory ever enter the agent's
observation?  If it never does, then B_full and M_ablation receive byte-identical
observations and (given arm-independent seeding) train bit-identically -> their
checkpoints could not differ.  Since the checkpoints DO differ, the first action
divergence between B and M under the same run_seed pinpoints the moment memory
entered an observed cell.

Method: re-run the frozen `train_run` loop for B_full and M_ablation with the SAME
run_seed, recording (a) every action, (b) whole-grid max memory per step, and
(c) the memory channel actually presented to each agent.  Determinism means the two
action streams are identical until an observation differs.

No frozen file is modified.  Accelerated backend, single thread.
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

RES = "/home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION"
BUNDLE = os.path.join(RES, "UTD_STAGE_C_CALIBRATION")
for p in (os.path.join(BUNDLE, "scripts"),
          os.path.join(BUNDLE, "scripts", "MARL_LEARNING"),
          os.path.join(RES, "accelerated_backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

from stagec_backend import activate, limit_threads  # noqa: E402
from stagec_env import GRID, N_AGENTS, MAX_STEPS, make_env  # noqa: E402
from stagec_harness import (  # noqa: E402
    make_ppo, _seed_everything, N_ACTIONS, GAMMA, LAM, PPO_EPOCHS, MINI_BATCH,
)
from ppo_architecture import RolloutBuffer  # noqa: E402

MEM_IDX = [1 + 6 * k for k in range(5)]   # A,M,D,B,S blocks: memory entry per block


def train_instrumented(arm, run_seed, budget_steps, record_grid=True):
    """Exact mirror of stagec_harness.train_run, plus recording.  Returns trace."""
    _seed_everything(run_seed)
    env = make_env(arm, seed=run_seed, grid_size=GRID, n_agents=N_AGENTS,
                   max_steps=MAX_STEPS)
    agents = [make_ppo(env.obs_dim, seed=(int(run_seed) * 131 + i))
              for i in range(N_AGENTS)]
    episodes = max(1, int(budget_steps) // int(MAX_STEPS))

    actions_trace = []          # list of per-step action tuples
    maxM_trace = []             # whole-grid max memory per step (if record_grid)
    obsMem_trace = []           # max memory entry presented to any agent per step
    first_obs_mem = None        # (episode, step-in-episode) when obs memory > 0
    ep_memory_ever = []         # per-episode: did grid memory ever exceed 0
    ep_weight_checksums = []    # per-episode argument checksum of agent 0's actor
    ep_obs_checksums = []       # per-episode checksum of observed obs of agent 0

    for ep in range(episodes):
        obs = env.reset()
        bufs = [RolloutBuffer(env.obs_dim, N_ACTIONS, MAX_STEPS, gamma=GAMMA, lam=LAM,
                              estimator="gae") for _ in range(N_AGENTS)]
        ep_had_mem = False
        ep_obs_sum = 0.0
        for t in range(MAX_STEPS):
            ep_obs_sum += float(np.sum(obs[0]))
            mem_here = max(float(np.max(obs[i][MEM_IDX])) for i in range(N_AGENTS))
            if mem_here > 0.0 and first_obs_mem is None:
                first_obs_mem = (ep, t)
            actions, lps, vals = [], [], []
            for i in range(N_AGENTS):
                a, lp = agents[i].select_action(obs[i])
                with torch.no_grad():
                    v = agents[i].critic(torch.tensor(obs[i], dtype=torch.float32)).item()
                actions.append(a); lps.append(lp); vals.append(v)
            nobs, rews, dones, _ = env.step(actions)
            actions_trace.append(tuple(int(a) for a in actions))
            if record_grid:
                gmaxM = max(st.memory for st in env.grid.states.values())
                maxM_trace.append(float(gmaxM))
                if gmaxM > 0.0:
                    ep_had_mem = True
            obsMem_trace.append(mem_here)
            for i in range(N_AGENTS):
                bufs[i].add(obs[i], actions[i], lps[i], rews[i], vals[i],
                            done=False, truncated=bool(dones[i]))
            obs = nobs
            if dones[0]:
                break
        for i in range(N_AGENTS):
            agents[i].update(bufs[i], epochs=PPO_EPOCHS, mini_batch_size=MINI_BATCH)
        ep_memory_ever.append(bool(ep_had_mem))
        # checksum agent 0's actor parameters and observed obs this episode
        with torch.no_grad():
            wsum = float(sum(float(p.sum()) for p in agents[0].actor.parameters()))
            wsq = float(sum(float((p * p).sum()) for p in agents[0].actor.parameters()))
        ep_weight_checksums.append((wsum, wsq))
        ep_obs_checksums.append(round(ep_obs_sum, 6))

    return {
        "arm": arm, "run_seed": run_seed, "episodes": episodes,
        "n_steps": len(actions_trace),
        "actions_trace": actions_trace,
        "maxM_trace": maxM_trace,
        "obsMem_max": float(max(obsMem_trace)) if obsMem_trace else 0.0,
        "first_obs_mem": first_obs_mem,
        "episode_had_grid_memory": ep_memory_ever,
        "ep_weight_checksums": ep_weight_checksums,
        "ep_obs_checksums": ep_obs_checksums,
        "grid_maxM_overall": float(max(maxM_trace)) if maxM_trace else 0.0,
    }


def main():
    activate("accelerated")
    limit_threads(1)
    torch.set_num_threads(1)
    budget = int(os.environ.get("BUDGET_STEPS", "10000"))
    seed = int(os.environ.get("RUN_SEED", "0"))
    t0 = time.time()
    print(f"[train-probe] budget={budget} seed={seed} (B_full then M_ablation) ...",
          flush=True)

    b = train_instrumented("B_full", seed, budget, record_grid=True)
    print(f"  B_full: n_steps={b['n_steps']} grid_maxM={b['grid_maxM_overall']:.8f} "
          f"obsMem_max={b['obsMem_max']:.8f} first_obs_mem={b['first_obs_mem']} "
          f"eps_with_mem={sum(b['episode_had_grid_memory'])}/{b['episodes']} "
          f"({time.time()-t0:.0f}s)", flush=True)
    m = train_instrumented("M_ablation", seed, budget, record_grid=False)
    print(f"  M_ablation: n_steps={m['n_steps']} obsMem_max={m['obsMem_max']:.8f} "
          f"first_obs_mem={m['first_obs_mem']} ({time.time()-t0:.0f}s)", flush=True)

    # first divergence of the action streams
    n = min(len(b["actions_trace"]), len(m["actions_trace"]))
    first_div = None
    n_div = 0
    for k in range(n):
        if b["actions_trace"][k] != m["actions_trace"][k]:
            if first_div is None:
                first_div = k
            n_div += 1
    first_div_ep = None if first_div is None else (first_div // MAX_STEPS,
                                                   first_div % MAX_STEPS)

    # per-episode weight / obs checksum divergence between B and M
    first_w_div_ep = None
    first_obs_div_ep = None
    for ep in range(min(len(b["ep_weight_checksums"]), len(m["ep_weight_checksums"]))):
        if b["ep_weight_checksums"][ep] != m["ep_weight_checksums"][ep] and first_w_div_ep is None:
            first_w_div_ep = ep
        if b["ep_obs_checksums"][ep] != m["ep_obs_checksums"][ep] and first_obs_div_ep is None:
            first_obs_div_ep = ep

    out = {
        "budget_steps": budget, "run_seed": seed,
        "B_full": {k: v for k, v in b.items()
                   if k not in ("actions_trace", "ep_weight_checksums", "ep_obs_checksums")},
        "M_ablation": {k: v for k, v in m.items()
                       if k not in ("actions_trace", "ep_weight_checksums", "ep_obs_checksums")},
        "action_stream_len": n,
        "first_action_divergence_step": first_div,
        "first_action_divergence_episode_step": first_div_ep,
        "n_divergent_steps": n_div,
        "first_obs_checksum_divergence_episode": first_obs_div_ep,
        "first_weight_divergence_episode": first_w_div_ep,
        "first_episode_with_grid_memory": (
            None if not any(b["episode_had_grid_memory"])
            else b["episode_had_grid_memory"].index(True)),
        "B_episode_obs_checksums": b["ep_obs_checksums"],
        "M_episode_obs_checksums": m["ep_obs_checksums"],
        "B_episode_weight_checksums": b["ep_weight_checksums"],
        "M_episode_weight_checksums": m["ep_weight_checksums"],
        "first_obs_mem_step_for_B": (
            None if b["first_obs_mem"] is None
            else b["first_obs_mem"][0] * MAX_STEPS + b["first_obs_mem"][1]),
        "wall_seconds": round(time.time() - t0, 1),
    }
    outp = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        f"memory_training_probe_seed{seed}.json")
    with open(outp, "w") as f:
        json.dump(out, f, indent=2)

    print("\n[RESULT]")
    print(f"  grid max memory during training      : {b['grid_maxM_overall']:.8f}")
    print(f"  max memory entry shown to an agent   : {b['obsMem_max']:.8f}")
    print(f"  first step obs-memory > 0 (B)        : {b['first_obs_mem']}")
    print(f"  first episode with grid memory       : {out['first_episode_with_grid_memory']}")
    print(f"  first B-vs-M obs-checksum divergence : episode "
          f"{first_obs_div_ep}")
    print(f"  first B-vs-M WEIGHT divergence       : episode {first_w_div_ep}")
    print(f"  first B-vs-M action divergence step  : {first_div} "
          f"(episode,step-in-ep)={first_div_ep}")
    print(f"  divergent steps among {n}            : {n_div}")
    print(f"  wall={out['wall_seconds']}s -> {outp}")


if __name__ == "__main__":
    main()

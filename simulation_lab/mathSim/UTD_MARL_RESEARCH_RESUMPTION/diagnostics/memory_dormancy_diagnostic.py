"""
memory_dormancy_diagnostic.py  --  READ-ONLY diagnostic for the Stage C
"memory is zero everywhere yet B_full != M_ablation" contradiction.

Nothing frozen is modified. Works only on:
  * the saved training checkpoints (stagec_calibration/*/_state/*.ckpt.pt),
  * the frozen env / substrate read-only,
  * the activated accelerated backend (swappable to reference for a parity check).

It answers, in order:
  PART 1  Eval-window whole-grid fields: does memory (or activation) ever exceed
          the formation threshold anywhere on the grid while the trained policies
          are replayed?  Also records the memory-formation *timer*.
  PART 2  Exact observation-mask check: does m_ablation merely zero the M channel,
          leaving every other entry byte-identical?  Are rewards identical?
  PART 3  Substrate capability check: under SUSTAINED harvesting at a fixed cell,
          can the substrate form nonzero memory at all?  Compared on BOTH the
          accelerated and the reference backend (backend-parity of memory).

Usage:  python memory_dormancy_diagnostic.py
Output: memory_dormancy_diagnostic.json  (next to this file) + console report.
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

from stagec_backend import activate, limit_threads, active_backend  # noqa: E402
from stagec_env import GRID, N_AGENTS, MAX_STEPS, make_env  # noqa: E402
from stagec_harness import make_ppo, N_ACTIONS  # noqa: E402
from stagec_ckpt_harness import restore_agents  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "memory_dormancy_diagnostic.json")
THRESH = 0.012            # JParams.memoryFormationThreshold
QUALIFY_S = 10.0          # JParams.memoryQualificationSeconds
DT = 0.25                 # JParams.INTEGRATION_DT_SECONDS
QUALIFY_STEPS = int(QUALIFY_S / DT)   # consecutive steps activation must stay >= THRESH
MEM_CHANNEL_IDX = [1 + 6 * k for k in range(5)]   # memory entry in self + 4 neighbour blocks


# --------------------------------------------------------------------------------------
def load_agents(arm, seed):
    agents = [make_ppo(32, seed=i) for i in range(N_AGENTS)]
    ckpt = os.path.join(RES, "stagec_calibration", "session1", "_state",
                        f"{arm}__seed{seed}.ckpt.pt")
    restore_agents(agents, torch.load(ckpt, map_location="cpu", weights_only=False)["state"])
    return agents


def _probs(agent, obs):
    with torch.no_grad():
        pr = torch.softmax(agent.actor(obs), dim=-1).cpu().numpy().astype(np.float64)
    return pr / pr.sum()


def grid_field_stats(env):
    """Whole-grid stats over the substrate state dictionary (read-only)."""
    mem = np.array([st.memory for st in env.grid.states.values()], dtype=np.float64)
    act = np.array([st.activation for st in env.grid.states.values()], dtype=np.float64)
    mt = np.array([st.memoryTimerSeconds for st in env.grid.states.values()],
                  dtype=np.float64)
    return {
        "maxA": float(act.max()), "maxM": float(mem.max()),
        "minM": float(mem.min()), "meanM": float(mem.mean()),
        "cellsA_ge_thresh": int((act >= THRESH).sum()),
        "cellsM_gt_0": int((mem > 0.0).sum()),
        "maxMemoryTimerSeconds": float(mt.max()),
        "maxMemoryGate": float(min(1.0, max(0.0, (mt.max() - QUALIFY_S) /
                                        max(1e-6, 5.0)))),
    }


# ======================================================================================
# PART 1: eval-window replay of the trained policies, whole-grid instrumentation
# ======================================================================================
def part1_eval_whole_grid(arm, seed=0, episodes=2):
    agents = load_agents(arm, seed)
    rng = np.random.default_rng([16000, 424242])
    agg = {"maxA": 0.0, "maxM": 0.0, "cellsA_ge_thresh_max": 0,
           "cellsM_gt_0_max": 0, "maxMemoryTimerSeconds": 0.0,
           "maxObsMemoryChannel": 0.0, "steps": 0}
    for ep in range(episodes):
        env = make_env(arm, seed=16000 + 7000 + ep, grid_size=GRID,
                       n_agents=N_AGENTS, max_steps=MAX_STEPS)
        obs = env.reset()
        for _ in range(MAX_STEPS):
            acts = [int(rng.choice(N_ACTIONS, p=_probs(agents[i], obs[i]))) for i in
                    range(N_AGENTS)]
            obs, rews, dones, _ = env.step(acts)
            s = grid_field_stats(env)
            agg["maxA"] = max(agg["maxA"], s["maxA"])
            agg["maxM"] = max(agg["maxM"], s["maxM"])
            agg["cellsA_ge_thresh_max"] = max(agg["cellsA_ge_thresh_max"],
                                              s["cellsA_ge_thresh"])
            agg["cellsM_gt_0_max"] = max(agg["cellsM_gt_0_max"], s["cellsM_gt_0"])
            agg["maxMemoryTimerSeconds"] = max(agg["maxMemoryTimerSeconds"],
                                               s["maxMemoryTimerSeconds"])
            # memory actually presented to the agent (memory entries are idx 1+6k)
            for i in range(N_AGENTS):
                mem_entries = obs[i][MEM_CHANNEL_IDX]
                agg["maxObsMemoryChannel"] = max(agg["maxObsMemoryChannel"],
                                                 float(np.max(mem_entries)))
            agg["steps"] += 1
            if dones[0]:
                break
    agg["backend"] = active_backend()
    return agg


# ======================================================================================
# PART 2: exact observation-mask verification on a shared deterministic trajectory
# ======================================================================================
def part2_mask_check(seed=0, steps=60):
    """Run the SAME action sequence through full / m_ablation / resource_only envs.

    The env is deterministic given (seed, actions), so any state and reward is shared.
    We then compare the observation vectors element-by-element.
    """
    # fixed, reproducible action sequence (harvest-heavy to exercise the substrate)
    rng = np.random.default_rng([seed, 777])
    acts_seq = rng.integers(0, N_ACTIONS, size=(steps, N_AGENTS))

    def rollout(mode):
        env = make_env(mode, seed=seed, grid_size=GRID, n_agents=N_AGENTS,
                       max_steps=MAX_STEPS)
        obs = env.reset()
        obs_hist, rew_hist, act_hist = [np.stack(obs)], [], []
        for t in range(steps):
            obs, rews, dones, _ = env.step([int(a) for a in acts_seq[t]])
            obs_hist.append(np.stack(obs))
            rew_hist.append(np.array(rews))
            act_hist.append(np.array([env.grid.states[tuple(p)].activation
                                      for p in env.pos]))
        return np.stack(obs_hist), np.stack(rew_hist), np.stack(act_hist), env

    o_full, r_full, a_full, env_full = rollout("B_full")
    o_mabl, r_mabl, _, _ = rollout("M_ablation")
    o_res, r_res, _, _ = rollout("A_resource_only")

    diff_full_m = o_full - o_mabl
    # expected memory-entry indices in the 32-vector: 1,7,13,19,25 (memory of 5 blocks)
    mem_idx = [1 + 6 * k for k in range(5)]
    other_idx = [j for j in range(o_full.shape[-1]) if j not in mem_idx]
    mem_diff = np.abs(diff_full_m[..., mem_idx])
    other_diff = np.abs(diff_full_m[..., other_idx])
    # m_ablation vs full: memory channel must be fully zeroed in m_abl
    mabl_mem = np.abs(o_mabl[..., mem_idx])
    # resource_only: every substrate field must be zeroed (indices 0..4 mod 6 except pos)
    sub_idx = []
    for blk in range(5):
        for k in range(5):          # A,M,D,B,S within each block
            sub_idx.append(blk * 6 + k)
    res_zero_ok = bool(np.all(np.abs(o_res[..., sub_idx]) == 0.0))

    return {
        "shared_rewards_identical_full_vs_mablation": bool(np.array_equal(r_full, r_mabl)),
        "shared_rewards_identical_full_vs_resourceonly": bool(np.array_equal(r_full, r_res)),
        "full_vs_mablation_memory_channel_max_abs_diff": float(mem_diff.max()),
        "full_vs_mablation_other_channels_max_abs_diff": float(other_diff.max()),
        "mablation_memory_channel_always_zero": bool(np.all(mabl_mem == 0.0)),
        "resource_only_substrate_all_zero": res_zero_ok,
        "memory_channel_index_checked": mem_idx,
        "grid_max_activation_over_trajectory": float(a_full.max()),
    }


# ======================================================================================
# PART 3: substrate capability + backend parity -- can memory form at all?
# ======================================================================================
def part3_forming_check(backend="accelerated", steps=MAX_STEPS, both_agents_harvest=True):
    activate(backend)
    limit_threads(1)
    env = make_env("B_full", seed=0, grid_size=GRID, n_agents=N_AGENTS,
                   max_steps=steps)
    env.reset()
    traj = []
    for t in range(steps):
        # both agents stand still and HARVEST every step at their start cells
        env.step([0, 0] if both_agents_harvest else [0, 1])
        s = grid_field_stats(env)
        traj.append(s)
    mx = lambda k: max(x[k] for x in traj)
    # first step at which memory becomes > 0 anywhere
    first_m = next((i for i, x in enumerate(traj) if x["maxM"] > 0.0), None)
    first_gate = next((i for i, x in enumerate(traj) if x["maxMemoryGate"] > 0.0), None)
    return {
        "backend": backend,
        "steps": steps,
        "max_activation": mx("maxA"),
        "max_memory": mx("maxM"),
        "final_memory": traj[-1]["maxM"],
        "cellsM_gt_0_final": traj[-1]["cellsM_gt_0"],
        "max_memory_timer_seconds": mx("maxMemoryTimerSeconds"),
        "max_memory_gate": mx("maxMemoryGate"),
        "first_step_memory_gt_0": first_m,
        "first_step_gate_gt_0": first_gate,
        "qualification_steps_needed": QUALIFY_STEPS,
        "final_positions": [list(map(int, p)) for p in env.pos],
        # capture a few checkpoints of activation at the harvest cell
        "harvest_cell_activation_series": [round(traj[i]["maxA"], 6)
                                           for i in (0, 10, 39, 40, 60, 100, 250, 499)
                                           if i < len(traj)],
        "harvest_cell_memory_series": [round(traj[i]["maxM"], 8)
                                       for i in (0, 10, 39, 40, 60, 100, 250, 499)
                                       if i < len(traj)],
    }


# ======================================================================================
def main():
    t0 = time.time()
    report = {}

    # ---- PART 1 -------------------------------------------------------------------
    print("[PART 1] eval-window whole-grid replay (accelerated backend) ...", flush=True)
    activate("accelerated")
    limit_threads(1)
    torch.set_num_threads(1)
    p1 = {}
    for arm in ("B_full", "M_ablation"):
        p1[arm] = part1_eval_whole_grid(arm, seed=0, episodes=2)
        s = p1[arm]
        print(f"  {arm:<12} maxA={s['maxA']:.5f} maxM={s['maxM']:.8f} "
              f"cellsA>=0.012={s['cellsA_ge_thresh_max']} cellsM>0={s['cellsM_gt_0_max']} "
              f"maxMemTimer={s['maxMemoryTimerSeconds']:.2f}s "
              f"maxObsMem={s['maxObsMemoryChannel']:.8f}", flush=True)
    report["part1_eval_whole_grid"] = p1

    # ---- PART 2 -------------------------------------------------------------------
    print("\n[PART 2] exact observation-mask + reward invariance check ...", flush=True)
    p2 = part2_mask_check()
    report["part2_mask_check"] = p2
    for k, v in p2.items():
        print(f"  {k}: {v}", flush=True)

    # ---- PART 3 -------------------------------------------------------------------
    print("\n[PART 3] substrate memory-formation capability (sustained harvest) ...",
          flush=True)
    p3 = {}
    for be in ("accelerated", "reference"):
        p3[be] = part3_forming_check(be)
        s = p3[be]
        print(f"  {be:<12} maxA={s['max_activation']:.5f} maxM={s['max_memory']:.8f} "
              f"cellsM>0(final)={s['cellsM_gt_0_final']} "
              f"maxTimer={s['max_memory_timer_seconds']:.2f}s "
              f"maxGate={s['max_memory_gate']:.3f} "
              f"firstM>0 step={s['first_step_memory_gt_0']}", flush=True)
    report["part3_forming_check"] = p3

    report["_meta"] = {
        "wall_seconds": round(time.time() - t0, 1),
        "backend_final": active_backend(),
        "threshold": THRESH,
        "qualification_seconds": QUALIFY_S,
        "qualification_steps": QUALIFY_STEPS,
        "dt": DT,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT + ".tmp", "w") as f:
        json.dump(report, f, indent=2)
    os.replace(OUT + ".tmp", OUT)
    print(f"\n[done] wall={report['_meta']['wall_seconds']}s -> {OUT}", flush=True)


if __name__ == "__main__":
    main()

"""
stage0_regime_scan.py  --  READ-ONLY Stage 0 mechanism regime scan.

Question: under what TASK parameters (harvest yield, resource regeneration, impulse
magnitude) does the EXISTING memory mechanism (a) form, (b) persist, (c) reach
recovery eligibility (A<0.01 & M>0.1), and (d) become accessible to an agent?

Boundaries honoured:
  * Substrate equations / memory thresholds are NOT modified (JParams untouched).
  * Only task-level constructor arguments are varied (impulse, regen, harvest_yield).
  * Scripted policies only -- NO PPO, NO training.
  * Frozen files are imported read-only; nothing is written outside diagnostics/.
  * Bounded by a wall-clock deadline (default 540 s).

Metrics are reported SEPARATELY per the review:
  formation   : max M, frac(M>0), frac(M>=0.03), frac(M>0.1)
  persistence : final-grid fractions + peak
  recovery    : recovery-eligible agent-steps (A<0.01 & M>0.1), recovery reward captured
  access      : max M presented at agent cell or 4 neighbours; M at harvest; hit-rate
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
from faithful_marl_env import FaithfulMARLEnv, HARVEST, REST, MOVE_DELTA  # noqa: E402

GRID = (32, 32)
N_AGENTS = 2
MAX_STEPS = 500
FORM_STEPS = 120          # for the form_then_rest recovery probe
MEM_GE_003 = 0.03         # sStableMemoryMin (formation / stability marker)
MEM_GT_010 = 0.1          # recovery reward gate
A_LOW = 0.01              # recovery reward gate (activation must be below this)
DEADLINE_S = float(os.environ.get("STAGE0_DEADLINE_S", "540"))

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "stage0_regime_scan.json")


# ------------------------------------------------------------------ task-param env
def make_task_env(impulse, regen, yield_, seed=0):
    return FaithfulMARLEnv(grid_size=GRID, n_agents=N_AGENTS, max_steps=MAX_STEPS,
                           impulse_magnitude=impulse, resource_regen_rate=regen,
                           harvest_yield=yield_, obs_mode="full", seed=seed)


# ------------------------------------------------------------------ scripted policies
def policy_stay(env, i):
    return HARVEST


def policy_form_then_rest(env, i):
    return HARVEST if env.t < FORM_STEPS else REST


def policy_greedy(env, i):
    """Realistic: harvest if the cell is worth it, else move to richest neighbour."""
    w, h = env.w, env.h
    x, y = env.pos[i]
    cur = float(env.resource[y, x])
    if cur >= 0.5 * env.harvest_yield:
        return HARVEST
    best_r, best_a = -1.0, None
    for a, (dx, dy) in MOVE_DELTA.items():
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h:
            r = float(env.resource[ny, nx])
            if r > best_r:
                best_r, best_a = r, a
    if best_a is not None and best_r > cur:
        return best_a
    return HARVEST


POLICIES = {"greedy": policy_greedy,
            "form_then_rest": policy_form_then_rest,
            "stay": policy_stay}


# ------------------------------------------------------------------ one rollout
def run_rollout(impulse, regen, yield_, policy_name):
    env = make_task_env(impulse, regen, yield_)
    env.reset()
    pol = POLICIES[policy_name]
    h, w = env.h, env.w

    peak = {"maxM": 0.0, "frac_gt0": 0.0, "frac_ge003": 0.0, "frac_gt01": 0.0,
            "maxA": 0.0, "maxTimer": 0.0}
    final = {}
    formation_step = None
    rec_eligible = 0          # agent-steps A<0.01 & M>0.1
    agent_on_M_gt01 = 0       # agent-steps standing on M>0.1
    rec_reward = 0.0
    obs_M_max = 0.0           # max M among agent cell + 4 neighbours (accessibility)
    harv_M_sum = 0.0
    harv_n = 0
    yield_total = 0.0
    return_total = 0.0
    n_agent_steps = 0

    for _ in range(MAX_STEPS):
        actions = [pol(env, i) for i in range(N_AGENTS)]
        obs, rews, dones, _ = env.step(actions)

        mem = np.array([st.memory for st in env.grid.states.values()], dtype=np.float64)
        act = np.array([st.activation for st in env.grid.states.values()], dtype=np.float64)
        tim = np.array([st.memoryTimerSeconds for st in env.grid.states.values()],
                       dtype=np.float64)
        m_max = float(mem.max())
        peak["maxM"] = max(peak["maxM"], m_max)
        peak["frac_gt0"] = max(peak["frac_gt0"], float((mem > 0).mean()))
        peak["frac_ge003"] = max(peak["frac_ge003"], float((mem >= MEM_GE_003).mean()))
        peak["frac_gt01"] = max(peak["frac_gt01"], float((mem > MEM_GT_010).mean()))
        peak["maxA"] = max(peak["maxA"], float(act.max()))
        peak["maxTimer"] = max(peak["maxTimer"], float(tim.max()))
        if formation_step is None and m_max > 0.0:
            formation_step = env.t

        # per-agent accessibility / recovery / harvest memory
        for i in range(N_AGENTS):
            x, y = env.pos[i]
            st = env.grid.states[(x, y)]
            m_here, a_here = st.memory, st.activation
            obs_M_max = max(obs_M_max, m_here)
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h:
                    obs_M_max = max(obs_M_max, env.grid.states[(nx, ny)].memory)
            if m_here > MEM_GT_010:
                agent_on_M_gt01 += 1
                if a_here < A_LOW:
                    rec_eligible += 1
            if actions[i] == HARVEST:
                harv_n += 1
                harv_M_sum += m_here
            n_agent_steps += 1
        # exact recovery reward from the env's own record side channel
        for rec in env.last_records:
            rec_reward += float(rec["recovery"])
            yield_total += float(rec["yield"])
            return_total += float(rec["total"])

        final = {"maxM": m_max,
                 "frac_gt0": float((mem > 0).mean()),
                 "frac_ge003": float((mem >= MEM_GE_003).mean()),
                 "frac_gt01": float((mem > MEM_GT_010).mean()),
                 "maxA": float(act.max())}
        if dones[0]:
            break

    n = max(1, n_agent_steps)
    return {
        "impulse": impulse, "regen": regen, "yield": yield_, "policy": policy_name,
        "steps": env.t,
        "formation_step": formation_step,
        # formation
        "peak_maxM": peak["maxM"], "peak_maxA": peak["maxA"],
        "peak_frac_gt0": peak["frac_gt0"],
        "peak_frac_ge003": peak["frac_ge003"],
        "peak_frac_gt01": peak["frac_gt01"],
        "peak_maxMemoryTimer": peak["maxTimer"],
        # persistence (final grid)
        "final_maxM": final.get("maxM", 0.0),
        "final_frac_gt0": final.get("frac_gt0", 0.0),
        "final_frac_ge003": final.get("frac_ge003", 0.0),
        "final_frac_gt01": final.get("frac_gt01", 0.0),
        # recovery
        "recovery_eligible_agentsteps": rec_eligible,
        "recovery_eligible_frac": rec_eligible / n,
        "agentsteps_on_M_gt01": agent_on_M_gt01,
        "recovery_hit_rate_given_M": (rec_eligible / agent_on_M_gt01
                                      if agent_on_M_gt01 else 0.0),
        "recovery_reward_total": rec_reward,
        "recovery_reward_per_agentstep": rec_reward / n,
        # access / economics
        "obs_M_max": obs_M_max,
        "mean_M_at_harvest": (harv_M_sum / harv_n) if harv_n else 0.0,
        "harvest_frac": harv_n / n,
        "yield_per_agentstep": yield_total / n,
        "return_per_agentstep": return_total / n,
        "recovery_share_of_return": (rec_reward / return_total
                                     if return_total > 0 else 0.0),
    }


def classify(r):
    forms = r["peak_maxM"] >= MEM_GE_003
    recovers = r["recovery_eligible_agentsteps"] > 0
    accessible = r["obs_M_max"] > MEM_GT_010
    functional = recovers and accessible and r["recovery_reward_total"] > 0.0
    return {
        "forms": bool(forms),
        "recovery_eligible": bool(recovers),
        "accessible": bool(accessible),
        "functional_recovery_signal": bool(functional),
    }


# ------------------------------------------------------------------ verification
def verification_trace():
    """Confirm the depletion/incentive claim numerically on the frozen env."""
    env = make_task_env(0.037, 0.02, 10.0)
    env.reset()
    x, y = env.pos[0]
    rows = []
    for _ in range(14):
        before = float(env.resource[y, x])
        env.step([HARVEST, HARVEST])
        after = float(env.resource[y, x])
        st = env.grid.states[(x, y)]
        rows.append({"step": env.t, "res_before": before, "res_after": after,
                     "yield": float(env.last_records[0]["yield"]),
                     "harvest_reward": float(env.last_records[0]["harvest"]),
                     "A_here": float(st.activation), "M_here": float(st.memory)})
    return rows


def main():
    t0 = time.time()
    activate("accelerated")
    limit_threads(1)
    torch.set_num_threads(1)

    print("=== VERIFICATION: default yield=10, regen=0.02, stay-harvest at one cell ===")
    vt = verification_trace()
    for r in vt:
        print(f"  t={r['step']:>2} res={r['res_before']:.2f}->{r['res_after']:.2f} "
              f"yield={r['yield']:.2f} harvest_r={r['harvest_reward']:.2f} "
              f"A={r['A_here']:.4f} M={r['M_here']:.6f}")
    print("  NOTE: impulse is injected on HARVEST even when yield=0 (incentive, not capability).\n")

    impulses = [0.037, 0.12]
    yields = [0.1, 1.0, 10.0]
    regens = [0.02, 1.0, 5.0]
    combos = [{"impulse": im, "regen": rg, "yield": yv}
              for yv in yields for rg in regens for im in impulses]  # low-yield first

    results = []
    skipped = 0
    for cfg in combos:
        for pname in ("greedy", "form_then_rest", "stay"):
            if time.time() - t0 > DEADLINE_S:
                skipped += 1
                continue
            r = run_rollout(cfg["impulse"], cfg["regen"], cfg["yield"], pname)
            r["class"] = classify(r)
            results.append(r)

    payload = {
        "config": {"grid": GRID, "n_agents": N_AGENTS, "max_steps": MAX_STEPS,
                   "form_steps": FORM_STEPS, "impulses": impulses, "yields": yields,
                   "regens": regens, "deadline_s": DEADLINE_S,
                   "substrate_equations_frozen": True, "training": False},
        "verification_trace": vt,
        "n_rollouts": len(results), "skipped_by_deadline": skipped,
        "wall_seconds": round(time.time() - t0, 1),
        "results": results,
    }
    with open(OUT + ".tmp", "w") as f:
        json.dump(payload, f, indent=2)
    os.replace(OUT + ".tmp", OUT)

    # ---- console: compact regime table (greedy = realistic policy) ----
    def show(policy):
        print(f"\n=== POLICY: {policy} ===")
        hdr = ("yield  regen impulse | peakM finalM  f>0   f>=.03 f>.1 | "
               "recElig recRew | obsMax | formStep | forms recov access func")
        print(hdr)
        for r in results:
            if r["policy"] != policy:
                continue
            c = r["class"]
            print(f"{r['yield']:>5} {r['regen']:>6} {r['impulse']:>7} | "
                  f"{r['peak_maxM']:.4f} {r['final_maxM']:.4f} "
                  f"{r['final_frac_gt0']:.3f} {r['final_frac_ge003']:.3f} "
                  f"{r['final_frac_gt01']:.3f} | "
                  f"{r['recovery_eligible_agentsteps']:>7} {r['recovery_reward_total']:>9.3f} | "
                  f"{r['obs_M_max']:.3f} | {str(r['formation_step']):>8} | "
                  f"{int(c['forms'])} {int(c['recovery_eligible'])} "
                  f"{int(c['accessible'])} {int(c['functional_recovery_signal'])}")

    for pol in ("greedy", "form_then_rest", "stay"):
        show(pol)

    print(f"\n[stage0] rollouts={len(results)} skipped={skipped} "
          f"wall={payload['wall_seconds']}s -> {OUT}")


if __name__ == "__main__":
    main()

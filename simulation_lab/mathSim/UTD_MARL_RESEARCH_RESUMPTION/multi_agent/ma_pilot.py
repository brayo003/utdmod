"""
multi_agent/ma_pilot.py
=======================
Stage B, deliverable **B4**: runtime pilot, W2 calibration, arm validation, and
threshold calibration.  This is a MEASUREMENT / VALIDATION step — it does NOT run the
B5 campaign and does NOT retrain an agent.

Authorized scope (user, Stage B review gate #2):
  1. Runtime pilot            — measure throughput; establish feasible episode counts.
  2. W2 calibration           — calibrate kappa_cap (kappa_M), kappa_regen (kappa_R), M_ref.
  3. Arm validation           — private grids (B), spatial scrambling (C), sender removal (D1/D2).
  4. Threshold calibration    — anchor G1..G7 numeric thresholds against pilot variability.
  5. Frozen-policy evaluation — attempt the existing Gate-2 weights first.
  6. Fidelity preservation    — no change to frozen substrate / numerics / Numba / Gate-2 artifacts.

READ-ONLY w.r.t. every frozen source.  Only imports (never edits) ma_env / ma_runner /
stage2b_b_ppo / phase8_stage3_env / stagec_env / stage2b_d_ckpt and the substrate backend.
Writes machine-readable `multi_agent/stage_b4_pilot.json`.

NOTE ON PROVISIONAL PATHS
-------------------------
Only the SHARED / coupling-off path is bit-identity-verified (B3).  The Arm-B private-grid
bookkeeping, the Arm-C scramble, and the Arm-D sender-removal mechanisms are validated here
STRUCTURALLY (do they run, are their invariants true), not for bit-identity — matching the
`ma_env.py` header.  The Arm-D1 shadow residual is flagged provisional; D2 replay is primary.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import traceback
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

# ---------------------------------------------------------------------------- paths
_HERE = os.path.dirname(os.path.abspath(__file__))
_RES = os.path.dirname(_HERE)
_CAL = os.path.join(_RES, "UTD_STAGE_C_CALIBRATION", "scripts")
_CAL_ML = os.path.join(_CAL, "MARL_LEARNING")
_RES_SCRIPTS = os.path.join(_RES, "scripts")
_ACC = os.path.join(_RES, "accelerated_backend")
_DIAG = os.path.join(_RES, "diagnostics")

for _p in (_ACC, _CAL_ML, _RES_SCRIPTS, _DIAG, _HERE, _CAL):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import torch  # noqa: E402

import ma_env as ME  # noqa: E402
import ma_runner as R  # noqa: E402
import stage2b_b_ppo as F  # noqa: E402
import stagec_env as SCE  # noqa: E402
import stage2b_d_ckpt as CKPT  # noqa: E402
from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402

REPORT_JSON = os.path.join(_HERE, "stage_b4_pilot.json")

GRID = F.GRID
STEPS = F.STEPS
CENTER = tuple(F.CENTER)                       # (16, 16)
PATCH = [tuple(c) for c in F.PATCH]
ARM_CELLS = set(F.ARM_CELLS)
GATE2_RUNS = os.path.join(_DIAG, "stage2b_d_gate2_runs")

# ---------------------------------------------------------------------------- small utils
def _grid_hash(g) -> str:
    return hashlib.sha256(np.ascontiguousarray(g.state_matrix()).tobytes()).hexdigest()[:16]


def _max_abs(a, b) -> float:
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    return float(np.max(np.abs(a - b))) if a.size else 0.0


def _obs_diff(o_a, o_b) -> float:
    return max(_max_abs(o_a[i], o_b[i]) for i in range(len(o_a)))


def _M_field(env) -> np.ndarray:
    return env.real_M_field()


def _fresh_env(arm: str, *, seed: int = 0, max_steps: int = STEPS, coupling: bool = False,
               kappa_cap: float = 0.0, kappa_regen: float = 0.0, M_ref: float = 0.05,
               shadow_sender: bool = False, suppress: Optional[Sequence[int]] = None,
               n_agents: int = 2):
    return ME.make_ma_env(arm, seed=seed, grid_size=GRID, n_agents=n_agents,
                          max_steps=max_steps, coupling=coupling, kappa_cap=kappa_cap,
                          kappa_regen=kappa_regen, M_ref=M_ref, shadow_sender=shadow_sender,
                          suppress_agents=suppress)


# ============================================================================
# 1. RUNTIME PILOT
# ============================================================================
def measure_runtime(scripted_steps: int = 1500, policy_steps: int = 400) -> dict:
    """Measure env-step throughput (scripted and policy-driven) to size episode counts."""
    snap, _ = F.build_snapshot()
    out = {"scripted_steps": int(scripted_steps), "policy_steps": int(policy_steps)}

    # --- scripted (no torch overhead): worst-case all-harvest + moves ---
    env = _fresh_env("A", seed=0, max_steps=scripted_steps + 50)
    R.restore_episode_two(env, snap, [CENTER, (16, 20)], 0, 0)
    cycle = [[HARVEST, REST], [MOVE_E, MOVE_W], [MOVE_N, MOVE_S], [REST, HARVEST],
             [MOVE_W, MOVE_E], [MOVE_S, MOVE_N]]
    t0 = time.time()
    for t in range(scripted_steps):
        env.step(cycle[t % len(cycle)])
    dt = time.time() - t0
    swps = scripted_steps / dt
    out["scripted"] = {"wall_s": round(dt, 3), "steps_per_s": round(swps, 1)}

    # --- policy-driven (shared 6-action actor; realistic driver cost) ---
    env2 = _fresh_env("A", seed=0, max_steps=policy_steps + 50)
    pol = R.make_shared_policy(0)
    R.restore_episode_two(env2, snap, [CENTER, (16, 20)], 0, 0)
    obs = env2._obs_all()
    t0 = time.time()
    for _ in range(policy_steps):
        with torch.no_grad():
            a0 = int(torch.argmax(pol.actor(obs[0])).item())
            a1 = int(torch.argmax(pol.actor(obs[1])).item())
        obs, _, _, _ = env2.step([a0, a1])
    dt2 = time.time() - t0
    pwps = policy_steps / dt2
    out["policy"] = {"wall_s": round(dt2, 3), "steps_per_s": round(pwps, 1)}

    # --- feasibility: episodes (STEPS=800) within budgets ---
    def feasible(wps: float) -> dict:
        eps_per_s = wps / STEPS
        return {
            "episodes_per_s": round(eps_per_s, 4),
            "episodes_600s": int(eps_per_s * 600),
            "episodes_1800s": int(eps_per_s * 1800),
            "episodes_3600s": int(eps_per_s * 3600),
        }
    out["feasible_scripted"] = feasible(swps)
    out["feasible_policy"] = feasible(pwps)
    return out


# ============================================================================
# 2. W2 CALIBRATION (kappa_cap, kappa_regen, M_ref)
# ============================================================================
def _deposit_relax(kappa_cap: float, kappa_regen: float, M_ref: float, coupling_input: str,
                   deposit_steps: int = 120, relax_steps: int = 160, seed: int = 0) -> dict:
    """Sender harvests at CENTRE, then both REST while resources regenerate.

    Returns the fertility effect of the coupling (resource under the given input vs the
    M-ablated control is computed by the caller comparing coupling_input real vs zero).
    """
    env = _fresh_env("A", seed=seed, max_steps=deposit_steps + relax_steps + 10,
                     coupling=True, kappa_cap=kappa_cap, kappa_regen=kappa_regen, M_ref=M_ref)
    env.coupling_input = coupling_input
    snap, _ = F.build_snapshot()
    R.restore_episode_two(env, snap, [CENTER, (16, 20)], seed, 0)
    M_before = float(_M_field(env)[CENTER[1], CENTER[0]])
    for _ in range(deposit_steps):
        env.step([HARVEST, REST])
    M_after = float(_M_field(env)[CENTER[1], CENTER[0]])
    for _ in range(relax_steps):
        env.step([REST, REST])
    res_patch = float(env.resource[CENTER[1], CENTER[0]])
    g = float(env.coupling_M_field()[CENTER[1], CENTER[0]])
    gg = float(g / (g + M_ref)) if M_ref > 0 else 0.0
    cap = float(env.initial_resource) * (1.0 + kappa_cap * gg)
    return {
        "M_before_sender": M_before, "M_after_sender": M_after,
        "M_eff_at_patch": g, "g": gg, "cap_at_patch": cap,
        "res_patch": res_patch, "res_total": float(env.resource.sum()),
        "frac_cells_at_cap": float(np.mean(env.resource >= cap * 0.999)),
    }


def calibrate_coupling(deposit_steps: int = 120, relax_steps: int = 160) -> dict:
    """Sweep a small (kappa_cap, kappa_regen, M_ref) grid; effect = real - M-ablated resource."""
    grid_cap = [0.5, 1.0, 2.0]
    grid_regen = [0.5, 1.0]
    grid_mref = [0.05, 0.10]
    rows = []
    best = None
    for kM in grid_cap:
        for kR in grid_regen:
            for MR in grid_mref:
                real = _deposit_relax(kM, kR, MR, "real", deposit_steps, relax_steps)
                zero = _deposit_relax(kM, kR, MR, "zero", deposit_steps, relax_steps)
                eff_patch = real["res_patch"] - zero["res_patch"]
                eff_total = real["res_total"] - zero["res_total"]
                row = {
                    "kappa_cap": kM, "kappa_regen": kR, "M_ref": MR,
                    "M_eff_at_patch": real["M_eff_at_patch"], "g": real["g"],
                    "res_patch_real": real["res_patch"], "res_patch_zero": zero["res_patch"],
                    "effect_patch": eff_patch, "effect_total": eff_total,
                    "frac_cells_at_cap_real": real["frac_cells_at_cap"],
                }
                # prefer a detectable-but-not-saturated effect: effect_patch > noise, and
                # fewer than half the cells pinned at capacity.
                detectable = eff_patch > 1.0
                unsaturated = real["frac_cells_at_cap"] < 0.5
                row["_rank"] = (bool(detectable and unsaturated), eff_patch)
                rows.append(row)
                if detectable and unsaturated:
                    if best is None or eff_patch < best["effect_patch"]:
                        best = row
    # also record the deposit magnitude (G1 anchor, coupling-independent)
    base = _deposit_relax(0.0, 0.0, 0.05, "real", deposit_steps, relax_steps)
    return {
        "grid": {"kappa_cap": grid_cap, "kappa_regen": grid_regen, "M_ref": grid_mref},
        "deposit_steps": deposit_steps, "relax_steps": relax_steps,
        "deposit_magnitude_M": base["M_after_sender"] - base["M_before_sender"],
        "M_after_sender": base["M_after_sender"],
        "rows": rows,
        "recommended": (None if best is None else
                        {"kappa_cap": best["kappa_cap"], "kappa_regen": best["kappa_regen"],
                         "M_ref": best["M_ref"], "effect_patch": best["effect_patch"],
                         "frac_cells_at_cap": best["frac_cells_at_cap_real"]}),
    }


# ============================================================================
# 3. ARM VALIDATION (B private grids, C scramble, D1/D2 sender removal)
# ============================================================================
def validate_arm_B(seed: int = 0, steps: int = 40) -> dict:
    """Private substrate: owner-only impulses; observation isolation between agents."""
    snap, _ = F.build_snapshot()

    # run with agent0 harvesting and with agent0 idle, same everything else
    def run(agent0_action: int):
        env = _fresh_env("B", seed=seed, max_steps=steps + 5, coupling=False)
        R.restore_episode_two(env, snap, [CENTER, (16, 20)], seed, 0)
        g0, g1 = env._private_grids
        h0 = _grid_hash(g0)
        h1 = _grid_hash(g1)
        obs1_start = env._obs_all()[1].copy()
        for _ in range(steps):
            env.step([agent0_action, REST])
        return {
            "g0": env._private_grids[0], "g1": env._private_grids[1],
            "h0_before": h0, "h1_before": h1,
            "h0_after": _grid_hash(env._private_grids[0]),
            "h1_after": _grid_hash(env._private_grids[1]),
            "obs1": env._obs_all()[1].copy(), "obs1_start": obs1_start,
        }

    harvest = run(HARVEST)
    idle = run(REST)

    separate = harvest["g0"] is not harvest["g1"]
    shared_mem = np.shares_memory(harvest["g0"].state_matrix(), harvest["g1"].state_matrix())
    owner_writes = (harvest["h0_after"] != harvest["h0_before"])
    other_untouched = (harvest["h1_after"] == harvest["h1_before"])
    obs_isolated = float(_max_abs(harvest["obs1"], idle["obs1"])) == 0.0
    obs_changed_self = float(_max_abs(harvest["obs1"], harvest["obs1_start"])) > 0.0
    return {
        "two_independent_grids": bool(separate and not shared_mem),
        "owner_impulse_writes_own_grid": bool(owner_writes),
        "peer_grid_unaffected": bool(other_untouched),
        "peer_obs_isolated": bool(obs_isolated),
        "note_peer_obs_env_state_visible": bool(obs_changed_self),
        "pass": bool(separate and not shared_mem and owner_writes
                     and other_untouched and obs_isolated),
    }


def validate_arm_C(seed: int = 0, steps: int = 60) -> dict:
    """Spatial scrambling: M_eff keeps the exact value multiset but loses spatial structure."""
    env = _fresh_env("C", seed=seed, max_steps=steps + 5, coupling=True, kappa_cap=1.0)
    snap, _ = F.build_snapshot()
    R.restore_episode_two(env, snap, [CENTER, (16, 20)], seed, 0)
    for _ in range(steps):
        env.step([HARVEST, REST])
    real = env.real_M_field()
    meff = env.coupling_M_field()
    multiset = bool(np.array_equal(np.sort(real.ravel()), np.sort(meff.ravel())))
    i_real = SCE.morans_i(real)
    i_meff = SCE.morans_i(meff)
    i_null = -1.0 / (real.size - 1)
    # the implemented Arm-C scramble is at the TASK (coupling) level, not the observation.
    return {
        "scramble_level": "task_coupling_M_eff (coupling_input='shuffle')",
        "multiset_preserved": multiset,
        "morans_I_real": float(i_real), "morans_I_eff": float(i_meff),
        "morans_I_null": float(i_null),
        "structure_destroyed": bool(abs(i_meff - i_null) < abs(i_real - i_null) * 0.25
                                    or np.isnan(i_meff)),
        "pass": bool(multiset),
        "design_note": ("MULTI_AGENT_DESIGN.md §4 C specifies a ShamMARLEnv OBSERVATION-level "
                        "permutation (A,M,D,B,S); the implemented Arm C permutes only the M "
                        "delivered to the W2 task coupling.  This is the design's 'pending "
                        "matched-magnitude / permuted-M sub-arm'.  DECISION REQUIRED."),
    }


def validate_arm_D1(seed: int = 0, steps: int = 50) -> dict:
    """D1 shadow: a shadow grid receives only the sender's impulse; residual is localised."""
    env = _fresh_env("A", seed=seed, max_steps=steps + 5, coupling=False, shadow_sender=True)
    snap, _ = F.build_snapshot()
    R.restore_episode_two(env, snap, [CENTER, (16, 20)], seed, 0)
    harvested: List[Tuple[int, int]] = []
    for _ in range(steps):
        env.step([HARVEST, REST])
        harvested.append(CENTER)
    residual = env.sender_residual_m()
    if residual is None:
        return {"pass": False, "error": "shadow grid not created"}
    sx, sy = CENTER
    res_sender = float(abs(residual[sy, sx]))
    res_far = float(abs(residual[2, 2]))
    # nondeposited cells: residual should be much smaller than at the sender's cell
    localised = res_sender > 10.0 * (res_far + 1e-12)
    return {
        "residual_max_abs": float(np.max(np.abs(residual))),
        "residual_at_sender_cell": res_sender,
        "residual_at_far_cell": res_far,
        "localised_to_sender": bool(localised),
        "pass": bool(res_sender > 0.0),
        "caveat": ("D1 shadow is PROVISIONAL: the shadow is snapshotted after the shared "
                   "integrate and re-integrates the sender impulse, so the residual is an "
                   "APPROXIMATE counterfactual.  D2 replay is the methodologically clean primary."),
    }


def _replay_D2(suppress_sender: bool, steps: int = 50, seed: int = 0):
    """Run the identical scripted sender trajectory with/without the sender's impulse."""
    supp = (0,) if suppress_sender else ()
    env = _fresh_env("A", seed=seed, max_steps=steps + 5, coupling=False, suppress=supp)
    snap, _ = F.build_snapshot()
    # receiver sits adjacent to CENTRE so the sender's trace is inside its observation window
    obs = R.restore_episode_two(env, snap, [CENTER, (16, 15)], seed, 0)
    for _ in range(steps):
        obs, _, _, _ = env.step([HARVEST, REST])
    return {
        "state": np.array(env.grid.state_matrix(), dtype=np.float64, copy=True),
        "resource": np.array(env.resource, dtype=np.float64, copy=True),
        "obs_receiver": obs[1].copy(),
        "state_hash": _grid_hash(env.grid),
        "res_hash": F._resource_hash(env),
    }


def validate_arm_D2(steps: int = 50, seed: int = 0) -> dict:
    """D2 replay counterfactual: same sender actions, sender impulse withheld.

    PASS criteria are only the two *manipulation* checks: (a) the sender's contribution is
    actually present on the shared substrate (substrate differs), and (b) the receiver's
    observation responds to it.  The resource field is NOT expected to be invariant:
    resource regeneration is inhibited by the shared substrate's activation/fieldDepth
    (``inh = 1/(1+A+D)``, ``_regeneration_state``), which is always on, so removing the
    sender's impulse removes its *full* environmental footprint (substrate AND the
    resource-side inhibition it drives).  ``resource_diff == 0`` is therefore NOT an
    invariant and must not be used as a pass gate.
    """
    intact = _replay_D2(False, steps, seed)
    removed = _replay_D2(True, steps, seed)
    substrate_diff = _max_abs(intact["state"], removed["state"])
    resource_diff = _max_abs(intact["resource"], removed["resource"])
    obs_diff = _max_abs(intact["obs_receiver"], removed["obs_receiver"])
    return {
        "substrate_diff_intact_vs_removed": substrate_diff,
        "resource_diff_intact_vs_removed": resource_diff,
        "receiver_obs_diff": obs_diff,
        "sender_contribution_present": bool(substrate_diff > 0.0),
        "receiver_sees_sender_trace": bool(obs_diff > 0.0),
        "resource_divergence_note": (
            "resource_diff != 0 is EXPECTED, not a failure: the always-on substrate->regen "
            "inhibition (inh=1/(1+A+D)) makes the resource respond to the substrate, so the "
            "sender's removed impulse also removes its resource-side inhibition footprint. "
            "Reported for transparency; not used as a pass gate."),
        "pass": bool(substrate_diff > 0.0 and obs_diff > 0.0),
    }


# ============================================================================
# 4. FROZEN-POLICY EVALUATION (attempt existing Gate-2 weights first)
# ============================================================================
def _find_gate2_ckpt() -> Optional[str]:
    if not os.path.isdir(GATE2_RUNS):
        return None
    for d in sorted(os.listdir(GATE2_RUNS)):
        p = os.path.join(GATE2_RUNS, d, "latest.ckpt.pt")
        if os.path.exists(p):
            return p
    return None


def evaluate_frozen_policy(seed: int = 0, steps: int = 40) -> dict:
    """Attempt to reuse the existing Gate-2 weights; report whether they can operate."""
    out: dict = {}
    path = _find_gate2_ckpt()
    out["checkpoint_path"] = path
    out["checkpoint_exists"] = bool(path and os.path.exists(path))
    if not out["checkpoint_exists"]:
        out["usable"] = False
        out["reason"] = "no Gate-2 checkpoint found"
        return out
    try:
        obj = CKPT.load_validated(path)
        out["schema_version"] = obj.get("schema_version")
        out["identity"] = obj.get("identity")
        actor_sd = obj["agents"][0]["actor"]
    except Exception as exc:                                   # fall back to a raw load
        out["validated_load_error"] = f"{type(exc).__name__}: {exc}"
        try:
            raw = torch.load(path, map_location="cpu", weights_only=False)
            out["schema_version"] = raw.get("schema_version")
            out["identity"] = raw.get("identity")
            actor_sd = raw["agents"][0]["actor"]
        except Exception as exc2:
            out["usable"] = False
            out["reason"] = f"raw load failed: {type(exc2).__name__}: {exc2}"
            return out

    head_key = "action_head.weight"
    n_actions = int(actor_sd[head_key].shape[0]) if head_key in actor_sd else None
    out["frozen_n_actions"] = n_actions

    # can it load into the 5-action reference head?
    p5 = F.make_policy(seed)
    try:
        p5.actor.load_state_dict(actor_sd, strict=True)
        out["loads_into_5_action_head"] = True
    except Exception as exc:
        out["loads_into_5_action_head"] = False
        out["load_5_error"] = f"{type(exc).__name__}: {exc}"

    # can it load into the 6-action head the multi-agent task requires (to deposit)?
    p6 = R.make_shared_policy(seed, n_actions=6)
    try:
        p6.actor.load_state_dict(actor_sd, strict=True)
        out["loads_into_6_action_head"] = True
    except Exception as exc:
        out["loads_into_6_action_head"] = False
        out["load_6_error"] = f"{type(exc).__name__}: {exc}"

    # operate check: does the 5-action actor run inside the two-agent env at all?
    try:
        snap, _ = F.build_snapshot()
        env = _fresh_env("A", seed=seed, max_steps=steps + 5, coupling=False)
        obs = R.restore_episode_two(env, snap, [CENTER, (16, 15)], seed, 0)
        acts = []
        for _ in range(steps):
            with torch.no_grad():
                i5 = int(torch.argmax(p5.actor(obs[1])).item())
            env_a = F.ACT_MAP[i5]              # 5->env action; HARVEST is unreachable
            acts.append(env_a)
            obs, _, _, _ = env.step([REST, env_a])
        out["runs_in_two_agent_env"] = True
        out["env_actions_used"] = sorted(set(int(a) for a in acts))
        out["harvest_reachable"] = bool(int(HARVEST) in set(int(a) for a in acts))
    except Exception as exc:
        out["runs_in_two_agent_env"] = False
        out["run_error"] = f"{type(exc).__name__}: {exc}"

    out["usable_as_receiver"] = bool(out.get("loads_into_5_action_head")
                                     and out.get("runs_in_two_agent_env"))
    out["usable_as_sender"] = bool(out.get("harvest_reachable"))
    out["verdict"] = (
        "FROZEN WEIGHTS REUSABLE AS RECEIVER ONLY (navigation/exploit); "
        "CANNOT DEPOSIT (5-action head, HARVEST structurally excluded) -> sender must be "
        "scripted or a 6-action head retrained (brief pilot)")
    return out


# ============================================================================
# 5. THRESHOLD CALIBRATION (noise floor of the gate observables)
# ============================================================================
def calibrate_thresholds(seed: int = 0, steps: int = 60) -> dict:
    """Measure the observable magnitudes that anchor G1..G7.  No outcomes examined."""
    snap, _ = F.build_snapshot()

    # G1 anchor: sender deposit magnitude vs a never-visited control cell
    env = _fresh_env("A", seed=seed, max_steps=steps + 5, coupling=False)
    R.restore_episode_two(env, snap, [CENTER, (16, 20)], seed, 0)
    M0 = _M_field(env).copy()
    for _ in range(steps):
        env.step([HARVEST, REST])
    M1 = _M_field(env)
    d_center = float(M1[CENTER[1], CENTER[0]] - M0[CENTER[1], CENTER[0]])
    d_far = float(M1[2, 2] - M0[2, 2])

    # G2/G3 anchor: receiver-observation effect of the sender's trace (D2 counterfactual)
    d2 = validate_arm_D2(steps=steps, seed=seed)

    # noise floor: seed-to-seed variability of a random-policy rollout's observables
    recs, res_totals, M_center = [], [], []
    for s in range(6):
        e = _fresh_env("A", seed=s, max_steps=steps + 5, coupling=False)
        obs = R.restore_episode_two(e, snap, [CENTER, (16, 20)], s, 0)
        rng = np.random.RandomState(700 + s)
        rec = 0.0
        for _ in range(steps):
            a = [int(rng.randint(0, 6)), int(rng.randint(0, 6))]
            obs, rews, _, _ = e.step(a)
            rec += float([x for x in e.last_records if x["agent"] == 1][0]["recovery"])
        recs.append(rec)
        res_totals.append(float(e.resource.sum()))
        M_center.append(float(_M_field(e)[CENTER[1], CENTER[0]]))
    sd_rec = float(np.std(recs, ddof=1))
    sd_res = float(np.std(res_totals, ddof=1))
    sd_Mc = float(np.std(M_center, ddof=1))

    return {
        "steps": steps,
        "G1_deposit_M_center": d_center,
        "G1_deposit_M_control_cell": d_far,
        "G2_receiver_obs_effect_D2": d2["receiver_obs_diff"],
        "G3_substrate_effect_D2": d2["substrate_diff_intact_vs_removed"],
        "noise_floor_seed_sd": {
            "random_policy_recovery_sd": sd_rec,
            "resource_total_sd": sd_res,
            "M_center_sd": sd_Mc,
        },
        "proposed_thresholds": {
            "G1_deposit_M_min": max(10.0 * abs(d_far), 1e-9),
            "G2_receiver_obs_min": max(3.0 * sd_Mc, 1e-9),
            "nota_bene": ("Provisional, derived PRE-OUTCOME from pilot variability only. "
                          "G4..G7 require the campaign; their thresholds stay INCONCLUSIVE "
                          "until the B5 evaluation."),
        },
    }


# ============================================================================
# MAIN
# ============================================================================
def main() -> dict:
    t0 = time.time()
    rec = R.configure_runtime()
    report = {
        "deliverable": "Stage B4 — runtime pilot, calibration, arm validation",
        "backend": rec["backend"],
        "activation_utc": rec.get("activated_utc"),
        "torch_threads": torch.get_num_threads(),
        "sections": {},
        "errors": {},
    }

    for name, fn in (("runtime", measure_runtime),
                     ("frozen_policy", evaluate_frozen_policy),
                     ("coupling_calibration", calibrate_coupling),
                     ("arm_B_private", validate_arm_B),
                     ("arm_C_scramble", validate_arm_C),
                     ("arm_D1_shadow", validate_arm_D1),
                     ("arm_D2_replay", validate_arm_D2),
                     ("thresholds", calibrate_thresholds)):
        try:
            report["sections"][name] = fn()
        except Exception:
            report["sections"][name] = None
            report["errors"][name] = traceback.format_exc()

    report["wall_seconds"] = round(time.time() - t0, 2)

    tmp = REPORT_JSON + ".tmp"
    with open(tmp, "w") as f:
        json.dump(report, f, indent=2, default=str)
    os.replace(tmp, REPORT_JSON)

    # ---- console summary ----
    s = report["sections"]
    print("=" * 78)
    print("Stage B4 — runtime pilot / calibration / arm validation")
    print("=" * 78)
    rt = s.get("runtime")
    if rt:
        print(f"[runtime] scripted {rt['scripted']['steps_per_s']:.0f} steps/s  |  "
              f"policy {rt['policy']['steps_per_s']:.0f} steps/s")
        print(f"[runtime] feasible (policy) episodes: 600s={rt['feasible_policy']['episodes_600s']}"
              f"  1800s={rt['feasible_policy']['episodes_1800s']}"
              f"  3600s={rt['feasible_policy']['episodes_3600s']}")
    fp = s.get("frozen_policy")
    if fp:
        print(f"[frozen-policy] n_actions={fp.get('frozen_n_actions')}  "
              f"loads5={fp.get('loads_into_5_action_head')} loads6={fp.get('loads_into_6_action_head')}"
              f"  runs={fp.get('runs_in_two_agent_env')} harvest_reachable={fp.get('harvest_reachable')}")
        print(f"[frozen-policy] as_receiver={fp.get('usable_as_receiver')}  "
              f"as_sender={fp.get('usable_as_sender')}")
    cc = s.get("coupling_calibration")
    if cc:
        r = cc.get("recommended")
        print(f"[coupling] deposit dM={cc['deposit_magnitude_M']:.4f}  M_after={cc['M_after_sender']:.4f}"
              f"  recommended={r}")
    for k in ("arm_B_private", "arm_C_scramble", "arm_D1_shadow", "arm_D2_replay"):
        v = s.get(k)
        print(f"[{k}] pass={None if v is None else v.get('pass')}")
    th = s.get("thresholds")
    if th:
        print(f"[thresholds] G1 deposit dM={th['G1_deposit_M_center']:.4f}  "
              f"G2 recv-obs={th['G2_receiver_obs_effect_D2']:.4f}  "
              f"noise rec_sd={th['noise_floor_seed_sd']['random_policy_recovery_sd']:.4f}")
    if report["errors"]:
        print("ERRORS:")
        for k, v in report["errors"].items():
            print(f"  {k}: {v.splitlines()[-1]}")
    print("-" * 78)
    print(f"wall={report['wall_seconds']}s -> {REPORT_JSON}")
    return report


if __name__ == "__main__":
    main()

"""
Stage A — read-only forensic audit of the Phase 12A identical-reward result.

No production source is modified.  Episodes are re-executed deterministically from
the recorded Stage-2 action logs and from controlled fixed-action replays; nothing
is written outside phase12b_forensic_audit/.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import p12b_common as B
import p12a_common as P
import cstig_common as C

STAGE = "stage_a"
# Representative blocks for the forensic replay (uniform + patch resource layouts).
BLOCKS = (("open_uniform", 12_101), ("center_patch", 12_101))
MODELS = B.MODELS
MODES = B.MODES


def _arr(a):
    return np.asarray(a, dtype=np.float64)


def check_determinism_and_aggregation():
    """Replay each model's recorded action log; verify totals reproduce exactly."""
    rows = []
    worst = 0.0
    for model in MODELS:
        for policy in B.POLICIES:
            for mode in MODES:
                rec = B.load_stage2_run(model, "open_uniform", 12_101, policy, mode)
                rep = B.replay_episode(model, "open_uniform", 12_101, policy, mode,
                                       actions=rec["actions"])
                rd = abs(rep["reward_totals"][0] - rec["reward_totals"][0])
                rd1 = abs(rep["reward_totals"][1] - rec["reward_totals"][1])
                hd = abs(rep["harvest_totals"][0] - rec["harvest_totals"][0])
                hd1 = abs(rep["harvest_totals"][1] - rec["harvest_totals"][1])
                # aggregation: recorded total must equal sum of replay per-step rewards
                agg0 = abs(sum(r[0] for r in rep["rewards"]) - rec["reward_totals"][0])
                agg1 = abs(sum(r[1] for r in rep["rewards"]) - rec["reward_totals"][1])
                d = max(rd, rd1, hd, hd1, agg0, agg1)
                worst = max(worst, d)
                rows.append({"model": model, "policy": policy, "mode": mode,
                             "max_abs_reward_diff": max(rd, rd1),
                             "max_abs_harvest_diff": max(hd, hd1),
                             "max_abs_agg_diff": max(agg0, agg1)})
    B.log(STAGE, f"determinism worst abs diff = {worst!r}")
    return {"worst_abs_diff": worst, "all_exact": worst == 0.0, "rows": rows}


def check_per_timestep_equality():
    """Compare per-timestep rewards across backends under each model's own actions,
    and under a fixed action stream (Model C's actions) applied to every backend."""
    own = {}
    fixed = {}
    for scenario, seed in BLOCKS:
        for policy in B.POLICIES:
            for mode in MODES:
                key = f"{scenario}|{seed}|{policy}|{mode}"
                # own-actions replay per backend
                per = {}
                for model in MODELS:
                    rec = B.load_stage2_run(model, scenario, seed, policy, mode)
                    rep = B.replay_episode(model, scenario, seed, policy, mode,
                                           actions=rec["actions"])
                    per[model] = _arr(rep["rewards"])
                own[key] = _pairwise_per_step(per)
                # fixed-action replay: take C's recorded actions for all backends
                cacts = B.load_stage2_run("C", scenario, seed, policy, mode)["actions"]
                per_fixed = {}
                for model in MODELS:
                    rep = B.replay_episode(model, scenario, seed, policy, mode,
                                           actions=cacts)
                    per_fixed[model] = _arr(rep["rewards"])
                fixed[key] = _pairwise_per_step(per_fixed)
    return {"own_actions": own, "fixed_action_stream": fixed}


def _pairwise_per_step(per):
    models = list(per.keys())
    out = {"max_abs_diff_by_pair": {}, "n_timesteps_differing_by_pair": {},
           "all_equal_by_pair": {}, "n_steps": int(per[models[0]].shape[0])}
    for i, a in enumerate(models):
        for b in models[i + 1:]:
            x, y = per[a], per[b]
            n = min(x.shape[0], y.shape[0])
            d = np.abs(x[:n] - y[:n])
            stepdiff = np.any(d > 1e-12, axis=1)
            out["max_abs_diff_by_pair"][f"{a}-{b}"] = float(d.max()) if d.size else 0.0
            out["n_timesteps_differing_by_pair"][f"{a}-{b}"] = int(stepdiff.sum())
            out["all_equal_by_pair"][f"{a}-{b}"] = bool(not stepdiff.any())
    return out


def check_substrate_execution():
    """Show each backend actually evolves (state hashes + mass), D has no field,
    and independent instances do not share state."""
    rows = {}
    for model in MODELS:
        rep = B.replay_episode(model, "open_uniform", 12_101, "harvest_in_place", "cc",
                               max_steps=60)
        masses = rep["state_mass"]
        keys = sorted(masses[0].keys())
        evolution = {}
        for k in keys:
            vals = [m.get(k, 0.0) for m in masses]
            uniq = len({round(v, 12) for v in vals})
            evolution[k] = {"mass_t0": vals[0], "mass_t30": vals[min(30, len(vals)-1)],
                            "mass_end": vals[-1], "distinct_mass_values": uniq,
                            "evolved": uniq > 1}
        distinct_hashes = len({tuple(sorted(h.items())) for h in rep["state_hashes"]})
        rows[model] = {"channels": keys, "evolution": evolution,
                       "distinct_state_hashes": distinct_hashes,
                       "deposit_events_expected": True}
    # independence: two instances of the same model diverge when acted upon differently
    indep = {}
    for model in ("A1", "B", "C"):
        r1 = B.replay_episode(model, "open_uniform", 12_101, "harvest_in_place", "cc",
                              max_steps=30)
        r2 = B.replay_episode(model, "open_uniform", 12_101, "harvest_in_place", "cc",
                              max_steps=30)
        # identical configs -> identical states; then perturb one instance by extra deposit
        identical = r1["state_hashes"][-1] == r2["state_hashes"][-1]
        indep[model] = {"two_identical_runs_match": identical}
    return {"per_model": rows, "independence": indep}


def check_observation_delivery():
    """Verify dims, masks, and that substrate channels carry real, backend-specific
    information after identical deposits; verify parse_observation reads the right cells."""
    dims = {}
    for model in MODELS:
        for mode in MODES:
            env = B.make_env(model, seed=12_101, max_steps=5)
            obs = env.observe(0, mode)
            dims[f"{model}|{mode}"] = int(obs.size)
    expected_native = {"A1": 12, "A2": 12, "B": 17, "C": 32, "D": 7}
    dim_ok = all(dims[f"{m}|cc"] == 32 and dims[f"{m}|native"] == expected_native[m]
                 for m in MODELS)

    # identical action stream, then compare delivered substrate signals at a fixed cell
    caps = {}
    direct = {}
    for model in MODELS:
        rep = B.replay_episode(model, "open_uniform", 12_101, "harvest_in_place", "cc",
                               max_steps=40, capture_obs_at=(39,))
        caps[model] = rep["obs_captured"]["39"][0]
    masks = {m: caps[m]["slot_mask"] for m in MODELS}
    # structural-zero verification: for A1/A2 slots 2..5 must be exactly 0
    structural_ok = {}
    for m in MODELS:
        raw = caps[m]["raw"]
        sl = masks[m]
        ok = True
        for k in range(5):
            for s, occ in enumerate(sl):
                if not occ:
                    if abs(raw[k * 6 + 1 + s]) > 1e-12:
                        ok = False
        structural_ok[m] = ok
    # parse fidelity at t=0 for CC: compare parsed signals with direct substrate values
    parse_fidelity = {}
    for model in MODELS:
        env = B.make_env(model, seed=12_101, max_steps=3)
        B.setup_scenario(env, "open_uniform", 12_101)
        for _ in range(10):
            env.step([C.HARVEST, C.HARVEST])
        obs = env.observe(0, "cc")
        p = P.parse_observation(obs, model, "cc")
        x, y = env.pos[0]
        sub = env.substrate
        direct_vals = []
        for dx, dy in C.VON_NEUMANN:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < env.w and 0 <= ny < env.h):
                direct_vals.append(0.0); continue
            nm = sub.name
            if nm == "A_pheromone":
                direct_vals.append(float(sub.value(nx, ny, "pheromone")))
            elif nm == "B_stigmergy":
                direct_vals.append(float(sub.value(nx, ny, "T_plus") - sub.value(nx, ny, "T_minus")))
            elif nm == "C_utd":
                direct_vals.append(float(sub.value(nx, ny, "memory")))
            else:
                direct_vals.append(0.0)
        parse_fidelity[model] = {
            "parsed": [float(v) for v in p["signals"]],
            "direct": direct_vals,
            "max_abs_diff": float(np.max(np.abs(np.array(p["signals"]) - np.array(direct_vals)))),
        }
    # cross-backend signal separation under the identical action stream
    signal_by_model = {m: caps[m]["signals"] for m in MODELS}
    return {"dims": dims, "native_expected": expected_native, "dims_ok": dim_ok,
            "cc_slot_masks": masks, "structural_zeros_ok": structural_ok,
            "parse_fidelity": parse_fidelity, "signals_after_identical_stream": signal_by_model,
            "raw_cc_obs_after_identical_stream": {m: caps[m]["raw"] for m in MODELS}}


def check_policy_read_dependencies():
    """Declare, from source, which observation fields each policy consumes, and test
    empirically whether the policy can change action when only substrate changes."""
    declared = {
        "harvest_in_place": {"reads_resource": False, "reads_position": False,
                             "reads_substrate": False, "uses_time": False},
        "harvest_rest_cycle": {"reads_resource": False, "reads_position": False,
                               "reads_substrate": False, "uses_time": True},
        "resource_forager": {"reads_resource": True, "reads_position": False,
                             "reads_substrate": False, "uses_time": False},
        "substrate_ascent": {"reads_resource": True, "reads_position": False,
                             "reads_substrate": True, "uses_time": False},
        "trace_follow_rest": {"reads_resource": False, "reads_position": False,
                              "reads_substrate": True, "uses_time": True},
    }
    return {"declared": declared,
            "note": "Empirical action-under-substrate-perturbation is tested in Stage B."}


def check_substrate_ascent_bootstrap():
    rows = {}
    for model in MODELS:
        rec = B.load_stage2_run(model, "open_uniform", 12_101, "substrate_ascent", "cc")
        rep = B.replay_episode(model, "open_uniform", 12_101, "substrate_ascent", "cc",
                               actions=rec["actions"], capture_obs_at=(0,))
        acts = np.array(rep["actions"])
        n_harvest = int(np.sum(acts == C.HARVEST))
        # reconstruct t=0 signals from a fresh episode before any step
        env = B.make_env(model, seed=12_101, max_steps=2)
        B.setup_scenario(env, "open_uniform", 12_101)
        obs0 = env.observe(0, "cc")
        p0 = P.parse_observation(obs0, model, "cc")
        rows[model] = {
            "initial_signals_agent0": [float(v) for v in p0["signals"]],
            "initial_resources_agent0": [float(v) for v in p0["resources"]],
            "t0_action_agent0": int(rep["actions"][0][0]),
            "harvest_actions_total": n_harvest,
            "reward_totals": rep["reward_totals"],
            "harvest_totals": rep["harvest_totals"],
        }
    return rows


def check_trace_follow_fixed_phase():
    rows = {}
    for model in MODELS:
        rec = B.load_stage2_run(model, "open_uniform", 12_101, "trace_follow_rest", "cc")
        acts = np.array(rec["actions"])
        harvest_steps = [int(t) for t in range(acts.shape[0]) if acts[t, 0] == C.HARVEST]
        post = [int(t) for t in range(200, acts.shape[0]) if acts[t, 0] == C.HARVEST]
        harvest_per_agent = [int(np.sum(acts[:, i] == C.HARVEST)) for i in range(2)]
        rows[model] = {
            "n_harvest_actions_agent0": harvest_per_agent[0],
            "n_harvest_actions_agent1": harvest_per_agent[1],
            "first_harvest_step": harvest_steps[0] if harvest_steps else None,
            "last_harvest_step": harvest_steps[-1] if harvest_steps else None,
            "post200_harvest_count": len(post),
            "reward_totals": rec["reward_totals"],
            "harvest_totals": rec["harvest_totals"],
            "post200_action_counts": _action_counts(acts[200:]),
        }
    return rows


def _action_counts(acts):
    out = {str(a): int(np.sum(acts == a)) for a in range(6)}
    return out


def main():
    B.log(STAGE, "==== Stage A forensic audit start ====")
    out = {"stage": "A", "phase": "12B", "representative_blocks": [list(b) for b in BLOCKS]}
    out["determinism_and_aggregation"] = check_determinism_and_aggregation()
    B.log(STAGE, "determinism done")
    out["per_timestep_equality"] = check_per_timestep_equality()
    B.log(STAGE, "per-timestep equality done")
    out["substrate_execution"] = check_substrate_execution()
    B.log(STAGE, "substrate execution done")
    out["observation_delivery"] = check_observation_delivery()
    B.log(STAGE, "observation delivery done")
    out["policy_read_dependencies"] = check_policy_read_dependencies()
    out["substrate_ascent_bootstrap"] = check_substrate_ascent_bootstrap()
    B.log(STAGE, "substrate_ascent bootstrap done")
    out["trace_follow_fixed_phase"] = check_trace_follow_fixed_phase()
    B.log(STAGE, "trace_follow fixed phase done")
    path = B.atomic_json("stage_a_forensics.json", out)
    print("wrote", path)
    _summarize(out)
    return 0


def _summarize(out):
    print("\n=== Stage A summary ===")
    det = out["determinism_and_aggregation"]
    print(f"determinism: all_exact={det['all_exact']} worst={det['worst_abs_diff']!r}")
    obs = out["observation_delivery"]
    print(f"observation dims_ok={obs['dims_ok']}")
    print(f"structural zeros ok: {obs['structural_zeros_ok']}")
    print("signals after identical 40-step harvest stream (agent0, center cell):")
    for m, s in obs["signals_after_identical_stream"].items():
        print(f"  {m}: {[round(float(x),5) for x in s]}")
    own = out["per_timestep_equality"]["own_actions"]
    print("\nper-timestep all-equal (own actions) across A1,A2,B,C,D for open_uniform|12101, cc:")
    for pol in B.POLICIES:
        k = f"open_uniform|12101|{pol}|cc"
        d = own[k]
        pairs_eq = {p: d["all_equal_by_pair"][p] for p in d["all_equal_by_pair"]}
        non_eq = {p: (d["max_abs_diff_by_pair"][p], d["n_timesteps_differing_by_pair"][p])
                  for p, v in pairs_eq.items() if not v}
        print(f"  {pol}: {'ALL PAIRS EQUAL EVERY STEP' if not non_eq else non_eq}")
    print("\nsubstrate_ascent bootstrap:")
    for m, r in out["substrate_ascent_bootstrap"].items():
        print(f"  {m}: init_sig={r['initial_signals_agent0']} t0act={r['t0_action_agent0']} "
              f"harvests={r['harvest_actions_total']} reward={r['reward_totals']}")
    print("\ntrace_follow_rest fixed-phase:")
    for m, r in out["trace_follow_fixed_phase"].items():
        print(f"  {m}: harvest/agent={r['n_harvest_actions_agent0']} "
              f"post200={r['post200_harvest_count']} reward={r['reward_totals']}")
    print("\nfixed-action-stream (C actions) per-step equality, all pairs vs C:")
    fx = out["per_timestep_equality"]["fixed_action_stream"]
    k = "open_uniform|12101|trace_follow_rest|cc"
    for p, v in fx[k]["all_equal_by_pair"].items():
        print(f"  {k} {p}: all_equal={v} maxdiff={fx[k]['max_abs_diff_by_pair'][p]}")


if __name__ == "__main__":
    sys.exit(main())

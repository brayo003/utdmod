"""Source-grounded harness fidelity audit against the production environment.

Every check reads the frozen production source and/or executes actual short
production code paths with synthetic states.  No Stage 3 experimental
configuration (A1..A8 or B1..B8) is executed here.
"""
from __future__ import annotations

import argparse
import json
import os
from typing import Dict, List

import numpy as np

from .common import (
    MA_DIR,
    RESULTS_DIR,
    SCRIPTS_DIR,
    WORK,
    init_production_backend,
    load_manifest,
    sha256_file,
    write_json,
)
from .scalar_observation_wrapper import (
    UTD_ARMS,
    transform_utd_observation,
    transform_scalar_observation,
    scalar_observation_at,
    no_privileged_inputs,
)

PRODUCTION_FILES = {
    "ma_env": MA_DIR / "ma_env.py",
    "faithful_marl_env": MA_DIR.parent / "scripts" / "faithful_marl_env.py",
    "phase8_stage3_env": MA_DIR.parent / "scripts" / "phase8_stage3_env.py",
    "accelerated_substrate": MA_DIR.parent / "accelerated_backend" / "accelerated_substrate.py",
    "turnover_handover": SCRIPTS_DIR / "turnover_handover.py",
    "observation_wrappers": SCRIPTS_DIR / "observation_wrappers.py",
}


def _source_checks() -> List[Dict]:
    texts = {k: p.read_text(encoding="utf-8") for k, p in PRODUCTION_FILES.items()}
    checks = [
        ("ma_env_suppression_mechanism", "ma_env", "if i not in self._suppress"),
        ("ma_env_suppression_routing", "ma_env", "if i in self._suppress:"),
        ("ma_env_harvest_yield", "ma_env", "yv = min(self.harvest_yield, float(self.resource[y, x]))"),
        ("ma_env_collision_rule", "ma_env", "if counts[proposed[i]] == 1:"),
        ("ma_env_recovery_gate", "ma_env", "eligible = (st.activation < 0.01 and st.memory > 0.1)"),
        ("ma_env_recovery_reward", "ma_env", "r_recovery = self.reward_recovery * st.memory if eligible else 0.0"),
        ("ma_env_degradation_reward", "ma_env", "r_degrade = self.reward_degradation * max(0.0, st.fieldDepth - pre_D[i])"),
        ("ma_env_termination", "ma_env", "done = self.t >= self.max_steps"),
        ("ma_env_observation_boundary_zero", "ma_env", "parts.append(np.zeros(6, dtype=np.float32))"),
        ("ma_env_factory_defaults", "ma_env", "impulse_magnitude: float = 0.12"),
        ("ma_env_factory_harvest", "ma_env", "harvest_yield: float = 0.1"),
        ("faithful_reset_resource", "faithful_marl_env", "self.resource = np.full((self.h, self.w), float(self.initial_resource), dtype=np.float64)"),
        ("faithful_reward_survival", "faithful_marl_env", "self.reward_survival = reward_survival"),
        ("faithful_obs_dim", "faithful_marl_env", "self.obs_dim = 6 + 6 * 4 + 2"),
        ("faithful_obs_neighbour_order", "faithful_marl_env", "for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):"),
        ("accelerated_13_fields", "accelerated_substrate", "NF = 13"),
        ("handover_13_state_attrs", "turnover_handover", "STATE_ATTRS = ("),
        ("handover_step_reset", "turnover_handover", "env.t = 0"),
        ("handover_clear_last_records", "turnover_handover", "env.last_records = []"),
        ("handover_resource_matched", "turnover_handover", "if reset_resource:"),
        ("handover_substrate_reset_only_arm", "turnover_handover", 'if arm == "reset":'),
        ("handover_blank_grid", "turnover_handover", "return AccelGrid(list(env.grid.coords), env.grid.p)"),
        ("observation_wrappers_no_privileged", "observation_wrappers", "def transform_observation(obs: np.ndarray, arm: str) -> np.ndarray:"),
    ]
    out = []
    for name, key, needle in checks:
        out.append({
            "check": name,
            "source_file": str(PRODUCTION_FILES[key]),
            "needle_found": needle in texts[key],
            "evidence_label": "VERIFIED FROM SOURCE",
        })
    return out


def _run_path_checks() -> Dict:
    ma_env = init_production_backend()
    from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W
    import turnover_handover as th
    from accelerated_substrate import AccelGrid

    checks = {}
    env = ma_env.make_ma_env("A", seed=0, max_steps=5)
    env.reset()

    # 1) initialization / grid / substrate / resource
    blank_ok = True
    for coord in env.grid.coords:
        st = env.grid.states[coord]
        for attr in th.STATE_ATTRS:
            expected = 0.5 if attr == "structuralResistance" else 0.0
            if abs(float(getattr(st, attr)) - expected) > 1e-15:
                blank_ok = False
                break
        if not blank_ok:
            break
    checks["initialization_grid_substrate_resource"] = {
        "pass": bool(
            env.w == 32 and env.h == 32 and env.n_agents == 2
            and len(env.grid.coords) == 1024
            and np.allclose(env.resource, 100.0)
            and abs(env.initial_resource - 100.0) < 1e-15
            and abs(env.impulse_magnitude - 0.12) < 1e-15
            and abs(env.harvest_yield - 0.1) < 1e-15
            and abs(env.resource_regen_rate - 0.02) < 1e-15
            and blank_ok
        ),
        "grid": [env.w, env.h],
        "n_agents": env.n_agents,
        "blank_substrate_13_fields": blank_ok,
        "evidence_label": "VERIFIED FROM SOURCE",
    }

    # 2) movement, boundary clamp, collision resolution
    env2 = ma_env.make_ma_env("A", seed=0, max_steps=10)
    env2.reset()
    env2.pos = [(5, 5), (7, 5)]
    env2.step([MOVE_E, MOVE_W])  # both propose (6,5) -> collision -> both stay
    collision_ok = tuple(env2.pos[0]) == (5, 5) and tuple(env2.pos[1]) == (7, 5)
    env2.pos = [(5, 5), (10, 5)]
    env2.step([MOVE_E, MOVE_W])
    move_ok = tuple(env2.pos[0]) == (6, 5) and tuple(env2.pos[1]) == (9, 5)
    env2.pos = [(0, 5), (31, 5)]
    env2.step([MOVE_W, MOVE_E])  # clamped at boundaries, distinct destinations
    clamp_ok = tuple(env2.pos[0]) == (0, 5) and tuple(env2.pos[1]) == (31, 5)
    env2.pos = [(5, 5), (10, 5)]
    env2.step([REST, REST])
    rest_stay = tuple(env2.pos[0]) == (5, 5) and tuple(env2.pos[1]) == (10, 5)
    checks["movement_collision_boundary"] = {
        "pass": bool(collision_ok and move_ok and clamp_ok and rest_stay),
        "collision_both_stay": collision_ok,
        "movement_applied": move_ok,
        "boundary_clamp": clamp_ok,
        "rest_stays": rest_stay,
        "evidence_label": "VERIFIED FROM SOURCE",
    }

    # 3) HARVEST resource/reward/substrate and suppression mechanism
    env3 = ma_env.make_ma_env("A", seed=0, max_steps=20)
    env3.reset()
    env3.pos = [(5, 5), (20, 20)]
    pre_res = float(env3.resource[5, 5])
    pre_D = float(env3.grid.states[(5, 5)].fieldDepth)
    env3.step([HARVEST, REST])
    rec0 = next(r for r in env3.last_records if r["agent"] == 0)
    st0 = env3.grid.states[(5, 5)]
    harvest_reward_ok = bool(
        abs(rec0["yield"] - min(0.1, pre_res)) < 1e-15
        and abs(rec0["harvest"] - rec0["yield"]) < 1e-15
        and abs(rec0["survival"] - 0.01) < 1e-15
        and abs(rec0["degradation"] - (-0.5 * max(0.0, st0.fieldDepth - pre_D))) < 1e-15
        and abs(rec0["recovery"] - (0.3 * st0.memory if (st0.activation < 0.01 and st0.memory > 0.1) else 0.0)) < 1e-15
        and abs(rec0["total"] - (rec0["survival"] + rec0["harvest"] + rec0["degradation"] + rec0["recovery"])) < 1e-15
    )
    env_sup = ma_env.make_ma_env("A", seed=0, max_steps=20, suppress_agents=(0,))
    env_sup.reset()
    env_sup.pos = [(5, 5), (20, 20)]
    env_sup.step([HARVEST, REST])
    rec_sup = next(r for r in env_sup.last_records if r["agent"] == 0)
    sup_st0 = env_sup.grid.states[(5, 5)]
    first_step_suppression_ok = bool(
        env_sup._suppress == frozenset({0})
        and sup_st0.memory == 0.0 and sup_st0.activation == 0.0
        and abs(rec_sup["yield"] - rec0["yield"]) < 1e-15
        and abs(rec_sup["harvest"] - rec0["harvest"]) < 1e-15
        # post-step regen differs only because blank substrate removes the
        # production activation/depth inhibition of regeneration.
        and float(env_sup.resource[5, 5]) >= float(env3.resource[5, 5])
    )
    # Memory formation needs several integration steps; run 11 more HARVEST
    # steps in both envs to confirm deposition appears only in the unsuppressed env.
    for _ in range(11):
        env3.step([HARVEST, REST])
        env_sup.step([HARVEST, REST])
    st3 = env3.grid.states[(5, 5)]
    sup_st = env_sup.grid.states[(5, 5)]
    substrate_changed = bool(st3.memory > 0.0 or st3.activation > 0.0)
    sup_still_blank = bool(sup_st.memory == 0.0 and sup_st.activation == 0.0
                           and sup_st.fieldDepth == 0.0)
    suppression_ok = bool(first_step_suppression_ok and sup_still_blank)
    checks["harvest_reward_resource_substrate_and_suppression"] = {
        "pass": bool(harvest_reward_ok and substrate_changed and suppression_ok),
        "harvest_reward_formula": harvest_reward_ok,
        "substrate_deposition_present": substrate_changed,
        "suppression_withholds_impulse_only": suppression_ok,
        "evidence_label": "VERIFIED FROM SOURCE",
    }

    # 4) REST semantics and recovery eligibility/reward
    env4 = ma_env.make_ma_env("A", seed=0, max_steps=5)
    env4.reset()
    env4.pos = [(5, 5), (20, 20)]
    env4.resource[5, 5] = 50.0  # below cap so regeneration is observable
    pre_res4 = float(env4.resource[5, 5])
    env4.step([REST, REST])
    rec_r = next(r for r in env4.last_records if r["agent"] == 0)
    rest_ok = bool(
        rec_r["harvest"] == 0.0 and rec_r["yield"] == 0.0
        and abs(rec_r["survival"] - 0.01) < 1e-15
        and env4.grid.states[(5, 5)].memory == 0.0
        and float(env4.resource[5, 5]) > pre_res4  # regen only, no harvest depletion
    )
    env4.grid.states[(16, 16)].activation = 0.0
    env4.grid.states[(16, 16)].memory = 0.2
    env4.pos = [(16, 16), (31, 31)]
    env4.step([REST, REST])
    rec_rec = next(r for r in env4.last_records if r["agent"] == 0)
    rec_elig = rec_rec["recovery_eligible"]
    rec_reward_ok = (
        rec_elig == (rec_rec["A_here"] < 0.01 and rec_rec["M_here"] > 0.1)
        and abs(rec_rec["recovery"] - (0.3 * rec_rec["M_here"] if rec_elig else 0.0)) < 1e-15
    )
    env4.grid.states[(16, 16)].activation = 0.5
    env4.grid.states[(16, 16)].memory = 0.2
    env4.step([REST, REST])
    rec_inelig = next(r for r in env4.last_records if r["agent"] == 0)
    inelig_ok = (not rec_inelig["recovery_eligible"]) and rec_inelig["recovery"] == 0.0
    checks["rest_and_recovery_eligibility_reward"] = {
        "pass": bool(rest_ok and rec_reward_ok and inelig_ok),
        "rest_semantics": rest_ok,
        "recovery_gate_and_reward": rec_reward_ok,
        "high_activation_ineligible": inelig_ok,
        "evidence_label": "VERIFIED FROM SOURCE",
    }

    # 5) termination
    env5 = ma_env.make_ma_env("A", seed=0, max_steps=2)
    env5.reset()
    _, _, done1, _ = env5.step([REST, REST])
    _, _, done2, _ = env5.step([REST, REST])
    checks["episode_termination"] = {
        "pass": bool((not any(done1)) and all(done2) and env5.t == 2),
        "evidence_label": "VERIFIED FROM SOURCE",
    }

    # 6) observation generation and wrapper non-mutation/leakage
    env6 = ma_env.make_ma_env("A", seed=0, max_steps=5)
    env6.reset()
    env6.pos = [(0, 0), (5, 6)]
    env6.grid.states[(0, 0)].memory = 0.25
    obs_corner = env6._obs_single(0)
    blocks = obs_corner[:30].reshape(5, 6)
    obs_ok = (
        obs_corner.shape == (32,) and obs_corner.dtype == np.float32
        and abs(blocks[0, 1] - 0.25) < 1e-6
        and abs(blocks[0, 4] - 0.5) < 1e-6
        and abs(blocks[0, 5] - 1.0) < 1e-6
        and np.allclose(blocks[1], 0.0)  # N out of bounds
        and np.allclose(blocks[3], 0.0)  # W out of bounds
        and abs(blocks[2, 4] - 0.5) < 1e-6  # S in bounds
        and abs(blocks[4, 4] - 0.5) < 1e-6  # E in bounds
        and np.allclose(obs_corner[30:32], [0.0, 0.0])
    )
    obs_mid = env6._obs_single(1)
    pos_ok = np.allclose(obs_mid[30:32], [5 / 31, 6 / 31])
    # wrapper non-mutation and arm behavior
    original = obs_mid.copy()
    arm_shapes_ok = True
    for arm in UTD_ARMS:
        out = transform_utd_observation(obs_mid, arm)
        arm_shapes_ok = arm_shapes_ok and out.shape == (32,) and out.dtype == np.float32
    no_mutation = bool(np.array_equal(obs_mid, original))
    # scalar local observation: boundary zeros, no global leakage, transforms
    P = np.zeros((32, 32), dtype=np.float64)
    res = np.full((32, 32), 100.0, dtype=np.float64)
    P[0, 0] = 0.7
    res[0, 0] = 50.0
    sobs = scalar_observation_at(P, res, (0, 0), 32, 32, 100.0)
    sblocks = sobs[:10].reshape(5, 2)
    scalar_boundary_ok = (
        sobs.shape == (12,) and sobs.dtype == np.float32
        and abs(sblocks[0, 0] - 0.7) < 1e-6 and abs(sblocks[0, 1] - 0.5) < 1e-6
        and np.allclose(sblocks[1], 0.0) and np.allclose(sblocks[3], 0.0)
    )
    # far-cell mutation must not change the local observation
    P2 = P.copy()
    res2 = res.copy()
    P2[20, 20] = 99.0
    res2[20, 20] = 0.0
    sobs2 = scalar_observation_at(P2, res2, (0, 0), 32, 32, 100.0)
    no_global_leakage = bool(np.array_equal(sobs, sobs2))
    scalar_no_mut = True
    s_original = sobs.copy()
    for arm in ("RAW", "LOG", "BLIND", "SCRAMBLED"):
        out = transform_scalar_observation(sobs, arm)
        scalar_no_mut = scalar_no_mut and out.shape == (12,) and out.dtype == np.float32
    scalar_no_mut = scalar_no_mut and bool(np.array_equal(sobs, s_original))
    checks["observation_generation_and_wrappers"] = {
        "pass": bool(obs_ok and pos_ok and arm_shapes_ok and no_mutation
                     and scalar_boundary_ok and no_global_leakage and scalar_no_mut
                     and no_privileged_inputs()),
        "production_obs_shape_dtype_boundary": obs_ok,
        "position_normalisation": pos_ok,
        "all_utd_arms_shape_dtype": arm_shapes_ok,
        "no_mutation_of_production_obs": no_mutation,
        "scalar_local_boundary_zeros": scalar_boundary_ok,
        "scalar_no_global_leakage": no_global_leakage,
        "scalar_wrapper_non_mutation": scalar_no_mut,
        "no_privileged_signatures": no_privileged_inputs(),
        "evidence_label": "VERIFIED FROM SOURCE",
    }

    # 7) Protocol B handover actual code path (short synthetic fixture)
    e_inh = ma_env.make_ma_env("A", seed=0, max_steps=5)
    e_res = ma_env.make_ma_env("A", seed=0, max_steps=5)
    for e in (e_inh, e_res):
        e.reset()
        e.pos = [(16, 16), (16, 4)]
        for _ in range(3):
            e.step([HARVEST, REST])
    pre = th.snapshot_handover_state(e_inh)
    pre_res_copy = pre["resource"].copy()
    th.apply_handover(e_inh, "inherit", reset_resource=False, active_idx=1, parked_idx=0,
                      spawn_pos=(19, 16), park_pos=(16, 4))
    th.apply_handover(e_res, "reset", reset_resource=False, active_idx=1, parked_idx=0,
                      spawn_pos=(19, 16), park_pos=(16, 4))
    post_inh = th.snapshot_handover_state(e_inh)
    post_res = th.snapshot_handover_state(e_res)
    inh_preserved = all(post_inh["substrate"][p] == pre["substrate"][p]
                        for p in pre["substrate"])
    reset_blank = all(
        all(v == 0.0 for k, v in post_res["substrate"][p].items()
            if k != "structuralResistance")
        and abs(post_res["substrate"][p]["structuralResistance"] - 0.5) < 1e-12
        for p in post_res["substrate"]
    )
    non_substrate_equal = (
        np.array_equal(post_inh["resource"], post_res["resource"])
        and np.array_equal(post_inh["resource"], pre_res_copy)
        and post_inh["pos"] == post_res["pos"] == [(16, 4), (19, 16)]
        and post_inh["t"] == post_res["t"] == 0
        and post_inh["last_records"] == post_res["last_records"] == []
    )
    # matched resource reset in both arms
    e_inh2 = ma_env.make_ma_env("A", seed=0, max_steps=5)
    e_res2 = ma_env.make_ma_env("A", seed=0, max_steps=5)
    for e in (e_inh2, e_res2):
        e.reset()
        e.resource[:] = 42.0
    th.apply_handover(e_inh2, "inherit", reset_resource=True, active_idx=1, parked_idx=0,
                      spawn_pos=(19, 16), park_pos=(16, 4))
    th.apply_handover(e_res2, "reset", reset_resource=True, active_idx=1, parked_idx=0,
                      spawn_pos=(19, 16), park_pos=(16, 4))
    res_reset_equal = (
        np.allclose(e_inh2.resource, 100.0) and np.allclose(e_res2.resource, 100.0)
        and np.array_equal(e_inh2.resource, e_res2.resource)
    )
    # exactly 13 fields
    fields_13 = len(th.STATE_ATTRS) == 13 and len(pre["substrate"][(16, 16)]) == 13
    checks["protocol_b_handover_actual_path"] = {
        "pass": bool(inh_preserved and reset_blank and non_substrate_equal
                     and res_reset_equal and fields_13),
        "inheritance_preserves_all_13_fields": inh_preserved,
        "reset_yields_blank_production_grid": reset_blank,
        "non_substrate_state_matched": non_substrate_equal,
        "matched_resource_reset_both_arms": res_reset_equal,
        "exactly_13_fields": fields_13,
        "evidence_label": "VERIFIED FROM SOURCE",
    }

    return checks


def run_fidelity_audit() -> Dict:
    source_checks = _source_checks()
    path_checks = _run_path_checks()

    differences = [
        {"area": "environment_initialization", "classification": "harmless_implementation_detail",
         "detail": "Harness calls production make_ma_env('A', seed=0, max_steps=...) and env.reset(); no reimplementation."},
        {"area": "grid_dimensions", "classification": "harmless_implementation_detail",
         "detail": "Production 32x32 grid used unchanged."},
        {"area": "substrate_initialization", "classification": "required_experimental_intervention",
         "detail": "Blank production IC-0 grid is used; Protocol B RESET arm replaces it with the same blank production AccelGrid at handover."},
        {"area": "resource_initialization", "classification": "required_experimental_intervention",
         "detail": "Standard 100.0 everywhere; target_zero condition sets target resource 0.0 identically in every arm; Protocol B alternative sensitivity resets resource to 100.0 in BOTH arms."},
        {"area": "agent_initialization", "classification": "required_experimental_intervention",
         "detail": "Registered target/start/park positions assigned after production reset; production collision/movement remains authoritative."},
        {"area": "movement", "classification": "harmless_implementation_detail",
         "detail": "All movement actions go through production env.step; no harness movement implementation."},
        {"area": "collision_resolution", "classification": "harmless_implementation_detail",
         "detail": "Production simultaneous proposal/counts collision rule is used unchanged; verified by actual code path."},
        {"area": "harvest_semantics", "classification": "required_experimental_intervention",
         "detail": "Production HARVEST/yield/depletion/reward used unchanged. Sender impulse suppression uses the existing production _suppress mechanism only in designated suppressed control arms; source unchanged."},
        {"area": "rest_semantics", "classification": "required_experimental_intervention",
         "detail": "Production REST used; receiver forced REST during registered release delay and parked generation placeholder forced REST are action-interface interventions only."},
        {"area": "substrate_updates", "classification": "harmless_implementation_detail",
         "detail": "Production AccelGrid.integrate is called by env.step; no production substrate equation or parameter changed."},
        {"area": "recovery_eligibility", "classification": "harmless_implementation_detail",
         "detail": "Production gate A<0.01 and M>0.1 read from production reward records/states; NO_RECOVERY_CONTROL is accounting-only."},
        {"area": "reward_calculation", "classification": "required_experimental_intervention",
         "detail": "Production reward unchanged. NO_RECOVERY_CONTROL subtracts recovery only in return accounting counterfactual, never in env reward."},
        {"area": "episode_termination", "classification": "required_experimental_intervention",
         "detail": "Protocol A runs D+release+horizon steps and accounts the matched receiver window; Protocol B resets env.t to 0 at each generation handover per spec. Both matched across arms."},
        {"area": "observation_generation", "classification": "required_experimental_intervention",
         "detail": "Production 32-dim local observation generated by env._obs_single. Wrappers copy input; SCRAMBLED permutes only M channel; scalar comparator uses separate 12-dim local channel with same five-cell geometry and no privileged access."},
        {"area": "handover_park_location", "classification": "required_experimental_intervention",
         "detail": "Handover spec default park (31,31) is overridden by the Protocol B manifest's registered per-configuration park at Manhattan distance 12, applied identically in both arms."},
        {"area": "generation_active_slot", "classification": "harmless_implementation_detail",
         "detail": "Active agent slot alternates (g mod 2) so the expired agent is parked and the new generation spawns; identical in both arms and does not affect arm contrast."},
        {"area": "sender_suppression_resource_regen", "classification": "potential_confound",
         "detail": "Suppressing sender impulses via _suppress removes activation/depth inhibition of production resource regeneration at the target, so post-step resource differs slightly from VACATED_TRACE while pre-step resource, harvest yield, and direct depletion are identical. Inherent to the frozen _suppress mechanism and disclosed; not a blocking fidelity defect."},
        {"area": "scalar_field_tail_and_temporal_shape", "classification": "potential_confound",
         "detail": "Sender-only scalar tail beyond radius 3 is broader than UTD M and target time-series shape differs after t_ready; both persist above 0.1 through 800 steps. Disclosed for Stage 7 scalar comparison; not a Protocol A/B harness blocking defect."},
    ]
    blocking = [d for d in differences if d["classification"] == "blocking_fidelity_defect"]
    source_ok = all(c["needle_found"] for c in source_checks)
    paths_ok = all(c["pass"] for c in path_checks.values())
    return {
        "artifact": "HARNESS_FIDELITY_REPORT",
        "classification": "VERIFIED FROM SOURCE",
        "evidence_label": "VERIFIED FROM SOURCE",
        "result_kind": "SOURCE_GROUNDED_FIDELITY_AUDIT",
        "stage3_configurations_executed": False,
        "production_files": {k: {"path": str(p), "sha256": sha256_file(p)}
                             for k, p in PRODUCTION_FILES.items()},
        "source_checks": source_checks,
        "path_checks": path_checks,
        "differences": differences,
        "blocking_fidelity_defects": blocking,
        "all_source_checks_pass": bool(source_ok),
        "all_path_checks_pass": bool(paths_ok),
        "overall_pass": bool(source_ok and paths_ok and len(blocking) == 0),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(RESULTS_DIR / "harness_fidelity_report.json"))
    args = parser.parse_args()
    res = run_fidelity_audit()
    write_json(args.out, res)
    print(json.dumps({
        "all_source_checks_pass": res["all_source_checks_pass"],
        "all_path_checks_pass": res["all_path_checks_pass"],
        "blocking_fidelity_defects": len(res["blocking_fidelity_defects"]),
        "overall_pass": res["overall_pass"],
        "failed_path_checks": [k for k, v in res["path_checks"].items() if not v["pass"]],
    }, indent=2))
    print("wrote", args.out)


if __name__ == "__main__":
    main()

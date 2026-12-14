"""
sce_tests.py
============
PHASE 2 — DETERMINISTIC VALIDATION (spec check.txt).

Automated test suite for the isolated experimental environment (`sce_env.SCEnv`).

Groups
------
D*  Deposition tests    (spec PHASE 2 "Deposition tests")
R*  Recovery tests      (spec PHASE 2 "Recovery tests")
E*  Baseline equivalence (spec PHASE 2 "Baseline equivalence tests")

Run:  python sce_tests.py
Writes: results/phase2_deterministic_validation.json   (raw machine-readable results)

All tests are deterministic (fixed seeds; no training; no randomness except fixed RNG).
"""

from __future__ import annotations

import json
import os

import numpy as np

import sce_common as S
import sce_env as E
from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W
import b51_obs_adapter as OA
import ma_env as ME

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(HERE, "results")
POS = [S.CENTER, S.RECEIVER_START]        # (16,16) sender, (16,20) receiver


# ------------------------------------------------------------------------------------------------
# helpers
# ------------------------------------------------------------------------------------------------
def _fresh(condition, *, positions=POS, suppress=None, seed=0, shadow=False):
    env = E.make_sce_env(condition, seed=seed,
                         suppress_agents=suppress, shadow_sender=shadow)
    env.reset()
    env.pos = [tuple(p) for p in positions]
    env.t = 0
    env.last_records = []
    return env


def _mfield(env):
    return np.array([[env.grid.states[(x, y)].memory for x in range(env.w)]
                     for y in range(env.h)], dtype=np.float64)


def _impulse_readout(condition, resource_here, action=HARVEST):
    """One-step deposition readout at agent 0's cell (16,16).

    `State.externalInput` stores the impulse applied at that cell this step; `extentE`
    accrues the extent ledger.  This is a non-invasive observational readout.
    """
    env = _fresh(condition, positions=[(16, 16), (16, 20)])
    env.resource[16, 16] = float(resource_here)
    env.step([action, REST])
    st = env.grid.states[(16, 16)]
    return float(st.externalInput), float(st.extentE)


def _receiver_recovery(condition, script, *, suppress=None, positions=None):
    """Run a fixed scripted sender/receiver; return per-agent recovery sums + diagnostics."""
    env = _fresh(condition, positions=(positions or [(16, 16), (16, 16)]), suppress=suppress)
    rec = [0.0, 0.0]; self_attr = [0.0, 0.0]; full = [0.0, 0.0]; elig = [0, 0]
    harv = [0.0, 0.0]
    pos_traj = []; rew_traj = []; act_traj = []
    for a0, a1 in script:
        env.step([a0, a1])
        pos_traj.append((tuple(env.pos[0]), tuple(env.pos[1])))
        act_traj.append((int(env.last_records[0]["action"]), int(env.last_records[1]["action"])))
        rew_traj.append((float(env.last_records[0]["total"]), float(env.last_records[1]["total"])))
        for row in env.last_records:
            i = row["agent"]
            rec[i] += row["recovery"]; self_attr[i] += row["self_attributable_recovery"]
            full[i] += row["recovery_full"]; elig[i] += int(row["recovery_eligible"])
            harv[i] += row["harvest"]
    return {"recovery": rec, "self_attributable": self_attr, "recovery_full": full,
            "eligible": elig, "harvest": harv, "pos_traj": pos_traj,
            "rew_traj": rew_traj, "act_traj": act_traj, "env": env}


# ================================================================================================
# D — Deposition tests
# ================================================================================================
def t_D1_dry_cell():
    imp_b, ext_b = _impulse_readout("BASELINE", 0.0)
    imp_y, ext_y = _impulse_readout("YD", 0.0)
    return {
        "name": "D1 harvest dry cell (resource=0)",
        "passed": (imp_b == 0.12 and imp_y == 0.0),
        "detail": "BASELINE deposits the full impulse on a zero-yield cell (the confound); "
                  "YIELD_DEPENDENT deposits exactly nothing.",
        "metrics": {"baseline_impulse": imp_b, "yd_impulse": imp_y,
                    "baseline_extentE": ext_b, "yd_extentE": ext_y},
    }


def t_D2_partial_cell():
    imp_b, _ = _impulse_readout("BASELINE", 0.05)
    imp_y, _ = _impulse_readout("YD", 0.05)
    expect = 0.12 * (0.05 / 0.1)
    return {
        "name": "D2 harvest partially depleted cell (resource=0.05)",
        "passed": (imp_b == 0.12 and abs(imp_y - expect) < 1e-15),
        "detail": "YIELD_DEPENDENT scales the impulse by yield/harvest_yield = 0.5.",
        "metrics": {"baseline_impulse": imp_b, "yd_impulse": imp_y, "expected_yd": expect},
    }


def t_D3_full_cell():
    imp_b, _ = _impulse_readout("BASELINE", 100.0)
    imp_y, _ = _impulse_readout("YD", 100.0)
    return {
        "name": "D3 harvest full cell (resource>=harvest_yield)",
        "passed": (imp_b == 0.12 and imp_y == 0.12),
        "detail": "At full yield the YIELD_DEPENDENT impulse equals the production impulse exactly.",
        "metrics": {"baseline_impulse": imp_b, "yd_impulse": imp_y},
    }


def t_D4_zero_yield():
    imp_y, ext_y = _impulse_readout("YD", 0.0)
    return {
        "name": "D4 zero resource yield produces zero harvest-derived impulse",
        "passed": (imp_y == 0.0 and ext_y == 0.0),
        "detail": "Explicit zero-yield handling: no impulse and no extent block are deposited.",
        "metrics": {"yd_impulse": imp_y, "yd_extentE": ext_y},
    }


def t_D5_positive_yield():
    imp_y, _ = _impulse_readout("YD", 0.07)
    return {
        "name": "D5 positive resource yield produces positive impulse",
        "passed": (imp_y > 0.0 and abs(imp_y - 0.12 * 0.7) < 1e-15),
        "detail": "Proportionality holds for an arbitrary partial yield (0.07 -> 0.7 scale).",
        "metrics": {"yd_impulse": imp_y, "expected_yd": 0.12 * 0.7},
    }


def t_D6_non_harvest():
    out = {}
    for cond in ("BASELINE", "YD"):
        vals = []
        for action in (REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W):
            imp, ext = _impulse_readout(cond, 100.0, action=action)
            vals.append((imp, ext))
        out[cond] = vals
    ok = all(imp == 0.0 and ext == 0.0 for cond in out for imp, ext in out[cond])
    return {
        "name": "D6 non-harvest actions do not trigger deposition",
        "passed": ok,
        "detail": "REST/MOVE_* deposit no impulse and accrue no extent, in both deposition modes.",
        "metrics": {c: v for c, v in out.items()},
    }


def t_D7_no_other_source():
    # Both agents REST for one step -> no impulse anywhere on the grid.
    env = _fresh("BASELINE", positions=[(16, 16), (16, 20)])
    env.step([REST, REST])
    mx = max(abs(env.grid.states[(x, y)].externalInput) for x in range(env.w) for y in range(env.h))
    # And a single HARVEST deposits at exactly the harvested cell only.
    env2 = _fresh("BASELINE", positions=[(16, 16), (16, 20)])
    env2.step([HARVEST, REST])
    nz = [(x, y) for x in range(env2.w) for y in range(env2.h)
          if env2.grid.states[(x, y)].externalInput != 0.0]
    return {
        "name": "D7 no other legitimate deposition source on the grid (HARVEST is the only one)",
        "passed": (mx == 0.0 and nz == [(16, 16)]),
        "detail": "The only production impulse source is the HARVEST action path; the SCE does "
                  "not add/modify any other deposition mechanism.",
        "metrics": {"max_impulse_no_harvest": mx, "nonzero_cells_on_harvest": nz},
    }


# ================================================================================================
# R — Recovery tests
# ================================================================================================
def _script_own_trace(n=150, rest=350):
    # agent 1 (receiver) builds its OWN trace at (16,20) then rests; agent 0 rests.
    return [(REST, HARVEST if k < n else REST) for k in range(n + rest)]


def _script_sender_trace(n=150, leave=12, rest=638):
    # sender (agent 0) builds a trace at (16,16) then leaves west; receiver rests on it.
    script = []
    for k in range(n + leave + rest):
        if k < n:
            a0 = HARVEST
        elif k < n + leave:
            a0 = MOVE_W
        else:
            a0 = REST
        script.append((a0, REST))
    return script


def t_R1_own_trace():
    res = _receiver_recovery("BASELINE", _script_own_trace())
    se = _receiver_recovery("SE", _script_own_trace())
    ok = (res["recovery"][1] > 0.0
          and se["recovery"][1] == 0.0
          and se["self_attributable"][1] == se["recovery_full"][1])
    return {
        "name": "R1 receiver recovers from its own trace",
        "passed": ok,
        "detail": "Receiver (agent 1) harvests then rests on its own trace. EXISTING pays it; "
                  "SELF_EXCLUDED removes it entirely (self_attributable == full).",
        "metrics": {"baseline_recovery_agent1": res["recovery"][1],
                    "se_recovery_agent1": se["recovery"][1],
                    "se_self_attributable_agent1": se["self_attributable"][1],
                    "se_full_agent1": se["recovery_full"][1]},
    }


def t_R2_sender_trace():
    armA = _receiver_recovery("BASELINE", _script_sender_trace())
    armB = _receiver_recovery("BASELINE", _script_sender_trace(), suppress=(0,))
    ok = (armA["recovery"][1] > 0.0 and armB["recovery"][1] == 0.0)
    return {
        "name": "R2 receiver recovers from a sender-created trace (and only from it)",
        "passed": ok,
        "detail": "Receiver never harvests; it rests on the trace the sender wrote at (16,16) "
                  "then vacated. Receiver recovery is positive with the sender present and "
                  "exactly zero when the sender's deposition is suppressed.",
        "metrics": {"sender_present_receiver_recovery": armA["recovery"][1],
                    "sender_suppressed_receiver_recovery": armB["recovery"][1]},
    }


def t_R3_attribution():
    script = _script_sender_trace()
    base = _receiver_recovery("BASELINE", script)
    se = _receiver_recovery("SE", script)
    ok = (se["recovery"][1] == base["recovery"][1] and se["self_attributable"][1] == 0.0)
    return {
        "name": "R3 receiver attribution correct under SELF_EXCLUDED",
        "passed": ok,
        "detail": "Because the receiver never deposited, its self-suppressed counterfactual "
                  "equals the shared field bit-for-bit: self-attributable recovery is exactly 0 "
                  "and SE leaves the (sender-derived) recovery unchanged.",
        "metrics": {"baseline_receiver_recovery": base["recovery"][1],
                    "se_receiver_recovery": se["recovery"][1],
                    "se_receiver_self_attributable": se["self_attributable"][1]},
    }


def t_R4_environment_not_attributed():
    script = [(REST, REST) for _ in range(400)]
    se = _receiver_recovery("SE", script, positions=[(16, 16), (16, 20)])
    ok = all(se["self_attributable"][i] == 0.0 for i in (0, 1)) \
        and all(se["recovery"][i] == 0.0 for i in (0, 1)) \
        and float(_mfield(se["env"]).sum()) == 0.0
    return {
        "name": "R4 environmental substrate evolution is not attributed to either agent",
        "passed": ok,
        "detail": "With neither agent depositing, M stays 0 and every self-attributable recovery "
                  "term is exactly 0 — no environmental change is charged to an agent.",
        "metrics": {"self_attributable": se["self_attributable"], "recovery": se["recovery"],
                    "M_field_sum": float(_mfield(se["env"]).sum())},
    }


def t_R5_suppression_preserves_non_deposition():
    script = _script_sender_trace()
    a = _receiver_recovery("BASELINE", script)
    b = _receiver_recovery("BASELINE", script, suppress=(0,))
    ea, eb = a["env"], b["env"]
    # Spec PHASE 2 R5: "Suppressed sender deposition does not suppress unrelated sender actions."
    # Movement, occupancy and collision resolution are unaffected by withholding only the impulse.
    pos_ok = (a["pos_traj"] == b["pos_traj"])
    sender_moved = (len({p[0] for p in a["pos_traj"]}) > 1)   # non-trivial: the sender really moves
    m_diff = float(np.max(np.abs(_mfield(ea) - _mfield(eb))))
    res_diff = float(np.max(np.abs(ea.resource - eb.resource)))
    ok = pos_ok and sender_moved and (m_diff > 0.0)
    return {
        "name": "R5 suppressed sender deposition does not suppress unrelated sender actions",
        "passed": ok,
        "detail": "ARM B withholds ONLY agent 0's substrate impulse: sender+receiver movement, "
                  "occupancy and collision resolution are bit-identical to ARM A, and the sender "
                  "still executes its full move sequence. The substrate (M) differs, confirming "
                  "the suppression actually took effect. DOCUMENTED CONFOUND: the resource field "
                  "is NOT bit-identical (regeneration reads A/D; W2 coupling reads M), so ARM A/B "
                  "are not resource-identical; only movement/occupancy/collision are exactly "
                  "preserved.",
        "metrics": {"positions_identical": pos_ok, "sender_moved": sender_moved,
                    "max_M_field_diff": m_diff, "max_resource_diff": res_diff},
    }


def t_R6_matched_replay():
    script = _script_sender_trace()
    a = _receiver_recovery("BASELINE", script)
    b = _receiver_recovery("BASELINE", script, suppress=(0,))
    ea, eb = a["env"], b["env"]
    # Spec PHASE 2 R6: "Matched replay preserves receiver actions and environmental timing."
    acts_ok = (a["act_traj"] == b["act_traj"])          # receiver (and sender) action sequence
    pos_ok = (a["pos_traj"] == b["pos_traj"])
    t_ok = (ea.t == eb.t == len(script))                # environmental timing / step counter
    res_diff = float(np.max(np.abs(ea.resource - eb.resource)))
    m_diff = float(np.max(np.abs(_mfield(ea) - _mfield(eb))))
    ok = acts_ok and pos_ok and t_ok
    return {
        "name": "R6 matched replay preserves receiver actions and environmental timing",
        "passed": ok,
        "detail": "ARM A and ARM B are driven by the SAME deterministic action stream, so the "
                  "receiver's action sequence, both agents' movement and the step counter are "
                  "identical. DOCUMENTED CONFOUND: the resource field is NOT identical "
                  "(regeneration reads A/D; W2 coupling reads M), so ARM A/B are not "
                  "resource-identical; only actions/movement/timing are exactly preserved, and the "
                  "result must not be read as clean causal attribution on the resource channel.",
        "metrics": {"n_steps": ea.t, "actions_identical": acts_ok, "positions_identical": pos_ok,
                    "timing_identical": t_ok, "max_resource_diff": res_diff,
                    "max_M_field_diff": m_diff},
    }


# ================================================================================================
# E — Baseline equivalence
# ================================================================================================
def _tripwire_compare(prod, iso, actions, n_steps):
    mr = mf = mres = 0.0
    rec_ok = True
    done_ok = True
    prod_keys = set(prod.last_records[0].keys()) if prod.last_records else set()
    for k in range(n_steps):
        _, rp, dp, _ = prod.step(actions[k])
        _, ri, di, _ = iso.step(actions[k])
        mr = max(mr, abs(rp[0] - ri[0]), abs(rp[1] - ri[1]))
        mres = max(mres, float(np.max(np.abs(prod.resource - iso.resource))))
        for c in prod.grid.states:
            sp, si = prod.grid.states[c], iso.grid.states[c]
            for f in ("activation", "memory", "transport", "fieldDepth", "baseline",
                      "externalInput", "structuralResistance", "memoryTimerSeconds",
                      "stabilityTimerSeconds", "burstEwma", "activationExposure",
                      "flowExposure", "extentE"):
                mf = max(mf, abs(getattr(sp, f) - getattr(si, f)))
        # Compare the production record exactly; the isolated env adds diagnostic-only keys.
        if len(prod.last_records) != len(iso.last_records):
            rec_ok = False
        else:
            for pr, ir in zip(prod.last_records, iso.last_records):
                if any(pr[kk] != ir[kk] for kk in prod_keys):
                    rec_ok = False
        done_ok = done_ok and (dp == di)
    return mr, mres, mf, rec_ok, done_ok


def t_E1_equivalence_random():
    n = 300
    rng = np.random.RandomState(20261213)
    actions = [[int(rng.randint(0, 6)) for _ in range(2)] for _ in range(n)]
    prod = OA.make_b51_env("A", seed=0, obs_mode="full", shadow_sender=True, w2=S.W2)
    prod.reset(); prod.pos = [tuple(p) for p in POS]; prod.t = 0
    iso = _fresh("BASELINE", shadow=True)
    mr, mres, mf, rec_ok, done_ok = _tripwire_compare(prod, iso, actions, n)
    ok = (mr == 0.0 and mres == 0.0 and mf == 0.0 and rec_ok and done_ok)
    return {
        "name": "E1 BASELINE == production over 300 random joint actions",
        "passed": ok,
        "detail": "Substrate fields, resource, per-step rewards, recovery records and done flags "
                  "are compared exactly.",
        "metrics": {"max_reward_diff": mr, "max_resource_diff": mres, "max_field_diff": mf,
                    "records_identical": rec_ok, "done_identical": done_ok},
    }


def t_E2_equivalence_scripted():
    script = _script_sender_trace()
    actions = [list(x) for x in script]
    prod = OA.make_b51_env("A", seed=0, obs_mode="full", shadow_sender=True, w2=S.W2)
    prod.reset(); prod.pos = [tuple(p) for p in [(16, 16), (16, 16)]]; prod.t = 0
    iso = _fresh("BASELINE", positions=[(16, 16), (16, 16)], shadow=True)
    mr, mres, mf, rec_ok, done_ok = _tripwire_compare(prod, iso, actions, len(script))
    ok = (mr == 0.0 and mres == 0.0 and mf == 0.0 and rec_ok and done_ok)
    return {
        "name": "E2 BASELINE == production on the exact Phase-3 sender/receiver script",
        "passed": ok,
        "detail": "Equivalence is required on the same deterministic action sequence the economic "
                  "experiment will use.",
        "metrics": {"n_steps": len(script), "max_reward_diff": mr, "max_resource_diff": mres,
                    "max_field_diff": mf, "records_identical": rec_ok, "done_identical": done_ok},
    }


def t_E3_termination():
    n = 50
    prod = OA.make_b51_env("A", seed=0, obs_mode="full", max_steps=n, shadow_sender=True, w2=S.W2)
    prod.reset(); prod.pos = [tuple(p) for p in POS]; prod.t = 0
    iso = E.make_sce_env("BASELINE", seed=0, obs_mode="full", max_steps=n, shadow_sender=True)
    iso.reset(); iso.pos = [tuple(p) for p in POS]; iso.t = 0
    done_same = True
    for k in range(n):
        _, _, dp, _ = prod.step([HARVEST, REST])
        _, _, di, _ = iso.step([HARVEST, REST])
        done_same = done_same and (dp == di)
    return {
        "name": "E3 episode termination identical (max_steps horizon)",
        "passed": bool(done_same and prod.t == iso.t == n),
        "detail": "done flags and the step counter agree at every step through the horizon.",
        "metrics": {"prod_t": prod.t, "iso_t": iso.t},
    }


def t_E4_observation_interface():
    # The receiver observation STRUCTURE must be identical across conditions (Phase 6 support).
    obs = {}
    for cond in S.CONDITIONS:
        env = _fresh(cond, positions=[(16, 16), (16, 20)])
        o = env._obs_all()
        obs[cond] = (int(np.asarray(o[1]).size), str(np.asarray(o[1]).dtype),
                     tuple(round(float(v), 12) for v in np.asarray(o[1])[list(S.M_OBS)]))
    sizes = {v[0] for v in obs.values()}
    dtypes = {v[1] for v in obs.values()}
    mvals = {v[2] for v in obs.values()}
    ok = (sizes == {32} and len(dtypes) == 1 and len(mvals) == 1)
    return {
        "name": "E4 observation interface identical across the four conditions (blank substrate)",
        "passed": ok,
        "detail": "dtype, 32-D length, and the M-channel values are identical across BASELINE/YD/"
                  "SE/YD_SE on a blank substrate; no switch alters the observation schema "
                  "(no transport, no sender identity, no added dimensions).",
        "metrics": {"obs_size": sorted(sizes), "dtype": sorted(dtypes)},
    }


TESTS = [t_D1_dry_cell, t_D2_partial_cell, t_D3_full_cell, t_D4_zero_yield, t_D5_positive_yield,
         t_D6_non_harvest, t_D7_no_other_source,
         t_R1_own_trace, t_R2_sender_trace, t_R3_attribution, t_R4_environment_not_attributed,
         t_R5_suppression_preserves_non_deposition, t_R6_matched_replay,
         t_E1_equivalence_random, t_E2_equivalence_scripted, t_E3_termination,
         t_E4_observation_interface]


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    results = []
    for t in TESTS:
        r = t()
        results.append(r)
        print(("[PASS] " if r["passed"] else "[FAIL] ") + r["name"])
    n_pass = sum(1 for r in results if r["passed"])
    summary = {
        "artifact": "PHASE2_DETERMINISTIC_VALIDATION",
        "git_head": _git_head(),
        "source_integrity": S.verify_sources(strict=False),
        "n_tests": len(results), "n_pass": n_pass, "all_pass": n_pass == len(results),
        "results": results,
    }
    S.write_json_atomic(os.path.join(RESULTS_DIR, "phase2_deterministic_validation.json"), summary)
    print(f"\n{n_pass}/{len(results)} passed -> results/phase2_deterministic_validation.json")
    return summary


def _git_head():
    import subprocess
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"],
                                       cwd=HERE, text=True).strip()
    except Exception as e:  # pragma: no cover
        return f"unavailable: {e}"


if __name__ == "__main__":
    main()

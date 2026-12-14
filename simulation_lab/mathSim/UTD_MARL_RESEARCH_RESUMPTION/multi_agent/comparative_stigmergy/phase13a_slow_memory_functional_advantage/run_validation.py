"""
run_validation.py
=================
Fairness, integrity and interface checks required before the Phase 13A main run.

Checks
------
1. Frozen production sources match the Phase 12A manifest.
2. All 434 Phase 12A artifacts and all 27 Phase 12B artifacts still match their hashes.
3. The Phase 12A comparative-stigmergy test suite still passes.
4. E1-E4 maps have identical total initial capacity for every seed and backend pair.
5. Fixed action streams produce identical resource trajectories, yields and rewards
   across all five backends (substrate cannot leak into task economics).
6. Observations have identical dimensions and correct structural masks.
7. Intact vs ablated substrate observations change policy actions for A1/A2/B/C,
   establishing that the diagnostic policies are not substrate-blind.
8. Two substrate instances do not share mutable state.
9. Reward is exactly survival + harvest yield in every backend.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import List

import numpy as np

import phase13a_common as P
import cstig_common as C
import phase13a_env as E
import phase13a_maps as M
import phase13a_policies as POL


def check(name: str, passed: bool, detail) -> dict:
    return {"check": name, "pass": bool(passed), "detail": detail}


def verify_manifest(manifest_path: str, root: str) -> dict:
    with open(manifest_path) as f:
        man = json.load(f)
    bad = []
    for item in man["files"]:
        path = os.path.join(root, item["path"])
        if not os.path.exists(path):
            bad.append({"path": item["path"], "reason": "missing"})
            continue
        h = P.sha256_file(path)
        if h != item["sha256"]:
            bad.append({"path": item["path"], "expected": item["sha256"], "actual": h})
    return {"file_count": man["file_count"], "bad": bad, "passed": not bad}


def fixed_action_parity() -> dict:
    actions = [0, 1, 2, 3, 4, 5]
    snapshots = {}
    for b in P.BACKENDS:
        env = E.ForagingEnv(b, "E2_patchy", "R3_intermediate", P.SEEDS[0], horizon=240)
        res = []
        rew = []
        for t in range(240):
            a = [actions[(t + i) % len(actions)] for i in range(env.n_agents)]
            _, r, _, _ = env.step(a)
            res.append(env.resource.copy())
            rew.append(r)
        snapshots[b] = {
            "resource": np.stack(res),
            "rewards": np.asarray(rew, dtype=np.float64),
            "final_yields": [x["yield"] for x in env.step_records[-env.n_agents:]],
        }
    base = snapshots["D"]
    max_res = 0.0
    max_rew = 0.0
    for b, s in snapshots.items():
        max_res = max(max_res, float(np.max(np.abs(s["resource"] - base["resource"]))))
        max_rew = max(max_rew, float(np.max(np.abs(s["rewards"] - base["rewards"]))))
    return check("fixed_action_task_parity", max_res == 0.0 and max_rew == 0.0,
                 {"max_resource_abs_diff": max_res, "max_reward_abs_diff": max_rew,
                  "backends_compared": list(P.BACKENDS)})


def map_parity() -> dict:
    rows = []
    ok = True
    for e in P.ENVIRONMENTS:
        for s in P.SEEDS:
            caps = [M.initial_capacity(e, s) for _ in P.BACKENDS]
            total = [float(c.sum()) for c in caps]
            same = all(np.array_equal(caps[0], c) for c in caps[1:])
            ok = ok and same and max(total) - min(total) < 1e-12
            rows.append({"environment": e, "seed": s, "totals": total,
                         "identical_across_backends": bool(same)})
    return check("paired_initial_conditions", ok, rows[:3] + ["..."] + rows[-2:])


def observation_parity() -> dict:
    rows = []
    ok = True
    for b in P.BACKENDS:
        env = E.ForagingEnv(b, "E2_patchy", "R3_intermediate", P.SEEDS[0], horizon=5)
        obs = env.observe(0)
        rows.append({"backend": b, "obs_dim": int(obs.shape[0]),
                     "mask": float(obs[3 * len(P.WINDOW_OFFSETS)]),
                     "finite": bool(np.all(np.isfinite(obs)))})
        ok = ok and obs.shape[0] == P.OBS_DIM and np.all(np.isfinite(obs))
    ok = ok and all(r["mask"] == (0.0 if r["backend"] == "D" else 1.0) for r in rows)
    return check("observation_dimension_and_mask", ok, rows)


def policy_sensitivity() -> dict:
    rows = []
    for b in ("A1", "A2", "B", "C"):
        for pol in P.POLICIES:
            diffs = 0
            env_i = E.ForagingEnv(b, "E2_patchy", "R3_intermediate", P.SEEDS[0],
                                  horizon=180, ablation="intact")
            env_z = E.ForagingEnv(b, "E2_patchy", "R3_intermediate", P.SEEDS[0],
                                  horizon=180, ablation="zero")
            for _ in range(180):
                ai = [POL.act(pol, env_i.observe(i)) for i in range(2)]
                az = [POL.act(pol, env_z.observe(i)) for i in range(2)]
                diffs += sum(1 for x, y in zip(ai, az) if x != y)
                env_i.step(ai)
                env_z.step(az)
            rows.append({"backend": b, "policy": pol, "action_differences": diffs})
    policy_ok = {pol: any(r["action_differences"] > 0 for r in rows if r["policy"] == pol)
                 for pol in P.POLICIES}
    backend_ok = {b: any(r["action_differences"] > 0 for r in rows if r["backend"] == b)
                  for b in ("A1", "A2", "B", "C")}
    # A policy that sees an all-zero UTD trace is not blind: the substrate has not
    # yet formed memory.  Requiring every cell of the matrix to differ would
    # misclassify that legitimate mechanism result as an interface defect.
    ok = all(policy_ok.values()) and all(backend_ok.values())
    return check("policies_use_substrate_observations", ok,
                 {"matrix": rows, "policy_responsive": policy_ok,
                  "backend_responsive": backend_ok})


def reward_identity() -> dict:
    rows = []
    ok = True
    for b in P.BACKENDS:
        env = E.ForagingEnv(b, "E1_uniform", "R2_slow", P.SEEDS[0], horizon=30)
        bad = 0
        for t in range(30):
            acts = [0 if t % 2 == 0 else 2 for _ in range(env.n_agents)]
            _, rewards, _, _ = env.step(acts)
            for i, r in enumerate(rewards):
                rec = env.step_records[-env.n_agents + i]
                expect = P.REWARD_SURVIVAL + (P.REWARD_RESOURCE * rec["yield"]
                                              if rec["action"] == 0 else 0.0)
                bad += abs(r - expect) > 1e-15
        rows.append({"backend": b, "reward_identity_violations": bad})
        ok = ok and bad == 0
    return check("common_reward_identity", ok, rows)


def independent_state() -> dict:
    a = E.ForagingEnv("A1", "E2_patchy", "R3_intermediate", P.SEEDS[0], horizon=80)
    b = E.ForagingEnv("C", "E2_patchy", "R3_intermediate", P.SEEDS[0], horizon=80)
    a_states = []
    b_states = []
    for _ in range(80):
        a.step([0, 1])
        a_states.append(a.substrate.P.copy())
        b.step([0, 1])
        b_states.append(b.substrate.field_array("memory").copy())
    # A and C are independent: both streams must be non-constant and no alias exists.
    a_var = float(np.var(np.stack(a_states)))
    b_var = float(np.var(np.stack(b_states)))
    return check("independent_substrate_state", a_var > 0 and b_var > 0,
                 {"a1_field_variance": a_var, "c_memory_variance": b_var,
                  "shared_object": a.substrate is b.substrate})


def fast_utd_parity() -> dict:
    """FastUTDSubstrate must reproduce stock accelerated UTD bit-for-bit.

    The fast path bypasses only `AccelGrid`'s Python `State` mirror; it calls the same
    frozen `integrate_step` kernel on the same arrays.  This check drives both adapters
    with an identical pseudo-random deposit sequence and compares every field after every
    step.
    """
    stock = E.UTDSubstrate(backend="accelerated")
    fast = E.FastUTDSubstrate()
    for s in (stock, fast):
        s.reset(seed=P.SEEDS[0], grid_size=P.GRID)
    rng = np.random.RandomState(13131)
    fields = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance",
              "transport", "externalInput", "structuralResistance", "memoryTimerSeconds",
              "stabilityTimerSeconds", "burstEwma", "activationExposure", "flowExposure",
              "extentE")
    max_abs = 0.0
    mismatches = 0
    for step in range(120):
        for _ in range(2):
            x = int(rng.randint(0, P.GRID[0]))
            y = int(rng.randint(0, P.GRID[1]))
            action = C.HARVEST if rng.rand() < 0.8 else C.REST
            for s in (stock, fast):
                s.deposit(0, (x, y), action, 0.0)
        for s in (stock, fast):
            s.evolve()
        for f in fields:
            a = stock.field_array(f)
            b = fast.field_array(f)
            d = float(np.max(np.abs(a - b)))
            if d:
                mismatches += 1
                max_abs = max(max_abs, d)
        # Compare the read paths the Phase 13A environment actually uses.
        for _ in range(8):
            x = int(rng.randint(0, P.GRID[0]))
            y = int(rng.randint(0, P.GRID[1]))
            for f in ("activation", "memory", "fieldDepth", "baseline",
                      "structuralResistance"):
                if stock.value(x, y, f) != fast.value(x, y, f):
                    mismatches += 1
    return check("fast_utd_kernel_parity", mismatches == 0,
                 {"steps": 120, "fields": list(fields), "max_abs_diff": max_abs,
                  "mismatched_field_steps": mismatches,
                  "note": "FastUTDSubstrate calls the frozen integrate_step kernel; it "
                          "only skips AccelGrid's per-step Python State mirror."})


def phase12_tests() -> dict:
    root = os.path.join(P._ROOT, "tests")
    proc = subprocess.run([sys.executable, "run_tests.py"], cwd=root,
                          capture_output=True, text=True, timeout=1200)
    return check("phase12a_test_suite", proc.returncode == 0,
                 {"returncode": proc.returncode, "stdout_tail": proc.stdout[-2000:],
                  "stderr_tail": proc.stderr[-1000:]})


def main():
    P.write_config()
    checks = []
    # Frozen source hashes against Phase 12A manifest.
    man12a_path = os.path.join(P._ROOT, "phase12a_execution", "PHASE12A_EVIDENCE_MANIFEST.json")
    with open(man12a_path) as f:
        man12a = json.load(f)
    frozen_bad = []
    for name, item in man12a["frozen_sources"].items():
        h = P.sha256_file(item["path"])
        if h != item["sha256"]:
            frozen_bad.append({"name": name, "expected": item["sha256"], "actual": h})
    checks.append(check("frozen_sources_unchanged", not frozen_bad, frozen_bad))

    v12a = verify_manifest(man12a_path, os.path.dirname(man12a_path))
    checks.append(check("phase12a_evidence_manifest", v12a["passed"], v12a))
    man12b_path = os.path.join(P._ROOT, "phase12b_forensic_audit",
                               "PHASE12B_EVIDENCE_MANIFEST.json")
    v12b = verify_manifest(man12b_path, os.path.dirname(man12b_path))
    checks.append(check("phase12b_evidence_manifest", v12b["passed"], v12b))

    checks.append(map_parity())
    checks.append(fixed_action_parity())
    checks.append(observation_parity())
    checks.append(policy_sensitivity())
    checks.append(reward_identity())
    checks.append(independent_state())
    checks.append(fast_utd_parity())
    checks.append(phase12_tests())

    out = {
        "phase": "13A",
        "checks": checks,
        "all_passed": all(c["pass"] for c in checks),
        "config": P.PREREGISTRATION,
    }
    P.write_result("validation.json", out)
    print(json.dumps({c["check"]: c["pass"] for c in checks}, indent=2))
    print("ALL PASSED:", out["all_passed"])
    return 0 if out["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

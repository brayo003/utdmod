"""
Phase 14I — Stage A: Production positive control.

Runs a deterministic HARVEST-then-REST schedule to verify the production
recovery gate fires and the substrate pathway is functioning. This is not
autonomous learning — it is an existence check for the Phase 14I environment
integration.

If this stage fails (no recovery events), all learning stages must stop.
"""
from __future__ import annotations

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import numpy as np

import phase14i_config as C
from phase14_env import HARVEST, REST, GAIN_EPS, ProductionSession, behaviour_metrics


# ------------------------------------------------------------------ JSON encoder
class _Encoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, np.bool_):
            return bool(obj)
        return super().default(obj)


# ------------------------------------------------------------------ local harvest baseline
def run_local_harvest(seed: int = 0) -> float:
    """HARVEST every step on the training geometry. Returns total reward."""
    session = ProductionSession(n_agents=1, seed=int(seed))
    observations = session.reset(C.TRAIN_GEOMETRY, C.TRAIN_START)
    total = 0.0
    for _ in range(C.STEPS):
        observations, rewards, done, _ = session.step([HARVEST])
        total += float(rewards[0])
        if done:
            break
    return float(total)


# ------------------------------------------------------------------ scripted schedule
def _scripted_action(step: int, harvest_steps: int, rest_steps: int) -> int:
    """Return the scripted action for the given environment step."""
    if step < harvest_steps:
        return HARVEST
    elif step < harvest_steps + rest_steps:
        return REST
    else:
        return HARVEST


# ------------------------------------------------------------------ positive control run
def run_positive_control(seed: int = 0) -> dict:
    """
    Run one 800-step episode with the scripted positive-control schedule:
      steps 0–299:   HARVEST (build M)
      steps 300–449: REST   (let A decay to < 0.01)
      steps 450–799: HARVEST (continue)

    Returns a full diagnostic dict. 'passed' is True iff recovery_events > 0
    and total_recovery > GAIN_EPS.
    """
    harvest_steps = C.STAGE_A_HARVEST_STEPS  # 300
    rest_steps = C.STAGE_A_REST_STEPS        # 150

    session = ProductionSession(n_agents=1, seed=int(seed))
    observations = session.reset(C.TRAIN_GEOMETRY, C.TRAIN_START)

    actions_list = []
    rewards_list = []
    A_trace = []
    M_trace = []
    recovery_trace = []
    eligible_trace = []

    for step in range(C.STEPS):
        action = _scripted_action(step, harvest_steps, rest_steps)
        observations, step_rewards, done, records = session.step([action])
        rec = records[0]

        actions_list.append(int(action))
        rewards_list.append(float(step_rewards[0]))
        A_trace.append(float(rec["A_here"]))
        M_trace.append(float(rec["M_here"]))
        recovery_trace.append(float(rec.get("recovery", 0.0)))
        eligible_trace.append(bool(rec.get("recovery_eligible", False)))

        if done:
            break

    # Aggregate metrics
    total_reward = float(sum(rewards_list))
    total_recovery = float(sum(recovery_trace))
    recovery_events = int(sum(1 for r in recovery_trace if r > 0.0))
    eligibility_steps = int(sum(eligible_trace))

    first_eligible_step = next(
        (t for t, e in enumerate(eligible_trace) if e), None)
    first_recovery_step = next(
        (t for t, r in enumerate(recovery_trace) if r > 0.0), None)

    M_at_rest_start = float(M_trace[harvest_steps]) if harvest_steps < len(M_trace) else 0.0
    A_at_rest_start = float(A_trace[harvest_steps]) if harvest_steps < len(A_trace) else 0.0
    rest_end = harvest_steps + rest_steps - 1
    A_at_rest_end = float(A_trace[rest_end]) if rest_end < len(A_trace) else 0.0
    M_at_rest_end = float(M_trace[rest_end]) if rest_end < len(M_trace) else 0.0

    local_harvest_total = run_local_harvest(seed=seed)
    gain_over_local = float(total_reward - local_harvest_total)

    # Failure reason
    failure_reason = None
    if M_at_rest_start <= C.ELIGIBILITY_M_THRESHOLD:
        failure_reason = (
            f"M at REST start ({M_at_rest_start:.4f}) did not exceed "
            f"threshold {C.ELIGIBILITY_M_THRESHOLD}")
    elif A_at_rest_end >= C.ELIGIBILITY_A_THRESHOLD:
        failure_reason = (
            f"A at REST end ({A_at_rest_end:.5f}) did not fall below "
            f"threshold {C.ELIGIBILITY_A_THRESHOLD}")
    elif recovery_events == 0:
        failure_reason = "no recovery events despite adequate substrate state"
    elif total_recovery <= GAIN_EPS:
        failure_reason = f"total recovery {total_recovery:.4f} <= GAIN_EPS {GAIN_EPS}"

    passed = (recovery_events > 0 and total_recovery > GAIN_EPS)

    return {
        "seed": int(seed),
        "schedule": {
            "harvest_steps": int(harvest_steps),
            "rest_steps": int(rest_steps),
            "total_steps": int(len(actions_list)),
        },
        "actions": actions_list,
        "rewards": rewards_list,
        "A_trace": A_trace,
        "M_trace": M_trace,
        "recovery_trace": recovery_trace,
        "eligible_trace": eligible_trace,
        "total_reward": float(total_reward),
        "total_recovery": float(total_recovery),
        "recovery_events": int(recovery_events),
        "eligibility_steps": int(eligibility_steps),
        "first_eligible_step": first_eligible_step,
        "first_recovery_step": first_recovery_step,
        "M_at_rest_start": float(M_at_rest_start),
        "A_at_rest_start": float(A_at_rest_start),
        "A_at_rest_end": float(A_at_rest_end),
        "M_at_rest_end": float(M_at_rest_end),
        "local_harvest_total": float(local_harvest_total),
        "gain_over_local": float(gain_over_local),
        "passed": bool(passed),
        "failure_reason": failure_reason,
        "eligibility_threshold_A": float(C.ELIGIBILITY_A_THRESHOLD),
        "eligibility_threshold_M": float(C.ELIGIBILITY_M_THRESHOLD),
        "payout_rate": float(C.REWARD_RECOVERY),
    }


# ------------------------------------------------------------------ verification
def verify_positive_control(result: dict) -> dict:
    """
    Checks all conditions and returns a structured verification report.
    'passed' is True only if every individual check passes.
    """
    checks = []

    def _check(name, passed, value, expected, note=""):
        checks.append({
            "name": name,
            "passed": bool(passed),
            "value": value,
            "expected": expected,
            "note": str(note),
        })

    A_trace = result["A_trace"]
    M_trace = result["M_trace"]
    first_eligible = result["first_eligible_step"]
    harvest_steps = result["schedule"]["harvest_steps"]

    _check("M_at_rest_start > threshold",
           result["M_at_rest_start"] > C.ELIGIBILITY_M_THRESHOLD,
           result["M_at_rest_start"],
           f"> {C.ELIGIBILITY_M_THRESHOLD}",
           "Memory must exceed 0.1 before REST begins")

    _check("A_at_rest_start > 0",
           result["A_at_rest_start"] > 0.0,
           result["A_at_rest_start"],
           "> 0",
           "Activation must have been built by HARVEST phase")

    _check("A_at_rest_end < threshold",
           result["A_at_rest_end"] < C.ELIGIBILITY_A_THRESHOLD,
           result["A_at_rest_end"],
           f"< {C.ELIGIBILITY_A_THRESHOLD}",
           "REST must drive activation below the eligibility threshold")

    _check("first_eligible_step is not None",
           first_eligible is not None,
           first_eligible,
           "not None",
           "Eligibility gate must fire at least once")

    if first_eligible is not None:
        A_at_eligible = float(A_trace[first_eligible])
        M_at_eligible = float(M_trace[first_eligible])
        _check("A at first_eligible < threshold",
               A_at_eligible < C.ELIGIBILITY_A_THRESHOLD,
               A_at_eligible,
               f"< {C.ELIGIBILITY_A_THRESHOLD}",
               "Direct eligibility condition A")
        _check("M at first_eligible > threshold",
               M_at_eligible > C.ELIGIBILITY_M_THRESHOLD,
               M_at_eligible,
               f"> {C.ELIGIBILITY_M_THRESHOLD}",
               "Direct eligibility condition M")
    else:
        _check("A at first_eligible < threshold", False, None,
               f"< {C.ELIGIBILITY_A_THRESHOLD}", "No eligible step to check")
        _check("M at first_eligible > threshold", False, None,
               f"> {C.ELIGIBILITY_M_THRESHOLD}", "No eligible step to check")

    _check("recovery_events > 0",
           result["recovery_events"] > 0,
           result["recovery_events"],
           "> 0",
           "At least one recovery payout must be received")

    _check("total_recovery > GAIN_EPS",
           result["total_recovery"] > GAIN_EPS,
           result["total_recovery"],
           f"> {GAIN_EPS}",
           "Total recovery must exceed the significance threshold")

    expected_payout = C.REWARD_RECOVERY * result["M_at_rest_end"]
    if result["recovery_events"] > 0:
        actual_per_step = result["total_recovery"] / max(1, result["eligibility_steps"])
        _check("payout rate consistent with 0.3*M",
               abs(actual_per_step - expected_payout) < 0.05,
               actual_per_step,
               f"≈ {expected_payout:.4f}",
               "Payout per eligible step should equal REWARD_RECOVERY * M")
    else:
        _check("payout rate consistent with 0.3*M", False, 0.0,
               f"≈ {expected_payout:.4f}", "No recovery events")

    all_passed = all(c["passed"] for c in checks)
    return {
        "passed": bool(all_passed),
        "n_checks": int(len(checks)),
        "n_passed": int(sum(1 for c in checks if c["passed"])),
        "checks": checks,
    }


# ------------------------------------------------------------------ save / load
def save_result(result: dict, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(result, f, cls=_Encoder, indent=2)


def load_result(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


# ------------------------------------------------------------------ main entry
def run_stage_a(results_dir: str) -> dict:
    """Run Stage A for all configured seeds. Returns aggregate result."""
    os.makedirs(results_dir, exist_ok=True)
    seed_results = []
    all_passed = True

    for seed in C.STAGE_A_SEEDS:
        print(f"[Stage A] running positive control seed {seed} ...", flush=True)
        result = run_positive_control(seed=seed)
        verification = verify_positive_control(result)
        result["verification"] = verification

        path = os.path.join(results_dir, f"stage_a_seed{seed}.json")
        save_result(result, path)

        status = "PASSED" if result["passed"] else "FAILED"
        print(
            f"[Stage A] seed {seed}: {status} | "
            f"M_rest_start={result['M_at_rest_start']:.4f} "
            f"A_rest_end={result['A_at_rest_end']:.5f} "
            f"recovery_events={result['recovery_events']} "
            f"total_recovery={result['total_recovery']:.3f} "
            f"gain_over_local={result['gain_over_local']:.3f}",
            flush=True)

        if not result["passed"]:
            all_passed = False
            print(f"[Stage A] FAILURE: {result['failure_reason']}", flush=True)

        seed_results.append(result)

    aggregate = {
        "stage": "A",
        "all_passed": bool(all_passed),
        "seeds": list(C.STAGE_A_SEEDS),
        "seed_results": seed_results,
        "mean_recovery_events": float(
            np.mean([r["recovery_events"] for r in seed_results])),
        "mean_total_recovery": float(
            np.mean([r["total_recovery"] for r in seed_results])),
        "stop_campaign": not all_passed,
        "stop_reason": (
            "Positive control failed — do not proceed to learning stages."
            if not all_passed else None
        ),
    }
    agg_path = os.path.join(results_dir, "stage_a_aggregate.json")
    save_result(aggregate, agg_path)
    return aggregate

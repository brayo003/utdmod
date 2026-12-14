"""
sce_economic_experiment.py
==========================
PHASE 3 — ECONOMIC FEASIBILITY EXPERIMENT (spec check.txt).

Question
--------
Does a sender-created substrate produce an economic advantage for the receiver that cannot be
reproduced by the receiver itself?

Design (spec PHASE 3)
---------------------
For each of the 8 FROZEN configurations (spec geometries C1..C8) we run a MATCHED pair:

  ARM A — SENDER PRESENT  : sender performs a fixed, documented action sequence that deposits
                            substrate at the target; receiver follows a fixed scripted policy.
  ARM B — SENDER SUPPRESSED: identical sender action sequence, but the sender's substrate
                            impulse is withheld (the receiver policy is unchanged).

Everything except the sender's substrate contribution is identical between arms
(sender movement/occupancy/collision, receiver action sequence, timing, IC) — VERIFIED in
Phase 2 R5/R6.  DOCUMENTED CONFOUND: the resource field is NOT bit-identical (regeneration reads
A/D; W2 coupling reads M), so ARM A/B are not resource-identical; see DETERMINISTIC_VALIDATION_REPORT
§5.

The primary estimand is
    delta_sender = receiver_return(sender present) - receiver_return(sender suppressed)
with the sender-attributable recovery component reported separately, together with the full
chain: substrate created -> survives departure -> accessible -> produces recovery -> net economic
benefit after opportunity costs.

Experimental unit = the configuration (8 frozen geometries).  Timesteps / correlated trajectories
are NOT treated as independent samples.  Inference is therefore LIMITED to these 8 geometries.

Practical statistical threshold (spec 3.3): H0: E[delta_sender] <= 2.0 (NOT a zero null).
Exact test: paired sign-flip permutation over the 8 paired effects, nudge d_i' = d_i - 2.0.

Receiver policies (both fixed, deterministic, identical across arms)
-------------------------------------------------------------------
  TRACE : axis-first navigate from receiver_start to the target, then REST (seek + rest on the
          sender's trace).  PRIMARY policy for delta_sender.
  LOCAL : HARVEST in place every step (the receiver's own best purely-local strategy).  Used to
          price the OPPORTUNITY COST of the TRACE strategy.

Output: results/phase3_economic_feasibility.json  (raw, machine-readable)
"""
from __future__ import annotations

import json
import math
import os
from typing import Optional

import numpy as np

import sce_common as S
import sce_env as E
from faithful_marl_env import (
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(HERE, "results")

# documented experiment parameters
T_DWELL = 150      # sender harvests at the target this many steps (its substrate contribution)
T_LEAVE = 7        # sender then vacates the target (one full manhattan step) before resting
STEPS = S.STEPS    # 800
# The receiver rests at its start for D_RECV_DELAY steps before setting off.  This is part of the
# FIXED, documented receiver policy (identical in both arms).  Rationale: the frozen collision rule
# freezes BOTH agents when they propose the same cell, so a receiver arriving head-on at the exact
# same step as the sender deadlocks the sender against the target (no deposition -> a spurious zero
# delta).  The delay guarantees the sender reaches and establishes its trace first; the receiver then
# approaches, waits adjacent (resting on the diffused trace) and occupies the cell after departure.
D_RECV_DELAY = 20

SENDER_START = S.CENTER       # (16,16)
DELTA_MIN = S.DELTA_SENDER_MIN  # 2.0


# ------------------------------------------------------------------------------------------------ movers
def _clamp(x, y):
    return (max(0, min(S.GRID[0] - 1, x)), max(0, min(S.GRID[1] - 1, y)))


def _axis_first_step(x, y, tx, ty):
    if x < tx:
        return MOVE_E
    if x > tx:
        return MOVE_W
    if y < ty:
        return MOVE_S
    if y > ty:
        return MOVE_N
    return REST


class DwellVacateSender:
    """Documented fixed sender sequence: navigate axis-first to the target, HARVEST T_DWELL steps,
    then vacate the target along the axis pointing away from the receiver (T_LEAVE steps), then
    REST.  The approach reuses the production axis-first rule; no randomness."""

    def __init__(self, target, receiver_start, t_dwell=T_DWELL, t_leave=T_LEAVE):
        self.target = (int(target[0]), int(target[1]))
        self.t_dwell = int(t_dwell)
        self.t_leave = int(t_leave)
        dx = self.target[0] - int(receiver_start[0])
        dy = self.target[1] - int(receiver_start[1])
        if abs(dx) >= abs(dy):
            self.exit = MOVE_E if dx > 0 else MOVE_W
        else:
            self.exit = MOVE_S if dy > 0 else MOVE_N
        self._phase = "approach"
        self._dwell = 0
        self._leave = 0
        self.harvests = 0

    def act(self, pos) -> int:
        x, y = int(pos[0]), int(pos[1])
        if self._phase == "approach":
            if (x, y) == self.target:
                self._phase = "dwell"
                self._dwell = 1
                self.harvests += 1
                return HARVEST
            return _axis_first_step(x, y, self.target[0], self.target[1])
        if self._phase == "dwell":
            if self._dwell >= self.t_dwell:
                self._phase = "leave"
                return self._advance_leave()
            self._dwell += 1
            self.harvests += 1
            return HARVEST
        if self._phase == "leave":
            return self._advance_leave()
        return REST

    def _advance_leave(self) -> int:
        self._leave += 1
        if self._leave >= self.t_leave:
            self._phase = "rest"
        return self.exit


class SeekTargetReceiver:
    """TRACE policy: REST at the start until ``delay`` steps elapse, then axis-first navigate to
    the target and REST forever.  A proposed move into the sender's current cell is replaced by REST
    (so the sequence depends only on positions, which are identical across arms)."""

    name = "TRACE"

    def __init__(self, target, delay=D_RECV_DELAY):
        self.target = (int(target[0]), int(target[1]))
        self.delay = int(delay)
        self.reached = None

    def act(self, env) -> int:
        if int(env.t) < self.delay:
            return REST
        x, y = int(env.pos[1][0]), int(env.pos[1][1])
        if (x, y) == self.target:
            if self.reached is None:
                self.reached = int(env.t) + 1
            return REST
        a = _axis_first_step(x, y, self.target[0], self.target[1])
        if a in MOVE_DELTA:
            dx, dy = MOVE_DELTA[a]
            if _clamp(x + dx, y + dy) == (int(env.pos[0][0]), int(env.pos[0][1])):
                return REST                      # blocked by the sender -> wait adjacent
        return a


class LocalHarvestReceiver:
    """LOCAL policy: HARVEST in place every step.  The receiver's own best purely-local strategy;
    used only to price the opportunity cost of TRACE (returns, not a delta_sender arm)."""

    name = "LOCAL"
    reached = None

    def act(self, env) -> int:
        return HARVEST


# ------------------------------------------------------------------------------------------------ episode
def _mfield(env):
    return np.array([[env.grid.states[(x, y)].memory for x in range(env.w)]
                     for y in range(env.h)], dtype=np.float64)


def run_episode(condition: str, arm: str, cfg: dict, policy: str, *,
                seed: int = 0, suppress=None, steps: int = STEPS) -> dict:
    """One matched episode.  arm ∈ {"A","B"}; policy ∈ {"TRACE","LOCAL"}."""
    target = cfg["target"]
    receiver_start = cfg["receiver_start"]
    if suppress is None:
        suppress = None if arm == "A" else (0,)

    env = E.make_sce_env(condition, seed=seed, suppress_agents=suppress)
    env.reset()
    env.pos = [tuple(SENDER_START), tuple(receiver_start)]
    env.t = 0
    env.last_records = []

    sender = DwellVacateSender(target, receiver_start)
    receiver = (SeekTargetReceiver(target) if policy == "TRACE" else LocalHarvestReceiver())

    acc = {"total": 0.0, "harvest": 0.0, "recovery": 0.0, "survival": 0.0, "degradation": 0.0,
           "self_attr": 0.0, "recovery_full": 0.0, "yield": 0.0}
    rec_actions = {HARVEST: 0, REST: 0, "move": 0}
    sender_actions = {HARVEST: 0, REST: 0, "move": 0}
    eligible_steps = 0
    receiver_pos_traj = []

    for t in range(steps):
        a0 = sender.act(env.pos[0])
        a1 = receiver.act(env)
        env.step([a0, a1])
        r = env.last_records[1]
        acc["total"] += r["total"]; acc["harvest"] += r["harvest"]
        acc["recovery"] += r["recovery"]; acc["survival"] += r["survival"]
        acc["degradation"] += r["degradation"]
        acc["self_attr"] += r["self_attributable_recovery"]
        acc["recovery_full"] += r["recovery_full"]; acc["yield"] += r["yield"]
        eligible_steps += int(r["recovery_eligible"])
        rec_actions[a1 if a1 in (HARVEST, REST) else "move"] += 1
        sender_actions[a0 if a0 in (HARVEST, REST) else "move"] += 1
        receiver_pos_traj.append([int(env.pos[1][0]), int(env.pos[1][1])])

    mf = _mfield(env)
    tx, ty = int(target[0]), int(target[1])
    return {
        "condition": condition, "arm": arm, "policy": policy,
        "config_id": cfg["id"], "target": [tx, ty],
        "receiver_start": [int(receiver_start[0]), int(receiver_start[1])],
        "t_dwell": T_DWELL, "steps": int(steps),
        # ---- required measurements (spec 3.1) ----
        "receiver_total_reward": acc["total"],
        "receiver_harvest_reward": acc["harvest"],
        "receiver_recovery_reward": acc["recovery"],
        "receiver_survival_reward": acc["survival"],
        "receiver_degradation_reward": acc["degradation"],
        "receiver_self_attributable_recovery": acc["self_attr"],
        "receiver_recovery_full": acc["recovery_full"],
        "recovery_eligible_steps": int(eligible_steps),
        "resource_harvested": acc["yield"],
        "receiver_action_counts": {"harvest": rec_actions[HARVEST], "rest": rec_actions[REST],
                                   "move": rec_actions["move"]},
        "sender_action_counts": {"harvest": sender_actions[HARVEST], "rest": sender_actions[REST],
                                 "move": sender_actions["move"]},
        "sender_harvests": int(sender.harvests),
        # ---- substrate / environmental contribution (spec 3.2 chain) ----
        "M_field_sum": float(mf.sum()), "M_field_max": float(mf.max()),
        "M_at_target_final": float(mf[ty, tx]),
        "receiver_final_pos": [int(env.pos[1][0]), int(env.pos[1][1])],
        "receiver_reached_target_step": receiver.reached,
        "final_state_hash": S.C.sha256_bytes(
            json.dumps([[round(mf[a, b], 15) for a in range(mf.shape[0])]
                        for b in range(mf.shape[1])]).encode())[:16],
        "receiver_pos_traj": receiver_pos_traj,
    }


# ------------------------------------------------------------------------------------------------ stats
def _sign_flip_pvalue(deltas, mu0, n=None):
    """Exact paired sign-flip permutation test of H0: E[d] <= mu0 vs H1: E[d] > mu0.

    Statistic = mean(d).  Shift d'_i = d_i - mu0.  Under H0 the signs of d' are exchangeable, so
    p = #{s in {-1,+1}^n : mean(s_i d'_i) >= mean(d'_i)} / 2^n  (n small -> exact enumeration)."""
    d = np.asarray([float(x) - float(mu0) for x in deltas], dtype=np.float64)
    n = len(d)
    obs = float(d.mean())
    count = 0
    total = 1 << n
    for m in range(total):
        s = 0.0
        for i in range(n):
            s += d[i] if (m >> i) & 1 else -d[i]
        if (s / n) >= obs - 1e-12:
            count += 1
    return count / total, obs, total


def _t_ci(xs, conf=0.95):
    """Two-sided t confidence interval for the mean (small-n; reported as descriptive)."""
    a = np.asarray(xs, dtype=np.float64)
    n = len(a)
    if n < 2:
        return (float("nan"), float("nan"))
    mean = float(a.mean())
    sd = float(a.std(ddof=1))
    # t_{0.975, n-1} for n-1 in 1..15 (fixed table; no scipy dependency)
    ttab = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
            8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145,
            15: 2.131}
    tval = ttab.get(n - 1, 1.96)
    half = tval * sd / math.sqrt(n)
    return (mean - half, mean + half)


# ------------------------------------------------------------------------------------------------ main
def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    integrity = S.verify_sources(strict=False)

    rows = []
    paired = []
    for cfg in S.CONFIGURATIONS:
        A = run_episode("BASELINE", "A", cfg, "TRACE")
        B = run_episode("BASELINE", "B", cfg, "TRACE")
        Ase = run_episode("SE", "A", cfg, "TRACE")          # self-attributable diagnostic
        Lref = run_episode("BASELINE", "A", cfg, "LOCAL")   # opportunity-cost reference

        # Phase-2 R6-style preservation check within the Phase-3 script:
        pos_ok = (A["receiver_pos_traj"] == B["receiver_pos_traj"])
        act_ok = (A["receiver_action_counts"] == B["receiver_action_counts"])
        timing_ok = (A["steps"] == B["steps"])
        preserved = bool(pos_ok and act_ok and timing_ok)

        d_total = A["receiver_total_reward"] - B["receiver_total_reward"]
        d_recovery = A["receiver_recovery_reward"] - B["receiver_recovery_reward"]
        d_harvest = A["receiver_harvest_reward"] - B["receiver_harvest_reward"]
        # opportunity cost of TRACE vs the receiver's own LOCAL harvesting (sender present)
        opp_cost = Lref["receiver_total_reward"] - A["receiver_total_reward"]

        paired.append(d_total)
        rows.append({
            "config_id": cfg["id"], "target": cfg["target"],
            "receiver_start": cfg["receiver_start"],
            "preserved_movement_actions_timing": preserved,
            "delta_sender_total": d_total,
            "delta_sender_recovery": d_recovery,
            "delta_sender_harvest": d_harvest,
            "A": A, "B": B, "A_self_excluded": Ase, "local_reference": Lref,
            "opportunity_cost_trace_vs_local": opp_cost,
            "net_economic_benefit_vs_local": A["receiver_total_reward"] - Lref["receiver_total_reward"],
        })
        print(f"{cfg['id']}: delta_total={d_total:+.6f}  delta_recovery={d_recovery:+.6f}  "
              f"delta_harvest={d_harvest:+.6f}  opp_cost={opp_cost:+.6f}  preserved={preserved}")

    deltas = np.asarray(paired, dtype=np.float64)
    n = len(deltas)
    p, obs_shifted, n_perm = _sign_flip_pvalue(deltas, DELTA_MIN)
    ci_lo, ci_hi = _t_ci(deltas)

    mean_d = float(deltas.mean())
    median_d = float(np.median(deltas))
    sd_d = float(deltas.std(ddof=1)) if n > 1 else 0.0
    n_pos = int((deltas > 0).sum())
    n_above_min = int((deltas > DELTA_MIN).sum())

    # ---- opportunity-cost / net economic benefit (spec 3.2 point 5) ----
    net = np.asarray([r["net_economic_benefit_vs_local"] for r in rows], dtype=np.float64)
    opp = np.asarray([r["opportunity_cost_trace_vs_local"] for r in rows], dtype=np.float64)
    mean_net = float(net.mean())
    net_verdict = ("NEGATIVE — the receiver reproduces MORE value harvesting on its own than by "
                   "exploiting the sender's trace" if mean_net < 0 else
                   "POSITIVE — the sender's trace beats the receiver's own local harvesting")

    # verdict (spec 3.3): the primary estimand needs the practical margin, not just positivity
    if p < 0.05 and mean_d > DELTA_MIN:
        verdict = "SUPPORTED_WITHIN_TESTED_SCOPE"
    elif mean_d > 0.0 and p < 0.05:
        verdict = "POSITIVE_BUT_BELOW_PRACTICAL_THRESHOLD"
    elif mean_d > 0.0:
        verdict = "INCONCLUSIVE"
    else:
        verdict = "NOT_SUPPORTED_UNDER_TESTED_CONDITIONS"

    summary = {
        "artifact": "PHASE3_ECONOMIC_FEASIBILITY",
        "spec": "check.txt PHASE 3",
        "source_integrity": integrity,
        "n_units": n,
        "unit_of_analysis": "configuration (frozen geometry); inference LIMITED to these geometries",
        "delta_sender_min": DELTA_MIN,
        "hypothesis": "H0: E[delta_sender] <= 2.0  (not a zero null)",
        "exact_test": "paired sign-flip permutation, exact enumeration of 2^n sign patterns",
        "test_statistic": "mean(delta_sender - 2.0)",
        "n_permutations": n_perm,
        "observed_shifted_mean": obs_shifted,
        "p_value": p,
        "mean_delta_sender": mean_d,
        "median_delta_sender": median_d,
        "sd_delta_sender": sd_d,
        "ci95_delta_sender": [ci_lo, ci_hi],
        "effect_vs_threshold": mean_d - DELTA_MIN,
        "n_positive_deltas": n_pos,
        "n_deltas_above_threshold": n_above_min,
        "individual_paired_effects": [float(x) for x in deltas],
        # net economic benefit after opportunity costs (spec 3.2 point 5)
        "mean_opportunity_cost_trace_vs_local": float(opp.mean()),
        "mean_net_economic_benefit_vs_local": mean_net,
        "net_economic_verdict": net_verdict,
        "per_configuration": rows,
        "verdict": verdict,
    }
    S.write_json_atomic(os.path.join(RESULTS_DIR, "phase3_economic_feasibility.json"), summary)

    print("\n================ PHASE 3 SUMMARY ================")
    print(f"units (configurations) = {n}")
    print(f"individual paired deltas = {[round(float(x), 4) for x in deltas]}")
    print(f"mean={mean_d:+.6f}  median={median_d:+.6f}  sd={sd_d:.6f}")
    print(f"95% CI (t) = [{ci_lo:+.6f}, {ci_hi:+.6f}]")
    print(f"exact sign-flip p (H0: mean<=2.0) = {p:.6f}  ({n_perm} permutations)")
    print(f"effect vs threshold (mean-2.0) = {mean_d - DELTA_MIN:+.6f}")
    print(f"mean opportunity cost (trace vs local) = {float(opp.mean()):+.6f}")
    print(f"mean NET economic benefit vs local     = {mean_net:+.6f}  ({net_verdict.split(' ')[0]})")
    print(f"VERDICT = {verdict}")
    print("-> results/phase3_economic_feasibility.json")
    return summary


if __name__ == "__main__":
    main()

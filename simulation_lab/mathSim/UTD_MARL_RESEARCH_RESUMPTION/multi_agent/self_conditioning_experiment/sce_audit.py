"""
sce_audit.py
============
SENDER BENEFIT AND ECONOMIC VIABILITY AUDIT  (follow-up to PHASE 3-7).

This module performs READ-ONLY analysis and NEW instrumented episodes.  It changes NO
production file, NO coefficient, and NO observation interface.  It answers the two issues the
reviewer raised plus the five items of the "Sender Benefit and Economic Viability Audit".

ISSUE A — statistical scope
  Recompute the Phase-3 inference from the raw per-configuration paired effects, audit the
  sign-flip permutation's exchangeability assumption, the CI sampling model, and a conservative
  analysis limited to the eight tested geometries.

ISSUE B — causal decomposition of delta_sender
  r_recovery = reward_recovery * M * [A < 0.01] * [M > 0.1] is a function of (M_here, A_here)
  ONLY.  Decompose the observed delta_sender into (i) an M-magnitude channel, (ii) an
  A/eligibility channel, and show the structural fact that the resource field is not fed back
  into (M, A), so resource/W2 differences cannot carry the recovery effect directly.  A
  coupling-off ablation bounds the W2 path empirically.

PART 3 — opportunity cost / self-conditioning interaction / intervention feasibility
  Instrument TRACE vs LOCAL action-by-action; sweep the receiver's own deposition (self-trace)
  and the receiver's position to separate self-conditioning from spatial access.

Output: results/audit_economic_viability.json  (raw, machine-readable)
Report: ECONOMIC_VIABILITY_AUDIT.md
"""
from __future__ import annotations

import json
import math
import os
import time

import numpy as np

import sce_common as S
import sce_env as E
from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(HERE, "results")
PHASE3 = os.path.join(RESULTS_DIR, "phase3_economic_feasibility.json")

STEPS = S.STEPS
T_DWELL = 150
T_LEAVE = 7
D_RECV_DELAY = 20
SENDER_START = S.CENTER
DELTA_MIN = S.DELTA_SENDER_MIN
RECOVERY_GAIN = 0.3   # reward_recovery
GATE_A = 0.01
GATE_M = 0.1


# ==================================================================================================
# receivers
# ==================================================================================================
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
    """Phase-3 documented sender: approach target axis-first, HARVEST t_dwell, vacate t_leave, REST."""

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
                self._phase = "dwell"; self._dwell = 1; self.harvests += 1
                return HARVEST
            return _axis_first_step(x, y, self.target[0], self.target[1])
        if self._phase == "dwell":
            if self._dwell >= self.t_dwell:
                self._phase = "leave"; return self._advance_leave()
            self._dwell += 1; self.harvests += 1
            return HARVEST
        if self._phase == "leave":
            return self._advance_leave()
        return REST

    def _advance_leave(self) -> int:
        self._leave += 1
        if self._leave >= self.t_leave:
            self._phase = "rest"
        return self.exit


class SeekHarvestThenRest:
    """Receiver: seek the target axis-first (with Phase-3 collision-avoidance), then HARVEST in
    place for ``harvest_after`` steps, then REST.  ``harvest_after=0`` == the Phase-3 TRACE policy."""

    name = "SEEK"

    def __init__(self, target, delay=D_RECV_DELAY, harvest_after=0):
        self.target = (int(target[0]), int(target[1]))
        self.delay = int(delay)
        self.harvest_after = int(harvest_after)
        self.reached = None
        self._at_target_steps = 0

    def act(self, env) -> int:
        if int(env.t) < self.delay:
            return REST
        x, y = int(env.pos[1][0]), int(env.pos[1][1])
        if (x, y) == self.target:
            if self.reached is None:
                self.reached = int(env.t) + 1
            self._at_target_steps += 1
            if self._at_target_steps <= self.harvest_after:
                return HARVEST
            return REST
        a = _axis_first_step(x, y, self.target[0], self.target[1])
        if a in MOVE_DELTA:
            dx, dy = MOVE_DELTA[a]
            if _clamp(x + dx, y + dy) == (int(env.pos[0][0]), int(env.pos[0][1])):
                return REST
        return a


class LocalHarvest:
    name = "LOCAL"

    def act(self, env) -> int:
        return HARVEST


class RestInPlace:
    name = "REST"

    def act(self, env) -> int:
        return REST


# ==================================================================================================
# instrumented episode
# ==================================================================================================
def run_instrumented(condition, arm, cfg, receiver, *, coupling=True, steps=STEPS, tag=""):
    """Matched episode with per-step logging of the RECEIVER cell's (M, A, resource) + rewards.

    arm "A" => sender deposits; arm "B" => sender's impulse suppressed (suppress_agents=(0,)).
    Sender movement, occupancy, collision and timing are identical in both arms.
    """
    target = cfg["target"]
    receiver_start = cfg["receiver_start"]
    suppress = () if arm == "A" else (0,)

    env = E.make_sce_env(condition, seed=0, suppress_agents=suppress, coupling=coupling)
    env.reset()
    env.pos = [tuple(SENDER_START), tuple(receiver_start)]
    env.t = 0
    env.last_records = []

    sender = DwellVacateSender(target, receiver_start)

    tlog = {"t": [], "action": [], "x": [], "y": [], "M": [], "A": [], "D": [],
            "res": [], "yield": [], "recovery": [], "recovery_full": [], "harvest": [],
            "eligible": []}
    acc = {"total": 0.0, "harvest": 0.0, "recovery": 0.0, "survival": 0.0, "degradation": 0.0}
    for t in range(steps):
        a0 = sender.act(env.pos[0])
        a1 = receiver.act(env)
        env.step([a0, a1])
        r = env.last_records[1]
        acc["total"] += r["total"]; acc["harvest"] += r["harvest"]
        acc["recovery"] += r["recovery"]; acc["survival"] += r["survival"]
        acc["degradation"] += r["degradation"]
        tlog["t"].append(t); tlog["action"].append(int(a1))
        tlog["x"].append(r["x"]); tlog["y"].append(r["y"])
        tlog["M"].append(r["M_here"]); tlog["A"].append(r["A_here"])
        st = env.grid.states[(r["x"], r["y"])]
        tlog["D"].append(float(st.fieldDepth))
        tlog["res"].append(r["res_here"]); tlog["yield"].append(r["yield"])
        tlog["recovery"].append(r["recovery"]); tlog["recovery_full"].append(r["recovery_full"])
        tlog["harvest"].append(r["harvest"]); tlog["eligible"].append(int(r["recovery_eligible"]))

    return {
        "tag": tag, "condition": condition, "arm": arm, "config_id": cfg.get("id"),
        "coupling": bool(coupling),
        "receiver_total_reward": acc["total"],
        "receiver_harvest_reward": acc["harvest"],
        "receiver_recovery_reward": acc["recovery"],
        "receiver_survival_reward": acc["survival"],
        "receiver_degradation_reward": acc["degradation"],
        "recovery_eligible_steps": int(sum(tlog["eligible"])),
        "receiver_reached_target_step": getattr(receiver, "reached", None),
    }, tlog


def _np(tlog, k):
    return np.asarray(tlog[k], dtype=np.float64)


# ==================================================================================================
# ISSUE A — statistical audit
# ==================================================================================================
def _sign_flip_pvalue(deltas, mu0):
    d = np.asarray([float(x) - float(mu0) for x in deltas], dtype=np.float64)
    n = len(d)
    obs = float(d.mean())
    count = 0
    total = 1 << n
    for m in range(total):
        s = sum(d[i] if (m >> i) & 1 else -d[i] for i in range(n))
        if (s / n) >= obs - 1e-12:
            count += 1
    return count / total, obs, total


def audit_statistics():
    with open(PHASE3, "r") as f:
        p3 = json.load(f)
    d = np.asarray(p3["individual_paired_effects"], dtype=np.float64)
    n = len(d)

    p, obs, nperm = _sign_flip_pvalue(d, DELTA_MIN)
    # exact one-sided sign (binomial) test: all n effects above the threshold
    sign_p = 0.5 ** n
    mean_d = float(d.mean()); med = float(np.median(d))
    sd = float(d.std(ddof=1)); mn = float(d.min()); mx = float(d.max())
    loo = [float(np.mean(np.delete(d, i))) for i in range(n)]

    # descriptive interval models
    ttab = {7: 2.365}
    half = ttab[n - 1] * sd / math.sqrt(n)
    ci_t = [mean_d - half, mean_d + half]
    rng = float(mx - mn)

    # bootstrap percentile CI (descriptive; resample the 8 frozen geometries)
    rng_ = np.random.default_rng(12345)
    boot = np.array([rng_.choice(d, size=n, replace=True).mean() for _ in range(20000)])
    ci_boot = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]

    return {
        "n_geometries": n,
        "randomized_units": 0,
        "randomization_note": "NOTHING was randomized. The 8 geometries are FIXED and the "
                              "episodes are DETERMINISTIC; there is no draw from a population of "
                              "geometries. The sign-flip test is therefore a resampling "
                              "convenience, valid only under an ASSUMED sign-symmetry of the "
                              "paired deviations d_i - 2.0 about the null, not under design "
                              "randomization.",
        "exchangeability_assumption": "H0 (sharp null for the test as run) asserts the observed "
                                      "signed deviations d_i - 2.0 are exchangeable in sign. "
                                      "Because the 8 effects are all positive and tightly "
                                      "clustered, the p-value equals the resolution floor "
                                      "2^-8 = 1/256; it certifies 'all eight are on the same "
                                      "side of 2.0' and nothing more.",
        "test_statistic": "mean(delta_sender - 2.0)",
        "observed_shifted_mean": obs,
        "sign_flip_p": p,
        "n_permutations": nperm,
        "sign_test_p_all_same_side": sign_p,
        "p_equals_resolution_floor": bool(abs(p - sign_p) < 1e-12),
        "mean_delta_sender": mean_d,
        "median_delta_sender": med,
        "sd_delta_sender": sd,
        "min_delta_sender": mn,
        "max_delta_sender": mx,
        "range_delta_sender": rng,
        "ci95_t_model": ci_t,
        "ci95_bootstrap_percentile": ci_boot,
        "ci_min_max_descriptive": [mn, mx],
        "effect_vs_threshold_mean": mean_d - DELTA_MIN,
        "effect_vs_threshold_min": mn - DELTA_MIN,
        "leave_one_out_means": loo,
        "loo_min_mean": float(min(loo)),
        "all_effects_above_threshold": bool((d > DELTA_MIN).all()),
        "conservative_analysis": {
            "scope": "INFERENCE IS LIMITED TO THE EIGHT TESTED GEOMETRIES; no population claim is "
                     "defensible from a deterministic, non-randomized 8-geometry design.",
            "worst_case_min_effect": mn,
            "worst_case_min_effect_vs_threshold": mn - DELTA_MIN,
            "verdict_note": "Even the single smallest of the eight geometry effects exceeds the "
                            "practical threshold 2.0 by a wide margin, and the leave-one-out "
                            "means stay > 33.0. So the QUALITATIVE conclusion ('the sender's "
                            "impulse raises receiver recovery above 2.0 in every tested geometry') "
                            "is robust within scope; the QUANTITATIVE p-value is at its floor and "
                            "should not be read as a population-level significance claim.",
        },
    }


# ==================================================================================================
# ISSUE B — mechanism decomposition
# ==================================================================================================
def _f_recovery(M, A):
    """Recovery functional actually implemented: 0.3 * M if (A<0.01 and M>0.1) else 0."""
    elig = (A < GATE_A) & (M > GATE_M)
    return RECOVERY_GAIN * M * elig


def decompose_recovery(A_sum, A_log, B_sum, B_log):
    Ma, Aa = _np(A_log, "M"), _np(A_log, "A")
    Mb, Ab = _np(B_log, "M"), _np(B_log, "A")
    fa = _f_recovery(Ma, Aa)
    fb = _f_recovery(Mb, Ab)

    delta = float(fa.sum() - fb.sum())

    # telescoping two orderings (bracket the Shapley decomposition)
    m_first = float((_f_recovery(Ma, Aa) - _f_recovery(Mb, Aa)).sum())     # vary M at A-gate of A-arm
    gate_after_m = float((_f_recovery(Mb, Aa) - _f_recovery(Mb, Ab)).sum())
    m_second = float((_f_recovery(Ma, Ab) - _f_recovery(Mb, Ab)).sum())    # vary M at A-gate of B-arm
    gate_second = float((_f_recovery(Ma, Aa) - _f_recovery(Ma, Ab)).sum())

    m_chan = 0.5 * (m_first + m_second)
    gate_chan = 0.5 * (gate_after_m + gate_second)

    elig_a = (Aa < GATE_A) & (Ma > GATE_M)
    elig_b = (Ab < GATE_A) & (Mb > GATE_M)
    return {
        "delta_recovery": delta,
        "M_magnitude_channel_shapley": m_chan,
        "A_gate_channel_shapley": gate_chan,
        "M_channel_order1": m_first, "gate_channel_order1": gate_after_m,
        "M_channel_order2": m_second, "gate_channel_order2": gate_second,
        "steps_eligible_differs": int((elig_a != elig_b).sum()),
        "steps_M_gt_0p1_A_arm": int((Ma > GATE_M).sum()),
        "steps_M_gt_0p1_B_arm": int((Mb > GATE_M).sum()),
        "steps_A_lt_0p01_A_arm": int((Aa < GATE_A).sum()),
        "steps_A_lt_0p01_B_arm": int((Ab < GATE_A).sum()),
        "mean_M_A_arm": float(Ma.mean()), "mean_M_B_arm": float(Mb.mean()),
        "max_M_A_arm": float(Ma.max()), "max_M_B_arm": float(Mb.max()),
        "mean_A_A_arm": float(Aa.mean()), "mean_A_B_arm": float(Ab.mean()),
        "delta_harvest_reward": A_sum["receiver_harvest_reward"] - B_sum["receiver_harvest_reward"],
        "delta_total_reward": A_sum["receiver_total_reward"] - B_sum["receiver_total_reward"],
        "max_abs_M_diff_perstep": float(np.abs(Ma - Mb).max()),
        "resource_feedback_note": "r_recovery depends on (M_here, A_here) ONLY. The step() code "
                                  "never feeds the resource field back into the substrate grid, so "
                                  "resource/W2 differences CANNOT carry the recovery effect; they "
                                  "only affect a harvesting receiver's harvest reward. Here the "
                                  "receiver never harvests, so delta_harvest_reward is 0 and the "
                                  "resource confound is inert for this estimand.",
    }


# ==================================================================================================
# PART 3 — opportunity cost
# ==================================================================================================
def opportunity_cost(trace_sum, trace_log, local_sum, local_log):
    ta = np.asarray(trace_log["action"]); la = np.asarray(local_log["action"])
    Ma = _np(trace_log, "M"); Aa = _np(trace_log, "A")
    elig = (Aa < GATE_A) & (Ma > GATE_M)
    M_elig = Ma[elig]
    rec_rate = float(trace_sum["receiver_recovery_reward"] / max(1, int(elig.sum())))
    return {
        "trace": {
            "total": trace_sum["receiver_total_reward"],
            "harvest_reward": trace_sum["receiver_harvest_reward"],
            "recovery_reward": trace_sum["receiver_recovery_reward"],
            "harvest_steps": int((ta == HARVEST).sum()),
            "rest_steps": int((ta == REST).sum()),
            "move_steps": int((ta != HARVEST) & (ta != REST)).sum() if False else int(((ta != HARVEST) & (ta != REST)).sum()),
            "reached_target_step": trace_sum["receiver_reached_target_step"],
            "eligible_steps": int(elig.sum()),
            "mean_M_during_eligible": float(M_elig.mean()) if M_elig.size else 0.0,
            "recovery_income_per_eligible_step": rec_rate,
            "recovery_income_per_total_step": float(trace_sum["receiver_recovery_reward"] / STEPS),
        },
        "local": {
            "total": local_sum["receiver_total_reward"],
            "harvest_reward": local_sum["receiver_harvest_reward"],
            "recovery_reward": local_sum["receiver_recovery_reward"],
            "harvest_steps": int((la == HARVEST).sum()),
            "eligible_steps": int(sum(local_log["eligible"])),
            "harvest_income_per_step": float(local_sum["receiver_harvest_reward"] / max(1, int((la == HARVEST).sum()))),
        },
        "gap_total": local_sum["receiver_total_reward"] - trace_sum["receiver_total_reward"],
        "gap_from_harvest": local_sum["receiver_harvest_reward"] - trace_sum["receiver_harvest_reward"],
        "gap_from_recovery": local_sum["receiver_recovery_reward"] - trace_sum["receiver_recovery_reward"],
        "harvest_income_rate": 0.1,
        "note": "LOCAL recovers 0 because HARVEST keeps the local gate A<0.01 closed while it works "
                "(harvest reward and recovery reward are mutually exclusive at the same cell in the "
                "same step). TRACE forgoes the 0.1/step harvest income during a "
                "(delay + navigation) overhead and then earns recovery at 0.3*M/eligible-step, which "
                "is below the harvest rate, so TRACE is dominated.",
    }


# ==================================================================================================
# PART 3 — self-conditioning vs spatial access
# ==================================================================================================
def self_conditioning_and_position(cfg):
    cid = cfg["id"]
    target = cfg["target"]; rstart = cfg["receiver_start"]

    out = {"config_id": cid, "target": list(target), "receiver_start": list(rstart)}

    # (1) receiver AT the sender cell, self-trace sweep k in {0, 200}
    sweep = {}
    for k in (0, 200):
        a_sum, a_log = run_instrumented("BASELINE", "A", cfg, SeekHarvestThenRest(target, harvest_after=k),
                                        tag=f"seek_k{k}")
        b_sum, b_log = run_instrumented("BASELINE", "B", cfg, SeekHarvestThenRest(target, harvest_after=k),
                                        tag=f"seek_k{k}")
        sweep[str(k)] = {
            "receiver_self_harvest_steps": k,
            "recovery_A": a_sum["receiver_recovery_reward"],
            "recovery_B": b_sum["receiver_recovery_reward"],
            "delta_sender_recovery": a_sum["receiver_recovery_reward"] - b_sum["receiver_recovery_reward"],
            "total_A": a_sum["receiver_total_reward"],
            "total_B": b_sum["receiver_total_reward"],
            "delta_sender_total": a_sum["receiver_total_reward"] - b_sum["receiver_total_reward"],
        }
    out["receiver_at_sender_cell_selftrace_sweep"] = sweep

    # (2) receiver AWAY from the sender cell (rests in place; Phase-4-like geometry)
    away = {}
    for arm in ("A", "B"):
        s_sum, s_log = run_instrumented("BASELINE", arm, cfg, RestInPlace(), tag="rest_away")
        away[arm] = s_sum
    out["receiver_away_from_sender_cell"] = {
        "recovery_A": away["A"]["receiver_recovery_reward"],
        "recovery_B": away["B"]["receiver_recovery_reward"],
        "delta_sender_recovery": away["A"]["receiver_recovery_reward"] - away["B"]["receiver_recovery_reward"],
        "total_A": away["A"]["receiver_total_reward"],
        "total_B": away["B"]["receiver_total_reward"],
        "distance_cells": abs(int(target[0]) - int(rstart[0])) + abs(int(target[1]) - int(rstart[1])),
    }
    return out


# ==================================================================================================
# main
# ==================================================================================================
def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    integrity = S.verify_sources(strict=False)
    t0 = time.time()
    cfg = S.CONFIGURATIONS[0]                     # C1
    print(f"[audit] config {cfg['id']} target={cfg['target']} receiver_start={cfg['receiver_start']}")

    # ---- ISSUE A ----
    print("[audit] ISSUE A: statistical scope ...", flush=True)
    stat = audit_statistics()

    # ---- ISSUE B: instrumented ARM A / ARM B (TRACE receiver = no self-harvest) ----
    print("[audit] ISSUE B: instrumented ARM A/B (TRACE) ...", flush=True)
    A_sum, A_log = run_instrumented("BASELINE", "A", cfg, SeekHarvestThenRest(cfg["target"], harvest_after=0),
                                    tag="trace_A")
    B_sum, B_log = run_instrumented("BASELINE", "B", cfg, SeekHarvestThenRest(cfg["target"], harvest_after=0),
                                    tag="trace_B")
    print(f"[audit]   check: delta_total={A_sum['receiver_total_reward']-B_sum['receiver_total_reward']:+.6f} "
          f"(Phase 3 C1 = +35.242879)", flush=True)
    dec = decompose_recovery(A_sum, A_log, B_sum, B_log)

    # coupling-off ablation (bounds the W2 / resource pathway)
    print("[audit] ISSUE B: coupling-off ablation ...", flush=True)
    Aco_sum, _ = run_instrumented("BASELINE", "A", cfg, SeekHarvestThenRest(cfg["target"], harvest_after=0),
                                  coupling=False, tag="trace_A_nocouple")
    Bco_sum, _ = run_instrumented("BASELINE", "B", cfg, SeekHarvestThenRest(cfg["target"], harvest_after=0),
                                  coupling=False, tag="trace_B_nocouple")
    dec["coupling_off"] = {
        "delta_recovery_nocoupling": Aco_sum["receiver_recovery_reward"] - Bco_sum["receiver_recovery_reward"],
        "delta_total_nocoupling": Aco_sum["receiver_total_reward"] - Bco_sum["receiver_total_reward"],
    }

    # ---- PART 3: opportunity cost ----
    print("[audit] PART 3: opportunity cost (LOCAL) ...", flush=True)
    L_sum, L_log = run_instrumented("BASELINE", "A", cfg, LocalHarvest(), tag="local")
    opp = opportunity_cost(A_sum, A_log, L_sum, L_log)

    # ---- PART 3: self-conditioning vs position ----
    print("[audit] PART 3: self-conditioning vs spatial access ...", flush=True)
    scp = self_conditioning_and_position(cfg)

    summary = {
        "artifact": "SENDER_BENEFIT_ECONOMIC_VIABILITY_AUDIT",
        "date": "follow-up to Phase 7",
        "source_integrity": integrity,
        "config": {"id": cfg["id"], "target": list(cfg["target"]),
                   "receiver_start": list(cfg["receiver_start"])},
        "issue_A_statistical": stat,
        "issue_B_mechanism_decomposition": dec,
        "part3_opportunity_cost": opp,
        "part3_self_conditioning_vs_position": scp,
        "runtime_s": round(time.time() - t0, 1),
    }
    S.write_json_atomic(os.path.join(RESULTS_DIR, "audit_economic_viability.json"), summary)

    # ---- console ----
    print("\n================ ECONOMIC VIABILITY AUDIT ================")
    print("ISSUE A — statistical scope:")
    print(f"  mean={stat['mean_delta_sender']:+.6f}  min={stat['min_delta_sender']:+.6f}  "
          f"max={stat['max_delta_sender']:+.6f}  sd={stat['sd_delta_sender']:.6f}")
    print(f"  sign-flip p={stat['sign_flip_p']:.8f}  sign-test p={stat['sign_test_p_all_same_side']:.8f}  "
          f"== resolution floor: {stat['p_equals_resolution_floor']}")
    print(f"  conservative: min effect vs threshold = {stat['conservative_analysis']['worst_case_min_effect_vs_threshold']:+.6f}")
    print("ISSUE B — decomposition:")
    print(f"  delta_recovery = {dec['delta_recovery']:+.6f}")
    print(f"  M-magnitude channel = {dec['M_magnitude_channel_shapley']:+.6f}   "
          f"A-gate channel = {dec['A_gate_channel_shapley']:+.6f}")
    print(f"  steps eligible differs = {dec['steps_eligible_differs']}  "
          f"(M>0.1: A={dec['steps_M_gt_0p1_A_arm']} B={dec['steps_M_gt_0p1_B_arm']}; "
          f"A<0.01: A={dec['steps_A_lt_0p01_A_arm']} B={dec['steps_A_lt_0p01_B_arm']})")
    print(f"  coupling-off delta_recovery = {dec['coupling_off']['delta_recovery_nocoupling']:+.6f}")
    print("PART 3 — opportunity cost:")
    print(f"  TRACE total={opp['trace']['total']:.6f}  LOCAL total={opp['local']['total']:.6f}  "
          f"gap={opp['gap_total']:+.6f}")
    print(f"  gap from harvest={opp['gap_from_harvest']:+.6f}  gap from recovery={opp['gap_from_recovery']:+.6f}")
    print(f"  TRACE harvest_steps={opp['trace']['harvest_steps']}  recovery/eligible-step="
          f"{opp['trace']['recovery_income_per_eligible_step']:.6f}  harvest rate=0.1")
    print("PART 3 — self-conditioning vs position:")
    for k, v in scp["receiver_at_sender_cell_selftrace_sweep"].items():
        print(f"  at-cell self-harvest k={k}: delta_sender_recovery={v['delta_sender_recovery']:+.6f}")
    aw = scp["receiver_away_from_sender_cell"]
    print(f"  away (dist {aw['distance_cells']}): delta_sender_recovery={aw['delta_sender_recovery']:+.6f}")
    print(f"\nruntime = {summary['runtime_s']}s")
    print("-> results/audit_economic_viability.json")
    return summary


if __name__ == "__main__":
    main()

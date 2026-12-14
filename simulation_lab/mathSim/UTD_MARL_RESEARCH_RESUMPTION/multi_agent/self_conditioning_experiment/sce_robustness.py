"""
sce_robustness.py
=================
PHASE 5 — SENSITIVITY AND ROBUSTNESS (spec check.txt).  **EXPLORATORY.**

Spec (check.txt lines 698-713):
    Only after the preceding phases pass:
      1. Test multiple documented initial substrate conditions.
      2. Test multiple sender-receiver geometries.
      3. Test relevant resource availability levels.
      4. Test sender departure and receiver arrival scenarios.
      5. Test the sensitivity of sender benefit to the initial memory field.
      6. Test whether the results depend on one particular fixed action sequence.
    Keep production parameters unchanged in the primary experiment.
    Any additional parameter sensitivity analysis must be clearly labelled exploratory.
    Do not optimize coefficients to obtain a positive result.

This module changes NO production parameter and NO production file.  It varies only
INITIAL CONDITIONS (uniform resource level, uniform memory seed), GEOMETRY (sender start
distance) and the DOCUMENTED FIXED ACTION SEQUENCES (the sender/receiver scripts).  Every
result is labelled exploratory.

Runtime note
------------
One 800-step episode costs ~30 s because the production step loop touches the full 32x32
grid every step (movement, harvest, substrate integrate + dict sync, resource regeneration,
reward/record construction, observation).  This is the adopted accelerated backend and the
production environment; it is NOT modified here (spec rule 1).  The probe budget below is
therefore deliberately compact and every probe writes its result to JSON immediately, so a
partial run still yields usable evidence.

Probes
------
A. RESOURCE AVAILABILITY  — the decisive test for YIELD_DEPENDENT.  Phase 4 found YD inert
   because the receiver's start cell is resource-rich (full yield => deposited_impulse ==
   baseline).  Here we sweep the uniform initial resource level from rich (100) to dry (0),
   where the per-step yield falls below harvest_yield and YD must shrink the deposit.
B. ACTION-SEQUENCE / t_switch — does the self-trace advantage depend on one particular fixed
   sequence (harvest K, then rest)?  Sweep the switch step and compare alternative sequences.
C. INITIAL MEMORY FIELD — seed a uniform background M and measure how much recovery is
   "environmental" (survives SELF_EXCLUDED) vs self-generated, and the sender benefit.
D. GEOMETRY — sweep the sender-start distance from the target; measure delta_sender.
E. DEPARTURE / ARRIVAL — sender deposits at the target then LEAVES; a receiver arrives after a
   delay.  Does the substrate survive departure and does the receiver access it?

Output: results/phase5_robustness.json  (raw, machine-readable; written incrementally)
Report: ROBUSTNESS_REPORT.md
"""
from __future__ import annotations

import json
import os

import numpy as np

import sce_common as S
import sce_env as E
from faithful_marl_env import HARVEST, REST
from oracle_v2_common import DwellThenRestSender
from sce_economic_experiment import DwellVacateSender, SeekTargetReceiver

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(HERE, "results")
OUT_PATH = os.path.join(RESULTS_DIR, "phase5_robustness.json")

STEPS = S.STEPS
T_SWITCH = 500            # Phase-4 primary
T_DWELL = 400             # Phase-4 primary (b6)

# configs are the experimental unit; the two geometric extremes are used for the sweeps.
CFG = {c["id"]: c for c in S.CONFIGURATIONS}


def cfg_of(cid):
    return CFG[cid]


# ==================================================================================================
# actors (uniform ``act(env) -> int`` interface)
# ==================================================================================================
class SenderRest:
    """No-footprint control sender (RESTS the whole episode)."""
    def act(self, env) -> int:
        return REST


class SenderDwellRest:
    """b6 sender: navigate axis-first to target, HARVEST t_dwell, then REST on the target."""
    def __init__(self, target, t_dwell: int):
        self._s = DwellThenRestSender(target, t_dwell)

    def act(self, env) -> int:
        return self._s.act(tuple(env.pos[0]))


class SenderDwellVacate:
    """Phase-3 sender: navigate to target, HARVEST t_dwell, vacate one manhattan step, REST."""
    def __init__(self, target, receiver_start, t_dwell: int = 150):
        self._s = DwellVacateSender(target, receiver_start, t_dwell=t_dwell)

    def act(self, env) -> int:
        return self._s.act(tuple(env.pos[0]))


class ReceiverRestAfter:
    """HARVEST in place until ``t_switch``, then REST (the self-trace probe)."""
    def __init__(self, t_switch: int = T_SWITCH):
        self.t_switch = int(t_switch)

    def act(self, env) -> int:
        return HARVEST if int(env.t) < self.t_switch else REST


class ReceiverLocal:
    """HARVEST every step (the harvest ceiling)."""
    def act(self, env) -> int:
        return HARVEST


class ReceiverRestAll:
    """REST every step (collects pre-existing / diffused M without depositing)."""
    def act(self, env) -> int:
        return REST


class ReceiverAlternate:
    """Alternating HARVEST/REST (a different fixed sequence)."""
    def act(self, env) -> int:
        return HARVEST if int(env.t) % 2 == 0 else REST


class ReceiverSeekDelay:
    """REST ``delay`` steps, then axis-first navigate to the target and REST (arrival scenario)."""
    def __init__(self, target, delay: int):
        self._s = SeekTargetReceiver(target, delay=delay)

    def act(self, env) -> int:
        return self._s.act(env)


# ==================================================================================================
# general episode runner
# ==================================================================================================
def run_episode(condition: str, sender, receiver, *, sender_start, receiver_start,
                cfg_id=None, init_resource=None, init_memory=None,
                suppress=None, steps: int = STEPS, seed: int = 0) -> dict:
    """One deterministic episode with optional initial-condition overrides.

    init_resource : uniform initial resource level applied to the whole grid, or None.
    init_memory   : uniform initial memory (M) seed applied to every cell, or None.
    suppress      : per-agent impulse suppression (arm B == (0,)); None == arm A.
    """
    env = E.make_sce_env(condition, seed=seed, suppress_agents=suppress)
    env.reset()
    if init_resource is not None:
        env.resource[:] = float(init_resource)
    if init_memory is not None:
        for st in env.grid.states.values():
            st.memory = float(init_memory)
    env.pos = [tuple(sender_start), tuple(receiver_start)]
    env.t = 0
    env.last_records = []

    acc = {k: 0.0 for k in ("total", "harvest", "recovery", "survival", "degradation",
                            "self_attr", "recovery_full", "yield_")}
    eligible_steps = harvest_steps = rest_steps = move_steps = 0

    for _ in range(steps):
        a0 = sender.act(env)
        a1 = receiver.act(env)
        env.step([a0, a1])
        r = env.last_records[1]
        acc["total"] += r["total"]; acc["harvest"] += r["harvest"]
        acc["recovery"] += r["recovery"]; acc["survival"] += r["survival"]
        acc["degradation"] += r["degradation"]; acc["self_attr"] += r["self_attributable_recovery"]
        acc["recovery_full"] += r["recovery_full"]; acc["yield_"] += r["yield"]
        eligible_steps += int(r["recovery_eligible"])
        if a1 == HARVEST:
            harvest_steps += 1
        elif a1 == REST:
            rest_steps += 1
        else:
            move_steps += 1

    acc["b6_total"] = acc["harvest"] + acc["recovery"]                 # harvest + recovery
    acc["recovery_eligible_steps"] = eligible_steps
    acc["harvest_steps"] = harvest_steps
    acc["rest_steps"] = rest_steps
    acc["move_steps"] = move_steps
    acc["mean_yield_on_harvest"] = (acc["yield_"] / harvest_steps) if harvest_steps else 0.0
    acc["condition"] = condition
    acc["cfg_id"] = cfg_id
    return acc


def _mean(rows, key):
    return float(np.mean([r[key] for r in rows])) if rows else float("nan")


# ==================================================================================================
# PROBE A — resource availability (the decisive YD test)
# ==================================================================================================
RESOURCE_LEVELS = (100.0, 1.0, 0.0)
A_CFGS = ("C1", "C6")


def probe_a():
    """Sweep the uniform initial resource level; receiver harvests its start cell then rests."""
    out = {"probe": "A_resource_availability", "exploratory": True,
           "levels": list(RESOURCE_LEVELS), "configs": list(A_CFGS),
           "hypothesis": "YD becomes active (and reduces self-conditioning) only where the "
                         "per-step yield < harvest_yield (a depleted cell).",
           "rows": []}
    for lvl in RESOURCE_LEVELS:
        base_self, yd_self, local = [], [], []
        for cid in A_CFGS:
            rs = tuple(cfg_of(cid)["receiver_start"])
            base_self.append(run_episode(
                "BASELINE", SenderRest(), ReceiverRestAfter(T_SWITCH),
                sender_start=S.CENTER, receiver_start=rs, cfg_id=cid, init_resource=lvl))
            yd_self.append(run_episode(
                "YD", SenderRest(), ReceiverRestAfter(T_SWITCH),
                sender_start=S.CENTER, receiver_start=rs, cfg_id=cid, init_resource=lvl))
            local.append(run_episode(
                "BASELINE", SenderRest(), ReceiverLocal(),
                sender_start=S.CENTER, receiver_start=rs, cfg_id=cid, init_resource=lvl))
        ceiling = _mean(local, "b6_total")
        row = {
            "init_resource": lvl,
            "ceiling_local_total": ceiling,
            "baseline_self_total": _mean(base_self, "b6_total"),
            "yd_self_total": _mean(yd_self, "b6_total"),
            "baseline_advantage": _mean(base_self, "b6_total") - ceiling,
            "yd_advantage": _mean(yd_self, "b6_total") - ceiling,
            "baseline_recovery": _mean(base_self, "recovery"),
            "yd_recovery": _mean(yd_self, "recovery"),
            "baseline_mean_yield": _mean(base_self, "mean_yield_on_harvest"),
            "yd_mean_yield": _mean(yd_self, "mean_yield_on_harvest"),
        }
        row["yd_reduces_advantage"] = bool(row["yd_advantage"] < row["baseline_advantage"] - 1e-9)
        row["yd_recovery_reduction"] = row["baseline_recovery"] - row["yd_recovery"]
        out["rows"].append(row)
        print(f"  [A] resource={lvl:>6} ceiling={ceiling:8.3f} "
              f"base_adv={row['baseline_advantage']:+9.3f} yd_adv={row['yd_advantage']:+9.3f} "
              f"dRecovery={row['yd_recovery_reduction']:+8.3f} "
              f"(yield base={row['baseline_mean_yield']:.4f} yd={row['yd_mean_yield']:.4f})",
              flush=True)
    return out


# ==================================================================================================
# PROBE B — action-sequence / t_switch dependence
# ==================================================================================================
B_CFGS = ("C1", "C6")
T_SWITCH_SWEEP = (300, 700)


def probe_b():
    """Does the self-trace advantage depend on one particular fixed action sequence?"""
    out = {"probe": "B_action_sequence", "exploratory": True, "condition": "BASELINE",
           "configs": list(B_CFGS), "t_switch_sweep": list(T_SWITCH_SWEEP),
           "rows_t_switch": [], "rows_sequences": []}

    local = [run_episode("BASELINE", SenderRest(), ReceiverLocal(),
                         sender_start=S.CENTER, receiver_start=tuple(cfg_of(cid)["receiver_start"]),
                         cfg_id=cid) for cid in B_CFGS]
    ceiling = _mean(local, "b6_total")

    for ts in T_SWITCH_SWEEP:
        rows = [run_episode("BASELINE", SenderRest(), ReceiverRestAfter(ts),
                            sender_start=S.CENTER, receiver_start=tuple(cfg_of(cid)["receiver_start"]),
                            cfg_id=cid) for cid in B_CFGS]
        r = {"t_switch": ts, "self_total": _mean(rows, "b6_total"),
             "recovery": _mean(rows, "recovery"), "advantage": _mean(rows, "b6_total") - ceiling}
        out["rows_t_switch"].append(r)
        print(f"  [B] t_switch={ts:>3} self={r['self_total']:8.3f} "
              f"recovery={r['recovery']:8.3f} advantage={r['advantage']:+9.3f}", flush=True)

    # alternative fixed sequences at the same budget (C1 only, cheap)
    seqs = {"REST_ALL": ReceiverRestAll(),
            "ALTERNATE": ReceiverAlternate(),
            "REST_AFTER_500": ReceiverRestAfter(500)}
    for name, rec in seqs.items():
        rows = [run_episode("BASELINE", SenderRest(), rec,
                            sender_start=S.CENTER, receiver_start=tuple(cfg_of("C1")["receiver_start"]),
                            cfg_id="C1")]
        r = {"sequence": name, "self_total": _mean(rows, "b6_total"),
             "recovery": _mean(rows, "recovery"), "advantage": _mean(rows, "b6_total") - ceiling}
        out["rows_sequences"].append(r)
        print(f"  [B] sequence={name:<16} total={r['self_total']:8.3f} "
              f"recovery={r['recovery']:8.3f} advantage={r['advantage']:+9.3f}", flush=True)
    out["ceiling"] = ceiling
    return out


# ==================================================================================================
# PROBE C — initial memory field sensitivity
# ==================================================================================================
MEMORY_LEVELS = (0.0, 1.0)
C_CFGS = ("C1",)


def probe_c():
    """Sensitivity of recovery (and sender benefit) to a uniform initial memory field."""
    out = {"probe": "C_initial_memory", "exploratory": True, "levels": list(MEMORY_LEVELS),
           "configs": list(C_CFGS), "rows": []}
    for m0 in MEMORY_LEVELS:
        rec = {}
        for cond in ("BASELINE", "SE"):
            absent = [run_episode(cond, SenderRest(), ReceiverRestAfter(T_SWITCH),
                                  sender_start=S.CENTER, receiver_start=tuple(cfg_of(cid)["receiver_start"]),
                                  cfg_id=cid, init_memory=m0) for cid in C_CFGS]
            rec[cond] = {"absent_recovery": _mean(absent, "recovery"),
                         "absent_total": _mean(absent, "b6_total")}
        present_base = [run_episode("BASELINE", SenderDwellRest(tuple(cfg_of(cid)["target"]), T_DWELL),
                                    ReceiverRestAfter(T_SWITCH), sender_start=S.CENTER,
                                    receiver_start=tuple(cfg_of(cid)["receiver_start"]),
                                    cfg_id=cid, init_memory=m0) for cid in C_CFGS]
        row = {"init_memory": m0,
               "baseline_absent_recovery": rec["BASELINE"]["absent_recovery"],
               "se_absent_recovery": rec["SE"]["absent_recovery"],
               "environmental_recovery_under_SE": rec["SE"]["absent_recovery"],
               "self_generated_recovery": rec["BASELINE"]["absent_recovery"]
                                          - rec["SE"]["absent_recovery"],
               "baseline_present_total": _mean(present_base, "b6_total"),
               "baseline_absent_total": rec["BASELINE"]["absent_total"]}
        row["baseline_delta_sender"] = row["baseline_present_total"] - row["baseline_absent_total"]
        out["rows"].append(row)
        print(f"  [C] M0={m0:>4} baseline_absent_recovery={row['baseline_absent_recovery']:8.3f} "
              f"SE_absent_recovery={row['se_absent_recovery']:8.3f} "
              f"delta_sender(base)={row['baseline_delta_sender']:+.4f}", flush=True)
    return out


# ==================================================================================================
# PROBE D — sender-start geometry / distance
# ==================================================================================================
D_CFGS = ("C1", "C6")
SENDER_DISTANCES = (4, 12)


def _away_dir(target, receiver_start):
    """Unit axis direction from the receiver toward the target (the 'far side' of the target)."""
    ox = int(target[0]) - int(receiver_start[0])
    oy = int(target[1]) - int(receiver_start[1])
    if abs(ox) >= abs(oy):
        return (1 if ox >= 0 else -1, 0)
    return (0, 1 if oy >= 0 else -1)


def probe_d():
    """Sweep the sender-start distance from the target (geometries); measure delta_sender."""
    out = {"probe": "D_geometry_distance", "exploratory": True,
           "distances": list(SENDER_DISTANCES), "configs": list(D_CFGS),
           "condition": "BASELINE", "rows": []}
    for d in SENDER_DISTANCES:
        present, absent, actual = [], [], []
        for cid in D_CFGS:
            cfg = cfg_of(cid)
            target = tuple(cfg["target"]); rs = tuple(cfg["receiver_start"])
            ux, uy = _away_dir(target, rs)
            ss = (max(0, min(S.GRID[0] - 1, target[0] + ux * d)),
                  max(0, min(S.GRID[1] - 1, target[1] + uy * d)))
            actual.append(abs(ss[0] - target[0]) + abs(ss[1] - target[1]))
            present.append(run_episode("BASELINE", SenderDwellRest(target, T_DWELL),
                                       ReceiverRestAfter(T_SWITCH), sender_start=ss,
                                       receiver_start=rs, cfg_id=cid))
            absent.append(run_episode("BASELINE", SenderRest(), ReceiverRestAfter(T_SWITCH),
                                      sender_start=ss, receiver_start=rs, cfg_id=cid))
        row = {"sender_distance": d, "mean_actual_distance": float(np.mean(actual)),
               "present_total": _mean(present, "b6_total"),
               "absent_total": _mean(absent, "b6_total"),
               "delta_sender": _mean(present, "b6_total") - _mean(absent, "b6_total")}
        out["rows"].append(row)
        print(f"  [D] distance={d:>3} (actual {row['mean_actual_distance']:.1f}) "
              f"delta_sender={row['delta_sender']:+.6f}", flush=True)
    return out


# ==================================================================================================
# PROBE E — sender departure / receiver arrival
# ==================================================================================================
E_CFGS = ("C1",)
ARRIVAL_DELAYS = (0, 100)


def probe_e():
    """Sender deposits at the target then LEAVES; the receiver arrives after a delay and rests."""
    out = {"probe": "E_departure_arrival", "exploratory": True,
           "t_dwell": 400, "delays": list(ARRIVAL_DELAYS), "configs": list(E_CFGS), "rows": []}
    for delay in ARRIVAL_DELAYS:
        row = {"arrival_delay": delay}
        for arm, sup in (("A_present", None), ("B_suppressed", (0,))):
            rows = [run_episode("BASELINE",
                                SenderDwellVacate(tuple(cfg_of(cid)["target"]),
                                                  tuple(cfg_of(cid)["receiver_start"]), 400),
                                ReceiverSeekDelay(tuple(cfg_of(cid)["target"]), delay),
                                sender_start=S.CENTER, receiver_start=tuple(cfg_of(cid)["receiver_start"]),
                                cfg_id=cid, suppress=sup) for cid in E_CFGS]
            row[f"{arm}_total"] = _mean(rows, "b6_total")
            row[f"{arm}_recovery"] = _mean(rows, "recovery")
        rows_se = [run_episode("SE",
                               SenderDwellVacate(tuple(cfg_of(cid)["target"]),
                                                 tuple(cfg_of(cid)["receiver_start"]), 400),
                               ReceiverSeekDelay(tuple(cfg_of(cid)["target"]), delay),
                               sender_start=S.CENTER, receiver_start=tuple(cfg_of(cid)["receiver_start"]),
                               cfg_id=cid) for cid in E_CFGS]
        row["se_present_recovery"] = _mean(rows_se, "recovery")
        row["delta_sender"] = row["A_present_total"] - row["B_suppressed_total"]
        out["rows"].append(row)
        print(f"  [E] delay={delay:>3} delta_sender={row['delta_sender']:+.6f} "
              f"A_recovery={row['A_present_recovery']:8.4f} SE_recovery={row['se_present_recovery']:8.4f}",
              flush=True)
    return out


# ==================================================================================================
# main (incremental persistence)
# ==================================================================================================
def _write(integrity, probes):
    yd_active = [r["init_resource"] for r in probes.get("A", {}).get("rows", [])
                 if r.get("yd_reduces_advantage")]
    a_rows = probes.get("A", {}).get("rows", [])
    b_rows = probes.get("B", {}).get("rows_t_switch", [])
    c_rows = probes.get("C", {}).get("rows", [])
    d_rows = probes.get("D", {}).get("rows", [])
    e_rows = probes.get("E", {}).get("rows", [])
    summary = {
        "artifact": "PHASE5_ROBUSTNESS",
        "spec": "check.txt PHASE 5",
        "exploratory": True,
        "source_integrity": integrity,
        "note": "EXPLORATORY.  No production parameter or frozen file was changed; only initial "
                "conditions (uniform resource / memory seeds), geometry (sender start) and the "
                "documented fixed action sequences were varied.",
        "probes": probes,
        "exploratory_answers": {
            "A_yd_reduces_advantage_below_levels": yd_active,
            "A_yd_reduces_advantage_at_some_level": bool(len(yd_active) > 0),
            "A_max_recovery_reduction": float(max((r["yd_recovery_reduction"] for r in a_rows),
                                                  default=0.0)) if a_rows else None,
            "B_advantage_varies_with_t_switch": (bool(
                max(r["advantage"] for r in b_rows) - min(r["advantage"] for r in b_rows) > 1e-6)
                if b_rows else None),
            "C_environmental_recovery_present_under_SE": (bool(
                max(r["environmental_recovery_under_SE"] for r in c_rows) > 1e-9)
                if c_rows else None),
            "D_delta_sender_max": (float(max(r["delta_sender"] for r in d_rows)) if d_rows else None),
            "E_delta_sender_max": (float(max(r["delta_sender"] for r in e_rows)) if e_rows else None),
        },
    }
    S.write_json_atomic(OUT_PATH, summary)
    return summary


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    integrity = S.verify_sources(strict=False)
    probes = {}

    print("================ PHASE 5 — SENSITIVITY AND ROBUSTNESS (EXPLORATORY) ================",
          flush=True)

    print("probe A — resource availability (YD activation):", flush=True)
    probes["A"] = probe_a(); _write(integrity, probes)

    print("probe B — action-sequence / t_switch dependence:", flush=True)
    probes["B"] = probe_b(); _write(integrity, probes)

    print("probe C — initial memory field sensitivity:", flush=True)
    probes["C"] = probe_c(); _write(integrity, probes)

    print("probe D — sender-start geometry (distance):", flush=True)
    probes["D"] = probe_d(); _write(integrity, probes)

    print("probe E — sender departure / receiver arrival:", flush=True)
    probes["E"] = probe_e()

    summary = _write(integrity, probes)
    ans = summary["exploratory_answers"]
    print("\n================ PHASE 5 SUMMARY (EXPLORATORY) ================", flush=True)
    print(f"A: YD reduces advantage at some resource level = "
          f"{ans['A_yd_reduces_advantage_at_some_level']} (levels {ans['A_yd_reduces_advantage_below_levels']}); "
          f"max recovery reduction = {ans['A_max_recovery_reduction']}", flush=True)
    print(f"B: advantage depends on t_switch / sequence = {ans['B_advantage_varies_with_t_switch']}",
          flush=True)
    print(f"C: environmental recovery survives SE (background M) = "
          f"{ans['C_environmental_recovery_present_under_SE']}", flush=True)
    print(f"D: max delta_sender (geometry sweep) = {ans['D_delta_sender_max']}", flush=True)
    print(f"E: max delta_sender (departure/arrival sweep) = {ans['E_delta_sender_max']}", flush=True)
    print("-> results/phase5_robustness.json", flush=True)
    return summary


if __name__ == "__main__":
    main()

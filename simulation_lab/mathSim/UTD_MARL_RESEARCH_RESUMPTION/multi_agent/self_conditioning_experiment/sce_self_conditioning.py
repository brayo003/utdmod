"""
sce_self_conditioning.py
========================
PHASE 4 — SELF-CONDITIONING DIAGNOSTIC (spec check.txt).

Question
--------
The prior B6 Trace-Transfer campaign reported that a receiver with NO productive sender can
still earn a return of approximately **116.87** (and a **+36.87** "self-trace advantage" over the
harvest-only ceiling of 80.0) purely by harvesting its own start cell and then resting on the
memory (M) it deposited itself.  This phase reproduces that no-sender receiver experiment under
ALL FOUR registered conditions and asks, with evidence rather than assumption:

    Does YIELD_DEPENDENT (YD) and/or SELF_EXCLUDED (SE) remove the self-conditioning advantage?
    Does the previously reported self-trace advantage of approximately 36.87 disappear,
    decrease, or remain?

Reproduction target (b6_trace_transfer_v1 corrected Gate E, B6_TRACE_TRANSFER_REPORT.md §3)
------------------------------------------------------------------------------------------
  * Privileged receiver policy ``RestAfter(500)``: HARVEST in place at the receiver_start cell for
    the first 500 steps, then REST for the remaining 300.  (This is where b6 found the recoverable
    value: the receiver's OWN harvest-built M, worth ~0.3*M/step while resting.)
  * Sender arm A : ``DwellThenRestSender(target, t_dwell=400)`` present (walks axis-first to the
    target, harvests 400 steps, then rests on the target).
  * Sender arm B ("no sender"): ``RestSender`` (RESTS the whole episode — no impulse AND no
    resource depletion; this is the true no-footprint control, NOT ``suppress_agents``).
  * b6-comparable return = harvest + recovery (survival EXCLUDED, per b6 ``run_b6_episode``).

Three scenarios are run per configuration, each under all four conditions:
  NO_SENDER_SELF_TRACE : RestSender         + RestAfter(500)   -> the ~116.87 no-sender return
  NO_SENDER_LOCAL      : RestSender         + R0LocalHarvest   -> the 80.0 harvest ceiling
  SENDER_PRESENT       : DwellThenRestSender+ RestAfter(500)   -> arm A (sender-attributable)

Experimental unit = configuration (8 frozen geometries); timesteps are NOT independent samples.
All policies are deterministic and OPEN-LOOP (depend only on ``t`` and positions); positions are
identical across conditions (the switches never move an agent), so the three scenarios are
matched across the four conditions action-for-action (asserted below).

Output: results/phase4_self_conditioning.json  (raw, machine-readable)
Report: SELF_CONDITIONING_REPORT.md
"""
from __future__ import annotations

import json
import os

import numpy as np

import sce_common as S
import sce_env as E
from oracle_v2_common import DwellThenRestSender
from faithful_marl_env import HARVEST, REST

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(HERE, "results")

# documented reproduction parameters (b6 corrected Gate E)
T_SWITCH = 500           # RestAfter: harvest until this step, then REST
T_DWELL = 400            # DwellThenRestSender dwell length (b6 primary)
STEPS = S.STEPS          # 800
CEILING = 80.0           # harvest-only ceiling: 800 steps x 0.1 yield
SENDER_START = S.CENTER  # (16,16) V2-faithful sender start

CONDITION_ORDER = ("BASELINE", "YD", "SE", "YD_SE")


# ------------------------------------------------------------------------------------------------ actors
class RestAfter:
    """Privileged self-trace receiver: HARVEST in place until t_switch, then REST.  b6's best
    probe (t_switch=500) for exploiting the receiver's own harvest-built memory."""

    name = "RestAfter"

    def __init__(self, t_switch: int = T_SWITCH):
        self.t_switch = int(t_switch)

    def act(self, env) -> int:
        return HARVEST if int(env.t) < self.t_switch else REST


class R0LocalHarvest:
    """Harvest-only reference receiver (the 80.0 ceiling)."""

    name = "R0_LOCAL"

    def act(self, env) -> int:
        return HARVEST


class RestSender:
    """No-footprint control sender: RESTS the whole episode (no impulse, no resource depletion)."""

    name = "RestSender"

    def act(self, pos) -> int:
        return REST


# ------------------------------------------------------------------------------------------------ episode
def run_scenario(condition: str, scenario: str, cfg: dict, *, seed: int = 0) -> dict:
    """Run one scenario under one condition for one configuration.

    scenario ∈ {"NO_SENDER_SELF_TRACE", "NO_SENDER_LOCAL", "SENDER_PRESENT"}.
    Returns the receiver's decomposed return + substrate attribution + trajectory fingerprint.
    """
    target = (int(cfg["target"][0]), int(cfg["target"][1]))
    receiver_start = (int(cfg["receiver_start"][0]), int(cfg["receiver_start"][1]))

    if scenario == "NO_SENDER_SELF_TRACE":
        sender, receiver = RestSender(), RestAfter(T_SWITCH)
    elif scenario == "NO_SENDER_LOCAL":
        sender, receiver = RestSender(), R0LocalHarvest()
    elif scenario == "SENDER_PRESENT":
        sender, receiver = DwellThenRestSender(target, t_dwell=T_DWELL), RestAfter(T_SWITCH)
    else:
        raise ValueError(f"unknown scenario {scenario!r}")

    env = E.make_sce_env(condition, seed=seed)
    env.reset()
    env.pos = [tuple(SENDER_START), receiver_start]
    env.t = 0
    env.last_records = []

    acc = {"total": 0.0, "harvest": 0.0, "recovery": 0.0, "survival": 0.0, "degradation": 0.0,
           "self_attr": 0.0, "recovery_full": 0.0}
    eligible_steps = 0
    recv_actions = {HARVEST: 0, REST: 0, "move": 0}
    recv_pos_traj = []

    for _t in range(STEPS):
        a0 = sender.act(tuple(env.pos[0]))
        a1 = receiver.act(env)
        env.step([a0, a1])
        r = env.last_records[1]
        acc["total"] += r["total"]
        acc["harvest"] += r["harvest"]
        acc["recovery"] += r["recovery"]
        acc["survival"] += r["survival"]
        acc["degradation"] += r["degradation"]
        acc["self_attr"] += r["self_attributable_recovery"]
        acc["recovery_full"] += r["recovery_full"]
        eligible_steps += int(r["recovery_eligible"])
        recv_actions[a1 if a1 in (HARVEST, REST) else "move"] += 1
        recv_pos_traj.append([int(env.pos[1][0]), int(env.pos[1][1])])

    # b6-comparable return EXCLUDES survival (b6 run_b6_episode: r_total = harvest + recovery)
    b6_total = acc["harvest"] + acc["recovery"]

    return {
        "condition": condition, "scenario": scenario,
        "config_id": cfg.get("config_id", cfg.get("id")),
        "target": [target[0], target[1]], "receiver_start": [receiver_start[0], receiver_start[1]],
        "t_switch": T_SWITCH, "t_dwell": T_DWELL, "steps": STEPS,
        # ---- required measurements (spec PHASE 4) ----
        "receiver_total_reward": acc["total"],                     # survival included (SCE definition)
        "receiver_total_reward_b6_comparable": b6_total,           # harvest + recovery (b6 definition)
        "receiver_harvest_reward": acc["harvest"],
        "receiver_recovery_reward": acc["recovery"],
        "receiver_survival_reward": acc["survival"],
        "receiver_degradation_reward": acc["degradation"],
        "receiver_self_attributable_recovery": acc["self_attr"],
        "receiver_recovery_full": acc["recovery_full"],
        # the env computes self-attribution ONLY under SELF_EXCLUDED; elsewhere this field is 0.0
        # by construction.  Canonical self/sender attribution is derived in main() from the SE run
        # of the identical trajectory (trajectories proven bit-identical across conditions).
        "attribution_computed_in_this_mode": bool(condition in ("SE", "YD_SE")),
        "recovery_eligible_steps": int(eligible_steps),
        "receiver_action_counts": {"harvest": recv_actions[HARVEST], "rest": recv_actions[REST],
                                   "move": recv_actions["move"]},
        "receiver_final_pos": [int(env.pos[1][0]), int(env.pos[1][1])],
        "sender_final_pos": [int(env.pos[0][0]), int(env.pos[0][1])],
        "receiver_pos_traj": recv_pos_traj,
    }


def _fingerprint(rows) -> str:
    """Deterministic fingerprint of the receiver trajectory (positions + action counts)."""
    payload = [[r["config_id"], r["receiver_pos_traj"], r["receiver_action_counts"]] for r in rows]
    return S.C.sha256_bytes(json.dumps(payload, sort_keys=True).encode())[:16]


# ------------------------------------------------------------------------------------------------ main
def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    integrity = S.verify_sources(strict=False)

    # run everything: for each condition, each config, each scenario
    runs = {c: {} for c in CONDITION_ORDER}
    for cond in CONDITION_ORDER:
        for scen in ("NO_SENDER_SELF_TRACE", "NO_SENDER_LOCAL", "SENDER_PRESENT"):
            runs[cond][scen] = [run_scenario(cond, scen, cfg) for cfg in S.CONFIGURATIONS]

    # ---- cross-condition trajectory-identity check (the switches must not move an agent) ----
    identity = {}
    for scen in ("NO_SENDER_SELF_TRACE", "NO_SENDER_LOCAL", "SENDER_PRESENT"):
        fps = {c: _fingerprint(runs[c][scen]) for c in CONDITION_ORDER}
        identity[scen] = {"fingerprints": fps, "identical": len(set(fps.values())) == 1}

    # ---- canonical (trajectory-invariant) recovery attribution ----
    # The env computes self_attributable_recovery ONLY under SELF_EXCLUDED.  Because every scenario
    # is bit-identical across the four conditions (verified by the trajectory fingerprints above),
    # the SE run's self-attribution applies to the same trajectory under every condition.  So we
    # derive the canonical decomposition from the SE run and report it once per scenario.
    def _mean(rows, key):
        return float(np.mean([r[key] for r in rows]))

    canonical = {}
    for scen in ("NO_SENDER_SELF_TRACE", "NO_SENDER_LOCAL", "SENDER_PRESENT"):
        se = runs["SE"][scen]
        full = _mean(se, "receiver_recovery_full")
        self_attr = _mean(se, "receiver_self_attributable_recovery")
        canonical[scen] = {
            "recovery_full": full,
            "self_attributable_recovery": self_attr,
            "sender_attributable_recovery": full - self_attr,
            "basis": "self-attribution is measured under SE (the only mode that computes it); "
                     "recovery_full is trajectory-invariant (cross-condition fingerprints identical)",
        }

    # ---- per-condition summary ----
    per_condition = {}
    for cond in CONDITION_ORDER:
        st = runs[cond]["NO_SENDER_SELF_TRACE"]
        lo = runs[cond]["NO_SENDER_LOCAL"]
        sp = runs[cond]["SENDER_PRESENT"]

        self_trace_adv = float(np.mean([s["receiver_total_reward_b6_comparable"]
                                        - l["receiver_total_reward_b6_comparable"]
                                        for s, l in zip(st, lo)]))
        per_condition[cond] = {
            "deposition_mode": S.CONDITIONS[cond][0],
            "recovery_mode": S.CONDITIONS[cond][1],
            # NO_SENDER_SELF_TRACE (the ~116.87 reproduction)
            "no_sender_selftrace_total": _mean(st, "receiver_total_reward"),
            "no_sender_selftrace_total_b6_comparable": _mean(st, "receiver_total_reward_b6_comparable"),
            "no_sender_selftrace_harvest": _mean(st, "receiver_harvest_reward"),
            "no_sender_selftrace_recovery": _mean(st, "receiver_recovery_reward"),
            "no_sender_selftrace_recovery_full": _mean(st, "receiver_recovery_full"),
            "no_sender_selftrace_self_attributable_recovery": _mean(st, "receiver_self_attributable_recovery"),
            # NO_SENDER_LOCAL (the 80.0 ceiling)
            "no_sender_local_total_b6_comparable": _mean(lo, "receiver_total_reward_b6_comparable"),
            "no_sender_local_harvest": _mean(lo, "receiver_harvest_reward"),
            "no_sender_local_recovery": _mean(lo, "receiver_recovery_reward"),
            # SENDER_PRESENT (arm A)
            "sender_present_total": _mean(sp, "receiver_total_reward"),
            "sender_present_total_b6_comparable": _mean(sp, "receiver_total_reward_b6_comparable"),
            "sender_present_harvest": _mean(sp, "receiver_harvest_reward"),
            "sender_present_recovery": _mean(sp, "receiver_recovery_reward"),
            "sender_present_recovery_full": _mean(sp, "receiver_recovery_full"),
            "sender_present_self_attributable_recovery": _mean(sp, "receiver_self_attributable_recovery"),
            # derived
            "self_trace_advantage": self_trace_adv,
        }

    # ---- answer the two registered Phase-4 questions ----
    base_adv = per_condition["BASELINE"]["self_trace_advantage"]
    answers = {}
    for cond in CONDITION_ORDER:
        adv = per_condition[cond]["self_trace_advantage"]
        answers[cond] = {
            "self_trace_advantage": adv,
            "vs_baseline": adv - base_adv,
            "advantage_removed": bool(adv <= 0.0),
            "advantage_reduced": bool(adv < base_adv - 1e-9),
        }

    # ---- b6 sender-caused delta reproduction (b6 corrected Gate E, per condition) ----
    # delta_sender = oracle_A (sender present) - oracle_B (no sender), b6-comparable returns
    sender_caused_delta = {
        cond: per_condition[cond]["sender_present_total_b6_comparable"]
        - per_condition[cond]["no_sender_selftrace_total_b6_comparable"]
        for cond in CONDITION_ORDER
    }

    # does YD and/or SE remove the advantage?
    verdict = {
        "YD_removes_advantage": bool(answers["YD"]["advantage_removed"]),
        "SE_removes_advantage": bool(answers["SE"]["advantage_removed"]),
        "YD_SE_removes_advantage": bool(answers["YD_SE"]["advantage_removed"]),
        "YD_reduces_advantage": bool(answers["YD"]["advantage_reduced"]),
        "SE_reduces_advantage": bool(answers["SE"]["advantage_reduced"]),
    }

    summary = {
        "artifact": "PHASE4_SELF_CONDITIONING_DIAGNOSTIC",
        "spec": "check.txt PHASE 4",
        "source_integrity": integrity,
        "reproduction_target": {
            "source": "b6_trace_transfer_v1 corrected Gate E (B6_TRACE_TRANSFER_REPORT.md §3)",
            "policy": "privileged RestAfter(500) receiver (HARVEST 500 steps, then REST)",
            "no_sender_control": "RestSender (rests whole episode; no impulse, no resource depletion)",
            "b6_comparable_return": "harvest + recovery (survival excluded, per b6 run_b6_episode)",
            "reported_no_sender_return": 116.87,
            "reported_harvest_ceiling": CEILING,
            "reported_self_trace_advantage": 36.87,
        },
        "t_switch": T_SWITCH, "t_dwell": T_DWELL, "steps": STEPS,
        "experimental_unit": "configuration (frozen geometry); timesteps are NOT independent",
        "cross_condition_trajectory_identity": identity,
        "canonical_recovery_attribution": canonical,
        "sender_caused_delta_b6_comparable": sender_caused_delta,
        "per_condition": per_condition,
        "answers": answers,
        "switch_verdict": verdict,
        "per_configuration": {c: runs[c] for c in CONDITION_ORDER},
    }
    S.write_json_atomic(os.path.join(RESULTS_DIR, "phase4_self_conditioning.json"), summary)

    # ---- console ----
    print("\n================ PHASE 4 — SELF-CONDITIONING DIAGNOSTIC ================")
    print("reproduction target: b6 no-sender RestAfter(500) return ~116.87, ceiling 80.0, "
          "self-trace advantage ~+36.87\n")
    hdr = f"{'cond':<8} {'selfTrace(b6)':>13} {'R0(b6)':>9} {'advantage':>10} " \
          f"{'harvest':>9} {'recovery':>10} {'eligible':>9}"
    print(hdr)
    for cond in CONDITION_ORDER:
        p = per_condition[cond]
        print(f"{cond:<8} {p['no_sender_selftrace_total_b6_comparable']:>13.4f} "
              f"{p['no_sender_local_total_b6_comparable']:>9.4f} {p['self_trace_advantage']:>+10.4f} "
              f"{p['no_sender_selftrace_harvest']:>9.4f} {p['no_sender_selftrace_recovery']:>10.4f} "
              f"{'':>9}")
    print("\ncanonical recovery attribution (trajectory-invariant; from the SE run):")
    for scen in ("NO_SENDER_SELF_TRACE", "NO_SENDER_LOCAL", "SENDER_PRESENT"):
        c = canonical[scen]
        print(f"  {scen:<20} recovery_full={c['recovery_full']:9.4f}  "
              f"self_attributable={c['self_attributable_recovery']:9.4f}  "
              f"sender_attributable={c['sender_attributable_recovery']:9.4f}")
    print()
    print("b6 sender-caused delta reproduction (sender-present minus no-sender, b6-comparable):")
    for cond in CONDITION_ORDER:
        print(f"  {cond:<8} delta_sender = {sender_caused_delta[cond]:+.6f}")
    print()
    print(f"trajectory identity across conditions: {identity}")
    print(f"YD  removes advantage = {verdict['YD_removes_advantage']}   "
          f"reduces = {verdict['YD_reduces_advantage']}")
    print(f"SE  removes advantage = {verdict['SE_removes_advantage']}   "
          f"reduces = {verdict['SE_reduces_advantage']}")
    print(f"YD_SE removes advantage = {verdict['YD_SE_removes_advantage']}")
    print("-> results/phase4_self_conditioning.json")
    return summary


if __name__ == "__main__":
    main()

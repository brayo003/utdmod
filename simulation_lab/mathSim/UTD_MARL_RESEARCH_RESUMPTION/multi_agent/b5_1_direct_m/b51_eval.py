"""
multi_agent/b5_1_direct_m/b51_eval.py
=====================================
B5.1 evaluation driver (check.txt §7, §8, §10, §12).

CONDITIONS (registered)
-----------------------
Primary (direct-M receiver = Arm A policy):
  A_with          sender deposits M                           (treatment)
  A_without       matched sender-removal (sender impulse OFF) (D2 semantics)
  A_no_sender     sender pinned REST (no deposit at all)
  A_m_ablation    Arm-A policy, obs_mode="m_ablation" (M zeroed; A/D/B/S retained), deposit
                  -> the M-SPECIFIC contrast `A_with` vs `A_m_ablation`
  C_scramble      M-**observation** scramble, same Arm A policy  -> the SPATIAL-M contrast
  C_coupling_shuffle  B5's exact coupling-only shuffle (SECONDARY comparison)
  B_private       private substrate (footprint absent)
Matched resource-only control (Arm B policy):
  B_with          resource-only receiver, sender deposits
  B_without       resource-only receiver, sender removal

ATTRIBUTION (Rev 2): `A_with` vs `A_without` removes the sender's TOTAL environmental
footprint (including downstream resource consequences) and does NOT isolate M alone.  The
M-SPECIFIC attribution contrast is `A_with` vs `A_m_ablation` (M zeroed; other substrate
fields retained); the SPATIAL-M contrast is `A_with` vs `C_scramble` (Gate 6).  `A` vs `B`
is a BROAD substrate-observation contrast (resource_only zeroes A/M/D/B/S together).

ENDPOINTS (§8): R1 behavioural (TV / T_shift of the receiver action distribution) and
R2 productive-harvest (receiver harvest reward, recovery reported separately).  Sampling
flavour: `sampled` is primary; `greedy` is a companion (both recorded).

Estimators/statistics: `b51_stats` (exact sign-flip enumeration + Holm over the registered
endpoint family {R1, R2}, applied PER CONTRAST — see `b51_common.HOLM_SCOPE`).  The registered
directional convention: dir "0->1" (sender=agent0) is primary; dir "1->0" is reported as a
descriptive replication.  Experimental unit = the evaluation SEED.

Confirmatory hierarchy (Rev 4, §13): the confirmatory claims (C1–C4) are corrected by a
prespecified **fixed-sequence gatekeeping** procedure — single exact test per step at the full α,
stopping at the first non-confirmed step — NOT by a global Holm family.  `analyze()` emits both
the gate-level `verdict` (descriptive/secondary) and the confirmatory `confirmatory_verdict`.

READ-ONLY w.r.t. every frozen source.  Does NOT run under Stage I.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import traceback

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from b51_common import (  # noqa: E402
    EVAL_SEEDS, TRAIN_SEEDS, STEPS, OBS_DIM, RECEIVER_START, CENTER,
    DIRECTIONS, write_json_atomic, sha256_file, finite, M_TV, SYNTH_ALPHA,
    HOLM_FAMILY, HOLM_SCOPE, CONFIRMATORY_CONTRASTS, SECONDARY_CONTRASTS,
    train_seed_for,
)
import b51_obs_adapter as OA  # noqa: E402
import b51_sender as SND  # noqa: E402
import b51_stats as ST  # noqa: E402
import ma_runner as R  # noqa: E402
import ma_sender as MS  # noqa: E402
import stage2b_b_ppo as F  # noqa: E402
from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402

import torch  # noqa: E402

OUTDIR_DEFAULT = os.path.join(_HERE, "b51_train_runs")
REPORT_JSON = os.path.join(_HERE, "b51_eval_report.json")
MOVES = (MOVE_N, MOVE_S, MOVE_E, MOVE_W)

# condition -> (policy_arm, env kind, obs mode, scramble, sender mode)
EVAL_RUNS = {
    "A_with":             ("A", "A", "full", False, "deposit"),
    "A_without":          ("A", "A", "full", False, "withheld"),
    "A_no_sender":        ("A", "A", "full", False, "rest"),
    "A_m_ablation":       ("A", "A", "m_ablation", False, "deposit"),
    "C_scramble":         ("A", "A", "full", True, "deposit"),
    "C_coupling_shuffle": ("A", "C", "full", False, "deposit"),
    "B_private":          ("A", "B", "full", False, "deposit"),
    "B_with":             ("B", "A", "resource_only", False, "deposit"),
    "B_without":          ("B", "A", "resource_only", False, "withheld"),
}


# ---------------------------------------------------------------------------- policy loading
# Registered seed pairing (§9): evaluation seed 1100+i <-> trained policy 700+i.  The evaluation
# ENV is seeded by the EVAL seed; the POLICY is the paired TRAINED checkpoint (b51_common.train_seed_for),
# exactly as B5's `ma_campaign` does (env seed = eval seed, receiver = train_seed_for(eval_seed)).
REGISTERED_PAIRING = {1100: 700, 1101: 701, 1102: 702, 1103: 703, 1104: 704, 1105: 705}


def verify_checkpoint_mapping(seeds=None) -> dict:
    """Assert + return the registered eval-seed -> trained-policy pairing.

    Every evaluation condition resolves its policy through `checkpoint_path(...)`, i.e. through
    `train_seed_for`, so confirming this mapping confirms that every condition loads the correct
    trained policy.  The registered pairs are pinned explicitly (1100->700 ... 1105->705).
    """
    seeds = list(seeds if seeds is not None else EVAL_SEEDS)
    mapping = {int(s): int(train_seed_for(s)) for s in seeds}
    for s, ts in mapping.items():
        if s in REGISTERED_PAIRING:
            assert REGISTERED_PAIRING[s] == ts, f"eval-seed pairing mismatch {s} -> {ts}"
    return mapping


def checkpoint_path(outdir: str, arm: str, eval_seed: int) -> str:
    """Checkpoint path for a registered (arm, eval_seed), via the registered train pairing."""
    return os.path.join(outdir, f"b51_{arm}_seed{train_seed_for(eval_seed)}.pt")


def _load_policy(outdir: str, arm: str, seed: int):
    policy, meta = MS.make_pb_receiver(policy_seed=seed, init_seed=seed)
    ck = checkpoint_path(outdir, arm, seed)
    sd = torch.load(ck, map_location="cpu", weights_only=False)["actor"]
    policy.actor.load_state_dict(sd, strict=True)
    return policy, sha256_file(ck)


# ---------------------------------------------------------------------------- one rollout
def _eval_rollout(env, policy, snap, target, start_receiver, seed, ep_key,
                  swap: bool, sender_mode: str, greedy: bool) -> dict:
    sender, receiver = R.assign_roles(swap)
    positions = [None, None]
    positions[sender] = tuple(target)
    positions[receiver] = tuple(start_receiver)
    obs = R.restore_episode_two(env, snap, positions, seed, ep_key)
    ctl = MS.ScriptedSender(target)

    a_counts = np.zeros(6, dtype=np.int64)
    rh = rec = tot = yld = 0.0
    harvest_steps = move_steps = sender_deposit_steps = 0
    visited = set()

    for t in range(STEPS):
        if sender_mode == "rest":
            a_send = REST
        else:
            a_send = ctl.act(env.pos[sender])
        if a_send == HARVEST and sender_mode == "deposit":
            sender_deposit_steps += 1
        with torch.no_grad():
            logits = policy.actor(obs[receiver])
            if greedy:
                a_rec = int(torch.argmax(logits).item())
            else:
                a_rec = int(policy.select_action(obs[receiver])[0])
        if a_rec == HARVEST:
            harvest_steps += 1
        if a_rec in MOVES:
            move_steps += 1
        act = [None, None]
        act[sender] = a_send
        act[receiver] = a_rec
        obs, _rews, _dones, _ = env.step(act)
        visited.add(tuple(int(v) for v in env.pos[receiver]))
        r = [x for x in env.last_records if x["agent"] == receiver][0]
        rh += float(r["harvest"])
        rec += float(r["recovery"])
        tot += float(r["total"])
        yld += float(r["yield"])
        a_counts[a_rec] += 1

    return {
        "sender": int(sender), "receiver": int(receiver),
        "sender_mode": sender_mode, "greedy": bool(greedy),
        "sender_deposit_steps": int(sender_deposit_steps),
        "action_distribution": (a_counts / float(STEPS)).tolist(),
        "action_counts": a_counts.tolist(),
        "r_harvest": rh, "r_recovery": rec, "r_total": tot, "yield_sum": yld,
        "harvest_actions": int(harvest_steps),
        "harvest_fraction": float(harvest_steps) / float(STEPS),
        "move_fraction": float(move_steps) / float(STEPS),
        "distinct_cells": int(len(visited)),
        "final_state_hash": F._env_state_hash(env),
        "final_resource_hash": F._resource_hash(env),
    }


# ---------------------------------------------------------------------------- condition runner
def _condition_env(cond: str, seed: int, swap: bool):
    _pa, kind, obs_mode, scramble, sender_mode = EVAL_RUNS[cond]
    sender, _ = R.assign_roles(swap)
    suppress = (sender,) if sender_mode == "withheld" else None
    return OA.make_b51_env(kind, seed=seed, obs_mode=obs_mode,
                           scramble_m_obs=scramble, suppress_agents=suppress)


def _run_matrix(outdir: str, seeds, directions, *, greedy: bool = False,
                randomized_target: bool = False) -> dict:
    R.configure_runtime()
    snap, snap_h = F.build_snapshot()
    rep = {"snapshot_hash": snap_h, "greedy": greedy, "seeds": list(seeds),
           "directions": [d[0] for d in directions], "conditions": list(EVAL_RUNS),
           "records": {}, "checkpoint_hashes": {}, "errors": {}}

    # freeze + hash the trained checkpoints used (§7); record the registered seed->checkpoint map
    rep["seed_to_checkpoint"] = {str(s): int(train_seed_for(s)) for s in seeds}
    rep["checkpoint_paths"] = {"A": {}, "B": {}}
    for arm in ("A", "B"):
        rep["checkpoint_hashes"][arm] = {}
        for s in seeds:
            ck = checkpoint_path(outdir, arm, s)
            rep["checkpoint_paths"][arm][str(s)] = ck
            rep["checkpoint_hashes"][arm][str(s)] = sha256_file(ck)

    policies = {}
    for arm in ("A", "B"):
        policies[arm] = {}
        for s in seeds:
            try:
                pol, _h = _load_policy(outdir, arm, s)
                policies[arm][s] = pol
            except Exception:
                rep["errors"][f"load_{arm}_{s}"] = traceback.format_exc()

    for cond, (arm, _kind, _obs, _scr, sender_mode) in EVAL_RUNS.items():
        rep["records"][cond] = {}
        for dlabel, swap in directions:
            rep["records"][cond][dlabel] = {}
            for s in seeds:
                if s not in policies[arm]:
                    continue
                try:
                    env = _condition_env(cond, s, swap)
                    target = SND.eval_target(s, 0, randomized=randomized_target)
                    m = _eval_rollout(env, policies[arm][s], snap, target,
                                      RECEIVER_START, s, 0, swap, sender_mode, greedy)
                    m["target"] = [int(target[0]), int(target[1])]
                    rep["records"][cond][dlabel][str(s)] = m
                except Exception:
                    rep["errors"][f"{cond}_{dlabel}_{s}"] = traceback.format_exc()
    return rep


def _pulls(records, cond, dlabel, seeds, key="action_distribution"):
    out = []
    for s in seeds:
        m = records.get(cond, {}).get(dlabel, {}).get(str(s))
        if m is None:
            return None
        out.append(m[key])
    return out


def _pull_scalar(records, cond, dlabel, seeds, key):
    out = []
    for s in seeds:
        m = records.get(cond, {}).get(dlabel, {}).get(str(s))
        if m is None:
            return None
        out.append(m[key])
    return out


# ---------------------------------------------------------------------------- analysis
def _contrast(records, with_cond, ctrl_cond, dlabel, seeds, *, tag, role=None, r2_margin=0.05):
    p_with = _pulls(records, with_cond, dlabel, seeds)
    p_ctrl = _pulls(records, ctrl_cond, dlabel, seeds)
    h_with = _pull_scalar(records, with_cond, dlabel, seeds, "r_harvest")
    h_ctrl = _pull_scalar(records, ctrl_cond, dlabel, seeds, "r_harvest")
    r_with = _pull_scalar(records, with_cond, dlabel, seeds, "r_recovery")
    r_ctrl = _pull_scalar(records, ctrl_cond, dlabel, seeds, "r_recovery")
    if None in (p_with, p_ctrl, h_with, h_ctrl):
        return {"status": "MISSING_RECORDS", "contrast": tag, "role": role}
    res = ST.analyze_endpoints(p_with, p_ctrl, h_with, h_ctrl,
                               m_tv=M_TV, alpha=SYNTH_ALPHA, r2_rel_margin=r2_margin,
                               family=HOLM_FAMILY,
                               recovery_with=r_with, recovery_control=r_ctrl)
    # the correction scope is recorded explicitly on every contrast (never inherited)
    res.update({"contrast": tag, "role": role,
                "with_condition": with_cond, "control_condition": ctrl_cond,
                "direction": dlabel, "family": list(HOLM_FAMILY),
                "family_scope": HOLM_SCOPE})
    return res


def analyze(rep: dict, *, primary_dir: str = "0->1", seeds=None, r2_margin: float = 0.05) -> dict:
    seeds = list(seeds or rep["seeds"])
    out = {"primary_direction": primary_dir, "seeds": seeds, "contrasts": {},
           "multiplicity": {
               "scope": HOLM_SCOPE, "family": list(HOLM_FAMILY), "alpha": SYNTH_ALPHA,
               "confirmatory": {k: {"with": v[0], "control": v[1], "role": v[2]}
                                for k, v in CONFIRMATORY_CONTRASTS.items()},
               "secondary": {k: {"with": v[0], "control": v[1]}
                             for k, v in SECONDARY_CONTRASTS.items()},
           },
           "gates": {}}
    rec = rep["records"]

    # every registered contrast is corrected over its OWN explicitly-named endpoint family
    roster = {k: (v[0], v[1], v[2]) for k, v in CONFIRMATORY_CONTRASTS.items()}
    roster.update({k: (v[0], v[1], None) for k, v in SECONDARY_CONTRASTS.items()})
    for tag, (wc, cc, role) in roster.items():
        out["contrasts"][tag] = _contrast(rec, wc, cc, primary_dir, seeds,
                                          tag=tag, role=role, r2_margin=r2_margin)
    c = out["contrasts"]
    c1 = c["R_Awith_vs_Awithout"]      # treatment (sender removal)
    c3 = c["R_Cscramble_vs_Awithout"]  # scrambled vs no-M
    c4 = c["R_Awith_vs_Cscramble"]     # registered A-vs-C comparison
    c6 = c["R_Awith_vs_mablation"]     # M-specific contrast (Rev 2)

    gate4 = bool(c1.get("gates", {}).get("Gate4_behavioural_exploitation"))
    gate5 = bool(c1.get("gates", {}).get("Gate5_productive_exploitation"))
    gate5_m = bool(c6.get("gates", {}).get("Gate5_productive_exploitation"))

    # ---- Gate 6 — complete four-condition decision rule (§7.1) -------------------------
    # Never reduced to the ratio alone: all four conditions are reported individually.
    adv_with = float((c1.get("R2") or {}).get("mean_harvest_advantage", 0.0) or 0.0)
    adv_scr = float((c3.get("R2") or {}).get("mean_harvest_advantage", 0.0) or 0.0)
    cond1 = bool(gate5 or gate5_m)                          # productive advantage WITHOUT scramble
    cond2 = bool(c4.get("status") == "ANALYZED")            # registered A-vs-C comparison
    cond3 = bool(adv_with > 0.0 and adv_scr <= 0.5 * adv_with)   # meaningful reduction
    scr_reject = bool((c3.get("R2") or {}).get("reject", False))
    cond4 = bool(not scr_reject)                            # scrambled not significantly positive
    assessed = bool(cond1)                                  # no advantage -> not assessed
    gate6 = bool(assessed and cond2 and cond3 and cond4)

    out["gates"] = {
        "Gate1_direct_m_observability": None,   # set by probe/preflight
        "Gate2_positive_control": None,         # set by probe/preflight
        "Gate4_behavioural_exploitation": gate4,
        "Gate5_productive_exploitation": gate5,
        "Gate6_spatial_attribution": gate6,
        "Gate6_detail": {
            "assessed": assessed,
            "cond1_productive_advantage_without_scramble": cond1,
            "cond1_gate5_treatment": gate5,
            "cond1_gate5_m_ablation": gate5_m,
            "cond2_registered_A_vs_C_comparison": cond2,
            "cond3_ratio_adv_scr_le_half_adv_with": cond3,
            "cond4_scrambled_not_significant": cond4,
            "adv_with": adv_with, "adv_scr": adv_scr,
            "scrambled_r2_reject": scr_reject,
            "result": "PASS" if gate6 else ("NOT_ASSESSED" if not assessed else "FAIL"),
        },
    }
    # ---- Rev 4 §13 — registered confirmatory hierarchy (fixed-sequence gatekeeping) --------
    # C1–C4 receive FWER control; the procedure STOPS at the first non-confirmed step, so any
    # later step is descriptive only and can never produce a confirmatory PASS.  The gate-level
    # `verdict` (tiered_verdict) is retained unchanged for the descriptive/secondary reading.
    hierarchy = ST.fixed_sequence_gatekeeping(out["contrasts"], alpha=SYNTH_ALPHA, m_tv=M_TV)
    out["hierarchy"] = hierarchy
    out["verdict"] = ST.tiered_verdict(out["gates"])
    out["confirmatory_verdict"] = ST.hierarchical_verdict(out["gates"], hierarchy)
    return out


# ---------------------------------------------------------------------------- CLI
def main():
    ap = argparse.ArgumentParser(description="B5.1 evaluation driver (§7) — Stage II only")
    ap.add_argument("--outdir", default=OUTDIR_DEFAULT)
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    ap.add_argument("--greedy", action="store_true")
    ap.add_argument("--randomized-target", action="store_true")
    ap.add_argument("--primary-dir", default="0->1")
    args = ap.parse_args()

    seeds = args.seeds or EVAL_SEEDS
    rep = _run_matrix(args.outdir, seeds, DIRECTIONS, greedy=args.greedy,
                      randomized_target=args.randomized_target)
    ana = analyze(rep, primary_dir=args.primary_dir, seeds=seeds)
    rep["analysis"] = ana
    write_json_atomic(REPORT_JSON, rep)
    print(json.dumps({"gates": ana["gates"], "verdict": ana["verdict"],
                      "confirmatory_verdict": ana.get("confirmatory_verdict"),
                      "hierarchy": ana.get("hierarchy")}, indent=2, default=str))
    print(f"-> {REPORT_JSON}")


if __name__ == "__main__":
    main()

"""
Phase 14G evaluation and diagnostics.

Frozen-checkpoint evaluation under the existing observation modes, scripted
local-harvest baseline, action-matched ablation comparison, and two-agent
causal replay. Diagnostics are computed from the production step records, so
activation, eligibility and recovery are read, never reconstructed.

A policy that merely rests is not credited with discovery: Claim 1 requires
positive recovery reward actually paid by the production environment.
"""
from __future__ import annotations

import numpy as np

import phase14g_config as C
from exploration import Explorer, rest_spans, run_length_stats
from phase14_env import GAIN_EPS, HARVEST, MOVE_DELTA, REST, behaviour_metrics


# --------------------------------------------------------------------------- diagnostics
def episode_diagnostics(records, actions, p_rests=None, entropies=None) -> dict:
    """Summarise one episode's REST runs, substrate trajectory and payouts."""
    actions = [int(a) for a in actions]
    spans = rest_spans(actions, REST)
    lengths = [end - start for start, end in spans]

    activation = [float(rec["A_here"]) for rec in records]
    memory = [float(rec["M_here"]) for rec in records]
    recovery = [float(rec["recovery"]) for rec in records]
    eligible = [bool(rec.get("recovery_eligible")) for rec in records]

    eligible_steps = [t for t, flag in enumerate(eligible) if flag]
    payout_steps = [t for t, value in enumerate(recovery) if value > 0.0]
    first_payout = payout_steps[0] if payout_steps else None

    runs_reaching_eligibility = 0
    runs_with_payout = 0
    for start, end in spans:
        if any(eligible[t] for t in range(start, end)):
            runs_reaching_eligibility += 1
        if any(recovery[t] > 0.0 for t in range(start, end)):
            runs_with_payout += 1

    rest_after_payout = 0
    harvest_after_payout = 0
    if first_payout is not None:
        rest_after_payout = sum(1 for a in actions[first_payout:] if a == REST)
        harvest_after_payout = sum(1 for a in actions[first_payout:] if a == HARVEST)

    stats = run_length_stats(lengths)
    p_rests = [x for x in (p_rests or []) if x is not None]
    entropies = [x for x in (entropies or []) if x is not None]
    eligible_p_rest = []
    if p_rests and len(p_rests) == len(records):
        eligible_p_rest = [p_rests[t] for t in eligible_steps
                           if p_rests[t] is not None]

    return {
        "rest_run_lengths": lengths,
        "rest_runs": stats,
        "rest_steps": int(sum(1 for a in actions if a == REST)),
        "harvest_steps": int(sum(1 for a in actions if a == HARVEST)),
        "move_steps": int(sum(1 for a in actions if a in MOVE_DELTA)),
        "max_rest_run": int(stats["max"]),
        "qualifying_rest_runs": int(stats["qualifying_ge76"]),
        "runs_reaching_eligibility": int(runs_reaching_eligibility),
        "runs_with_recovery": int(runs_with_payout),
        "activation_max": float(max(activation)) if activation else 0.0,
        "activation_min": float(min(activation)) if activation else 0.0,
        "activation_final": float(activation[-1]) if activation else 0.0,
        "memory_max": float(max(memory)) if memory else 0.0,
        "memory_final": float(memory[-1]) if memory else 0.0,
        "eligible_steps": int(len(eligible_steps)),
        "first_eligible_step": int(eligible_steps[0]) if eligible_steps else None,
        "first_recovery_step": None if first_payout is None else int(first_payout),
        "recovery_events": int(len(payout_steps)),
        "recovery_total": float(sum(recovery)),
        "recovery_fraction_of_total": None,
        "rest_steps_after_first_recovery": int(rest_after_payout),
        "harvest_steps_after_first_recovery": int(harvest_after_payout),
        "mean_p_rest": float(np.mean(p_rests)) if p_rests else None,
        "mean_p_rest_when_eligible": (
            float(np.mean(eligible_p_rest)) if eligible_p_rest else None),
        "mean_policy_entropy": float(np.mean(entropies)) if entropies else None,
        "action_histogram": {
            str(a): int(sum(1 for x in actions if x == a)) for a in range(C.N_ACTIONS)},
    }


def episode_trace(records, actions, rewards, recovery) -> dict:
    return {
        "actions": np.asarray(actions, dtype=np.int16),
        "activation": np.asarray([float(r["A_here"]) for r in records], dtype=np.float32),
        "memory": np.asarray([float(r["M_here"]) for r in records], dtype=np.float32),
        "reward": np.asarray(rewards, dtype=np.float32),
        "recovery": np.asarray(recovery, dtype=np.float32),
        "yield": np.asarray([float(r.get("yield", 0.0)) for r in records],
                            dtype=np.float32),
        "eligible": np.asarray([bool(r.get("recovery_eligible")) for r in records]),
    }


# --------------------------------------------------------------------------- rollouts
def run_rollout(session, agents, *, geometry: str, starts, view: str = "full",
                scramble: bool = False, forced: bool = False,
                deterministic: bool = True, seed: int = 0,
                explorer_cfg=None) -> dict:
    """One episode with 1+ agents. `forced` applies the arm's exploration wrapper."""
    if forced:
        cfg = dict(explorer_cfg or {})
        explorers = [
            Explorer(sticky_p=cfg.get("sticky_p", 0.0), k=cfg.get("k", 1),
                     name=cfg.get("name", "forced"), seed=seed + i)
            for i in range(len(agents))]
    else:
        explorers = [Explorer(sticky_p=0.0, k=1, name="autonomous", seed=seed + i)
                     for i in range(len(agents))]

    session.set_view(view, bool(scramble))
    observations = session.reset(geometry, starts)
    per_agent_records = [[] for _ in agents]
    per_agent_actions = [[] for _ in agents]
    per_agent_p_rest = [[] for _ in agents]
    per_agent_entropy = [[] for _ in agents]
    per_agent_rewards = [[] for _ in agents]
    per_agent_positions = [[] for _ in agents]
    decision_steps = [[] for _ in agents]

    done = False
    for _t in range(session.max_steps):
        actions = []
        infos = []
        for i, agent in enumerate(agents):
            action, _log_prob, info = explorers[i].act(
                agent.actor, observations[i], deterministic=deterministic)
            actions.append(int(action))
            infos.append(info)
        observations, rewards, done, recs = session.step(actions)
        for i in range(len(agents)):
            per_agent_actions[i].append(int(actions[i]))
            per_agent_records[i].append(recs[i])
            per_agent_rewards[i].append(float(rewards[i]))
            per_agent_p_rest[i].append(infos[i]["p_rest"])
            per_agent_entropy[i].append(infos[i]["entropy"])
            per_agent_positions[i].append((int(recs[i]["x"]), int(recs[i]["y"])))
            if infos[i]["boundary"]:
                decision_steps[i].append(int(_t))
    if not done:
        raise AssertionError("rollout did not terminate on the production horizon")

    summaries = []
    for i in range(len(agents)):
        metrics = behaviour_metrics(per_agent_records[i])
        diagnostics = episode_diagnostics(
            per_agent_records[i], per_agent_actions[i],
            per_agent_p_rest[i], per_agent_entropy[i])
        total = float(metrics["total"])
        recovery = float(metrics["recovery"])
        diagnostics["recovery_fraction_of_total"] = (
            float(recovery / total) if total else 0.0)
        summaries.append({
            "metrics": metrics,
            "diagnostics": diagnostics,
            "actions": per_agent_actions[i],
            "positions": per_agent_positions[i],
            "trace": episode_trace(per_agent_records[i], per_agent_actions[i],
                                   per_agent_rewards[i],
                                   [r["recovery"] for r in per_agent_records[i]]),
            "forced_decisions": int(explorers[i].decisions),
            "forced_repeats": int(explorers[i].repeated),
            "view": view,
            "scramble": bool(scramble),
        })
    return {
        "agents": summaries,
        "geometry": geometry,
        "starts": [tuple(p) for p in starts],
        "forced": bool(forced),
        "deterministic": bool(deterministic),
    }


def run_local_harvest(session, *, geometry: str, starts) -> dict:
    """Scripted matched local harvest: HARVEST every step, no policy involved."""
    session.set_view("full", False)
    observations = session.reset(geometry, starts)
    records = [[] for _ in starts]
    actions = [[] for _ in starts]
    rewards = [[] for _ in starts]
    done = False
    for _t in range(session.max_steps):
        acts = [HARVEST] * len(starts)
        observations, step_rewards, done, recs = session.step(acts)
        for i in range(len(starts)):
            records[i].append(recs[i])
            actions[i].append(HARVEST)
            rewards[i].append(float(step_rewards[i]))
    if not done:
        raise AssertionError("local harvest did not terminate")
    summaries = []
    for i in range(len(starts)):
        metrics = behaviour_metrics(records[i])
        diagnostics = episode_diagnostics(records[i], actions[i])
        diagnostics["recovery_fraction_of_total"] = 0.0
        summaries.append({
            "metrics": metrics, "diagnostics": diagnostics,
            "actions": actions[i],
            "trace": episode_trace(records[i], actions[i], rewards[i],
                                   [r["recovery"] for r in records[i]]),
        })
    return {"agents": summaries, "geometry": geometry,
            "starts": [tuple(p) for p in starts], "scripted": "local_harvest"}


# --------------------------------------------------------------------------- aggregation
def aggregate_episodes(episodes) -> dict:
    """Aggregate repeated episodes of one condition."""
    metrics_keys = (
        "total", "harvest", "recovery", "survival", "degradation",
        "harvest_steps", "rest_steps", "move_steps", "eligible_steps",
        "deposit_cells", "return_recovery_steps", "recovery_on_return",
        "longest_nonmove_run",
    )
    per_episode = [ep["agents"][0] for ep in episodes]
    aggregate = {
        key: float(sum(float(ep["metrics"][key]) for ep in per_episode))
        for key in metrics_keys
    }
    all_lengths = []
    for ep in per_episode:
        all_lengths.extend(ep["diagnostics"]["rest_run_lengths"])
    stats = run_length_stats(all_lengths)
    totals = [float(ep["metrics"]["total"]) for ep in per_episode]
    recoveries = [float(ep["metrics"]["recovery"]) for ep in per_episode]
    episodes_with_recovery = sum(1 for x in recoveries if x > 0.0)
    p_rest = [ep["diagnostics"]["mean_p_rest"] for ep in per_episode
              if ep["diagnostics"]["mean_p_rest"] is not None]
    return {
        "episodes": int(len(episodes)),
        "aggregate": aggregate,
        "mean_total": float(np.mean(totals)),
        "std_total": float(np.std(totals)),
        "mean_recovery": float(np.mean(recoveries)),
        "episodes_with_recovery": int(episodes_with_recovery),
        "recovery_events": int(sum(ep["diagnostics"]["recovery_events"]
                                   for ep in per_episode)),
        "rest_runs": stats,
        "max_rest_run": int(stats["max"]),
        "qualifying_rest_runs": int(stats["qualifying_ge76"]),
        "runs_reaching_eligibility": int(sum(
            ep["diagnostics"]["runs_reaching_eligibility"] for ep in per_episode)),
        "runs_with_recovery": int(sum(
            ep["diagnostics"]["runs_with_recovery"] for ep in per_episode)),
        "mean_p_rest": float(np.mean(p_rest)) if p_rest else None,
        "diagnostics": [ep["diagnostics"] for ep in per_episode],
        "actions": [ep["actions"] for ep in per_episode],
        "traces": [ep["trace"] for ep in per_episode],
    }


def evaluate_condition(session, agents, *, geometry: str, starts,
                       view: str, scramble: bool, label: str,
                       forced: bool = False, deterministic: bool = True,
                       episodes: int = 1, seed: int = 0,
                       explorer_cfg=None) -> dict:
    rows = []
    for ep in range(int(episodes)):
        rows.append(run_rollout(
            session, agents, geometry=geometry, starts=starts, view=view,
            scramble=scramble, forced=forced, deterministic=deterministic,
            seed=seed + ep, explorer_cfg=explorer_cfg))
    summary = aggregate_episodes(rows)
    summary.update({
        "label": label, "view": view, "scramble": bool(scramble),
        "geometry": geometry, "starts": [tuple(p) for p in starts],
        "forced": bool(forced), "deterministic": bool(deterministic),
    })
    return summary


# --------------------------------------------------------------------------- claims
def matched_action_comparison(intact: dict, ablated: dict) -> dict:
    """Compare intact and ablated under identical reset conditions."""
    rows = []
    for ep_i, (a, b) in enumerate(zip(intact["actions"], ablated["actions"])):
        agreement = float(np.mean([int(x) == int(y) for x, y in zip(a, b)]))
        rows.append({"episode": ep_i, "action_agreement": agreement})
    intact_diag = intact["diagnostics"][0]
    ablated_diag = ablated["diagnostics"][0]
    return {
        "episodes": rows,
        "mean_action_agreement": float(np.mean([r["action_agreement"] for r in rows])),
        "rest_run_delta": int(intact_diag["max_rest_run"] - ablated_diag["max_rest_run"]),
        "eligibility_delta": int(
            intact_diag["eligible_steps"] - ablated_diag["eligible_steps"]),
        "recovery_delta": float(
            intact_diag["recovery_total"] - ablated_diag["recovery_total"]),
        "total_delta": float(
            intact["aggregate"]["total"] - ablated["aggregate"]["total"]),
        "note": (
            "Actions can differ because the observation differs; causal "
            "substrate dependence is supported by the recovery/eligibility "
            "loss together with the behavioural change, not by reward alone."),
    }


def judge_claims(intact: dict, zeroed: dict, local: dict,
                 recovery_floor: float = GAIN_EPS) -> dict:
    """Three independent claims plus the Phase 14G outcome class."""
    intact_recovery = float(intact["aggregate"]["recovery"])
    zeroed_recovery = float(zeroed["aggregate"]["recovery"])
    intact_total = float(intact["aggregate"]["total"])
    zeroed_total = float(zeroed["aggregate"]["total"])
    local_total = float(local["aggregate"]["total"])

    claim1 = bool(intact_recovery > recovery_floor and intact["recovery_events"] > 0)
    claim2 = bool(intact_recovery - zeroed_recovery > GAIN_EPS
                  and intact_recovery > 0.0)
    claim3 = bool(intact_total - local_total > GAIN_EPS)

    if claim1 and claim2 and claim3:
        outcome = "A"
    elif claim1 and not claim3:
        outcome = "B"
    elif claim1 and not claim2:
        outcome = "A_without_substrate_dependence"
    elif not claim1 and (intact["max_rest_run"] >= 76 or intact["rest_runs"]["max"] >= 76):
        outcome = "D"
    else:
        outcome = "E"

    return {
        "claim1_recovery_discovery": claim1,
        "claim2_substrate_dependent": claim2,
        "claim3_economic_advantage": claim3,
        "outcome_class": outcome,
        "intact_recovery": intact_recovery,
        "zeroed_recovery": zeroed_recovery,
        "intact_total": intact_total,
        "zeroed_total": zeroed_total,
        "local_total": local_total,
        "gain_over_local": float(intact_total - local_total),
        "recovery_loss_when_zeroed": float(intact_recovery - zeroed_recovery),
        "note": (
            "Claim 1 requires production recovery reward, not merely resting. "
            "Claim 2 requires that reward to fall when substrate observation "
            "is removed. Claim 3 requires a matched local-harvest advantage."),
    }


# --------------------------------------------------------------------------- two agent
def _run_replay(session, recorded_actions, *, geometry, starts, suppress) -> dict:
    observations = session.reset(geometry, starts)
    session.set_suppress(tuple(suppress))
    records = [[] for _ in starts]
    actions = [[] for _ in starts]
    rewards = [[] for _ in starts]
    positions = [[] for _ in starts]
    try:
        for t in range(session.max_steps):
            step_actions = [int(recorded_actions[i][t]) for i in range(len(starts))]
            observations, step_rewards, done, recs = session.step(step_actions)
            for i in range(len(starts)):
                records[i].append(recs[i])
                actions[i].append(step_actions[i])
                rewards[i].append(float(step_rewards[i]))
                positions[i].append((int(recs[i]["x"]), int(recs[i]["y"])))
    finally:
        session.set_suppress(())
    return {"records": records, "actions": actions, "rewards": rewards,
            "positions": positions}


def partner_causal_test(session, agents, *, geometry: str, starts,
                        seed: int = 0) -> dict:
    """Free rollout, action-matched suppressed replay, and free suppressed rollout."""
    free = run_rollout(session, agents, geometry=geometry, starts=starts,
                       view="full", scramble=False, seed=seed)
    recorded = [free["agents"][i]["actions"] for i in range(len(agents))]
    replay = _run_replay(session, recorded, geometry=geometry, starts=starts,
                         suppress=(0,))
    replay_metrics = [behaviour_metrics(replay["records"][i])
                      for i in range(len(agents))]
    # Free suppressed run: agent 0's deposition withheld but both policies act.
    observations = session.reset(geometry, starts)
    session.set_suppress((0,))
    supp_records = [[] for _ in starts]
    supp_actions = [[] for _ in starts]
    positions = [[] for _ in starts]
    try:
        done = False
        for _t in range(session.max_steps):
            acts = []
            for i, agent in enumerate(agents):
                action, _lp = agent.select_action(observations[i], deterministic=True)
                acts.append(int(action))
            observations, _rewards, done, recs = session.step(acts)
            for i in range(len(starts)):
                supp_records[i].append(recs[i])
                supp_actions[i].append(acts[i])
                positions[i].append((int(recs[i]["x"]), int(recs[i]["y"])))
    finally:
        session.set_suppress(())

    supp_metrics = [behaviour_metrics(supp_records[i]) for i in range(len(agents))]
    free_metrics = [free["agents"][i]["metrics"] for i in range(len(agents))]
    matched_gain = float(free_metrics[1]["recovery"]
                         - replay_metrics[1]["recovery"])
    free_gain = float(free_metrics[1]["recovery"] - supp_metrics[1]["recovery"])
    positions_match = bool(
        replay["positions"][0] == free["agents"][0]["positions"]
        and replay["positions"][1] == free["agents"][1]["positions"])
    return {
        "free_metrics": free_metrics,
        "matched_replay_metrics": replay_metrics,
        "free_suppressed_metrics": supp_metrics,
        "agent1_partner_gain_action_matched": matched_gain,
        "agent1_partner_gain_free_running": free_gain,
        "partner_dependence_demonstrated": bool(matched_gain > GAIN_EPS),
        "positions_match_in_matched_replay": positions_match,
        "note": (
            "Suppression withholds agent 0's deposition impulse only; movement, "
            "harvest and reward definitions are unchanged. A positive matched "
            "gain cannot be explained by agent 1's own deposits."),
    }

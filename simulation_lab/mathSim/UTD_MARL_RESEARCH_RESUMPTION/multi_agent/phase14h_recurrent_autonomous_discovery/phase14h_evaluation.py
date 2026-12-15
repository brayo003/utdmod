"""
Phase 14H autonomous evaluation.

Deterministic argmax over the recurrent actor. The LSTM state starts at zero
for every episode and is carried only within the episode. No persistence
wrapper, forced action or prescribed dwell is used. Ablations use the existing
Phase 14 / 14G observation views. The recovery gate and payout are read from
the production records.
"""
from __future__ import annotations

import numpy as np
import torch

import phase14h_config as C
from phase14_env import HARVEST, behaviour_metrics, layout_starts
from phase14h_architecture import state_to_numpy
from phase14h_trainer import episode_diagnostics, run_length_stats


# --------------------------------------------------------------------------- rollouts
def run_rollout(session, agent, *, geometry: str, starts, view: str = "full",
                scramble: bool = False, deterministic: bool = True) -> dict:
    """One autonomous episode with recurrent state reset at the start."""
    session.set_view(view, bool(scramble))
    observations = session.reset(geometry, starts)
    actor_state, critic_state = agent.initial_states()
    initial_h, initial_c = state_to_numpy(actor_state)
    initial_norm = float(np.linalg.norm(initial_h))
    if initial_norm != 0.0 or float(np.linalg.norm(initial_c)) != 0.0:
        raise AssertionError("evaluation did not start from a zero actor state")

    records = []
    actions = []
    rewards = []
    p_rests = []
    entropies = []
    positions = []
    actor_norms = []
    done = False

    for _t in range(int(session.max_steps)):
        observation = np.array(observations[0], dtype=np.float32, copy=True)
        actor_h, _actor_c = state_to_numpy(actor_state)
        actor_norms.append(float(np.linalg.norm(actor_h)))
        out = agent.act(observation, actor_state, critic_state,
                        deterministic=deterministic)
        actor_state = out["next_actor_state"]
        critic_state = out["next_critic_state"]
        observations, step_rewards, done, recs = session.step([out["action"]])
        done = bool(done)
        rec = recs[0]
        records.append(rec)
        actions.append(int(out["action"]))
        rewards.append(float(step_rewards[0]))
        p_rests.append(float(out["probs"][1]))
        entropies.append(float(out["entropy"]))
        positions.append((int(rec["x"]), int(rec["y"])))
        if done:
            break

    if not done:
        raise AssertionError("rollout did not terminate on the production horizon")

    metrics = behaviour_metrics(records)
    diagnostics = episode_diagnostics(records, actions, p_rests, entropies)
    trace = {
        "actions": np.asarray(actions, dtype=np.int16),
        "rewards": np.asarray(rewards, dtype=np.float32),
        "recovery": np.asarray([float(r["recovery"]) for r in records], dtype=np.float32),
        "activation": np.asarray([float(r["A_here"]) for r in records], dtype=np.float32),
        "memory": np.asarray([float(r["M_here"]) for r in records], dtype=np.float32),
        "eligible": np.asarray([bool(r.get("recovery_eligible")) for r in records]),
        "p_rest": np.asarray(p_rests, dtype=np.float32),
        "entropy": np.asarray(entropies, dtype=np.float32),
        "actor_h_norm": np.asarray(actor_norms, dtype=np.float32),
        "positions": np.asarray(positions, dtype=np.int16),
    }
    return {
        "metrics": metrics,
        "diagnostics": diagnostics,
        "actions": actions,
        "positions": positions,
        "trace": trace,
        "initial_hidden_l2": initial_norm,
        "final_actor_h_l2": float(np.linalg.norm(
            state_to_numpy(actor_state)[0])),
        "view": view,
        "scramble": bool(scramble),
        "deterministic": bool(deterministic),
        "external_persistence": False,
    }


def run_local_harvest(session, *, geometry: str, starts) -> dict:
    """Scripted matched local harvest: HARVEST every step, no policy."""
    session.set_view("full", False)
    observations = session.reset(geometry, starts)
    records = [[] for _ in starts]
    actions = [[] for _ in starts]
    rewards = [[] for _ in starts]
    done = False
    for _t in range(int(session.max_steps)):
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
        summaries.append({
            "metrics": metrics,
            "diagnostics": diagnostics,
            "actions": actions[i],
            "trace": {
                "actions": np.asarray(actions[i], dtype=np.int16),
                "rewards": np.asarray(rewards[i], dtype=np.float32),
                "recovery": np.asarray(
                    [float(r["recovery"]) for r in records[i]], dtype=np.float32),
            },
        })
    return {"agents": summaries, "geometry": geometry,
            "starts": [tuple(p) for p in starts], "scripted": "local_harvest"}


# --------------------------------------------------------------------------- aggregation
def aggregate_episodes(episodes) -> dict:
    metrics_keys = (
        "total", "harvest", "recovery", "survival", "degradation",
        "harvest_steps", "rest_steps", "move_steps", "eligible_steps",
        "deposit_cells", "return_recovery_steps", "recovery_on_return",
        "longest_nonmove_run",
    )
    per_episode = [ep["agents"][0] if "agents" in ep else ep for ep in episodes]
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
    initial_hidden = [float(ep.get("initial_hidden_l2", 0.0)) for ep in per_episode]
    return {
        "episodes": int(len(per_episode)),
        "aggregate": aggregate,
        "mean_total": float(np.mean(totals)),
        "std_total": float(np.std(totals)),
        "mean_recovery": float(np.mean(recoveries)),
        "episodes_with_recovery": int(episodes_with_recovery),
        "recovery_events": int(sum(ep["diagnostics"]["recovery_events"]
                                   for ep in per_episode)),
        "rest_runs": stats,
        "max_rest_run": int(stats["max"]),
        "mean_rest_run": float(stats["mean"]),
        "qualifying_rest_runs": int(stats["qualifying_ge76"]),
        "runs_reaching_eligibility": int(sum(
            ep["diagnostics"]["runs_reaching_eligibility"] for ep in per_episode)),
        "runs_with_recovery": int(sum(
            ep["diagnostics"]["runs_with_recovery"] for ep in per_episode)),
        "mean_p_rest": float(np.mean(p_rest)) if p_rest else None,
        "initial_hidden_l2": initial_hidden,
        "hidden_state_reset_at_start": bool(all(x == 0.0 for x in initial_hidden)),
        "diagnostics": [ep["diagnostics"] for ep in per_episode],
        "actions": [ep["actions"] for ep in per_episode],
        "traces": [ep["trace"] for ep in per_episode],
    }


def evaluate_condition(session, agent, *, geometry: str, starts, view: str,
                       scramble: bool, label: str, episodes: int = 1,
                       deterministic: bool = True) -> dict:
    rows = []
    for _ep in range(int(episodes)):
        rows.append(run_rollout(
            session, agent, geometry=geometry, starts=starts, view=view,
            scramble=scramble, deterministic=deterministic))
    summary = aggregate_episodes(rows)
    summary.update({
        "label": label, "view": view, "scramble": bool(scramble),
        "geometry": geometry, "starts": [tuple(p) for p in starts],
        "deterministic": bool(deterministic),
        "external_persistence": False,
    })
    return summary


def serialisable_condition(condition: dict) -> dict:
    """Drop raw per-step actions and traces from the saved evaluation record."""
    out = {k: v for k, v in condition.items() if k not in ("actions", "traces")}
    return out


# --------------------------------------------------------------------------- claims
def judge_claims(intact: dict, zeroed: dict, local: dict,
                 recovery_floor: float = C.GAIN_EPS) -> dict:
    """The pre-registered three claims. Claim 2 uses recovery, not total."""
    intact_recovery = float(intact["aggregate"]["recovery"])
    zeroed_recovery = float(zeroed["aggregate"]["recovery"])
    intact_total = float(intact["aggregate"]["total"])
    zeroed_total = float(zeroed["aggregate"]["total"])
    local_total = float(local["aggregate"]["total"])

    claim1 = bool(intact_recovery > recovery_floor and intact["recovery_events"] > 0)
    claim2 = bool(intact_recovery - zeroed_recovery > C.GAIN_EPS
                  and intact_recovery > 0.0)
    claim3 = bool(intact_total - local_total > C.GAIN_EPS)

    if claim1 and claim2 and claim3:
        outcome = "A"
    elif claim1 and not claim3:
        outcome = "B"
    elif claim1 and not claim2:
        outcome = "substrate_dependence_failed"
    elif not claim1 and (intact["max_rest_run"] >= C.QUALIFYING_REST
                         or intact["rest_runs"]["max"] >= C.QUALIFYING_REST):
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
            "Claim 2 requires that reward to fall when the substrate observation "
            "is zeroed. Claim 3 requires a matched local-harvest advantage."),
    }


# --------------------------------------------------------------------------- per seed
def evaluate_seed(session, agent, *, seed: int, geometry: str, starts,
                  held_out_geometries=(), episodes: int = 1,
                  check_determinism: bool = True) -> dict:
    conditions = {}
    for name, view, scramble in C.EVAL_CONDITIONS:
        conditions[name] = evaluate_condition(
            session, agent, geometry=geometry, starts=starts, view=view,
            scramble=scramble, label=name, episodes=episodes, deterministic=True)
    conditions["local_harvest"] = run_local_harvest(
        session, geometry=geometry, starts=starts)
    conditions["local_harvest"] = aggregate_episodes([conditions["local_harvest"]])
    conditions["local_harvest"].update({
        "label": "local_harvest", "view": "full", "scramble": False,
        "geometry": geometry, "starts": [tuple(p) for p in starts],
        "deterministic": True,
        "external_persistence": False,
    })

    claims = judge_claims(
        conditions["intact"], conditions["zeroed"], conditions["local_harvest"])

    determinism = None
    if check_determinism:
        repeat = run_rollout(
            session, agent, geometry=geometry, starts=starts, view="full",
            scramble=False, deterministic=True)
        determinism = {
            "repeat_actions_match": bool(
                list(repeat["actions"]) == list(conditions["intact"]["actions"][0])),
            "actions_first": int(len(conditions["intact"]["actions"][0])),
            "actions_repeat": int(len(repeat["actions"])),
        }

    held_out = {}
    for held_geometry in held_out_geometries:
        _layout, homes = layout_starts(held_geometry)
        held_starts = [tuple(homes[0])]
        held_out[held_geometry] = {
            "intact": evaluate_condition(
                session, agent, geometry=held_geometry, starts=held_starts,
                view="full", scramble=False, label="intact", episodes=episodes),
            "zeroed": evaluate_condition(
                session, agent, geometry=held_geometry, starts=held_starts,
                view="resource_only", scramble=False, label="zeroed",
                episodes=episodes),
            "starts": [tuple(p) for p in held_starts],
            "note": "Held-out layout, reported separately from the primary judgement.",
        }

    record = {
        "seed": int(seed),
        "geometry": geometry,
        "starts": [tuple(p) for p in starts],
        "deterministic": True,
        "external_persistence": False,
        "conditions": {
            name: serialisable_condition(condition)
            for name, condition in conditions.items()
        },
        "claims": claims,
        "determinism": determinism,
        "held_out": {
            name: {
                "intact": serialisable_condition(value["intact"]),
                "zeroed": serialisable_condition(value["zeroed"]),
                "starts": value["starts"],
                "note": value["note"],
            }
            for name, value in held_out.items()
        },
        "flags": {
            "wrapper_absent": True,
            "deterministic_argmax": True,
            "hidden_state_reset_at_start": bool(
                conditions["intact"]["hidden_state_reset_at_start"]),
            "initial_hidden_l2": conditions["intact"]["initial_hidden_l2"],
            "action_histogram_intact": conditions["intact"]["diagnostics"][0][
                "action_histogram"],
            "intact_max_rest_run": int(conditions["intact"]["max_rest_run"]),
            "intact_qualifying_rest_runs": int(
                conditions["intact"]["qualifying_rest_runs"]),
            "intact_runs_reaching_eligibility": int(
                conditions["intact"]["runs_reaching_eligibility"]),
        },
    }
    return record


# --------------------------------------------------------------------------- campaign
def campaign_claims(seed_records) -> dict:
    """Aggregate claims. Claim 1 requires every seed to show real recovery."""
    intact_recoveries = [float(r["claims"]["intact_recovery"]) for r in seed_records]
    zeroed_recoveries = [float(r["claims"]["zeroed_recovery"]) for r in seed_records]
    intact_totals = [float(r["claims"]["intact_total"]) for r in seed_records]
    local_totals = [float(r["claims"]["local_total"]) for r in seed_records]
    per_seed_events = [
        int(r["conditions"]["intact"]["recovery_events"]) for r in seed_records]

    claim1 = bool(
        float(np.mean(intact_recoveries)) > C.GAIN_EPS
        and all(events > 0 for events in per_seed_events)
        and all(value > C.GAIN_EPS for value in intact_recoveries))
    claim2 = bool(
        float(np.mean(intact_recoveries)) - float(np.mean(zeroed_recoveries)) > C.GAIN_EPS
        and float(np.mean(intact_recoveries)) > 0.0)
    claim3 = bool(
        float(np.mean(intact_totals)) - float(np.mean(local_totals)) > C.GAIN_EPS)

    if claim1 and claim2 and claim3:
        outcome = "A"
    elif claim1 and not claim3:
        outcome = "B"
    elif claim1 and not claim2:
        outcome = "substrate_dependence_failed"
    elif not claim1 and any(
            int(r["conditions"]["intact"]["max_rest_run"]) >= C.QUALIFYING_REST
            for r in seed_records):
        outcome = "D"
    else:
        outcome = "E"

    return {
        "claim1_recovery_discovery": claim1,
        "claim2_substrate_dependent": claim2,
        "claim3_economic_advantage": claim3,
        "outcome_class": outcome,
        "mean_intact_recovery": float(np.mean(intact_recoveries)),
        "mean_zeroed_recovery": float(np.mean(zeroed_recoveries)),
        "mean_intact_total": float(np.mean(intact_totals)),
        "mean_local_total": float(np.mean(local_totals)),
        "mean_gain_over_local": float(
            np.mean(intact_totals) - np.mean(local_totals)),
        "intact_recovery_per_seed": intact_recoveries,
        "zeroed_recovery_per_seed": zeroed_recoveries,
        "intact_total_per_seed": intact_totals,
        "local_total_per_seed": local_totals,
        "recovery_events_per_seed": per_seed_events,
        "claim1_every_seed_recovery": bool(
            all(value > C.GAIN_EPS for value in intact_recoveries)),
        "claim1_every_seed_event": bool(
            all(events > 0 for events in per_seed_events)),
    }

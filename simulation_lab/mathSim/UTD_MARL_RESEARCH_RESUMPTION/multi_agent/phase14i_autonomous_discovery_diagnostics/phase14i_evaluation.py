"""
Phase 14I — Evaluation.

Deterministic autonomous evaluation of trained policies. No exploration
assistance, no sticky wrapper. Hidden state reset at episode start.
Implements the three-part judge and all five evaluation conditions.
"""
from __future__ import annotations

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import numpy as np
import torch

import phase14i_config as C
from phase14_env import HARVEST, REST, GAIN_EPS, ProductionSession, behaviour_metrics
from phase14h_architecture import RecurrentPPOAgent, state_to_numpy, numpy_to_state


# ------------------------------------------------------------------ JSON
class _Encoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer,)): return int(obj)
        if isinstance(obj, (np.floating,)): return float(obj)
        if isinstance(obj, np.ndarray): return obj.tolist()
        if isinstance(obj, np.bool_): return bool(obj)
        return super().default(obj)


# ------------------------------------------------------------------ REST-run helpers (local, no Explorer import)
def rest_spans(actions):
    spans, start = [], None
    for t, a in enumerate(actions):
        if int(a) == REST:
            if start is None:
                start = t
        elif start is not None:
            spans.append((start, t))
            start = None
    if start is not None:
        spans.append((start, len(actions)))
    return spans


def run_length_stats(lengths):
    lengths = [int(x) for x in lengths if int(x) > 0]
    if not lengths:
        return {"count": 0, "max": 0, "mean": 0.0, "qualifying_ge76": 0,
                "histogram": {lb: 0 for lb, _, _ in C.REST_BINS}}
    hist = {lb: 0 for lb, _, _ in C.REST_BINS}
    for ln in lengths:
        for lb, lo, hi in C.REST_BINS:
            if lo <= ln <= hi:
                hist[lb] += 1
                break
    return {"count": len(lengths), "max": int(max(lengths)),
            "mean": float(np.mean(lengths)),
            "qualifying_ge76": int(sum(1 for x in lengths if x >= C.QUALIFYING_REST)),
            "histogram": hist}


def episode_diagnostics(records, actions, p_rests=None, entropies=None) -> dict:
    """Standalone episode diagnostics — does not import exploration.py."""
    spans = rest_spans(actions)
    lengths = [e - s for s, e in spans]
    stats = run_length_stats(lengths)
    recovery_vals = [float(r.get("recovery", 0.0)) for r in records]
    eligible = [bool(r.get("recovery_eligible", False)) for r in records]
    eligible_steps = [t for t, e in enumerate(eligible) if e]
    payout_steps = [t for t, v in enumerate(recovery_vals) if v > 0.0]
    p_rests_clean = [x for x in (p_rests or []) if x is not None]

    runs_eligible = sum(
        1 for s, e in spans if any(eligible[t] for t in range(s, e))
    )
    return {
        "rest_steps": int(sum(1 for a in actions if int(a) == REST)),
        "harvest_steps": int(sum(1 for a in actions if int(a) == HARVEST)),
        "max_rest_run": int(stats["max"]),
        "mean_rest_run": float(stats["mean"]),
        "qualifying_rest_runs": int(stats["qualifying_ge76"]),
        "rest_run_histogram": stats["histogram"],
        "recovery_events": int(len(payout_steps)),
        "recovery_total": float(sum(recovery_vals)),
        "eligible_steps": int(len(eligible_steps)),
        "runs_reaching_eligibility": int(runs_eligible),
        "first_eligible_step": int(eligible_steps[0]) if eligible_steps else None,
        "first_recovery_step": int(payout_steps[0]) if payout_steps else None,
        "mean_p_rest": float(np.mean(p_rests_clean)) if p_rests_clean else None,
    }


# ------------------------------------------------------------------ single rollout
def run_rollout(session, agent: RecurrentPPOAgent, *,
                geometry: str, starts, view: str, scramble: bool,
                seed: int = 0, deterministic: bool = True) -> dict:
    """
    Run one autonomous episode. No wrapper, no forced actions.
    Hidden state reset to zero at episode start and carried within episode.
    """
    session.set_view(view, bool(scramble))
    obs_arr = session.reset(geometry, starts)
    obs = np.array(obs_arr[0], dtype=np.float32)

    actor_state, critic_state = agent.initial_states()

    # Assert initial state is exactly zero
    ah_np, ac_np = state_to_numpy(actor_state)
    h_norm_initial = float(np.linalg.norm(ah_np))
    assert h_norm_initial < 1e-9, (
        f"Initial actor hidden state is not zero (norm={h_norm_initial})")

    records, actions, rewards = [], [], []
    p_rests = []
    h_norms = []

    done = False
    for _ in range(C.STEPS):
        result = agent.act(obs, actor_state, critic_state,
                           deterministic=deterministic)
        action = int(result["action"])
        p_rest = float(result["probs"][REST])

        next_obs_arr, step_rewards, done, recs = session.step([action])
        rec = recs[0]
        reward = float(step_rewards[0])

        records.append(rec)
        actions.append(action)
        rewards.append(reward)
        p_rests.append(p_rest)
        h_norms.append(float(np.linalg.norm(state_to_numpy(actor_state)[0])))

        actor_state = result["next_actor_state"]
        critic_state = result["next_critic_state"]
        obs = np.array(next_obs_arr[0], dtype=np.float32)
        if done:
            break

    metrics = behaviour_metrics(records)
    diag = episode_diagnostics(records, actions, p_rests)

    return {
        "metrics": metrics,
        "diagnostics": diag,
        "total": float(metrics["total"]),
        "recovery": float(metrics["recovery"]),
        "recovery_events": int(diag["recovery_events"]),
        "max_rest_run": int(diag["max_rest_run"]),
        "qualifying_rest_runs": int(diag["qualifying_rest_runs"]),
        "eligible_steps": int(diag["eligible_steps"]),
        "actions": [int(a) for a in actions],
        "initial_h_was_zero": bool(h_norm_initial < 1e-9),
        "wrapper_absent": True,  # enforced by design; no Explorer import in this file
        "h_norm_initial": float(h_norm_initial),
        "h_norm_final": float(h_norms[-1]) if h_norms else 0.0,
        "mean_p_rest": float(np.mean(p_rests)) if p_rests else None,
    }


# ------------------------------------------------------------------ duration rollout
def run_rollout_duration(session, actor, *, geometry: str, starts,
                         view: str, scramble: bool, seed: int = 0,
                         deterministic: bool = True) -> dict:
    """Deterministic/argmax rollout of a B2 duration policy.

    Both the action and the duration are policy decisions; evaluation uses
    argmax for each. No exploration, no wrapper, hidden state reset to zero.
    """
    session.set_view(view, bool(scramble))
    obs = np.array(session.reset(geometry, starts)[0], dtype=np.float32)
    actor_state = actor.initial_state(1, "cpu")
    ah_np, _ac_np = state_to_numpy(actor_state)
    h_norm_initial = float(np.linalg.norm(ah_np))
    assert h_norm_initial < 1e-9, (
        f"Initial actor hidden state is not zero (norm={h_norm_initial})")

    records, actions, rewards, p_rests, durations = [], [], [], [], []
    done = False
    while len(actions) < C.STEPS and not done:
        obs_t = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
        with torch.no_grad():
            a_logits, d_logits, next_actor = actor(obs_t, actor_state)
            a_probs = torch.softmax(a_logits, dim=-1).view(-1)
            d_probs = torch.softmax(d_logits, dim=-1).view(-1)
            if deterministic:
                action = int(torch.argmax(a_probs).item())
                dur_idx = int(torch.argmax(d_probs).item())
            else:
                action = int(torch.multinomial(a_probs, 1).item())
                dur_idx = int(torch.multinomial(d_probs, 1).item())
            p_rest = float(a_probs[REST].item())
            duration = int(C.B2_DURATIONS[dur_idx])
        durations.append(duration)
        for _ in range(duration):
            if len(actions) >= C.STEPS or done:
                break
            next_obs_arr, step_rewards, done, recs = session.step([action])
            records.append(recs[0])
            actions.append(action)
            rewards.append(float(step_rewards[0]))
            p_rests.append(p_rest)
            obs = np.array(next_obs_arr[0], dtype=np.float32)
        actor_state = next_actor

    metrics = behaviour_metrics(records)
    diag = episode_diagnostics(records, actions, p_rests)
    return {
        "policy_type": "duration_argmax" if deterministic else "duration_sample",
        "metrics": metrics,
        "diagnostics": diag,
        "total": float(metrics["total"]),
        "recovery": float(metrics["recovery"]),
        "recovery_events": int(diag["recovery_events"]),
        "max_rest_run": int(diag["max_rest_run"]),
        "qualifying_rest_runs": int(diag["qualifying_rest_runs"]),
        "eligible_steps": int(diag["eligible_steps"]),
        "actions": [int(a) for a in actions],
        "durations": [int(d) for d in durations],
        "initial_h_was_zero": True,
        "wrapper_absent": True,
        "h_norm_initial": float(h_norm_initial),
        "mean_p_rest": float(np.mean(p_rests)) if p_rests else None,
    }


# ------------------------------------------------------------------ local harvest
def run_local_harvest(session, *, geometry: str, starts) -> float:
    session.set_view("full", False)
    obs_arr = session.reset(geometry, starts)
    total = 0.0
    done = False
    for _ in range(C.STEPS):
        _, rewards, done, _ = session.step([HARVEST])
        total += float(rewards[0])
        if done:
            break
    return float(total)


# ------------------------------------------------------------------ three-part judge
def judge_claims(intact: dict, zeroed: dict, local_total: float) -> dict:
    intact_recovery = float(intact["recovery"])
    zeroed_recovery = float(zeroed["recovery"])
    intact_total = float(intact["total"])

    claim1 = bool(intact_recovery > GAIN_EPS and intact["recovery_events"] > 0)
    claim2 = bool(claim1 and (intact_recovery - zeroed_recovery) > GAIN_EPS)
    claim3 = bool(intact_total - local_total > GAIN_EPS)

    if claim1 and claim2 and claim3:
        outcome = "A"
    elif claim1 and not claim3:
        outcome = "B"
    elif claim1 and claim2 and not claim3:
        outcome = "B"
    elif not claim1 and intact["max_rest_run"] >= C.QUALIFYING_REST:
        outcome = "D"
    else:
        outcome = "E"

    return {
        "claim1_recovery_discovery": bool(claim1),
        "claim2_substrate_dependent": bool(claim2),
        "claim3_economic_advantage": bool(claim3),
        "outcome_class": outcome,
        "intact_recovery": float(intact_recovery),
        "zeroed_recovery": float(zeroed_recovery),
        "intact_total": float(intact_total),
        "local_total": float(local_total),
        "gain_over_local": float(intact_total - local_total),
        "recovery_loss_when_zeroed": float(intact_recovery - zeroed_recovery),
    }


# ------------------------------------------------------------------ per-seed evaluation
def evaluate_seed(session, agent: RecurrentPPOAgent, *,
                  seed: int, geometry: str, starts) -> dict:
    """Run all 4 substrate conditions + local harvest. Apply three-part judge."""
    condition_results = {}
    for label, view, scramble in C.EVAL_CONDITIONS:
        result = run_rollout(session, agent,
                             geometry=geometry, starts=starts,
                             view=view, scramble=scramble,
                             seed=seed, deterministic=True)
        condition_results[label] = result

    local_total = run_local_harvest(session, geometry=geometry, starts=starts)
    condition_results["local_harvest"] = {
        "total": local_total, "recovery": 0.0, "recovery_events": 0}

    claims = judge_claims(condition_results["intact"],
                          condition_results["zeroed"],
                          local_total)

    # Held-out layouts
    held_out = {}
    for geom in C.HELD_OUT_GEOMETRIES:
        ho = run_rollout(session, agent,
                         geometry=geom, starts=starts,
                         view="full", scramble=False,
                         seed=seed, deterministic=True)
        held_out[geom] = ho

    return {
        "seed": int(seed),
        "conditions": condition_results,
        "local_total": float(local_total),
        "claims": claims,
        "held_out": held_out,
        "intact_total": float(condition_results["intact"]["total"]),
        "intact_recovery": float(condition_results["intact"]["recovery"]),
        "outcome_class": claims["outcome_class"],
    }


# ------------------------------------------------------------------ multi-seed evaluation
def evaluate_seed_duration(session, actor, *, seed: int,
                           geometry: str, starts) -> dict:
    """Equivalent of evaluate_seed for a B2 duration policy."""
    condition_results = {}
    for label, view, scramble in C.EVAL_CONDITIONS:
        condition_results[label] = run_rollout_duration(
            session, actor, geometry=geometry, starts=starts,
            view=view, scramble=scramble, seed=seed, deterministic=True)

    local_total = run_local_harvest(session, geometry=geometry, starts=starts)
    condition_results["local_harvest"] = {
        "total": local_total, "recovery": 0.0, "recovery_events": 0}

    claims = judge_claims(condition_results["intact"],
                          condition_results["zeroed"],
                          local_total)

    held_out = {}
    for geom in C.HELD_OUT_GEOMETRIES:
        held_out[geom] = run_rollout_duration(
            session, actor, geometry=geom, starts=starts,
            view="full", scramble=False, seed=seed, deterministic=True)

    return {
        "seed": int(seed),
        "policy_type": "duration_argmax",
        "conditions": condition_results,
        "local_total": float(local_total),
        "claims": claims,
        "held_out": held_out,
        "intact_total": float(condition_results["intact"]["total"]),
        "intact_recovery": float(condition_results["intact"]["recovery"]),
        "outcome_class": claims["outcome_class"],
    }


def evaluate_all_seeds(session, checkpoints: dict, *,
                       seeds=None, geometry: str = None,
                       starts=None, results_dir: str) -> dict:
    """
    Load each checkpoint, run evaluate_seed, aggregate results.
    checkpoints: {seed: path_to_checkpoint}
    """
    if seeds is None:
        seeds = list(checkpoints.keys())
    if geometry is None:
        geometry = C.TRAIN_GEOMETRY
    if starts is None:
        starts = C.TRAIN_START
    os.makedirs(results_dir, exist_ok=True)

    seed_results = {}
    for seed in seeds:
        cp_path = checkpoints.get(int(seed)) or checkpoints.get(str(seed))
        if cp_path is None or not os.path.isfile(cp_path):
            print(f"[Eval] seed {seed}: checkpoint not found at {cp_path}", flush=True)
            continue

        # Load agent: standard recurrent actor or B2 duration actor.
        ckpt = torch.load(cp_path, map_location="cpu", weights_only=False)
        if "actor" in ckpt and "actor_state_dict" not in ckpt:
            from phase14i_sequence_generation import DurationActor
            actor = DurationActor(C.OBS_DIM, C.HIDDEN_DIM, C.N_ACTIONS,
                                  C.B2_N_DURATIONS)
            actor.load_state_dict(ckpt["actor"])
            actor.eval()
            result = evaluate_seed_duration(
                session, actor, seed=seed, geometry=geometry, starts=starts)
        else:
            from phase14h_architecture import LSTMActor, LSTMCritic
            actor = LSTMActor(C.OBS_DIM, C.HIDDEN_DIM, C.N_ACTIONS)
            critic = LSTMCritic(C.OBS_DIM, C.HIDDEN_DIM)
            agent = RecurrentPPOAgent(actor, critic,
                                      lr=C.LEARNING_RATE, gamma=C.GAMMA, lam=C.LAM,
                                      clip_epsilon=C.CLIP_EPSILON,
                                      entropy_coeff=C.ENTROPY_COEFF,
                                      value_loss_weight=C.VALUE_LOSS_WEIGHT,
                                      grad_clip=C.GRAD_CLIP, device="cpu")
            agent.load_checkpoint(cp_path, restore_rng=False)
            result = evaluate_seed(session, agent,
                                   seed=seed, geometry=geometry, starts=starts)
        out_path = os.path.join(results_dir, f"eval_seed{seed}.json")
        with open(out_path, "w") as f:
            json.dump(result, f, cls=_Encoder, indent=2)

        seed_results[int(seed)] = result
        print(
            f"[Eval] seed {seed}: total={result['intact_total']:.3f} "
            f"recovery={result['intact_recovery']:.3f} "
            f"outcome={result['outcome_class']}",
            flush=True)

    if not seed_results:
        return {"seeds": list(seeds), "seed_results": {}, "aggregate": None}

    intact_totals = [r["intact_total"] for r in seed_results.values()]
    recoveries = [r["intact_recovery"] for r in seed_results.values()]
    outcomes = [r["outcome_class"] for r in seed_results.values()]
    zeroed_recoveries = [
        r["conditions"]["zeroed"]["recovery"] for r in seed_results.values()]
    local_totals = [r["local_total"] for r in seed_results.values()]
    gains = [r["intact_total"] - r["local_total"]
             for r in seed_results.values()]
    substrate_gaps = [r["intact_recovery"] - r["conditions"]["zeroed"]["recovery"]
                      for r in seed_results.values()]

    aggregate = {
        "seeds": [int(s) for s in seed_results],
        "mean_intact_total": float(np.mean(intact_totals)),
        "mean_intact_recovery": float(np.mean(recoveries)),
        "mean_zeroed_recovery": float(np.mean(zeroed_recoveries)),
        "mean_local_total": float(np.mean(local_totals)),
        "mean_gain_over_local": float(np.mean(gains)),
        "mean_substrate_dependence_gap": float(np.mean(substrate_gaps)),
        "outcomes": outcomes,
        "any_success": any(o == "A" for o in outcomes),
        "intact_totals_per_seed": intact_totals,
        "recoveries_per_seed": recoveries,
        "zeroed_recoveries_per_seed": zeroed_recoveries,
        "local_totals_per_seed": local_totals,
        "gains_per_seed": gains,
        "substrate_gaps_per_seed": substrate_gaps,
    }
    agg_path = os.path.join(results_dir, "eval_aggregate.json")
    with open(agg_path, "w") as f:
        json.dump(aggregate, f, cls=_Encoder, indent=2)

    return {"seeds": list(seeds), "seed_results": seed_results,
            "aggregate": aggregate}

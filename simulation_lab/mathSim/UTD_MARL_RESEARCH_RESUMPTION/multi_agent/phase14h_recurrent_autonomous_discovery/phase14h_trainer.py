"""
Phase 14H recurrent trainer.

One complete episode is collected per update. The actor and critic LSTM states
start at zero, are carried within the episode, and are never carried into the
next episode. Actions are sampled directly from the actor's categorical
distribution; there is no persistence wrapper and no forced schedule.

The PPO update replays each episode from the stored initial state in temporal
order. Old log probabilities are the sampling policy's log probabilities.
"""
from __future__ import annotations

import os
import random

import numpy as np
import torch

import phase14h_config as C
from phase14_env import HARVEST, MOVE_DELTA, REST, behaviour_metrics
from phase14h_architecture import (
    LSTMActor,
    LSTMCritic,
    RecurrentPPOAgent,
    SequentialRolloutBuffer,
    numpy_to_state,
    replay_logits,
    state_to_numpy,
)
from torch.distributions import Categorical


# --------------------------------------------------------------------------- rest runs
def rest_spans(actions, rest_action: int = REST):
    """Maximal runs of REST, as half-open (start, end) spans."""
    spans = []
    start = None
    for t, action in enumerate(actions):
        if int(action) == int(rest_action):
            if start is None:
                start = t
        elif start is not None:
            spans.append((start, t))
            start = None
    if start is not None:
        spans.append((start, len(actions)))
    return spans


def run_length_stats(lengths) -> dict:
    lengths = [int(x) for x in lengths if int(x) > 0]
    if not lengths:
        return {
            "count": 0, "max": 0, "mean": 0.0, "median": 0.0,
            "histogram": {label: 0 for label, _lo, _hi in C.REST_BINS},
            "qualifying_ge76": 0,
        }
    hist = {label: 0 for label, _lo, _hi in C.REST_BINS}
    for length in lengths:
        for label, lo, hi in C.REST_BINS:
            if lo <= length <= hi:
                hist[label] += 1
                break
    return {
        "count": int(len(lengths)),
        "max": int(max(lengths)),
        "mean": float(np.mean(lengths)),
        "median": float(np.median(lengths)),
        "histogram": hist,
        "qualifying_ge76": int(sum(1 for x in lengths if x >= C.QUALIFYING_REST)),
    }


def episode_diagnostics(records, actions, p_rests=None, entropies=None) -> dict:
    """Behaviour and production-gate summary for one episode.

    Recovery eligibility is read from the environment record. It is never
    reconstructed from a simplified gate.
    """
    actions = [int(a) for a in actions]
    spans = rest_spans(actions)
    lengths = [end - start for start, end in spans]

    activation = [float(rec["A_here"]) for rec in records]
    memory = [float(rec["M_here"]) for rec in records]
    recovery = [float(rec["recovery"]) for rec in records]
    eligible = [bool(rec.get("recovery_eligible")) for rec in records]

    eligible_steps = [t for t, flag in enumerate(eligible) if flag]
    payout_steps = [t for t, value in enumerate(recovery) if value > 0.0]
    first_payout = payout_steps[0] if payout_steps else None

    runs_reaching_eligibility = 0
    runs_with_recovery = 0
    for start, end in spans:
        if any(eligible[t] for t in range(start, end)):
            runs_reaching_eligibility += 1
        if any(recovery[t] > 0.0 for t in range(start, end)):
            runs_with_recovery += 1

    stats = run_length_stats(lengths)
    p_rests = [x for x in (p_rests or []) if x is not None]
    entropies = [x for x in (entropies or []) if x is not None]

    return {
        "rest_run_lengths": lengths,
        "rest_runs": stats,
        "rest_steps": int(sum(1 for a in actions if a == REST)),
        "harvest_steps": int(sum(1 for a in actions if a == HARVEST)),
        "move_steps": int(sum(1 for a in actions if a in MOVE_DELTA)),
        "max_rest_run": int(stats["max"]),
        "mean_rest_run": float(stats["mean"]),
        "qualifying_rest_runs": int(stats["qualifying_ge76"]),
        "runs_reaching_eligibility": int(runs_reaching_eligibility),
        "runs_with_recovery": int(runs_with_recovery),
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
        "mean_p_rest": float(np.mean(p_rests)) if p_rests else None,
        "mean_policy_entropy": float(np.mean(entropies)) if entropies else None,
        "action_histogram": {
            str(a): int(sum(1 for x in actions if x == a))
            for a in range(C.N_ACTIONS)
        },
    }


def _episode_metrics(records) -> dict:
    return behaviour_metrics(records)


# --------------------------------------------------------------------------- agent
def make_agent(*, seed: int, device: str = "cpu") -> RecurrentPPOAgent:
    torch.manual_seed(int(seed))
    np.random.seed(int(seed))
    random.seed(int(seed))
    actor = LSTMActor(
        observation_dim=C.OBS_DIM, hidden_dim=C.HIDDEN_DIM, n_actions=C.N_ACTIONS)
    critic = LSTMCritic(observation_dim=C.OBS_DIM, hidden_dim=C.HIDDEN_DIM)
    return RecurrentPPOAgent(
        actor=actor, critic=critic, lr=C.LEARNING_RATE, gamma=C.GAMMA, lam=C.LAM,
        clip_epsilon=C.CLIP_EPSILON, entropy_coeff=C.ENTROPY_COEFF,
        value_loss_weight=C.VALUE_LOSS_WEIGHT, grad_clip=C.GRAD_CLIP, device=device,
    )


# --------------------------------------------------------------------------- collection
def collect_episode(session, agent: RecurrentPPOAgent, buffer: SequentialRolloutBuffer,
                    *, geometry: str, starts, episode_id: int = 0) -> dict:
    """Roll one complete episode. Store pre-step recurrent states and temporal order."""
    observations = session.reset(geometry, starts)
    horizon = int(session.max_steps)
    actor_state, critic_state = agent.initial_states()
    buffer.start_episode(int(episode_id))

    records = []
    actions = []
    rewards = []
    p_rests = []
    entropies = []
    probs_history = []
    positions = []
    actor_h_norms = []
    critic_h_norms = []
    done = False

    for t in range(horizon):
        observation = np.array(observations[0], dtype=np.float32, copy=True)
        # Pre-step recurrent state, exactly what produced this action.
        actor_h, actor_c = state_to_numpy(actor_state)
        critic_h, critic_c = state_to_numpy(critic_state)
        actor_h_norms.append(float(np.linalg.norm(actor_h)))
        critic_h_norms.append(float(np.linalg.norm(critic_h)))

        out = agent.act(observation, actor_state, critic_state, deterministic=False)
        observations, step_rewards, done, recs = session.step([out["action"]])
        done = bool(done)
        time_limit = bool(done and t == horizon - 1)

        buffer.add(
            observation=observation,
            action=out["action"],
            log_prob=out["log_prob"],
            reward=float(step_rewards[0]),
            value=out["value"],
            done=done,
            truncated=False,
            time_limit=time_limit,
            actor_h=actor_h,
            actor_c=actor_c,
            critic_h=critic_h,
            critic_c=critic_c,
        )

        actor_state = out["next_actor_state"]
        critic_state = out["next_critic_state"]
        rec = recs[0]
        records.append(rec)
        actions.append(int(out["action"]))
        rewards.append(float(step_rewards[0]))
        p_rests.append(float(out["probs"][1]))
        entropies.append(float(out["entropy"]))
        probs_history.append(out["probs"])
        positions.append((int(rec["x"]), int(rec["y"])))
        if done:
            break

    if not done or len(actions) != horizon:
        raise AssertionError(
            f"episode length {len(actions)} done={done}; expected a full {horizon}-step episode")

    episode = buffer.end_episode()
    if not bool(episode["episode_starts"][0]) or bool(episode["episode_starts"][1:].any()):
        raise AssertionError("episode-start marker is not exactly the first step")
    if not bool(np.all(episode["actor_h"][0] == 0.0)) or not bool(np.all(episode["actor_c"][0] == 0.0)):
        raise AssertionError("actor state did not start at zero")
    if not bool(np.all(episode["critic_h"][0] == 0.0)) or not bool(np.all(episode["critic_c"][0] == 0.0)):
        raise AssertionError("critic state did not start at zero")
    if not bool(episode["time_limits"][-1]):
        raise AssertionError("horizon step was not marked as a time limit")

    trace = {
        "actions": np.asarray(actions, dtype=np.int16),
        "rewards": np.asarray(rewards, dtype=np.float32),
        "recovery": np.asarray([float(r["recovery"]) for r in records], dtype=np.float32),
        "activation": np.asarray([float(r["A_here"]) for r in records], dtype=np.float32),
        "memory": np.asarray([float(r["M_here"]) for r in records], dtype=np.float32),
        "eligible": np.asarray([bool(r.get("recovery_eligible")) for r in records]),
        "p_rest": np.asarray(p_rests, dtype=np.float32),
        "entropy": np.asarray(entropies, dtype=np.float32),
        "actor_h_norm": np.asarray(actor_h_norms, dtype=np.float32),
        "critic_h_norm": np.asarray(critic_h_norms, dtype=np.float32),
        "positions": np.asarray(positions, dtype=np.int16),
        "probs": np.asarray(probs_history, dtype=np.float32),
    }
    return {
        "episode": episode,
        "records": records,
        "actions": actions,
        "rewards": rewards,
        "p_rests": p_rests,
        "entropies": entropies,
        "probs": probs_history,
        "positions": positions,
        "trace": trace,
    }


# --------------------------------------------------------------------------- diagnostics
def _hidden_diagnostics(episode) -> dict:
    actor_h = np.asarray(episode["actor_h"], dtype=np.float64)
    actor_c = np.asarray(episode["actor_c"], dtype=np.float64)
    critic_h = np.asarray(episode["critic_h"], dtype=np.float64)
    critic_c = np.asarray(episode["critic_c"], dtype=np.float64)

    a_norms = np.linalg.norm(actor_h, axis=1)
    c_norms = np.linalg.norm(critic_h, axis=1)
    a_changes = np.linalg.norm(np.diff(actor_h, axis=0), axis=1) if len(actor_h) > 1 else np.array([0.0])
    c_changes = np.linalg.norm(np.diff(critic_h, axis=0), axis=1) if len(critic_h) > 1 else np.array([0.0])

    def _pick(values):
        return {
            "first": float(values[0]),
            "middle": float(values[len(values) // 2]),
            "last": float(values[-1]),
        }

    return {
        "mean_actor_h_l2": float(a_norms.mean()),
        "mean_critic_h_l2": float(c_norms.mean()),
        "actor_h_l2": _pick(a_norms),
        "critic_h_l2": _pick(c_norms),
        "actor_h_norm_variance": float(np.var(a_norms)),
        "critic_h_norm_variance": float(np.var(c_norms)),
        "actor_h_variance_over_time": float(np.mean(np.var(actor_h, axis=0))),
        "critic_h_variance_over_time": float(np.mean(np.var(critic_h, axis=0))),
        "actor_c_variance_over_time": float(np.mean(np.var(actor_c, axis=0))),
        "critic_c_variance_over_time": float(np.mean(np.var(critic_c, axis=0))),
        "mean_actor_h_step_change": float(a_changes.mean()),
        "mean_critic_h_step_change": float(c_changes.mean()),
        "initial_actor_state_zero": bool(
            np.all(actor_h[0] == 0.0) and np.all(actor_c[0] == 0.0)),
        "initial_critic_state_zero": bool(
            np.all(critic_h[0] == 0.0) and np.all(critic_c[0] == 0.0)),
    }


def _explained_variance(returns, values):
    returns = np.asarray(returns, dtype=np.float64)
    values = np.asarray(values, dtype=np.float64)
    var = float(np.var(returns))
    if var <= 0.0:
        return None
    return float(1.0 - np.var(returns - values) / var)


def policy_diagnostics(agent: RecurrentPPOAgent, episode) -> dict:
    """Metrics under the updated policy, replayed in temporal order."""
    device = agent.device
    observations = torch.as_tensor(episode["observations"], dtype=torch.float32, device=device)
    actions = torch.as_tensor(episode["actions"], dtype=torch.long, device=device)
    old_log_probs = torch.as_tensor(episode["log_probs"], dtype=torch.float32, device=device)
    actor_state = numpy_to_state(
        episode["actor_h"][0], episode["actor_c"][0], batch=1, device=device)
    critic_state = numpy_to_state(
        episode["critic_h"][0], episode["critic_c"][0], batch=1, device=device)
    with torch.no_grad():
        logits, _ = replay_logits(agent.actor, observations, actor_state)
        dist = Categorical(logits=logits)
        new_log_probs = dist.log_prob(actions)
        probs = dist.probs
        entropy = dist.entropy()
        values, _ = replay_logits(agent.critic, observations, critic_state, value=True)
    ratios = torch.exp(new_log_probs - old_log_probs)
    return {
        "policy_entropy": float(entropy.mean().item()),
        "mean_p_rest": float(probs[:, REST].mean().item()),
        "mean_action_probs": [float(x) for x in probs.mean(dim=0).cpu().numpy()],
        "approx_kl_post": float(torch.mean(old_log_probs - new_log_probs).item()),
        "clip_fraction_post": float(
            (torch.abs(ratios - 1.0) > agent.clip_epsilon).float().mean().item()),
        "explained_variance_post": _explained_variance(
            episode["returns"], values.reshape(-1).cpu().numpy()),
    }


def _mean_or_none(values):
    values = [float(x) for x in values]
    return float(np.mean(values)) if values else None


# --------------------------------------------------------------------------- training
def train(session, agent: RecurrentPPOAgent, *, updates: int, geometry: str, starts,
          checkpoint_dir: str, checkpoint_every: int = C.CHECKPOINT_EVERY,
          epochs: int = C.PPO_EPOCHS, seed: int = 0) -> dict:
    history = []
    episode_rows = []
    traces = []
    checkpoints = {}
    interventions = []
    intervention_applied = False

    os.makedirs(checkpoint_dir, exist_ok=True)

    for update_index in range(int(updates)):
        buffer = SequentialRolloutBuffer(
            C.OBS_DIM, C.N_ACTIONS, C.HIDDEN_DIM, gamma=agent.gamma, lam=agent.lam)
        collected = collect_episode(
            session, agent, buffer, geometry=geometry, starts=starts,
            episode_id=update_index)
        episode = collected["episode"]
        metrics = _episode_metrics(collected["records"])
        diag = episode_diagnostics(
            collected["records"], collected["actions"],
            collected["p_rests"], collected["entropies"])

        stats = agent.update(buffer, epochs=int(epochs))

        actions = episode["actions"]
        advantages = episode["advantages"]
        rest_mask = actions == REST
        non_rest_mask = ~rest_mask
        mean_adv_rest = (
            float(advantages[rest_mask].mean()) if int(rest_mask.sum()) else None)
        mean_adv_non_rest = (
            float(advantages[non_rest_mask].mean()) if int(non_rest_mask.sum()) else None)

        policy = policy_diagnostics(agent, episode)
        hidden = _hidden_diagnostics(episode)
        explained = _explained_variance(episode["returns"], episode["values"])

        row = {
            "update": int(update_index + 1),
            "seed": int(seed),
            "mean_return": float(metrics["total"]),
            "total_reward": float(metrics["total"]),
            "mean_recovery": float(metrics["recovery"]),
            "recovery_reward": float(metrics["recovery"]),
            "recovery_events": int(diag["recovery_events"]),
            "rest_steps": int(diag["rest_steps"]),
            "harvest_steps": int(diag["harvest_steps"]),
            "move_steps": int(diag["move_steps"]),
            "mean_p_rest": diag["mean_p_rest"],
            "max_rest_run": int(diag["max_rest_run"]),
            "mean_rest_run": float(diag["mean_rest_run"]),
            "rest_run_lengths": diag["rest_run_lengths"],
            "rest_run_histogram": diag["rest_runs"]["histogram"],
            "qualifying_rest_runs": int(diag["qualifying_rest_runs"]),
            "runs_reaching_eligibility": int(diag["runs_reaching_eligibility"]),
            "eligible_steps": int(diag["eligible_steps"]),
            "runs_with_recovery": int(diag["runs_with_recovery"]),
            "mean_advantage_rest": mean_adv_rest,
            "mean_advantage_non_rest": mean_adv_non_rest,
            "rest_advantage_count": int(rest_mask.sum()),
            "non_rest_advantage_count": int(non_rest_mask.sum()),
            "entropy_coeff": float(agent.entropy_coeff),
            "actor_loss": float(stats["actor_loss"]),
            "critic_loss": float(stats["critic_loss"]),
            "entropy": float(stats["entropy"]),
            "policy_entropy": float(policy["policy_entropy"]),
            "approx_kl": float(stats["approx_kl"]),
            "approx_kl_post": float(policy["approx_kl_post"]),
            "clip_fraction": float(stats["clip_fraction"]) if stats["clip_fraction"] is not None else None,
            "clip_fraction_post": float(policy["clip_fraction_post"]),
            "ratio_abs_max": float(stats["ratio_abs_max"]),
            "actor_grad_norm": float(stats["actor_grad_norm"]),
            "critic_grad_norm": float(stats["critic_grad_norm"]),
            "explained_variance": explained,
            "explained_variance_post": policy["explained_variance_post"],
            "mean_action_probs": policy["mean_action_probs"],
            "advantage_mean_raw": float(stats["advantage_mean_raw"]),
            "advantage_std_raw": float(stats["advantage_std_raw"]),
            "reconstruction_max_log_prob_error": float(
                stats["reconstruction"]["max_log_prob_error"]),
            "reconstruction_max_value_error": float(
                stats["reconstruction"]["max_value_error"]),
            "hidden_state": hidden,
            "transitions": int(len(actions)),
            "time_limit_final_step": bool(episode["time_limits"][-1]),
        }
        for key, value in row.items():
            if isinstance(value, float) and not np.isfinite(value):
                raise AssertionError(f"non-finite history value {key}={value}")
        history.append(row)
        episode_rows.append({
            "update": int(update_index + 1),
            "metrics": metrics,
            "diagnostics": diag,
        })
        traces.append(collected["trace"])

        # Explicit, logged entropy intervention. It applies from the next update.
        if (not intervention_applied
                and int(update_index + 1) <= int(C.ENTROPY_INTERVENTION_BY_UPDATE)
                and row["mean_p_rest"] is not None
                and float(row["mean_p_rest"]) >= float(C.ENTROPY_INTERVENTION_THRESHOLD)):
            previous = float(agent.entropy_coeff)
            agent.entropy_coeff = float(C.ENTROPY_INTERVENTION_VALUE)
            intervention_applied = True
            interventions.append({
                "trigger_update": int(update_index + 1),
                "previous_coefficient": previous,
                "new_coefficient": float(agent.entropy_coeff),
                "trigger_mean_p_rest": float(row["mean_p_rest"]),
                "reason": (
                    "mean policy P(REST) reached the pre-registered 0.9 collapse "
                    "threshold by update 10; entropy coefficient raised once"),
                "applies_from_update": int(update_index + 2),
            })

        print(
            f"  seed {seed} update {row['update']}/{updates} "
            f"return {row['mean_return']:.2f} rec {row['mean_recovery']:.3f} "
            f"ev {row['recovery_events']} rest {row['rest_steps']} "
            f"maxrun {row['max_rest_run']} qual {row['qualifying_rest_runs']} "
            f"pREST {row['mean_p_rest']:.3f} ent {row['policy_entropy']:.3f} "
            f"advREST {row['mean_advantage_rest']} "
            f"recon {row['reconstruction_max_log_prob_error']:.2e}",
            flush=True)

        step = int(update_index + 1)
        if step % int(checkpoint_every) == 0 or step == int(updates):
            path = os.path.join(checkpoint_dir, f"update_{step:03d}.pt")
            agent.save_checkpoint(path, training_config=_training_config(seed, updates))
            checkpoints[f"update_{step:03d}"] = path

    final_path = os.path.join(checkpoint_dir, "update_final.pt")
    agent.save_checkpoint(final_path, training_config=_training_config(seed, updates))
    checkpoints["final"] = final_path

    return {
        "history": history,
        "episodes": episode_rows,
        "traces": traces,
        "checkpoints": checkpoints,
        "interventions": interventions,
    }


def _training_config(seed: int, updates: int) -> dict:
    return {
        "seed": int(seed),
        "updates": int(updates),
        "episode_horizon": int(C.STEPS),
        "observation_dim": int(C.OBS_DIM),
        "n_actions": int(C.N_ACTIONS),
        "hidden_dim": int(C.HIDDEN_DIM),
        "lstm_layers": int(C.LSTM_LAYERS),
        "gamma": float(C.GAMMA),
        "lam": float(C.LAM),
        "learning_rate": float(C.LEARNING_RATE),
        "clip_epsilon": float(C.CLIP_EPSILON),
        "entropy_coeff_initial": float(C.ENTROPY_COEFF),
        "value_loss_weight": float(C.VALUE_LOSS_WEIGHT),
        "grad_clip": float(C.GRAD_CLIP),
        "ppo_epochs": int(C.PPO_EPOCHS),
        "episodes_per_update": int(C.EPISODES_PER_UPDATE),
        "sequence_mode": C.SEQUENCE_MODE,
        "external_persistence": bool(C.EXTERNAL_PERSISTENCE),
    }


def save_seed_traces(path: str, traces) -> str:
    """Save compact per-update traces without storing the full recurrent state."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    arrays = {}
    for index, trace in enumerate(traces):
        for key in ("actions", "rewards", "recovery", "activation", "memory",
                    "eligible", "p_rest", "entropy", "actor_h_norm", "critic_h_norm"):
            arrays[f"u{index + 1:03d}_{key}"] = trace[key]
    np.savez_compressed(path, **arrays)
    return path

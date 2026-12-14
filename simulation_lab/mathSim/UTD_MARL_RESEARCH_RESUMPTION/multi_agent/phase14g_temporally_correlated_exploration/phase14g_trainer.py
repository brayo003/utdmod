"""
Phase 14G trainer.

The production environment, reward, observations, actor and critic are
unchanged. Only two things vary between arms:

  * the action-selection wrapper (sticky / k-step persistence), and
  * the PPO entropy coefficient schedule.

`Explorer.act` is the only persistence clock. This trainer calls it once per
environment step and opens a PPO transition only on a decision boundary.
For k=1 and sticky_p=0 the actor-sample then critic order matches Phase 14,
and the stored log-probability is log pi. For k>1 the PPO problem is the
decision epoch: segment reward is gamma-discounted inside the segment and GAE
uses gamma_eff = gamma^k, which is valid because every non-terminal segment
has length k. The last decision is marked done, so no truncation path is used.
"""
from __future__ import annotations

import os

import numpy as np
import torch

import ppo_trainer as P14T
from exploration import Explorer, entropy_schedule, segment_discounted_reward
from phase14g_config import N_ACTIONS, OBS_DIM
from ppo_architecture_repaired import RolloutBuffer


def make_agent(*, seed, gamma, lam, entropy_coeff=0.01):
    agent = P14T.make_agent(obs_dim=OBS_DIM, n_actions=N_ACTIONS,
                            gamma=gamma, lam=lam, seed=seed)
    agent.entropy_coeff = float(entropy_coeff)
    return agent


def _value(agent, observation) -> float:
    with torch.no_grad():
        value = agent.critic(observation).reshape(-1)[0]
    return float(value.item())


def _close_decision(open_decision, segment, *, k: int, gamma: float):
    if open_decision is None:
        return None
    if int(k) == 1:
        reward = float(segment[0])
    else:
        reward = segment_discounted_reward(segment, gamma)
    closed = dict(open_decision)
    closed["reward"] = float(reward)
    closed["segment_rewards"] = list(segment)
    closed["segment_length"] = int(len(segment))
    return closed


def _assert_segment_lengths(episodes, k: int) -> None:
    """Non-terminal segments are exactly k. A short tail is terminal only."""
    k = int(k)
    for episode in episodes:
        lengths = [int(step["segment_length"]) for step in episode]
        if not lengths or sum(lengths) <= 0:
            raise AssertionError("empty decision episode")
        if k == 1:
            if any(length != 1 for length in lengths):
                raise AssertionError(f"k=1 produced segment lengths {lengths[:8]}")
            continue
        if any(length != k for length in lengths[:-1]) or not (1 <= lengths[-1] <= k):
            raise AssertionError(
                f"k={k} segment lengths {lengths[:12]}...; "
                "persistence must be applied once per environment step")


def collect_episode(session, agent, explorer: Explorer, *, geometry, starts):
    """Collect one episode. One `act` call per environment step.

    A PPO transition opens only when `info['boundary']` is true. The next
    k-1 environment steps append reward to that open transition.
    """
    observations = session.reset(geometry, starts)
    horizon = session.max_steps
    k = int(explorer.k)
    decisions = []
    records = []
    actions = []
    rewards = []
    p_rests = []
    entropies = []
    positions = []
    open_decision = None
    segment = []
    step = 0
    done = False

    while step < horizon:
        observation = np.array(observations[0], dtype=np.float32, copy=True)
        action, log_prob, info = explorer.act(
            agent.actor, observation, deterministic=False)
        if info["boundary"]:
            closed = _close_decision(
                open_decision, segment, k=k, gamma=agent.gamma)
            if closed is not None:
                decisions.append(closed)
            value = _value(agent, observation)
            open_decision = {
                "observation": observation,
                "action": int(action),
                "log_prob": float(log_prob),
                "policy_log_prob": float(info["policy_log_prob"]),
                "value": float(value),
                "policy_selected": bool(info["policy_selected"]),
                "repeated": bool(info["repeated"]),
            }
            segment = []
        observations, step_rewards, done, recs = session.step([int(action)])
        segment.append(float(step_rewards[0]))
        rec = recs[0]
        records.append(rec)
        actions.append(int(action))
        rewards.append(float(step_rewards[0]))
        p_rests.append(info["p_rest"])
        entropies.append(info["entropy"])
        positions.append((int(rec["x"]), int(rec["y"])))
        step += 1
        if done:
            break

    closed = _close_decision(open_decision, segment, k=k, gamma=agent.gamma)
    if closed is not None:
        decisions.append(closed)

    if not done or len(records) != horizon:
        raise AssertionError(
            f"episode length {len(records)} done={done}; expected {horizon}")
    _assert_segment_lengths([decisions], k)
    if len(decisions) != explorer.decisions:
        raise AssertionError(
            f"{len(decisions)} PPO decisions but explorer counted {explorer.decisions}")
    if sum(step["segment_length"] for step in decisions) != horizon:
        raise AssertionError("decision segments do not cover the episode")
    trace = {
        "actions": np.asarray(actions, dtype=np.int16),
        "activation": np.asarray([float(r["A_here"]) for r in records], dtype=np.float32),
        "memory": np.asarray([float(r["M_here"]) for r in records], dtype=np.float32),
        "reward": np.asarray(rewards, dtype=np.float32),
        "recovery": np.asarray([float(r["recovery"]) for r in records], dtype=np.float32),
        "eligible": np.asarray([bool(r.get("recovery_eligible")) for r in records]),
    }
    return decisions, records, actions, rewards, p_rests, entropies, positions, trace


def _update(agent, episodes, k: int, epochs: int) -> dict:
    _assert_segment_lengths(episodes, k)
    if k == 1:
        return P14T.update_from_episodes(agent, episodes, epochs=epochs)
    n_transitions = sum(len(ep) for ep in episodes)
    buffer = RolloutBuffer(
        OBS_DIM, N_ACTIONS, n_transitions,
        gamma=float(agent.gamma) ** int(k), lam=float(agent.lam), estimator="gae")
    for episode in episodes:
        last = len(episode) - 1
        for t, step in enumerate(episode):
            buffer.add(
                step["observation"], step["action"], step["log_prob"],
                step["reward"], step["value"], done=(t == last), truncated=False)
    stored, _full = buffer.get_storage_info()
    if stored != buffer.buffer_size:
        raise AssertionError("decision-level rollout buffer is not exactly full")
    before = P14T.parameter_vector(agent.actor).clone()
    stats = agent.update(buffer, epochs=int(epochs),
                         mini_batch_size=P14T._batch_size(n_transitions))
    if stats is None:
        raise AssertionError("PPO update did not run")
    for key, value in stats.items():
        if not np.isfinite(value):
            raise AssertionError(f"non-finite PPO statistic {key}={value}")
    after = P14T.parameter_vector(agent.actor)
    stats = dict(stats)
    stats["actor_weight_delta"] = float(torch.max(torch.abs(after - before)).item())
    stats["transitions"] = int(n_transitions)
    stats["mini_batch_size"] = int(P14T._batch_size(n_transitions))
    agent.total_steps += int(n_transitions)
    return stats


def _policy_diagnostics(agent, episodes, gamma_eff: float) -> dict:
    """Post-update clip fraction, entropy, p(REST), explained variance."""
    observations = np.concatenate([np.stack([s["observation"] for s in ep]) for ep in episodes])
    actions = np.concatenate([[s["action"] for s in ep] for ep in episodes])
    old_log_probs = np.concatenate([[s["log_prob"] for s in ep] for ep in episodes])
    values = np.concatenate([[s["value"] for s in ep] for ep in episodes])

    returns = []
    for episode in episodes:
        running = 0.0
        out = [0.0] * len(episode)
        for t in reversed(range(len(episode))):
            running = float(episode[t]["reward"]) + gamma_eff * running
            out[t] = running
        returns.extend(out)
    returns = np.asarray(returns, dtype=np.float64)
    values = values.astype(np.float64)
    var_returns = float(np.var(returns))
    explained = float(1.0 - np.var(returns - values) / var_returns) if var_returns > 0 else 0.0

    with torch.no_grad():
        logits = agent.actor(torch.tensor(observations, dtype=torch.float32))
        dist = torch.distributions.Categorical(logits=logits)
        new_log_probs = dist.log_prob(torch.tensor(actions, dtype=torch.long))
        probs = dist.probs
        entropy = float(dist.entropy().mean().item())
        p_rest = float(probs[:, 1].mean().item())
    ratios = torch.exp(new_log_probs - torch.tensor(old_log_probs, dtype=torch.float32))
    clip_fraction = float((torch.abs(ratios - 1.0) > agent.clip_epsilon).float().mean().item())
    advantage = returns - values
    return {
        "policy_entropy": entropy,
        "mean_p_rest": p_rest,
        "clip_fraction": clip_fraction,
        "explained_variance": explained,
        "advantage_mean": float(np.mean(advantage)),
        "advantage_std": float(np.std(advantage)),
        "value_mae": float(np.mean(np.abs(returns - values))),
        "return_mean": float(np.mean(returns)),
    }


def _checkpoint(agent, directory, name) -> str:
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, name)
    P14T.save_agent(agent, path)
    return path


def train(session, agent, cfg: dict, *, updates: int, episodes_per_update: int,
          geometry: str, starts, checkpoint_dir: str,
          checkpoint_every: int = 8, seed: int = 0, epochs: int = 4) -> dict:
    """Train one policy under an exploration arm."""
    explorer = Explorer(sticky_p=cfg.get("sticky_p", 0.0), k=cfg.get("k", 1),
                        name=cfg.get("name", "arm"), seed=seed)
    k = int(cfg.get("k", 1))
    gamma_eff = float(agent.gamma) ** k
    history = []
    episode_rows = []
    traces = []
    checkpoints = {}

    for update_index in range(int(updates)):
        agent.entropy_coeff = entropy_schedule(cfg, update_index)
        decisions = []
        episode_totals = []
        episode_recoveries = []
        update_diag = []
        for _ep in range(int(episodes_per_update)):
            explorer.reset()
            (episode, records, actions, rewards, p_rests, entropies,
             positions, trace) = collect_episode(
                session, agent, explorer, geometry=geometry, starts=starts)
            decisions.append(episode)
            metrics = _episode_metrics(records)
            diag = _episode_diag(records, actions, p_rests, entropies)
            episode_totals.append(metrics["total"])
            episode_recoveries.append(metrics["recovery"])
            episode_rows.append({
                "update": int(update_index + 1),
                "metrics": metrics,
                "diagnostics": diag,
                "forced_decisions": int(explorer.decisions),
                "forced_repeats": int(explorer.repeated),
            })
            update_diag.append(diag)
            traces.append(trace)

        stats = _update(agent, decisions, k, epochs)
        policy = _policy_diagnostics(agent, decisions, gamma_eff)
        row = {
            "update": int(update_index + 1),
            "mean_return": float(np.mean(episode_totals)),
            "mean_recovery": float(np.mean(episode_recoveries)),
            "max_recovery": float(max(episode_recoveries)),
            "rest_steps": int(sum(d["rest_steps"] for d in update_diag)),
            "harvest_steps": int(sum(d["harvest_steps"] for d in update_diag)),
            "move_steps": int(sum(d["move_steps"] for d in update_diag)),
            "eligible_steps": int(sum(d["eligible_steps"] for d in update_diag)),
            "max_rest_run": int(max(d["max_rest_run"] for d in update_diag)),
            "qualifying_rest_runs": int(sum(d["qualifying_rest_runs"] for d in update_diag)),
            "runs_reaching_eligibility": int(sum(
                d["runs_reaching_eligibility"] for d in update_diag)),
            "runs_with_recovery": int(sum(d["runs_with_recovery"] for d in update_diag)),
            "recovery_events": int(sum(d["recovery_events"] for d in update_diag)),
            "mean_p_rest": float(np.mean([d["mean_p_rest"] for d in update_diag
                                          if d["mean_p_rest"] is not None])),
            "entropy_coeff": float(agent.entropy_coeff),
            "actor_loss": stats["actor_loss"],
            "critic_loss": stats["critic_loss"],
            "approx_kl": stats["approx_kl"],
            "transitions": int(stats["transitions"]),
            "decisions": int(sum(len(ep) for ep in decisions)),
            "actor_weight_delta": float(stats["actor_weight_delta"]),
        }
        row.update(policy)
        for key, value in row.items():
            if isinstance(value, float) and not np.isfinite(value):
                raise AssertionError(f"non-finite history value {key}={value}")
        history.append(row)
        print(
            f"  update {row['update']}/{updates} return {row['mean_return']:.2f} "
            f"recovery {row['mean_recovery']:.2f} rest {row['rest_steps']} "
            f"maxrun {row['max_rest_run']} qual {row['qualifying_rest_runs']} "
            f"ent {row['policy_entropy']:.3f} pREST {row['mean_p_rest']:.3f}",
            flush=True)
        step = int(update_index + 1)
        if step % int(checkpoint_every) == 0 or step == int(updates):
            checkpoints[f"update_{step:03d}"] = _checkpoint(
                agent, checkpoint_dir, f"update_{step:03d}.pt")
    checkpoints["final"] = _checkpoint(agent, checkpoint_dir, "update_final.pt")
    return {
        "history": history,
        "episodes": episode_rows,
        "traces": traces,
        "checkpoints": checkpoints,
    }


def train_pair(session, agents, cfgs, *, updates: int, episodes_per_update: int,
               geometry: str, starts, checkpoint_dir: str,
               checkpoint_every: int = 8, seed: int = 0, epochs: int = 4) -> dict:
    """Two independent policies on one environment. No sharing, no messages."""
    histories = [[] for _ in agents]
    episode_rows = [[] for _ in agents]
    traces = [[] for _ in agents]
    checkpoints = [dict() for _ in agents]
    explorers = [
        Explorer(sticky_p=cfgs[i].get("sticky_p", 0.0), k=cfgs[i].get("k", 1),
                 name=f"agent{i}", seed=seed + 1000 * i)
        for i in range(len(agents))]
    gammas_eff = [float(agent.gamma) ** int(cfgs[i].get("k", 1))
                  for i, agent in enumerate(agents)]

    for update_index in range(int(updates)):
        for i, agent in enumerate(agents):
            agent.entropy_coeff = entropy_schedule(cfgs[i], update_index)
        decisions = [[] for _ in agents]
        totals = [[] for _ in agents]
        recoveries = [[] for _ in agents]
        diag = [[] for _ in agents]
        for _ep in range(int(episodes_per_update)):
            observations = session.reset(geometry, starts)
            records = [[] for _ in agents]
            actions = [[] for _ in agents]
            rewards = [[] for _ in agents]
            p_rests = [[] for _ in agents]
            entropies = [[] for _ in agents]
            decisions_ep = [[] for _ in agents]
            positions = [[] for _ in agents]
            open_decision = [None for _ in agents]
            segments = [[] for _ in agents]
            for explorer_i in explorers:
                explorer_i.reset()

            def close_agent(index, agent):
                closed = _close_decision(
                    open_decision[index], segments[index],
                    k=int(cfgs[index].get("k", 1)), gamma=agent.gamma)
                if closed is not None:
                    decisions_ep[index].append(closed)
                open_decision[index] = None
                segments[index] = []

            done = False
            step = 0
            while step < session.max_steps:
                step_actions = []
                infos = []
                for i, agent in enumerate(agents):
                    obs = np.array(observations[i], dtype=np.float32, copy=True)
                    action, log_prob, info = explorers[i].act(
                        agent.actor, obs, deterministic=False)
                    if info["boundary"]:
                        close_agent(i, agent)
                        value = _value(agent, obs)
                        open_decision[i] = {
                            "observation": obs,
                            "action": int(action),
                            "log_prob": float(log_prob),
                            "policy_log_prob": float(info["policy_log_prob"]),
                            "value": float(value),
                            "policy_selected": bool(info["policy_selected"]),
                            "repeated": bool(info["repeated"]),
                        }
                        segments[i] = []
                    step_actions.append(int(action))
                    infos.append(info)
                observations, step_rewards, done, recs = session.step(step_actions)
                step += 1
                for i in range(len(agents)):
                    records[i].append(recs[i])
                    actions[i].append(int(step_actions[i]))
                    rewards[i].append(float(step_rewards[i]))
                    segments[i].append(float(step_rewards[i]))
                    p_rests[i].append(infos[i]["p_rest"])
                    entropies[i].append(infos[i]["entropy"])
                    positions[i].append((int(recs[i]["x"]), int(recs[i]["y"])))
                if done:
                    break
            if not done:
                raise AssertionError("two-agent episode did not terminate")
            for i, agent in enumerate(agents):
                close_agent(i, agent)
                _assert_segment_lengths(
                    [decisions_ep[i]], int(cfgs[i].get("k", 1)))
                if sum(row["segment_length"] for row in decisions_ep[i]) != step:
                    raise AssertionError("two-agent segments do not cover the episode")
            for i in range(len(agents)):
                decisions[i].append(decisions_ep[i])
                m = _episode_metrics(records[i])
                d = _episode_diag(records[i], actions[i], p_rests[i], entropies[i])
                totals[i].append(m["total"])
                recoveries[i].append(m["recovery"])
                diag[i].append(d)
                episode_rows[i].append({
                    "update": int(update_index + 1), "metrics": m,
                    "diagnostics": d,
                    "forced_decisions": int(explorers[i].decisions),
                    "forced_repeats": int(explorers[i].repeated),
                })
                traces[i].append({
                    "actions": np.asarray(actions[i], dtype=np.int16),
                    "activation": np.asarray([float(r["A_here"]) for r in records[i]],
                                             dtype=np.float32),
                    "memory": np.asarray([float(r["M_here"]) for r in records[i]],
                                         dtype=np.float32),
                    "reward": np.asarray(rewards[i], dtype=np.float32),
                    "recovery": np.asarray([float(r["recovery"]) for r in records[i]],
                                           dtype=np.float32),
                    "eligible": np.asarray([bool(r.get("recovery_eligible"))
                                            for r in records[i]]),
                })

        for i, agent in enumerate(agents):
            stats = _update(agent, decisions[i], int(cfgs[i].get("k", 1)), epochs)
            policy = _policy_diagnostics(agent, decisions[i], gammas_eff[i])
            row = {
                "update": int(update_index + 1), "agent": int(i),
                "mean_return": float(np.mean(totals[i])),
                "mean_recovery": float(np.mean(recoveries[i])),
                "max_recovery": float(max(recoveries[i])),
                "rest_steps": int(sum(d["rest_steps"] for d in diag[i])),
                "harvest_steps": int(sum(d["harvest_steps"] for d in diag[i])),
                "move_steps": int(sum(d["move_steps"] for d in diag[i])),
                "eligible_steps": int(sum(d["eligible_steps"] for d in diag[i])),
                "max_rest_run": int(max(d["max_rest_run"] for d in diag[i])),
                "qualifying_rest_runs": int(sum(d["qualifying_rest_runs"] for d in diag[i])),
                "runs_reaching_eligibility": int(sum(
                    d["runs_reaching_eligibility"] for d in diag[i])),
                "runs_with_recovery": int(sum(d["runs_with_recovery"] for d in diag[i])),
                "recovery_events": int(sum(d["recovery_events"] for d in diag[i])),
                "mean_p_rest": float(np.mean([d["mean_p_rest"] for d in diag[i]
                                              if d["mean_p_rest"] is not None])),
                "entropy_coeff": float(agent.entropy_coeff),
                "actor_loss": stats["actor_loss"],
                "critic_loss": stats["critic_loss"],
                "approx_kl": stats["approx_kl"],
                "transitions": int(stats["transitions"]),
                "actor_weight_delta": float(stats["actor_weight_delta"]),
            }
            row.update(policy)
            histories[i].append(row)
            print(f"  agent {i} update {row['update']}/{updates} "
                  f"return {row['mean_return']:.2f} recovery {row['mean_recovery']:.2f} "
                  f"maxrun {row['max_rest_run']} qual {row['qualifying_rest_runs']}",
                  flush=True)
        step_idx = int(update_index + 1)
        if step_idx % int(checkpoint_every) == 0 or step_idx == int(updates):
            for i, agent in enumerate(agents):
                checkpoints[i][f"update_{step_idx:03d}"] = _checkpoint(
                    agent, checkpoint_dir, f"agent{i}_update_{step_idx:03d}.pt")
    for i, agent in enumerate(agents):
        checkpoints[i]["final"] = _checkpoint(
            agent, checkpoint_dir, f"agent{i}_update_final.pt")
    return {
        "histories": histories,
        "episodes": episode_rows,
        "traces": traces,
        "checkpoints": checkpoints,
    }


# --------------------------------------------------------------------------- metrics
def _episode_metrics(records) -> dict:
    from phase14_env import behaviour_metrics
    return behaviour_metrics(records)


def _episode_diag(records, actions, p_rests, entropies) -> dict:
    from phase14g_evaluation import episode_diagnostics
    diag = episode_diagnostics(records, actions, p_rests, entropies)
    return diag

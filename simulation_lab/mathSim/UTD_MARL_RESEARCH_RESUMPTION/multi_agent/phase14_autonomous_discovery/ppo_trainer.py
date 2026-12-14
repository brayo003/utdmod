"""
Decentralized PPO on whatever session the caller supplies.

The repaired actor and critic are used as they are. Each update is one or more
complete episodes, and the last step of every episode is marked done. The
critic receives the same observation as the actor. There is no centralised
map, no partner hidden state, and no reward other than the session's reward.
"""
from __future__ import annotations

import os

import numpy as np
import torch

from ppo_architecture_repaired import PPOAgent, PPOCritic, PPODiscreteActor, RolloutBuffer


def make_agent(*, obs_dim: int, n_actions: int, gamma: float, lam: float,
               seed=None, hidden: int = 64, lr: float = 3e-4) -> PPOAgent:
    """Build an actor-critic. `seed=None` leaves the process RNG untouched."""
    if seed is not None:
        torch.manual_seed(int(seed))
        np.random.seed(int(seed))
    actor = PPODiscreteActor(observation_dim=obs_dim, hidden_dim=hidden, n_actions=n_actions)
    critic = PPOCritic(observation_dim=obs_dim, hidden_dim=hidden)
    agent = PPOAgent(
        actor=actor, critic=critic, lr=lr, gamma=float(gamma), lam=float(lam),
        clip_epsilon=0.2, entropy_coeff=0.01, value_coeff=0.5, grad_clip=0.5,
    )
    agent.advantage_estimator = "gae"
    return agent


def _value(agent: PPOAgent, observation) -> float:
    with torch.no_grad():
        value = agent.critic(observation).reshape(-1)[0]
    return float(value.item())


def parameter_vector(module) -> torch.Tensor:
    return torch.cat([p.detach().reshape(-1).cpu() for p in module.parameters()])


def collect_episode(session, agents, geometry: str, starts, deterministic: bool = False):
    """Roll one episode. `agents` is a list of PPOAgents, one per environment agent."""
    observations = session.reset(geometry, starts)
    horizon = session.max_steps
    per_agent = [[] for _ in agents]
    records = [[] for _ in agents]
    done = False
    for _t in range(horizon):
        actions = []
        packed = []
        for i, agent in enumerate(agents):
            action, log_prob = agent.select_action(observations[i], deterministic=deterministic)
            value = _value(agent, observations[i])
            actions.append(int(action))
            packed.append((np.array(observations[i], copy=True), int(action), float(log_prob), float(value)))
        observations, rewards, done, recs = session.step(actions)
        for i in range(len(agents)):
            obs_i, action_i, log_prob_i, value_i = packed[i]
            per_agent[i].append({
                "observation": obs_i,
                "action": action_i,
                "log_prob": log_prob_i,
                "value": value_i,
                "reward": float(rewards[i]),
            })
            records[i].append(recs[i])
    if not done or len(per_agent[0]) != horizon:
        raise AssertionError(
            f"episode length {len(per_agent[0])} done={done}; expected a full {horizon}-step episode")
    return per_agent, records


def _batch_size(n_transitions: int, preferred: int = 64) -> int:
    """Largest batch at or below `preferred` that divides the rollout, so the repaired update uses every step."""
    cap = min(int(preferred), int(n_transitions))
    for size in range(cap, 0, -1):
        if n_transitions % size == 0:
            return size
    return n_transitions


def update_from_episodes(agent: PPOAgent, episodes, *, epochs: int = 4) -> dict:
    """Fill a buffer exactly, then call the repaired PPO update."""
    if not episodes:
        raise ValueError("no episodes")
    obs_dim = int(episodes[0][0]["observation"].shape[0])
    n_transitions = sum(len(ep) for ep in episodes)
    buffer = RolloutBuffer(
        obs_dim, 6, n_transitions,
        gamma=float(agent.gamma), lam=float(agent.lam), estimator="gae",
    )
    for episode in episodes:
        last = len(episode) - 1
        for t, step in enumerate(episode):
            buffer.add(
                step["observation"], step["action"], step["log_prob"], step["reward"],
                step["value"], done=(t == last), truncated=False,
            )
    stored, _full = buffer.get_storage_info()
    if stored != buffer.buffer_size:
        raise AssertionError(
            "refusing a partial rollout: the repaired advantage loop reads the whole buffer")
    before = parameter_vector(agent.actor).clone()
    stats = agent.update(buffer, epochs=int(epochs), mini_batch_size=_batch_size(n_transitions))
    if stats is None:
        raise AssertionError("PPO update did not run")
    for key, value in stats.items():
        if not np.isfinite(value):
            raise AssertionError(f"non-finite PPO statistic {key}={value}")
    after = parameter_vector(agent.actor)
    stats = dict(stats)
    stats["actor_weight_delta"] = float(torch.max(torch.abs(after - before)).item())
    stats["transitions"] = int(n_transitions)
    stats["mini_batch_size"] = int(_batch_size(n_transitions))
    agent.total_steps += int(n_transitions)
    return stats


def train(session, agent: PPOAgent, *, updates: int, episodes_per_update: int,
          geometry: str, starts, epochs: int = 4, checkpoint_dir=None) -> dict:
    """Independent single-policy training. The session is reset, not rebuilt, each episode."""
    history = []
    first_actor = None
    checkpoints = {}
    for update_index in range(int(updates)):
        episodes = []
        totals = []
        recoveries = []
        for _ep in range(int(episodes_per_update)):
            per_agent, records = collect_episode(session, [agent], geometry, starts, deterministic=False)
            episodes.append(per_agent[0])
            totals.append(float(sum(step["reward"] for step in per_agent[0])))
            recoveries.append(float(sum(rec["recovery"] for rec in records[0])))
        stats = update_from_episodes(agent, episodes, epochs=epochs)
        row = {
            "update": int(update_index + 1),
            "mean_return": float(np.mean(totals)),
            "mean_recovery": float(np.mean(recoveries)),
            "actor_loss": stats["actor_loss"],
            "critic_loss": stats["critic_loss"],
            "entropy": stats["entropy"],
            "approx_kl": stats["approx_kl"],
            "actor_weight_delta": stats["actor_weight_delta"],
            "transitions": stats["transitions"],
        }
        history.append(row)
        if first_actor is None:
            first_actor = {k: v.detach().cpu().clone() for k, v in agent.actor.state_dict().items()}
            if checkpoint_dir is not None:
                path = os.path.join(checkpoint_dir, "update_001.pt")
                save_agent(agent, path)
                checkpoints["after_first"] = path
        print(
            f"  update {row['update']}/{updates} return {row['mean_return']:.3f} "
            f"recovery {row['mean_recovery']:.3f} entropy {row['entropy']:.3f} "
            f"weight_delta {row['actor_weight_delta']:.3e}",
            flush=True,
        )
    if checkpoint_dir is not None:
        path = os.path.join(checkpoint_dir, "update_final.pt")
        save_agent(agent, path)
        checkpoints["final"] = path
    return {"history": history, "actor_after_first_update": first_actor,
            "checkpoints": checkpoints}


def train_pair(session, agents, *, updates: int, episodes_per_update: int,
               geometry: str, starts, epochs: int = 4, checkpoint_dir=None) -> dict:
    """Two independent policies sharing one environment. No parameter sharing, no message."""
    if len(agents) != 2:
        raise ValueError("train_pair expects exactly two agents")
    history = [[] for _ in agents]
    checkpoints = [dict() for _ in agents]
    for update_index in range(int(updates)):
        per_agent = [[] for _ in agents]
        totals = [[] for _ in agents]
        recoveries = [[] for _ in agents]
        for _ep in range(int(episodes_per_update)):
            episodes, records = collect_episode(session, agents, geometry, starts, deterministic=False)
            for i in range(len(agents)):
                per_agent[i].append(episodes[i])
                totals[i].append(float(sum(step["reward"] for step in episodes[i])))
                recoveries[i].append(float(sum(rec["recovery"] for rec in records[i])))
        for i, agent in enumerate(agents):
            stats = update_from_episodes(agent, per_agent[i], epochs=epochs)
            row = {
                "update": int(update_index + 1),
                "agent": int(i),
                "mean_return": float(np.mean(totals[i])),
                "mean_recovery": float(np.mean(recoveries[i])),
                "actor_loss": stats["actor_loss"],
                "critic_loss": stats["critic_loss"],
                "entropy": stats["entropy"],
                "actor_weight_delta": stats["actor_weight_delta"],
                "transitions": stats["transitions"],
            }
            history[i].append(row)
            print(
                f"  agent {i} update {row['update']}/{updates} return {row['mean_return']:.3f} "
                f"recovery {row['mean_recovery']:.3f} weight_delta {row['actor_weight_delta']:.3e}",
                flush=True,
            )
            if checkpoint_dir is not None and update_index == 0:
                path = os.path.join(checkpoint_dir, f"agent{i}_update_001.pt")
                save_agent(agent, path)
                checkpoints[i]["after_first"] = path
        if checkpoint_dir is not None:
            for i, agent in enumerate(agents):
                path = os.path.join(checkpoint_dir, f"agent{i}_update_final.pt")
                save_agent(agent, path)
                checkpoints[i]["final"] = path
    return {"history": history, "checkpoints": checkpoints}


def save_agent(agent: PPOAgent, path: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    agent.save_checkpoint(path, buffer=None, advantage_estimator="gae")
    return path


def load_agent(agent: PPOAgent, path: str) -> dict:
    return agent.load_checkpoint(path, strict=True, restore_buffer=False)


def weights_match(agent: PPOAgent, path: str) -> bool:
    """Load `path` into a fresh agent and compare against the caller's live weights.

    `seed=None` keeps the global RNG untouched, so running this between updates
    cannot perturb training.
    """
    fresh = make_agent(
        obs_dim=agent.actor.observation_dim,
        n_actions=agent.actor.n_actions,
        gamma=agent.gamma, lam=agent.lam, seed=None,
    )
    info = load_agent(fresh, path)
    same_actor = bool(torch.allclose(
        parameter_vector(fresh.actor), parameter_vector(agent.actor), rtol=1e-5, atol=1e-5))
    same_critic = bool(torch.allclose(
        parameter_vector(fresh.critic), parameter_vector(agent.critic), rtol=1e-5, atol=1e-5))
    return bool(info["actor_params_match"] and info["critic_params_match"]
                and same_actor and same_critic)

"""
Phase 14H recurrent actor, critic, rollout buffer and PPO update.

The policy probability that sampled an action is the denominator of the PPO
ratio. There is no external behaviour distribution. An episode is replayed
from the hidden and cell state stored at its first step, in temporal order.
Timesteps are not shuffled.
"""
from __future__ import annotations

import random

import numpy as np
import torch
import torch.nn as nn
from torch.distributions import Categorical


def _as_tensor(observation, device) -> torch.Tensor:
    if isinstance(observation, torch.Tensor):
        tensor = observation.to(device=device, dtype=torch.float32)
    else:
        tensor = torch.as_tensor(np.asarray(observation), dtype=torch.float32, device=device)
    return tensor


def state_to_numpy(state):
    """Pack an LSTM (h, c) pair, batch 1, into two (hidden,) float32 vectors."""
    hidden, cell = state
    return (
        hidden.detach().reshape(-1).cpu().numpy().astype(np.float32, copy=True),
        cell.detach().reshape(-1).cpu().numpy().astype(np.float32, copy=True),
    )


def numpy_to_state(hidden, cell, *, batch: int, device) -> tuple:
    hidden_t = torch.as_tensor(np.asarray(hidden), dtype=torch.float32, device=device)
    cell_t = torch.as_tensor(np.asarray(cell), dtype=torch.float32, device=device)
    return hidden_t.view(1, batch, -1), cell_t.view(1, batch, -1)


def masked_mean(values: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    """Mean of `values` over positions where `mask` is positive.

    Padded positions contribute nothing. An all-zero mask is an error, not a
    silent zero loss.
    """
    weights = mask.to(dtype=values.dtype)
    denom = weights.sum()
    if float(denom.detach().item()) <= 0.0:
        raise ValueError("masked_mean received no valid positions")
    return (values * weights).sum() / denom


class LSTMActor(nn.Module):
    """One-layer LSTM policy. Input 32, hidden 64, six action logits."""

    def __init__(self, observation_dim: int = 32, hidden_dim: int = 64, n_actions: int = 6):
        super().__init__()
        self.observation_dim = int(observation_dim)
        self.hidden_dim = int(hidden_dim)
        self.n_actions = int(n_actions)
        self.lstm = nn.LSTM(
            input_size=self.observation_dim,
            hidden_size=self.hidden_dim,
            num_layers=1,
            batch_first=True,
        )
        self.action_head = nn.Linear(self.hidden_dim, self.n_actions)
        self._initialize_head()

    def _initialize_head(self) -> None:
        nn.init.xavier_uniform_(self.action_head.weight)
        nn.init.zeros_(self.action_head.bias)

    def initial_state(self, batch: int = 1, device=None):
        device = self.action_head.weight.device if device is None else device
        hidden = torch.zeros(1, int(batch), self.hidden_dim, device=device)
        cell = torch.zeros(1, int(batch), self.hidden_dim, device=device)
        return hidden, cell

    def forward(self, observation, hidden_state):
        """Return (logits, next_state).

        observation shapes:
          (obs,) -> logits (n_actions,)
          (batch, obs) -> logits (batch, n_actions,) as a single timestep
          (batch, time, obs) -> logits (batch, time, n_actions,)
        """
        tensor = _as_tensor(observation, self.action_head.weight.device)
        if tensor.shape[-1] != self.observation_dim:
            raise ValueError(
                f"LSTMActor expected observation_dim={self.observation_dim}, "
                f"got {tuple(tensor.shape)}")
        if tensor.dim() == 1:
            sequence = tensor.view(1, 1, -1)
            kind = "single"
        elif tensor.dim() == 2:
            sequence = tensor.unsqueeze(1)
            kind = "batch_step"
        elif tensor.dim() == 3:
            sequence = tensor
            kind = "sequence"
        else:
            raise ValueError(f"unsupported observation rank {tensor.dim()}")
        if hidden_state[0].shape[1] != sequence.shape[0]:
            raise ValueError(
                f"LSTM batch {sequence.shape[0]} does not match hidden batch "
                f"{hidden_state[0].shape[1]}")
        output, next_state = self.lstm(sequence, hidden_state)
        logits = self.action_head(output)
        if kind == "single":
            logits = logits.view(-1)
        elif kind == "batch_step":
            logits = logits.squeeze(1)
        return logits, next_state


class LSTMCritic(nn.Module):
    """One-layer LSTM value function. Parameters are not shared with the actor."""

    def __init__(self, observation_dim: int = 32, hidden_dim: int = 64):
        super().__init__()
        self.observation_dim = int(observation_dim)
        self.hidden_dim = int(hidden_dim)
        self.lstm = nn.LSTM(
            input_size=self.observation_dim,
            hidden_size=self.hidden_dim,
            num_layers=1,
            batch_first=True,
        )
        self.value_head = nn.Linear(self.hidden_dim, 1)
        self._initialize_head()

    def _initialize_head(self) -> None:
        nn.init.xavier_uniform_(self.value_head.weight)
        nn.init.zeros_(self.value_head.bias)

    def initial_state(self, batch: int = 1, device=None):
        device = self.value_head.weight.device if device is None else device
        hidden = torch.zeros(1, int(batch), self.hidden_dim, device=device)
        cell = torch.zeros(1, int(batch), self.hidden_dim, device=device)
        return hidden, cell

    def forward(self, observation, hidden_state):
        tensor = _as_tensor(observation, self.value_head.weight.device)
        if tensor.shape[-1] != self.observation_dim:
            raise ValueError(
                f"LSTMCritic expected observation_dim={self.observation_dim}, "
                f"got {tuple(tensor.shape)}")
        if tensor.dim() == 1:
            sequence = tensor.view(1, 1, -1)
            kind = "single"
        elif tensor.dim() == 2:
            sequence = tensor.unsqueeze(1)
            kind = "batch_step"
        elif tensor.dim() == 3:
            sequence = tensor
            kind = "sequence"
        else:
            raise ValueError(f"unsupported observation rank {tensor.dim()}")
        if hidden_state[0].shape[1] != sequence.shape[0]:
            raise ValueError(
                f"LSTM batch {sequence.shape[0]} does not match hidden batch "
                f"{hidden_state[0].shape[1]}")
        output, next_state = self.lstm(sequence, hidden_state)
        value = self.value_head(output)
        if kind == "single":
            value = value.view(())
        elif kind == "batch_step":
            value = value.view(sequence.shape[0])
        else:
            value = value.squeeze(-1)
        return value, next_state


def replay_logits(module, observations: torch.Tensor, state0, *, value: bool = False):
    """Step the module in time order from `state0`.

    `observations` is (time, obs) or (batch, time, obs). Returns logits or
    values with the time axis in the same place, and the final state. The
    graph runs through the recurrent state, matching collection's one-step calls.
    """
    if observations.dim() == 2:
        observations = observations.unsqueeze(0)
        squeezed = True
    elif observations.dim() == 3:
        squeezed = False
    else:
        raise ValueError(f"replay expected rank 2 or 3, got {observations.dim()}")
    batch, time, _obs = observations.shape
    state = state0
    outputs = []
    for index in range(time):
        step_observation = observations[:, index, :]
        step_output, state = module(step_observation, state)
        outputs.append(step_output)
    stacked = torch.stack(outputs, dim=1)
    if squeezed:
        stacked = stacked.squeeze(0)
    return stacked, state


def gae_episode(rewards, values, dones, truncations, *, gamma: float, lam: float,
                last_value: float = 0.0):
    """Validated Phase 14 GAE recursion, applied to one episode.

    The gate is `1 - done - truncated + done * truncated`. A terminal or
    truncated step bootstraps from 0 and stops the recursion. This is the
    repaired `RolloutBuffer` formula, not a new estimator.
    """
    rewards = np.asarray(rewards, dtype=np.float64)
    values = np.asarray(values, dtype=np.float64)
    dones = np.asarray(dones, dtype=np.float64)
    truncations = np.asarray(truncations, dtype=np.float64)
    length = int(rewards.shape[0])
    advantages = np.zeros(length, dtype=np.float64)
    last_gae = 0.0
    for t in reversed(range(length)):
        done_t = float(dones[t])
        truncated_t = float(truncations[t])
        non_terminal_gate = 1.0 - done_t - truncated_t + done_t * truncated_t
        if done_t or truncated_t:
            next_value = 0.0
        elif t + 1 < length:
            next_value = float(values[t + 1])
        else:
            next_value = float(last_value)
        delta = float(rewards[t]) + float(gamma) * next_value - float(values[t])
        last_gae = delta + float(gamma) * float(lam) * non_terminal_gate * last_gae
        advantages[t] = last_gae
    returns = advantages + values
    return advantages, returns


class SequentialRolloutBuffer:
    """Episode-major rollout store. Individual timesteps are never reordered."""

    def __init__(self, observation_dim: int, n_actions: int, hidden_dim: int,
                 gamma: float, lam: float):
        self.observation_dim = int(observation_dim)
        self.n_actions = int(n_actions)
        self.hidden_dim = int(hidden_dim)
        self.gamma = float(gamma)
        self.lam = float(lam)
        self.episodes = []
        self._current = None

    def start_episode(self, episode_id: int) -> None:
        if self._current is not None:
            raise RuntimeError("end the open episode before starting another")
        self._current = {
            "episode_id": int(episode_id),
            "observations": [],
            "actions": [],
            "log_probs": [],
            "rewards": [],
            "values": [],
            "dones": [],
            "truncations": [],
            "time_limits": [],
            "episode_starts": [],
            "actor_h": [],
            "actor_c": [],
            "critic_h": [],
            "critic_c": [],
        }

    def add(self, *, observation, action, log_prob, reward, value,
            done, truncated, time_limit, actor_h, actor_c, critic_h, critic_c) -> None:
        if self._current is None:
            raise RuntimeError("start_episode before add")
        episode = self._current
        obs = np.asarray(observation, dtype=np.float32).reshape(-1)
        if obs.shape != (self.observation_dim,):
            raise ValueError(f"observation shape {obs.shape}")
        for vector, name in (
            (actor_h, "actor_h"), (actor_c, "actor_c"),
            (critic_h, "critic_h"), (critic_c, "critic_c"),
        ):
            arr = np.asarray(vector, dtype=np.float32).reshape(-1)
            if arr.shape != (self.hidden_dim,):
                raise ValueError(f"{name} shape {arr.shape}")
        episode["observations"].append(obs)
        episode["actions"].append(int(action))
        episode["log_probs"].append(float(log_prob))
        episode["rewards"].append(float(reward))
        episode["values"].append(float(value))
        episode["dones"].append(bool(done))
        episode["truncations"].append(bool(truncated))
        episode["time_limits"].append(bool(time_limit))
        episode["episode_starts"].append(len(episode["actions"]) == 1)
        episode["actor_h"].append(np.asarray(actor_h, dtype=np.float32).reshape(-1).copy())
        episode["actor_c"].append(np.asarray(actor_c, dtype=np.float32).reshape(-1).copy())
        episode["critic_h"].append(np.asarray(critic_h, dtype=np.float32).reshape(-1).copy())
        episode["critic_c"].append(np.asarray(critic_c, dtype=np.float32).reshape(-1).copy())

    def end_episode(self) -> dict:
        if self._current is None or not self._current["actions"]:
            raise RuntimeError("cannot end an empty episode")
        raw = self._current
        self._current = None
        episode = {
            "episode_id": int(raw["episode_id"]),
            "observations": np.stack(raw["observations"]).astype(np.float32),
            "actions": np.asarray(raw["actions"], dtype=np.int64),
            "log_probs": np.asarray(raw["log_probs"], dtype=np.float64),
            "rewards": np.asarray(raw["rewards"], dtype=np.float64),
            "values": np.asarray(raw["values"], dtype=np.float64),
            "dones": np.asarray(raw["dones"], dtype=np.bool_),
            "truncations": np.asarray(raw["truncations"], dtype=np.bool_),
            "time_limits": np.asarray(raw["time_limits"], dtype=np.bool_),
            "episode_starts": np.asarray(raw["episode_starts"], dtype=np.bool_),
            "actor_h": np.stack(raw["actor_h"]).astype(np.float32),
            "actor_c": np.stack(raw["actor_c"]).astype(np.float32),
            "critic_h": np.stack(raw["critic_h"]).astype(np.float32),
            "critic_c": np.stack(raw["critic_c"]).astype(np.float32),
        }
        if not bool(episode["episode_starts"][0]) or bool(episode["episode_starts"][1:].any()):
            raise AssertionError("episode-start marker must be true only at index 0")
        self.episodes.append(episode)
        return episode

    def reset(self) -> None:
        self.episodes = []
        self._current = None

    def compute_gae(self) -> None:
        """Attach unnormalised advantages and returns, one episode at a time."""
        if self._current is not None:
            raise RuntimeError("end the open episode before GAE")
        if not self.episodes:
            raise RuntimeError("no episodes")
        for episode in self.episodes:
            advantages, returns = gae_episode(
                episode["rewards"], episode["values"],
                episode["dones"].astype(np.float64),
                episode["truncations"].astype(np.float64),
                gamma=self.gamma, lam=self.lam, last_value=0.0,
            )
            episode["advantages"] = advantages
            episode["returns"] = returns


def _categorical_log_prob(logits: torch.Tensor, actions: torch.Tensor):
    dist = Categorical(logits=logits)
    return dist.log_prob(actions), dist.entropy(), dist


def reconstruct_episode(actor, critic, episode, device) -> dict:
    """Replay one episode from its stored initial state. No grad."""
    observations = torch.as_tensor(episode["observations"], dtype=torch.float32, device=device)
    actions = torch.as_tensor(episode["actions"], dtype=torch.long, device=device)
    actor_state = numpy_to_state(
        episode["actor_h"][0], episode["actor_c"][0], batch=1, device=device)
    critic_state = numpy_to_state(
        episode["critic_h"][0], episode["critic_c"][0], batch=1, device=device)
    with torch.no_grad():
        logits, _final_actor = replay_logits(actor, observations, actor_state)
        values, _final_critic = replay_logits(critic, observations, critic_state, value=True)
        log_probs, _entropy, _dist = _categorical_log_prob(logits, actions)
    stored_log = torch.as_tensor(episode["log_probs"], dtype=torch.float32, device=device)
    stored_values = torch.as_tensor(episode["values"], dtype=torch.float32, device=device)
    return {
        "max_log_prob_error": float(torch.max(torch.abs(log_probs - stored_log)).item()),
        "max_value_error": float(torch.max(torch.abs(values.view(-1) - stored_values)).item()),
        "log_probs": log_probs.detach(),
        "values": values.detach(),
    }


class RecurrentPPOAgent:
    """On-policy recurrent PPO. The ratio uses the sampling policy, not a wrapper."""

    def __init__(self, actor: LSTMActor, critic: LSTMCritic, *, lr: float = 3e-4,
                 gamma: float = 0.995, lam: float = 1.0, clip_epsilon: float = 0.2,
                 entropy_coeff: float = 0.01, value_loss_weight: float = 1.0,
                 grad_clip: float = 0.5, device: str = "cpu"):
        self.actor = actor.to(device)
        self.critic = critic.to(device)
        self.device = device
        self.gamma = float(gamma)
        self.lam = float(lam)
        self.clip_epsilon = float(clip_epsilon)
        self.entropy_coeff = float(entropy_coeff)
        self.value_loss_weight = float(value_loss_weight)
        self.grad_clip = float(grad_clip)
        self.actor_optimizer = torch.optim.Adam(self.actor.parameters(), lr=float(lr))
        self.critic_optimizer = torch.optim.Adam(self.critic.parameters(), lr=float(lr))
        self.total_steps = 0
        self.update_count = 0
        self.lr = float(lr)
        self.last_episode_order = None
        actor_ids = {id(p) for p in self.actor.parameters()}
        critic_ids = {id(p) for p in self.critic.parameters()}
        if not actor_ids.isdisjoint(critic_ids):
            raise AssertionError("actor and critic parameters overlap")

    def initial_states(self):
        return (
            self.actor.initial_state(1, self.device),
            self.critic.initial_state(1, self.device),
        )

    def act(self, observation, actor_state, critic_state, *, deterministic: bool = False) -> dict:
        """Sample, or take argmax, from the actor distribution. One environment step."""
        with torch.no_grad():
            logits, next_actor = self.actor(observation, actor_state)
            value, next_critic = self.critic(observation, critic_state)
            flat_logits = logits.view(1, -1)
            dist = Categorical(logits=flat_logits)
            if deterministic:
                action = torch.argmax(dist.probs, dim=-1)
            else:
                action = dist.sample()
            log_prob = dist.log_prob(action)
            probs = dist.probs.view(-1)
            entropy = dist.entropy().view(-1)[0]
        return {
            "action": int(action.view(-1)[0].item()),
            "log_prob": float(log_prob.view(-1)[0].item()),
            "value": float(value.detach().reshape(-1)[0].item()),
            "entropy": float(entropy.item()),
            "probs": probs.detach().cpu().numpy().astype(np.float64, copy=True),
            "next_actor_state": next_actor,
            "next_critic_state": next_critic,
        }

    def verify_reconstruction(self, episodes) -> dict:
        """Fail if a replay from the stored initial state does not reproduce the sample."""
        log_errors = []
        value_errors = []
        for episode in episodes:
            stats = reconstruct_episode(self.actor, self.critic, episode, self.device)
            log_errors.append(stats["max_log_prob_error"])
            value_errors.append(stats["max_value_error"])
        max_log = float(max(log_errors)) if log_errors else 0.0
        max_value = float(max(value_errors)) if value_errors else 0.0
        if max_log > 1e-4 or max_value > 1e-4:
            raise AssertionError(
                f"sequence reconstruction failed: log_prob error {max_log}, "
                f"value error {max_value}. The PPO replay is not the sampling trajectory.")
        return {"max_log_prob_error": max_log, "max_value_error": max_value}

    def _episode_tensors(self, episode):
        device = self.device
        observations = torch.as_tensor(episode["observations"], dtype=torch.float32, device=device)
        actions = torch.as_tensor(episode["actions"], dtype=torch.long, device=device)
        old_log_probs = torch.as_tensor(episode["log_probs"], dtype=torch.float32, device=device)
        advantages = torch.as_tensor(episode["advantages_normalized"], dtype=torch.float32, device=device)
        returns = torch.as_tensor(episode["returns"], dtype=torch.float32, device=device)
        mask = torch.ones(observations.shape[0], dtype=torch.float32, device=device)
        actor_state = numpy_to_state(
            episode["actor_h"][0], episode["actor_c"][0], batch=1, device=device)
        critic_state = numpy_to_state(
            episode["critic_h"][0], episode["critic_c"][0], batch=1, device=device)
        return {
            "observations": observations,
            "actions": actions,
            "old_log_probs": old_log_probs,
            "advantages": advantages,
            "returns": returns,
            "mask": mask,
            "actor_state": actor_state,
            "critic_state": critic_state,
        }

    def update(self, buffer: SequentialRolloutBuffer, epochs: int = 4) -> dict:
        """Shuffle episodes, replay each in order, apply clipped PPO."""
        if buffer._current is not None:
            raise RuntimeError("episode still open")
        episodes = list(buffer.episodes)
        if not episodes:
            raise RuntimeError("empty buffer")
        if any("advantages" not in episode for episode in episodes):
            buffer.compute_gae()
        reconstruction = self.verify_reconstruction(episodes)

        raw = np.concatenate([episode["advantages"] for episode in episodes])
        center = float(raw.mean())
        scale = float(raw.std()) + 1e-8
        for episode in episodes:
            episode["advantages_normalized"] = (
                (episode["advantages"] - center) / scale
            ).astype(np.float64)

        actor_loss_last = None
        critic_loss_last = None
        entropy_last = None
        kl_last = None
        clip_hits = 0.0
        clip_count = 0.0
        actor_grad_norm = 0.0
        critic_grad_norm = 0.0
        ratio_max = 0.0

        for _epoch in range(int(epochs)):
            episode_order = np.random.permutation(len(episodes))
            self.last_episode_order = [int(i) for i in episode_order]
            epoch_kl = []
            for position in episode_order:
                packed = self._episode_tensors(episodes[int(position)])
                values, _critic_final = replay_logits(
                    self.critic, packed["observations"], packed["critic_state"], value=True)
                values = values.view(-1)
                value_error = (values - packed["returns"]) ** 2
                critic_loss = self.value_loss_weight * masked_mean(value_error, packed["mask"])
                self.critic_optimizer.zero_grad()
                critic_loss.backward()
                critic_grad_norm = float(nn.utils.clip_grad_norm_(
                    self.critic.parameters(), self.grad_clip).item())
                if not np.isfinite(critic_grad_norm):
                    raise AssertionError("non-finite critic gradient")
                self.critic_optimizer.step()

                logits, _actor_final = replay_logits(
                    self.actor, packed["observations"], packed["actor_state"])
                new_log_probs, entropy, _dist = _categorical_log_prob(
                    logits, packed["actions"])
                log_ratio = new_log_probs - packed["old_log_probs"]
                ratio = torch.exp(log_ratio)
                if not torch.isfinite(ratio).all():
                    raise AssertionError("non-finite PPO ratio")
                unclipped = ratio * packed["advantages"]
                clipped = torch.clamp(
                    ratio, 1.0 - self.clip_epsilon, 1.0 + self.clip_epsilon
                ) * packed["advantages"]
                policy_loss = -masked_mean(torch.min(unclipped, clipped), packed["mask"])
                entropy_mean = masked_mean(entropy, packed["mask"])
                actor_loss = policy_loss - self.entropy_coeff * entropy_mean
                self.actor_optimizer.zero_grad()
                actor_loss.backward()
                actor_grad_norm = float(nn.utils.clip_grad_norm_(
                    self.actor.parameters(), self.grad_clip).item())
                if not np.isfinite(actor_grad_norm):
                    raise AssertionError("non-finite actor gradient")
                self.actor_optimizer.step()

                outside = (torch.abs(ratio - 1.0) > self.clip_epsilon).to(dtype=torch.float32)
                clip_hits += float(masked_mean(outside, packed["mask"]).item()) * float(packed["mask"].sum().item())
                clip_count += float(packed["mask"].sum().item())
                epoch_kl.append(float(masked_mean(
                    packed["old_log_probs"] - new_log_probs, packed["mask"]).item()))
                ratio_max = max(ratio_max, float(torch.max(torch.abs(ratio)).item()))
                actor_loss_last = actor_loss
                critic_loss_last = critic_loss
                entropy_last = entropy_mean

            kl_last = float(np.mean(epoch_kl))

        self.update_count += 1
        stats = {
            "actor_loss": float(actor_loss_last.item()),
            "critic_loss": float(critic_loss_last.item()),
            "entropy": float(entropy_last.item()),
            "approx_kl": float(kl_last),
            "clip_fraction": float(clip_hits / clip_count) if clip_count else None,
            "actor_grad_norm": float(actor_grad_norm),
            "critic_grad_norm": float(critic_grad_norm),
            "ratio_abs_max": float(ratio_max),
            "reconstruction": reconstruction,
            "advantage_mean_raw": float(raw.mean()),
            "advantage_std_raw": float(raw.std()),
        }
        for key, value in stats.items():
            if isinstance(value, float) and not np.isfinite(value):
                raise AssertionError(f"non-finite PPO statistic {key}={value}")
        return stats

    def architecture_metadata(self) -> dict:
        return {
            "actor_type": "LSTMActor",
            "critic_type": "LSTMCritic",
            "observation_dim": int(self.actor.observation_dim),
            "hidden_dim": int(self.actor.hidden_dim),
            "n_actions": int(self.actor.n_actions),
            "lstm_layers": 1,
            "batch_first": True,
            "sequence_mode": "complete_episode",
            "external_persistence": False,
            "value_loss_weight": float(self.value_loss_weight),
        }

    def save_checkpoint(self, path: str, *, training_config: dict | None = None) -> str:
        checkpoint = {
            "actor_state_dict": self.actor.state_dict(),
            "critic_state_dict": self.critic.state_dict(),
            "actor_optimizer_state_dict": self.actor_optimizer.state_dict(),
            "critic_optimizer_state_dict": self.critic_optimizer.state_dict(),
            "total_steps": int(self.total_steps),
            "update_count": int(self.update_count),
            "rng_state": {
                "torch": torch.get_rng_state(),
                "numpy": np.random.get_state(),
                "python": random.getstate(),
            },
            "hyperparameters": {
                "lr": self.lr,
                "gamma": self.gamma,
                "lam": self.lam,
                "clip_epsilon": self.clip_epsilon,
                "entropy_coeff": self.entropy_coeff,
                "value_loss_weight": self.value_loss_weight,
                "grad_clip": self.grad_clip,
            },
            "architecture": self.architecture_metadata(),
            "training_config": training_config or {},
            "normalisation": None,
        }
        torch.save(checkpoint, path)
        return path

    def load_checkpoint(self, path: str, *, restore_rng: bool = True) -> dict:
        checkpoint = torch.load(path, map_location=self.device, weights_only=False)
        metadata = checkpoint.get("architecture", {})
        expected = self.architecture_metadata()
        for key in ("actor_type", "critic_type", "observation_dim", "hidden_dim", "n_actions"):
            if metadata.get(key) != expected[key]:
                raise AssertionError(f"checkpoint {key}={metadata.get(key)} != {expected[key]}")
        self.actor.load_state_dict(checkpoint["actor_state_dict"])
        self.critic.load_state_dict(checkpoint["critic_state_dict"])
        self.actor_optimizer.load_state_dict(checkpoint["actor_optimizer_state_dict"])
        self.critic_optimizer.load_state_dict(checkpoint["critic_optimizer_state_dict"])
        self.total_steps = int(checkpoint.get("total_steps", 0))
        self.update_count = int(checkpoint.get("update_count", 0))
        hyper = checkpoint.get("hyperparameters", {})
        self.entropy_coeff = float(hyper.get("entropy_coeff", self.entropy_coeff))
        if restore_rng and checkpoint.get("rng_state"):
            rng = checkpoint["rng_state"]
            torch.set_rng_state(rng["torch"])
            np.random.set_state(rng["numpy"])
            random.setstate(rng["python"])
        return {
            "architecture": metadata,
            "hyperparameters": hyper,
            "training_config": checkpoint.get("training_config", {}),
            "update_count": self.update_count,
        }


def parameters_disjoint(actor, critic) -> bool:
    return {id(p) for p in actor.parameters()}.isdisjoint({id(p) for p in critic.parameters()})

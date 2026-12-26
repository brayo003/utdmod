"""Independent receiver-only PPO policy for Stage 5.

Reuses the existing frozen PPO infrastructure read-only:
    PPODiscreteActor, PPOCritic, PPOAgent, RolloutBuffer
from UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py.

The actor and critic are separate parameter sets with separate optimizers.  Each
condition/seed training run creates fresh instances; no parameters are shared
across UTD, scalar, blind, scrambled, or shuffled conditions.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import numpy as np
import torch

_HERE = Path(__file__).resolve().parent
_WORK = _HERE.parent
_RES = _WORK.parent.parent
_PPO_DIR = _RES / "UTD_STAGE_C_CALIBRATION" / "scripts" / "MARL_LEARNING"
if str(_PPO_DIR) not in sys.path:
    sys.path.insert(0, str(_PPO_DIR))

from ppo_architecture import (  # noqa: E402
    PPODiscreteActor,
    PPOCritic,
    PPOAgent,
    RolloutBuffer,
)


class RunningNormalizer:
    """Welford/count-based per-feature normalization saved with the checkpoint."""

    def __init__(self, dim: int):
        self.dim = int(dim)
        self.count = 0
        self.total = np.zeros(self.dim, dtype=np.float64)
        self.total_sq = np.zeros(self.dim, dtype=np.float64)

    def update(self, x: np.ndarray) -> None:
        arr = np.asarray(x, dtype=np.float64).reshape(-1, self.dim)
        if arr.shape[0] == 0:
            return
        self.count += int(arr.shape[0])
        self.total += arr.sum(axis=0)
        self.total_sq += np.square(arr).sum(axis=0)

    def mean(self) -> np.ndarray:
        if self.count == 0:
            return np.zeros(self.dim, dtype=np.float64)
        return self.total / self.count

    def std(self) -> np.ndarray:
        if self.count == 0:
            return np.ones(self.dim, dtype=np.float64)
        mean = self.mean()
        var = np.maximum(self.total_sq / self.count - mean * mean, 0.0)
        std = np.sqrt(var)
        std = np.where(std < 1e-6, 1.0, std)
        return std

    def normalize(self, x: np.ndarray) -> np.ndarray:
        arr = np.asarray(x, dtype=np.float32)
        mean = self.mean().astype(np.float32)
        std = self.std().astype(np.float32)
        out = (arr - mean) / std
        return np.clip(out, -10.0, 10.0).astype(np.float32)

    def state_dict(self) -> Dict[str, Any]:
        return {
            "dim": self.dim,
            "count": self.count,
            "total": self.total.copy(),
            "total_sq": self.total_sq.copy(),
        }

    def load_state_dict(self, d: Dict[str, Any]) -> None:
        self.dim = int(d["dim"])
        self.count = int(d["count"])
        self.total = np.asarray(d["total"], dtype=np.float64).copy()
        self.total_sq = np.asarray(d["total_sq"], dtype=np.float64).copy()


class ReceiverPolicy:
    """Receiver-only PPO policy with independent actor/critic and normalization."""

    def __init__(self, obs_dim: int, seed: int, hidden_dim: int = 64,
                 n_actions: int = 6, lr: float = 3e-4, gamma: float = 0.99,
                 lam: float = 0.95, clip_epsilon: float = 0.2,
                 entropy_coeff: float = 0.01, value_coeff: float = 0.5,
                 grad_clip: float = 0.5):
        self.obs_dim = int(obs_dim)
        self.seed = int(seed)
        self.hidden_dim = int(hidden_dim)
        self.n_actions = int(n_actions)
        self.lr = float(lr)
        self.gamma = float(gamma)
        self.lam = float(lam)
        self.clip_epsilon = float(clip_epsilon)
        self.entropy_coeff = float(entropy_coeff)
        self.value_coeff = float(value_coeff)
        self.grad_clip = float(grad_clip)

        torch.manual_seed(int(seed))
        self.actor = PPODiscreteActor(observation_dim=self.obs_dim,
                                      hidden_dim=self.hidden_dim,
                                      n_actions=self.n_actions)
        self.critic = PPOCritic(observation_dim=self.obs_dim,
                                hidden_dim=self.hidden_dim,
                                normalize=False)
        self.agent = PPOAgent(
            actor=self.actor,
            critic=self.critic,
            lr=self.lr,
            gamma=self.gamma,
            lam=self.lam,
            clip_epsilon=self.clip_epsilon,
            entropy_coeff=self.entropy_coeff,
            value_coeff=self.value_coeff,
            grad_clip=self.grad_clip,
            device="cpu",
        )
        self.normalizer = RunningNormalizer(self.obs_dim)

    def _value(self, obs_norm: np.ndarray) -> float:
        with torch.no_grad():
            t = torch.tensor(obs_norm, dtype=torch.float32)
            if t.dim() == 1:
                t = t.unsqueeze(0)
            return float(self.critic(t).reshape(-1)[0].item())

    def act(self, obs_raw: np.ndarray, deterministic: bool = False
            ) -> Tuple[int, float, float]:
        obs_norm = self.normalizer.normalize(np.asarray(obs_raw, dtype=np.float32))
        action, log_prob = self.agent.select_action(obs_norm, deterministic=deterministic)
        value = self._value(obs_norm)
        return int(action), float(log_prob), float(value)

    def update(self, buffer: RolloutBuffer, epochs: int = 4,
               mini_batch_size: int = 128) -> Optional[Dict[str, Any]]:
        return self.agent.update(buffer, epochs=epochs, mini_batch_size=mini_batch_size)

    def save_checkpoint(self, path: Path, metadata: Dict[str, Any]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "artifact": "STAGE5_RECEIVER_CHECKPOINT",
            "version": "1.0",
            "metadata": metadata,
            "obs_dim": self.obs_dim,
            "hidden_dim": self.hidden_dim,
            "n_actions": self.n_actions,
            "seed": self.seed,
            "config": {
                "lr": self.lr,
                "gamma": self.gamma,
                "lam": self.lam,
                "clip_epsilon": self.clip_epsilon,
                "entropy_coeff": self.entropy_coeff,
                "value_coeff": self.value_coeff,
                "grad_clip": self.grad_clip,
            },
            "normalizer": self.normalizer.state_dict(),
            "actor_state_dict": self.actor.state_dict(),
            "critic_state_dict": self.critic.state_dict(),
            "actor_optimizer_state_dict": self.agent.actor_optimizer.state_dict(),
            "critic_optimizer_state_dict": self.agent.critic_optimizer.state_dict(),
            "total_steps": int(self.agent.total_steps),
            "update_count": int(self.agent.update_count),
            "epoch": int(self.agent.epoch),
        }
        torch.save(payload, path)

    @classmethod
    def load_checkpoint(cls, path: Path, seed: int = 0) -> Tuple["ReceiverPolicy", Dict[str, Any]]:
        ckpt = torch.load(Path(path), map_location="cpu", weights_only=False)
        policy = cls(
            obs_dim=int(ckpt["obs_dim"]),
            seed=int(seed),
            hidden_dim=int(ckpt["hidden_dim"]),
            n_actions=int(ckpt["n_actions"]),
            lr=float(ckpt["config"]["lr"]),
            gamma=float(ckpt["config"]["gamma"]),
            lam=float(ckpt["config"]["lam"]),
            clip_epsilon=float(ckpt["config"]["clip_epsilon"]),
            entropy_coeff=float(ckpt["config"]["entropy_coeff"]),
            value_coeff=float(ckpt["config"]["value_coeff"]),
            grad_clip=float(ckpt["config"]["grad_clip"]),
        )
        policy.actor.load_state_dict(ckpt["actor_state_dict"], strict=True)
        policy.critic.load_state_dict(ckpt["critic_state_dict"], strict=True)
        policy.normalizer.load_state_dict(ckpt["normalizer"])
        policy.agent.actor_optimizer.load_state_dict(ckpt["actor_optimizer_state_dict"])
        policy.agent.critic_optimizer.load_state_dict(ckpt["critic_optimizer_state_dict"])
        policy.agent.total_steps = int(ckpt.get("total_steps", 0))
        policy.agent.update_count = int(ckpt.get("update_count", 0))
        policy.agent.epoch = int(ckpt.get("epoch", 0))
        return policy, ckpt.get("metadata", {})

"""Versioned corrective-pilot PPO receiver with corrected preprocessing.

Reuses the frozen PPO actor/critic/agent/buffer infrastructure read-only.
Only preprocessing differs from original Stage 5 receiver:
  - log: frozen monotonic sign-log transform per substrate field; identity scaler
  - identity: privileged diagnostic control
  - orig_norm: original per-feature running mean/std normalizer (isolation control)
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import numpy as np
import torch

from stage5.receiver import RunningNormalizer
from preflight.scalar_observation_wrapper import (
    transform_scalar_observation, transform_utd_observation,
)

_HERE = Path(__file__).resolve().parent
_WORK = _HERE.parent
_RES = _WORK.parent.parent
_PPO_DIR = _RES / "UTD_STAGE_C_CALIBRATION" / "scripts" / "MARL_LEARNING"
if str(_PPO_DIR) not in sys.path:
    sys.path.insert(0, str(_PPO_DIR))
from ppo_architecture import (  # noqa: E402
    PPODiscreteActor, PPOCritic, PPOAgent, RolloutBuffer,
)


class PilotReceiverPolicy:
    def __init__(self, obs_dim: int, seed: int, channel: str, preprocessing: str,
                 hidden_dim: int = 64, n_actions: int = 6, lr: float = 3e-4,
                 gamma: float = 0.99, lam: float = 0.95, clip_epsilon: float = 0.2,
                 entropy_coeff: float = 0.01, value_coeff: float = 0.5,
                 grad_clip: float = 0.5):
        self.obs_dim = int(obs_dim)
        self.seed = int(seed)
        self.channel = str(channel)
        self.preprocessing = str(preprocessing)
        self.hidden_dim = int(hidden_dim)
        self.n_actions = int(n_actions)
        self.lr = float(lr); self.gamma = float(gamma); self.lam = float(lam)
        self.clip_epsilon = float(clip_epsilon); self.entropy_coeff = float(entropy_coeff)
        self.value_coeff = float(value_coeff); self.grad_clip = float(grad_clip)
        torch.manual_seed(int(seed))
        self.actor = PPODiscreteActor(observation_dim=self.obs_dim,
                                      hidden_dim=self.hidden_dim, n_actions=self.n_actions)
        self.critic = PPOCritic(observation_dim=self.obs_dim,
                                hidden_dim=self.hidden_dim, normalize=False)
        self.agent = PPOAgent(actor=self.actor, critic=self.critic, lr=self.lr,
                              gamma=self.gamma, lam=self.lam, clip_epsilon=self.clip_epsilon,
                              entropy_coeff=self.entropy_coeff, value_coeff=self.value_coeff,
                              grad_clip=self.grad_clip, device="cpu")
        self.normalizer = RunningNormalizer(self.obs_dim)

    def preprocess(self, obs_raw: np.ndarray) -> np.ndarray:
        arr = np.asarray(obs_raw, dtype=np.float32)
        if self.preprocessing == "orig_norm":
            return self.normalizer.normalize(arr)
        if self.preprocessing == "identity":
            return arr
        if self.preprocessing != "log":
            raise ValueError(self.preprocessing)
        H = self.obs_dim // 32
        frames = arr.reshape(H, 32).copy()
        out = frames.copy()
        for h in range(H):
            fr = frames[h]
            if self.channel == "scalar_raw":
                o12 = transform_scalar_observation(fr[:12], "LOG")
                out[h, :12] = o12
            elif self.channel == "privileged":
                out[h] = fr
            else:
                out[h] = transform_utd_observation(fr, "LOG")
        return out.reshape(-1).astype(np.float32)

    def _value(self, obs_norm: np.ndarray) -> float:
        with torch.no_grad():
            t = torch.tensor(obs_norm, dtype=torch.float32)
            if t.dim() == 1:
                t = t.unsqueeze(0)
            return float(self.critic(t).reshape(-1)[0].item())

    def act(self, obs_raw: np.ndarray, deterministic: bool = False
            ) -> Tuple[int, float, float]:
        obs_norm = self.preprocess(obs_raw)
        action, log_prob = self.agent.select_action(obs_norm, deterministic=deterministic)
        value = self._value(obs_norm)
        return int(action), float(log_prob), float(value)

    def action_probs(self, obs_raw: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        x = torch.tensor(self.preprocess(obs_raw), dtype=torch.float32)
        with torch.no_grad():
            logits = self.actor(x).numpy()
            p = np.exp(logits - logits.max()); p /= p.sum()
        return logits, p

    def update(self, buffer: RolloutBuffer, epochs: int = 4,
               mini_batch_size: int = 128) -> Optional[Dict[str, Any]]:
        return self.agent.update(buffer, epochs=epochs, mini_batch_size=mini_batch_size)

    def save_checkpoint(self, path: Path, metadata: Dict[str, Any]) -> None:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "artifact": "STAGE5_PILOT_V2_RECEIVER_CHECKPOINT",
            "version": "2.0",
            "metadata": metadata,
            "obs_dim": self.obs_dim,
            "hidden_dim": self.hidden_dim,
            "n_actions": self.n_actions,
            "seed": self.seed,
            "channel": self.channel,
            "preprocessing": self.preprocessing,
            "config": {
                "lr": self.lr, "gamma": self.gamma, "lam": self.lam,
                "clip_epsilon": self.clip_epsilon, "entropy_coeff": self.entropy_coeff,
                "value_coeff": self.value_coeff, "grad_clip": self.grad_clip,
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
    def load_checkpoint(cls, path: Path, seed: int = 0) -> Tuple["PilotReceiverPolicy", Dict[str, Any]]:
        ck = torch.load(Path(path), map_location="cpu", weights_only=False)
        policy = cls(
            obs_dim=int(ck["obs_dim"]), seed=int(seed),
            channel=str(ck["channel"]), preprocessing=str(ck["preprocessing"]),
            hidden_dim=int(ck["hidden_dim"]), n_actions=int(ck["n_actions"]),
            lr=float(ck["config"]["lr"]), gamma=float(ck["config"]["gamma"]),
            lam=float(ck["config"]["lam"]), clip_epsilon=float(ck["config"]["clip_epsilon"]),
            entropy_coeff=float(ck["config"]["entropy_coeff"]),
            value_coeff=float(ck["config"]["value_coeff"]),
            grad_clip=float(ck["config"]["grad_clip"]),
        )
        policy.actor.load_state_dict(ck["actor_state_dict"], strict=True)
        policy.critic.load_state_dict(ck["critic_state_dict"], strict=True)
        policy.normalizer.load_state_dict(ck["normalizer"])
        policy.agent.actor_optimizer.load_state_dict(ck["actor_optimizer_state_dict"])
        policy.agent.critic_optimizer.load_state_dict(ck["critic_optimizer_state_dict"])
        policy.agent.total_steps = int(ck.get("total_steps", 0))
        policy.agent.update_count = int(ck.get("update_count", 0))
        policy.agent.epoch = int(ck.get("epoch", 0))
        return policy, ck.get("metadata", {})

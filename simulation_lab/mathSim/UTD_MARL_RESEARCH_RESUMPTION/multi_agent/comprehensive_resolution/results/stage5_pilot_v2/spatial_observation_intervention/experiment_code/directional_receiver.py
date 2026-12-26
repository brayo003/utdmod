"""Arm B receiver policy: original RunningNormalizer for the first 32 dims,
frozen sign-log directional features (last 20 dims) passed through unchanged.

PPO actor/critic architecture, hidden width, optimizer, hyperparameters,
action space and training/update procedure are inherited unchanged from the
original Stage 5 ReceiverPolicy.  The only architecture change forced by the
intervention is the input dimension of the first linear layer (52 vs 32).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np
import torch

from stage5.receiver import ReceiverPolicy, RunningNormalizer

from .common import DIR_DIM, FRAME_DIM, OBS_DIM_B


class DirectionalFieldReceiverPolicy(ReceiverPolicy):
    def __init__(self, obs_dim: int, seed: int, **kwargs):
        if int(obs_dim) != OBS_DIM_B:
            raise ValueError(f"Arm B requires obs_dim={OBS_DIM_B}, got {obs_dim}")
        super().__init__(obs_dim=int(obs_dim), seed=seed, **kwargs)
        # Normalise only the original 32-dim frame; directional contrasts are
        # already frozen, bounded, odd-transformed directional features.
        self.normalizer = RunningNormalizer(FRAME_DIM)

    def preprocess(self, obs_raw: np.ndarray) -> np.ndarray:
        arr = np.asarray(obs_raw, dtype=np.float32)
        if arr.shape != (OBS_DIM_B,):
            raise ValueError(f"expected ({OBS_DIM_B},) obs, got {arr.shape}")
        base = self.normalizer.normalize(arr[:FRAME_DIM])
        return np.concatenate([base, arr[FRAME_DIM:]]).astype(np.float32)

    def act(self, obs_raw: np.ndarray, deterministic: bool = False
            ) -> Tuple[int, float, float]:
        obs_norm = self.preprocess(obs_raw)
        action, log_prob = self.agent.select_action(obs_norm, deterministic=deterministic)
        value = self._value(obs_norm)
        return int(action), float(log_prob), float(value)

    def action_probs(self, obs_raw: np.ndarray) -> np.ndarray:
        obs_norm = self.preprocess(obs_raw)
        with torch.no_grad():
            logits = self.actor(torch.tensor(obs_norm, dtype=torch.float32))
            return torch.softmax(logits, dim=-1).numpy().astype(np.float32)

    def save_checkpoint(self, path: Path, metadata: Dict[str, Any]) -> None:
        meta = dict(metadata)
        meta.setdefault("observation_intervention", "arm_b_directional_field")
        meta.setdefault("obs_dim", OBS_DIM_B)
        meta.setdefault("original_prefix_dim", FRAME_DIM)
        meta.setdefault("directional_feature_dim", DIR_DIM)
        super().save_checkpoint(path, metadata=meta)
        ckpt = torch.load(Path(path), map_location="cpu", weights_only=False)
        ckpt["artifact"] = "STAGE5_SPATIAL_INTERVENTION_DIRECTIONAL_RECEIVER_CHECKPOINT"
        ckpt["observation_intervention"] = "arm_b_directional_field"
        ckpt["normalized_prefix_dim"] = FRAME_DIM
        ckpt["directional_feature_dim"] = DIR_DIM
        torch.save(ckpt, Path(path))

    @classmethod
    def load_checkpoint(cls, path: Path, seed: int = 0):
        ckpt = torch.load(Path(path), map_location="cpu", weights_only=False)
        if int(ckpt["obs_dim"]) != OBS_DIM_B:
            raise ValueError(f"checkpoint obs_dim {ckpt['obs_dim']} != {OBS_DIM_B}")
        policy = cls(
            obs_dim=int(ckpt["obs_dim"]), seed=int(seed),
            hidden_dim=int(ckpt["hidden_dim"]), n_actions=int(ckpt["n_actions"]),
            lr=float(ckpt["config"]["lr"]), gamma=float(ckpt["config"]["gamma"]),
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

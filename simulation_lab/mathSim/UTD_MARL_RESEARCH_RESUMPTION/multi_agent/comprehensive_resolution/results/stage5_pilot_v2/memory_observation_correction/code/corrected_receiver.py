"""Isolated receiver policy for the corrected-memory intervention.

Non-memory features retain the original Stage 5 RunningNormalizer.  Memory
features bypass the per-cell running normalizer (which destroyed cross-cell
ordering) and use the numerically corrected representation produced by
CorrectedMemoryEpisode.  PPO architecture, hyperparameters, actions and the
PPO float32 interface are unchanged.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import numpy as np
import torch

from stage5.receiver import ReceiverPolicy

from .common import FRAME_DIM, MEMORY_OFFSET_IN_BLOCK, PRIMARY_REPRESENTATION


def memory_indices(obs_dim: int) -> Tuple[int, ...]:
    frames = int(obs_dim) // FRAME_DIM
    return tuple(f * FRAME_DIM + b * 6 + MEMORY_OFFSET_IN_BLOCK
                 for f in range(frames) for b in range(5))


class CorrectedMemoryReceiverPolicy(ReceiverPolicy):
    def __init__(self, obs_dim: int, seed: int,
                 representation: str = PRIMARY_REPRESENTATION, **kwargs):
        self.representation = str(representation)
        self.memory_idx = np.asarray(memory_indices(int(obs_dim)), dtype=np.int64)
        super().__init__(obs_dim=obs_dim, seed=seed, **kwargs)

    def preprocess(self, obs_raw: np.ndarray) -> np.ndarray:
        arr = np.asarray(obs_raw, dtype=np.float32)
        # Original running normalization for all non-memory fields.  The M slots
        # in this base output are overwritten below and never enter the policy.
        base = self.normalizer.normalize(arr)
        if arr.ndim != 1:
            raise ValueError("expected 1-D observation")
        out = base.copy()
        # obs_raw M slots already contain the corrected float32 representation
        # computed from exact float64 substrate memory by CorrectedMemoryEpisode.
        out[self.memory_idx] = arr[self.memory_idx]
        return out.astype(np.float32)

    def act(self, obs_raw: np.ndarray, deterministic: bool = False):
        obs_norm = self.preprocess(obs_raw)
        action, log_prob = self.agent.select_action(obs_norm, deterministic=deterministic)
        value = self._value(obs_norm)
        return int(action), float(log_prob), float(value)

    def save_checkpoint(self, path: Path, metadata: Dict[str, Any]) -> None:
        super().save_checkpoint(path, metadata)
        ckpt = torch.load(Path(path), map_location="cpu", weights_only=False)
        ckpt["artifact"] = "STAGE5_MEMORY_CORRECTION_RECEIVER_CHECKPOINT"
        ckpt["memory_representation"] = self.representation
        ckpt["corrected_memory_indices"] = self.memory_idx.tolist()
        torch.save(ckpt, Path(path))

    @classmethod
    def load_checkpoint(cls, path: Path, seed: int = 0):
        ckpt = torch.load(Path(path), map_location="cpu", weights_only=False)
        policy = cls(
            obs_dim=int(ckpt["obs_dim"]), seed=int(seed),
            representation=str(ckpt.get("memory_representation", PRIMARY_REPRESENTATION)),
            hidden_dim=int(ckpt["hidden_dim"]), n_actions=int(ckpt["n_actions"]),
            lr=float(ckpt["config"]["lr"]), gamma=float(ckpt["config"]["gamma"]),
            lam=float(ckpt["config"]["lam"]), clip_epsilon=float(ckpt["config"]["clip_epsilon"]),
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

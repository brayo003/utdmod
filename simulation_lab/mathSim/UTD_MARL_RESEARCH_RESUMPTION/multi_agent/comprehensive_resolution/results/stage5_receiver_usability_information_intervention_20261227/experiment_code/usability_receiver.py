"""Receiver policy wrapper for observed-dimension 32 or 33 conditions.

Architecture, PPO hyperparameters, preprocessing of the original 32 dims and
training procedure are inherited unchanged from pilot-v2.  For 33-dim B/C the
only architecture change is the first linear layer input width (32 -> 33) and
the 33rd binary feature passes through preprocessing unchanged.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np

from stage5_pilot_v2.receiver_v2 import PilotReceiverPolicy
from preflight.scalar_observation_wrapper import transform_utd_observation


class UsabilityReceiverPolicy(PilotReceiverPolicy):
    def preprocess(self, obs_raw: np.ndarray) -> np.ndarray:
        arr = np.asarray(obs_raw, dtype=np.float32)
        if int(self.obs_dim) != 33:
            return super().preprocess(obs_raw)
        if arr.shape != (33,):
            raise ValueError(f"expected (33,) observation, got {arr.shape}")
        if self.preprocessing == "identity":
            return arr.copy()
        if self.preprocessing != "log":
            raise ValueError(self.preprocessing)
        base_log = transform_utd_observation(arr[:32], "LOG")
        out = np.concatenate([base_log.astype(np.float32),
                              arr[32:33].astype(np.float32)])
        return out.astype(np.float32)

    def save_checkpoint(self, path: Path, metadata: Dict[str, Any]) -> None:
        import torch
        meta = dict(metadata)
        meta.setdefault("obs_dim", int(self.obs_dim))
        super().save_checkpoint(path, metadata=meta)
        # Keep pilot-v2-compatible checkpoint schema; only annotate metadata.
        ckpt = torch.load(Path(path), map_location="cpu", weights_only=False)
        ckpt["artifact"] = "STAGE5_RECEIVER_USABILITY_INTERVENTION_CHECKPOINT"
        ckpt["experiment_metadata"] = meta
        torch.save(ckpt, Path(path))

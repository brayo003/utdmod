"""Arm B episode wrapper: original Stage 5 local environment/dynamics plus a
20-dimensional directional contrast feature block appended to the original
32-dim observation.

Only the observation vector changes.  Substrate transitions, target schedule,
sender schedule, reward calculation and termination are inherited unchanged
from the original `Stage5Episode`.
"""
from __future__ import annotations

import numpy as np

from stage5.env_wrapper import Stage5Episode

from .common import OBS_DIM_B, directional_contrast_features


class DirectionalFieldEpisode(Stage5Episode):
    """Stage 5 A_H1 episode with the directional contrast block appended."""

    def __init__(self, config, distance, snapshot, rng):
        super().__init__(config, distance, "A_H1", snapshot, rng)

    @property
    def obs_dim(self) -> int:
        return OBS_DIM_B

    def _obs_frame(self) -> np.ndarray:
        frame32 = super()._obs_frame()
        if frame32.shape != (32,):
            raise ValueError(f"unexpected base frame shape {frame32.shape}")
        feats = directional_contrast_features(frame32)
        out = np.concatenate([frame32.astype(np.float32), feats]).astype(np.float32)
        if out.shape != (OBS_DIM_B,):
            raise ValueError(f"unexpected Arm B observed shape {out.shape}")
        return out

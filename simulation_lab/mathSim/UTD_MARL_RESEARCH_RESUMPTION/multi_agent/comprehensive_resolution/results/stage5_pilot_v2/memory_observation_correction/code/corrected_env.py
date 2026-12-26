"""Isolated experimental wrapper: exact-float64 memory observation with the
original non-memory observation fields and all environment/reward dynamics
unchanged.

Only the numerical representation of the five local memory features changes.
The receiver's sensor radius/local coverage (self, N, S, W, E) is unchanged.
"""
from __future__ import annotations

import numpy as np

from stage5.env_wrapper import Stage5Episode

from .common import (FRAME_DIM, LOCAL_CELL_OFFSETS, MEMORY_OFFSET_IN_BLOCK,
                     PRIMARY_REPRESENTATION, corrected_memory_transform)


class CorrectedMemoryEpisode(Stage5Episode):
    """Stage 5 A_H1 episode whose memory obs uses exact float64 substrate values."""

    def __init__(self, config, distance, snapshot, rng,
                 representation: str = PRIMARY_REPRESENTATION):
        self.representation = str(representation)
        super().__init__(config, distance, "A_H1", snapshot, rng)

    def _obs_frame(self) -> np.ndarray:
        raw = np.asarray(self.env._obs_single(1), dtype=np.float32).copy()
        x, y = int(self.env.pos[1][0]), int(self.env.pos[1][1])
        for b, (dx, dy) in enumerate(LOCAL_CELL_OFFSETS):
            cx, cy = x + dx, y + dy
            if 0 <= cx < int(self.env.w) and 0 <= cy < int(self.env.h):
                exact_m = np.float64(self.env.grid.states[(cx, cy)].memory)
                raw[b * 6 + MEMORY_OFFSET_IN_BLOCK] = corrected_memory_transform(
                    np.asarray([exact_m], dtype=np.float64), self.representation)[0]
            else:
                raw[b * 6 + MEMORY_OFFSET_IN_BLOCK] = np.float32(0.0)
        return raw.astype(np.float32)

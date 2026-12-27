"""Episode wrapper for A/B/C/D usability-information intervention.

Subclasses the frozen pilot-v2 PilotEpisode without modifying it.  Dynamics,
snapshot restoration, sender schedule, reward computation and termination are
inherited unchanged; the only intervention is appending one feature to the
observation vector for B/C.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np

from stage5_pilot_v2.env_v2 import PilotEpisode

from .common import CONDITIONS, HORIZON, is_target_usable, make_c_stream


class UsabilityInformationEpisode(PilotEpisode):
    def __init__(self, condition_key: str, config: Dict[str, Any], distance: int,
                 snapshot: Dict[str, np.ndarray], rng: np.random.RandomState,
                 reward_mode: str = "target_harvest_shaped",
                 split: str = "train", training_seed: int = 0,
                 c_marginal_rate: Optional[float] = None):
        if condition_key not in CONDITIONS:
            raise ValueError(f"unknown experiment condition {condition_key!r}")
        spec = CONDITIONS[condition_key]
        self.experiment_condition = condition_key
        self.experiment_spec = spec
        self.feature_mode = spec["observation_mode"]
        self.feature_dim = 1 if int(spec["obs_dim"]) == 33 else 0
        self._frame_call_index = 0
        self._frame_feature_values: list[float] = []
        self.split = str(split)
        self.training_stream_seed = int(training_seed)
        self.config_id = str(config.get("id", ""))
        self._c_stream: Optional[np.ndarray] = None
        if self.feature_mode == "shuffled_usability_control":
            if c_marginal_rate is None:
                raise ValueError("C condition requires c_marginal_rate from preflight")
            self.c_marginal_rate = float(c_marginal_rate)
            self._c_stream = make_c_stream(
                self.c_marginal_rate, self.split, self.training_stream_seed,
                self.config_id, int(distance), HORIZON,
            )
        else:
            self.c_marginal_rate = None
        # Base pilot condition supplies the existing observation and dynamics.
        # A/B/C all use UTD_RAW; D uses the existing PRIVILEGED channel.
        base_condition = str(spec["base_pilot_condition"])
        super().__init__(config, int(distance), base_condition, snapshot, rng,
                         reward_mode=reward_mode)

    def _pre_target_usable_now(self) -> bool:
        st = self.env.grid.states[self.target]
        return is_target_usable(st.activation, st.memory)

    def _obs_frame(self) -> np.ndarray:
        base = super()._obs_frame()
        idx = self._frame_call_index
        self._frame_call_index += 1
        if base.shape != (32,):
            raise ValueError(f"unexpected base observation shape {base.shape}")
        mode = self.feature_mode
        if mode == "current" or mode == "privileged_reference":
            feature = float("nan")
            self._frame_feature_values.append(feature)
            return base.astype(np.float32)
        if mode == "usability_information":
            feature = 1.0 if self._pre_target_usable_now() else 0.0
            self._frame_feature_values.append(feature)
            return np.concatenate([base.astype(np.float32),
                                   np.asarray([feature], dtype=np.float32)])
        if mode == "shuffled_usability_control":
            assert self._c_stream is not None
            feature = float(self._c_stream[idx]) if idx < len(self._c_stream) else 0.0
            self._frame_feature_values.append(feature)
            return np.concatenate([base.astype(np.float32),
                                   np.asarray([feature], dtype=np.float32)])
        raise RuntimeError(f"unhandled observation mode {mode!r}")

    @property
    def obs_dim(self) -> int:
        return int(self.experiment_spec["obs_dim"])

    def step(self, a_receiver: int) -> Tuple[float, Dict[str, Any]]:
        decision_idx = int(self.steps)
        reward, info = super().step(int(a_receiver))
        pre_usable = is_target_usable(info["target_pre"][0], info["target_pre"][1])
        post_usable = bool(info["target_usable"])
        if decision_idx < len(self._frame_feature_values):
            feature = float(self._frame_feature_values[decision_idx])
        else:
            feature = float("nan")
        info = dict(info)
        info["experiment_condition"] = self.experiment_condition
        info["pre_target_usable"] = bool(pre_usable)
        info["post_target_usable"] = bool(post_usable)
        info["target_usable"] = bool(post_usable)  # preserve base pilot field
        info["obs_usability_feature"] = feature
        info["harvest_selected"] = bool(int(a_receiver) == 0)
        info["at_target_pre"] = bool(tuple(info["pre_pos_r"]) == tuple(self.target))
        info["at_target_post"] = bool(tuple(info["post_pos_r"]) == tuple(self.target))
        info["harvest_at_usable_target_pre"] = bool(
            info["harvest_selected"] and info["at_target_pre"] and pre_usable)
        info["harvest_at_unusable_target_pre"] = bool(
            info["harvest_selected"] and info["at_target_pre"] and not pre_usable)
        info["harvest_at_usable_target_post"] = bool(
            info["harvest_selected"] and info["at_target_post"] and post_usable)
        info["harvest_at_unusable_target_post"] = bool(
            info["harvest_selected"] and info["at_target_post"] and not post_usable)
        return float(reward), info

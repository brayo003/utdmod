"""Environment adapter over the canonical shared-substrate MARL environment."""
from __future__ import annotations

import copy
from typing import Any, Dict, Mapping, Optional, Sequence

import numpy as np

from .bootstrap import install_canonical_path

install_canonical_path()

import stagec_backend as _stagec  # noqa: E402
import ma_env as _ma_env  # noqa: E402
from .config import load_config, validate_config, environment_kwargs  # noqa: E402
from .substrate import Substrate  # noqa: E402

_ENV_KEYS = {
    "grid_size", "n_agents", "max_steps", "impulse_magnitude",
    "resource_regen_rate", "harvest_yield", "coupling", "kappa_cap",
    "kappa_regen", "M_ref", "shadow_sender", "obs_mode", "suppress_agents",
}
_ARMS = ("A", "B", "C", "D")


class UTDEnvironment:
    """Convenience adapter exposing reset/step/observe plus snapshot support.

    Arm meanings are the canonical research arms:
      A shared full UTD; B private substrates; C scrambled coupling input;
      D sender-contribution removed.
    The wrapper does not change observations, reward calculation, step order,
    collision handling, or substrate integration.
    """

    def __init__(self, config: Any = "reference", arm: str = "A", *,
                 backend: Optional[str] = None, seed: Optional[int] = None,
                 **overrides: Any):
        if arm not in _ARMS:
            raise ValueError(f"arm must be one of {_ARMS}, got {arm!r}")
        if isinstance(config, Mapping):
            cfg = copy.deepcopy(dict(config))
            validate_config(cfg, allow_experimental=(cfg.get("profile") == "experimental"))
            env_kwargs = environment_kwargs(cfg) if cfg.get("profile") != "experimental" else copy.deepcopy(cfg["environment"])
        else:
            cfg = load_config(config)
            env_kwargs = environment_kwargs(cfg)
        unknown = set(overrides) - _ENV_KEYS
        if unknown:
            raise ValueError(f"unknown environment overrides: {sorted(unknown)}")
        env_kwargs.update(copy.deepcopy(overrides))
        if seed is not None:
            env_kwargs["seed"] = int(seed)
        if "grid_size" in env_kwargs:
            env_kwargs["grid_size"] = tuple(int(v) for v in env_kwargs["grid_size"])
        if env_kwargs.get("suppress_agents") is not None:
            env_kwargs["suppress_agents"] = tuple(int(v) for v in env_kwargs["suppress_agents"])
        chosen_backend = backend or cfg["backend"]
        if chosen_backend not in ("accelerated", "reference"):
            raise ValueError("backend must be 'accelerated' or 'reference'")
        _stagec.activate(chosen_backend)
        self.config = cfg
        self.profile = cfg.get("profile", "custom")
        self.backend = chosen_backend
        self.arm = arm
        self.seed = int(env_kwargs.get("seed", 0))
        self._env_kwargs = copy.deepcopy(env_kwargs)
        self._env = _ma_env.make_ma_env(arm=arm, **env_kwargs)

    # ------------------------------------------------------------------ basic API
    def reset(self) -> Sequence[np.ndarray]:
        return self._env.reset()

    def step(self, actions: Sequence[int]) -> tuple:
        actions = [int(a) for a in actions]
        if len(actions) != self._env.n_agents:
            raise ValueError(f"expected {self._env.n_agents} actions, got {len(actions)}")
        if any(a < 0 or a >= self._env.n_actions for a in actions):
            raise ValueError("each action must be in 0..5")
        return self._env.step(actions)

    def observe(self) -> Sequence[np.ndarray]:
        return [np.asarray(o, dtype=np.float32).copy() for o in self._env._obs_all()]

    def get_state(self, include_substrate: bool = False) -> Dict[str, Any]:
        state: Dict[str, Any] = {
            "profile": self.profile,
            "arm": self.arm,
            "backend": self.backend,
            "seed": self.seed,
            "t": int(self._env.t),
            "max_steps": int(self._env.max_steps),
            "grid_size": [int(self._env.w), int(self._env.h)],
            "n_agents": int(self._env.n_agents),
            "positions": [[int(x), int(y)] for x, y in self._env.pos],
            "resource": np.asarray(self._env.resource, dtype=np.float64).tolist(),
            "last_records": copy.deepcopy(self._env.last_records),
        }
        if include_substrate:
            state["substrate"] = self._substrate_snapshot()
        return state

    # ------------------------------------------------------------------ properties
    @property
    def n_agents(self) -> int:
        return int(self._env.n_agents)

    @property
    def n_actions(self) -> int:
        return int(self._env.n_actions)

    @property
    def obs_dim(self) -> int:
        return int(self._env.obs_dim)

    @property
    def max_steps(self) -> int:
        return int(self._env.max_steps)

    @property
    def grid_size(self) -> tuple[int, int]:
        return int(self._env.w), int(self._env.h)

    @property
    def unwrapped(self):
        """The underlying canonical environment object (read/write for advanced use)."""
        return self._env

    # ------------------------------------------------------------------ snapshot/restore
    def _substrate_snapshot(self) -> Dict[str, Any]:
        helper = Substrate(self.grid_size, self.backend)
        helper.grid = self._env.grid
        helper.p = self._env.grid.p
        return helper.snapshot()

    def snapshot(self) -> Dict[str, Any]:
        """Snapshot shared-substrate environment state. Private/shadow arms are rejected."""
        if getattr(self._env, "substrate_mode", "shared") != "shared":
            raise NotImplementedError("snapshot/restore is implemented for shared-substrate arms only")
        if getattr(self._env, "shadow_sender", False):
            raise NotImplementedError("snapshot/restore does not support shadow-sender instrumentation")
        return {
            "format": "utd_marl.environment.snapshot/1",
            "config": copy.deepcopy(self.config),
            "arm": self.arm,
            "backend": self.backend,
            "overrides": copy.deepcopy({k: v for k, v in self._env_kwargs.items() if k != "seed"}),
            "t": int(self._env.t),
            "positions": [[int(x), int(y)] for x, y in self._env.pos],
            "resource": np.asarray(self._env.resource, dtype=np.float64).tolist(),
            "substrate": self._substrate_snapshot(),
            "last_records": copy.deepcopy(self._env.last_records),
        }

    def restore(self, snapshot: Mapping[str, Any]) -> None:
        """Restore a snapshot produced by :meth:`snapshot`."""
        if snapshot.get("format") != "utd_marl.environment.snapshot/1":
            raise ValueError("unsupported environment snapshot format")
        if snapshot.get("arm") != self.arm or snapshot.get("backend") != self.backend:
            raise ValueError("snapshot arm/backend does not match this environment")
        if list(snapshot.get("substrate", {}).get("grid_size", [])) != list(self.grid_size):
            raise ValueError("snapshot grid size does not match this environment")
        self.reset()
        helper = Substrate(self.grid_size, self.backend)
        helper.restore_snapshot(snapshot["substrate"])
        self._env.grid = helper.grid
        self._env.p = helper.p
        self._env.pos = [tuple(int(v) for v in pos) for pos in snapshot["positions"]]
        self._env.resource = np.asarray(snapshot["resource"], dtype=np.float64).copy()
        self._env.t = int(snapshot["t"])
        self._env.last_records = copy.deepcopy(snapshot.get("last_records", []))
        self._env._private_grids = None
        self._env._shadow_grid = None

    def save_snapshot(self, path: str) -> None:
        import json
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self.snapshot(), handle, indent=2, sort_keys=True)
            handle.write("\n")

    def load_snapshot(self, path: str) -> None:
        import json
        with open(path, "r", encoding="utf-8") as handle:
            self.restore(json.load(handle))


def make_environment(config: Any = "reference", arm: str = "A", **overrides: Any) -> UTDEnvironment:
    """Factory mirroring ``UTDEnvironment`` for symmetry with ``make_ma_env``."""
    return UTDEnvironment(config=config, arm=arm, **overrides)

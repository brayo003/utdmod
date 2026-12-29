"""Minimal agent protocol implementations for examples and tests."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence

import numpy as np


class Agent(ABC):
    """Base class for deterministic or stateful agents."""

    def reset(self) -> None:
        return None

    @abstractmethod
    def act(self, observation: np.ndarray, info: Optional[Dict[str, Any]] = None) -> int:
        raise NotImplementedError

    def metadata(self) -> Dict[str, Any]:
        return {"class": type(self).__name__}


class RandomAgent(Agent):
    """Uniform random action agent with its own reproducible RNG."""

    def __init__(self, seed: int = 0, n_actions: int = 6):
        self.seed = int(seed)
        self.n_actions = int(n_actions)
        self._rng = np.random.RandomState(self.seed)

    def reset(self) -> None:
        self._rng = np.random.RandomState(self.seed)

    def act(self, observation: np.ndarray, info: Optional[Dict[str, Any]] = None) -> int:
        return int(self._rng.randint(0, self.n_actions))

    def metadata(self) -> Dict[str, Any]:
        return {"class": "RandomAgent", "seed": self.seed, "n_actions": self.n_actions}


class ScriptedAgent(Agent):
    """Cycles through a fixed action sequence, or calls a supplied policy function."""

    def __init__(self, actions: Optional[Sequence[int]] = None,
                 policy: Optional[Callable[[np.ndarray, Optional[Dict[str, Any]]], int]] = None):
        if actions is None and policy is None:
            raise ValueError("provide actions or policy")
        self.actions: List[int] = [int(a) for a in (actions or [])]
        self.policy = policy
        self._i = 0

    def reset(self) -> None:
        self._i = 0

    def act(self, observation: np.ndarray, info: Optional[Dict[str, Any]] = None) -> int:
        if self.policy is not None:
            return int(self.policy(observation, info))
        if not self.actions:
            raise RuntimeError("empty scripted action list")
        action = self.actions[self._i % len(self.actions)]
        self._i += 1
        return int(action)

    def metadata(self) -> Dict[str, Any]:
        return {"class": "ScriptedAgent", "actions": list(self.actions), "has_policy": self.policy is not None}


class RestAgent(Agent):
    """Always selects REST (action 1). Useful as a deterministic baseline companion."""

    def act(self, observation: np.ndarray, info: Optional[Dict[str, Any]] = None) -> int:
        return 1

    def metadata(self) -> Dict[str, Any]:
        return {"class": "RestAgent"}

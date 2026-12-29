"""Small protocol definitions for environment and agent adapters."""
from __future__ import annotations

from typing import Any, Dict, Protocol, Sequence, Tuple, runtime_checkable

import numpy as np

Observation = np.ndarray


@runtime_checkable
class EnvironmentProtocol(Protocol):
    """Minimal environment interface used by examples and tests."""

    def reset(self) -> Sequence[Observation]:
        ...

    def step(self, actions: Sequence[int]) -> Tuple[Sequence[Observation], Sequence[float], Sequence[bool], Dict[str, Any]]:
        ...

    def observe(self) -> Sequence[Observation]:
        ...

    def get_state(self) -> Dict[str, Any]:
        ...


@runtime_checkable
class AgentProtocol(Protocol):
    """Minimal stateless-or-stateful agent interface."""

    def reset(self) -> None:
        ...

    def act(self, observation: Observation, info: Dict[str, Any] | None = None) -> int:
        ...

"""UTD-MARL standalone research package (release 0.1.0).

The package wraps the validated frozen substrate and environment stack in stable
interfaces without changing any UTD equation, coefficient, integration order,
observation, reward, or validated condition.
"""
from __future__ import annotations

from .bootstrap import install_canonical_path

install_canonical_path()

from .config import CONFIG_NAMES, load_config, validate_config  # noqa: E402
from .substrate import Substrate  # noqa: E402
from .environment import UTDEnvironment, make_environment  # noqa: E402
from .agents import Agent, RandomAgent, ScriptedAgent, RestAgent  # noqa: E402

__version__ = "0.1.0"
__all__ = [
    "Agent", "CONFIG_NAMES", "RandomAgent", "RestAgent", "ScriptedAgent",
    "Substrate", "UTDEnvironment", "load_config", "make_environment",
    "validate_config", "__version__",
]

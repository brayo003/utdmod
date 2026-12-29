"""Configuration loading and validation.

Profiles shipped in ``utd_marl/configs`` are data-only. Reference, training, and
evaluation profiles preserve the validated model defaults. The experimental
profile is an explicit, disabled template and cannot activate unvalidated
controls through :func:`environment_kwargs`.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict, Union

CONFIG_NAMES = ("reference", "training", "evaluation", "experimental")
_CONFIG_DIR = Path(__file__).resolve().parent / "configs"

_ENV_ALLOWED = {
    "grid_size", "n_agents", "max_steps", "impulse_magnitude",
    "resource_regen_rate", "harvest_yield", "coupling", "kappa_cap",
    "kappa_regen", "M_ref", "shadow_sender", "obs_mode", "suppress_agents",
}
_PROFILES_VALIDATED = {"reference", "training", "evaluation"}
_ALLOWED_REWARD = {
    "resource": 1.0, "degradation": -0.5, "recovery": 0.3, "survival": 0.01,
    "initial_resource": 100.0,
}
_ALLOWED_ACTIONS = ["HARVEST", "REST", "MOVE_N", "MOVE_S", "MOVE_E", "MOVE_W"]


def _path_for(spec: Union[str, Path]) -> Path:
    if isinstance(spec, Path):
        return spec
    if spec in CONFIG_NAMES:
        return _CONFIG_DIR / f"{spec}.json"
    p = Path(spec)
    if p.suffix != ".json":
        p = p.with_suffix(".json")
    return p if p.exists() else _CONFIG_DIR / p.name


def load_config(spec: Union[str, Path] = "reference") -> Dict[str, Any]:
    """Load a bundled profile name or a JSON file path."""
    path = _path_for(spec)
    if not path.exists():
        raise FileNotFoundError(f"config not found: {path}")
    with open(path, "r", encoding="utf-8") as handle:
        cfg = json.load(handle)
    return cfg


def validate_config(cfg: Dict[str, Any], *, allow_experimental: bool = False) -> bool:
    """Validate structure and protective invariants. Raises ValueError on failure."""
    if not isinstance(cfg, dict):
        raise ValueError("config must be a JSON object")
    for key in ("schema_version", "profile", "status", "backend", "environment", "model_invariants"):
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    if cfg["schema_version"] != 1:
        raise ValueError("unsupported config schema_version")
    if cfg["backend"] not in ("accelerated", "reference"):
        raise ValueError("backend must be 'accelerated' or 'reference'")
    profile = cfg["profile"]
    if profile in _PROFILES_VALIDATED:
        if cfg["status"] not in ("validated_reference", "validated_training_envelope", "validated_evaluation_envelope"):
            raise ValueError(f"unexpected status for {profile}: {cfg['status']}")
    elif profile == "experimental":
        if not allow_experimental:
            raise ValueError("experimental profile is a disabled template; pass allow_experimental=True only for inspection")
    else:
        raise ValueError(f"unknown profile: {profile}")

    env = cfg["environment"]
    if not isinstance(env, dict):
        raise ValueError("environment must be an object")
    unknown = set(env) - _ENV_ALLOWED
    if unknown:
        raise ValueError(f"unknown environment keys: {sorted(unknown)}")
    if list(env.get("grid_size", [])) != [int(env["grid_size"][0]), int(env["grid_size"][1])]:
        raise ValueError("grid_size must be two integers")
    if int(env["n_agents"]) < 1 or int(env["max_steps"]) < 1:
        raise ValueError("n_agents and max_steps must be positive")
    if env.get("obs_mode", "full") not in ("full", "m_ablation", "resource_only"):
        raise ValueError("unsupported obs_mode")

    inv = cfg["model_invariants"]
    if inv.get("utd_equations_modified") is not False:
        raise ValueError("UTD equations must not be marked modified")
    if inv.get("validated_parameters_preserved") is not True:
        raise ValueError("validated parameter preservation must be true")
    if inv.get("actions") != _ALLOWED_ACTIONS:
        raise ValueError("action encoding differs from validated encoding")
    reward = inv.get("reward_coefficients", {})
    for k, v in _ALLOWED_REWARD.items():
        if float(reward.get(k, float("nan"))) != v:
            raise ValueError(f"reward coefficient {k} differs from validated value {v}")
    if inv.get("observation_dim") != 32:
        raise ValueError("observation_dim must be 32")

    if profile == "experimental":
        controls = cfg.get("future_experimental_controls", {})
        if controls.get("enabled") is not False or controls.get("implemented") is not False:
            raise ValueError("experimental controls must remain disabled and unimplemented in this release")
    return True


def environment_kwargs(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Return kwargs accepted by canonical ``make_ma_env`` after validation."""
    validate_config(cfg)
    env = copy.deepcopy(cfg["environment"])
    env["grid_size"] = tuple(int(v) for v in env["grid_size"])
    if env.get("suppress_agents") is not None:
        env["suppress_agents"] = tuple(int(v) for v in env["suppress_agents"])
    return {k: v for k, v in env.items() if k in _ENV_ALLOWED}


def config_summary(spec: Union[str, Path] = "reference") -> Dict[str, Any]:
    cfg = load_config(spec)
    validate_config(cfg, allow_experimental=(cfg.get("profile") == "experimental"))
    return {
        "profile": cfg["profile"], "status": cfg["status"], "backend": cfg["backend"],
        "environment": cfg["environment"], "provenance": cfg.get("provenance", {}),
    }

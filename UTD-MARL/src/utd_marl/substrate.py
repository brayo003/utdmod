"""Stable wrapper around the canonical frozen UTD substrate."""
from __future__ import annotations

import copy
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping, Optional, Sequence, Tuple

import numpy as np

from .bootstrap import install_canonical_path

install_canonical_path()

import java_faithful_substrate as _ref  # noqa: E402
import accelerated_substrate as _acc  # noqa: E402
import stagec_backend as _stagec  # noqa: E402

FIELD_NAMES = (
    "activation", "memory", "transport", "fieldDepth", "baseline", "externalInput",
    "structuralResistance", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
    "activationExposure", "flowExposure", "extentE",
)
SNAPSHOT_FORMAT = "utd_marl.substrate.snapshot/1"
DEFAULT_BACKEND = "accelerated"


def canonical_digests() -> Dict[str, str]:
    """Return SHA-256 digests of the packaged canonical modules."""
    base = Path(__file__).resolve().parent / "_canonical"
    names = (
        "java_faithful_substrate.py", "accelerated_substrate.py", "stagec_backend.py",
        "faithful_marl_env.py", "phase8_stage3_env.py", "ma_env.py",
    )
    import hashlib
    out = {}
    for name in names:
        h = hashlib.sha256()
        with open(base / name, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 16), b""):
                h.update(chunk)
        out[name] = h.hexdigest()
    return out


class Substrate:
    """Thin interface to the unmodified canonical UTD grid implementation.

    The wrapper only manages lifecycle, interaction routing, state access and
    serialization. Equation evaluation is always delegated to the canonical
    ``Grid.integrate`` (reference) or ``AccelGrid.integrate`` (accelerated).
    """

    def __init__(self, grid_size: Sequence[int] = (32, 32), backend: str = DEFAULT_BACKEND,
                 params: Optional[Mapping[str, float]] = None):
        if backend not in ("accelerated", "reference"):
            raise ValueError("backend must be 'accelerated' or 'reference'")
        if len(grid_size) != 2 or int(grid_size[0]) < 1 or int(grid_size[1]) < 1:
            raise ValueError("grid_size must be two positive integers")
        self.backend = backend
        self.w, self.h = int(grid_size[0]), int(grid_size[1])
        self.coords = [(x, y) for x in range(self.w) for y in range(self.h)]
        if backend == "accelerated":
            got = _stagec.accelerated_sha256()
            if got != _stagec.ADOPTED_ACCEL_SHA256:
                raise RuntimeError(
                    "accelerated backend digest mismatch: "
                    f"{got} != {_stagec.ADOPTED_ACCEL_SHA256}"
                )
        self.p = self._make_params(params)
        self.grid = self._new_grid()

    @staticmethod
    def _make_params(overrides: Optional[Mapping[str, float]] = None) -> "_ref.JParams":
        if not overrides:
            return _ref.JParams()
        valid_fields = {f.name for f in _ref.JParams.__dataclass_fields__.values()}
        unknown = set(overrides) - valid_fields
        if unknown:
            raise ValueError(f"unknown JParams fields: {sorted(unknown)}")
        # Custom parameter overrides are an extension hook only. The reference
        # profiles never pass overrides, preserving validated parameters.
        return _ref.JParams(**{k: float(v) for k, v in overrides.items()})

    def _new_grid(self):
        if self.backend == "accelerated":
            return _acc.AccelGrid(self.coords, self.p)
        return _ref.Grid(self.coords, self.p)

    def reset(self) -> None:
        """Reset all cells to canonical default State values."""
        self.grid = self._new_grid()

    def advance(self, impulses: Optional[Mapping[Tuple[int, int], float]] = None,
                extents: Optional[Mapping[Tuple[int, int], float]] = None) -> None:
        """Advance one synchronous UTD integration step with per-cell impulse/extent."""
        impulses = impulses or {}
        extents = extents or {}
        for pos, value in list(impulses.items()) + list(extents.items()):
            self._check_pos(pos)
            if not np.isfinite(float(value)) or float(value) < 0.0:
                raise ValueError(f"impulse/extent at {pos} must be finite and non-negative")
        self.grid.integrate(lambda p: float(impulses.get(p, 0.0)),
                            lambda p: float(extents.get(p, 0.0)))

    def step(self, impulses: Optional[Mapping[Tuple[int, int], float]] = None,
             extents: Optional[Mapping[Tuple[int, int], float]] = None) -> None:
        """Alias for :meth:`advance`."""
        self.advance(impulses, extents)

    def apply_interaction(self, pos: Tuple[int, int], impulse: float = 0.12,
                          extent: float = 1.0) -> None:
        """Apply an interaction at one cell and integrate the full grid once."""
        self._check_pos(pos)
        self.advance({tuple(pos): float(impulse)}, {tuple(pos): float(extent)})

    def _check_pos(self, pos: Tuple[int, int]) -> None:
        pos = (int(pos[0]), int(pos[1]))
        if not (0 <= pos[0] < self.w and 0 <= pos[1] < self.h):
            raise ValueError(f"position out of bounds for grid {(self.w, self.h)}: {pos}")

    @staticmethod
    def _state_dict(state: Any) -> Dict[str, float]:
        return {name: float(getattr(state, name)) for name in FIELD_NAMES}

    def get_state(self, pos: Optional[Tuple[int, int]] = None) -> Dict[str, Any]:
        """Return one cell's full substrate state (or all cells when pos is None)."""
        if pos is not None:
            self._check_pos(pos)
            x, y = int(pos[0]), int(pos[1])
            out = self._state_dict(self.grid.states[(x, y)])
            out.update({"x": x, "y": y, "backend": self.backend})
            return out
        return self.get_spatial_state()

    def get_spatial_state(self) -> Dict[str, Any]:
        """Return a JSON-serializable snapshot of every cell's state."""
        cells = []
        for y in range(self.h):
            for x in range(self.w):
                cell = self._state_dict(self.grid.states[(x, y)])
                cell.update({"x": x, "y": y})
                cells.append(cell)
        return {
            "format": SNAPSHOT_FORMAT,
            "backend": self.backend,
            "grid_size": [self.w, self.h],
            "cells": cells,
        }

    def field_array(self, name: str) -> np.ndarray:
        """Return an (H, W) float64 copy of a substrate field."""
        if name not in FIELD_NAMES:
            raise ValueError(f"unknown field: {name}")
        out = np.empty((self.h, self.w), dtype=np.float64)
        if self.backend == "accelerated":
            arr = self.grid.field_arrays()[name]
            out[:, :] = arr[:self.w, :self.h].T
        else:
            for y in range(self.h):
                for x in range(self.w):
                    out[y, x] = float(getattr(self.grid.states[(x, y)], name))
        return out

    def snapshot(self) -> Dict[str, Any]:
        """JSON-serializable full grid snapshot including parameter values."""
        cells = []
        for y in range(self.h):
            for x in range(self.w):
                cell = self._state_dict(self.grid.states[(x, y)])
                cell.update({"x": x, "y": y})
                cells.append(cell)
        return {
            "format": SNAPSHOT_FORMAT,
            "backend": self.backend,
            "grid_size": [self.w, self.h],
            "params": asdict(self.p),
            "cells": cells,
        }

    def restore_snapshot(self, snapshot: Mapping[str, Any]) -> None:
        """Restore a snapshot created by :meth:`snapshot` into this substrate."""
        if snapshot.get("format") != SNAPSHOT_FORMAT:
            raise ValueError("unsupported substrate snapshot format")
        if list(snapshot.get("grid_size", [])) != [self.w, self.h]:
            raise ValueError("snapshot grid_size does not match this substrate")
        params = snapshot.get("params", {})
        if params:
            self.p = self._make_params(params)
        states = {}
        for cell in snapshot.get("cells", []):
            pos = (int(cell["x"]), int(cell["y"]))
            self._check_pos(pos)
            fields = {name: float(cell[name]) for name in FIELD_NAMES}
            states[pos] = _ref.State(**fields)
        if len(states) != len(self.coords):
            raise ValueError("snapshot is missing cells")
        self.grid = self._new_grid()
        for pos, state in states.items():
            self.grid.states[pos] = state
        if self.backend == "accelerated":
            # Rebuild the authoritative array backend from the restored states.
            self.grid = _acc.AccelGrid.from_states(self.coords, self.p, states)

    def save_snapshot(self, path: str | Path) -> Path:
        import json
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.snapshot(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return path

    def load_snapshot(self, path: str | Path) -> None:
        import json
        self.restore_snapshot(json.loads(Path(path).read_text(encoding="utf-8")))

    def params_dict(self) -> Dict[str, Any]:
        return asdict(self.p)

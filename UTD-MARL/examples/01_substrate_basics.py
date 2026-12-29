#!/usr/bin/env python3
"""Example 1: canonical substrate lifecycle, interaction, and snapshot restore."""
from __future__ import annotations

import numpy as np

from utd_marl import Substrate


def main() -> None:
    sub = Substrate(grid_size=(8, 8), backend="accelerated")
    print("backend:", sub.backend, "grid:", (sub.w, sub.h))
    before = sub.get_state((3, 4))
    sub.apply_interaction((3, 4), impulse=0.12, extent=1.0)
    after = sub.get_state((3, 4))
    print("activation/memory/depth before:",
          round(before["activation"], 6), round(before["memory"], 6), round(before["fieldDepth"], 6))
    print("activation/memory/depth after: ",
          round(after["activation"], 6), round(after["memory"], 6), round(after["fieldDepth"], 6))

    snap = sub.snapshot()
    for _ in range(5):
        sub.advance({(4, 4): 0.12}, {(4, 4): 1.0})
    moved = sub.get_state((3, 4))
    sub.restore_snapshot(snap)
    restored = sub.get_state((3, 4))
    assert restored == after, "snapshot restore must recover exact cell state"
    print("snapshot round-trip exact; moved memory differed by:",
          f"{abs(moved['memory'] - restored['memory']):.3e}")

    mem = sub.field_array("memory")
    print("memory field shape:", mem.shape, "max:", f"{float(np.max(mem)):.6f}")
    spatial = sub.get_spatial_state()
    print("spatial cells:", len(spatial["cells"]), "format:", spatial["format"])


if __name__ == "__main__":
    main()

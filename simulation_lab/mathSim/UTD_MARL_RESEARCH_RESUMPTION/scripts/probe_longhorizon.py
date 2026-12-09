"""
probe_longhorizon.py — does field depth (D) ever reach the stability minimum (0.05)?

The steady-state scan showed D_eq ~ 0.005 after 600 integration steps (150s game time), far below
the stability gate requirement D >= 0.05. The depth ledger is designed to accumulate over long
timescales, so this probe runs much longer horizons and also exercises the extent ledger (one mined
block per step), which contributes depthLedgerExtentGain * E.

Read-only probe of the faithful port.
"""

import sys
from java_faithful_substrate import Grid

coords = [(x, z) for x in range(3) for z in range(3)]


def probe(impulse: float, extent_per_step: float, steps: int, label: str):
    g = Grid(coords)
    print(f"\n=== {label}: impulse={impulse}, extent/step={extent_per_step}, steps={steps} "
          f"({steps * 0.25 / 60:.1f} min game time) ===")
    print("{:>8} {:>9} {:>9} {:>9} {:>8} {:>9} {:>9} {:>9}".format(
        "step", "A", "M", "D", "burst", "memSec", "stabSec", "E"))
    for e in range(1, steps + 1):
        g.integrate(lambda pos, i=impulse: i if pos == (1, 1) else 0.0,
                    lambda pos, x=extent_per_step: x if pos == (1, 1) else 0.0)
        if e % max(1, steps // 10) == 0 or e == 1:
            c = g.states[(1, 1)]
            print("{:8d} {:9.4f} {:9.4f} {:9.4f} {:8.4f} {:9.1f} {:9.1f} {:9.5f}".format(
                e, c.activation, c.memory, c.fieldDepth, c.burstEwma,
                c.memoryTimerSeconds, c.stabilityTimerSeconds, c.extentE))
    c = g.states[(1, 1)]
    reachable = c.fieldDepth >= 0.05
    print(f"--> D reached {c.fieldDepth:.4f}; stability D-minimum (0.05) reachable: {reachable}")
    return c


if __name__ == "__main__":
    # 20,000 steps = 5000s ~= 83 min game time
    probe(0.037, 0.0, 20000, "no extent (pure activation drive)")
    probe(0.037, 1.0, 20000, "with extent accrual (1 block/step)")

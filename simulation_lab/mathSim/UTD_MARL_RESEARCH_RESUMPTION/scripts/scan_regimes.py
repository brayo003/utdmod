"""
scan_regimes.py — steady-state regime scan over the faithful Java substrate.

Question: does any sustained external impulse magnitude simultaneously satisfy
    burst_ewma < 0.04        (stability burst ceiling)
    A >= 0.08                (stability activation minimum)
    M >= 0.03 and D >= 0.05  (stability memory/depth minimums)
which is the precondition for S formation (stabilityFormationGate > 0)?

This is a pure read-only probe of the faithful port.
"""

from java_faithful_substrate import Grid

coords = [(x, z) for x in range(3) for z in range(3)]

hdr = ("impulse", "A_eq", "M_eq", "D_eq", "burst", "memSec", "stabSec", "stableNow", "S_eq")
print("{:>8} {:>8} {:>8} {:>8} {:>8} {:>8} {:>8} {:>9} {:>8}".format(*hdr))
print("-" * 84)

for imp in [0.028, 0.030, 0.033, 0.035, 0.037, 0.040, 0.042, 0.046, 0.050, 0.060]:
    g = Grid(coords)
    for _ in range(1, 601):
        g.integrate(lambda pos, i=imp: i if pos == (1, 1) else 0.0, lambda pos: 0.0)
    c = g.states[(1, 1)]
    stable_now = (c.activation >= 0.08 and c.activation <= 1.0 and c.memory >= 0.03
                  and c.fieldDepth >= 0.05 and c.burstEwma < 0.04)
    print("{:8.3f} {:8.4f} {:8.4f} {:8.4f} {:8.4f} {:8.1f} {:8.1f} {:>9} {:8.4f}".format(
        imp, c.activation, c.memory, c.fieldDepth, c.burstEwma,
        c.memoryTimerSeconds, c.stabilityTimerSeconds, str(stable_now), c.structuralResistance))

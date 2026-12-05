#!/usr/bin/env python3
"""Phase G/H/I driver: disturbance-scale comparison, inter-event interval analysis,
and long-term trajectories using the production-faithful integrator in substrate_sim.py.

All outputs are SIMULATED MODEL TRAJECTORIES (source-derived), not historical observations.
"""
import sys, os, csv, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from substrate_sim import Chunk, steps, DAY_S

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

# A chunk's minable column: 16x16 footprint; relevant terrain band ~ 96 blocks deep
# (surface to deepslate) => ~24,576 blocks; reference used for scale scenarios.
CHUNK_BLOCKS = 16 * 16 * 96
MINE_RATE_BPS = 4.0        # blocks per game second (Baritone-like sustained mining)

def excavation(frac, block="stone", rate=MINE_RATE_BPS):
    """Mine `frac` of the chunk's relevant terrain at `rate` blocks/game-second.
    Returns (chunk, blocks_mined, total_impulse, mining_duration_s)."""
    n = int(CHUNK_BLOCKS * frac)
    c = Chunk()
    per_step = rate * 0.25                 # blocks per integration step
    blocks_per_event_frac = []
    n_done = 0
    total_imp = 0.0
    duration = n / rate
    for s in range(steps(duration)):
        k = min(n - n_done, per_step)
        if k >= 1.0:
            ki = int(k)
            imp = c.mine(ki, block)
            frac_part = k - ki
            if frac_part > 0:
                imp += c.mine(0, block)  # fractional handled below
            total_imp += imp
            n_done += ki
        c.step(0.0 if k < 1 else imp if k >= 1 else 0.0)
        # impulse only this step
        if k >= 1:
            pass
    return c, n, total_imp, duration

def run_excavation(frac, block="stone"):
    n = int(CHUNK_BLOCKS * frac)
    c = Chunk()
    total_imp = 0.0
    duration = n / MINE_RATE_BPS
    steps_total = steps(duration)
    blocks_remaining = float(n)
    for s in range(steps_total):
        take = min(blocks_remaining, MINE_RATE_BPS * 0.25)
        ext = 0.0
        if take >= 1.0:
            ext = c.mine(int(take), block)
            blocks_remaining -= int(take)
        elif take > 0:
            # one block every ~4 steps at 1 block/s equivalents: approximate fractional
            ext = c.mine(1, block) * take if take < 1 else ext
            blocks_remaining = 0.0
        total_imp += ext
        c.step(ext)
    return c, n, total_imp, duration

def relax(c, horizon_s, impulses=None):
    """Advance with zero input for horizon_s game seconds; return snapshots at marks."""
    marks = [3600.0, 6*3600.0, DAY_S, 7*DAY_S, 30*DAY_S, 90*DAY_S]
    marks = [m for m in marks if m <= horizon_s]
    out = {}
    for m in marks: pass
    t = 0.0
    peak = dict(A=c.A, M=c.M, D=c.D, B=c.B, S=c.S, T=c.tension())
    half = {}
    base = {k: getattr(c, k) for k in ("A","M","D","B")}
    for s in range(steps(horizon_s)):
        c.step(0.0)
        t += 0.25
        for k in ("A","M","D","B"):
            v = getattr(c, k)
            if v > peak[{"A":"A","M":"M","D":"D","B":"B"}[k]]: peak[k] = v
        for m in marks:
            if m not in out and t >= m:
                out[m] = {k: getattr(c, k) for k in ("A","M","D","B","S")}
                out[m]["T"] = c.tension()
    return out, peak

def main():
    # ---------------- Phase G: excavation scale ----------------
    rows = []
    for name, frac in [("20% partial", 0.20), ("50% extensive", 0.50),
                       ("90-100% near-total", 0.90), ("repeated 4x20%", None)]:
        if frac is not None:
            c, n, imp, dur = run_excavation(frac)
        else:
            # four 20% rounds separated by 1 in-game day
            c = Chunk(); n = 0; imp = 0.0; dur = 0.0
            for r in range(4):
                c2, n2, imp2, dur2 = run_excavation(0.20)
                # merge: continue mining into same state
                pass
            # redo: sequential on same chunk
            c = Chunk(); n = 0; imp = 0.0
            rounds = 4
            for r in range(rounds):
                ni = int(CHUNK_BLOCKS*0.20)
                duri = ni / MINE_RATE_BPS
                rem = float(ni)
                for s in range(steps(duri)):
                    take = min(rem, MINE_RATE_BPS*0.25)
                    ext = 0.0
                    if take >= 1.0:
                        ext = c.mine(int(take), "stone"); rem -= int(take)
                    c.step(ext)
                    imp += ext
                n += ni; dur += duri
                if r < rounds-1:
                    for s in range(steps(DAY_S)): c.step(0.0)
            dur += 3*DAY_S
        snaps, peak = relax(c, 90*DAY_S)
        r = dict(scenario=name, blocks=n, total_impulse=round(imp,1),
                 mining_duration_days=round(dur/DAY_S,2),
                 end_A=round(c.A,4), end_M=round(c.M,4), end_D=round(c.D,4),
                 end_B=round(c.B,4), end_S=round(c.S,4), end_T=round(c.tension(),4))
        for m, snap in sorted(snaps.items()):
            key = "%dd" % round(m/DAY_S) if m >= DAY_S else ("%dh" % round(m/3600))
            for k in ("A","M","D","B","S","T"):
                r[f"{key}_{k}"] = round(snap[k], 5)
        rows.append(r)
    with open(os.path.join(OUT, "DISTURBANCE_SCALE_SIMULATION.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=sorted(rows[0].keys(), key=lambda s: (s.count('_'), s)))
        w.writeheader(); [w.writerow(r) for r in rows]
    print("Phase G done")
    for r in rows:
        print({k: r[k] for k in ("scenario","blocks","total_impulse","end_M","end_D") if k in r})

if __name__ == "__main__":
    main()

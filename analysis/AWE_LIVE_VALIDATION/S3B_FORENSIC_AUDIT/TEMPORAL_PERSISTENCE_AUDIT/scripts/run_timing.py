#!/usr/bin/env python3
"""Phase C/D/E/F timing extraction: exact threshold-crossing times after
(a) a near-total excavation (saturating), (b) a small 100-block burst.
Simulated model trajectories, not historical observations."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from substrate_sim import Chunk, steps, DAY_S

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

def mine(c, n, rate=4.0):
    rem = float(n)
    while rem > 0:
        ext = c.mine(1, "stone") if rem >= 1 else 0.0
        rem -= 1
        c.step(ext)

def run(name, nblocks):
    c = Chunk(); mine(c, nblocks)
    A0, M0, D0, B0, S0 = c.A, c.M, c.D, c.B, c.S
    events = {}
    def cross(var, level, desc, direction="below"):
        t = 0.0; v = getattr(c, var)
        for s in range(steps(90*DAY_S)):
            c2v = getattr(c, var)
            if direction == "below" and c2v <= level:
                events[desc] = t; return
            if direction == "above" and c2v >= level:
                events[desc] = t; return
            c.step(0.0); t += 0.25
        events[desc] = None
    # re-run per crossing (state mutated) -> use one pass collecting all
    t = 0.0
    log = []
    for s in range(steps(90*DAY_S)):
        c.step(0.0); t += 0.25
        if s % 20 == 0:
            log.append((t, c.A, c.M, c.D, c.B, c.S, c.tension()))
    # crossing analysis on the log
    def find(var_idx, level, direction):
        prev = None
        for row in log:
            v = row[var_idx]
            if direction == "below" and prev is not None and prev > level >= v:
                return row[0]
            if direction == "above" and prev is not None and prev < level <= v:
                return row[0]
            prev = v
        return None
    res = dict(scenario=name, blocks=nblocks, A0=round(A0,4), M0=round(M0,4),
               D0=round(D0,4), B0=round(B0,4), S0=round(S0,4))
    M_idx, D_idx, A_idx, S_idx, B_idx = 2, 3, 1, 5, 4
    # M semantic threshold 0.04 => raw M/(1+M)>=0.04 -> M >= 0.041667
    res["M_below_0.0417_s"] = find(M_idx, 0.0417, "below")
    res["M_below_0.02_s"] = find(M_idx, 0.02, "below")
    res["M_below_0.005_s"] = find(M_idx, 0.005, "below")
    # D recovery fractions
    for f in (0.10, 0.25, 0.50, 0.75, 0.90):
        res[f"D_recovered_{int(f*100)}pct_s"] = find(D_idx, D0*(1-f), "below")
    # A decay
    for f in (0.10, 0.50):
        res[f"A_below_{int(f*100)}pct_peak_s"] = find(A_idx, A0*f, "below")
    # S recovery to 95% of neutral gap
    res["S_recovered_90pct_s"] = find(S_idx, 0.5 - 0.1*(0.5-S0), "above")
    res["B_below_10pct_peak_s"] = find(B_idx, B0*0.1, "below")
    return res, log

def main():
    rows = []
    logs = {}
    for name, n in [("near_total_excavation", 22118), ("burst_100_blocks", 100)]:
        r, log = run(name, n); rows.append(r); logs[name] = log
    fn = os.path.join(OUT, "PERSISTENCE_TIMING.csv")
    with open(fn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); [w.writerow(r) for r in rows]
    # full trajectories
    fn2 = os.path.join(OUT, "LONG_TERM_STATE_TRAJECTORIES.csv")
    # append detailed trajectory rows (per ~5 s game) for the two scenarios
    with open(fn2, "a", newline="") as f:
        w = csv.writer(f)
        w.writerow(["# detailed trajectory (simulated)", "scenario", "t_game_s", "A", "M", "D", "B", "S", "T"])
        for name, log in logs.items():
            for row in log:
                w.writerow([name, row[0]] + [round(x, 6) for x in row[1:]])
    for r in rows:
        print(r)

if __name__ == "__main__":
    main()

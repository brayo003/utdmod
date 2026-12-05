#!/usr/bin/env python3
"""Phase H: inter-event interval analysis. Identical disturbance bursts (100 stone blocks
at 4 blocks/s = 25 game seconds) repeated 5 times at a given interval, then pure relaxation.
Peak values during the 5-burst sequence and post-final-event states at 1h/6h/1d/7d/30d/90d.
"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from substrate_sim import Chunk, steps, DAY_S

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BURST_BLOCKS = 100
RATE = 4.0
# in-game time -> game seconds (1 in-game hour = 50 s, 1 in-game day = 1200 s)
INTERVALS = [("1 in-game min", 50/60), ("5 in-game min", 250/60), ("30 in-game min", 25.0),
             ("1 in-game hour", 50.0), ("6 in-game hours", 300.0), ("1 in-game day", 1200.0),
             ("7 in-game days", 8400.0), ("30 in-game days", 36000.0)]

def burst(c):
    imp_total = 0.0
    for s in range(steps(BURST_BLOCKS / RATE)):
        ext = c.mine(1, "stone")   # 1 block per step at 4 b/s
        imp_total += ext
        c.step(ext)
    return imp_total

def main():
    rows = []
    for label, iv in INTERVALS:
        c = Chunk()
        peaks = dict(A=0, M=0, D=0, B=0, T=0); Smin = 1.0
        for b in range(5):
            burst(c)
            peaks['A'] = max(peaks['A'], c.A); peaks['M'] = max(peaks['M'], c.M)
            peaks['D'] = max(peaks['D'], c.D); peaks['B'] = max(peaks['B'], c.B)
            peaks['T'] = max(peaks['T'], c.tension()); Smin = min(Smin, c.S)
            if b < 4:
                for s in range(steps(iv)): c.step(0.0)
        final = {k: getattr(c, k) for k in ("A","M","D","B","S")}
        final['T'] = c.tension()
        # relax
        # in-game horizons: 1 in-game hour = 50 game s
        marks = {"1h": 50.0, "6h": 300.0, "1d": DAY_S, "7d": 7*DAY_S,
                 "30d": 30*DAY_S, "90d": 90*DAY_S}
        post = {}
        t = 0.0
        for s in range(steps(90*DAY_S)):
            c.step(0.0); t += 0.25
            for k, m in marks.items():
                if k not in post and t >= m:
                    post[k] = {x: getattr(c, x) for x in ("A","M","D","B","S")}
                    post[k]['T'] = c.tension()
        r = dict(interval_label=label,
                 interval_game_seconds=iv,
                 interval_ticks=int(iv/0.05),
                 peak_A=round(peaks['A'],4), peak_M=round(peaks['M'],4),
                 peak_D=round(peaks['D'],4), peak_B=round(peaks['B'],4),
                 peak_T=round(peaks['T'],4), min_S=round(Smin,3),
                 final_A=round(final['A'],6), final_M=round(final['M'],5),
                 final_D=round(final['D'],5), final_B=round(final['B'],5),
                 final_S=round(final['S'],3), final_T=round(final['T'],5))
        for k in ("1h","6h","1d","7d","30d","90d"):
            p = post[k]
            for x in ("A","M","D","B","S","T"):
                r[f"post_{k}_{x}"] = round(p[x], 6)
        rows.append(r)
    fn = os.path.join(OUT, "INTER_EVENT_INTERVAL_ANALYSIS.csv")
    with open(fn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); [w.writerow(r) for r in rows]
    print("wrote", fn)
    for r in rows:
        print(r['interval_label'], "peakM=%.3f peakD=%.3f minS=%.2f post7d M=%.5f D=%.5f S=%.3f" %
              (r['peak_M'], r['peak_D'], r['min_S'], r['post_7d_M'], r['post_7d_D'], r['post_7d_S']))

if __name__ == "__main__":
    main()

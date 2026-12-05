#!/usr/bin/env python3
"""Phase G/I driver (fixed): excavation-scale comparison with end-of-mining state
plus relaxation snapshots at 1h, 6h, 1d, 7d, 30d, 90d. Production-faithful integrator.

All outputs are SIMULATED MODEL TRAJECTORIES (source-derived), not historical observations.
"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from substrate_sim import Chunk, steps, DAY_S

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CHUNK_BLOCKS = 16 * 16 * 96
MINE_RATE_BPS = 4.0
# in-game horizons: 1 in-game hour = 50 game s, 1 in-game day = 1200 game s
MARKS = [("1h", 50.0), ("6h", 300.0), ("1d", DAY_S), ("7d", 7*DAY_S),
         ("30d", 30*DAY_S), ("90d", 90*DAY_S)]

def mine_chunk(c, n_blocks, rate=MINE_RATE_BPS):
    total_imp = 0.0
    rem = float(n_blocks)
    while rem > 0:
        take = min(rem, rate * 0.25)
        ext = 0.0
        if take >= 1.0:
            k = int(take)
            ext = c.mine(k, "stone"); rem -= k
        else:
            # fractional block: one block every 1/rate/0.25 steps
            skip = int(round(1.0 / (rate * 0.25)))
            ext = c.mine(1, "stone"); rem -= 1.0
        total_imp += ext
        c.step(ext)
    return total_imp

def snapshot(c):
    d = {k: getattr(c, k) for k in ("A","M","D","B","S")}
    d["T"] = c.tension()
    return d

def relax_snapshots(c, horizon=90*DAY_S):
    post = {}
    t = 0.0
    for s in range(steps(horizon)):
        c.step(0.0); t += 0.25
        for name, m in MARKS:
            if name not in post and t >= m:
                post[name] = snapshot(c)
    return post

def main():
    scenarios = []
    # single-shot excavations
    for name, frac in [("partial_20pct", 0.20), ("extensive_50pct", 0.90*0.0+0.50),
                       ("near_total_90pct", 0.90)]:
        n = int(CHUNK_BLOCKS*frac)
        c = Chunk()
        imp = mine_chunk(c, n)
        dur_days = n / MINE_RATE_BPS / DAY_S
        scenarios.append((name, c, n, imp, dur_days))
    # repeated: 4 rounds of 20% separated by 1 in-game day
    c = Chunk(); n_tot = 0; imp_tot = 0.0
    for r in range(4):
        n = int(CHUNK_BLOCKS*0.20)
        imp_tot += mine_chunk(c, n); n_tot += n
        if r < 3:
            for s in range(steps(DAY_S)): c.step(0.0)
    scenarios.append(("repeated_4x20pct_1d_gap", c, n_tot, imp_tot,
                      (n_tot/MINE_RATE_BPS + 3*DAY_S)/DAY_S))

    rows = []
    for name, c, n, imp, dur in scenarios:
        end_mine = snapshot(c)
        post = relax_snapshots(c)
        r = dict(scenario=name, blocks=n, total_impulse=round(imp,1),
                 mining_duration_days=round(dur,2),
                 endmine_A=round(end_mine["A"],4), endmine_M=round(end_mine["M"],4),
                 endmine_D=round(end_mine["D"],4), endmine_B=round(end_mine["B"],4),
                 endmine_S=round(end_mine["S"],4), endmine_T=round(end_mine["T"],4))
        for mk, _ in MARKS:
            p = post.get(mk, {})
            for x in ("A","M","D","B","S","T"):
                r[f"post_{mk}_{x}"] = round(p.get(x, float('nan')), 6)
        rows.append(r)
    fn = os.path.join(OUT, "LONG_TERM_STATE_TRAJECTORIES.csv")
    with open(fn, "w", newline="") as f:
        cols = ["scenario","blocks","total_impulse","mining_duration_days",
                "endmine_A","endmine_M","endmine_D","endmine_B","endmine_S","endmine_T"]
        cols += [f"post_{mk}_{x}" for mk, _ in MARKS for x in ("A","M","D","B","S","T")]
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        w.writeheader(); [w.writerow(r) for r in rows]
    print("wrote", fn)
    for r in rows:
        print(f"{r['scenario']:28s} blocks={r['blocks']:6d} endM={r['endmine_M']:.3f} endD={r['endmine_D']:.3f} endS={r['endmine_S']:.3f} "
              f"post1d M/D/S={r['post_1d_M']}/{r['post_1d_D']}/{r['post_1d_S']} "
              f"post30d M/D/S={r['post_30d_M']}/{r['post_30d_D']}/{r['post_30d_S']} "
              f"post90d M/D/S={r['post_90d_M']}/{r['post_90d_D']}/{r['post_90d_S']}")

if __name__ == "__main__":
    main()

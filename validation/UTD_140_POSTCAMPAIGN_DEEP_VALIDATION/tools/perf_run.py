#!/usr/bin/env python3
"""P3: server tick-health sampling for idle and active-gameplay windows (read-only RCON)."""
import argparse, json, os, re, sys, time
sys.path.insert(0, "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/tools")
from mcctl import Ctl

E = "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION"
OUT = os.path.join(E, "60_PERFORMANCE")


def parse_tick(s):
    d = {}
    m = re.search(r"Average time per tick: ([-\d.]+)ms", s)
    if m:
        d["mean_ms"] = float(m.group(1))
    for key, pat in (("p50", "P50"), ("p95", "P95"), ("p99", "P99")):
        m = re.search(pat + r": ([-\d.]+)ms", s)
        if m:
            d[key] = float(m.group(1))
    m = re.search(r"Target tick rate: ([-\d.]+)", s)
    if m:
        d["target_tps"] = float(m.group(1))
    return d


def sample(c, seconds, step=2.0):
    t0 = time.time()
    rows = []
    while time.time() - t0 < seconds:
        q = c.cmd("tick query")
        row = dict(t=round(time.time() - t0, 1), raw=q.strip(), pos=c.pos())
        row.update(parse_tick(q))
        rows.append(row)
        time.sleep(step)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["idle", "loaded"], required=True)
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--block", default="spruce_log")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    c = Ctl()
    try:
        c.baritone("stop", settle=0.5)
        time.sleep(5)
        if args.mode == "loaded":
            c.baritone("mine " + args.block, settle=1.0)
        rows = sample(c, args.seconds)
        c.baritone("stop", settle=0.5)
        good = [r for r in rows if "mean_ms" in r]
        summary = dict(
            mode=args.mode, samples=len(rows), parsed=len(good),
            mean_ms_avg=round(sum(r["mean_ms"] for r in good) / len(good), 3) if good else None,
            mean_ms_max=max((r["mean_ms"] for r in good), default=None),
            p95_max=max((r.get("p95", 0) for r in good), default=None),
            p99_max=max((r["p99"] for r in good if "p99" in r), default=None),
            p50_avg=round(sum(r["p50"] for r in good if "p50" in r) /
                          max(1, sum(1 for r in good if "p50" in r)), 3) if good else None,
            tps_min=min((r["target_tps"] for r in good if "target_tps" in r), default=None),
            start=rows[0] if rows else None, end=rows[-1] if rows else None)
        rec = dict(mode=args.mode, seconds=args.seconds, block=args.block,
                   wall=time.strftime("%Y-%m-%dT%H:%M:%S"), summary=summary, rows=rows)
        with open(os.path.join(OUT, "P3_%s.json" % args.mode), "w") as f:
            json.dump(rec, f, indent=1)
        print(json.dumps(summary, indent=1))
    finally:
        c.close()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""C1/C2: real stone-mining region bootstrap + real road traffic + recovery window.

Phases are separate so the host-limited client can be restarted between them:
  mine      teleport to the road corridor, real Baritone `#mine stone`, checkpoint
  passes    real Baritone passes along the main corridor with checkpoints
  recovery  no traffic; repeated checkpoints over a settle window
  all       mine, passes, recovery in one client session
"""
import argparse, json, os, sys, time
sys.path.insert(0, "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/tools")
import checkpoint
import roadstate as rs
from mcctl import Ctl
from road_run import ROUTES, pass_once

E = "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION"
OUT = os.path.join(E, "50_COMBINED_SYSTEMS")
ROAD_BOX = ROUTES["main"]["box"]
PTS = ROUTES["main"]["points"]

def region_snapshot():
    reg = rs.load_regions()
    return reg


def snap(c, label, extra=None):
    rec, path = checkpoint.capture(c.r, c, label, OUT, [ROAD_BOX], extra=extra)
    print("checkpoint", path, "regions", len(rec["regions"]), flush=True)
    return rec, path


def mine(c, seconds, pos, tag="C1"):
    c.cmd("gamemode survival brayo003")
    c.cmd("tp brayo003 " + pos)
    time.sleep(5)
    before = snap(c, tag + "_mine00", dict(event="before_mining", pos=c.pos()))
    c.baritone("mine stone", settle=1.0)
    t0 = time.time()
    while time.time() - t0 < seconds:
        time.sleep(10)
        print("  mining", int(time.time() - t0), "s", c.pos(), flush=True)
    c.baritone("stop", settle=1.0)
    time.sleep(2)
    after = snap(c, tag + "_mine01", dict(event="after_mining",
                                          elapsed=round(time.time() - t0, 1), pos=c.pos()))
    return before, after


def passes(c, n, cps, tag="C1"):
    rec, path = snap(c, tag + "_pass00", dict(event="before_passes", pos=c.pos(),
                                              planned=n))
    log = {"passes": []}
    for i in range(1, n + 1):
        order = PTS if i % 2 == 1 else list(reversed(PTS))
        r = pass_once(c, order)
        r["pass"] = i
        log["passes"].append(r)
        print("pass", i, r["elapsed"], "s", r["arrived"], "/", r["waypoints"], flush=True)
        if i in cps:
            snap(c, "%s_pass%02d" % (tag, i), dict(event="pass_checkpoint", pass_index=i))
    log["end_pos"] = c.pos()
    with open(os.path.join(E, "logs", tag + "_ledger.json"), "w") as f:
        json.dump(log, f, indent=1)
    return log


def recovery(c, seconds, step=60, tag="C1"):
    t0 = time.time()
    while time.time() - t0 < seconds:
        time.sleep(step)
        t = int(time.time() - t0)
        snap(c, "%s_recovery_%03d" % (tag, t), dict(event="recovery", t=t))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["mine", "passes", "recovery", "all"], default="all")
    ap.add_argument("--mine-seconds", type=int, default=120)
    ap.add_argument("--mine-pos", default="-1264.5 74 1339.5")
    ap.add_argument("--passes", type=int, default=10)
    ap.add_argument("--checkpoints", default="2,4,6,8,10")
    ap.add_argument("--recovery-seconds", type=int, default=240)
    ap.add_argument("--line-start", default="-1274.5 74 1339.5")
    ap.add_argument("--route", default="main", choices=sorted(ROUTES))
    ap.add_argument("--tag", default="C1")
    args = ap.parse_args()
    global ROAD_BOX, PTS
    ROAD_BOX = ROUTES[args.route]["box"]
    PTS = ROUTES[args.route]["points"]
    cps = {int(v) for v in args.checkpoints.split(",") if v.strip()}
    c = Ctl()
    try:
        if args.phase in ("mine", "all"):
            mine(c, args.mine_seconds, args.mine_pos, tag=args.tag)
        if args.phase in ("passes", "all"):
            c.cmd("tp brayo003 " + args.line_start)
            time.sleep(4)
            passes(c, args.passes, cps, tag=args.tag)
        if args.phase in ("recovery", "all"):
            c.baritone("stop", settle=0.5)
            recovery(c, args.recovery_seconds, tag=args.tag)
    finally:
        c.close()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""C1/C2: build a short road inside a sustained ecology region, then watch recovery.

Sequence (all through real player actions):
  1. walk/mine exposed stone near (-150,-342) to bootstrap a region with mining history
  2. stop and let tension relax so the region enters a recovery-capable state
  3. repeatedly walk a 12-block grass line in the SAME chunk with Baritone
  4. capture region state, chunk telemetry and ground census at checkpoints and during
     a recovery observation window
"""
import argparse, io, contextlib, json, os, sys, time
sys.path.insert(0, "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/tools")
import measure
from mcctl import Ctl
from run_route import goto

E = "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION"


def census(label, box, subdir="30_COMBINED"):
    out = os.path.join(E, subdir, label + ".json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.argv = ["measure.py", "ecology", label, out,
                    "--box", *[str(v) for v in box]]
        measure.main()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="C1")
    ap.add_argument("--axis", choices=["x", "z"], default="z")
    ap.add_argument("--a0", type=int, default=-350)
    ap.add_argument("--a1", type=int, default=-339)
    ap.add_argument("--fixed", type=int, default=-154)
    ap.add_argument("--passes", type=int, default=16)
    ap.add_argument("--checkpoints", default="4,8,12,16")
    ap.add_argument("--mine-seconds", type=int, default=80)
    ap.add_argument("--mine-pos", default="-150.5 56 -342.5")
    ap.add_argument("--relax-seconds", type=int, default=30)
    ap.add_argument("--settle-after", type=int, default=120)
    ap.add_argument("--box", default="-168 -352 -136 -320")
    args = ap.parse_args()
    box = tuple(int(v) for v in args.box.split())

    cps = {int(v) for v in args.checkpoints.split(",") if v}
    c = Ctl()
    logpath = os.path.join(E, "logs", args.label + "_ledger.json")
    os.makedirs(os.path.dirname(logpath), exist_ok=True)
    ledger = [{"event": "start", "wall": time.strftime("%Y-%m-%dT%H:%M:%S")}]
    def save():
        with open(logpath, "w") as f:
            json.dump(ledger, f, indent=1)

    def snap(label):
        c.cmd("save-all flush")
        time.sleep(1.2)
        return {"regions": c.cmd("utdserver regions"),
                "chunkinfo": c.cmd("utdserver chunkinfo -10 -22"),
                "census": census(label, box),
                "shot": c.shot(label, "screenshots")}

    c.cmd("gamemode survival brayo003")
    c.cmd("tp brayo003 " + args.mine_pos)
    time.sleep(5)
    ledger.append({"event": "before_mining", "pos": c.pos(), "state": snap(args.label + "_mine00")})
    save()

    if args.mine_seconds > 0:
        c.baritone("mine stone", settle=1.0)
        t0 = time.time()
        while time.time() - t0 < args.mine_seconds:
            time.sleep(5)
        c.baritone("stop", settle=1.0)
        ledger.append({"event": "after_mining", "elapsed": round(time.time() - t0, 1),
                       "pos": c.pos(), "state": snap(args.label + "_mine01")})
        save()
        print("mined; regions:", ledger[-1]["state"]["regions"][:160], flush=True)
        time.sleep(args.relax_seconds)

    # line waypoints
    a = [args.a0, args.a1] if args.a0 < args.a1 else [args.a0, args.a1]
    pts = []
    lo, hi = min(args.a0, args.a1), max(args.a0, args.a1)
    x = lo
    while x < hi:
        pts.append(x)
        x += 4
    pts.append(hi)
    first = pts[0]
    if args.axis == "z":
        c.cmd("tp brayo003 %.1f 78 %d.5 -90 20" % (args.fixed + 0.5, first))
    else:
        c.cmd("tp brayo003 %d.5 78 %.1f -90 20" % (first, args.fixed + 0.5))
    time.sleep(6)
    ledger.append({"event": "line_start", "pos": c.pos(), "axis": args.axis,
                   "a0": args.a0, "a1": args.a1, "fixed": args.fixed,
                   "state": snap(args.label + "_pass00")})
    save()

    direction = "up"
    for i in range(1, args.passes + 1):
        target = args.a1 if direction == "up" else args.a0
        if args.axis == "z":
            r = goto(c, args.fixed, target, timeout=90)
        else:
            r = goto(c, target, args.fixed, timeout=90)
        ledger.append({"event": "pass", "pass": i, "dir": direction, "ok": r["ok"],
                       "elapsed": r["elapsed"], "end": r.get("end"),
                       "reason": r.get("reason"),
                       "wall": time.strftime("%Y-%m-%dT%H:%M:%S")})
        print("pass %d %s ok=%s %.1fs" % (i, direction, r["ok"], r["elapsed"]), flush=True)
        direction = "down" if direction == "up" else "up"
        if not r["ok"]:
            save()
            break
        if i in cps:
            e = {"event": "checkpoint", "pass": i, "state": snap("%s_pass%02d" % (args.label, i))}
            ledger.append(e)
            print("checkpoint", i, e["state"]["regions"][:200], flush=True)
            save()

    t0 = time.time()
    while time.time() - t0 < args.settle_after:
        time.sleep(30)
        e = {"event": "recovery", "t": int(time.time() - t0),
             "state": snap("%s_recovery_%03d" % (args.label, int(time.time() - t0)))}
        ledger.append(e)
        print("recovery", e["t"], e["state"]["regions"][:160], flush=True)
        save()
    print("wrote", logpath)
    c.close()


if __name__ == "__main__":
    main()

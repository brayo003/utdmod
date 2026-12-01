#!/usr/bin/env python3
"""Drive real Baritone walking passes along the road site and record telemetry.

Passes are walked as a chain of 16-block waypoints so the route follows the
declared corridor instead of letting the pathfinder cut a wide detour.
"""
import argparse, io, contextlib, json, os, sys, time
sys.path.insert(0, "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/tools")
import measure
from mcctl import Ctl

E = "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION"


def goto(c, x, z, timeout=120, tol=1.8):
    t0 = time.time()
    c.baritone("goto %d %d" % (x, z), settle=0.5)
    samples = []
    last = c.pos()
    stuck = 0
    while time.time() - t0 < timeout:
        time.sleep(1.0)
        p = c.pos()
        if p:
            samples.append([round(time.time() - t0, 1), round(p[0], 2), round(p[1], 2), round(p[2], 2)])
            if abs(p[0] - x) <= tol and abs(p[2] - z) <= tol:
                return {"ok": True, "elapsed": round(time.time() - t0, 1),
                        "samples": samples, "end": p}
            if last and abs(p[0] - last[0]) < 0.08 and abs(p[2] - last[2]) < 0.08:
                stuck += 1
                if stuck >= 12:
                    c.baritone("stop", settle=0.3)
                    return {"ok": False, "reason": "stuck", "elapsed": round(time.time() - t0, 1),
                            "samples": samples, "end": p}
            else:
                stuck = 0
            last = p
    c.baritone("stop", settle=0.3)
    return {"ok": False, "reason": "timeout", "elapsed": round(time.time() - t0, 1),
            "samples": samples, "end": c.pos()}


def waypoints(a, b, step=16, z=0):
    step = abs(step) * (1 if b >= a else -1)
    pts = list(range(a, b, step))
    if not pts or pts[-1] != b:
        pts.append(b)
    return [(x, z) for x in pts]


def snapshot(c, label, subdir, ledger, shot=None, ROUTE_Z=-320):
    c.cmd("save-all flush")
    time.sleep(1.2)
    out = os.path.join(E, subdir, label + ".json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.argv = ["measure.py", "road", label, out]
        measure.main()
    entry = {"label": label, "wall": time.strftime("%Y-%m-%dT%H:%M:%S"),
             "measure_out": out, "chunkinfo": {}}
    for cz in (-21, -20):
        for cx in range(-15, -5):
            entry["chunkinfo"]["%d,%d" % (cx, cz)] = c.cmd(
                "utdserver chunkinfo %d %d" % (cx, cz))
    entry["regions"] = c.cmd("utdserver regions")
    entry["anchor"] = c.cmd("utdexp anchor")
    if shot:
        entry["shot"] = c.shot(shot)
    ledger.append(entry)
    return entry


def warm_chunks(c, x0, x1, z):
    """Spectator flyover: loads chunks and Baritone cache without depositing wear."""
    print("warmup flight (spectator)")
    c.cmd("gamemode spectator brayo003")
    c.cmd("tp brayo003 %d.5 96 %d.5 -90 20" % (x0 - 8, z))
    time.sleep(2)
    for x in range(x0 - 8, x1 + 9, 8):
        c.cmd("tp brayo003 %d.5 96 %d.5 -90 20" % (x, z))
        time.sleep(0.7)
    c.cmd("gamemode survival brayo003")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--west", type=int, default=-232)
    ap.add_argument("--east", type=int, default=-88)
    ap.add_argument("--z", type=int, default=-320)
    ap.add_argument("--checkpoints", default="1,2,4,8,16,24,32")
    ap.add_argument("--start", default="west", choices=["west", "east"])
    ap.add_argument("--warmup", action="store_true")
    ap.add_argument("--segment", type=int, default=16)
    ap.add_argument("--max-seconds", type=int, default=3600)
    ap.add_argument("--pass-offset", type=int, default=0,
                    help="number of passes already completed before this run")
    args = ap.parse_args()

    cps = set(int(x) for x in args.checkpoints.split(",") if x)
    c = Ctl()
    ledger = []
    logpath = os.path.join(E, "logs", args.label + "_ledger.json")
    os.makedirs(os.path.dirname(logpath), exist_ok=True)

    if args.warmup:
        warm_chunks(c, args.west, args.east, args.z)

    start_x = args.west if args.start == "west" else args.east
    c.cmd("tp brayo003 %d.5 78 %d.5" % (start_x, args.z))
    time.sleep(5)
    p = c.pos()
    print("start pos", p)
    ledger.append({"event": "start", "pos": p, "z": args.z,
                   "wall": time.strftime("%Y-%m-%dT%H:%M:%S")})

    t_start = time.time()
    done = 0
    direction = "east" if args.start == "west" else "west"
    for j in range(1, args.passes + 1):
        i = args.pass_offset + j
        if time.time() - t_start > args.max_seconds:
            print("max seconds reached at pass", i)
            break
        if direction == "east":
            pts = waypoints(args.west, args.east, args.segment, args.z)
        else:
            pts = waypoints(args.east, args.west, args.segment, args.z)
        # skip a waypoint the player is already standing on
        cur = c.pos()
        if cur and abs(cur[0] - pts[0][0]) < 2.0 and abs(cur[2] - args.z) < 2.0:
            pts = pts[1:]
        segs = []
        ok = True
        t_pass = time.time()
        for (wx, wz) in pts:
            r = goto(c, wx, wz)
            segs.append({"wp": [wx, wz], "ok": r["ok"], "elapsed": r["elapsed"],
                         "end": r.get("end"), "reason": r.get("reason")})
            if not r["ok"]:
                ok = False
                break
        dur = round(time.time() - t_pass, 1)
        done = i
        entry = {"event": "pass", "pass": i, "direction": direction,
                 "duration_s": dur, "ok": ok, "segments": segs,
                 "wall": time.strftime("%Y-%m-%dT%H:%M:%S")}
        ledger.append(entry)
        with open(logpath, "w") as f:
            json.dump(ledger, f, indent=1)
        print("pass %d %s ok=%s %.1fs end=%s" % (i, direction, ok, dur, segs[-1].get("end")))
        if not ok:
            print("pass failed; stopping")
            break
        direction = "west" if direction == "east" else "east"
        if i in cps:
            snap_label = "%s_pass%02d" % (args.label, i)
            e = snapshot(c, snap_label, "10_ROAD", ledger,
                         shot="%s_pass%02d" % (args.label, i))
            print("checkpoint", snap_label, e.get("shot"))
            with open(logpath, "w") as f:
                json.dump(ledger, f, indent=1)

    if done and done not in cps:
        e = snapshot(c, "%s_pass%02d" % (args.label, done), "10_ROAD", ledger,
                     shot="%s_pass%02d" % (args.label, done))
        print("final snapshot", e.get("shot"))
    with open(logpath, "w") as f:
        json.dump(ledger, f, indent=1)
    print("passes done:", done, "ledger:", logpath)
    c.close()


if __name__ == "__main__":
    main()

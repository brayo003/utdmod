#!/usr/bin/env python3
"""Resilient continuation driver for the road experiment.

Same production pathway as run_road.py (real Baritone movement), but a stalled chat
keystroke or a transient pathfinding stall retries/skips a waypoint instead of
aborting the whole run. Operational recoveries are recorded in the ledger.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import measure
import stage
from control import Ctl, EVIDENCE

WORLD = "/tmp/opencode/utd_closure/server/world"
ROUTE = {"x0": 864, "x1": 927, "z": -268}


def goto(c, x, z, timeout=120, tol=1.8):
    t0 = time.time()
    try:
        c.baritone("goto %d %d" % (x, z), settle=0.5, timeout=8.0)
    except RuntimeError as e:
        return {"ok": False, "reason": "chat-not-acknowledged", "error": str(e)[:200],
                "elapsed": round(time.time() - t0, 1), "samples": [], "end": c.pos()}
    samples, last, stuck = [], None, 0
    while time.time() - t0 < timeout:
        time.sleep(1.0)
        p = c.pos()
        if p:
            samples.append([round(time.time() - t0, 1)] + [round(v, 2) for v in p])
            if abs(p[0] - x) <= tol and abs(p[2] - z) <= tol:
                return {"ok": True, "elapsed": round(time.time() - t0, 1),
                        "samples": samples, "end": p}
            if last and abs(p[0] - last[0]) < 0.08 and abs(p[2] - last[2]) < 0.08:
                stuck += 1
                if stuck >= 22:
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


def snapshot(c, label, box, ledger, shot=None):
    c.cmd("save-all flush")
    time.sleep(1.8)
    out = os.path.join(EVIDENCE, "10_ROAD", label + "_world.json")
    snap = measure.snapshot(WORLD, *box, 40, 140, 10)
    with open(out, "w") as f:
        json.dump(snap, f)
    entry = {"label": label, "wall": time.strftime("%Y-%m-%dT%H:%M:%S"),
             "world_snapshot": out, "columns": len(snap["columns"]),
             "chunkinfo": {}, "ecology": c.cmd("utdserver ecology"),
             "regions": c.cmd("utdserver regions")}
    for cx in range(box[0] >> 4, (box[2] >> 4) + 1):
        for cz in range(box[1] >> 4, (box[3] >> 4) + 1):
            entry["chunkinfo"]["%d,%d" % (cx, cz)] = c.cmd(
                "utdserver chunkinfo %d %d" % (cx, cz))
    if shot:
        entry["shot"] = c.shot(shot)
    ledger.append(entry)
    return entry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--resume-ledger", default="")
    ap.add_argument("--passes", type=int, default=12)
    ap.add_argument("--extra-lanes", default="")
    ap.add_argument("--extra-passes", type=int, default=2)
    ap.add_argument("--segment", type=int, default=16)
    ap.add_argument("--start-index", type=int, default=1)
    ap.add_argument("--max-seconds", type=int, default=2400)
    args = ap.parse_args()

    box = [ROUTE["x0"] - 6, ROUTE["z"] - 8, ROUTE["x1"] + 6, ROUTE["z"] + 8]
    c = Ctl()
    ledger = []
    if args.resume_ledger and os.path.exists(args.resume_ledger):
        ledger = json.load(open(args.resume_ledger))
    logpath = os.path.join(EVIDENCE, "logs", args.label + "_ledger.json")

    def save():
        with open(logpath, "w") as f:
            json.dump(ledger, f, indent=1)

    # clean start
    c.baritone("stop", settle=0.4)
    c.cmd("gamemode survival brayo003")
    try:
        ledger.append({"event": "staged", "where": "start",
                       "pos": stage.ensure_at(c, ROUTE["x0"], ROUTE["z"])})
    except RuntimeError as e:
        ledger.append({"event": "stage_failed", "where": "start", "error": str(e)})
        save()
        raise

    lanes = [ROUTE["z"]] * args.passes
    for lane in [int(v) for v in args.extra_lanes.split(",") if v]:
        lanes += [lane] * args.extra_passes

    direction = "east" if args.start_index % 2 == 1 else "west"
    t_start = time.time()
    for j, lane in enumerate(lanes):
        i = args.start_index + j
        if time.time() - t_start > args.max_seconds:
            ledger.append({"event": "max_seconds", "at_pass": i})
            break
        pts = waypoints(ROUTE["x0"], ROUTE["x1"], args.segment, lane)
        if direction == "west":
            pts = list(reversed(pts))
        p = c.pos()
        start_x = ROUTE["x0"] if direction == "east" else ROUTE["x1"]
        if p is None or abs(p[2] - lane) > 2.5 or abs(p[0] - start_x) > 4:
            c.baritone("stop", settle=0.3)
            try:
                p = stage.ensure_at(c, start_x, lane)
                ledger.append({"event": "staged", "pass": i, "pos": p})
            except RuntimeError as e:
                ledger.append({"event": "stage_failed", "pass": i, "error": str(e)})
                save()
                continue
        segs, ok, skips = [], True, 0
        t_pass = time.time()
        for wx, wz in pts:
            r = goto(c, wx, wz)
            if not r["ok"]:
                # one retry of the same waypoint, then skip it and continue
                r = goto(c, wx, wz)
            segs.append({"wp": [wx, wz], "ok": r["ok"], "elapsed": r["elapsed"],
                         "end": r.get("end"), "reason": r.get("reason")})
            if not r["ok"]:
                skips += 1
                if skips >= 3:
                    ok = False
                    break
        entry = {"event": "pass", "pass": i, "lane": lane, "direction": direction,
                 "duration_s": round(time.time() - t_pass, 1), "ok": ok,
                 "skipped_waypoints": skips, "segments": segs,
                 "wall": time.strftime("%Y-%m-%dT%H:%M:%S")}
        ledger.append(entry)
        print("pass %d lane %d %s ok=%s skips=%d %.1fs" % (
            i, lane, direction, ok, skips, entry["duration_s"]))
        save()
        direction = "west" if direction == "east" else "east"
        if not ok:
            # operational stop only if the pass could not be completed at all
            print("pass %d aborted after %d skipped waypoints" % (i, skips))
            break
        if i % 4 == 0:
            e = snapshot(c, "%s_pass%02d" % (args.label, i), box, ledger,
                         shot="%s_pass%02d" % (args.label, i))
            print("checkpoint", i, e["vk"] if "vk" in e else e["regions"][:80])

    c.baritone("stop", settle=0.5)
    final = snapshot(c, "%s_final" % args.label, box, ledger,
                     shot="%s_final" % args.label)
    ledger.append({"event": "done", "final_world": final["world_snapshot"],
                   "elapsed_s": round(time.time() - t_start, 1)})
    save()
    c.cmd("tp brayo003 880.5 90 -268.5")
    c.cmd("gamemode spectator brayo003")
    print("done ledger=%s" % logpath)
    c.close()


if __name__ == "__main__":
    main()

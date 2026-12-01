#!/usr/bin/env python3
"""Drive real Baritone walking passes along the road site and capture telemetry.

Every pass is genuine player movement (Fabric movement packets -> TensionServerTick
-> spatial ledger -> GrassWearActuator). RCON is used only for read-only telemetry,
staging teleports, and screenshots; no diagnostic override changes production code.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import measure
from control import Ctl, EVIDENCE

WORLD = "/tmp/opencode/utd_closure/server/world"
ROUTE = {"x0": 864, "x1": 927, "z": -268, "half": 4}


def goto(c, x, z, timeout=150, tol=1.8):
    t0 = time.time()
    c.baritone("goto %d %d" % (x, z), settle=0.5)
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


def snapshot(c, label, subdir, box, ymin, ymax, ledger, shot=None):
    c.cmd("save-all flush")
    time.sleep(1.8)
    out = os.path.join(EVIDENCE, subdir, label + "_world.json")
    snap = measure.snapshot(WORLD, *box, ymin, ymax, 10)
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
    ap.add_argument("--passes", type=int, default=12)
    ap.add_argument("--extra-lanes", default="-262,-258,-270")
    ap.add_argument("--extra-passes", type=int, default=2)
    ap.add_argument("--segment", type=int, default=16)
    ap.add_argument("--max-seconds", type=int, default=3600)
    args = ap.parse_args()

    box = [ROUTE["x0"] - 6, ROUTE["z"] - 8, ROUTE["x1"] + 6, ROUTE["z"] + 8]
    c = Ctl()
    ledger = []
    logpath = os.path.join(EVIDENCE, "logs", args.label + "_ledger.json")
    os.makedirs(os.path.dirname(logpath), exist_ok=True)

    def save():
        with open(logpath, "w") as f:
            json.dump(ledger, f, indent=1)

    # Staging: ensure gear and a clean start position. These change position only.
    for cmd in ("give brayo003 minecraft:cooked_beef 64",):
        c.cmd(cmd)
    c.cmd("effect give brayo003 minecraft:resistance 30 4 true")
    c.cmd("tp brayo003 %d.5 96 %d.5" % (ROUTE["x0"], ROUTE["z"]))
    time.sleep(3)
    c.cmd("gamemode survival brayo003")
    time.sleep(1)

    base = snapshot(c, "%s_pass00" % args.label, "10_ROAD", box, 40, 140, ledger,
                    shot="%s_pass00" % args.label)
    print("baseline", base["world_snapshot"], base["regions"][:80])
    save()

    t_start = time.time()
    passes = []
    lanes = [ROUTE["z"]] * args.passes
    for lane in [int(v) for v in args.extra_lanes.split(",") if v]:
        lanes += [lane] * args.extra_passes

    direction = "east"
    for i, lane in enumerate(lanes, start=1):
        if time.time() - t_start > args.max_seconds:
            print("max seconds reached at pass", i)
            break
        pts = waypoints(ROUTE["x0"], ROUTE["x1"], args.segment, lane)
        if direction == "west":
            pts = list(reversed(pts))
        # Baritone needs a standing target on the lane first.
        p = c.pos()
        if p is None or abs(p[2] - lane) > 2.5 or abs(p[0] - (ROUTE["x0"] if direction == "east" else ROUTE["x1"])) > 3:
            c.baritone("stop", settle=0.3)
            c.cmd("effect give brayo003 minecraft:resistance 20 4 true")
            c.cmd("tp brayo003 %.1f 96 %d.5" % (
                ROUTE["x0"] + 0.5 if direction == "east" else ROUTE["x1"] + 0.5, lane))
            time.sleep(2.5)
        segs, ok = [], True
        t_pass = time.time()
        for wx, wz in pts:
            r = goto(c, wx, wz)
            segs.append({"wp": [wx, wz], "ok": r["ok"], "elapsed": r["elapsed"],
                         "end": r.get("end"), "reason": r.get("reason")})
            if not r["ok"]:
                ok = False
                break
        entry = {"event": "pass", "pass": i, "lane": lane, "direction": direction,
                 "duration_s": round(time.time() - t_pass, 1), "ok": ok, "segments": segs,
                 "wall": time.strftime("%Y-%m-%dT%H:%M:%S")}
        passes.append(entry)
        ledger.append(entry)
        print("pass %d lane %d %s ok=%s %.1fs" % (i, lane, direction, ok,
                                                  entry["duration_s"]))
        save()
        if not ok:
            print("pass failed; stopping")
            break
        direction = "west" if direction == "east" else "east"
        if i % 4 == 0:
            e = snapshot(c, "%s_pass%02d" % (args.label, i), "10_ROAD", box, 40, 140, ledger,
                         shot="%s_pass%02d" % (args.label, i))
            print("checkpoint", i, e["regions"][:100])

    c.baritone("stop", settle=0.5)
    final = snapshot(c, "%s_final" % args.label, "10_ROAD", box, 40, 140, ledger,
                     shot="%s_final" % args.label)
    c.cmd("tp brayo003 880.5 90 -268.5")
    c.cmd("gamemode spectator brayo003")
    ledger.append({"event": "done", "passes": len(passes),
                   "final_world": final["world_snapshot"],
                   "elapsed_s": round(time.time() - t_start, 1)})
    save()
    print("done passes=%d ledger=%s" % (len(passes), logpath))
    c.close()


if __name__ == "__main__":
    main()

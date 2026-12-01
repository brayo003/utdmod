#!/usr/bin/env python3
"""Drive real Baritone road passes and capture checkpoints (read-only measurement).

Routes are fixed in the open-grass plains site selected by tools/survey_sites.py.
No teleport occurs during a measured pass; start positioning is allowed once.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from mcctl import Ctl
import checkpoint

E = "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION"

ROUTES = {
    "main": {
        "points": [(-1272, 1339), (-1264, 1339), (-1256, 1339), (-1248, 1339), (-1240, 1339)],
        "box": ("road", -1276, 1333, -1237, 1346),
    },
    "arc": {
        "points": [(-1216, 1300), (-1212, 1291), (-1206, 1285), (-1198, 1283),
                   (-1191, 1285), (-1186, 1291), (-1184, 1299), (-1184, 1307)],
        "box": ("road", -1222, 1278, -1178, 1312),
    },
    "branch": {
        # trunk, then north branch, then south branch from the trunk
        "points": [(-1272, 1339), (-1264, 1339), (-1256, 1339), (-1256, 1331),
                   (-1256, 1339), (-1264, 1339), (-1264, 1351), (-1264, 1339),
                   (-1248, 1339), (-1240, 1339)],
        "box": ("road", -1276, 1327, -1237, 1355),
    },
    "protect": {
        # dedicated lane north of the other tests, contains placed protection blocks
        "points": [(-1272, 1360), (-1264, 1360), (-1256, 1360), (-1248, 1360), (-1240, 1360)],
        "box": ("road", -1276, 1356, -1237, 1364),
    },
    "c1": {
        # grass lane through a natural stone outcrop near the region-bootstrap site
        "points": [(-1276, 1396), (-1268, 1396), (-1260, 1396),
                   (-1252, 1396), (-1244, 1396), (-1240, 1396)],
        "box": ("road", -1280, 1388, -1236, 1404),
    },
}


def goto(c, x, z, tol=1.6, timeout=90):
    c.baritone("goto %d %d" % (x, z), settle=0.4)
    t0 = time.time()
    last = None
    still = 0.0
    while time.time() - t0 < timeout:
        time.sleep(0.8)
        p = c.pos()
        if not p:
            continue
        if abs(p[0] - x) <= tol and abs(p[2] - z) <= tol:
            return True, p
        if last is not None:
            d = ((p[0] - last[0]) ** 2 + (p[2] - last[2]) ** 2) ** 0.5
            still = still + 0.8 if d < 0.12 else 0.0
            if still >= 8.0:
                # re-issue once; if still stuck, give up on this waypoint
                c.baritone("goto %d %d" % (x, z), settle=0.3)
                still = 0.0
        last = p
    c.baritone("stop", settle=0.2)
    return False, c.pos()


def pass_once(c, pts):
    started = time.time()
    ok = 0
    fails = []
    for (x, z) in pts:
        good, p = goto(c, x, z)
        if good:
            ok += 1
        else:
            fails.append((x, z, p))
    return dict(elapsed=round(time.time() - started, 1), waypoints=len(pts), arrived=ok,
                failed=fails, end=c.pos())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("route", choices=sorted(ROUTES))
    ap.add_argument("--passes", type=int, required=True)
    ap.add_argument("--checkpoints", default="")
    ap.add_argument("--outdir", default=os.path.join(E, "10_ROAD_QUALITY"))
    ap.add_argument("--tag", default="")
    ap.add_argument("--no-move", action="store_true")
    args = ap.parse_args()

    route = ROUTES[args.route]
    pts = route["points"]
    box = route["box"]
    cps = {int(v) for v in args.checkpoints.split(",") if v.strip()}
    c = Ctl()
    try:
        rec, path = checkpoint.capture(c.r, c, "%s_%s_pass00%s" % (args.route, args.tag or "run", ""),
                                       args.outdir, [box],
                                       extra=dict(route=args.route, points=pts, planned=args.passes))
        print("checkpoint", path)
        log = dict(route=args.route, tag=args.tag, points=pts,
                   start=c.pos(), start_time=time.strftime("%Y-%m-%dT%H:%M:%S"), passes=[])
        for i in range(1, args.passes + 1):
            order = pts if i % 2 == 1 else list(reversed(pts))
            res = pass_once(c, order)
            res["pass"] = i
            log["passes"].append(res)
            print("pass", i, res["elapsed"], "s arrivals", res["arrived"], "/", res["waypoints"],
                  "pos", [round(v, 1) for v in (res["end"] or [])])
            if i in cps:
                rec, p = checkpoint.capture(
                    c.r, c, "%s_%s_pass%02d" % (args.route, args.tag or "run", i),
                    args.outdir, [box], extra=dict(route=args.route, points=pts, pass_index=i))
                print("checkpoint", p)
        log["end_pos"] = c.pos()
        log["end_time"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        os.makedirs(os.path.join(E, "logs"), exist_ok=True)
        lp = os.path.join(E, "logs", "%s_%s_ledger.json" % (args.route, args.tag or "run"))
        with open(lp, "w") as f:
            json.dump(log, f, indent=1)
        print("ledger", lp)
    finally:
        c.close()


if __name__ == "__main__":
    main()

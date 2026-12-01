#!/usr/bin/env python3
"""Road/ecology measurement over the saved world (read-only).

Usage:
  measure.py road <label> <out.json>
  measure.py ecology <label> <out.json> --box x0 z0 x1 z1
"""
import json, os, sys, time
from collections import Counter, defaultdict
import anvil

WD = "/tmp/opencode/utd140pc/server/world"

# main road site
SITE = (-232, -384, -72, -272)          # x0 z0 x1 z1
ROUTE_X0, ROUTE_X1 = -232, -88
ROUTE_Z = -320
STRIP_HALF = 4                          # measure z in [ROUTE_Z-4, ROUTE_Z+4]

ROAD_BLOCKS = {"minecraft:dirt_path", "minecraft:coarse_dirt", "minecraft:dirt"}


def road_metrics(surface, census):
    """Per-column road classification and width profile along the route."""
    cols = {}
    for (x, z), (y, name) in surface.items():
        cols[(x, z)] = {"y": y, "b": name}
    strip = {}
    widths = []
    for x in range(ROUTE_X0, ROUTE_X1 + 1):
        zs = [z for z in range(ROUTE_Z - STRIP_HALF, ROUTE_Z + STRIP_HALF + 1)
              if (x, z) in cols]
        road_zs = [z for z in zs if cols[(x, z)]["b"] in ("minecraft:dirt_path", "minecraft:coarse_dirt")]
        width = len(road_zs)
        widths.append(width)
        strip[x] = {
            "w": width,
            "z": {str(z): [cols[(x, z)]["y"], cols[(x, z)]["b"]] for z in zs},
        }
    n = len(widths)
    mean_w = sum(widths) / n if n else 0
    # contiguous runs of road (width>0) along x
    runs = []
    start = None
    for i, w in enumerate(widths):
        if w > 0 and start is None:
            start = i
        elif w == 0 and start is not None:
            runs.append((ROUTE_X0 + start, ROUTE_X0 + i - 1, i - start))
            start = None
    if start is not None:
        runs.append((ROUTE_X0 + start, ROUTE_X1, n - start))
    covered = sum(1 for w in widths if w > 0)
    return {
        "route": {"x0": ROUTE_X0, "x1": ROUTE_X1, "z": ROUTE_Z, "half": STRIP_HALF},
        "widths": widths,
        "mean_width": round(mean_w, 3),
        "max_width": max(widths) if widths else 0,
        "covered_columns": covered,
        "covered_fraction": round(covered / n, 4) if n else 0,
        "runs": runs,
        "strip": strip,
    }


def main():
    mode, label, out = sys.argv[1], sys.argv[2], sys.argv[3]
    t0 = time.time()
    info = {"label": label, "mode": mode, "wall_clock": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    if mode == "road":
        x0, z0, x1, z1 = SITE
        surface = anvil.box_surface(WD, x0, z0, x1, z1, 40, 120)
        names = {"minecraft:grass_block", "minecraft:dirt", "minecraft:dirt_path",
                 "minecraft:coarse_dirt", "minecraft:stone", "minecraft:water",
                 "minecraft:gravel", "minecraft:sand"}
        census = anvil.box_census(WD, x0, z0, x1, z1, 40, 120, names)
        info["site"] = {"x0": x0, "z0": z0, "x1": x1, "z1": z1}
        info["census"] = dict(census)
        info["surface_counts"] = dict(Counter(v[1] for v in surface.values()))
        info["road"] = road_metrics(surface, census)
    elif mode == "ecology":
        box = None
        if "--box" in sys.argv:
            i = sys.argv.index("--box")
            box = tuple(map(int, sys.argv[i + 1:i + 5]))
        x0, z0, x1, z1 = box
        surface = anvil.box_surface(WD, x0, z0, x1, z1, 40, 140)
        names = {"minecraft:oak_log", "minecraft:birch_log", "minecraft:spruce_log",
                 "minecraft:dark_oak_log", "minecraft:jungle_log", "minecraft:acacia_log",
                 "minecraft:oak_leaves", "minecraft:birch_leaves", "minecraft:spruce_leaves",
                 "minecraft:jungle_leaves", "minecraft:short_grass", "minecraft:fern",
                 "minecraft:dirt_path", "minecraft:coarse_dirt", "minecraft:grass_block"}
        census = anvil.box_census(WD, x0, z0, x1, z1, 40, 140, names)
        info["box"] = {"x0": x0, "z0": z0, "x1": x1, "z1": z1}
        info["census"] = dict(census)
        info["surface_counts"] = dict(Counter(v[1] for v in surface.values()))
        # log columns (trunk positions) for spatial distribution
        logs = defaultdict(int)
        for (x, z), (y, b) in surface.items():
            if b.endswith("_log"):
                logs[(x, z)] = y
        info["log_columns"] = len(logs)
        info["logs"] = {f"{x},{z}": y for (x, z), y in sorted(logs.items())}
    info["elapsed_s"] = round(time.time() - t0, 2)
    with open(out, "w") as f:
        json.dump(info, f, indent=1)
    print(json.dumps({k: v for k, v in info.items()
                      if k not in ("road", "logs", "surface_counts")}, indent=1))
    if "road" in info:
        r = info["road"]
        print("road: covered %d/%d (%.3f) mean_w %.2f max_w %d runs %s" % (
            r["covered_columns"], len(r["widths"]), r["covered_fraction"],
            r["mean_width"], r["max_width"], r["runs"][:8]))
    print("wrote", out)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Read-only world measurement for UTD_ECOLOGICAL_VISUAL_20261117.

Snapshots column stacks from the saved Anvil world. All metrics are derived from
the world save, not from mod counters, so they are independent evidence.

  measure.py snapshot <world> <out.json> --box x0 z0 x1 z1 [--ymin 40 --ymax 140 --depth 10]
  measure.py road <before.json> <after.json> --route x0 x1 z half
  measure.py cover <before.json> <after.json>
  measure.py composition <before.json> <after.json>
"""
import argparse, json, os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(__file__))
import site_scan

SOIL = {"minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:dirt_path"}
ROAD = {"minecraft:dirt_path", "minecraft:coarse_dirt"}
EXPOSED = {"minecraft:dirt"}


def snapshot(world, x0, z0, x1, z1, ymin, ymax, depth):
    cols = {}
    for cx, cz, root in site_scan.chunks_in_box(world, x0, z0, x1, z1):
        for x in range(max(x0, cx * 16), min(x1, cx * 16 + 15) + 1):
            for z in range(max(z0, cz * 16), min(z1, cz * 16 + 15) + 1):
                st = site_scan.column_stack(root, x, z, ymin, ymax, depth)
                if st is not None:
                    cols["%d,%d" % (x, z)] = [[int(y), b] for y, b in st]
    return {"box": [x0, z0, x1, z1], "ymin": ymin, "ymax": ymax,
            "depth": depth, "columns": cols}


def classify(stack):
    """Return (ground_y, ground_block, cover_blocks, above_ground_count)."""
    if not stack:
        return None
    gi = next((i for i, (y, b) in enumerate(stack) if b not in site_scan.COVER), None)
    if gi is None:
        return None
    return stack[gi][0], stack[gi][1], [b for y, b in stack[:gi]], gi


def road_metrics(before, after, route):
    x0, x1, zc, half = route
    widths, strip = [], {}
    for x in range(x0, x1 + 1):
        zs = {}
        for z in range(zc - half, zc + half + 1):
            key = "%d,%d" % (x, z)
            if key in after["columns"]:
                c = classify(after["columns"][key])
                if c:
                    zs[z] = [c[0], c[1], c[2]]
        road_zs = [z for z in zs if zs[z][1] in ROAD]
        widths.append(len(road_zs))
        strip[str(x)] = zs
    n = len(widths)
    runs, start = [], None
    for i, w in enumerate(widths):
        if w > 0 and start is None:
            start = i
        elif w == 0 and start is not None:
            runs.append([x0 + start, x0 + i - 1, i - start])
            start = None
    if start is not None:
        runs.append([x0 + start, x1, n - start])

    # per-4x4-cell worn columns (world-cell grid of the spatial ledger)
    cells = defaultdict(lambda: {"road": 0, "other": 0})
    for x in range(x0, x1 + 1):
        for z in range(zc - half, zc + half + 1):
            key = "%d,%d" % (x, z)
            c = classify(after["columns"].get(key, []))
            if not c:
                continue
            cell = (x >> 2, z >> 2)
            if c[1] in ROAD:
                cells["%d,%d" % cell]["road"] += 1
            elif c[1] in SOIL:
                cells["%d,%d" % cell]["other"] += 1
    worn_cells = {k: v for k, v in cells.items() if v["road"] > 0}

    # transitions relative to the pre-run snapshot
    transitions = Counter()
    changed = []
    for key, stack in after["columns"].items():
        b = classify(before["columns"].get(key, []))
        a = classify(stack)
        if not a:
            continue
        prev = b[1] if b else "ABSENT"
        if prev != a[1]:
            transitions[prev + "->" + a[1]] += 1
            changed.append([key, prev, a[1], a[0]])
    return {
        "route": {"x0": x0, "x1": x1, "z": zc, "half": half},
        "widths": widths,
        "covered_columns": sum(1 for w in widths if w > 0),
        "total_columns": n,
        "covered_fraction": round(sum(1 for w in widths if w > 0) / n, 4) if n else 0,
        "mean_width": round(sum(widths) / n, 3) if n else 0,
        "max_width": max(widths) if widths else 0,
        "runs": runs,
        "worn_cells": worn_cells,
        "worn_cell_count": len(worn_cells),
        "transitions": dict(transitions),
        "changed_columns": changed,
        "strip": strip,
    }


def cover_metrics(before, after):
    """Columns whose soil was under decorative cover before the run (D3)."""
    out = {"covered_soil_columns": 0, "cover_removed": 0, "cover_changed": 0,
           "soil_worn_under_cover": 0, "examples": [], "cover_removed_examples": [],
           "cover_kept_examples": []}
    for key, stack_before in before["columns"].items():
        b = classify(stack_before)
        if not b:
            continue
        gy, gb, cover, gi = b
        if gi == 0 or gb not in SOIL:
            continue
        out["covered_soil_columns"] += 1
        stack_after = after["columns"].get(key)
        a = classify(stack_after) if stack_after else None
        if not a:
            out["cover_removed"] += 1
            continue
        agy, agb, acover, agi = a
        if acover != cover:
            out["cover_changed"] += 1
            if len(out["cover_removed_examples"]) < 30:
                out["cover_removed_examples"].append([key, cover, acover])
            continue
        if agb in ROAD:
            out["soil_worn_under_cover"] += 1
            if len(out["examples"]) < 40:
                out["examples"].append([key, gb, agb, cover])
        if len(out["cover_kept_examples"]) < 5:
            out["cover_kept_examples"].append([key, gb, agb, cover])
    return out


def cover_deep(before, after, route):
    """Causal D3 checks: cover never mutated, and no systematic exclusion of covered soil.

    * `road_blocks_above_ground`: road blocks written into the space above the ground block.
      Must be 0; a non-zero value would mean the actuator wrote at a cover position.
    * corridor comparison: covered vs open soil columns *inside the route corridor*, so the
      denominator is the population the route actually crosses.
    * active-cell comparison: same split restricted to 4x4 cells that received any wear,
      which removes terrain differences between sampled and unsampled cells.
    """
    x0, x1, zc, half = route
    out = {
        "road_blocks_above_ground": 0,
        "above_ground_examples": [],
        "corridor": {"covered": 0, "covered_worn": 0, "open": 0, "open_worn": 0},
        "active_cells": {"covered": 0, "covered_worn": 0, "open": 0, "open_worn": 0,
                         "cell_count": 0},
        "cover_mutated_to_road": 0,
        "cover_mutated_examples": [],
    }
    cells = {}
    for key, stack_before in before["columns"].items():
        x, z = (int(v) for v in key.split(","))
        b = classify(stack_before)
        if not b or b[1] not in SOIL:
            continue
        a = classify(after["columns"].get(key, []))
        if not a:
            continue
        gy, gb, cover, gi = b
        agy, agb, acover, agi = a
        in_corridor = (x0 <= x <= x1 and zc - half <= z <= zc + half)
        # (1) any road material above the ground block, in the cover's space
        above = [blk for y, blk in after["columns"][key] if y > agy and blk in ROAD]
        if above:
            out["road_blocks_above_ground"] += len(above)
            if len(out["above_ground_examples"]) < 20:
                out["above_ground_examples"].append([key, above])
        # (2) cover block replaced by a road material at the cover level itself
        if cover and acover != cover:
            for y, blk in after["columns"][key]:
                if gy < y <= agy and blk in ROAD:
                    out["cover_mutated_to_road"] += 1
                    if len(out["cover_mutated_examples"]) < 20:
                        out["cover_mutated_examples"].append([key, y, blk])
                    break
        worn = agb in ROAD
        if in_corridor:
            k = "covered" if cover else "open"
            out["corridor"][k] += 1
            if worn:
                out["corridor"][k + "_worn"] += 1
        cell = (x >> 2, z >> 2)
        d = cells.setdefault(cell, {"covered": 0, "covered_worn": 0,
                                    "open": 0, "open_worn": 0, "worn": 0})
        if worn:
            d["worn"] += 1
        k = "covered" if cover else "open"
        d[k] += 1
        if worn:
            d[k + "_worn"] += 1
    active = {c: v for c, v in cells.items() if v["worn"] > 0}
    out["active_cells"]["cell_count"] = len(active)
    for v in active.values():
        for k in ("covered", "covered_worn", "open", "open_worn"):
            out["active_cells"][k] += v[k]
    for k in ("corridor", "active_cells"):
        d = out[k]
        base_c = "covered" if k == "corridor" else "covered"
        d["covered_worn_fraction"] = round(d["covered_worn"] / d["covered"], 4) if d["covered"] else None
        d["open_worn_fraction"] = round(d["open_worn"] / d["open"], 4) if d["open"] else None
    return out


def composition_metrics(before, after, route):
    """D4: material band [0.65,0.80) must be coarse_dirt at road stage, never downgraded."""
    x0, x1, zc, half = route
    out = {"band_columns": 0, "band_coarse": 0, "band_path": 0, "band_other": 0,
           "band_examples": [], "trail_band_columns": 0, "trail_band_path": 0}
    for x in range(x0, x1 + 1):
        for z in range(zc - half, zc + half + 1):
            key = "%d,%d" % (x, z)
            a = classify(after["columns"].get(key, []))
            if not a:
                continue
            b = classify(before["columns"].get(key, []))
            material = _unit_hash(x, z, 0x9E37)
            density = _unit_hash(x, z, 0x51ED)
            prev = b[1] if b else "ABSENT"
            if 0.65 <= material < 0.80 and density < 0.93:
                out["band_columns"] += 1
                if a[1] == "minecraft:coarse_dirt":
                    out["band_coarse"] += 1
                elif a[1] == "minecraft:dirt_path" and prev != "minecraft:coarse_dirt":
                    out["band_path"] += 1
                    if len(out["band_examples"]) < 30:
                        out["band_examples"].append([key, prev, a[1]])
                else:
                    out["band_other"] += 1
    return out


def _unit_hash(x, z, salt):
    """Mirror of RoadWearModel.unitHash (Java long arithmetic, 64-bit wrap)."""
    M = (1 << 64) - 1
    h = 1125899906842597
    h = (h * 31 + x) & M
    h = (h * 31 + z) & M
    h = (h * 31 + salt) & M
    h ^= h >> 33
    h = (h * 0xff51afd7ed558ccd) & M
    h ^= h >> 33
    h = (h * 0xc4ceb9fe1a85ec53) & M
    h ^= h >> 33
    return (h >> 11) / float(1 << 53)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--box", nargs=4, type=int)
    ap.add_argument("--ymin", type=int, default=40)
    ap.add_argument("--ymax", type=int, default=140)
    ap.add_argument("--depth", type=int, default=10)
    ap.add_argument("--route", nargs=4, type=int)
    ap.add_argument("--out")
    args = ap.parse_args()

    if args.mode == "snapshot":
        world, out = args.files
        snap = snapshot(world, *args.box, args.ymin, args.ymax, args.depth)
        with open(out, "w") as f:
            json.dump(snap, f)
        print(json.dumps({"out": out, "columns": len(snap["columns"])}))
        return

    before = json.load(open(args.files[0]))
    after = json.load(open(args.files[1]))
    if args.mode == "road":
        rep = road_metrics(before, after, args.route)
    elif args.mode == "cover":
        rep = cover_metrics(before, after)
    elif args.mode == "composition":
        rep = composition_metrics(before, after, args.route)
    else:
        raise SystemExit("unknown mode")
    if args.out:
        with open(args.out, "w") as f:
            json.dump(rep, f, indent=1)
    slim = {k: v for k, v in rep.items() if k not in ("strip", "changed_columns", "examples")}
    print(json.dumps(slim, indent=1))


if __name__ == "__main__":
    main()

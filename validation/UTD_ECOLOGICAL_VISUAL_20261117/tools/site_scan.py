#!/usr/bin/env python3
"""Read-only column profiling for site selection and D3 cover analysis.

Extends the campaign anvil reader with a full top-of-column stack so the
ground and the decorative cover above it can be inspected separately.

Usage:
  site_scan.py <world_dir> <x0> <z0> <x1> <z1> [ymin] [ymax]
"""
import sys, os, json, statistics
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(__file__))
import anvil

AIR = set(anvil.AIR)
# Same decorative-cover class as the production D3 rule: ground vegetation, flowers,
# dead bush, snow layer, vines and tree canopy. Water is NOT cover.
COVER = set(anvil.DECOR) - {"minecraft:water"}
# anvil.DECOR already excludes nothing else important; keep explicit for auditability.
COVER |= {"minecraft:snow"}


def column_stack(root, x, z, ymin, ymax, depth=8):
    """Return [(y, block)] for up to `depth` non-air blocks from the top, plus all air gaps kept."""
    cx, cz = root.get("xPos"), root.get("zPos")
    if cx is None or cz is None:
        return None
    if not (cx * 16 <= x < cx * 16 + 16 and cz * 16 <= z < cz * 16 + 16):
        return None
    lx, lz = x - cx * 16, z - cz * 16
    sections = {}
    for sec in root.get("sections") or []:
        sy = sec.get("Y", 0)
        if (ymin >> 4) <= sy <= (ymax >> 4):
            sections[sy] = sec
    stack = []
    for sy in sorted(sections.keys(), reverse=True):
        bs = sections[sy].get("block_states")
        if not bs:
            continue
        blocks = anvil.unpack_section(bs)
        for ly in range(15, -1, -1):
            wy = sy * 16 + ly
            if wy < ymin or wy > ymax:
                continue
            name = blocks[(ly << 8) | (lz << 4) | lx]
            if name in AIR:
                continue
            stack.append((wy, name))
            if len(stack) >= depth:
                return stack
    return stack


def chunks_in_box(world_dir, x0, z0, x1, z1):
    regions = set()
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            regions.add((cx >> 5, cz >> 5))
    for rx, rz in sorted(regions):
        p = os.path.join(world_dir, "region", "r.%d.%d.mca" % (rx, rz))
        if not os.path.exists(p):
            continue
        for cx in range(rx * 32, rx * 32 + 32):
            for cz in range(rz * 32, rz * 32 + 32):
                if (cx * 16 + 15) < x0 or (cx * 16) > x1:
                    continue
                if (cz * 16 + 15) < z0 or (cz * 16) > z1:
                    continue
                try:
                    root = anvil.read_chunk_raw(p, cx, cz)
                except Exception:
                    continue
                if root is not None:
                    yield cx, cz, root


def main():
    world = sys.argv[1]
    x0, z0, x1, z1 = map(int, sys.argv[2:6])
    ymin = int(sys.argv[6]) if len(sys.argv) > 6 else 40
    ymax = int(sys.argv[7]) if len(sys.argv) > 7 else 140

    ground = Counter()
    cover = Counter()
    stacks = {}
    for cx, cz, root in chunks_in_box(world, x0, z0, x1, z1):
        for x in range(max(x0, cx * 16), min(x1, cx * 16 + 15) + 1):
            for z in range(max(z0, cz * 16), min(z1, cz * 16 + 15) + 1):
                st = column_stack(root, x, z, ymin, ymax)
                if not st:
                    continue
                stacks[(x, z)] = st
                gi = next((i for i, (y, b) in enumerate(st) if b not in COVER), None)
                if gi is None:
                    ground["<only cover>"] += 1
                    continue
                ground[st[gi][1]] += 1
                for y, b in st[:gi]:
                    cover[b] += 1

    # flatness over natural-soil columns
    ys = [st[next(i for i, (y, b) in enumerate(st) if b not in COVER)][0]
          for st in stacks.values()
          if any(b not in COVER for y, b in st)]
    natural = [k for k in ground if k in ("minecraft:grass_block", "minecraft:dirt",
                                          "minecraft:coarse_dirt", "minecraft:dirt_path")]
    report = {
        "box": [x0, z0, x1, z1],
        "columns": len(stacks),
        "ground_census": dict(ground.most_common(15)),
        "cover_census": dict(cover.most_common(15)),
        "cover_columns": sum(1 for st in stacks.values()
                             if st and st[0][1] in COVER),
        "natural_soil_columns": sum(ground[k] for k in natural),
        "ground_y_mean": round(statistics.mean(ys), 2) if ys else None,
        "ground_y_sd": round(statistics.pstdev(ys), 2) if len(ys) > 1 else 0,
        "ground_y_min": min(ys) if ys else None,
        "ground_y_max": max(ys) if ys else None,
    }
    print(json.dumps(report, indent=1))

    # best straight X-runs at fixed z: all natural soil, low y spread
    best = []
    by_z = defaultdict(dict)
    for (x, z), st in stacks.items():
        if not st:
            continue
        gi = next((i for i, (y, b) in enumerate(st) if b not in COVER), None)
        if gi is None:
            continue
        y, b = st[gi]
        if b in ("minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt"):
            by_z[z][x] = (y, b, len(st[:gi]))
    for z, row in by_z.items():
        xs = sorted(row)
        start = prev = None
        for x in xs:
            if start is None:
                start = prev = x
            elif x == prev + 1:
                prev = x
            else:
                best.append((prev - start + 1, z, start, prev))
                start = prev = x
        if start is not None:
            best.append((prev - start + 1, z, start, prev))
    best.sort(reverse=True)
    print("best straight X-runs (len, z, x0, x1):")
    for b in best[:12]:
        print("  ", b)


if __name__ == "__main__":
    main()

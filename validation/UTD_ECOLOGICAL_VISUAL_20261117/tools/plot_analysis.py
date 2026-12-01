#!/usr/bin/env python3
"""Read-only composition, patch and refuge analysis for the visual campaign.

Derived only from saved-world column snapshots (`measure.py snapshot`), never from
mod counters. Writes a JSON summary and a top-down PNG map of the snapshot box.

  plot_analysis.py <snapshot.json> <out_prefix> [--after <snapshot2.json>]

Column classes (ground = first non-cover block from the top of the stack):
  grass        minecraft:grass_block
  dirt         minecraft:dirt
  coarse       minecraft:coarse_dirt
  gravel       minecraft:gravel
  path         minecraft:dirt_path
  water        water / bubble_column / flowing_water
  other        anything else (logs, stone, sand, player blocks)
Cover classes: flowers (dandelion, poppy, cornflower, oxeye_daisy, azure_bluet,
allium, tulip, lily_of_the_valley), dead_bush, short/tall grass, fern/large_fern,
moss_carpet, sapling, mushroom, other.
"""
import json
import math
import sys
from collections import Counter, deque

from PIL import Image, ImageDraw

GRASS = "minecraft:grass_block"
DIRT = "minecraft:dirt"
COARSE = "minecraft:coarse_dirt"
GRAVEL = "minecraft:gravel"
PATH = "minecraft:dirt_path"
WATER = {"minecraft:water", "minecraft:flowing_water", "minecraft:bubble_column"}
SOIL = {GRASS, DIRT, COARSE, GRAVEL, PATH}
FLOWERS = {
    "minecraft:dandelion", "minecraft:poppy", "minecraft:cornflower",
    "minecraft:oxeye_daisy", "minecraft:azure_bluet", "minecraft:allium",
    "minecraft:red_tulip", "minecraft:orange_tulip", "minecraft:white_tulip",
    "minecraft:pink_tulip", "minecraft:lily_of_the_valley", "minecraft:sunflower",
    "minecraft:lilac", "minecraft:rose_bush", "minecraft:peony",
}
GROUND_COVER = {
    "minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern",
    "minecraft:large_fern", "minecraft:moss_carpet",
}
SAPLING = {"minecraft:oak_sapling", "minecraft:birch_sapling",
           "minecraft:spruce_sapling", "minecraft:dark_oak_sapling"}
MUSHROOM = {"minecraft:brown_mushroom", "minecraft:red_mushroom"}
CANOPY = {"minecraft:oak_leaves", "minecraft:birch_leaves", "minecraft:spruce_leaves",
          "minecraft:dark_oak_leaves", "minecraft:acacia_leaves", "minecraft:jungle_leaves"}

COLORS = {
    "grass_cover": (34, 120, 34),
    "grass_bare": (110, 190, 80),
    "dirt": (150, 105, 60),
    "coarse": (120, 80, 45),
    "gravel": (150, 150, 150),
    "path": (190, 165, 95),
    "water": (40, 90, 200),
    "other": (70, 70, 70),
}


def load(path):
    snap = json.load(open(path))
    cols = {}
    for key, stack in snap["columns"].items():
        x, z = map(int, key.split(","))
        gi = next((i for i, (y, b) in enumerate(stack) if b not in COVER_SET), None)
        if gi is None:
            continue
        y, g = stack[gi]
        cover = [b for yy, b in stack[:gi]]
        cols[(x, z)] = {"y": y, "ground": g, "cover": cover}
    return snap, cols


COVER_SET = FLOWERS | GROUND_COVER | SAPLING | MUSHROOM | CANOPY | {
    "minecraft:dead_bush", "minecraft:snow", "minecraft:vine",
    "minecraft:short_grass", "minecraft:tall_grass", "minecraft:oak_leaves",
}


def cls(c):
    g = c["ground"]
    if g == GRASS:
        return "grass_cover" if c["cover"] else "grass_bare"
    if g == DIRT:
        return "dirt"
    if g == COARSE:
        return "coarse"
    if g == GRAVEL:
        return "gravel"
    if g == PATH:
        return "path"
    if g in WATER:
        return "water"
    return "other"


def components(grid, box, want):
    """4-connected components of cells whose class passes `want`."""
    x0, z0, x1, z1 = box
    seen = set()
    comps = []
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x, z) in seen or not want(grid.get((x, z))):
                continue
            q = deque([(x, z)])
            seen.add((x, z))
            cells = []
            while q:
                cx, cz = q.popleft()
                cells.append((cx, cz))
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    n = (cx + dx, cz + dz)
                    if n in seen or not (x0 <= n[0] <= x1 and z0 <= n[1] <= z1):
                        continue
                    if want(grid.get(n)):
                        seen.add(n)
                        q.append(n)
            comps.append(cells)
    return comps


def perimeter(cells):
    s = set(cells)
    p = 0
    for x, z in cells:
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, z + dz) not in s:
                p += 1
    return p


def summarize(cols, box):
    x0, z0, x1, z1 = box
    cls_map = {k: cls(v) for k, v in cols.items()}
    total = len(cls_map)
    ground_census = Counter(v["ground"] for v in cols.values())
    cover_census = Counter()
    flowers = dead_bush = saplings = mushrooms = canopy = 0
    for v in cols.values():
        for b in v["cover"]:
            cover_census[b] += 1
            if b in FLOWERS:
                flowers += 1
            elif b == "minecraft:dead_bush":
                dead_bush += 1
            elif b in SAPLING:
                saplings += 1
            elif b in MUSHROOM:
                mushrooms += 1
            elif b in CANOPY:
                canopy += 1

    soil = sum(1 for v in cols.values() if v["ground"] in SOIL)
    grass = sum(1 for v in cols.values() if v["ground"] == GRASS)
    covered = sum(1 for v in cols.values() if v["ground"] == GRASS and v["cover"])
    degraded_ground = sum(1 for c in cls_map.values() if c in ("dirt", "coarse", "gravel"))
    bare = sum(1 for c in cls_map.values() if c == "grass_bare")

    # Patch statistics over three independent surfaces.
    def patch_stats(pred, name, min_size=5):
        comps = components(cls_map, box, pred)
        big = [c for c in comps if len(c) >= min_size]
        sizes = sorted((len(c) for c in big), reverse=True)
        compact = []
        for c in big:
            p = perimeter(c)
            ideal = 4.0 * math.sqrt(len(c))
            compact.append(p / ideal if ideal else 0.0)
        return {
            "surface": name,
            "components_ge_%d" % min_size: len(big),
            "largest": sizes[:10],
            "largest_share_of_box": round(sizes[0] / total, 3) if sizes else 0.0,
            "perimeter_over_rect_mean": round(sum(compact) / len(compact), 3) if compact else 0.0,
            "perimeter_over_rect_max": round(max(compact), 3) if compact else 0.0,
        }

    patches = [
        patch_stats(lambda c: c in ("dirt", "coarse", "gravel"), "degraded_ground"),
        patch_stats(lambda c: c == "grass_bare", "bare_grass"),
        patch_stats(lambda c: c == "grass_cover", "intact_cover"),
    ]

    # Per-chunk table (chunk = 16x16 aligned on the snapshot box only if box is aligned).
    chunks = {}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            key = (x >> 4, z >> 4)
            d = chunks.setdefault(key, {"n": 0, "grass": 0, "cover": 0, "degraded": 0,
                                        "flowers": 0, "dead": 0, "gravel": 0})
            d["n"] += 1
            c = cls_map.get((x, z))
            if c is None:
                continue
            if c.startswith("grass"):
                d["grass"] += 1
            if c == "grass_cover":
                d["cover"] += 1
            if c in ("dirt", "coarse", "gravel"):
                d["degraded"] += 1
            if c == "gravel":
                d["gravel"] += 1
            for b in cols[(x, z)]["cover"]:
                if b in FLOWERS:
                    d["flowers"] += 1
                elif b == "minecraft:dead_bush":
                    d["dead"] += 1
    chunk_rows = []
    for (cx, cz), d in sorted(chunks.items()):
        chunk_rows.append({
            "cx": cx, "cz": cz, "columns": d["n"],
            "grass_frac": round(d["grass"] / d["n"], 3),
            "cover_frac": round(d["cover"] / d["n"], 3),
            "degraded_frac": round(d["degraded"] / d["n"], 3),
            "gravel": d["gravel"], "flowers": d["flowers"], "dead_bush": d["dead"],
        })

    # Refuge evidence: intact-cover columns inside chunks whose degraded fraction >= 0.25.
    refuge_cols = 0
    refuge_chunk_cols = 0
    for row in chunk_rows:
        if row["degraded_frac"] >= 0.25:
            refuge_chunk_cols += row["columns"]
            refuge_cols += round(row["cover_frac"] * row["columns"])
    return {
        "box": box,
        "columns": total,
        "soil_columns": soil,
        "grass_columns": grass,
        "covered_grass_columns": covered,
        "cover_fraction_of_grass": round(covered / grass, 3) if grass else 0.0,
        "degraded_ground_columns": degraded_ground,
        "degraded_fraction_of_soil": round(degraded_ground / soil, 3) if soil else 0.0,
        "bare_grass_columns": bare,
        "flowers": flowers,
        "dead_bush": dead_bush,
        "saplings": saplings,
        "mushrooms": mushrooms,
        "canopy_blocks": canopy,
        "intact_columns_inside_degraded_chunks": refuge_cols,
        "columns_inside_degraded_chunks": refuge_chunk_cols,
        "intact_fraction_inside_degraded_chunks": round(refuge_cols / refuge_chunk_cols, 3)
        if refuge_chunk_cols else 0.0,
        "ground_census": dict(ground_census.most_common()),
        "cover_census": dict(cover_census.most_common(20)),
        "patches": patches,
        "chunks": chunk_rows,
        "class_counts": dict(Counter(cls_map.values()).most_common()),
    }


def render(cols, box, out_png, title):
    x0, z0, x1, z1 = box
    w, h = x1 - x0 + 1, z1 - z0 + 1
    scale = 8
    img = Image.new("RGB", (w * scale, h * scale), (0, 0, 0))
    px = img.load()
    for (x, z), v in cols.items():
        c = cls(v)
        col = COLORS[c]
        for dy in range(scale):
            for dx in range(scale):
                px[(x - x0) * scale + dx, (z - z0) * scale + dy] = col
    d = ImageDraw.Draw(img)
    # chunk boundaries every 16 blocks
    for x in range(x0, x1 + 1):
        if x % 16 == 0:
            xx = (x - x0) * scale
            d.line([(xx, 0), (xx, h * scale)], fill=(255, 255, 255), width=1)
    for z in range(z0, z1 + 1):
        if z % 16 == 0:
            zz = (z - z0) * scale
            d.line([(0, zz), (w * scale, zz)], fill=(255, 255, 255), width=1)
    # flower / dead-bush / gravel markers
    for (x, z), v in cols.items():
        cx = (x - x0) * scale + scale // 2
        cz = (z - z0) * scale + scale // 2
        if any(b in FLOWERS for b in v["cover"]):
            d.ellipse([cx - 2, cz - 2, cx + 2, cz + 2], fill=(255, 230, 40))
        elif "minecraft:dead_bush" in v["cover"]:
            d.point([cx, cz], fill=(20, 20, 20))
    d.text((6, 6), title, fill=(255, 255, 255))
    img.save(out_png)


def main():
    snap_path, prefix = sys.argv[1], sys.argv[2]
    snap, cols = load(snap_path)
    box = tuple(snap["box"])
    summary = summarize(cols, box)
    with open(prefix + "_summary.json", "w") as f:
        json.dump(summary, f, indent=1)
    render(cols, box, prefix + "_map.png", prefix.split("/")[-1])
    print(json.dumps({k: v for k, v in summary.items()
                      if k not in ("chunks", "ground_census", "cover_census")}, indent=1))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Derive road geometry statistics from measurement JSON files."""
import json, sys, statistics
from collections import Counter


def analyze(path):
    d = json.load(open(path))
    r = d["road"]
    widths = r["widths"]
    strip = r["strip"]
    rep = {"file": path, "label": d.get("label"), "wall": d.get("wall_clock")}
    rep["columns"] = len(widths)
    rep["covered"] = r["covered_columns"]
    rep["covered_fraction"] = r["covered_fraction"]
    rep["mean_width"] = r["mean_width"]
    rep["max_width"] = r["max_width"]
    rep["width_hist"] = dict(Counter(widths))
    nz = [w for w in widths if w > 0]
    rep["mean_width_where_present"] = round(statistics.mean(nz), 3) if nz else 0
    rep["sd_width"] = round(statistics.pstdev(nz), 3) if len(nz) > 1 else 0
    # centre line and jitter (z centroid of road columns)
    centres = []
    for x in sorted(strip, key=lambda s: int(s)):
        zs = [int(z) for z, (y, b) in strip[x]["z"].items()
              if b in ("minecraft:dirt_path", "minecraft:coarse_dirt")]
        centres.append(statistics.mean(zs) if zs else None)
    present = [c for c in centres if c is not None]
    rep["centre_sd"] = round(statistics.pstdev(present), 3) if len(present) > 1 else 0
    rep["width_changes"] = sum(1 for a, b in zip(widths, widths[1:]) if a != b)
    rep["runs"] = r["runs"]
    # surface type mix on road columns
    mix = Counter()
    ys = []
    for x, v in strip.items():
        for z, (y, b) in v["z"].items():
            if b in ("minecraft:dirt_path", "minecraft:coarse_dirt"):
                mix[b] += 1
                ys.append(y)
    rep["road_block_mix"] = dict(mix)
    if ys:
        rep["road_y_min"], rep["road_y_max"] = min(ys), max(ys)
    rep["gaps"] = [g for g in gaps(widths)]
    return rep


def gaps(widths):
    """List maximal runs of zero-width columns (length >= 1)."""
    out = []
    start = None
    for i, w in enumerate(widths):
        if w == 0 and start is None:
            start = i
        elif w > 0 and start is not None:
            out.append((start, i - 1, i - start))
            start = None
    if start is not None:
        out.append((start, len(widths) - 1, len(widths) - start))
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(json.dumps(analyze(p), indent=1))

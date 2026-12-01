#!/usr/bin/env python3
"""Read-only survey of already-generated terrain to choose test sites.

Scans the saved world (no generation, no writes) and reports:
  * flattest 8-wide corridors (for road routes)
  * tree (log) density per 32x32 block tile (for forestry plots)
  * water/stone surface coverage
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import anvil

WD = "/tmp/opencode/utd140pc/server/world"
x0, z0, x1, z1 = -112, -48, 112, 208

surf = anvil.box_surface(WD, x0, z0, x1, z1, ymin=40, ymax=140)
print("columns", len(surf))

# log columns = tree trunks visible as surface (leaves are skipped)
logs = {k: v for k, v in surf.items() if v[1].endswith("_log")}
water = {k: v for k, v in surf.items() if v[1] in ("minecraft:water",)}
stone = {k: v for k, v in surf.items() if "stone" in v[1] or "andesite" in v[1] or "granite" in v[1] or "diorite" in v[1]}
print("log columns", len(logs), "water", len(water), "stone", len(stone))

# tree density tiles
tiles = {}
for (x, z), (y, b) in logs.items():
    t = (x >> 5, z >> 5)
    tiles[t] = tiles.get(t, 0) + 1
print("top tree tiles (32x32):")
for t, n in sorted(tiles.items(), key=lambda kv: -kv[1])[:12]:
    print("  tile", t, "x", t[0]*32, "z", t[1]*32, "logs", n)

# corridor flatness: 8-wide, 64-long, both orientations
def corridor_stats(xa, za, xb, zb):
    hs = []
    blocks = []
    for x in range(xa, xb + 1):
        for z in range(za, zb + 1):
            v = surf.get((x, z))
            if v is None:
                return None
            hs.append(v[0]); blocks.append(v[1])
    if not hs:
        return None
    rng = max(hs) - min(hs)
    mean = sum(hs) / len(hs)
    var = sum((h - mean) ** 2 for h in hs) / len(hs)
    bad = sum(1 for b in blocks if b == "minecraft:water" or b.endswith("_log"))
    return rng, mean, var ** 0.5, bad

cands = []
for z in range(z0, z1 - 8, 8):
    for x in range(x0, x1 - 64, 8):
        s = corridor_stats(x, z, x + 63, z + 7)
        if s:
            cands.append((s[0], s[2], s[3], "X", x, z, s[1]))
for x in range(x0, x1 - 8, 8):
    for z in range(z0, z1 - 64, 8):
        s = corridor_stats(x, z, x + 7, z + 63)
        if s:
            cands.append((s[0], s[2], s[3], "Z", x, z, s[1]))
cands.sort()
print("flattest corridors (range, sd, obstacles, axis, x, z, meanY):")
for c in cands[:12]:
    print("  ", tuple(round(v, 2) if isinstance(v, float) else v for v in c))

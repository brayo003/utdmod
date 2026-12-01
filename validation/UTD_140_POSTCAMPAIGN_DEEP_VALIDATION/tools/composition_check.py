#!/usr/bin/env python3
"""Corrected composition audit for the three road routes.

The checkpoint JSON files store a `status` field produced by an earlier analyzer whose
branch order checked block eligibility before checking `solid == expected`. Because worn
blocks are not "eligible", every already-worn column was labelled `blocked:*`, even when it
matched the expected composition. This script recomputes composition status directly from
(x, z, stage, actual block) and does not use the stored status field.

Output: <campaign>/ANALYSIS/COMPOSITION_CHECK.json (under 10_ROAD_QUALITY/ANALYSIS).
"""
import json
import os
import sys
from collections import Counter

E = "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION"
sys.path.insert(0, os.path.join(E, "tools"))
import roadstate as rs

WORN = ("minecraft:dirt_path", "minecraft:coarse_dirt")
CAN_WEAR = ("minecraft:grass_block", "minecraft:dirt")

ROUTES = {
    "straight": os.path.join(E, "10_ROAD_QUALITY", "main_b_pass20.json"),
    "arc": os.path.join(E, "20_ROAD_GEOMETRY", "arc_c_pass04.json"),
    "branch": os.path.join(E, "20_ROAD_GEOMETRY", "branch_run_pass10.json"),
}


def audit(path):
    cols = json.load(open(path))["boxes"]["road"]["columns"]
    counts = Counter()
    mismatches = []
    applied_kinds = Counter()
    worn_applied = 0
    for c in cols:
        exp = c["expected"]
        solid = c["solid"]
        if exp is None:
            if solid in WORN:
                counts["unexpected_worn"] += 1
            else:
                counts["no_expectation"] += 1
            continue
        counts["expected"] += 1
        if solid == exp:
            counts["applied"] += 1
            applied_kinds[exp] += 1
            if solid in WORN:
                worn_applied += 1
        elif solid in WORN:
            counts["mismatch"] += 1
            mismatches.append(dict(x=c["x"], z=c["z"], stage=c["stage"],
                                   actual=solid, expected=exp,
                                   material=round(rs.unit_hash(c["x"], c["z"], 0x9E37), 4),
                                   density=round(rs.unit_hash(c["x"], c["z"], 0x51ED), 4)))
        elif c["exact"] in CAN_WEAR:
            counts["pending"] += 1
        else:
            counts["blocked:" + c["exact"]] += 1
    worn = sum(1 for c in cols if c["solid"] in WORN)
    return dict(
        columns=len(cols),
        worn=worn,
        expected=counts["expected"],
        applied=counts["applied"],
        applied_by_material=dict(applied_kinds),
        worn_applied=worn_applied,
        mismatch=counts["mismatch"],
        pending=counts["pending"],
        blocked={k.split(":", 1)[1]: v for k, v in counts.items() if k.startswith("blocked:")},
        unexpected_worn=counts["unexpected_worn"],
        worn_accuracy=round(worn_applied / worn, 4) if worn else None,
        mismatches=mismatches,
    )


def main():
    out = {"note": "Recomputed without the stored checkpoint `status` field; see module docstring.",
           "routes": {name: audit(path) for name, path in ROUTES.items()}}
    dest = os.path.join(E, "10_ROAD_QUALITY", "ANALYSIS", "COMPOSITION_CHECK.json")
    with open(dest, "w") as f:
        json.dump(out, f, indent=1)
    for name, r in out["routes"].items():
        print(name, {k: r[k] for k in ("worn", "expected", "applied", "mismatch",
                                       "pending", "blocked", "worn_accuracy")})
    print("written", dest)


if __name__ == "__main__":
    main()

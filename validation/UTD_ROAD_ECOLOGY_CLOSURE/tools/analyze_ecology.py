#!/usr/bin/env python3
"""Ecology world-change analysis (D1): compare two saved-world snapshots.

Separates changes that only the ecology succession system can produce from changes the
player's own mining/felling/trampling can produce.

  analyze_ecology.py <baseline.json> <final.json> <out.json> [--md out.md]
"""
import argparse, json, sys
from collections import Counter

SIGNATURE_ABOVE = {
    "minecraft:tall_grass", "minecraft:poppy", "minecraft:oak_sapling",
    "minecraft:dead_bush", "minecraft:dandelion", "minecraft:azure_bluet",
    "minecraft:cornflower", "minecraft:oxeye_daisy", "minecraft:short_grass",
    "minecraft:fern", "minecraft:large_fern",
}
SOIL = {"minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt",
        "minecraft:dirt_path", "minecraft:podzol"}
COVER = {
    "minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern",
    "minecraft:large_fern", "minecraft:oak_leaves", "minecraft:birch_leaves",
    "minecraft:spruce_leaves", "minecraft:acacia_leaves", "minecraft:jungle_leaves",
    "minecraft:dark_oak_leaves", "minecraft:vine", "minecraft:snow",
    "minecraft:dandelion", "minecraft:poppy", "minecraft:azure_bluet",
    "minecraft:cornflower", "minecraft:oxeye_daisy", "minecraft:lily_of_the_valley",
    "minecraft:rose_bush", "minecraft:peony", "minecraft:sugar_cane",
    "minecraft:dead_bush", "minecraft:seagrass", "minecraft:tall_seagrass",
}



def classify(stack):
    if not stack:
        return None
    gi = next((i for i, (y, b) in enumerate(stack) if b not in COVER), None)
    if gi is None:
        return None
    return {"gy": stack[gi][0], "ground": stack[gi][1],
            "above": [b for y, b in stack[:gi]]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("baseline")
    ap.add_argument("final")
    ap.add_argument("out")
    ap.add_argument("--md")
    args = ap.parse_args()
    before = json.load(open(args.baseline))["columns"]
    after = json.load(open(args.final))["columns"]

    ground_changes = Counter()
    new_above = Counter()
    removed_above = Counter()
    new_above_cols = []
    ground_change_cols = []
    by_chunk = Counter()

    for key, stack_b in before.items():
        b = classify(stack_b)
        a = classify(after.get(key, []))
        if not b or not a:
            continue
        if b["ground"] != a["ground"]:
            ground_changes["%s->%s" % (b["ground"], a["ground"])] += 1
            if len(ground_change_cols) < 60:
                ground_change_cols.append([key, b["ground"], a["ground"]])
        added = [x for x in a["above"] if x not in b["above"]]
        removed = [x for x in b["above"] if x not in a["above"]]
        for x in added:
            new_above[x] += 1
        for x in removed:
            removed_above[x] += 1
        if added:
            x, z = (int(v) for v in key.split(","))
            by_chunk["%d,%d" % (x >> 4, z >> 4)] += len(added)
            if len(new_above_cols) < 80:
                new_above_cols.append([key, b["ground"], a["ground"], added])

    sig_above = sum(v for k, v in new_above.items() if k in SIGNATURE_ABOVE)
    report = {
        "columns_before": len(before),
        "columns_after": len(after),
        "ground_changes": dict(ground_changes),
        "new_blocks_above_ground": dict(new_above),
        "ecology_signature_blocks": sig_above,
        "removed_blocks_above_ground": dict(removed_above),
        "new_above_by_chunk": dict(by_chunk),
        "new_above_examples": new_above_cols,
        "ground_change_examples": ground_change_cols,
    }
    with open(args.out, "w") as f:
        json.dump(report, f, indent=1)

    if args.md:
        L = ["# Ecology world-change analysis\n",
             "Baseline: `%s`  " % args.baseline,
             "Final: `%s`\n" % args.final,
             "## Ground block changes\n"]
        for k, v in ground_changes.most_common():
            L.append("* `%s`: %d" % (k, v))
        L.append("\n## Blocks that appeared above ground\n")
        for k, v in new_above.most_common():
            L.append("* `%s`: %d" % (k, v))
        L.append("\nEcology-signature new blocks: **%d**" % sig_above)
        L.append("\n## Blocks removed above ground (player trampling/felling)\n")
        for k, v in removed_above.most_common(12):
            L.append("* `%s`: %d" % (k, v))
        L.append("\n## New blocks by chunk\n")
        for k, v in sorted(by_chunk.items()):
            L.append("* chunk %s: %d" % (k, v))
        L.append("\n## Examples (first 40)\n")
        for row in new_above_cols[:40]:
            L.append("* `%s` ground %s→%s added %s" % tuple(row))
        with open(args.md, "w") as f:
            f.write("\n".join(L) + "\n")

    print(json.dumps({k: v for k, v in report.items()
                      if k not in ("new_above_examples", "ground_change_examples")}, indent=1))


if __name__ == "__main__":
    main()

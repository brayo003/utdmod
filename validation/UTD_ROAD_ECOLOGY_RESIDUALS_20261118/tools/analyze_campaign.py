#!/usr/bin/env python3
"""Campaign analysis for the road experiment (R1/R2).

Reads only saved artifacts: Anvil world snapshots and recorded `/utdserver chunkinfo`
telemetry. Produces one JSON and one Markdown report per run.

  analyze_campaign.py --ledger logs/R1_road_ledger.json --prefix R1_road \
      --route 864 927 -268 4 --out 10_ROAD/R1_analysis.json --md 70_VERDICTS/R1_ANALYSIS.md
"""
import argparse, json, os, re, sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(__file__))
import measure

CELL_RE = re.compile(r"(\d+)=([A-Z_]+):([\d.]+)/([\d.]+):(\d+)")


def parse_spatial(line):
    cells = []
    for m in CELL_RE.finditer(line):
        cells.append({"i": int(m.group(1)), "stage": m.group(2),
                      "exposure": float(m.group(3)), "durable": float(m.group(4)),
                      "cursor": int(m.group(5))})
    return cells


def chunkinfo_metrics(entry):
    out = {}
    for key, text in (entry.get("chunkinfo") or {}).items():
        cells = parse_spatial(text)
        if not cells:
            out[key] = {"present": False}
            continue
        touched = [c for c in cells if c["exposure"] > 0 or c["durable"] > 0]
        cursors = sorted({c["cursor"] for c in touched})
        stages = Counter(c["stage"] for c in touched)
        m = re.search(r"exposure=([\d.]+)", text)
        out[key] = {
            "present": True,
            "chunk_exposure": float(m.group(1)) if m else None,
            "touched_cells": len(touched),
            "touched_indices": [c["i"] for c in touched],
            "distinct_cursors": cursors,
            "distinct_cursor_count": len(cursors),
            "stage_counts": dict(stages),
            "max_cell_exposure": max((c["exposure"] for c in cells), default=0.0),
            "cell_rows": sorted({c["i"] // 4 for c in touched}),
            "cell_cols": sorted({c["i"] % 4 for c in touched}),
        }
    return out


def worn_row_metrics(road, route):
    """Distinct 4x4 cell rows and columns that contain at least one worn road column."""
    x0, x1, zc, half = route
    rows, cols, per_cell = set(), set(), Counter()
    for key, cell in road["worn_cells"].items():
        cx, cz = (int(v) for v in key.split(","))
        rows.add(cz)
        cols.add(cx)
        per_cell[(cx, cz)] = cell["road"]
    return {"worn_cell_rows": sorted(rows), "worn_cell_count": len(per_cell),
            "worn_cell_columns": sorted(cols),
            "road_columns_per_cell": {("%d,%d" % k): v for k, v in per_cell.items()}}


def cell_stage_map(chunkinfo):
    """4x4 cell → final road stage, from the chunkinfo telemetry of the final snapshot."""
    out = {}
    for key, text in (chunkinfo or {}).items():
        cx, cz = (int(v) for v in key.split(","))
        for c in parse_spatial(text):
            out[("%d,%d" % (cx * 4 + c["i"] % 4, cz * 4 + c["i"] // 4))] = c["stage"]
    return out


def composition_by_stage(before, after, route, stages):
    """D4 restricted to cells whose final stage is ESTABLISHED_ROAD."""
    x0, x1, zc, half = route
    out = {"road_cells": 0, "road_band": 0, "road_band_coarse": 0,
           "road_band_path": 0, "road_band_other": 0,
           "road_band_path_examples": [], "by_stage": {}}
    for x in range(x0, x1 + 1):
        for z in range(zc - half, zc + half + 1):
            stage = stages.get(("%d,%d" % (x >> 2, z >> 2)))
            if stage is None:
                continue
            b = measure.classify(before["columns"].get("%d,%d" % (x, z), []))
            a = measure.classify(after["columns"].get("%d,%d" % (x, z), []))
            if not a:
                continue
            bucket = out["by_stage"].setdefault(stage, {"columns": 0, "bands": 0,
                                                       "coarse": 0, "path": 0})
            bucket["columns"] += 1
            material = _unit_hash(x, z, 0x9E37)
            density = _unit_hash(x, z, 0x51ED)
            if not (0.65 <= material < 0.80 and density < 0.93):
                continue
            bucket["bands"] += 1
            if stage == "ESTABLISHED_ROAD":
                out["road_band"] += 1
                if a[1] == "minecraft:coarse_dirt":
                    out["road_band_coarse"] += 1
                elif a[1] == "minecraft:dirt_path":
                    out["road_band_path"] += 1
                    if len(out["road_band_path_examples"]) < 40:
                        out["road_band_path_examples"].append(
                            ["%d,%d" % (x, z), (b[1] if b else "ABSENT"), a[1]])
                else:
                    out["road_band_other"] += 1
            if a[1] == "minecraft:coarse_dirt":
                bucket["coarse"] += 1
            elif a[1] == "minecraft:dirt_path":
                bucket["path"] += 1
    out["road_cells"] = sum(1 for s in stages.values() if s == "ESTABLISHED_ROAD")
    return out


def _unit_hash(x, z, salt):
    return measure._unit_hash(x, z, salt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--route", nargs=4, type=int, required=True,
                    help="x0 x1 z half")
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", required=True)
    ap.add_argument("--before", help="explicit baseline world snapshot (for run continuations)")
    ap.add_argument("--before-ci", help="<ledger.json>:<label> providing the baseline chunkinfo")
    args = ap.parse_args()

    ledger = json.load(open(args.ledger))
    snaps = [e for e in ledger if e.get("label", "").startswith(args.prefix)]
    if args.before:
        baseline = {"label": "explicit baseline", "world_snapshot": args.before,
                    "chunkinfo": {}}
        if args.before_ci:
            ci_path, ci_label = args.before_ci.rsplit(":", 1)
            ci_ledger = json.load(open(ci_path))
            ci_entry = [e for e in ci_ledger if e.get("label") == ci_label][-1]
            baseline["chunkinfo"] = ci_entry.get("chunkinfo") or {}
    else:
        baseline = next(e for e in snaps if e["label"].endswith("pass00"))
    # A resumed campaign can append more than one entry with the same label; the last
    # write is the authoritative end-of-run snapshot (see raw/README_OPERATIONAL_INCIDENTS.md).
    final = [e for e in snaps if e["label"].endswith("final")][-1]
    before = json.load(open(baseline["world_snapshot"]))
    after = json.load(open(final["world_snapshot"]))

    route = tuple(args.route)
    road = measure.road_metrics(before, after, route)
    cover = measure.cover_metrics(before, after)
    comp = measure.composition_metrics(before, after, route)
    cover_deep = measure.cover_deep(before, after, route)
    stages = cell_stage_map(final.get("chunkinfo"))
    comp_stage = composition_by_stage(before, after, route, stages)
    road.update(worn_row_metrics(road, route))

    passes = [e for e in ledger if e.get("event") == "pass" and e["pass"] >= 1]
    ci_baseline = chunkinfo_metrics(baseline)
    ci_final = chunkinfo_metrics(final)

    report = {
        "prefix": args.prefix,
        "passes": [{"pass": e["pass"], "lane": e["lane"], "direction": e["direction"],
                    "ok": e["ok"], "skipped": e.get("skipped_waypoints"),
                    "duration_s": e["duration_s"]} for e in passes],
        "route": {"x0": route[0], "x1": route[1], "z": route[2], "half": route[3]},
        "road": {k: v for k, v in road.items() if k != "strip"},
        "cover": cover,
        "cover_deep": cover_deep,
        "composition": comp,
        "composition_by_stage": comp_stage,
        "chunkinfo_baseline": ci_baseline,
        "chunkinfo_final": ci_final,
        "world_paths": {"before": baseline["world_snapshot"],
                        "after": final["world_snapshot"]},
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(report, f, indent=1)

    # ---- markdown ----
    L = []
    L.append("# %s — analysed road evidence\n" % args.prefix)
    L.append("Source: `%s` and `%s` (read from the saved world).\n" % (
        baseline["world_snapshot"], final["world_snapshot"]))
    L.append("## Passes\n")
    L.append("| pass | lane z | direction | ok | skipped wp | seconds |")
    L.append("|---|---|---|---|---|---|")
    for p in report["passes"]:
        L.append("| %d | %d | %s | %s | %s | %.1f |" % (
            p["pass"], p["lane"], p["direction"], p["ok"], p["skipped"], p["duration_s"]))
    L.append("\n## Road geometry (%d..%d, z=%d±%d)\n" % route)
    L.append("* covered columns: %d / %d (%.1f%%)" % (
        road["covered_columns"], road["total_columns"], 100 * road["covered_fraction"]))
    L.append("* mean width: %.2f cells; max width: %d" % (road["mean_width"], road["max_width"]))
    L.append("* contiguous runs (x0..x1, length): %s" % road["runs"])
    L.append("* worn 4×4 cells: %d across rows %s" % (
        road["worn_cell_count"], road["worn_cell_rows"]))
    L.append("* road columns per cell: %s" % json.dumps(road["road_columns_per_cell"]))
    L.append("\n## Surface transitions (baseline → final)\n")
    for k, v in sorted(road["transitions"].items(), key=lambda kv: -kv[1]):
        L.append("* `%s`: %d" % (k, v))
    L.append("\n## D3 cover resolution\n")
    L.append("* covered soil columns at baseline: %d" % cover["covered_soil_columns"])
    L.append("* soil worn under cover: %d" % cover["soil_worn_under_cover"])
    L.append("* cover removed/changed: %d / %d" % (cover["cover_removed"], cover["cover_changed"]))
    L.append("* examples (worn under cover): %s" % json.dumps(cover["examples"][:8]))
    L.append("\n## D3 causal checks\n")
    L.append("* road blocks above ground (must be 0): %d" % cover_deep["road_blocks_above_ground"])
    L.append("* cover block replaced by road material (must be 0): %d"
             % cover_deep["cover_mutated_to_road"])
    cc = cover_deep["corridor"]
    L.append("* corridor covered soil: %d worn %.1f%%; corridor open soil: %d worn %.1f%%" % (
        cc["covered"], 100 * (cc.get("covered_worn_fraction") or 0),
        cc["open"], 100 * (cc.get("open_worn_fraction") or 0)))
    ac = cover_deep["active_cells"]
    L.append("* active cells (%d): covered %d worn %.1f%%; open %d worn %.1f%%" % (
        ac["cell_count"], ac["covered"], 100 * (ac.get("covered_worn_fraction") or 0),
        ac["open"], 100 * (ac.get("open_worn_fraction") or 0)))
    L.append("\n## D4 composition lattice\n")
    L.append("* band columns [0.65,0.80) with density<0.93: %d" % comp["band_columns"])
    L.append("* band → coarse_dirt: %d" % comp["band_coarse"])
    L.append("* band → dirt_path (FAIL if >0): %d" % comp["band_path"])
    L.append("* band other: %d" % comp["band_other"])
    L.append("\n## D4 composition restricted to ESTABLISHED_ROAD cells\n")
    L.append("* road-stage cells observed: %d" % comp_stage["road_cells"])
    L.append("* band columns in road-stage cells: %d" % comp_stage["road_band"])
    L.append("* band → coarse_dirt: %d (PASS when equal to band count)"
             % comp_stage["road_band_coarse"])
    L.append("* band → dirt_path: %d (FAIL if >0)" % comp_stage["road_band_path"])
    L.append("* band → other: %d" % comp_stage["road_band_other"])
    for st, b in sorted(comp_stage["by_stage"].items()):
        L.append("* stage %s: %d columns, %d band, %d coarse, %d path"
                 % (st, b["columns"], b["bands"], b["coarse"], b["path"]))
    L.append("\n## D2 spatial ledger (final chunkinfo)\n")
    L.append("| chunk | exposed cells | distinct cursors | max cell exposure | stages |")
    L.append("|---|---|---|---|---|")
    for k, v in sorted(ci_final.items()):
        if not v.get("present"):
            continue
        L.append("| %s | %d | %s | %.2f | %s |" % (
            k, v["touched_cells"], v["distinct_cursors"], v["max_cell_exposure"],
            json.dumps(v["stage_counts"])))
    L.append("")
    with open(args.md, "w") as f:
        f.write("\n".join(L) + "\n")
    print(json.dumps({"out": args.out, "md": args.md,
                      "worn_cells": road["worn_cell_count"],
                      "covered_columns": road["covered_columns"],
                      "band": comp["band_columns"], "band_coarse": comp["band_coarse"],
                      "band_path": comp["band_path"]}, indent=1))


if __name__ == "__main__":
    main()

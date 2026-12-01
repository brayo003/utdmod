#!/usr/bin/env python3
"""Road-quality and geometry analysis over saved checkpoint JSON (read-only).

WARNING: `blocked_reasons()` below reads the `status` field stored in the checkpoint JSON.
That field was produced by an earlier analyzer that checked "eligible for wear" before
"matches expectation", so every already-worn column is labelled `blocked:*`. Use
`composition_check.py` / `ANALYSIS/COMPOSITION_CHECK.json` for composition results. Series,
widths, stages and region data in this script are unaffected.
"""
import glob, json, math, os, sys
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(__file__))
import roadstate as rs

E = "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION"
MAIN_PASSES = {"main_a_pass00": 0, "main_a_pass01": 1, "main_a_pass02": 2,
               "main_b_pass04": 6, "main_b_pass08": 10, "main_b_pass12": 14,
               "main_b_pass16": 18, "main_b_pass20": 22}
ARC_PASSES = {"arc_run_pass00": 0, "arc_run_pass04": 4, "arc_run_pass08": 8,
              "arc_run_pass12": 12, "arc_c_pass04": 16}
ARC_PTS = [(-1216, 1300), (-1212, 1291), (-1206, 1285), (-1198, 1283),
           (-1191, 1285), (-1186, 1291), (-1184, 1299), (-1184, 1307)]
BRANCH_PASSES = {"branch_run_pass00": 0, "branch_run_pass04": 4,
                 "branch_run_pass08": 8, "branch_run_pass10": 10}
BRANCH_BOXES = {
    "north_branch": (-1260, 1327, -1252, 1337),
    "south_branch": (-1268, 1341, -1260, 1351),
    "trunk": (-1272, 1335, -1241, 1343),
}
WORN = ("minecraft:dirt_path", "minecraft:coarse_dirt")


def straight_profile(cols, xa, xb, za, zb):
    widths, centers, gaps = [], [], []
    for x in range(xa, xb + 1):
        zs = [c["z"] for c in cols if c["x"] == x and c["solid"] in WORN and za <= c["z"] <= zb]
        widths.append(len(zs))
        centers.append(sum(zs) / len(zs) if zs else None)
        if not zs:
            gaps.append(x)
    present = [w for w in widths if w > 0]
    cs = [c for c in centers if c is not None]
    mean_c = sum(cs) / len(cs) if cs else 0
    sd_c = (sum((c - mean_c) ** 2 for c in cs) / len(cs)) ** 0.5 if cs else 0
    runs = 0
    prev = False
    for w in widths:
        cur = w > 0
        if cur and not prev:
            runs += 1
        prev = cur
    # longest gap run
    longest = cur = 0
    for w in widths:
        if w == 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0
    return dict(route_columns=xb - xa + 1, covered=len(present),
                coverage=round(len(present) / (xb - xa + 1), 4),
                mean_width=round(sum(present) / len(present), 3) if present else 0,
                max_width=max(widths) if widths else 0,
                width_changes=sum(1 for a, b in zip(widths, widths[1:]) if a != b),
                center_sd=round(sd_c, 3), runs=runs, gaps=len(gaps),
                longest_gap=longest, widths=widths, centers=centers)


def curve_profile(cols):
    worn = [(c["x"], c["z"]) for c in cols if c["solid"] in WORN]
    dists = []
    for a, b in zip(ARC_PTS, ARC_PTS[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        for i in range(int(round(L)) + 1):
            t = i / max(1, L)
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            dists.append(rs.polyline_distance(px, pz, worn) if worn else 99)
    dists.sort()
    return dict(samples=len(dists), worn_columns=len(worn),
                within1=sum(d <= 1 for d in dists),
                within2=sum(d <= 2 for d in dists),
                median=round(dists[len(dists) // 2], 3) if dists else None,
                p90=round(dists[int(len(dists) * 0.9)], 3) if dists else None,
                max=round(max(dists), 3) if dists else None, distances=dists)


def stage_counts(rec, z0=None, z1=None):
    cells = rec["boxes"]["road"]["cells"]
    if z0 is not None:
        cells = [c for c in cells if z0 <= (c["cz"] * 16 + 8) <= z1]
    return dict(Counter(c["stage"] for c in cells if c["expected_cols"] > 0))


def area_profile(cols, box):
    x0, z0, x1, z1 = box
    c = [x for x in cols if x0 <= x["x"] <= x1 and z0 <= x["z"] <= z1]
    worn = [x for x in c if x["solid"] in WORN]
    return dict(columns=len(c), worn=len(worn),
                path=sum(x["solid"] == "minecraft:dirt_path" for x in c),
                coarse=sum(x["solid"] == "minecraft:coarse_dirt" for x in c),
                stages=dict(Counter(x["stage"] for x in c)),
                status=dict(Counter(x["status"] for x in c)))


def blocked_reasons(cols):
    """Why expected wear did not happen, aggregated over the whole measured box."""
    return dict(Counter(x["status"] for x in cols
                        if x["status"].startswith("blocked")))


def series(files, passes):
    rows = []
    for p in files:
        name = os.path.basename(p)[:-5]
        if name not in passes:
            continue
        d = json.load(open(p))
        s = d["boxes"]["road"]["summary"]
        row = dict(name=name, passes=passes[name], worn=s["worn"], path=s["dirt_path"],
                   coarse=s["coarse_dirt"], dirt=s["dirt"], stages=stage_counts(d),
                   status=s["status"])
        rows.append(row)
    rows.sort(key=lambda r: r["passes"])
    return rows


def plot_series(rows, out, title):
    x = [r["passes"] for r in rows]
    plt.figure(figsize=(8, 4.5))
    plt.plot(x, [r["path"] for r in rows], marker="o", label="dirt_path")
    plt.plot(x, [r["coarse"] for r in rows], marker="s", label="coarse_dirt")
    plt.plot(x, [r["dirt"] for r in rows], marker="^", label="dirt")
    plt.xlabel("cumulative real passes")
    plt.ylabel("surface columns in measured box")
    plt.title(title)
    plt.grid(alpha=.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out, dpi=130)
    plt.close()


def plot_widths(prof, out, title):
    plt.figure(figsize=(9, 3.8))
    plt.bar(range(len(prof["widths"])), prof["widths"])
    plt.xlabel("route column index")
    plt.ylabel("worn width")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(out, dpi=130)
    plt.close()


def main():
    main_files = sorted(glob.glob(os.path.join(E, "10_ROAD_QUALITY", "main_*.json")))
    arc_files = sorted(glob.glob(os.path.join(E, "20_ROAD_GEOMETRY", "arc_*.json")))
    branch_files = sorted(glob.glob(os.path.join(E, "20_ROAD_GEOMETRY", "branch_*.json")))
    main_rows = series(main_files, MAIN_PASSES)
    arc_rows = series(arc_files, ARC_PASSES)
    branch_rows = series(branch_files, BRANCH_PASSES)

    final_p = os.path.join(E, "10_ROAD_QUALITY", "main_b_pass20.json")
    final = json.load(open(final_p))
    cols = final["boxes"]["road"]["columns"]
    prof = straight_profile(cols, -1272, -1240, 1333, 1346)

    arc_final = json.load(open(os.path.join(E, "20_ROAD_GEOMETRY", "arc_c_pass04.json")))
    cprof = curve_profile(arc_final["boxes"]["road"]["columns"])

    branch_final = json.load(open(os.path.join(E, "20_ROAD_GEOMETRY", "branch_run_pass10.json")))
    bcols = branch_final["boxes"]["road"]["columns"]
    branch_profiles = {name: area_profile(bcols, box) for name, box in BRANCH_BOXES.items()}

    out = dict(straight=dict(series=main_rows, final_profile=prof,
                             final_stages=stage_counts(final)),
               arc=dict(series=arc_rows, final_profile=cprof,
                        final_stages=stage_counts(arc_final),
                        blocked=blocked_reasons(arc_final["boxes"]["road"]["columns"])),
               branch=dict(series=branch_rows, profiles=branch_profiles,
                           final_stages=stage_counts(branch_final),
                           blocked=blocked_reasons(bcols)),
               straight_blocked=blocked_reasons(cols))
    os.makedirs(os.path.join(E, "10_ROAD_QUALITY", "ANALYSIS"), exist_ok=True)
    with open(os.path.join(E, "10_ROAD_QUALITY", "ANALYSIS", "road_metrics.json"), "w") as f:
        json.dump(out, f, indent=1)

    plot_series(main_rows, os.path.join(E, "10_ROAD_QUALITY", "ANALYSIS", "formation_curve.png"),
                "Straight route: formation vs real Baritone passes")
    plot_series(arc_rows, os.path.join(E, "20_ROAD_GEOMETRY", "ANALYSIS", "arc_formation.png"),
                "Curved route: formation vs real Baritone passes")
    plot_series(branch_rows, os.path.join(E, "20_ROAD_GEOMETRY", "ANALYSIS", "branch_formation.png"),
                "Branch route: formation vs real Baritone passes")
    plot_widths(prof, os.path.join(E, "10_ROAD_QUALITY", "ANALYSIS", "final_width_profile.png"),
                "Straight route width profile (x=-1272..-1240)")
    plt.figure(figsize=(7, 3.8))
    plt.hist(cprof["distances"], bins=[0, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4])
    plt.xlabel("distance from travelled column to intended arc (blocks)")
    plt.ylabel("polyline samples")
    plt.title("Curved route fidelity")
    plt.tight_layout()
    plt.savefig(os.path.join(E, "20_ROAD_GEOMETRY", "ANALYSIS", "arc_deviation.png"), dpi=130)
    plt.close()

    print(json.dumps(dict(main=main_rows, arc=arc_rows, branch=branch_rows,
                          straight=prof, branch_profiles=branch_profiles,
                          arc_profile={k: v for k, v in cprof.items() if k != "distances"}),
                     indent=1)[:6000])


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
S_CHANNEL_ENVIRONMENTAL_ACCESSIBILITY_AUDIT
campaign_reconstruction.py  (READ-ONLY, memory-bounded)

Reads the pre-filtered per-run event files produced by
  extract: grep -F -e '"event":"substrate_snapshot"' -e '"event":"perturbation"' -e '"event":"perturbation_applied"'
from the archived campaign (input side is NOT modified).

Writes ../results/campaign_reconstruction.json and prints a summary.
Evidence tiering used throughout:
  DIRECTLY OBSERVED | RECONSTRUCTED | BOUNDED INFERENCE | UNOBSERVABLE
"""
from __future__ import annotations

import json
from collections import defaultdict, Counter
from pathlib import Path

FILT = Path(__file__).resolve().parent.parent / "results" / "raw_filtered"
OUT = Path(__file__).resolve().parent.parent / "results"
OUT.mkdir(parents=True, exist_ok=True)

CADENCE = 5
SNAP_PERIOD = 20
ALPHA = 0.25 / 5.0
BURST_THRESHOLD = 0.04
A_MIN, A_MAX, M_MIN, D_MIN = 0.08, 1.0, 0.03, 0.05

FIELDS = ["activation", "peak_activation", "memory", "field_depth", "baseline",
          "structural_resistance", "stability_timer_seconds", "memory_timer_seconds",
          "burst_ewma", "external_input"]


def stats(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    if not vals:
        return None
    return {"n": len(vals), "min": min(vals), "max": max(vals), "mean": sum(vals) / len(vals)}


def ck(chunk):
    return (chunk.get("x"), chunk.get("z"))


def reconstruct(f: Path):
    snaps, perts, appls = [], [], []
    with open(f, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except Exception:
                continue
            ev = e.get("event")
            if ev == "substrate_snapshot":
                snaps.append(e)
            elif ev == "perturbation":
                perts.append(e)
            elif ev == "perturbation_applied":
                appls.append(e)

    res = {"run": f.stem, "n_snapshots": len(snaps),
           "n_perturbations": len(perts), "n_perturbation_applied": len(appls)}
    if not snaps:
        return res

    res["field_stats"] = {k: stats([s.get(k) for s in snaps]) for k in FIELDS}

    def cond(s, key):
        A = s.get(key)
        return (isinstance(A, (int, float)) and A_MIN <= A <= A_MAX
                and (s.get("memory") or 0) >= M_MIN
                and (s.get("field_depth") or 0) >= D_MIN
                and (s.get("burst_ewma") or 0) < BURST_THRESHOLD)

    for key in ("activation", "peak_activation"):
        m = [cond(s, key) for s in snaps]
        n = len(snaps)
        res["conj_" + key] = {
            "n_snapshots": n,
            "n_conjunction": sum(m),
            "frac_conjunction": sum(m) / n,
            "cond_A": sum(1 for s in snaps if isinstance(s.get(key), (int, float)) and A_MIN <= s.get(key) <= A_MAX) / n,
            "cond_M": sum(1 for s in snaps if (s.get("memory") or 0) >= M_MIN) / n,
            "cond_D": sum(1 for s in snaps if (s.get("field_depth") or 0) >= D_MIN) / n,
            "cond_burst": sum(1 for s in snaps if (s.get("burst_ewma") or 0) < BURST_THRESHOLD) / n,
        }

    by_type = defaultdict(lambda: {"count": 0, "sum": 0.0, "max": 0.0, "details": Counter()})
    for p in perts:
        t = p.get("perturbation_type")
        mg = p.get("magnitude") or 0.0
        d = by_type[t]
        d["count"] += 1
        d["sum"] += mg
        d["max"] = max(d["max"], mg)
        if p.get("detail"):
            d["details"][p["detail"]] += 1
    res["perturbations"] = {
        t: {"count": v["count"], "sum_magnitude": v["sum"],
            "mean_magnitude": v["sum"] / v["count"] if v["count"] else 0,
            "max_magnitude": v["max"], "details": dict(v["details"].most_common(8))}
        for t, v in sorted(by_type.items(), key=lambda kv: -kv[1]["count"])
    }
    if appls:
        eff = [a.get("effective_magnitude") or 0.0 for a in appls]
        res["perturbation_applied"] = {
            "count": len(appls), "effective_magnitude": stats(eff),
            "by_type": dict(Counter(a.get("perturbation_type") for a in appls)),
            "by_block": dict(Counter(a.get("detail") for a in appls).most_common(12)),
        }

    per_chunk = defaultdict(list)
    for s in snaps:
        per_chunk[ck(s["chunk"])].append(s)
    rows = []
    for c, ss in per_chunk.items():
        ss.sort(key=lambda s: s.get("tick", 0))
        best = 0
        run_start = None
        for s in ss:
            if cond(s, "activation"):
                t = s.get("tick", 0)
                if run_start is None:
                    run_start = t
                best = max(best, t - run_start + SNAP_PERIOD)
            else:
                run_start = None
        rows.append({
            "chunk": c, "n_snapshots": len(ss),
            "max_A": max((s.get("activation") or 0) for s in ss),
            "max_peakA": max((s.get("peak_activation") or 0) for s in ss),
            "max_M": max((s.get("memory") or 0) for s in ss),
            "max_D": max((s.get("field_depth") or 0) for s in ss),
            "max_burst": max((s.get("burst_ewma") or 0) for s in ss),
            "max_stab_timer": max((s.get("stability_timer_seconds") or 0) for s in ss),
            "max_mem_timer": max((s.get("memory_timer_seconds") or 0) for s in ss),
            "max_S": max((s.get("structural_resistance") or 0) for s in ss),
            "min_S": min((s.get("structural_resistance") or 0) for s in ss),
            "n_conjunction": sum(1 for s in ss if cond(s, "activation")),
            "longest_qualifying_ticks": best,
        })
    rows.sort(key=lambda r: (-r["max_stab_timer"], -r["n_conjunction"], -r["max_A"]))
    res["chunks"] = rows[:25]
    res["n_chunks"] = len(rows)

    step_imp = defaultdict(float)
    for p in perts:
        if p.get("chunk") is None:
            continue
        step_imp[(ck(p["chunk"]), p.get("tick", 0) // CADENCE)] += (p.get("magnitude") or 0.0)
    if step_imp:
        vals = list(step_imp.values())
        res["impulse_per_step_all_chunks"] = {
            "n_nonzero_steps": len(vals), "max": max(vals), "mean": sum(vals) / len(vals),
            "frac_ge_0.04": sum(1 for v in vals if v >= BURST_THRESHOLD) / len(vals),
            "frac_ge_0.042": sum(1 for v in vals if v >= 0.042) / len(vals),
        }
    diag = max(rows, key=lambda r: r["n_snapshots"])["chunk"]
    res["diagnostic_chunk"] = diag
    dvals = [v for (c, _), v in step_imp.items() if c == tuple(diag)]
    if dvals:
        res["impulse_per_step_diag_chunk"] = {
            "chunk": diag, "n_nonzero_steps": len(dvals), "max": max(dvals), "mean": sum(dvals) / len(dvals),
            "frac_ge_0.04": sum(1 for v in dvals if v >= BURST_THRESHOLD) / len(dvals),
        }
        buckets = sorted({b for (c, b) in step_imp if c == tuple(diag)})
        b, bmax, trace = 0.0, 0.0, []
        for st in range(min(buckets), max(buckets) + 1):
            imp = step_imp.get((tuple(diag), st), 0.0)
            b = b + (imp - b) * ALPHA
            bmax = max(bmax, b)
            trace.append((st * CADENCE, round(b, 6)))
        res["burst_ewma_replay_diag"] = {"chunk": diag, "final": b, "max": bmax,
                                         "note": "RECONSTRUCTED; tick alignment approximate"}
        # compare replay to recorded burst at snapshot ticks (bounded)
        rec = {s.get("tick"): (s.get("burst_ewma") or 0.0) for s in snaps if ck(s["chunk"]) == tuple(diag)}
        rep = dict(trace)
        common = [(t, rec[t], rep[t]) for t in rec if t in rep]
        if common:
            diffs = [abs(a - b_) for _, a, b_ in common]
            res["burst_ewma_replay_vs_recorded"] = {
                "n": len(common), "max_abs_diff": max(diffs),
                "mean_abs_diff": sum(diffs) / len(diffs)}
    return res


def main():
    all_res = []
    if not FILT.is_dir():
        print("No filtered dir:", FILT)
        return
    for f in sorted(FILT.glob("*.jsonl")):
        try:
            all_res.append(reconstruct(f))
        except Exception as e:
            all_res.append({"run": f.stem, "error": repr(e)})
    all_res.sort(key=lambda r: -int(r.get("n_snapshots") or 0))
    (OUT / "campaign_reconstruction.json").write_text(json.dumps(all_res, indent=2, default=str))

    lines = []
    for r in all_res:
        lines.append("=" * 78)
        lines.append(f"RUN {r['run']}  snapshots={r.get('n_snapshots')} perturbations={r.get('n_perturbations')} applied={r.get('n_perturbation_applied')} chunks={r.get('n_chunks')}")
        if r.get("error"):
            lines.append("  ERROR " + r["error"]); continue
        if not r.get("n_snapshots"):
            lines.append("  (no substrate snapshots)"); continue
        fs = r["field_stats"]
        lines.append("  A  max={:.4f} mean={:.4f} | peakA max={:.4f} | M max={:.4f} | D max={:.4f} | burst max={:.4f}".format(
            fs['activation']['max'], fs['activation']['mean'], fs['peak_activation']['max'],
            fs['memory']['max'], fs['field_depth']['max'], fs['burst_ewma']['max']))
        lines.append("  S  min={:.4f} max={:.4f} | stab_tmr max={:.3f} | mem_tmr max={:.3f}".format(
            fs['structural_resistance']['min'], fs['structural_resistance']['max'],
            fs['stability_timer_seconds']['max'], fs['memory_timer_seconds']['max']))
        cj = r["conj_activation"]
        lines.append("  COND(A) A={:.3f} M={:.3f} D={:.3f} burst={:.3f} -> CONJ={:.5f} ({}/{})".format(
            cj["cond_A"], cj["cond_M"], cj["cond_D"], cj["cond_burst"], cj["frac_conjunction"],
            cj["n_conjunction"], cj["n_snapshots"]))
        for t, v in r["perturbations"].items():
            lines.append("    PERT {:<13} n={:<6} mean={:.4f} max={:.4f}".format(t, v["count"], v["mean_magnitude"], v["max_magnitude"]))
        if "impulse_per_step_all_chunks" in r:
            ip = r["impulse_per_step_all_chunks"]
            lines.append("  IMP/STEP all-chunks: max={:.4f} mean={:.4f} frac>=0.04={:.3f} frac>=0.042={:.3f}".format(
                ip["max"], ip["mean"], ip["frac_ge_0.04"], ip["frac_ge_0.042"]))
        if "burst_ewma_replay_vs_recorded" in r:
            vr = r["burst_ewma_replay_vs_recorded"]
            lines.append("  BURST-REPLAY vs RECORDED: n={} max_abs_diff={:.4f} mean_abs_diff={:.4f}".format(
                vr["n"], vr["max_abs_diff"], vr["mean_abs_diff"]))
        lines.append("  TOP CHUNKS (max_stab_timer, conj, maxA):")
        for c in r["chunks"][:5]:
            lines.append("    chunk={} n={} maxA={:.3f} maxD={:.3f} maxM={:.3f} burst={:.3f} stab={:.3f} conjRunTicks={}".format(
                c["chunk"], c["n_snapshots"], c["max_A"], c["max_D"], c["max_M"], c["max_burst"], c["max_stab_timer"], c["longest_qualifying_ticks"]))
    txt = "\n".join(lines)
    (OUT / "campaign_reconstruction_summary.txt").write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()

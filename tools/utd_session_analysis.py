#!/usr/bin/env python3
"""
UTD controlled-session analysis.

Joins three evidence sources into per-trial reports and calibration targets:
  1. Ground truth   : the operator's manifest (what/when/where/how many blocks)
  2. Semantic telemetry : run/utd_logs/semantic_telemetry/<session>/semantic.jsonl
  3. Experiment telemetry: run/logs/utd_experiments/<run>/experiment.jsonl
  (optional) persisted NBT: run/saves/<world>/data/chunk_tension_data.dat

This tool ONLY READS gameplay artifacts and writes plots/reports under --out.
It NEVER reads or writes field coefficients or config. Coefficient comparison
values below are code defaults quoted for reference only; they are not enforced.

Usage
-----
  # 1) create a manifest template to fill in while playing
  python3 tools/utd_session_analysis.py --emit-template run/utd_sessions/utdnov01.csv

  # 2) after the session
  python3 tools/utd_session_analysis.py \
      --manifest run/utd_sessions/utdnov01.csv \
      --semantic  run/utd_logs/semantic_telemetry/2026-10-31T10-00-00/semantic.jsonl \
      --experiment run/logs/utd_experiments/2026-10-31T10-00-00/experiment.jsonl \
      --nbt run/saves/utdnov01/data/chunk_tension_data.dat \
      --out analysis_out/utdnov01

If --semantic / --experiment are omitted, the newest matching file is auto-selected.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import os
import sys
from collections import Counter, defaultdict

# ----------------------------------------------------------------------------
# constants / reference values
# ----------------------------------------------------------------------------
TICKS_PER_SECOND = 20.0
INTEGRATION_TICKS = 5          # one field integration every 5 server ticks
MEMORY_EPS = 1e-9

# Quoted from src/main/java/com/utdmod/tension/ParameterSet.java and the live
# run_start config. REFERENCE ONLY - this tool does not change them.
CODE_DEFAULTS = {
    "memoryQualificationSeconds": 10.0,
    "memoryFormationRampSeconds": 5.0,
    "substrate_activation_decay": 0.45,
    "substrate_memory_decay": 0.0002,
    "substrate_memory_gain": 0.02,
    "substrate_transport_gain": 0.08,
    "substrate_field_depth_gain": 0.005,
    "depth_growth_gain": 0.04,
    "clamp_max": 4.0,
}

MANIFEST_COLUMNS = [
    "trial_id", "condition", "start_tick", "end_tick", "chunk_x", "chunk_z",
    "block_type", "blocks_broken", "recovery_start_tick", "activity_notes",
]

SERIES_FIELDS = [
    "activation", "memory", "field_depth", "structural_resistance",
    "memory_timer_seconds", "stability_timer_seconds",
    "activation_exposure", "flow_exposure", "baseline",
]

# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def sec(tick) -> float:
    return tick / TICKS_PER_SECOND


def discover_latest(pattern: str):
    hits = sorted(glob.glob(pattern))
    return hits[-1] if hits else None


def fnum(x, default=0.0):
    try:
        if x is None or x == "":
            return default
        return float(x)
    except (TypeError, ValueError):
        return default


def inum(x, default=None):
    try:
        if x is None or x == "":
            return default
        return int(float(x))
    except (TypeError, ValueError):
        return default


def neighbors_of(cx, cz):
    return [(cx + 1, cz), (cx - 1, cz), (cx, cz + 1), (cx, cz - 1)]


def halflife_seconds(ticks, values):
    """Least-squares fit of log(value) vs tick; return (halflife_s, decay_per_s)."""
    pts = [(t, v) for t, v in zip(ticks, values) if v > MEMORY_EPS]
    if len(pts) < 4:
        return None, None
    n = len(pts)
    xs = [p[0] for p in pts]
    ys = [math.log(p[1]) for p in pts]
    mx = sum(xs) / n
    my = sum(ys) / n
    denom = sum((x - mx) ** 2 for x in xs)
    if denom <= 0:
        return None, None
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom  # per tick
    if slope >= 0:
        return None, None  # not decaying in this window
    hl_ticks = math.log(2.0) / (-slope)
    decay_per_s = math.exp(slope * TICKS_PER_SECOND)
    return hl_ticks / TICKS_PER_SECOND, decay_per_s


# ----------------------------------------------------------------------------
# loading
# ----------------------------------------------------------------------------
def load_manifest(path):
    if not os.path.exists(path):
        raise SystemExit(f"manifest not found: {path}\n"
                         f"Generate a template with --emit-template")
    trials = []
    if path.endswith(".jsonl"):
        rows = [json.loads(l) for l in open(path) if l.strip()]
    else:
        with open(path, newline="") as f:
            rows = list(csv.DictReader(f))
    for r in rows:
        if not r.get("trial_id"):
            continue
        trials.append({
            "trial_id": r["trial_id"].strip(),
            "condition": (r.get("condition") or "").strip(),
            "start_tick": inum(r.get("start_tick")),
            "end_tick": inum(r.get("end_tick")),
            "recovery_start_tick": inum(r.get("recovery_start_tick")),
            "chunk_x": inum(r.get("chunk_x")),
            "chunk_z": inum(r.get("chunk_z")),
            "block_type": (r.get("block_type") or "").strip(),
            "blocks_broken": inum(r.get("blocks_broken"), 0),
            "activity_notes": (r.get("activity_notes") or "").strip(),
        })
    if not trials:
        raise SystemExit("manifest contained no usable rows")
    return trials


def load_semantic(path, want_chunks):
    """Return (snapshots, perturbations, meta, stats)."""
    snaps = defaultdict(list)          # (cx,cz) -> [(tick, record)]
    per_frame = defaultdict(dict)      # tick -> {(cx,cz): record}  (for charting)
    perts = []
    meta = None
    stats = Counter()
    with open(path) as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except json.JSONDecodeError:
                stats["malformed_json"] += 1
                continue
            ev = o.get("event")
            stats[f"event:{ev}"] += 1
            if ev == "semantic_run_meta":
                meta = o
            elif ev == "semantic_field_snapshot":
                key = (o.get("chunk_x"), o.get("chunk_z"))
                if key in want_chunks:
                    snaps[key].append((o.get("tick"), o))
                    per_frame[o.get("tick")][key] = o
            elif ev == "semantic_perturbation":
                perts.append(o)
    # integrity
    ids = [p.get("event_id") for p in perts if p.get("event_id")]
    stats["perturbations"] = len(perts)
    stats["events_with_id"] = len(ids)
    stats["unique_event_ids"] = len(set(ids))
    for k in snaps:
        snaps[k].sort(key=lambda t: t[0])
    return dict(snaps), perts, meta, stats


def load_experiment(path, want_chunks, tick_lo, tick_hi):
    """Return (perturbations, substrate_snapshots, run_start, run_end, stats)."""
    perts = []
    sub = defaultdict(list)
    run_start = run_end = None
    stats = Counter()
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except json.JSONDecodeError:
                stats["malformed_json"] += 1
                continue
            ev = o.get("event")
            stats[f"event:{ev}"] += 1
            if ev == "run_start":
                run_start = o
            elif ev == "run_end":
                run_end = o
            elif ev == "perturbation":
                tick = o.get("tick")
                ch = o.get("chunk") or {}
                key = (ch.get("x"), ch.get("z"))
                if tick is not None and (tick_lo is None or tick >= tick_lo) \
                        and (tick_hi is None or tick <= tick_hi) and key in want_chunks:
                    perts.append(o)
            elif ev == "substrate_snapshot":
                ch = o.get("chunk") or {}
                key = (ch.get("x"), ch.get("z"))
                if key in want_chunks:
                    sub[key].append((o.get("tick"), o))
    for k in sub:
        sub[k].sort(key=lambda t: t[0])
    return perts, dict(sub), run_start, run_end, stats


# ----------------------------------------------------------------------------
# per-trial analysis
# ----------------------------------------------------------------------------
def analysis_window(trial, all_ticks):
    """Mining window + recovery window."""
    start = trial["start_tick"]
    end = trial["end_tick"]
    rec = trial["recovery_start_tick"]
    if rec is None:
        rec = end
    hi = max(t for t in all_ticks) if all_ticks else (end or start)
    rec_end = rec + 60 * int(TICKS_PER_SECOND) if rec is not None else hi  # 60 s default
    return start, end, rec, min(rec_end, hi)


def analyze_trial(trial, snaps_sem, snaps_exp, perts, run_id):
    cx, cz = trial["chunk_x"], trial["chunk_z"]
    tids = trial["trial_id"]
    all_ticks = [t for t, _ in snaps_sem.get((cx, cz), [])]
    start, end, rec, rec_end = analysis_window(trial, all_ticks)

    def series(key, t_lo, t_hi, field):
        return [(t, fnum(r.get(field))) for (t, r) in snaps_sem.get(key, [])
                if t_lo <= t <= t_hi]

    out = {"trial_id": tids, "condition": trial["condition"],
           "chunk": [cx, cz], "window": [start, end, rec, rec_end]}

    if start is None:
        out["error"] = "trial has no start_tick (fill from /utdexp anchor)"
        return out

    # --- memory onset --------------------------------------------------------
    onset_tick = None
    qual_tick = None
    for t, r in snaps_sem.get((cx, cz), []):
        if t < start:
            continue
        if onset_tick is None and fnum(r.get("memory")) > MEMORY_EPS:
            onset_tick = t
        if qual_tick is None and fnum(r.get("memory_timer_seconds")) >= CODE_DEFAULTS["memoryQualificationSeconds"]:
            qual_tick = t
        if onset_tick and qual_tick:
            break
    out["memory"] = {
        "onset_tick": onset_tick,
        "onset_latency_s": round(sec(onset_tick - start), 1) if onset_tick else None,
        "timer_threshold_tick": qual_tick,
        "timer_threshold_latency_s": round(sec(qual_tick - start), 1) if qual_tick else None,
        "qualified": onset_tick is not None,
        "peak_memory": max((fnum(r.get("memory")) for _, r in snaps_sem.get((cx, cz), []) if start <= _ <= end), default=0.0),
    }

    # --- activation / memory decay after stop --------------------------------
    dec_win_ticks, dec_win_vals = zip(*series((cx, cz), end, rec_end, "activation")) if series((cx, cz), end, rec_end, "activation") else ((), ())
    hl, dps = halflife_seconds(list(dec_win_ticks), list(dec_win_vals))
    out["activation_decay"] = {"halflife_s": round(hl, 1) if hl else None,
                               "fraction_remaining_per_s": round(dps, 3) if dps else None,
                               "reference_substrate_activation_decay": CODE_DEFAULTS["substrate_activation_decay"]}

    m_ticks, m_vals = zip(*series((cx, cz), rec, rec_end, "memory")) if series((cx, cz), rec, rec_end, "memory") else ((), ())
    mhl, mdps = halflife_seconds(list(m_ticks), list(m_vals))
    out["memory_decay"] = {"halflife_s": round(mhl, 1) if mhl else None,
                           "fraction_remaining_per_s": round(mdps, 4) if mdps else None,
                           "reference_substrate_memory_decay": CODE_DEFAULTS["substrate_memory_decay"]}

    # --- depth accrual -------------------------------------------------------
    d_start = max((fnum(r.get("field_depth")) for t, r in snaps_sem.get((cx, cz), []) if t <= start), default=0.0)
    d_end = max((fnum(r.get("field_depth")) for t, r in snaps_sem.get((cx, cz), []) if t <= end), default=0.0)
    mining = [p for p in perts if p.get("tick") is not None and start <= p["tick"] <= end
              and p.get("event_type") == "MINING"
              and (p.get("chunk_x"), p.get("chunk_z")) == (cx, cz)]
    nb = len(mining)
    out["depth"] = {
        "depth_start": round(d_start, 6), "depth_end": round(d_end, 6),
        "depth_gain": round(d_end - d_start, 6),
        "mining_events_in_window": nb,
        "manifest_blocks_broken": trial["blocks_broken"],
        "count_delta": (trial["blocks_broken"] - nb) if trial["blocks_broken"] else None,
        "depth_per_mining_event": round((d_end - d_start) / nb, 6) if nb else None,
        "reference_substrate_field_depth_gain": CODE_DEFAULTS["substrate_field_depth_gain"],
    }

    # --- neighbour transport -------------------------------------------------
    peak_test = max((fnum(r.get("activation")) for _, r in snaps_sem.get((cx, cz), []) if start <= _ <= end), default=0.0)
    neigh = {}
    for nk in neighbors_of(cx, cz):
        vals = [fnum(r.get("activation")) for t, r in snaps_sem.get(nk, []) if start <= t <= end]
        neigh[f"{nk[0]},{nk[1]}"] = {"peak_activation": round(max(vals), 6) if vals else None,
                                     "samples": len(vals)}
    out["neighbour_transport"] = {
        "test_peak_activation": round(peak_test, 6),
        "neighbours": neigh,
        "max_neighbour_peak": max((v["peak_activation"] or 0.0) for v in neigh.values()) if neigh else 0.0,
        "reference_substrate_transport_gain": CODE_DEFAULTS["substrate_transport_gain"],
    }

    # --- perturbations in window ----------------------------------------------
    wp = [p for p in perts if p.get("tick") is not None and start <= p["tick"] <= (end or start)]
    out["perturbations_in_window"] = dict(Counter(p.get("event_type") for p in wp))
    out["perturbation_magnitude_sum"] = round(sum(fnum(p.get("disturbance_magnitude")) for p in wp), 4)

    # --- integrity ------------------------------------------------------------
    ints = []
    test_snaps = [(t, r) for t, r in snaps_sem.get((cx, cz), []) if start <= t <= (rec_end or end)]
    for (t0, _), (t1, _) in zip(test_snaps, test_snaps[1:]):
        if t1 - t0 > 2 * INTEGRATION_TICKS:
            ints.append(f"snapshot gap {t0}->{t1} ({t1 - t0} ticks)")
    if not any(v["samples"] for v in neigh.values()):
        ints.append("NO neighbour snapshots in window - run /utdexp diag add in this area")
    out["integrity_issues"] = ints
    return out


# ----------------------------------------------------------------------------
# plotting
# ----------------------------------------------------------------------------
def plot_trial(trial, res, snaps_sem, snaps_exp, outdir):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as e:  # pragma: no cover
        return f"(no plot: {e})"

    cx, cz = trial["chunk_x"], trial["chunk_z"]
    start, end, rec, rec_end = res.get("window", (None, None, None, None))
    if start is None:
        return None
    panels = ["activation", "memory", "field_depth", "structural_resistance",
              "memory_timer_seconds", "stability_timer_seconds"]
    fig, axes = plt.subplots(len(panels), 1, figsize=(11, 2.0 * len(panels)), sharex=True)

    for ax, field in zip(axes, panels):
        # test chunk (solid, semantic)
        xs = [sec(t - start) for t, r in snaps_sem.get((cx, cz), [])
              if start <= t <= (rec_end or end)]
        ys = [fnum(r.get(field)) for t, r in snaps_sem.get((cx, cz), [])
              if start <= t <= (rec_end or end)]
        ax.plot(xs, ys, lw=1.8, label=f"chunk ({cx},{cz})")
        # neighbours (thin)
        for nk in neighbors_of(cx, cz):
            nx = [sec(t - start) for t, r in snaps_sem.get(nk, [])
                  if start <= t <= (rec_end or end)]
            ny = [fnum(r.get(field)) for t, r in snaps_sem.get(nk, [])
                  if start <= t <= (rec_end or end)]
            if nx:
                ax.plot(nx, ny, lw=0.7, alpha=0.5, label=f"n{nk[0]},{nk[1]}")
        if end is not None:
            ax.axvline(sec(end - start), color="k", ls="--", lw=0.8)
        if rec is not None and rec != end:
            ax.axvline(sec(rec - start), color="g", ls=":", lw=0.8)
        ax.set_ylabel(field, fontsize=8)
        ax.grid(alpha=0.25)
    axes[0].legend(fontsize=6, ncol=3)
    axes[-1].set_xlabel("seconds since trial start")
    fig.suptitle(f"{trial['trial_id']}  [{trial['condition']}]  chunk ({cx},{cz})", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    os.makedirs(outdir, exist_ok=True)
    p = os.path.join(outdir, f"{trial['trial_id']}.png")
    fig.savefig(p, dpi=120)
    plt.close(fig)
    return p


# ----------------------------------------------------------------------------
# NBT
# ----------------------------------------------------------------------------
def read_nbt_summary(path, trial_chunks):
    if not path or not os.path.exists(path):
        return None
    try:
        import nbtlib
    except Exception:
        return {"error": "nbtlib not available"}
    try:
        root = nbtlib.load(path)
    except Exception as e:
        return {"error": f"failed to read nbt: {e}"}
    found = {}

    def walk(tag):
        # NOTE: iterating an nbtlib.Compound yields its KEYS, so compounds and
        # lists must be handled distinctly or the tree is never descended.
        if isinstance(tag, nbtlib.Compound):
            if "sActivation" in tag:
                x = int(tag["x"]) if "x" in tag else None
                z = int(tag["z"]) if "z" in tag else None
                if x is not None and z is not None and (x, z) in trial_chunks:
                    found[(x, z)] = {k: (float(v) if hasattr(v, "real") else str(v))
                                     for k, v in tag.items()
                                     if (k.startswith("s") or k == "fieldContractVersion")
                                     and not isinstance(v, nbtlib.Compound)}
            for v in tag.values():
                walk(v)
        elif isinstance(tag, nbtlib.List):
            for v in tag:
                walk(v)

    walk(root)
    return {"path": path,
            "count": len(found),
            "trial_chunks_found": [f"{k[0]},{k[1]}" for k in found],
            "final_state": {f"{x},{z}": {
                "activation": v.get("sActivation"),
                "memory": v.get("sMemory"),
                "field_depth": v.get("sFieldDepth"),
                "fieldContractVersion": v.get("fieldContractVersion"),
            } for (x, z), v in found.items()}}


# ----------------------------------------------------------------------------
# report
# ----------------------------------------------------------------------------
def write_report(outdir, session_meta, results, semantic_stats, exp_stats, run_start, run_end, nbt):
    os.makedirs(outdir, exist_ok=True)
    lines = []
    lines.append("# UTD controlled-session analysis\n")
    lines.append("> Evidence only. No coefficients were read or written.\n")

    lines.append("## Session\n")
    if session_meta:
        lines.append(f"- session_id: `{session_meta.get('session_id')}`  scenario: `{session_meta.get('scenario_id')}`")
    if run_start:
        cfg = run_start.get("configuration", {})
        lines.append(f"- run_id: `{run_start.get('run_id')}`  seed: `{run_start.get('world_seed')}`")
        lines.append(f"- config: " + ", ".join(f"{k}={v}" for k, v in list(cfg.items())[:12]))
    if run_end:
        lines.append(f"- final_tick: `{run_end.get('final_tick')}`  perturbations: `{run_end.get('total_perturbations')}`  "
                     f"actuator_failures: `{run_end.get('total_actuator_failures')}`  status: `{run_end.get('status')}`")

    lines.append("\n## Stream integrity\n")
    lines.append(f"- semantic: {dict(semantic_stats)}")
    lines.append(f"- experiment: {dict(exp_stats)}")
    if semantic_stats.get("perturbations") and semantic_stats.get("unique_event_ids") != semantic_stats.get("events_with_id"):
        lines.append("- **WARNING**: duplicate or missing event_ids in semantic stream")
    if nbt:
        lines.append(f"- nbt: {nbt}")

    lines.append("\n## Calibration targets\n")
    lines.append("| trial | condition | mem onset (s) | A decay hl (s) | M decay hl (s) | D gain | mining evts | manifest blocks | neighbour peak |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for r in results:
        m = r.get("memory", {})
        ad = r.get("activation_decay", {})
        md = r.get("memory_decay", {})
        d = r.get("depth", {})
        nt = r.get("neighbour_transport", {})
        lines.append("| {t} | {c} | {mo} | {ah} | {mh} | {dg} | {me} | {mb} | {np} |".format(
            t=r.get("trial_id"), c=r.get("condition"),
            mo=m.get("onset_latency_s"), ah=ad.get("halflife_s"), mh=md.get("halflife_s"),
            dg=d.get("depth_gain"), me=d.get("mining_events_in_window"),
            mb=d.get("manifest_blocks_broken"), np=nt.get("max_neighbour_peak")))

    lines.append("\n## Per-trial detail\n")
    for r in results:
        lines.append(f"### {r.get('trial_id')} [{r.get('condition')}] chunk {r.get('chunk')}")
        if "error" in r:
            lines.append(f"- ERROR: {r['error']}")
            continue
        lines.append(f"- window start/end/recovery/rec_end = {r.get('window')}")
        lines.append(f"- Memory: {r.get('memory')}")
        lines.append(f"- Activation decay: {r.get('activation_decay')}")
        lines.append(f"- Memory decay: {r.get('memory_decay')}")
        lines.append(f"- Depth: {r.get('depth')}")
        lines.append(f"- Neighbour transport: {r.get('neighbour_transport')}")
        lines.append(f"- Perturbations in window: {r.get('perturbations_in_window')}")
        if r.get("integrity_issues"):
            lines.append(f"- **Integrity**: " + "; ".join(r["integrity_issues"]))
        lines.append("")

    lines.append("## Reference (code defaults, NOT applied)\n")
    lines.append("```\n" + json.dumps(CODE_DEFAULTS, indent=1) + "\n```\n")
    lines.append("If a target above shows `null` (no onset / no decay), that parameter is "
                 "**not yet identifiable** from this trial - report it, do not force a value.\n")

    path = os.path.join(outdir, "report.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    return path


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def emit_template(path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    sample = [
        ["idle_01", "idle", "0", "", "", "", "", "", "", "stand still"],
        ["burst_short_01", "burst", "", "", "", "", "", "", "", "mine ~5s (<10s)"],
        ["burst_long_01", "burst", "", "", "", "", "", "", "", "mine ~15-20s"],
        ["mining_sustained_01", "sustained", "", "", "", "", "", "", "", "mine 3min contiguous"],
        ["recovery_01", "recovery", "", "", "", "", "", "", "", "stand still 3min"],
        ["sparse_01", "sparse", "", "", "", "", "", "", "", "3 blocks / 30s x4"],
        ["forestry_01", "forestry", "", "", "", "", "", "", "", "cut one tree"],
    ]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(MANIFEST_COLUMNS)
        w.writerows(sample)
    print(f"wrote manifest template: {path}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="UTD controlled-session analysis (read-only)")
    ap.add_argument("--manifest")
    ap.add_argument("--semantic")
    ap.add_argument("--experiment")
    ap.add_argument("--nbt")
    ap.add_argument("--out", default="analysis_out")
    ap.add_argument("--emit-template")
    args = ap.parse_args(argv)

    if args.emit_template:
        emit_template(args.emit_template)
        return 0

    if not args.manifest:
        raise SystemExit("--manifest is required (or use --emit-template)")

    trials = load_manifest(args.manifest)
    want = set()
    for t in trials:
        if t["chunk_x"] is not None and t["chunk_z"] is not None:
            want.add((t["chunk_x"], t["chunk_z"]))
            want.update(neighbors_of(t["chunk_x"], t["chunk_z"]))
    starts = [t["start_tick"] for t in trials if t["start_tick"] is not None]
    ends = [t["end_tick"] or t["recovery_start_tick"] for t in trials if (t["end_tick"] or t["recovery_start_tick"]) is not None]
    tick_lo, tick_hi = (min(starts) - 100 if starts else None), (max(ends) + 100 if ends else None)

    sem_path = args.semantic or discover_latest("run/utd_logs/semantic_telemetry/*/semantic.jsonl")
    exp_path = args.experiment or discover_latest("run/logs/utd_experiments/*/experiment.jsonl")
    if not sem_path or not os.path.exists(sem_path):
        raise SystemExit("semantic telemetry not found; pass --semantic")
    print(f"semantic   : {sem_path}")
    print(f"experiment : {exp_path or '(none)'}")

    snaps_sem, perts_sem, meta, sem_stats = load_semantic(sem_path, want)
    exp_perts, snaps_exp, run_start, run_end, exp_stats = ([], {}, None, None, Counter())
    if exp_path and os.path.exists(exp_path):
        exp_perts, snaps_exp, run_start, run_end, exp_stats = load_experiment(exp_path, want, tick_lo, tick_hi)

    results = []
    for t in trials:
        if t["chunk_x"] is None or t["chunk_z"] is None:
            results.append({"trial_id": t["trial_id"], "condition": t["condition"],
                            "error": "chunk_x/chunk_z missing in manifest"})
            continue
        r = analyze_trial(t, snaps_sem, snaps_exp, perts_sem, run_start.get("run_id") if run_start else None)
        results.append(r)
        p = plot_trial(t, r, snaps_sem, snaps_exp, os.path.join(args.out, "plots"))
        if p:
            print(f"  plot: {p}")

    nbt = read_nbt_summary(args.nbt, {(t["chunk_x"], t["chunk_z"]) for t in trials
                                     if t["chunk_x"] is not None and t["chunk_z"] is not None})
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "targets.json"), "w") as f:
        json.dump({"reference_code_defaults": CODE_DEFAULTS, "trials": results}, f, indent=1)
    rep = write_report(args.out, meta, results, sem_stats, exp_stats, run_start, run_end, nbt)
    print(f"\nwrote {rep}")
    print(f"wrote {os.path.join(args.out, 'targets.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

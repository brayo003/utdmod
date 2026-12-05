#!/usr/bin/env python3
"""S3-B temporal audit: scan semantic.jsonl (6.1 GB) in one streaming pass.

Collects: event-type counts, tick range, per-chunk substrate trajectory samples
(semantic_actuator_evaluation carries the full 5-variable substrate state),
and per-chunk perturbation magnitudes (semantic_perturbation).

Output: scan_semantic_summary.json + semantic_chunk_samples.csv (downsampled).
"""
import json, sys, os, csv, time

PATH = sys.argv[1] if len(sys.argv) > 1 else \
    "/home/lenovo/utd_forensic_evidence/server_utd_logs/semantic_telemetry/2026-11-27T11-57-02/semantic.jsonl"
OUT_DIR = os.path.dirname(os.path.abspath(__file__)) + "/.."

def main():
    types = {}
    tick_min, tick_max = None, None
    # chunk -> list of (tick, A, M, D, B, S, transport)
    # keep every sample where M>0.001 or D>0.001 or A>0.01 (interesting), else every 50th
    traj = {}
    perturb = []
    n_lines = 0
    t0 = time.time()
    with open(PATH, "rb") as f:
        for line in f:
            n_lines += 1
            if n_lines % 5_000_000 == 0:
                print(f"  {n_lines/1e6:.0f}M lines, {time.time()-t0:.0f}s", file=sys.stderr)
            try:
                j = json.loads(line)
            except Exception:
                types["_unparsable"] = types.get("_unparsable", 0) + 1
                continue
            ev = j.get("event", "?")
            types[ev] = types.get(ev, 0) + 1
            tick = j.get("tick")
            if tick is not None:
                if tick_min is None or tick < tick_min: tick_min = tick
                if tick_max is None or tick > tick_max: tick_max = tick
            if ev == "semantic_actuator_evaluation":
                sub = j.get("substrate")
                if not sub: continue
                key = (j.get("dimension"), j.get("chunk_x"), j.get("chunk_z"))
                A = sub.get("activation", 0.0); M = sub.get("memory", 0.0)
                D = sub.get("field_depth", 0.0); B = sub.get("baseline", 0.0)
                S = sub.get("structural_resistance", 0.5); T = sub.get("transport", 0.0)
                interesting = (M > 1e-3) or (D > 1e-3) or (A > 5e-3)
                lst = traj.setdefault(key, [])
                if interesting or (len(lst) % 1 == 0 and tick % 40 == 0) or not lst:
                    lst.append((tick, A, M, D, B, S, T))
            elif ev == "semantic_perturbation":
                perturb.append((tick, j.get("chunk_x"), j.get("chunk_z"),
                                j.get("event_type"), j.get("disturbance_magnitude")))
    with open(os.path.join(OUT_DIR, "scan_semantic_summary.json"), "w") as f:
        json.dump({"lines": n_lines, "types": types, "tick_min": tick_min,
                   "tick_max": tick_max, "chunks_with_trajectory": len(traj),
                   "perturbation_count": len(perturb)}, f, indent=1)
    with open(os.path.join(OUT_DIR, "semantic_chunk_samples.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dimension", "chunk_x", "chunk_z", "tick", "A", "M", "D", "B", "S", "transport"])
        for (dim, cx, cz), lst in sorted(traj.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
            for row in lst:
                w.writerow([dim, cx, cz] + list(row))
    with open(os.path.join(OUT_DIR, "semantic_perturbations.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tick", "chunk_x", "chunk_z", "type", "magnitude"])
        for row in perturb: w.writerow(row)
    print("done", n_lines, "lines,", len(traj), "chunks, ticks", tick_min, "-", tick_max)

if __name__ == "__main__":
    main()

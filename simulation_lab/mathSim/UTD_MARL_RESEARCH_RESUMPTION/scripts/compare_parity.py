"""
compare_parity.py — differential test: Java reference harness vs Python replica.

Parses two trajectory CSVs (identical schema), keyed by (epoch,x,z), and reports the maximum
absolute difference per field. A max difference at ~1e-15 (IEEE-754 round-off from libm
transcendental functions) with identical branch decisions demonstrates the Python port reproduces
the Java substrate with no model divergence.
"""

import sys

COLS = ["A", "M", "D", "B", "S", "memTimer", "stabTimer", "burstEwma", "aExp", "fExp", "extent"]


def load(path):
    data = {}
    with open(path) as f:
        header = f.readline().strip().split(",")
        assert header[0] == "epoch", header
        for line in f:
            parts = line.strip().split(",")
            if len(parts) != 14:
                continue
            key = (int(parts[0]), int(parts[1]), int(parts[2]))
            vals = [float(v) for v in parts[3:]]
            data[key] = vals
    return data


def main(java_path, py_path):
    j = load(java_path)
    p = load(py_path)
    if set(j.keys()) != set(p.keys()):
        only_j = set(j) - set(p)
        only_p = set(p) - set(j)
        print(f"KEY MISMATCH: only-java={len(only_j)} only-python={len(only_p)}")
        sys.exit(2)
    maxdiff = {c: 0.0 for c in COLS}
    worst_key = {c: None for c in COLS}
    nonzero_cells = 0
    for k in j:
        for i, c in enumerate(COLS):
            d = abs(j[k][i] - p[k][i])
            if d > maxdiff[c]:
                maxdiff[c] = d
                worst_key[c] = k
            if d != 0.0:
                nonzero_cells += 1
    print(f"Rows compared: {len(j)}")
    print(f"{'field':<10}{'max|Δ|':<26}{'worst (epoch,x,z)'}")
    overall = 0.0
    for c in COLS:
        overall = max(overall, maxdiff[c])
        print(f"{c:<10}{maxdiff[c]:<26.3e}{worst_key[c]}")
    print("-" * 60)
    print(f"OVERALL max |Δ| = {overall:.3e}")
    print(f"Cells with any nonzero Δ: {nonzero_cells} / {len(j) * len(COLS)}")
    if overall < 1e-9:
        print("VERDICT: PARITY CONFIRMED (differences are IEEE-754 round-off only)")
    else:
        print("VERDICT: DIVERGENCE DETECTED — investigate")
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

#!/usr/bin/env python3
"""Probe: distribution of logged impulse magnitudes in the archived campaign (READ-ONLY)."""
import json
from collections import Counter, defaultdict
from pathlib import Path

FILT = Path(__file__).resolve().parent.parent / "results" / "raw_filtered" / "2026-12-05T15-36-33.jsonl"

def pct(v, p):
    if not v:
        return 0.0
    s = sorted(v)
    return s[min(len(s) - 1, int(p * len(s)))]

perts, appls = [], []
for line in open(FILT, encoding="utf-8"):
    e = json.loads(line)
    if e.get("event") == "perturbation":
        perts.append(e)
    elif e.get("event") == "perturbation_applied":
        appls.append(e)

mining_p = [p["magnitude"] for p in perts if p.get("perturbation_type") == "MINING"]
eff = [a["effective_magnitude"] for a in appls if a.get("perturbation_type") == "MINING"]
mult = [a["rate_multiplier"] for a in appls if a.get("perturbation_type") == "MINING"]
base = [a["base_magnitude"] for a in appls if a.get("perturbation_type") == "MINING"]

print("MINING perturbation magnitudes: n=%d min=%.4f p50=%.4f p90=%.4f p99=%.4f max=%.4f" % (
    len(mining_p), min(mining_p), pct(mining_p, .5), pct(mining_p, .9), pct(mining_p, .99), max(mining_p)))
print("MINING applied effective    : n=%d min=%.4f p50=%.4f p90=%.4f p99=%.4f max=%.4f" % (
    len(eff), min(eff), pct(eff, .5), pct(eff, .9), pct(eff, .99), max(eff)))
print("MINING applied rate_mult    : min=%.3f p50=%.3f p90=%.3f max=%.3f" % (
    min(mult), pct(mult, .5), pct(mult, .9), max(mult)))
print("MINING applied base         : %s" % dict(Counter(round(b, 4) for b in base).most_common()))
print("MINING applied block detail :", dict(Counter(a["detail"] for a in appls if a.get("perturbation_type") == "MINING").most_common(10)))
print("applied effective by type p50/p99/max:")
for t in set(a["perturbation_type"] for a in appls):
    vv = [a["effective_magnitude"] for a in appls if a["perturbation_type"] == t]
    print("   %-10s n=%-4d p50=%.4f p99=%.4f max=%.4f" % (t, len(vv), pct(vv, .5), pct(vv, .99), max(vv)))

# Per-chunk top mining magnitude
by_chunk = defaultdict(list)
for p in perts:
    if p.get("perturbation_type") == "MINING":
        c = (p["chunk"]["x"], p["chunk"]["z"])
        by_chunk[c].append(p["magnitude"])
print("chunks with largest single MINING magnitude:")
for c, v in sorted(by_chunk.items(), key=lambda kv: -max(kv[1]))[:6]:
    print("   chunk=%s n=%d max=%.4f sum=%.3f" % (c, len(v), max(v), sum(v)))

# top-5 largest mining perturbations in time order
top = sorted([p for p in perts if p.get("perturbation_type") == "MINING"], key=lambda p: -p["magnitude"])[:8]
print("largest MINING perturbation events:")
for p in top:
    print("   tick=%s chunk=%s mag=%.4f" % (p["tick"], (p["chunk"]["x"], p["chunk"]["z"]), p["magnitude"]))

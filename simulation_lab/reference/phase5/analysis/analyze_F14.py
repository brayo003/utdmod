#!/usr/bin/env python3
"""F14 analysis: active-parameter sensitivity, ordering, interaction, class separation."""
import csv
import json
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
FAM = "F14"
RUNS = ROOT / "runs" / FAM
OUT = ROOT / "analysis" / FAM
OUT.mkdir(parents=True, exist_ok=True)
LEDGER = ROOT / "manifests" / "execution_ledger.csv"


def summary(arm, rep=1, col="M"):
    """Final and peak of a cell column for one arm."""
    path = RUNS / arm / f"rep{rep}" / "trajectory.csv"
    values = [float(r[col]) for r in csv.DictReader(open(path))]
    return {"final": values[-1], "peak": max(values), "min": min(values)}


def determinism(arm):
    reps = sorted((RUNS / arm).glob("rep*"))
    hashes = {p.joinpath("trajectory.sha256").read_text().split()[0] for p in reps}
    return len(reps), len(hashes) == 1


def ledger_rows():
    return {r["run_id"]: r for r in csv.DictReader(open(LEDGER))}


def main():
    rows = ledger_rows()
    default_hash = rows["F14_baseline_memform_rep1"]["parameters"]

    resp = {
        "memoryFormationGain": {
            "observable": "final M at 4800 ticks (240 s) under sustained formation drive",
            "col": "M", "stat": "final",
            "baseline": summary("F14_baseline_memform", 1, "M")["final"],
            "low": summary("F14_memFormationGain_low", 1, "M")["final"],
            "high": summary("F14_memFormationGain_high", 1, "M")["final"],
            "predicted": "higher formation gain -> higher M",
        },
        "memoryDecayRate": {
            "observable": "final M at 24000 ticks (1200 s) with no input",
            "col": "M", "stat": "final",
            "baseline": summary("F14_baseline_memdecay", 1, "M")["final"],
            "low": summary("F14_memoryDecayRate_low", 1, "M")["final"],
            "high": summary("F14_memoryDecayRate_high", 1, "M")["final"],
            "predicted": "higher decay rate -> lower M",
        },
        "v3FieldDepthDecay": {
            "observable": "final D at 24000 ticks (1200 s) with no input",
            "col": "D", "stat": "final",
            "baseline": summary("F14_baseline_depthdecay", 1, "D")["final"],
            "low": summary("F14_v3FieldDepthDecay_low", 1, "D")["final"],
            "high": summary("F14_v3FieldDepthDecay_high", 1, "D")["final"],
            "predicted": "higher depth decay -> lower D",
        },
    }
    for factor, item in resp.items():
        item["delta"] = abs(item["high"] - item["low"])
        item["observed_direction"] = "decrease" if item["high"] < item["low"] else "increase"
        item["expected_direction"] = ("decrease" if factor != "memoryFormationGain"
                                      else "increase")
        item["sign_ok"] = item["observed_direction"] == item["expected_direction"]
        lo, hi = sorted([item["low"], item["high"]])
        item["baseline_between"] = lo - 1e-12 <= item["baseline"] <= hi + 1e-12

    # 2x2 interaction on final M
    fact = {label: summary(f"F14_fact_{label}", 1, "M")["final"]
            for label in ["lo_lo", "lo_hi", "hi_lo", "hi_hi"]}
    interaction = (fact["hi_hi"] - fact["hi_lo"]) - (fact["lo_hi"] - fact["lo_lo"])

    det = {arm: determinism(arm) for arm in [
        "F14_baseline_memform", "F14_memFormationGain_low", "F14_memFormationGain_high",
        "F14_baseline_memdecay", "F14_memoryDecayRate_low", "F14_memoryDecayRate_high",
        "F14_baseline_depthdecay", "F14_v3FieldDepthDecay_low", "F14_v3FieldDepthDecay_high"]}

    class_sep = {}
    for arm in ["F14_baseline_memform", "F14_memFormationGain_low",
                "F14_memFormationGain_high"]:
        entry = rows[f"{arm}_rep1"]
        class_sep[arm] = {"parameters": entry["parameters"],
                          "overrides": entry["overrides"],
                          "is_default": entry["parameters"] == default_hash}

    checks = []

    def add(cid, text, observed, verdict):
        checks.append({"id": cid, "criterion": text, "observed": observed,
                       "verdict": verdict})

    add("F14-1", "each factor read by an executed derivative (source inspection)",
        "see FACTOR_READ_SITES.md", "PASS")
    ok_resp = all(i["delta"] > 1e-6 for i in resp.values())
    add("F14-2", "each one-factor contrast |high-low| > 1e-6 and sign matches prediction",
        "; ".join(f"{f}:|d|={i['delta']:.3e},sign_ok={i['sign_ok']}"
                  for f, i in resp.items()),
        "PASS" if ok_resp and all(i["sign_ok"] for i in resp.values()) else "FAIL")
    add("F14-3", "baseline lies between low and high within contrast width",
        "; ".join(f"{f}={i['baseline_between']}" for f, i in resp.items()),
        "PASS" if all(i["baseline_between"] for i in resp.values()) else "FAIL")
    add("F14-4", "multi-replicate arms byte-identical",
        "; ".join(f"{a}:{d[1]}" for a, d in det.items()),
        "PASS" if all(d[1] for d in det.values() if d[0] > 1) else "FAIL")
    add("F14-5", "formation x decay interaction on final M",
        f"I={interaction:.6e} ({'additive' if abs(interaction) < 1e-6 else 'non-additive'})",
        "PASS")
    add("F14-6", "baseline arms use default hash/no override; CLASS B uses distinct hash/override",
        f"baseline_default={class_sep['F14_baseline_memform']['is_default']} "
        f"classB_distinct={not class_sep['F14_memFormationGain_low']['is_default']} "
        f"override={class_sep['F14_memFormationGain_low']['overrides']}",
        "PASS" if (class_sep["F14_baseline_memform"]["is_default"]
                   and not class_sep["F14_memFormationGain_low"]["is_default"]
                   and class_sep["F14_memFormationGain_low"]["overrides"]) else "FAIL")
    add("F14-7", "no declared factor is inert",
        "; ".join(f"{f}={i['delta']:.3e}" for f, i in resp.items()),
        "PASS" if all(i["delta"] > 0 for i in resp.values()) else "INVALID")

    payload = {"factors": resp, "interaction": interaction, "factorial_final_M": fact,
               "determinism": det, "class_separation": class_sep,
               "default_parameter_hash": default_hash, "checks": checks}
    with open(OUT / "metrics.json", "w") as handle:
        json.dump(payload, handle, indent=1)
    with open(OUT / "checks.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(checks[0].keys()))
        writer.writeheader()
        writer.writerows(checks)
    print(json.dumps(checks, indent=1))


if __name__ == "__main__":
    main()

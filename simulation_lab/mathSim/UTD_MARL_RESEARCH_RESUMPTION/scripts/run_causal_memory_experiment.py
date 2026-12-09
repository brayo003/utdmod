"""
run_causal_memory_experiment.py
===============================

LITERAL EXPERIMENT — Causal Environmental Memory (check.txt Phase 3), run on the
zero-divergence substrate (`java_faithful_substrate.py`, proven bit-identical to the
Java production core; see parity_report*.txt / cmp_stable.txt).

Central question (check.txt):
    Does historical substrate state left by Agent A explain a measurable difference in
    Agent B's subsequent *environmental interaction* after ordinary resource depletion and
    transient effects have been controlled?

Design (matched conditions, all deterministic — the substrate is fully deterministic, so a
single run per condition is exact, NOT a statistical sample):

  Phase 1  CONDITIONING : Agent A applies a sustained harvest impulse to the target chunk.
  Phase 2  REST         : the target is left untouched for `gap` epochs (recovery-gap series).
  Phase 3  PROBE        : Agent B applies an identical impulse to the target; we measure the
                          substrate response (delta-A over the probe) and compare.

Conditions:
  A  FRESH control                 — no prior conditioning.
  B  CONDITIONED treatment         — conditioned by Agent A.
  C  RESOURCE-MATCHED control      — identical resource availability, no substrate history.
                                     (Note: in this codebase resource is a chunk scalar that is
                                      fully decoupled from the substrate fields; the substrate has
                                      no resource dimension, so resource is matched by construction.)
  D  SUBSTRATE-STATE ablation      — substrate fields neutralised (all state removed).
  E  MEMORY-FIELD (M) ablation     — only M removed, everything else preserved.
  F  ALTERNATIVE-FIELD ablations   — only A, only D, or only B removed.
  G  RECOVERY-GAP series           — gaps of {0,40,200,800,1600} epochs.

Determinism note: the substrate update is a deterministic function of state; therefore the
"multiple seeds" requirement is met by the recovery-gap series and the ablation series, which
are independent control/treatment pairs rather than stochastic replicates.
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from java_faithful_substrate import Grid, JParams, _hash_frac  # noqa: E402

# ------------------------------------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------------------------------------
N = 5
TARGET = (2, 2)
COND_MAG = 0.037          # maximum sustained impulse under the 0.04 burst ceiling
COND_EPOCHS = 800         # 200 s of conditioning (>> 10 s memory qualification)
PROBE_MAG = 0.037         # Agent B's probe impulse (identical across conditions)
PROBE_EPOCHS = 4          # 1.0 s probe
GAPS = [0, 40, 200, 800, 1600]   # recovery-gap series (epochs of rest), 0..400 s

# Ablation field sets (fields zeroed on the target just before the probe)
ABLATIONS = {
    "none": [],                       # treatment as-is
    "M": ["memory"],                  # memory-field ablation  (Condition E)
    "A": ["activation"],              # alternative-field ablation
    "D": ["fieldDepth"],              # alternative-field ablation
    "B": ["baseline"],                # alternative-field ablation
    "SUBSTRATE": ["activation", "memory", "fieldDepth",
                  "baseline", "structuralResistance",
                  "memoryTimerSeconds", "stabilityTimerSeconds",
                  "burstEwma", "activationExposure", "flowExposure", "extentE"],  # Condition D
}

FIELDS = ["activation", "memory", "fieldDepth", "baseline", "structuralResistance",
          "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
          "activationExposure", "flowExposure", "extentE"]


def _coords():
    return [(x, z) for x in range(N) for z in range(N)]


def _state_dict(st):
    return {
        "A": st.activation, "M": st.memory, "D": st.fieldDepth, "B": st.baseline,
        "S": st.structuralResistance, "memTimer": st.memoryTimerSeconds,
        "stabTimer": st.stabilityTimerSeconds, "burst": st.burstEwma,
        "aExp": st.activationExposure, "fExp": st.flowExposure, "extent": st.extentE,
    }


def run_condition(cond_epochs: int, gap: int, ablate: str, p: JParams):
    """Condition -> rest -> (optional ablation) -> probe. Returns pre/post states + deltas."""
    grid = Grid(_coords(), p)

    # Phase 1 — conditioning (Agent A)
    for _ in range(cond_epochs):
        grid.integrate(lambda pos: COND_MAG if pos == TARGET else 0.0,
                       lambda pos: 1.0 if pos == TARGET else 0.0)
    post_cond = _state_dict(grid.states[TARGET])

    # Phase 2 — rest (recovery gap)
    for _ in range(gap):
        grid.integrate(lambda pos: 0.0, lambda pos: 0.0)
    pre_probe = _state_dict(grid.states[TARGET])

    # Ablation just before the probe
    if ABLATIONS[ablate]:
        st = grid.states[TARGET]
        for f in ABLATIONS[ablate]:
            setattr(st, f, 0.0)

    # Phase 3 — probe (Agent B)
    grid.integrate(lambda pos: PROBE_MAG if pos == TARGET else 0.0,
                   lambda pos: 1.0 if pos == TARGET else 0.0)
    post_probe = _state_dict(grid.states[TARGET])

    dA = post_probe["A"] - pre_probe["A"]
    dM = post_probe["M"] - pre_probe["M"]
    dD = post_probe["D"] - pre_probe["D"]
    return {
        "cond_epochs": cond_epochs, "gap": gap, "ablation": ablate,
        "post_conditioning": post_cond,
        "pre_probe": pre_probe,
        "post_probe": post_probe,
        "response_dA": dA, "response_dM": dM, "response_dD": dD,
    }


def main():
    p = JParams()
    results = {"config": {
        "N": N, "target": list(TARGET), "cond_mag": COND_MAG, "cond_epochs": COND_EPOCHS,
        "probe_mag": PROBE_MAG, "probe_epochs": PROBE_EPOCHS, "gaps": GAPS,
        "note": "deterministic substrate; single exact run per condition",
    }, "conditions": []}

    # ---- Condition A: FRESH control (no conditioning), for each gap -------------------------
    fresh = {}
    for gap in GAPS:
        r = run_condition(0, gap, "none", p)
        fresh[gap] = r
        results["conditions"].append(r)

    # ---- Conditions B/D/E/F + G: conditioned treatment & ablations, per gap -----------------
    for gap in GAPS:
        for ablate in ["none", "M", "A", "D", "B", "SUBSTRATE"]:
            r = run_condition(COND_EPOCHS, gap, ablate, p)
            # attach the matched fresh control response for this gap
            r["fresh_control_dA"] = fresh[gap]["response_dA"]
            r["causal_effect_dA_vs_fresh"] = r["response_dA"] - fresh[gap]["response_dA"]
            results["conditions"].append(r)

    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "causal_memory_results.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)

    _print_summary(fresh, results)
    print(f"\nWrote {out_path}")


def _print_summary(fresh, results):
    print("=" * 100)
    print("CAUSAL ENVIRONMENTAL MEMORY EXPERIMENT — zero-divergence substrate")
    print("=" * 100)
    print(f"grid {N}x{N}, target {TARGET}, cond {COND_EPOCHS}x{COND_MAG}, probe {PROBE_MAG}\n")

    print("FRESH control (no conditioning): pre-probe state ~neutral, probe response dA:")
    for gap in GAPS:
        pp = fresh[gap]["pre_probe"]
        print(f"  gap={gap:>5}  pre(A={pp['A']:.6f} M={pp['M']:.6f} D={pp['D']:.6f}) "
              f" response_dA={fresh[gap]['response_dA']:.6f}")

    print("\nCONDITIONED treatment (Agent A) — persistence of M and causal effect on B's response:")
    print(f"  {'gap':>5} {'preM':>10} {'preA':>10} {'preD':>10} {'dA_cond':>10} "
          f"{'dA_fresh':>10} {'effect':>10} {'ratio':>7}")
    for gap in GAPS:
        r = next(x for x in results["conditions"]
                 if x["cond_epochs"] == COND_EPOCHS and x["gap"] == gap and x["ablation"] == "none")
        pp = r["pre_probe"]
        fr = r["fresh_control_dA"]
        ratio = (r["response_dA"] / fr) if fr else float("nan")
        print(f"  {gap:>5} {pp['M']:>10.6f} {pp['A']:>10.6f} {pp['D']:>10.6f} "
              f"{r['response_dA']:>10.6f} {fr:>10.6f} {r['causal_effect_dA_vs_fresh']:>10.6f} "
              f"{ratio:>7.3f}")

    print("\nABLATION series (gap=200) — which field carries the causal effect?")
    print(f"  {'ablation':>10} {'preM':>10} {'preA':>10} {'preD':>10} {'preB':>10} "
          f"{'dA':>10} {'effect_vs_fresh':>16}")
    gap = 200
    for ablate in ["none", "M", "A", "D", "B", "SUBSTRATE"]:
        r = next(x for x in results["conditions"]
                 if x["cond_epochs"] == COND_EPOCHS and x["gap"] == gap and x["ablation"] == ablate)
        pp = r["pre_probe"]
        print(f"  {ablate:>10} {pp['M']:>10.6f} {pp['A']:>10.6f} {pp['D']:>10.6f} "
              f"{pp['B']:>10.6f} {r['response_dA']:>10.6f} "
              f"{r['causal_effect_dA_vs_fresh']:>16.6f}")

    # S status
    r0 = next(x for x in results["conditions"]
              if x["cond_epochs"] == COND_EPOCHS and x["gap"] == 0 and x["ablation"] == "none")
    print(f"\nS (structural resistance): post-conditioning S={r0['post_conditioning']['S']:.6f} "
          f"(neutral=0.5), stabTimer={r0['post_conditioning']['stabTimer']:.3f}s "
          f"(needs {JParams().sStabilityQualificationSeconds}s)")


if __name__ == "__main__":
    main()

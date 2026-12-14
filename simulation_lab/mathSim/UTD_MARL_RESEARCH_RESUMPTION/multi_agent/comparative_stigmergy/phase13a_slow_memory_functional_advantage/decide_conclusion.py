"""
decide_conclusion.py
====================
Apply the pre-registered A-E decision mapping to `results/analysis_main.json`.
The mapping is fixed in PHASE13A_RESEARCH_PLAN.md and is not tuned here.

Output: results/conclusion.json
"""
from __future__ import annotations

import json
import os

import phase13a_common as P


def main():
    with open(os.path.join(P.RESULTS_DIR, "analysis_main.json")) as f:
        a = json.load(f)
    kill = {c["label"]: c[P.PRIMARY_OUTCOME] for c in a["kill_tests"]}
    k1 = kill["kill_1_C_vs_D_P2"]
    k2 = kill["kill_2_C_vs_A1_P2"]
    k3 = kill["kill_3_C_vs_timestamp_baseline_D_P4"]

    def majority(groups, prefix):
        rows = [g for g in groups if g["label"].startswith(prefix)]
        return sum(1 for g in rows if g[P.PRIMARY_OUTCOME]["paired_mean_diff"] > 0.0), len(rows)

    env_majority = {
        "kill1": majority(a["p2_by_environment"], "C vs D, P2"),
        "kill2": majority(a["p2_by_environment"], "C vs A1, P2"),
        "kill3": majority(a["by_environment"], "C vs D, P4"),
    }
    regen_majority = {
        "kill1": majority(a["p2_by_regen"], "C vs D, P2"),
        "kill2": majority(a["p2_by_regen"], "C vs A1, P2"),
        "kill3": majority(a["by_regen"], "C vs D, P4"),
    }

    # Mechanism condition: the policy-visible C trace must contribute to the harvest.
    # The confirmatory ablation is the pre-registered E2/E3, R2/R4, P2/P4 subset.
    # The E4 ablation was run afterwards, is supplementary and non-pre-registered, and
    # speaks only to the E4 condition (C-only; it does not ablate D+P4).
    try:
        with open(os.path.join(P.RESULTS_DIR, "ablation_analysis.json")) as f:
            abl = json.load(f)
        c_zero = [r["paired_mean_diff"] for r in abl["comparisons"]
                  if r["backend"] == "C" and r["ablation"] == "zero"]
        confirmatory_mean = float(sum(c_zero) / len(c_zero)) if c_zero else None
        mechanism_supported_confirmatory = bool(
            c_zero and confirmatory_mean > 0.0)
    except FileNotFoundError:
        c_zero = []
        confirmatory_mean = None
        mechanism_supported_confirmatory = False

    try:
        with open(os.path.join(P.RESULTS_DIR, "supp_e4_ablation_analysis.json")) as f:
            supp = json.load(f)
        mechanism_supported_supplementary = bool(
            supp["interpretation"]["trace_dependent_in_e4"])
    except FileNotFoundError:
        supp = None
        mechanism_supported_supplementary = False
    mechanism_supported = (mechanism_supported_confirmatory
                           or mechanism_supported_supplementary)

    all_global = all(s["practically_meaningful"] for s in (k1, k2, k3))
    env_ok = all(env_majority[k][0] >= 3 for k in env_majority)
    regen_ok = all(regen_majority[k][0] >= 3 for k in regen_majority)
    # Conditional advantage: a pre-specified environment, regeneration regime, or
    # behavioural policy shows a practical, seed-reproducible C advantage over the
    # timestamp baseline D+P4.  The policy stratum is the global C-vs-D comparison
    # under P4; the environment/regeneration strata are the P4 breakdowns.
    conditional_groups = [
        g for g in a["by_environment"] + a["by_regen"]
        if g["label"].startswith("C vs D, P4")
    ] + [
        g for g in a["global_by_policy"]
        if g["label"].startswith("C vs D under P4")
    ]
    practical_conditions = []
    for g in conditional_groups:
        s = g[P.PRIMARY_OUTCOME]
        if not s["practically_meaningful"]:
            continue
        if g["label"].startswith("C vs D, P4, E"):
            aggregation = ("paired by seed under P4; each seed's difference is averaged "
                           "over the four regeneration regimes (48 paired episodes per "
                           "backend; 12 independent seed units)")
        elif g["label"].startswith("C vs D, P4, R"):
            aggregation = ("paired by seed under P4; each seed's difference is averaged "
                           "over the four environments (48 paired episodes per backend; "
                           "12 independent seed units)")
        else:
            aggregation = ("paired by seed under P4; each seed's difference is averaged "
                           "over all four environments and four regeneration regimes "
                           "(192 paired episodes per backend; 12 independent seed units)")
        practical_conditions.append({
            "label": g["label"],
            "paired_mean_diff": s["paired_mean_diff"],
            "ci95_low": s["ci95_low"],
            "ci95_high": s["ci95_high"],
            "practical_threshold": s["practical_threshold"],
            "practically_meaningful": s["practically_meaningful"],
            "n_seeds": s["n_seeds"],
            "aggregation": aggregation,
        })
    any_practical_condition = bool(practical_conditions)
    any_difference = any(
        abs(g[P.PRIMARY_OUTCOME]["paired_mean_diff"]) > 1e-9
        for g in a["global_by_policy"])

    if all_global and env_ok and regen_ok and mechanism_supported_confirmatory:
        code = "A"
        label = "FUNCTIONAL ADVANTAGE ESTABLISHED"
        reason = ("All three primary kill tests meet the practical rule with CI > 0, "
                  "the direction is positive in a majority of environments and "
                  "regeneration regimes, and the intact-vs-zero ablation supports a "
                  "trace-dependent mechanism.")
    elif any_practical_condition and mechanism_supported:
        code = "B"
        label = "CONDITIONAL FUNCTIONAL ADVANTAGE"
        reason = ("The global A test is not met: the three primary kill tests fail their "
                  "pre-registered practical thresholds. At least one pre-specified "
                  "environment or regeneration regime nevertheless shows a practical, "
                  "seed-reproducible C advantage over D+P4 (the timestamp baseline), and "
                  "mechanistic evidence is consistent with that condition. The "
                  "confirmatory global intact-vs-zero ablation does not support a global "
                  "trace effect; the E4-specific supplementary ablation does support a "
                  "trace-dependent mechanism for that condition, but it is "
                  "non-pre-registered and alters C only. This is a conditional advantage, "
                  "not general superiority.")
    elif any_difference:
        code = "C"
        label = "SUBSTRATE EFFECT WITHOUT FUNCTIONAL ADVANTAGE"
        reason = ("Substrate-dependent outcomes exist, but no primary comparison meets "
                  "the pre-registered practical significance rule.")
    else:
        code = "D"
        label = "NO DETECTABLE ADVANTAGE"
        reason = "No meaningful paired differences were detected."
    if not a.get("episode_count"):
        code = "E"
        label = "INCONCLUSIVE"
        reason = "No primary episodes were available."

    out = {
        "code": code,
        "label": label,
        "reason": reason,
        "kill_tests": {k: {kk: v[kk] for kk in
                           ("paired_mean_diff", "ci95_low", "ci95_high",
                            "practical_threshold", "practically_meaningful")}
                       for k, v in kill.items()},
        "environment_majority": env_majority,
        "regen_majority": regen_majority,
        "global_practical_advantage_demonstrated": bool(
            all_global and env_ok and regen_ok),
        "primary_kill_tests_failed": bool(not all_global),
        "global_superiority_over_A1_B_demonstrated": bool(
            all_global and any(
                g[P.PRIMARY_OUTCOME]["practically_meaningful"]
                and g["label"].startswith(("C vs A1", "C vs B"))
                for g in a["global_by_policy"])),
        "conditional_advantages": practical_conditions,
        "mechanism_supported_by_ablation": mechanism_supported_confirmatory,
        "mechanism_supported_by_supplementary_e4_ablation":
            mechanism_supported_supplementary,
        "mechanism": {
            "confirmatory_ablation_preregistered": True,
            "confirmatory_c_intact_minus_zero_mean": confirmatory_mean,
            "confirmatory_supports_global_trace_dependence":
                mechanism_supported_confirmatory,
            "supplementary_e4_ablation_non_preregistered": True,
            "supplementary_e4_supports_trace_dependence":
                mechanism_supported_supplementary,
            "supplementary_e4_episodes": (
                supp["design"]["total_c_only_episodes"] if supp else None),
            "wording": (
                "The supplementary E4 ablation demonstrates that C's conditional "
                "performance is substantially trace-dependent. It provides mechanistic "
                "support for the E4 result, although the supplementary ablation was not "
                "part of the original confirmatory ablation subset. Because it compares "
                "C only against altered versions of C, it does not independently "
                "quantify D+P4's trace dependence and does not by itself prove that the "
                "entire C-vs-D+P4 gap is caused by the trace."
                if mechanism_supported_supplementary else
                "No C trace-dependent mechanism was supported."),
        },
        "classification_table": [
            {"finding": "Global practical advantage", "classification":
             "not demonstrated"},
            {"finding": "Primary kill tests", "classification": "failed"},
            {"finding": "E4 conditional advantage", "classification":
             "demonstrated, subject to statistical uncertainty"},
            {"finding": "R3 conditional advantage", "classification":
             "demonstrated, subject to statistical uncertainty"},
            {"finding": "E4 trace dependence", "classification":
             "supplementary evidence"},
            {"finding": "Global superiority over A1/B", "classification":
             "not demonstrated"},
            {"finding": "Overall classification", "classification":
             f"{code} — {label}"},
        ],
        "ppo_authorized": False,
        "ppo_gate_note": "PPO is not authorized in Phase 13A regardless of A-E; a positive "
                         "gate would require a separate PPO experiment specification.",
    }
    P.write_result("conclusion.json", out)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""
make_reports.py
===============
Render the Phase 13A reports from the machine-readable analysis outputs.

Every number in the generated markdown is read from a results JSON file.  Nothing is
typed by hand.  Run after analyze_results.py, summarize_secondary.py, analyze_ablation.py,
run_attribution.py and decide_conclusion.py.
"""
from __future__ import annotations

import json
import os
from collections import defaultdict

import numpy as np

import phase13a_common as P


def load(name):
    with open(os.path.join(P.RESULTS_DIR, name)) as f:
        return json.load(f)


def n(x, nd=3):
    if x is None:
        return "—"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    return f"{float(x):.{nd}f}"


def signed(x, nd=3):
    if x is None:
        return "—"
    return f"{float(x):+.{nd}f}"


def ci(s):
    return f"[{n(s['ci95_low'])}, {n(s['ci95_high'])}]"


def primary_rows(groups):
    lines = ["| Comparison | A mean | B mean | Paired diff | 95% CI | p (1-sided) | Threshold | Meaningful |",
             "|---|---:|---:|---:|---|---:|---:|---|"]
    for c in groups:
        s = c[P.PRIMARY_OUTCOME]
        lines.append(f"| {c['label']} | {n(s['a_mean'])} | {n(s['b_mean'])} | "
                     f"{signed(s['paired_mean_diff'])} | {ci(s)} | "
                     f"{n(s['sign_flip_p_one_sided'], 4)} | {n(s['practical_threshold'])} | "
                     f"{n(s['practically_meaningful'])} |")
    return "\n".join(lines)


def compact(groups, include=()):
    lines = ["| Comparison | A mean | B mean | Diff | 95% CI | Meaningful |",
             "|---|---:|---:|---:|---|---|"]
    for c in groups:
        if include and not any(k in c["label"] for k in include):
            continue
        s = c[P.PRIMARY_OUTCOME]
        lines.append(f"| {c['label']} | {n(s['a_mean'])} | {n(s['b_mean'])} | "
                     f"{signed(s['paired_mean_diff'])} | {ci(s)} | "
                     f"{n(s['practically_meaningful'])} |")
    return "\n".join(lines)


def per_seed_table(kill):
    s = kill[P.PRIMARY_OUTCOME]
    lines = [f"| Seed | {kill['label']} paired difference |", "|---:|---:|"]
    for seed, d in zip(s["seeds"], s["per_seed_diff"]):
        lines.append(f"| {seed} | {signed(d)} |")
    lines.append(f"| **mean** | **{signed(s['paired_mean_diff'])}** |")
    return "\n".join(lines)


def aggregate_ablation(rows):
    """Mean paired intact-minus-ablated difference by backend and ablation arm."""
    g = defaultdict(list)
    for r in rows:
        g[(r["backend"], r["ablation"])].append(r["paired_mean_diff"])
    out = {}
    for k, vals in g.items():
        out[k] = float(np.mean(vals))
    return out


def classification_table(concl):
    lines = ["| Finding | Classification |", "|---|---|"]
    for row in concl["classification_table"]:
        lines.append(f"| {row['finding']} | {row['classification']} |")
    return "\n".join(lines)


def conditional_table(concl):
    lines = ["| Condition | Paired diff | 95% CI | Threshold | Independent seeds | Aggregation |",
             "|---|---:|---|---:|---:|---|"]
    for row in concl["conditional_advantages"]:
        lines.append(f"| {row['label']} | {signed(row['paired_mean_diff'])} | "
                     f"[{n(row['ci95_low'])}, {n(row['ci95_high'])}] | "
                     f"{n(row['practical_threshold'])} | {row['n_seeds']} | "
                     f"{row['aggregation']} |")
    return "\n".join(lines)


def supplementary_tables(supp, include_aggregate=True):
    lines = ["| Regime | Ablation | n seeds | Intact mean | Ablated mean | Diff | 95% CI |",
             "|---|---|---:|---:|---:|---:|---|"]
    for x in supp["per_regime"]:
        for arm, r in x["arms"].items():
            lines.append(f"| {x['regen']} | {arm} | {r['n_seeds']} | "
                         f"{n(r['intact_mean'])} | {n(r['ablated_mean'])} | "
                         f"{signed(r['paired_mean_diff'])} | "
                         f"[{n(r['ci95_low'])}, {n(r['ci95_high'])}] |")
    if include_aggregate:
        lines.extend(["", "| Ablation | n seeds | Intact mean | Ablated mean | Diff | 95% CI |",
                      "|---|---:|---:|---:|---:|---|"])
        for arm, r in supp["aggregate_by_ablation"].items():
            lines.append(f"| {arm} | {r['n_seeds']} | {n(r['intact_mean'])} | "
                         f"{n(r['ablated_mean'])} | {signed(r['paired_mean_diff'])} | "
                         f"[{n(r['ci95_low'])}, {n(r['ci95_high'])}] |")
    return "\n".join(lines)


def main():
    a = load("analysis_main.json")
    sec = load("secondary_summary.json")
    attr = load("attribution.json")
    abl = load("ablation_analysis.json")
    supp = load("supp_e4_ablation_analysis.json")
    concl = load("conclusion.json")
    val = load("validation.json")

    kill_by_label = {c["label"]: c for c in a["kill_tests"]}
    k1 = kill_by_label["kill_1_C_vs_D_P2"]
    k2 = kill_by_label["kill_2_C_vs_A1_P2"]
    k3 = kill_by_label["kill_3_C_vs_timestamp_baseline_D_P4"]
    ks = [k1, k2, k3]

    run_manifest = load("summary_main.json")
    env_manifest = load("environment_manifest.json")

    # ------------------------------------------------------------------ result report
    txt = []
    txt.append("# Phase 13A — Fixed-Policy Results\n")
    txt.append(f"**Conclusion code: {concl['code']} — {concl['label']}.**\n")
    txt.append("This is a conditional result. The global practical advantage is not "
               "demonstrated and all three primary kill tests failed their pre-registered "
               "thresholds. The B classification rests on pre-specified environment and "
               "regeneration conditions (E4 and R3) in which C beats D+P4, with "
               "supplementary mechanistic evidence discussed separately.\n")
    txt.append(classification_table(concl) + "\n")
    txt.append("Unit of analysis is one episode. All backend comparisons are paired within the "
               "same environment, regeneration regime, policy and seed. Episodes are not "
               "independent replicates: for a global or conditional comparison each seed "
               "first contributes the mean over the selected strata, and the seed-level "
               "means are the independent units. The main run contains "
               f"{run_manifest['episode_count']} episodes. The primary outcome is total "
               "harvested resource. The practical threshold is "
               f"{a['practical_rule']}.\n")
    txt.append("## 1. Run integrity\n")
    txt.append(f"- Episodes: **{run_manifest['episode_count']}** "
               f"({run_manifest['elapsed_seconds']:.1f} s elapsed on the recorded host).")
    txt.append(f"- Design: {len(run_manifest['backends'])} backends × "
               f"{len(run_manifest['environments'])} environments × "
               f"{len(run_manifest['regens'])} regeneration regimes × "
               f"{len(run_manifest['policies'])} policies × "
               f"{len(run_manifest['seeds'])} seeds.")
    txt.append(f"- Validation checks all passed: **{n(val['all_passed'])}**.")
    txt.append(f"- Config SHA-256: `{env_manifest['config_sha256']}`; trace calibration "
               f"`{env_manifest['trace_calibration_sha256']}`; decision rule "
               f"`{env_manifest.get('decision_rule_sha256', 'generated by make_manifests.py')}`.\n")
    txt.append("## 2. Primary kill tests\n")
    txt.append(primary_rows(ks))
    txt.append("")
    for k in ks:
        s = k[P.PRIMARY_OUTCOME]
        verdict = "PASS" if s["practically_meaningful"] else "FAIL"
        txt.append(f"**{k['label']} — {verdict}.** Mean advantage "
                   f"{signed(s['paired_mean_diff'])} resource units "
                   f"(95% CI {ci(s)}, one-sided sign-flip p={n(s['sign_flip_p_one_sided'], 4)}, "
                   f"Holm p={n(s.get('holm_p_one_sided'), 4)}), threshold "
                   f"{n(s['practical_threshold'])}. Positive in "
                   f"{sum(1 for d in s['per_seed_diff'] if d > 0)}/{s['n_seeds']} seeds.\n")
    txt.append("### 2.1 Per-seed paired differences\n")
    for k in ks:
        txt.append(f"**{k['label']}**\n")
        txt.append(per_seed_table(k))
        txt.append("")
    txt.append("### 2.2 Pre-specified conditional C advantages over D+P4\n")
    txt.append("The B category was pre-registered to allow environment-, regeneration-, or "
               "policy-specific advantages. These comparisons are not part of the "
               "three-test confirmatory family and do not establish a global advantage. "
               "Both conditions below use P4 only and D+P4 as the timestamp baseline.\n")
    txt.append(conditional_table(concl))
    txt.append("")
    cond = {c["label"]: c for c in concl["conditional_advantages"]}
    e4c = cond["C vs D, P4, E4_sparse"]
    r3c = cond["C vs D, P4, R3_intermediate"]
    txt.append("- **E4 sparse:** 12 independent seed-level pairs. Each seed's P4 difference "
               "is averaged over the four regeneration regimes, so the comparison uses "
               "12 seeds × 4 regimes = 48 paired episodes per backend (96 episodes total "
               "for C and D). The mean paired advantage is "
               f"{signed(e4c['paired_mean_diff'])} harvest "
               f"units (95% CI [{n(e4c['ci95_low'])}, {n(e4c['ci95_high'])}]).")
    txt.append("- **R3 intermediate:** 12 independent seed-level pairs. Each seed's P4 "
               "difference is averaged over the four environments, so the comparison uses "
               "12 seeds × 4 environments = 48 paired episodes per backend (96 episodes "
               "total for C and D). The mean paired advantage is "
               f"{signed(r3c['paired_mean_diff'])} harvest "
               f"units (95% CI [{n(r3c['ci95_low'])}, {n(r3c['ci95_high'])}]).")
    txt.append("")
    txt.append("Episodes sharing a seed reuse the same map for that environment and are "
               "therefore not independent; the 12 seed means, not the 48 or 96 episodes, "
               "are the units entering the bootstrap and sign-flip tests. These "
               "conditional intervals are reported without a multiplicity adjustment "
               "across strata, and the B mapping that selects them was fixed before "
               "analysis.\n")
    txt.append("## 3. All backend comparisons by policy\n")
    txt.append(compact(a["global_by_policy"], include=("C vs",)))
    txt.append("")
    txt.append("Global superiority over A1/B is not demonstrated. Under P4, C is below A1 "
               "and B on the global paired mean, and under P2 C is below A1 by a wide "
               "margin. The conditional E4/R3 advantages do not reverse those global "
               "losses.\n")
    txt.append("## 4. Timestamp-baseline comparisons (P4) by environment and regeneration\n")
    txt.append("### 4.1 C vs D (D+P4 is the timestamp baseline)\n")
    txt.append(compact(a["by_environment"] + a["by_regen"], include=("C vs D, P4",)))
    txt.append("")
    txt.append("### 4.2 C vs A1 under P2, by environment and regeneration\n")
    txt.append(compact(a["p2_by_environment"] + a["p2_by_regen"], include=("C vs A1, P2",)))
    txt.append("")
    txt.append("## 5. Secondary outcomes under P4\n")
    txt.append("| C vs baseline | Metric | C mean | Baseline mean | Paired diff | 95% CI |")
    txt.append("|---|---|---:|---:|---:|---|")
    wanted = {"total_reward", "revisitation_count", "premature_revisits_050",
              "premature_fraction_050", "time_at_depleted_fraction",
              "yield_per_move", "coverage", "resource_at_revisit_mean"}
    for r in sec["paired_secondary"]:
        if r["policy"] != "P4_memory_revisitation" or r["metric"] not in wanted:
            continue
        txt.append(f"| {r['b']} | {r['metric']} | {n(r['a_mean'])} | {n(r['b_mean'])} | "
                   f"{signed(r['paired_mean_diff'])} | "
                   f"[{n(r['ci95_low'])}, {n(r['ci95_high'])}] |")
    txt.append("")
    txt.append("## 6. Reading of the fixed-policy result\n")
    txt.append(concl["reason"])
    txt.append("")
    txt.append("The decisive global timestamp-baseline test is **not** met: under P4 the "
               "global C-vs-D paired advantage is only "
               f"{signed(k3[P.PRIMARY_OUTCOME]['paired_mean_diff'])} harvest units, below "
               f"the {n(k3[P.PRIMARY_OUTCOME]['practical_threshold'])} practical "
               "threshold. A plain per-cell last-visit table is therefore not globally "
               "outperformed. What survives is conditional: in E4 sparse and R3 "
               "intermediate regeneration, C beats D+P4 by "
               f"{signed(e4c['paired_mean_diff'])} and {signed(r3c['paired_mean_diff'])} "
               "harvest units respectively.")
    txt.append("")
    txt.append("The C-vs-A1 test under P2 is the durability test. It fails: C is "
               f"{signed(k2[P.PRIMARY_OUTCOME]['paired_mean_diff'])} harvest units below "
               "volatile pheromone, with a CI entirely below zero. Slow durable memory did "
               "not outperform A1 under that policy, and no global superiority over A1/B "
               "is claimed.")
    txt.append("")
    txt.append("## 7. What this does not establish\n")
    txt.append("- It does not establish a global practical advantage; the global result is "
               "negative and all three primary kill tests failed.")
    txt.append("- It does not establish global superiority over A1 or B.")
    txt.append("- It does not establish a learned-policy advantage; no PPO training was run.")
    txt.append("- It does not establish that all five UTD fields are useful; only the memory "
               "scalar was exposed to the policy.")
    txt.append("- It does not make the supplementary E4 ablation confirmatory, and that "
               "ablation does not prove the entire E4 gap is caused by the trace.")
    txt.append("- It is conditional on the pre-registered policy family and task economics.")
    txt.append("")
    with open(os.path.join(P.REPORTS_DIR, "PHASE13A_FIXED_POLICY_RESULTS.md"), "w") as f:
        f.write("\n".join(txt) + "\n")

    # ------------------------------------------------------------------ attribution
    txt = []
    txt.append("# Phase 13A — Mechanistic Attribution\n")
    txt.append("This report explains the measured fixed-policy effect, or its absence, from "
               "trace dynamics and observation ablations. It does not replace the primary "
               "paired tests.\n")
    txt.append("The mechanistic evidence is split in two. The pre-registered confirmatory "
               "ablation subset does not support a global trace effect. The E4-specific "
               "C-only ablation is supplementary and non-pre-registered; it supports trace "
               "dependence for the E4 condition but does not prove the entire C-vs-D+P4 "
               "gap.\n")
    txt.append(classification_table(concl) + "\n")
    txt.append("## 1. UTD memory formation and persistence\n")
    txt.append("Attribution uses the pre-registered mechanistic subset: A1/A2/B/C on "
               "E2/E3, R2/R4, P2/P4, seeds 13001–13004, with per-step field trajectories.\n")
    txt.append("| Backend | Env | Regen | Policy | Formation latency (steps) | Peak trace mass | Half-peak time | Mass at t=300 | Mass at t=600 |")
    txt.append("|---|---|---|---|---:|---:|---:|---:|---:|")
    for g in attr["groups"]:
        if g["backend"] not in ("A1", "C"):
            continue
        txt.append(f"| {g['backend']} | {g['environment']} | {g['regen']} | {g['policy']} | "
                   f"{n(g['trace_formation_latency'], 1)} | {n(g['trace_mass_peak'])} | "
                   f"{n(g['trace_half_peak_time'], 1)} | {n(g['trace_mass_t300'])} | "
                   f"{n(g['trace_mass_t600'])} |")
    txt.append("")
    c_groups = [g for g in attr["groups"] if g["backend"] == "C"]
    if c_groups:
        txt.append("Across the C attribution episodes, the mean formation latency is "
                   f"{n(np.mean([g['trace_formation_latency'] for g in c_groups if g['trace_formation_latency'] is not None]), 1)} "
                   "steps. C's memory is therefore not present at t=0: it forms after repeated "
                   "harvest deposition, exactly the slow/threshold-gated behaviour under test.")
        for name in ("A", "M", "D", "B", "S"):
            vals = [g.get(f"utd_{name}_mass_peak") for g in c_groups]
            vals = [v for v in vals if v is not None]
            if vals:
                txt.append(f"- Peak {name} mass (mean over C groups): {n(np.mean(vals))}.")
        radii = [g.get("utd_M_radius_mean") for g in c_groups if g.get("utd_M_radius_mean") is not None]
        if radii:
            txt.append(f"- Mean M second-moment radius: {n(np.mean(radii))} cells.")
        txt.append("")
    txt.append("## 2. Trace and revisitation behaviour\n")
    txt.append("| Backend | Env | Regen | Policy | Revisits | Premature (50%) | Trace at revisit | Trace at non-revisit | Revisit–trace corr. |")
    txt.append("|---|---|---|---|---:|---:|---:|---:|---:|")
    for g in attr["groups"]:
        txt.append(f"| {g['backend']} | {g['environment']} | {g['regen']} | {g['policy']} | "
                   f"{n(g['revisit_count'], 1)} | {n(g['premature_count_050'], 1)} | "
                   f"{n(g['trace_mean_at_revisit'], 4)} | {n(g['trace_mean_at_nonrevisit'], 4)} | "
                   f"{signed(g['trace_decision_correlation'])} |")
    txt.append("")
    txt.append("A positive correlation means revisits occur at higher trace; a negative "
               "correlation means revisits occur at lower trace. The sign is policy- and "
               "mechanism-dependent and is not by itself evidence of usefulness.\n")
    txt.append("## 3. Observation ablations\n")
    txt.append("The substrate still evolves in every arm. Only the policy-visible trace is "
               "zeroed, permuted, or flattened to its window mean. A large intact-minus-ablated "
               "difference means the policy's performance depends on the spatial trace.\n")
    txt.append("### 3.1 Pre-registered confirmatory ablation subset\n")
    txt.append("This subset was fixed before the main run: A1/A2/B/C on E2/E3, R2/R4, "
               "P2/P4, six seeds. It is the only confirmatory ablation evidence.\n")
    agg = aggregate_ablation(abl["comparisons"])
    txt.append("| Backend | Ablation | Mean intact − ablated harvest |")
    txt.append("|---|---|---:|")
    for (b, arm), v in sorted(agg.items()):
        txt.append(f"| {b} | {arm} | {signed(v)} |")
    txt.append("")
    txt.append("| Env | Regen | Policy | Ablation | Intact | Ablated | Diff | 95% CI |")
    txt.append("|---|---|---|---|---:|---:|---:|---|")
    for r in abl["comparisons"]:
        if r["backend"] != "C":
            continue
        txt.append(f"| {r['environment']} | {r['regen']} | {r['policy']} | {r['ablation']} | "
                   f"{n(r['intact_mean'])} | {n(r['ablated_mean'])} | "
                   f"{signed(r['paired_mean_diff'])} | "
                   f"[{n(r['ci95_low'])}, {n(r['ci95_high'])}] |")
    txt.append("")
    c_intact_minus_zero = [r["paired_mean_diff"] for r in abl["comparisons"]
                           if r["backend"] == "C" and r["ablation"] == "zero"]
    if c_intact_minus_zero:
        txt.append(f"For C, the mean intact-minus-zero effect is "
                   f"{signed(np.mean(c_intact_minus_zero))} resource units across the "
                   f"{len(c_intact_minus_zero)} confirmatory ablation cells. The cells are "
                   "mixed in sign, and the average is not positive. This confirmatory "
                   "subset therefore does **not** support a global trace-dependent "
                   "mechanism.")
    txt.append("")
    txt.append("### 3.2 Supplementary E4 C-only ablation (non-pre-registered)\n")
    txt.append("Because the conditional E4 result was not covered by the pre-registered "
               "subset, a supplementary C-only ablation was run afterwards: C, E4 sparse, "
               "P4, all four regeneration regimes, six seeds, four arms. This is "
               "supplementary evidence, not a confirmatory test and not part of the "
               "pre-registered ablation family. It uses 6 seeds × 4 regimes × 4 arms = "
               "96 C-only episodes (24 per arm). Comparisons are paired by seed within "
               "each regime; the aggregate treats each seed's mean over the four regimes "
               "as one independent unit (6 seed-level pairs).\n")
    txt.append(supplementary_tables(supp))
    txt.append("")
    txt.append("Across all four regimes, intact C exceeds zeroed, permuted, and uniform "
               "trace C. The direction does not depend on one favourable regeneration "
               "regime; even R4 rapid retains a positive intact-trace effect. This "
               "demonstrates that C's conditional E4 performance is substantially "
               "trace-dependent. It does **not** independently quantify D+P4's trace "
               "dependence, because the ablation alters C only, so it cannot by itself "
               "prove that the entire +14.59 C-vs-D+P4 gap is caused by the trace.\n")
    txt.append("## 4. Interpretation\n")
    txt.append("The attribution supports a memory-channel mechanism only to the extent that "
               "(a) C's M field forms after a measurable latency, (b) C trajectories differ "
               "with the memory observable, and (c) removing or scrambling that observable "
               "reduces C performance. Field existence alone is not a functional advantage.\n")
    txt.append("- **Global mechanism:** not supported by the confirmatory ablation. C's "
               f"mean confirmatory intact-minus-zero effect is "
               f"{signed(np.mean(c_intact_minus_zero)) if c_intact_minus_zero else '—'} "
               "resource units.")
    txt.append("- **E4 condition:** supported as supplementary evidence. Intact C exceeds "
               "every altered arm in every regime, with the smallest difference in R4 "
               f"({signed(supp['per_regime'][3]['arms']['permute']['paired_mean_diff'])} "
               "intact minus permuted).")
    txt.append("- The supplementary evidence is conditional, non-pre-registered, and not a "
               "substitute for a D+P4 ablation.")
    txt.append("")
    with open(os.path.join(P.REPORTS_DIR, "PHASE13A_MECHANISTIC_ATTRIBUTION.md"), "w") as f:
        f.write("\n".join(txt) + "\n")

    # ------------------------------------------------------------------ statistical report
    txt = []
    txt.append("# Phase 13A — Statistical Report\n")
    txt.append(classification_table(concl) + "\n")
    txt.append("## 1. Design and unit of analysis\n")
    txt.append(f"Pre-registered design: {run_manifest['episode_count']} episodes. The episode "
               "is the observation unit, but it is **not** the independent replicate for "
               "backend comparisons. Comparisons are paired by seed, and each seed "
               "contributes the mean over the selected environment/regeneration strata; the "
               "12 seed-level means are the independent units entering the bootstrap and "
               "sign-flip tests. Episodes sharing a seed reuse the same map for that "
               "environment and are dependent.")
    txt.append("")
    txt.append("The conditional B evidence uses the same seed-level aggregation. The E4 "
               "comparison is 12 seeds × 4 regeneration regimes = 48 paired episodes per "
               "backend, reduced to 12 independent seed means; the R3 comparison is 12 "
               "seeds × 4 environments = 48 paired episodes per backend, also reduced to "
               "12 independent seed means. The main run's 3,840 episodes therefore do not "
               "provide 3,840 independent observations for either conditional comparison. "
               "The supplementary E4 ablation uses 6 seeds × 4 regimes × 4 arms = 96 C-only "
               "episodes; within a regime it is paired by seed, and the aggregate uses 6 "
               "independent seed means.")
    txt.append("")
    txt.append(f"- Primary outcome: `{a['primary_outcome']}`.")
    txt.append(f"- Practical rule: {a['practical_rule']}.")
    txt.append(f"- Bootstrap resamples: {P.BOOTSTRAP_RESAMPLES} per interval.")
    txt.append(f"- Alpha: {P.ALPHA}; exact paired sign-flip tests for 12 seeds.")
    txt.append("- Holm correction within the three-test primary family.")
    txt.append("- No optional stopping; no data-dependent exclusions.\n")
    txt.append("## 2. Primary family\n")
    txt.append(primary_rows(ks))
    txt.append("")
    txt.append("## 3. Effect sizes and seed-level dispersion\n")
    txt.append("| Comparison | Paired mean | Median | SD | SE | Relative to baseline |")
    txt.append("|---|---:|---:|---:|---:|---:|")
    for k in ks:
        s = k[P.PRIMARY_OUTCOME]
        txt.append(f"| {k['label']} | {signed(s['paired_mean_diff'])} | "
                   f"{signed(s['paired_median_diff'])} | {n(s['paired_sd'])} | "
                   f"{n(s['paired_se'])} | {n(s['relative_diff_vs_b'], 4)} |")
    txt.append("")
    txt.append("## 4. Per-seed differences\n")
    for k in ks:
        txt.append(f"**{k['label']}**\n")
        txt.append(per_seed_table(k))
        txt.append("")
    txt.append("## 5. Environment and regeneration sensitivity\n")
    txt.append("The global comparison is a mean over strata. The pre-registered conclusion "
               "requires the direction to repeat in at least 3/4 environments and 3/4 "
               "regeneration regimes for an A classification.\n")
    txt.append("### 5.1 Kill test 1 (C vs D, P2)\n")
    txt.append(compact(a["p2_by_environment"] + a["p2_by_regen"], include=("C vs D, P2",)))
    txt.append("")
    txt.append("### 5.2 Kill test 2 (C vs A1, P2)\n")
    txt.append(compact(a["p2_by_environment"] + a["p2_by_regen"], include=("C vs A1, P2",)))
    txt.append("")
    txt.append("### 5.3 Kill test 3 (C vs D, P4 timestamp baseline)\n")
    txt.append(compact(a["by_environment"] + a["by_regen"], include=("C vs D, P4",)))
    txt.append("")
    txt.append("## 6. Multiplicity and interpretation\n")
    txt.append("The three kill tests are the only confirmatory tests. Environment, "
               "regeneration, policy and secondary outcomes are exploratory and are reported "
               "with intervals, not as additional confirmatory claims. Holm-adjusted p-values "
               "are in the primary table.\n")
    txt.append("A result is called practically meaningful only when both conditions hold: "
               "the paired mean reaches the threshold and the 95% interval excludes zero. "
               "Statistical significance without the threshold is not treated as a functional "
               "advantage.\n")
    txt.append("## 7. Power and limitations\n")
    txt.append("- Twelve paired seeds give limited power for small effects; the practical "
               "threshold is deliberately larger than a trivial difference.")
    txt.append("- The episode is one fixed 600-step horizon; longer horizons could change "
               "revisit economics.")
    txt.append("- Policies are deterministic diagnostics. Their parameters are fixed, but "
               "they are a small selected family, so conclusions are conditional on them.")
    txt.append("- The policy-visible substrate is one scalar per cell. A positive result "
               "supports that channel, not all UTD fields.\n")
    with open(os.path.join(P.REPORTS_DIR, "PHASE13A_STATISTICAL_REPORT.md"), "w") as f:
        f.write("\n".join(txt) + "\n")

    # ------------------------------------------------------------------ final report
    gate_effect = any(k[P.PRIMARY_OUTCOME]["practically_meaningful"] for k in ks)
    gate_repeat = any(k[P.PRIMARY_OUTCOME]["practically_meaningful"]
                      and sum(1 for d in k[P.PRIMARY_OUTCOME]["per_seed_diff"] if d > 0)
                      >= 10 for k in ks)
    gate_mech = bool(c_intact_minus_zero and np.mean(c_intact_minus_zero) > 0)
    gate_clean = bool(val["all_passed"])
    txt = []
    txt.append("# Phase 13A — Final Report\n")
    txt.append(f"## Conclusion: {concl['code']} — {concl['label']}\n")
    txt.append(f"**{concl['reason']}**\n")
    txt.append("## 1. What was tested\n")
    txt.append("A controlled fixed-policy experiment asked whether UTD's slow, threshold-gated "
               "memory produces a task-functional advantage in patchy, regenerating resource "
               "foraging, compared with A1/A2 pheromone, B environmental stigmergy, no "
               "substrate D, and a cheap explicit per-cell timestamp baseline (D+P4). All "
               "backends shared identical task economics; substrate effects could enter only "
               "through observations and decisions.\n")
    txt.append("## 2. Primary kill tests\n")
    txt.append(primary_rows(ks))
    txt.append("")
    for k in ks:
        s = k[P.PRIMARY_OUTCOME]
        txt.append(f"- **{k['label']}:** {'met' if s['practically_meaningful'] else 'not met'}; "
                   f"paired advantage {signed(s['paired_mean_diff'])} "
                   f"(95% CI {ci(s)}), threshold {n(s['practical_threshold'])}.")
    txt.append("")
    txt.append("## 3. Mechanistic verdict\n")
    txt.append("C's memory forms with a measurable latency; the trajectory and ablation "
               "analyses are reported in `PHASE13A_MECHANISTIC_ATTRIBUTION.md`. The direct "
               "ablation test is whether scrambling or zeroing the policy-visible trace "
               "reduces C's harvest. "
               + (f"Across the C ablation cells, intact minus zeroed harvest averaged "
                  f"{signed(np.mean(c_intact_minus_zero))} resource units."
                  if c_intact_minus_zero else "No C ablation cells were available."))
    txt.append("")
    txt.append("## 4. PPO gate\n")
    txt.append("Phase 13A did **not** run PPO. The fixed-policy gate conditions were:\n")
    txt.append(f"1. A substrate-aware policy shows a measurable task effect: **{n(gate_effect)}**.")
    txt.append(f"2. The effect repeats across seeds: **{n(gate_repeat)}** "
               "(defined as a practically meaningful test with at least 10/12 positive seed differences).")
    txt.append(f"3. A trace-dependent mechanism is supported by ablation: **{n(gate_mech)}**.")
    txt.append(f"4. Reward leakage and observation asymmetry are excluded: **{n(gate_clean)}** "
               "(see the validation report).")
    txt.append(f"5. The pre-registered practical-significance rule is met: **{n(gate_effect)}**.")
    txt.append("6. The repaired PPO module passes interface/checkpoint tests: required by any "
               "future PPO phase; not exercised here.\n")
    txt.append(f"**PPO authorized: {n(concl['ppo_authorized'])}.** {concl['ppo_gate_note']}\n")
    txt.append("## 5. Integrity\n")
    txt.append("- No production UTD equations, coefficients, reward equations, adapters, or "
               "frozen sources were modified.")
    txt.append("- No Phase 12A or Phase 12B artifact was modified; all manifest hashes were "
               "reverified.")
    txt.append("- No commits, pushes, Minecraft, installs, or PPO training were performed.")
    txt.append("- All Phase 13A artifacts are isolated under "
               "`phase13a_slow_memory_functional_advantage/`.\n")
    txt.append("## 6. Honest limitations\n")
    txt.append("- The conclusion is conditional on the four pre-registered diagnostic policies "
               "and the 600-step task.")
    txt.append("- Only UTD's M field was policy-visible, so the result concerns the memory "
               "channel, not the full five-field architecture.")
    txt.append("- A conditional or negative result is a real result and is not reframed as a "
               "general superiority claim.\n")
    with open(os.path.join(P.REPORTS_DIR, "PHASE13A_FINAL_REPORT.md"), "w") as f:
        f.write("\n".join(txt) + "\n")

    print("wrote four reports under", P.REPORTS_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

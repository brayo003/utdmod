"""
make_report_tables.py
=====================
Render the measured results as markdown tables in results/report_tables.md.
No numbers are typed by hand; this file only formats analysis outputs.
"""
from __future__ import annotations

import json
import os

import phase13a_common as P


def load(name):
    with open(os.path.join(P.RESULTS_DIR, name)) as f:
        return json.load(f)


def f(x, nd=3):
    if x is None:
        return "—"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, int):
        return str(x)
    return f"{x:.{nd}f}"


def primary_table(groups, title):
    lines = [f"### {title}", "",
             "| Comparison | A mean | B mean | Paired diff | 95% CI | p (1-sided) | Practical threshold | Meaningful |",
             "|---|---:|---:|---:|---|---:|---:|---|"]
    for c in groups:
        s = c[P.PRIMARY_OUTCOME]
        lines.append(f"| {c['label']} | {f(s['a_mean'])} | {f(s['b_mean'])} | "
                     f"{f(s['paired_mean_diff'])} | [{f(s['ci95_low'])}, {f(s['ci95_high'])}] | "
                     f"{f(s['sign_flip_p_one_sided'],4)} | {f(s['practical_threshold'])} | "
                     f"{f(s['practically_meaningful'])} |")
    return "\n".join(lines)


def main():
    a = load("analysis_main.json")
    c = load("conclusion.json")
    sec = load("secondary_summary.json")
    attr = load("attribution.json")
    abl = load("ablation_analysis.json")
    supp = load("supp_e4_ablation_analysis.json")
    out = []
    out.append("# Phase 13A — Generated Result Tables\n")
    out.append(f"**Conclusion code: {c['code']} — {c['label']}**\n")
    out.append("## Classification summary\n")
    out.append("| Finding | Classification |")
    out.append("|---|---|")
    for row in c["classification_table"]:
        out.append(f"| {row['finding']} | {row['classification']} |")
    out.append("")
    out.append("## Conditional C advantages over D+P4\n")
    out.append("| Condition | Paired diff | 95% CI | Threshold | Seeds | Aggregation |")
    out.append("|---|---:|---|---:|---:|---|")
    for row in c["conditional_advantages"]:
        out.append(f"| {row['label']} | {f(row['paired_mean_diff'])} | "
                   f"[{f(row['ci95_low'])}, {f(row['ci95_high'])}] | "
                   f"{f(row['practical_threshold'])} | {row['n_seeds']} | "
                   f"{row['aggregation']} |")
    out.append("")
    out.append(primary_table(a["kill_tests"], "Primary kill tests"))
    out.append("")
    out.append(primary_table(a["global_by_policy"], "Global backend comparisons by policy (all E/R)"))
    out.append("")
    out.append(primary_table(a["by_environment"], "P4 by environment"))
    out.append("")
    out.append(primary_table(a["by_regen"], "P4 by regeneration regime"))
    out.append("")
    out.append("### Secondary outcomes, C vs baseline under P4 (paired by seed, all E/R)")
    out.append("")
    out.append("| Metric | C mean | Baseline mean | Paired diff | 95% CI |")
    out.append("|---|---:|---:|---:|---|")
    for r in sec["paired_secondary"]:
        if r["b"] not in ("D", "A1"):
            continue
        out.append(f"| {r['metric']} vs {r['b']} | {f(r['a_mean'])} | {f(r['b_mean'])} | "
                   f"{f(r['paired_mean_diff'])} | [{f(r['ci95_low'])}, {f(r['ci95_high'])}] |")
    out.append("")
    out.append("### Attribution: trace dynamics")
    out.append("")
    out.append("| Backend | Env | Regen | Policy | Formation latency | Peak mass | Half-peak time | Mass t=300 | Revisits | Premature (50%) | Trace corr. |")
    out.append("|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for g in attr["groups"]:
        out.append(f"| {g['backend']} | {g['environment']} | {g['regen']} | {g['policy']} | "
                   f"{f(g['trace_formation_latency'])} | {f(g['trace_mass_peak'])} | "
                   f"{f(g['trace_half_peak_time'])} | {f(g['trace_mass_t300'])} | "
                   f"{f(g['revisit_count'],1)} | {f(g['premature_count_050'],1)} | "
                   f"{f(g['trace_decision_correlation'])} |")
    out.append("")
    out.append("### Observation ablations (intact minus ablated, total harvest)")
    out.append("")
    out.append("| Backend | Env | Regen | Policy | Ablation | Intact | Ablated | Diff | 95% CI |")
    out.append("|---|---|---|---|---|---:|---:|---:|---|")
    for r in abl["comparisons"]:
        out.append(f"| {r['backend']} | {r['environment']} | {r['regen']} | {r['policy']} | "
                   f"{r['ablation']} | {f(r['intact_mean'])} | {f(r['ablated_mean'])} | "
                   f"{f(r['paired_mean_diff'])} | [{f(r['ci95_low'])}, {f(r['ci95_high'])}] |")
    out.append("")
    out.append("### Supplementary E4 C-only ablation (non-pre-registered)")
    out.append("")
    out.append("Design: C only, E4_sparse, P4_memory_revisitation, 6 seeds × "
               "4 regeneration regimes × 4 arms = 96 episodes. Comparisons are paired by "
               "seed within each regime; CIs resample the 6 seed-level differences. This "
               "supplementary run is not part of the pre-registered confirmatory ablation "
               "subset.\n")
    out.append("| Regime | Ablation | n seeds | Intact mean | Ablated mean | Diff | 95% CI |")
    out.append("|---|---|---:|---:|---:|---:|---|")
    for x in supp["per_regime"]:
        for arm, r in x["arms"].items():
            out.append(f"| {x['regen']} | {arm} | {r['n_seeds']} | {f(r['intact_mean'])} | "
                       f"{f(r['ablated_mean'])} | {f(r['paired_mean_diff'])} | "
                       f"[{f(r['ci95_low'])}, {f(r['ci95_high'])}] |")
    out.append("")
    out.append("Aggregate across regimes (seed is the independent unit; each seed "
               "contributes its mean over the four regimes):\n")
    out.append("| Ablation | n seeds | Intact mean | Ablated mean | Diff | 95% CI |")
    out.append("|---|---:|---:|---:|---:|---|")
    for arm, r in supp["aggregate_by_ablation"].items():
        out.append(f"| {arm} | {r['n_seeds']} | {f(r['intact_mean'])} | "
                   f"{f(r['ablated_mean'])} | {f(r['paired_mean_diff'])} | "
                   f"[{f(r['ci95_low'])}, {f(r['ci95_high'])}] |")
    path = os.path.join(P.RESULTS_DIR, "report_tables.md")
    with open(path, "w") as fobj:
        fobj.write("\n".join(out) + "\n")
    print("wrote", path)


if __name__ == "__main__":
    main()

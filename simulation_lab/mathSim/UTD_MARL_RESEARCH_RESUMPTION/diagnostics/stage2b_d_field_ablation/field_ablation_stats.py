"""
field_ablation_stats.py
=======================

Stage 2b-D **Per-Field Evaluation-Time Ablation** — statistics layer (§8 of the mandate).

Reads the per-unit evaluation records written by ``field_ablation_run.py`` and computes, for every
single-field contrast ``BASE - X_ZERO``:

  * per-seed values and per-seed paired differences;
  * mean / median paired difference and the number of positive / negative differences;
  * the EXACT one-sided paired sign-flip p-value (enumeration over 2**n sign patterns);
  * the EXACT two-sided p-value (2 x min one-sided, capped at 1);
  * an effect-size summary (mean / std / Cohen's dz) and an approximate (descriptive) bootstrap CI.

The PRIMARY endpoint is the registered one: per-seed sampled-policy recovery on the E_prim set
(``E_prim.sampled.recovery_mean``).   Additional endpoints (harvest reward, total reward, entropy)
are reported as paired contrasts for interpretation, never as replacements of the registered
endpoint.

Multiple-comparison control = Holm-Bonferroni over the FIVE single-field recovery contrasts
(the registered family).  RESOURCE_ONLY and SPATIAL_SHAM are CONTEXTUAL comparisons and are reported
outside the Holm family.

With n = 6 paired units the minimum attainable one-sided p-value is 2**-6 = 1/64 = 0.015625, while
the Holm family of size m = 5 uses a smallest threshold of alpha/m = 0.01.  Because 1/64 > 0.01,
the five-field Holm procedure can NEVER reject, regardless of effect size — this resolution limit is
computed and reported explicitly (``resolution_limit``) and is central to the interpretation.

Nothing here retrains, redefines the endpoint, or touches any frozen source or historical artifact.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_DIAG = os.path.dirname(_HERE)
for _p in (_HERE, _DIAG):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import stage2b_d_gate2_stats as GS          # noqa: E402  registered sign-flip + Holm
import field_ablation_lib as L              # noqa: E402
import field_ablation_config_v2 as CFG      # noqa: E402  V2 design configuration

ALPHA = GS.ALPHA                            # 0.05
SINGLE_FIELD = list(L.SINGLE_FIELD)         # ["A_ZERO","M_ZERO","D_ZERO","B_ZERO","S_ZERO"]
FIELD_LABEL = {f"{f}_ZERO": f for f in L.FIELD_NAMES}
CONTEXTUAL = ["RESOURCE_ONLY", "SPATIAL_SHAM"]
PRIMARY_TIER = "E_prim"
PRIMARY_MODE = "sampled"
GEN_TIER = "E_gen"


# ------------------------------------------------------------------ unit loading
def unit_path(cond, seed):
    return L.runs_file(_HERE, cond, seed)


def load_units(conditions, seeds):
    units = {}
    for c in conditions:
        for s in seeds:
            p = unit_path(c, s)
            if not os.path.exists(p):
                raise FileNotFoundError(f"missing unit file: {p}")
            with open(p) as f:
                units[(c, s)] = json.load(f)
    return units


# ------------------------------------------------------------------ per-seed endpoints
def recovery_per_seed(units, cond, seeds, tier=PRIMARY_TIER, mode=PRIMARY_MODE):
    """Registered endpoint: sampled recovery_mean per seed."""
    return {s: float(units[(cond, s)][tier][mode]["recovery_mean"]) for s in seeds}


def reward_component_per_seed(units, cond, seeds, key, tier=PRIMARY_TIER, mode=PRIMARY_MODE):
    """Sum a reward component over the tier's rollouts for each seed (per-seed episode total)."""
    out = {}
    for s in seeds:
        recs = units[(cond, s)][tier][f"{mode}_records"]
        out[s] = float(sum((r.get("reward_components") or {}).get(key, 0.0) for r in recs))
    return out


def scalar_per_seed(units, cond, seeds, field, tier=PRIMARY_TIER, mode=PRIMARY_MODE):
    """A summarized scalar (e.g. entropy_mean, discovery_rate) per seed."""
    return {s: float(units[(cond, s)][tier][mode][field]) for s in seeds}


def action_dist_per_seed(units, cond, seeds, tier=PRIMARY_TIER, mode=PRIMARY_MODE):
    return {s: list(units[(cond, s)][tier][mode]["action_dist"]) for s in seeds}


# ------------------------------------------------------------------ exact sign-flip p-values
def sign_flip_two_sided(diffs, tol=1e-9):
    """Exact two-sided paired sign-flip p = 2 x min(one-sided), capped at 1."""
    p_greater, obs = GS.sign_flip_pvalue(diffs, "greater", tol=tol)
    p_less, _ = GS.sign_flip_pvalue(diffs, "less", tol=tol)
    if p_greater is None:
        return None, None
    return float(min(1.0, 2.0 * min(p_greater, p_less))), obs


# ------------------------------------------------------------------ bootstrap CI (descriptive)
def bootstrap_ci(diffs, n_boot=20000, seed=12345, level=0.95):
    """Percentile bootstrap CI for the mean paired difference.  Descriptive only (n = 6)."""
    d = np.asarray([float(x) for x in diffs], dtype=np.float64)
    if d.size == 0:
        return None, None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, d.size, size=(int(n_boot), d.size))
    means = d[idx].mean(axis=1)
    lo = float(np.quantile(means, (1 - level) / 2))
    hi = float(np.quantile(means, 1 - (1 - level) / 2))
    return lo, hi


# ------------------------------------------------------------------ paired contrast assembly
def paired_contrast(base_vals, zero_vals, seeds):
    """BASE - X contrast for one field/condition, with the full §8 statistic set."""
    d = [float(base_vals[s] - zero_vals[s]) for s in seeds]
    arr = np.asarray(d, dtype=np.float64)
    p1, obs = GS.sign_flip_pvalue(d, "greater")
    p2, _ = sign_flip_two_sided(d)
    ci_lo, ci_hi = bootstrap_ci(d)
    sd = float(arr.std(ddof=1)) if arr.size > 1 else 0.0
    dz = float(arr.mean() / sd) if sd > 0 else None
    return {
        "per_seed_base": {str(s): float(base_vals[s]) for s in seeds},
        "per_seed_zero": {str(s): float(zero_vals[s]) for s in seeds},
        "per_seed_diff": {str(s): d[i] for i, s in enumerate(seeds)},
        "mean_diff": float(arr.mean()) if arr.size else None,
        "median_diff": float(np.median(arr)) if arr.size else None,
        "std_diff": sd,
        "cohens_dz": dz,
        "n_positive": int(np.sum(arr > 0)),
        "n_negative": int(np.sum(arr < 0)),
        "n_zero": int(np.sum(arr == 0)),
        "p_one_sided_greater": p1,
        "p_two_sided": p2,
        "bootstrap_ci95_mean": [ci_lo, ci_hi],
        "observed_mean_diff": obs,
    }


def build_all_contrasts(units, seeds, base="BASE"):
    """Compute recovery (primary) + contextual + secondary-endpoint contrasts for every condition."""
    conds = SINGLE_FIELD + CONTEXTUAL
    out = {
        "seeds": [int(s) for s in seeds],
        "primary_endpoint": "E_prim.sampled.recovery_mean",
        "recovery": {},          # primary registered endpoint
        "harvest_reward": {},    # per-seed total resource (harvest) reward
        "total_reward": {},
        "degradation_reward": {},
        "recovery_reward_gated": {},   # the M-gated recovery reward term actually earned
        "survival_reward": {},
        "entropy": {},
        "discovery_rate": {},
    }
    base_rec = recovery_per_seed(units, base, seeds)
    base_harv = reward_component_per_seed(units, base, seeds, "harvest")
    base_tot = reward_component_per_seed(units, base, seeds, "total")
    base_deg = reward_component_per_seed(units, base, seeds, "degradation")
    base_recr = reward_component_per_seed(units, base, seeds, "recovery")
    base_surv = reward_component_per_seed(units, base, seeds, "survival")
    base_ent = scalar_per_seed(units, base, seeds, "entropy_mean")
    base_disc = scalar_per_seed(units, base, seeds, "discovery_rate")

    for c in conds:
        out["recovery"][c] = paired_contrast(base_rec, recovery_per_seed(units, c, seeds), seeds)
        out["harvest_reward"][c] = paired_contrast(
            base_harv, reward_component_per_seed(units, c, seeds, "harvest"), seeds)
        out["total_reward"][c] = paired_contrast(
            base_tot, reward_component_per_seed(units, c, seeds, "total"), seeds)
        out["degradation_reward"][c] = paired_contrast(
            base_deg, reward_component_per_seed(units, c, seeds, "degradation"), seeds)
        out["recovery_reward_gated"][c] = paired_contrast(
            base_recr, reward_component_per_seed(units, c, seeds, "recovery"), seeds)
        out["survival_reward"][c] = paired_contrast(
            base_surv, reward_component_per_seed(units, c, seeds, "survival"), seeds)
        out["entropy"][c] = paired_contrast(
            base_ent, scalar_per_seed(units, c, seeds, "entropy_mean"), seeds)
        out["discovery_rate"][c] = paired_contrast(
            base_disc, scalar_per_seed(units, c, seeds, "discovery_rate"), seeds)
    return out


# ------------------------------------------------------------------ Holm over the 5-field family
def holm_five_field(recovery_contrasts, alpha=ALPHA):
    """Holm-Bonferroni over the five single-field recovery contrasts (the registered family)."""
    pvals = {FIELD_LABEL[c]: recovery_contrasts[c]["p_one_sided_greater"] for c in SINGLE_FIELD}
    holm = GS.holm_bonferroni(pvals, alpha=alpha)
    return {"alpha": alpha, "family": list(SINGLE_FIELD), "member_p_values": pvals, "holm": holm}


def resolution_limit(n_seeds, m_family, alpha=ALPHA):
    """The p-value resolution floor and whether the Holm family can ever reject."""
    p_min = 2.0 ** (-int(n_seeds))
    smallest_threshold = alpha / float(m_family)
    return {
        "n_seeds": int(n_seeds),
        "family_size": int(m_family),
        "alpha": alpha,
        "min_attainable_one_sided_p": p_min,
        "min_attainable_two_sided_p": min(1.0, 2.0 * p_min),
        "smallest_holm_threshold": smallest_threshold,
        "resolution_values": {str(k): 2.0 ** (-int(n_seeds)) for k in range(n_seeds + 1)},
        "holm_can_ever_reject": bool(p_min <= smallest_threshold),
        "note": (
            (f"With n={int(n_seeds)} and m={int(m_family)}, the exact one-sided floor "
             f"2^-{int(n_seeds)}={p_min:.9g} exceeds the smallest Holm threshold "
             f"alpha/{int(m_family)}={smallest_threshold:.9g}; the Holm procedure therefore "
             f"cannot reject any result (all field findings are descriptive). This is a structural "
             f"resolution limit of the {int(n_seeds)}-seed design, NOT evidence against any field.")
            if p_min > smallest_threshold else
            (f"With n={int(n_seeds)} and m={int(m_family)}, the exact one-sided floor "
             f"2^-{int(n_seeds)}={p_min:.9g} is <= the smallest Holm threshold "
             f"alpha/{int(m_family)}={smallest_threshold:.9g}; Holm rejection is attainable "
             f"in principle (attainability is not power and depends on the observed data).")
        ),
    }


def compute(units, seeds, alpha=ALPHA):
    seeds = sorted(seeds)
    contrasts = build_all_contrasts(units, seeds)
    holm = holm_five_field(contrasts["recovery"], alpha=alpha)
    res = resolution_limit(len(seeds), len(SINGLE_FIELD), alpha=alpha)
    return {
        "endpoints": {
            "primary": "E_prim.sampled.recovery_mean",
            "secondary": ["harvest_reward", "total_reward", "recovery_reward_gated",
                          "degradation_reward", "survival_reward", "entropy", "discovery_rate"],
        },
        "contrasts": contrasts,
        "holm_five_field_recovery": holm,
        "resolution_limit": res,
    }


# ================================================================== V2 (n=9) analysis
V2_PRIMARY_FAMILY = list(CFG.SINGLE_FIELD)
V2_CONTEXTUAL = list(CFG.CONTEXTUAL)
V2_CONSISTENCY_MIN = 7          # design rule: >= 7/9 seeds in the stated direction


def _default_expected_geometries():
    import stage2b_d_gate2_common as G2
    prim, gen = G2.eval_sets()
    return ([[list(c), list(o)] for (c, o) in prim],
            [[list(c), list(o)] for (c, o) in gen])


def holm_two_sided(recovery_contrasts, alpha=ALPHA):
    pvals = {FIELD_LABEL[c]: recovery_contrasts[c]["p_two_sided"] for c in SINGLE_FIELD}
    return {"alpha": alpha, "family": list(SINGLE_FIELD),
            "member_p_values": pvals,
            "holm": GS.holm_bonferroni(pvals, alpha=alpha)}


def classify_fields_v2(contrasts, seeds, alpha=ALPHA):
    """Apply the pre-registered V2 decision rules to one contrast set."""
    seeds = [int(s) for s in seeds]
    rec = contrasts["recovery"]
    holm1 = holm_five_field(rec, alpha=alpha)
    holm2 = holm_two_sided(rec, alpha=alpha)
    n = len(seeds)
    out = {}
    positive, negative, anomalous = [], [], []
    for c in SINGLE_FIELD:
        fld = c[0]
        d = rec[c]
        h1 = holm1["holm"][fld]
        h2 = holm2["holm"][fld]
        supported = bool(h1["reject"] and d["mean_diff"] is not None and d["mean_diff"] > 0
                         and d["n_positive"] >= V2_CONSISTENCY_MIN)
        opposite = bool(h2["reject"] and d["mean_diff"] is not None and d["mean_diff"] < 0
                        and d["n_negative"] >= V2_CONSISTENCY_MIN)
        if supported:
            cls = "CONTRIBUTION_SUPPORTED"
            positive.append(fld)
        elif opposite:
            cls = "OPPOSITE_DIRECTION_EVIDENCE"
            negative.append(fld)
        elif h1["reject"] or h2["reject"]:
            cls = "ANOMALOUS_SIGNAL"
            anomalous.append(fld)
        else:
            cls = "NOT_SUPPORTED_INCONCLUSIVE"
        out[fld] = {
            "field": fld,
            "condition": c,
            "mean_diff": d["mean_diff"],
            "median_diff": d["median_diff"],
            "std_diff": d["std_diff"],
            "cohens_dz": d["cohens_dz"],
            "n_positive": d["n_positive"],
            "n_negative": d["n_negative"],
            "n_zero": d["n_zero"],
            "p_one_sided_greater": d["p_one_sided_greater"],
            "p_two_sided": d["p_two_sided"],
            "bootstrap_ci95_mean": d["bootstrap_ci95_mean"],
            "per_seed_diff": d["per_seed_diff"],
            "holm_one_sided": h1,
            "holm_two_sided": h2,
            "classification": cls,
            "interpretation_if_not_supported":
                ("No statistically detectable dependence on this field under the n=9 design; "
                 "this is NOT evidence that the field is irrelevant or unnecessary."),
        }

    # Multiple-field dependence rule
    best_single = None
    if positive:
        best_single = max(positive, key=lambda f: out[f]["mean_diff"])
    multi_rule = {"n_individually_supported": len(positive),
                  "at_least_two_supported": len(positive) >= 2,
                  "resource_only_residual_test": None}
    if "RESOURCE_ONLY" in rec:
        best_any = max(SINGLE_FIELD, key=lambda c: rec[c]["mean_diff"])
        best = best_any[0]
        d_ro = rec["RESOURCE_ONLY"]["per_seed_diff"]
        d_bs = rec[best_any]["per_seed_diff"]
        residual = [float(d_ro[str(s)]) - float(d_bs[str(s)]) for s in seeds]
        p_res, obs_res = GS.sign_flip_pvalue(residual, "greater")
        npos_res = int(sum(1 for v in residual if v > 0))
        residual_ok = bool(p_res is not None and p_res <= ALPHA
                           and npos_res >= V2_CONSISTENCY_MIN and obs_res > 0)
        multi_rule["resource_only_residual_test"] = {
            "best_single_field": best,
            "paired_best_single_ZERO_minus_RESOURCE_ONLY": {
                "per_seed": {str(s): residual[i] for i, s in enumerate(seeds)},
                "mean_diff": obs_res,
                "n_positive": npos_res,
                "p_one_sided_greater": p_res,
                "criterion_met": residual_ok,
            },
            "criterion_met": residual_ok,
        }
        multi_rule["multiple_field_dependence_supported"] = bool(
            len(positive) >= 2 or residual_ok)
    else:
        multi_rule["multiple_field_dependence_supported"] = bool(len(positive) >= 2)

    # Spatial organisation contextual criteria (outside the Holm family)
    spatial = {}
    for c in CONTEXTUAL:
        if c not in rec:
            spatial[c] = {"available": False, "criterion_met": False}
            continue
        d = rec[c]
        ok = bool(d["mean_diff"] is not None and d["mean_diff"] > 0
                  and d["n_positive"] >= V2_CONSISTENCY_MIN
                  and d["p_one_sided_greater"] is not None
                  and d["p_one_sided_greater"] <= ALPHA)
        spatial[c] = {"available": True, "mean_diff": d["mean_diff"],
                      "n_positive": d["n_positive"],
                      "p_one_sided_greater": d["p_one_sided_greater"],
                      "nominal_alpha": ALPHA, "outside_holm_family": True,
                      "criterion_met": ok}
    spatial_ok = all(spatial.get(c, {}).get("criterion_met") for c in CONTEXTUAL) \
        if all(c in rec for c in CONTEXTUAL) else False

    if positive:
        decision_class = "POSITIVE_EVIDENCE"
    elif negative:
        decision_class = "NEGATIVE_EVIDENCE"
    else:
        decision_class = "INCONCLUSIVE"

    return {
        "decision_class": decision_class,
        "positive_fields": positive,
        "negative_fields": negative,
        "anomalous_fields": anomalous,
        "per_field": out,
        "family": list(SINGLE_FIELD),
        "holm_five_field_recovery": holm1,
        "holm_two_sided_recovery": holm2,
        "multiple_field_dependence": multi_rule,
        "spatial_organisation_contextual": {
            "controls": spatial,
            "both_criteria_met": bool(spatial_ok),
            "note": "RESOURCE_ONLY and SPATIAL_SHAM are contextual controls, outside the five-field Holm family.",
        },
    }


def evaluate_v2(records, seeds=None, conditions=None, expected_prim=None, expected_gen=None,
                checkpoint_manifest=None, alpha=ALPHA, allow_legacy_missing_sha=True):
    """End-to-end V2 analysis: validate dataset integrity, then compute exact statistics.

    Returns a decision dict.  Decision classes:
      * ``INTEGRITY_FAILURE``  — duplicate unit / bad checkpoint / changed substrate or reward /
        wrong masking / geometry mismatch / wrong metadata;
      * ``INCONCLUSIVE``       — missing evaluation units (incomplete coverage) or no supported
        positive/negative field;
      * ``POSITIVE_EVIDENCE``  — >=1 field satisfies the pre-registered contribution rule;
      * ``NEGATIVE_EVIDENCE``  — only opposite-direction (negative mean) evidence satisfies the
        diagnostic two-sided Holm rule.
    """
    import field_ablation_integrity as INT
    seeds = [int(s) for s in (seeds if seeds is not None else CFG.SEEDS)]
    conditions = list(conditions if conditions is not None else CFG.CONDITIONS)
    if expected_prim is None or expected_gen is None:
        ep, eg = _default_expected_geometries()
        expected_prim = ep if expected_prim is None else expected_prim
        expected_gen = eg if expected_gen is None else expected_gen

    val = INT.validate_dataset_units(
        records, seeds=seeds, conditions=conditions,
        expected_prim=expected_prim, expected_gen=expected_gen,
        checkpoint_manifest=checkpoint_manifest,
        allow_legacy_missing_sha=allow_legacy_missing_sha)

    base = {
        "design": "field_ablation_v2",
        "design_sha256": CFG.DESIGN_SHA256,
        "n_seeds": len(seeds),
        "seeds": seeds,
        "alpha": alpha,
        "family": list(SINGLE_FIELD),
        "primary_endpoint": CFG.PRIMARY_ENDPOINT,
        "statistical_unit": "independent policy seed",
        "integrity_validation": val,
    }
    if not val["ok"]:
        base.update({
            "decision_class": "INTEGRITY_FAILURE",
            "reason": "integrity_validation_failed",
            "contribution_claims_permitted": False,
        })
        return base
    if val["missing_units"]:
        base.update({
            "decision_class": "INCONCLUSIVE",
            "reason": "missing_evaluation_units",
            "missing_units": val["missing_units"],
            "contribution_claims_permitted": False,
        })
        return base

    # Build unique (cond, seed) dict
    units = {}
    for rec in records:
        units[(rec["condition"], int(rec["seed"]))] = rec
    if not all((c, s) in units for s in seeds for c in conditions):
        base.update({"decision_class": "INCONCLUSIVE",
                     "reason": "coverage_index_incomplete",
                     "contribution_claims_permitted": False})
        return base

    contrasts = build_all_contrasts(units, seeds)
    holm = holm_five_field(contrasts["recovery"], alpha=alpha)
    reslim = resolution_limit(len(seeds), len(SINGLE_FIELD), alpha=alpha)
    classified = classify_fields_v2(contrasts, seeds, alpha=alpha)
    base.update({
        "estimator": "per-seed paired difference BASE - X_ZERO in sampled E_prim recovery",
        "contrasts": contrasts,
        "holm_five_field_recovery": holm,
        "resolution_limit": reslim,
        "classified": classified,
        "decision_class": classified["decision_class"],
        "contribution_claims_permitted": classified["decision_class"] == "POSITIVE_EVIDENCE",
        "contribution_supported_fields": classified["positive_fields"],
        "negative_evidence_fields": classified["negative_fields"],
        "interpretation_guard": (
            "No non-significant field may be described as irrelevant. Gate-2 historical verdict "
            "remains NO EVIDENCE and is not re-decided here."),
    })
    return base


if __name__ == "__main__":
    # Smoke test: self-consistency of the exact p-value machinery.
    for d in ([1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 1, -1], [1, -1, 1, -1, 1, -1]):
        p1, obs = GS.sign_flip_pvalue(d, "greater")
        p2, _ = sign_flip_two_sided(d)
        print(f"diffs={d} mean={obs:.3f} p1={p1:.6f} p2={p2:.6f}")
    print(resolution_limit(6, 5))
    print("V2 n=9 resolution:", resolution_limit(9, 5))

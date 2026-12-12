"""
stage2b_d_gate2_stats.py
========================

Preregistered Gate-2 STATISTICS for Stage 2b-D (preregistration §3 / §10.7 / §10.10).

Primary estimator (fixed): per-seed paired difference in **sampled-policy eval recovery** on
``E_prim``,
    ``Delta_X = recovery(B) - recovery(X)``   for X in {A, C, D}.
Family = the three paired comparisons {B-A, B-C, B-D}.  Test = one-sided **paired sign-flip
permutation** over the seeds (§3).  Multiple-comparison control = **Holm-Bonferroni** at alpha=0.05.

Evidence tiers (§3 / §10.8), with the n = 6 / 5-of-6 generalisation (§10.7):
  * Tier 1  — all three aggregate ``Delta_X > 0`` (not consistent per-seed);
  * Tier 2  — for EACH X, ``Delta_X > 0`` in >= 5/6 seeds AND ``median(Delta_X) > 0``;
  * Tier 3  — Tier 2 AND all three Holm-rejected AND generalization: ``Delta_X(E_gen) > 0`` in
              >= 5/6 seeds for EACH X;
  * NO EVIDENCE — no reliably positive ``Delta_X``;
  * INCONCLUSIVE — any run failed/skipped, any control invalid, or the opportunity precondition
    not reproduced.

Nothing here tunes anything; it only carries out the registered decision rule.
"""

from __future__ import annotations

import itertools
import json
import math
import os

import numpy as np

CONTROLS = ("A", "C", "D")
ALPHA = 0.05
# n = 6 seeds -> Tier-2/3 consistency threshold is 5-of-6 (§10.7).
SEED_CONSISTENCY_MIN = 5


# ------------------------------------------------------------------ sign-flip permutation test
def sign_flip_pvalue(diffs, alternative="greater", tol=1e-9):
    """One-sided paired sign-flip permutation p-value over the seed differences.

    Under H0 each ``d_i`` is symmetric about 0, so every sign pattern is equally likely.  The
    statistic is the mean of the (sign-flipped) differences.  The minimum attainable p-value is
    ``2**-n`` (n = number of seeds).
    """
    d = np.asarray([float(x) for x in diffs], dtype=np.float64)
    n = d.size
    if n == 0:
        return None, None
    obs = float(d.mean())
    totals = np.array([sum((d[i] if (mask >> i) & 1 else -d[i]) for i in range(n))
                       for mask in range(1 << n)], dtype=np.float64) / n
    if alternative == "greater":
        ge = int(np.sum(totals >= obs - tol))
    else:
        ge = int(np.sum(totals <= obs + tol))
    return float(ge) / float(1 << n), obs


def holm_bonferroni(pvals, alpha=ALPHA):
    """Holm-Bonferroni step-down over ``{name: p}``. Returns per-name decision dict."""
    items = sorted(pvals.items(), key=lambda kv: (kv[1], kv[0]))
    m = len(items)
    out = {}
    reject_chain = True
    for i, (name, p) in enumerate(items):
        thr = alpha / (m - i)
        rej = bool(reject_chain and (p is not None) and (p <= thr))
        out[name] = {"p": p, "rank": i, "threshold": thr, "reject": rej}
        if not rej:
            reject_chain = False
    return out


# ------------------------------------------------------------------ tier adjudication
def evaluate_tiers(per_seed_diff_prim, per_seed_diff_gen, holm, n_seeds,
                   inconclusive=False, inconclusive_reason=None):
    """Adjudicate Tiers 1/2/3 + NO EVIDENCE / INCONCLUSIVE exactly as §3/§10.8.

    ``per_seed_diff_prim[X][seed]`` = Delta_X on E_prim (sampled recovery);
    ``per_seed_diff_gen[X][seed]``  = Delta_X on E_gen  (sampled recovery), or None if absent.
    """
    out = {"n_seeds": n_seeds, "seed_consistency_min": SEED_CONSISTENCY_MIN,
           "inconclusive": bool(inconclusive), "inconclusive_reason": inconclusive_reason}
    if inconclusive:
        out["tier"] = "INCONCLUSIVE"
        return out

    agg, n_pos, med = {}, {}, {}
    for X in CONTROLS:
        vals = [per_seed_diff_prim[X][s] for s in sorted(per_seed_diff_prim[X])]
        agg[X] = float(np.mean(vals)) if vals else None
        n_pos[X] = int(sum(1 for v in vals if v > 0))
        med[X] = float(np.median(vals)) if vals else None

    tier1 = all(agg[X] is not None and agg[X] > 0 for X in CONTROLS)
    tier2 = all(n_pos[X] >= SEED_CONSISTENCY_MIN and med[X] is not None and med[X] > 0
                for X in CONTROLS)
    holm_all = all(holm.get(X, {}).get("reject") for X in CONTROLS)

    gen = {}
    tier3_gen = True
    for X in CONTROLS:
        if per_seed_diff_gen is None or X not in per_seed_diff_gen or not per_seed_diff_gen[X]:
            gen[X] = {"n_pos": None, "ok": False}
            tier3_gen = False
            continue
        vals = [per_seed_diff_gen[X][s] for s in sorted(per_seed_diff_gen[X])]
        gp = int(sum(1 for v in vals if v > 0))
        gen[X] = {"n_pos": gp, "n": len(vals), "ok": gp >= SEED_CONSISTENCY_MIN}
        tier3_gen = tier3_gen and gen[X]["ok"]

    tier3 = bool(tier2 and holm_all and tier3_gen)

    if tier3:
        tier = "Tier 3 — STRONG"
    elif tier2:
        tier = "Tier 2 — CONSISTENT PAIRED IMPROVEMENT"
    elif tier1:
        tier = "Tier 1 — PRELIMINARY DIRECTIONAL"
    else:
        tier = "NO EVIDENCE"

    out.update({
        "aggregate_Delta": agg, "n_positive_seeds": n_pos, "median_Delta": med,
        "Tier1_all_aggregate_positive": bool(tier1),
        "Tier2_consistent_paired": bool(tier2),
        "Tier3_holm_all_significant": bool(holm_all),
        "generalization_E_gen": gen,
        "Tier3_generalizes": bool(tier3_gen),
        "tier": tier,
    })
    return out


# ------------------------------------------------------------------ assembly from campaign artifacts
def build_diff_tables(per_seed_final):
    """From ``per_seed_final`` build the paired-difference tables.

    ``per_seed_final[arm][seed]`` must expose
        E_prim.sampled.recovery_mean  and  E_gen.sampled.recovery_mean.
    Returns (diff_prim, diff_gen) with ``diff[X][seed] = B_recovery - X_recovery``.
    """
    def _get(arm, seed, which):
        return per_seed_final[arm][seed][which]["sampled"]["recovery_mean"]

    seeds = sorted(per_seed_final["B"].keys())
    diff_prim = {X: {} for X in CONTROLS}
    diff_gen = {X: {} for X in CONTROLS}
    for s in seeds:
        b_prim = _get("B", s, "E_prim")
        b_gen = _get("B", s, "E_gen")
        for X in CONTROLS:
            diff_prim[X][s] = float(b_prim - _get(X, s, "E_prim"))
            diff_gen[X][s] = float(b_gen - _get(X, s, "E_gen"))
    return diff_prim, diff_gen


def compute_decision(per_seed_final, *, n_seeds=None, inconclusive=False,
                     inconclusive_reason=None):
    """Full registered decision: sign-flip p-values, Holm-Bonferroni, tiers."""
    diff_prim, diff_gen = build_diff_tables(per_seed_final)
    seeds = sorted(per_seed_final["B"].keys())
    n = int(n_seeds if n_seeds is not None else len(seeds))

    pvals, obs = {}, {}
    for X in CONTROLS:
        p, m = sign_flip_pvalue([diff_prim[X][s] for s in seeds], "greater")
        pvals[X], obs[X] = p, m
    holm = holm_bonferroni(pvals, alpha=ALPHA)
    tiers = evaluate_tiers(diff_prim, diff_gen, holm, n,
                           inconclusive=inconclusive,
                           inconclusive_reason=inconclusive_reason)
    return {
        "estimator": "Delta_X = recovery_sampled(B) - recovery_sampled(X) on E_prim",
        "family": ["B-A", "B-C", "B-D"],
        "test": "one-sided paired sign-flip permutation over seeds",
        "correction": "Holm-Bonferroni",
        "alpha": ALPHA,
        "n_seeds": n,
        "min_attainable_p": 2.0 ** (-n),
        "diff_prim": {X: {str(s): diff_prim[X][s] for s in seeds} for X in CONTROLS},
        "diff_gen": {X: {str(s): diff_gen[X][s] for s in seeds} for X in CONTROLS},
        "observed_mean": obs,
        "p_values": pvals,
        "holm": holm,
        "tiers": tiers,
    }


if __name__ == "__main__":
    # Self-check on the registered power arithmetic (§10.10).
    for n in (5, 6):
        print(f"n={n}: min one-sided p = {2.0**(-n):.6f}; "
              f"min Holm-corrected p = {3 * 2.0**(-n):.6f}; "
              f"Tier-3 attainable = {3 * 2.0**(-n) <= ALPHA}")

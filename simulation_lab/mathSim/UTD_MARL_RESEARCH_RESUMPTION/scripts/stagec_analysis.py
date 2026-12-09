"""
stagec_analysis.py
==================

Stage C confirmatory statistics for the four-arm star {A, B, M-ablation, sham}.

Implements the procedures fixed in the closure memo Rev 2 and the execution
directive:

  H1  (superiority)  : nonnegative statistic  T_shift = ½·Σ_a |Δ̄(a)| ,
                       Δ_s(a) = P_s^B(a) − P_s^A(a) ,  Δ̄(a) = (1/N)Σ_s Δ_s(a) .
                       One-sided UPPER-TAIL sign-flip randomization test (sharp null).
                       Practical significance reported SEPARATELY via T_shift ≥ m_TV.
  H3a (equivalence)  : {B, M-ablation}. Estimand D_mean = (1/N)Σ_s d_s ,
                       d_s = TV(P_s^B, P_s^{M}). One-sided UPPER-BOUND equivalence test
                       H0: D_mean ≥ δ_a  vs  H1: D_mean < δ_a ; reject ⇒ equivalent.
  H3b (equivalence)  : {B, sham}, same with δ_b, gated on the sham construction gate.
  Family             : Holm–Bonferroni over {H1, H3a, H3b} at family-wise α.

Only `T_shift` (H1) is two-sided-incoherent; H1 is upper-tail by construction. The unit
of replication is the trained RUN; episodes/steps/cells are never independent replicates.
"""

from __future__ import annotations

import glob
import json
import math
import os

import numpy as np

ARMS = ("A_resource_only", "B_full", "M_ablation", "S_sham")
N_ACTIONS = 6


# ==================================================================== loading
def load_runs(outdir):
    """Return {(arm, run_seed): record} from the per-run JSON artifacts."""
    recs = {}
    for path in glob.glob(os.path.join(outdir, "*__seed*.json")):
        with open(path) as f:
            r = json.load(f)
        recs[(r["arm"], int(r["run_seed"]))] = r
    return recs


def _P(rec, flavour="P_sampled"):
    return np.asarray(rec[flavour], dtype=np.float64)


def common_seeds(recs, arms=ARMS):
    """Seeds for which every requested arm has a completed run."""
    sets = [set(s for (a, s) in recs if a == arm) for arm in arms]
    return sorted(set.intersection(*sets)) if sets else []


# ==================================================================== H1: sign-flip
def paired_deltas(recs, seeds, flavour="P_sampled"):
    """Δ_s = P_s^B − P_s^A  ->  (N, 6) array."""
    return np.array([_P(recs[("B_full", s)], flavour) - _P(recs[("A_resource_only", s)], flavour)
                     for s in seeds], dtype=np.float64)


def t_shift(deltas):
    """T_shift = ½ · Σ_a |mean_s Δ_s(a)|  (nonnegative)."""
    d = np.asarray(deltas, dtype=np.float64)
    if d.ndim == 1:
        d = d[None, :]
    return 0.5 * float(np.abs(d.mean(axis=0)).sum())


def signflip_pvalue(deltas, n_perm=None, seed=20261209):
    """One-sided upper-tail sign-flip p-value for the sharp null.

    Enumerates all 2^N sign vectors when N <= 15, else samples `n_perm`
    (default 200_000). p = #{T^ε ≥ T_obs} / B.
    """
    d = np.asarray(deltas, dtype=np.float64)
    n = d.shape[0]
    t_obs = t_shift(d)
    if n <= 15:
        B = 1 << n
        m = np.arange(B, dtype=np.int64)[:, None]
        bits = ((m >> np.arange(n, dtype=np.int64)[None, :]) & 1).astype(np.float64)
        signs = bits * 2.0 - 1.0                       # (B, n), vectorized enumeration
    else:
        B = int(n_perm or 200_000)
        rng = np.random.default_rng(seed)
        signs = rng.choice([-1.0, 1.0], size=(B, n))
    means = signs @ d / n                               # (B, A)
    t_null = 0.5 * np.abs(means).sum(axis=1)
    ge = int(np.count_nonzero(t_null >= t_obs - 1e-12))
    return {"T_shift": t_obs, "p_value": (ge + 1) / (B + 1), "B": B, "N": n}


# ==================================================================== H3: equivalence
def per_run_displacement(recs, seeds, arm_x, arm_y, flavour="P_sampled"):
    """d_s = TV(P_s^X, P_s^Y) for each seed  ->  (N,) array."""
    out = []
    for s in seeds:
        px = _P(recs[(arm_x, s)], flavour)
        py = _P(recs[(arm_y, s)], flavour)
        out.append(0.5 * float(np.abs(px - py).sum()))
    return np.array(out, dtype=np.float64)


def equivalence_upper_bound(d, delta, alpha=0.05, n_boot=20000, seed=20261209):
    """One-sided upper-bound equivalence test for a mean of nonnegative d_s.

    H0: D_mean ≥ delta   vs   H1: D_mean < delta.
    Uses a percentile bootstrap for the (1−alpha) upper confidence bound and the
    corresponding normal-approximation p-value. Reject H0 (⇒ equivalent) iff the
    upper bound < delta.
    """
    d = np.asarray(d, dtype=np.float64)
    n = d.shape[0]
    mean = float(d.mean())
    if n < 2:
        return {"D_mean": mean, "upper_bound": float("inf"), "p_value": 1.0,
                "equivalent": False, "N": n, "note": "N<2: no dispersion estimate"}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(int(n_boot), n))
    boot = d[idx].mean(axis=1)
    se = float(boot.std(ddof=1))
    upper = float(np.quantile(boot, 1.0 - alpha))
    z = (mean - delta) / se if se > 0 else -np.inf
    p = float(_norm_cdf(z))
    return {"D_mean": mean, "se": se, "upper_bound": upper,
            "alpha": alpha, "delta": delta, "p_value": p,
            "equivalent": bool(upper < delta), "N": n}


def _norm_cdf(x):
    # stdlib-only normal CDF
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


# ==================================================================== Holm
def holm(pvals, alpha=0.05):
    """Holm–Bonferroni step-down. pvals: {name: p}. Returns per-name adjusted decision."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    out = {}
    reject_so_far = True
    for rank, (name, p) in enumerate(items):
        thr = alpha / (m - rank)
        reject = reject_so_far and (p <= thr)
        if not reject:
            reject_so_far = False
        out[name] = {"p": p, "threshold": thr, "reject": bool(reject), "rank": rank}
    return out


# ==================================================================== end-to-end
def analyze(outdir, m_tv=0.05, delta_a=0.05, delta_b=0.05, alpha=0.05, flavour="P_sampled"):
    recs = load_runs(outdir)
    seeds = common_seeds(recs)
    res = {"n_runs": len(recs), "n_complete_seeds": len(seeds), "seeds": seeds,
           "thresholds": {"m_TV": m_tv, "delta_a": delta_a, "delta_b": delta_b, "alpha": alpha},
           "flavour": flavour}
    if len(seeds) < 2:
        res["status"] = "INSUFFICIENT_DATA"
        return res

    # H1
    deltas = paired_deltas(recs, seeds, flavour)
    h1 = signflip_pvalue(deltas)
    h1["detected_statistical"] = bool(h1["p_value"] < alpha)  # provisional; Holm below
    h1["practical_significant"] = bool(h1["T_shift"] >= m_tv)

    # H3a / H3b
    d_a = per_run_displacement(recs, seeds, "B_full", "M_ablation", flavour)
    h3a = equivalence_upper_bound(d_a, delta_a, alpha)

    h3b = None
    if ("S_sham", seeds[0]) in recs:
        d_b = per_run_displacement(recs, seeds, "B_full", "S_sham", flavour)
        h3b = equivalence_upper_bound(d_b, delta_b, alpha)

    # Holm family {H1, H3a, H3b}
    fam = {"H1": h1["p_value"], "H3a": h3a["p_value"]}
    if h3b is not None:
        fam["H3b"] = h3b["p_value"]
    hol = holm(fam, alpha)
    h1["holm"] = hol["H1"]
    h1["detected_statistical"] = bool(hol["H1"]["reject"])
    h1["verdict"] = ("Detected" if (h1["detected_statistical"] and h1["practical_significant"])
                     else "Detected-but-below-meaningful" if h1["detected_statistical"]
                     else "Not detected")
    h3a["holm"] = hol["H3a"]
    h3a["verdict"] = ("Equivalent" if hol["H3a"]["reject"] else "Not equivalent")
    if h3b is not None:
        h3b["holm"] = hol["H3b"]
        h3b["verdict"] = ("Equivalent" if hol["H3b"]["reject"] else "Not equivalent")

    res.update({"H1": h1, "H3a": h3a, "H3b": h3b, "holm": hol})
    res["status"] = "ANALYZED"
    return res


if __name__ == "__main__":
    import sys
    outdir = sys.argv[1]
    print(json.dumps(analyze(outdir), indent=2, default=str))

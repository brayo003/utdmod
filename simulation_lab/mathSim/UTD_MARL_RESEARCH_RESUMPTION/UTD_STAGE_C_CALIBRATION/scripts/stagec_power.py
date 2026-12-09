"""
stagec_power.py
===============

Prospective power analysis and sample-size determination for Stage C.

Consumes the calibration-derived variability inputs:

  Σ_Δ              : 6x6 covariance of the per-seed signed vector Δ_s = P_s^B − P_s^A
  σ_d (ablation)   : run-level SD of d_s = TV(P_s^B, P_s^{M_ablation})
  σ_d (sham)       : run-level SD of d_s = TV(P_s^B, P_s^{S_sham})

and computes the per-hypothesis required N for target power at family-wise α under
Holm–Bonferroni over {H1, H3a, H3b}, then N = max(N_H1, N_H3a, N_H3b).

H1  (superiority)  : simulated power of the one-sided upper-tail sign-flip test at true
                     effect T_shift = m_TV, for a chosen alternative mean direction μ.
H3a/H3b (equiv.)   : one-sided upper-bound equivalence; closed-form + simulated power at
                     true displacement μ_d, planning value μ_d = 0 (conservative).

If NO calibration estimate is available, pass --demo to exercise the machinery with
EXPLICITLY SYNTHETIC variability (clearly labelled); synthetic output is NOT a result.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stagec_analysis import signflip_pvalue, t_shift  # noqa: E402

Z_975 = 1.959963984540054
Z_95 = 1.6448536269514722
Z_80 = 0.8416212335729143


# ---------------------------------------------------------------------- H3 closed form
def n_equivalence(sigma_d, delta, alpha=0.05, power=0.80, true_mean=0.0):
    """N so that P(one-sided (1-α) upper bound < delta) ≥ power at true mean `true_mean`."""
    if sigma_d <= 0 or delta <= 0:
        return {"N": math.inf, "note": "zero dispersion or zero margin"}
    z_a = Z_95 if abs(alpha - 0.05) < 1e-9 else _z(1 - alpha)
    z_p = _z(power)
    # power = Φ( (delta - true_mean)*sqrt(N)/sigma_d - z_a )  ≥ power  ⇒ solve
    need = (z_a + z_p) * sigma_d / max(1e-9, (delta - true_mean))
    N = math.ceil(need ** 2)
    return {"N": N, "sigma_d": sigma_d, "delta": delta, "true_mean": true_mean}


def _z(p):
    # inverse normal CDF (Acklam's algorithm, sufficient precision for planning)
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00]
    plow, phigh = 0.02425, 1 - 0.02425
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


# ---------------------------------------------------------------------- H1 simulation
def _direction_from_sigma(Sigma, mode="pc1"):
    vals, vecs = np.linalg.eigh(np.asarray(Sigma, dtype=np.float64))
    if mode == "pc1":
        return vecs[:, -1]
    if mode == "flat":                       # equal magnitude, alternating sign
        u = np.array([1, 1, 1, -1, -1, -1], dtype=np.float64)
        return u / np.linalg.norm(u)
    raise ValueError(mode)


def power_h1(N, Sigma, m_tv, alpha=0.05, direction="pc1", n_reps=400, B_sign=1000, seed=1):
    """Simulated power of the sign-flip H1 test at true T_shift = m_tv."""
    Sigma = np.asarray(Sigma, dtype=np.float64)
    mu = _direction_from_sigma(Sigma, direction)
    mu = mu * (2.0 * m_tv / np.abs(mu).sum())          # so that ½·Σ|μ| = m_tv
    rng = np.random.default_rng(seed)
    L = np.linalg.cholesky(Sigma + 1e-12 * np.eye(6))
    rej = 0
    for _ in range(n_reps):
        z = rng.standard_normal((N, 6)) @ L.T + mu
        p = signflip_pvalue(z, n_perm=B_sign, seed=int(rng.integers(1 << 30)))["p_value"]
        if p < alpha:
            rej += 1
    return rej / n_reps


def n_h1(Sigma, m_tv, alpha, power, direction="pc1", n_grid=None):
    Ns = n_grid or list(range(2, 61, 2))
    curve = []
    for N in Ns:
        pw = power_h1(N, Sigma, m_tv, alpha=alpha, direction=direction)
        curve.append({"N": N, "power": pw})
        if pw >= power:
            return {"N": N, "power": pw, "curve": curve, "direction": direction}
    return {"N": None, "power": curve[-1]["power"] if curve else None, "curve": curve,
            "direction": direction, "note": "power target not reached within grid"}


# ---------------------------------------------------------------------- driver
def run_power(variability, m_tv=0.05, delta_a=0.05, delta_b=0.05, alpha=0.05, power=0.80,
              direction="pc1", synthetic=False):
    Sigma = np.asarray(variability["Sigma_Delta"], dtype=np.float64)
    sd_a = float(variability["sigma_d_ablation"])
    sd_b = float(variability.get("sigma_d_sham", variability["sigma_d_ablation"]))

    # Holm family of size 3: solve per-hypothesis at Bonferroni α/3 as a conservative
    # planning bound, then report the unadjusted α/1 target as the optimistic bound.
    fam = 3
    alpha_bonf = alpha / fam
    res = {"inputs": variability, "thresholds": {"m_TV": m_tv, "delta_a": delta_a,
           "delta_b": delta_b, "alpha": alpha, "power": power, "family_size": fam},
           "SYNTHETIC": bool(synthetic)}

    res["H1"] = n_h1(Sigma, m_tv, alpha_bonf, power, direction=direction)
    res["H3a"] = {"bonferroni": n_equivalence(sd_a, delta_a, alpha_bonf, power, true_mean=0.0),
                  "unadjusted": n_equivalence(sd_a, delta_a, alpha, power, true_mean=0.0)}
    res["H3b"] = {"bonferroni": n_equivalence(sd_b, delta_b, alpha_bonf, power, true_mean=0.0),
                  "unadjusted": n_equivalence(sd_b, delta_b, alpha, power, true_mean=0.0)}

    N_h1 = res["H1"]["N"] or 10**9
    N_h3a = res["H3a"]["bonferroni"]["N"]
    N_h3b = res["H3b"]["bonferroni"]["N"]
    res["N_required_per_arm"] = int(max(N_h1, N_h3a, N_h3b))
    res["total_runs_four_arm"] = int(4 * res["N_required_per_arm"])
    res["binding_hypothesis"] = ("H1" if N_h1 >= max(N_h3a, N_h3b)
                                 else "H3a" if N_h3a >= N_h3b else "H3b")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--variability", default=None, help="JSON with Sigma_Delta/sigma_d_*")
    ap.add_argument("--demo", action="store_true", help="run with SYNTHETIC variability")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.variability:
        with open(a.variability) as f:
            var = json.load(f)
        out = run_power(var)
    else:
        # SYNTHETIC placeholder — demonstrates the machinery only; NOT a result.
        rng = np.random.default_rng(0)
        A = rng.standard_normal((6, 6)) * 0.02
        var = {"Sigma_Delta": (A @ A.T).tolist(), "sigma_d_ablation": 0.03,
               "sigma_d_sham": 0.03, "provenance": "SYNTHETIC-DEMO-ONLY", "n_calib_seeds": 0}
        out = run_power(var, synthetic=True)
    s = json.dumps(out, indent=2, default=str)
    if a.out:
        with open(a.out, "w") as f:
            f.write(s)
    print(s)

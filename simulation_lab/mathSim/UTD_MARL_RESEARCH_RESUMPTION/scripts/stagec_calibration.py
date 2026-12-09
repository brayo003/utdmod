"""
stagec_calibration.py
=====================

NON-CONFIRMATORY calibration estimator for Stage C (closes FB-3).

Consumes the run-level artifacts produced by

    stagec_runner.py --study calibration --outdir ../stagec_calibration ...

and estimates the two run-level variability quantities FB-3 requires:

  Sigma_Delta       : sample covariance (ddof=1) of the per-seed signed vector
                      Delta_s = P_s^B - P_s^A in R^6                      (drives H1)
  sigma_d_ablation  : sample SD of d_s = TV(P_s^B, P_s^{M_ablation})      (drives H3a)
  sigma_d_sham      : sample SD of d_s = TV(P_s^B, P_s^{S_sham})          (drives H3b)

The experimental unit is the trained RUN (each run seed is one independent unit); the
four arms share the SAME seed set, so contrasts are paired within seed.

These outputs are explicitly NON-CONFIRMATORY: they inform the prospective power
analysis and sample size only, and are NEVER used as confirmatory evidence for H1/H3a/
H3b. The decision thresholds m_TV, delta_a, delta_b are NOT tuned here.

Emits a variability JSON directly consumable by `stagec_power.py --variability`.
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stagec_analysis import (  # noqa: E402
    common_seeds, load_runs, paired_deltas, per_run_displacement, t_shift,
)

ALL_ARMS = ("A_resource_only", "B_full", "M_ablation", "S_sham")


def estimate(outdir, flavour="P_sampled", arms=ALL_ARMS):
    """Return the run-level variability estimate + full provenance/limitations block."""
    recs = load_runs(outdir)
    seeds = common_seeds(recs, arms)
    out = {
        "label": "NON-CONFIRMATORY CALIBRATION",
        "CONFIRMATORY": False,
        "outdir": outdir,
        "flavour": flavour,
        "arms": list(arms),
        "n_runs_loaded": len(recs),
        "n_complete_seeds": len(seeds),
        "seeds": seeds,
    }
    if len(seeds) < 2:
        out["status"] = "INSUFFICIENT_DATA"
        out["note"] = ("need >=2 seeds with all four arms complete to estimate "
                       "dispersion; episodes/steps/cells are NOT independent replicates")
        return out

    n = len(seeds)
    deltas = paired_deltas(recs, seeds, flavour)               # (n, 6)
    Sigma = np.cov(deltas, rowvar=False, ddof=1)               # (6, 6)
    Sigma = np.atleast_2d(Sigma)
    d_a = per_run_displacement(recs, seeds, "B_full", "M_ablation", flavour)
    d_b = per_run_displacement(recs, seeds, "B_full", "S_sham", flavour)

    out.update({
        "status": "ESTIMATED",
        "n_calib_seeds": n,
        "Sigma_Delta": Sigma.tolist(),
        "sigma_delta_diag": np.diag(Sigma).tolist(),
        "delta_mean": deltas.mean(axis=0).tolist(),
        "T_shift_calibration": t_shift(deltas),
        "Sigma_rank": int(np.linalg.matrix_rank(Sigma)),
        "Sigma_cond": (float(np.linalg.cond(Sigma))
                       if np.all(np.isfinite(Sigma)) else float("nan")),
        "d_ablation": d_a.tolist(),
        "d_sham": d_b.tolist(),
        "sigma_d_ablation": float(d_a.std(ddof=1)),
        "sigma_d_sham": float(d_b.std(ddof=1)),
        "mean_d_ablation": float(d_a.mean()),
        "mean_d_sham": float(d_b.mean()),
        "provenance": {
            "source": "stagec_runner.py --study calibration (frozen 32x32/100k config)",
            "unit_of_replication": "independent trained RUN (paired across arms by seed)",
            "estimators": {
                "Sigma_Delta": "np.cov(Delta_s, ddof=1); Delta_s = P_s^B - P_s^A",
                "sigma_d": "sample SD (ddof=1) of per-run TV displacement",
            },
            "n_calib_seeds": n,
            "confirmatory": False,
        },
        "limitations": [
            f"n={n} independent runs: a 6x6 covariance has 21 free parameters, so the "
            "covariance estimate is low-precision for small n (use for planning only).",
            "Calibration seeds are DISJOINT from the confirmatory seed allocation.",
            "Thresholds m_TV/delta_a/delta_b are fixed a priori and not tuned to these data.",
        ],
    })
    return out


def to_variability(est):
    """Reduce a calibration estimate to the variability JSON stagec_power.py consumes."""
    return {
        "Sigma_Delta": est["Sigma_Delta"],
        "sigma_d_ablation": est["sigma_d_ablation"],
        "sigma_d_sham": est["sigma_d_sham"],
        "provenance": est.get("provenance", {}),
        "n_calib_seeds": est.get("n_calib_seeds", 0),
        "CONFIRMATORY": False,
    }


if __name__ == "__main__":
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--flavour", default="P_sampled")
    ap.add_argument("--out", default=None, help="write full calibration estimate JSON here")
    ap.add_argument("--variability-out", default=None,
                    help="write the reduced variability JSON for stagec_power.py")
    a = ap.parse_args()
    est = estimate(a.outdir, flavour=a.flavour)
    s = json.dumps(est, indent=2, default=str)
    if a.out:
        with open(a.out, "w") as f:
            f.write(s)
    if a.variability_out and est.get("status") == "ESTIMATED":
        with open(a.variability_out, "w") as f:
            json.dump(to_variability(est), f, indent=2)
    print(s)

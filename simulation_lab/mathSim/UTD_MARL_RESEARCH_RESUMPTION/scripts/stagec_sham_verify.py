"""
stagec_sham_verify.py
=====================

Reproducible verification of the Stage C SHAM construction.

Implements the preregistered gate required by the Stage C execution directive §6 and
closure memo Rev 2 §C, and provides the evidence for the "Sham-construction
verification" deliverable. It does NOT read any confirmatory-arm outcome.

Checks, per sham instance (a sham instance = one deterministic (sham_seed, episode)):
  M1  exact per-field MARGINAL preservation  (sorted value vectors identical), for the
      five jointly-permuted fields A, M, D, B, S;
  M2  exact JOINT preservation across the five fields: a single shared cell permutation
      pi leaves the multiset of 5-tuples {(A,M,D,B,S)}_cells unchanged, hence the full
      joint distribution — and therefore all residual cross-field dependence — is
      provably unchanged; recorded numerically as a row-multiset equality plus the
      max |corr_before - corr_after| across field pairs;
  M3  Moran's I spatial-disruption fraction  D_f = (I_before - I_after)/(I_before - I_null)
      with regime handling (positive / approx-zero / negative autocorrelation), for each
      field whose pre-sham autocorrelation is distinguishable from the permutation null;
      a flat / no-structure field is REPORTED (EXEMPT), never manufactured into a PASS.

Aggregate verdict per the closure memo Rev 2 rule: gate-eligible iff marginals exact on
all fields AND every field is PASS-or-EXEMPT AND at least one field is disrupted.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

from stagec_env import (  # noqa: E402
    GRID, SHAM_FIELD_NAMES, make_env, morans_i, sham_construction_report,
)


def _sorted_rows(M):
    """Lexicographically sort the rows of an (n, k) matrix."""
    M = np.asarray(M, dtype=np.float64)
    return M[np.lexsort(tuple(M.T))]


def _residual_dependence(truth, sham):
    """Max |corr_before - corr_after| over the 5 fields + exact joint-row-multiset check."""
    T = truth.reshape(5, -1).T          # (n, 5)
    S = sham.reshape(5, -1).T           # (n, 5)
    joint_rows_exact = bool(np.array_equal(_sorted_rows(T), _sorted_rows(S)))
    ct = np.corrcoef(T.T)
    cs = np.corrcoef(S.T)
    mask = ~np.eye(5, dtype=bool)
    diff = np.where(mask, np.abs(ct - cs), np.nan)
    finite = diff[np.isfinite(diff)]
    # A zero-variance field (e.g. flat S) makes its correlations undefined (NaN);
    # those entries carry no information and are excluded from the max.
    nan_fields = [SHAM_FIELD_NAMES[i] for i in range(5) if not np.isfinite(ct[i]).all()]
    return {"joint_rows_exact": joint_rows_exact,
            "max_abs_corr_diff": (float(np.max(finite)) if finite.size else float("nan")),
            "nan_corr_fields": nan_fields,
            "corr_before": ct.tolist(), "corr_after": cs.tolist()}


def verify_instance(sham_seed, steps=150, n_perm=500, d_min=0.90):
    env = make_env("S_sham", seed=sham_seed, grid_size=GRID)
    env.reset()
    for _ in range(int(steps)):
        env.step([0, 0])                # deterministic HARVEST drive
    rep = sham_construction_report(env, n_perm=n_perm, d_min=d_min)
    truth = env.field_maps(permuted=False)
    sham = env.field_maps(permuted=True)
    dep = _residual_dependence(truth, sham)
    i_after = {name: (None if np.isnan(morans_i(sham[k])) else float(morans_i(sham[k])))
               for k, name in enumerate(SHAM_FIELD_NAMES)}
    return {"sham_seed": int(sham_seed), "steps": int(steps),
            "gate": rep, "residual_dependence": dep, "I_after": i_after}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=[0, 1, 2])
    ap.add_argument("--steps", type=int, default=150)
    ap.add_argument("--n-perm", type=int, default=500)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    t0 = time.time()
    instances = [verify_instance(s, steps=a.steps, n_perm=a.n_perm) for s in a.seeds]

    # aggregate
    all_marg = all(i["gate"]["marginals_exact_all_fields"] for i in instances)
    all_joint = all(i["residual_dependence"]["joint_rows_exact"] for i in instances)
    eligible = all(i["gate"]["gate_eligible"] for i in instances)
    field_verdicts = {name: sorted({i["gate"]["fields"][name]["verdict"] for i in instances})
                      for name in SHAM_FIELD_NAMES}
    per_field_Df = {name: [i["gate"]["fields"][name].get("D_f") for i in instances]
                    for name in SHAM_FIELD_NAMES}
    out = {
        "label": "SHAM-CONSTRUCTION VERIFICATION (preregistered gate)",
        "grid": list(GRID),
        "steps": a.steps, "n_perm": a.n_perm,
        "instance_seeds": a.seeds,
        "n_instances": len(instances),
        "all_marginals_exact": bool(all_marg),
        "all_joint_preserved_exact": bool(all_joint),
        "gate_eligible_all_instances": bool(eligible),
        "per_field_verdicts": field_verdicts,
        "per_field_Df": per_field_Df,
        "S_field_note": ("structuralResistance (S) is spatially flat at the evaluated "
                         "horizon (zero variance -> Moran's I undefined): it carries no "
                         "spatial structure to disrupt and is EXEMPT, not failed."),
        "instances": instances,
        "elapsed_s": round(time.time() - t0, 2),
    }
    s = json.dumps(out, indent=2, default=str)
    if a.out:
        with open(a.out, "w") as f:
            f.write(s)
    print(s)


if __name__ == "__main__":
    main()

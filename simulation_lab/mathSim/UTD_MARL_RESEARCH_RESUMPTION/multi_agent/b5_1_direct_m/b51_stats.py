"""
multi_agent/b5_1_direct_m/b51_stats.py
======================================
B5.1 statistical analysis implementation (check.txt §8, §9, §10).

Registered endpoints
--------------------
* **R1 — behavioural information exploitation.**  Paired per-seed delta vectors
  `Δ_s(a) = P_Awith(s,a) − P_control(s,a)` over the six receiver actions; primary
  estimator `T_shift = ½·Σ_a |mean_s Δ_s(a)|` (the project's existing TV-based estimator).
  One-sided upper-tail paired sign-flip test of the sharp null.
* **R2 — productive-harvest exploitation (primary).**  Paired per-seed scalar
  `d_s = productive_harvest_Awith(s) − productive_harvest_control(s)`.  One-sided
  upper-tail paired sign-flip test on the mean.

Correct p-value reporting (§9)
------------------------------
For an exhaustive enumeration over `2^N` sign assignments we report the **exact** tail
count and denominator: `k`, `B = 2^N`, `p_exact = k/B`.  We ALSO report the plus-one
Monte-Carlo-style value `(k+1)/(B+1)` **only for transparency**, clearly labelled — it is
NOT the registered p-value.  (This is the discipline the B5 G4/G5 audit finding demanded;
the historical B5 statistics are NOT modified here.)

Experimental unit: the independent trained **run/seed**.  Episodes/steps/cells are never
independent replicates.

Multiple comparison: Holm–Bonferroni over the registered endpoint family {R1, R2} (m = 2),
α = 0.05.  The family is applied **per contrast** (`HOLM_SCOPE`), never pooled across contrasts,
so adding the `A_with` vs `A_m_ablation` / `A_with` vs `C_scramble` contrasts does not widen an
ambiguous shared scope — each contrast passes the family explicitly.

Confirmatory hierarchy (Rev 4, §13)
-----------------------------------
Per-contrast Holm is NOT global family-wise error control.  The confirmatory claims are instead
corrected by a prespecified **fixed-sequence (hierarchical) gatekeeping** procedure over the four
steps C1–C4 (`CONFIRMATORY_SEQUENCE`): each step is a single one-sided exact sign-flip test at the
**full** α, testing **stops** at the first non-confirmed step, and every later step is descriptive
only.  This bounds FWER over {C1–C4} at α while keeping the 6-seed exact-test floor usable.
`fixed_sequence_gatekeeping` implements the procedure; `hierarchical_verdict` maps it to the
registered confirmatory vocabulary.  All other contrasts remain secondary/descriptive.
"""

from __future__ import annotations

import os
import sys
from typing import Dict, List, Optional, Sequence

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from b51_common import (  # noqa: E402
    M_TV, SYNTH_ALPHA, HOLM_FAMILY, HIERARCHY_ALPHA, CONFIRMATORY_SEQUENCE,
)

# Reuse the project's Holm implementation verbatim (read-only import).
import stagec_analysis as SCA  # noqa: E402


# ============================================================================
# basic estimators
# ============================================================================
def tv(p: Sequence[float], q: Sequence[float]) -> float:
    """Total variation distance between two distributions (½·Σ|p−q|)."""
    p = np.asarray(p, dtype=np.float64)
    q = np.asarray(q, dtype=np.float64)
    return 0.5 * float(np.abs(p - q).sum())


def t_shift(deltas) -> float:
    """T_shift = ½ · Σ_a |mean_s Δ_s(a)|  (nonnegative)."""
    return SCA.t_shift(np.asarray(deltas, dtype=np.float64))


def holm(pvals: Dict[str, float], alpha: float = SYNTH_ALPHA) -> Dict[str, dict]:
    """Holm–Bonferroni step-down (delegates to the project's frozen implementation)."""
    return SCA.holm(pvals, alpha=alpha)


# ============================================================================
# exact paired sign-flip enumeration (§9)
# ============================================================================
def _sign_matrix(n: int) -> np.ndarray:
    """All 2^n sign vectors as an (2^n, n) ±1 matrix (exhaustive, n <= 15)."""
    if n > 15:
        raise ValueError("exhaustive enumeration requires n <= 15")
    b = 1 << n
    m = np.arange(b, dtype=np.int64)[:, None]
    bits = ((m >> np.arange(n, dtype=np.int64)[None, :]) & 1).astype(np.float64)
    return bits * 2.0 - 1.0


def signflip_scalar_exact(d: Sequence[float], one_sided_upper: bool = True) -> dict:
    """Exact paired sign-flip test on a scalar per-seed difference vector `d`.

    Statistic = mean_s(sign_s · d_s).  One-sided upper tail (H1: mean > 0).
    Reports the EXACT tail count k, the exact denominator B = 2^N, p_exact = k/B, and the
    plus-one value (k+1)/(B+1) for transparency only.
    """
    d = np.asarray(d, dtype=np.float64).ravel()
    n = d.shape[0]
    if n == 0:
        return {"N": 0, "status": "NO_SEEDS"}
    if n > 15:
        raise ValueError("exhaustive sign-flip requires N <= 15")
    signs = _sign_matrix(n)
    stat_obs = float(d.mean())
    stats_null = (signs @ d) / n
    if one_sided_upper:
        k = int(np.count_nonzero(stats_null >= stat_obs - 1e-12))
    else:
        k = int(np.count_nonzero(stats_null <= stat_obs + 1e-12))
    B = int(signs.shape[0])
    return {
        "N": int(n), "B": B, "k_exact_tail_count": k,
        "stat_obs": stat_obs,
        "p_exact": k / B,                       # REGISTERED p-value (exhaustive)
        "p_plus_one_transparency_only": (k + 1) / (B + 1),
        "min_attainable_p": 1 / B,
        "per_seed_d": [float(x) for x in d.tolist()],
    }


def signflip_tshift_exact(deltas) -> dict:
    """Exact paired sign-flip test with the T_shift estimator on (N, A) delta vectors.

    Null statistic T^ε = ½·Σ_a |mean_s ε_s Δ_s(a)|.  One-sided upper tail.
    """
    d = np.asarray(deltas, dtype=np.float64)
    if d.ndim == 1:
        d = d[None, :]
    n = d.shape[0]
    if n == 0:
        return {"N": 0, "status": "NO_SEEDS"}
    if n > 15:
        raise ValueError("exhaustive sign-flip requires N <= 15")
    signs = _sign_matrix(n)                       # (B, N)
    t_obs = t_shift(d)
    means = np.einsum("bn,na->ba", signs, d) / n  # (B, A)
    t_null = 0.5 * np.abs(means).sum(axis=1)
    k = int(np.count_nonzero(t_null >= t_obs - 1e-12))
    B = int(signs.shape[0])
    return {
        "N": int(n), "B": B, "k_exact_tail_count": k,
        "T_shift": t_obs,
        "p_exact": k / B,
        "p_plus_one_transparency_only": (k + 1) / (B + 1),
        "min_attainable_p": 1 / B,
        "mean_delta": [float(x) for x in d.mean(axis=0).tolist()],
    }


# ============================================================================
# endpoint analysis (R1, R2) + Holm family + tiered verdict
# ============================================================================
def analyze_endpoints(p_with: Sequence[Sequence[float]],
                      p_control: Sequence[Sequence[float]],
                      h_with: Sequence[float],
                      h_control: Sequence[float],
                      *, m_tv: float = M_TV, alpha: float = SYNTH_ALPHA,
                      r2_rel_margin: float = 0.05,
                      family: Sequence[str] = HOLM_FAMILY,
                      recovery_with: Optional[Sequence[float]] = None,
                      recovery_control: Optional[Sequence[float]] = None) -> dict:
    """Full registered endpoint analysis on matched, paired evaluation records.

    ``p_*``    : per-seed receiver action distributions (each length 6), index = seed order.
    ``h_with`` / ``h_control`` : per-seed **productive harvest reward** (recovery excluded).
    ``family`` : the registered multiplicity family this contrast is corrected over.  It must be
                 exactly the two registered endpoints; passing it explicitly (rather than relying
                 on an implicit default) is what keeps each contrast's correction scope
                 unambiguous.
    """
    family = tuple(family)
    if set(family) != {"R1_behaviour", "R2_productive"}:
        raise ValueError("registered endpoint family must be exactly "
                         "{R1_behaviour, R2_productive}")
    p_with = np.asarray(p_with, dtype=np.float64)
    p_control = np.asarray(p_control, dtype=np.float64)
    h_with = np.asarray(h_with, dtype=np.float64)
    h_control = np.asarray(h_control, dtype=np.float64)

    n = len(h_with)
    if n == 0:
        return {"status": "NO_SEEDS"}

    # R1 — behavioural exploitation (T_shift over the six receiver actions)
    deltas = p_with - p_control
    r1 = signflip_tshift_exact(deltas)
    r1["per_seed_TV"] = [tv(p_with[i], p_control[i]) for i in range(n)]
    r1["mean_TV"] = float(np.mean(r1["per_seed_TV"]))
    # §6 R1 semantics — persist per-seed distributions + per-seed delta alongside the
    # aggregate T_shift, so the population-level shift can never be read as per-seed consistency.
    r1["per_seed_action_distribution_with"] = [[float(x) for x in p_with[i]] for i in range(n)]
    r1["per_seed_action_distribution_control"] = [[float(x) for x in p_control[i]] for i in range(n)]
    r1["per_seed_delta"] = [[float(x) for x in deltas[i]] for i in range(n)]
    r1["practical_significant"] = bool(r1["T_shift"] >= m_tv)

    # R2 — productive-harvest exploitation (primary)
    d_h = h_with - h_control
    r2 = signflip_scalar_exact(d_h, one_sided_upper=True)
    ctrl_mean = float(np.mean(h_control))
    r2["mean_harvest_advantage"] = float(np.mean(d_h))
    r2["control_mean_harvest"] = ctrl_mean
    r2["with_mean_harvest"] = float(np.mean(h_with))
    # registered practical margin: advantage must exceed a relative floor of the control
    r2["rel_margin"] = r2_rel_margin
    r2["practical_significant"] = bool(
        np.mean(d_h) > 0.0 and np.mean(d_h) >= r2_rel_margin * max(1e-12, abs(ctrl_mean)))

    # recovery reported SEPARATELY (never folded into R2)
    if recovery_with is not None and recovery_control is not None:
        r2["recovery_with_mean"] = float(np.mean(recovery_with))
        r2["recovery_control_mean"] = float(np.mean(recovery_control))

    # Holm over the registered family
    fam = {"R1_behaviour": r1["p_exact"], "R2_productive": r2["p_exact"]}
    hol = holm(fam, alpha=alpha)

    r1["holm"] = hol["R1_behaviour"]
    r2["holm"] = hol["R2_productive"]
    r1["reject"] = bool(hol["R1_behaviour"]["reject"])
    r2["reject"] = bool(hol["R2_productive"]["reject"])

    # Gate 4 / Gate 5 (individual, never combined)
    gate4 = bool(r1["reject"] and r1["practical_significant"])
    gate5 = bool(r2["reject"] and r2["practical_significant"])

    return {
        "status": "ANALYZED",
        "N": int(n),
        "family": list(family),
        "family_scope": "per_contrast",
        "alpha": alpha,
        "m_TV": m_tv,
        "R1": r1, "R2": r2, "holm": hol,
        "gates": {
            "Gate4_behavioural_exploitation": gate4,
            "Gate5_productive_exploitation": gate5,
        },
        "reported_p_value": "exact k/B (exhaustive); plus-one reported only for transparency",
    }


def tiered_verdict(gates: dict) -> str:
    """Map the individual gates to a single, conservative tiered verdict (§10)."""
    g4 = bool(gates.get("Gate4_behavioural_exploitation"))
    g5 = bool(gates.get("Gate5_productive_exploitation"))
    g6 = bool(gates.get("Gate6_spatial_attribution"))
    if g5 and g6:
        return "COORDINATION SUPPORTED (Gate 5 + Gate 6)"
    if g5 and not g6:
        return "PRODUCTIVE EFFECT, SPATIAL M ATTRIBUTION NOT ESTABLISHED (Gate 5 only)"
    if g4 and not g5:
        return "BEHAVIOURAL RESPONSE WITHOUT PRODUCTIVE EXPLOITATION (Gate 4 only)"
    return "NO EVIDENCE"


# ============================================================================
# Rev 4 §13 — fixed-sequence (hierarchical) gatekeeping over C1–C4
# ============================================================================
def fixed_sequence_gatekeeping(contrasts: Dict[str, dict], *,
                               alpha: float = HIERARCHY_ALPHA,
                               sequence=CONFIRMATORY_SEQUENCE,
                               m_tv: float = M_TV) -> dict:
    """Registered Rev 4 confirmatory hierarchy (§13).

    Each step is a SINGLE one-sided exact sign-flip test at the full ``alpha``.  The sequence is
    prespecified and data-independent, and testing **stops at the first step that is not
    confirmed**; every later step is DESCRIPTIVE ONLY and can never produce a confirmatory PASS.
    This is what bounds FWER over {C1..C4} at ``alpha`` (the fixed-sequence property).

    A step is *confirmed* iff (a) every preceding step was confirmed, (b) its exact one-sided
    ``p_exact <= alpha``, and (c) its registered practical criterion holds — for an R1 step the
    Gate-4 magnitude ``T_shift >= m_tv``; for an R2 step the registered productive margin.  The
    practical criterion is a fixed, data-independent magnitude test, so ANDing it does not affect
    FWER control.

    ``contrasts`` maps a contrast tag to its ``analyze_endpoints`` result.  Only C1–C4 receive
    FWER control; per-contrast Holm is never described as global multiplicity control.
    """
    steps: List[dict] = []
    by: Dict[str, dict] = {}
    proceed = True
    stop_step: Optional[str] = None
    for step, hyp, ctag, ep in sequence:
        cres = contrasts.get(ctag) or {}
        analyzed = bool(cres.get("status") == "ANALYZED")
        endp = cres.get(ep) or {}
        p_exact = endp.get("p_exact")
        stat_reject = bool(p_exact is not None and float(p_exact) <= alpha)
        practical_ok = bool(endp.get("practical_significant"))
        practical_criterion = (f"T_shift >= m_TV ({m_tv})" if ep == "R1"
                               else "productive margin (R2 practical)")
        tested = bool(proceed and analyzed)      # a step is only tested after all prior PASS
        confirmed = bool(tested and stat_reject and practical_ok)
        rec = {
            "step": step, "hypothesis": hyp, "contrast": ctag, "endpoint": ep,
            "tested": tested, "analyzed": analyzed,
            "p_exact": p_exact, "alpha": alpha,
            "min_attainable_p": endp.get("min_attainable_p"),
            "statistical_reject": bool(tested and stat_reject),
            "practical_criterion": practical_criterion,
            "practical_ok": practical_ok,         # observed value (descriptive if not tested)
            "confirmed": confirmed,
        }
        steps.append(rec)
        by[step] = rec
        if proceed and not confirmed:
            proceed = False
            if stop_step is None:
                stop_step = step
    c1_contrast = (sequence[0][2] if sequence else None)
    return {
        "procedure": "fixed_sequence_gatekeeping",
        "reference": "Rev 4 §13",
        "alpha": alpha,
        "family": [s[0] for s in sequence],
        "steps": steps,
        "stop_step": stop_step,
        "n_confirmed": int(sum(1 for s in steps if s["confirmed"])),
        "assessable": bool((contrasts.get(c1_contrast) or {}).get("status") == "ANALYZED"),
        "primary_confirmed": bool(by.get("C1", {}).get("confirmed", False)),
        "m_specific_productive": bool(by.get("C1", {}).get("confirmed", False)),
        "m_specific_behavioural": bool(by.get("C2", {}).get("confirmed", False)),
        "spatial_M_productive": bool(by.get("C3", {}).get("confirmed", False)),
        "spatial_M_behavioural": bool(by.get("C4", {}).get("confirmed", False)),
        "descriptive_only": [s["step"] for s in steps if not s["tested"]],
        "fwer_scope": "confirmatory family {C1..C4} only; all other contrasts are descriptive",
        "fwer_control": "fixed-sequence gatekeeping (order prespecified, data-independent)",
        "global_holm": False,
    }


def hierarchical_verdict(gates: dict, hierarchy: dict) -> str:
    """Confirmatory verdict from the Rev 4 §13 hierarchy, in the registered vocabulary.

    Distinguishes whether the confirmatory family established M-specific **productive**
    exploitation and/or **spatial-M** attribution.  A step that was descriptive only is never
    upgraded into a positive or negative confirmatory conclusion.
    """
    if not hierarchy.get("assessable", True):
        return "INCONCLUSIVE"
    c1 = bool(hierarchy.get("m_specific_productive"))
    c3 = bool(hierarchy.get("spatial_M_productive"))
    c4 = bool(hierarchy.get("spatial_M_behavioural"))
    g6 = bool(gates.get("Gate6_spatial_attribution"))
    g4 = bool(gates.get("Gate4_behavioural_exploitation"))
    if c1 and (c3 or c4) and g6:
        return "COORDINATION SUPPORTED"
    if c1:
        return "PRODUCTIVE EFFECT — ATTRIBUTION NOT ESTABLISHED"
    if g4:
        return "BEHAVIOURAL RESPONSE ONLY"
    return "NO EVIDENCE"


if __name__ == "__main__":
    import json
    rng = np.random.default_rng(0)
    p_a = rng.dirichlet(np.ones(6), size=6)
    p_b = p_a + 0.02 * rng.standard_normal((6, 6))
    p_b = np.clip(p_b, 0, None)
    p_b /= p_b.sum(axis=1, keepdims=True)
    rep = analyze_endpoints(p_a, p_b, rng.normal(1.0, 0.1, 6), rng.normal(0.8, 0.1, 6))
    print(json.dumps(rep, indent=2, default=str))

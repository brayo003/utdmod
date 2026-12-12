"""
multi_agent/b5_1_direct_m/b51_preflight.py
==========================================
B5.1 **Stage I preflight / readiness** validation (bounded probes ONLY).

This script does NOT run receiver training and does NOT run the confirmatory campaign.  It
verifies that everything the registered B5.1 design depends on is wired correctly, then writes
a machine-readable readiness artifact plus the protected-hash manifest.

It is the B5.1 analogue of `multi_agent/ma_b5_preflight.py` (which covered the original B5), and
it deliberately re-uses the same integrity discipline.

Checks
------
  PF1  frozen-source integrity   — the 7 frozen sources match the hashes recorded in
                                   `multi_agent/stage_b5_campaign_preflight.json`.
  PF2  receiver-checkpoint integ. — the 12 Rev 3.2 receiver checkpoints match their records.
  PF3  Gate-2 checkpoint integ.   — the frozen Gate-2 checkpoint hash is unchanged.
  PF4  protected B5 modules/artif. — the additive B5 modules and the frozen B5 campaign records
                                   exist and are hashed into the manifest.
  PF5  observation-adapter unit   — M-channel selector and layout match the live 32-D tensor.
  PF6  statistics unit            — exact paired sign-flip enumeration + T_shift + Holm family
                                   behave as specified (§8/§9), and the Rev 4 §13 fixed-sequence
                                   gatekeeping (sequential / conditional / alpha / verdict logic)
                                   is verified on synthetic contrasts.
  PF7  train/eval wiring          — `b51_train` and `b51_eval` import, arms/conditions are the
                                   registered ones, the Rev 4 §13 confirmatory hierarchy is
                                   registered and wired, seeds are disjoint from B5, and NO
                                   training artifact exists (Stage II has not run).
  PF8  §5 positive control        — `b51_probe` (selection / observability / scramble).
  PF9  Gate 0 fidelity            — `b51_fidelity` (subclass bit-identity, scramble obs-only).
  PF10 protected manifest written — `b51_protected_manifest.json` (before/after anchor).
  PF11 stage boundary             — no training/eval artifact was produced by this run.

READ-ONLY w.r.t. every frozen source.  Writes `b51_preflight.json` and
`b51_protected_manifest.json` under `multi_agent/b5_1_direct_m/`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from b51_common import (  # noqa: E402
    _MA, STEPS, OBS_DIM, N_ACTIONS, CENTER, RECEIVER_START,
    TRAIN_SEEDS, EVAL_SEEDS, OPPORTUNITY, W2,
    M_TV, SYNTH_ALPHA, HOLM_FAMILY, HOLM_SCOPE,
    CONFIRMATORY_CONTRASTS, SECONDARY_CONTRASTS,
    HIERARCHY_ALPHA, CONFIRMATORY_SEQUENCE,
    protected_hash_manifest, sha256_file, write_json_atomic, read_json,
)
import b51_obs_adapter as OA  # noqa: E402
import b51_stats as ST  # noqa: E402
import b51_fidelity as FID  # noqa: E402
import b51_probe as PROBE  # noqa: E402
import b51_sender as SND  # noqa: E402
import ma_runner as R  # noqa: E402
import stage2b_b_ppo as F  # noqa: E402

REPORT_JSON = os.path.join(_HERE, "b51_preflight.json")
MANIFEST_JSON = os.path.join(_HERE, "b51_protected_manifest.json")
B5_CAMPAIGN_PREFLIGHT = os.path.join(_MA, "stage_b5_campaign_preflight.json")
B5_PREFLIGHT = os.path.join(_MA, "stage_b5_preflight.json")

# Frozen Gate-2 checkpoint (established record: stage_b5_preflight.json P8 frozen_sha256).
EXPECTED_GATE2_SHA = "8760b4ff041ea0da0a5c80375575ad2a2f209723a9c92e30be7a7c75663261be"
GATE2_CKPT = os.path.join(_MA, "..", "diagnostics", "stage2b_d_gate2_runs",
                         "armA_seed0", "latest.ckpt.pt")

# B5 seed domains that B5.1 must NOT reuse (preregistration §9 "registered seed sets").
B5_TRAIN_SEEDS = set(range(500, 506))
B5_EVAL_SEEDS = set(range(1000, 1006))


# ============================================================================
# PF1 — frozen-source integrity (vs the established record)
# ============================================================================
def pf1_frozen_source_integrity() -> dict:
    rec = read_json(B5_CAMPAIGN_PREFLIGHT) or {}
    expected = (((rec.get("sections") or {}).get("PF1_frozen_integrity") or {}).get("expected")) or {}
    manifest = protected_hash_manifest()["frozen_sources"]
    files, changed = {}, {}
    for name, path in {k: v["path"] for k, v in manifest.items()}.items():
        sha = sha256_file(path)
        exp = expected.get(name)
        files[name] = {"sha256": sha, "expected": exp,
                       "match": bool(exp is not None and sha == exp)}
        if exp is not None and sha != exp:
            changed[name] = {"got": sha, "expected": exp}
    ok = bool(files) and all(v["match"] for v in files.values())
    return {"files": files, "changed": changed, "n_expected": len(expected),
            "source_record": os.path.relpath(B5_CAMPAIGN_PREFLIGHT, _HERE),
            "all_match": ok, "pass": ok}


# ============================================================================
# PF2 — receiver-checkpoint integrity (vs the established record)
# ============================================================================
def pf2_receiver_checkpoint_integrity() -> dict:
    rec = read_json(B5_CAMPAIGN_PREFLIGHT) or {}
    sect = ((rec.get("sections") or {}).get("PF2_receiver_integrity") or {})
    recorded = sect.get("files") or {}
    files = {}
    for name, info in recorded.items():
        path = info.get("path")
        exp = info.get("expected")
        sha = sha256_file(path)
        files[name] = {"sha256": sha, "expected": exp, "match": bool(sha == exp)}
    ok = bool(files) and all(v["match"] for v in files.values())
    return {"files": files, "n": len(files), "source_record": os.path.relpath(B5_CAMPAIGN_PREFLIGHT, _HERE),
            "all_match": ok, "pass": ok}


# ============================================================================
# PF3 — Gate-2 checkpoint integrity
# ============================================================================
def pf3_gate2_checkpoint_integrity() -> dict:
    sha = sha256_file(GATE2_CKPT)
    return {"path": GATE2_CKPT, "sha256": sha, "expected": EXPECTED_GATE2_SHA,
            "match": bool(sha == EXPECTED_GATE2_SHA), "pass": bool(sha == EXPECTED_GATE2_SHA)}


# ============================================================================
# PF4 — protected B5 modules + artifacts (hashed into the manifest)
# ============================================================================
def pf4_protected_b5() -> dict:
    man = protected_hash_manifest()
    mods = {k: v["exists"] for k, v in man["b5_modules"].items()}
    arts = {k: v["exists"] for k, v in man["b5_artifacts"].items()}
    ok = bool(mods) and all(mods.values()) and bool(arts) and all(arts.values())
    return {"modules_present": mods, "artifacts_present": arts,
            "modules": man["b5_modules"], "artifacts": man["b5_artifacts"],
            "all_present": ok, "pass": ok}


# ============================================================================
# PF5 — observation-adapter unit checks
# ============================================================================
def pf5_obs_adapter_unit() -> dict:
    lay = OA.obs_layout()
    v = np.arange(OBS_DIM, dtype=np.float64)
    sel = OA.obs_M_channel(v)
    ok_sel = bool(list(sel) == [float(i) for i in OA.M_OBS_INDICES])
    ok_lay = bool(lay["obs_dim"] == OBS_DIM and lay["sender_state_present"] is False
                  and tuple(lay["M_global_indices"]) == tuple(OA.M_OBS_INDICES))
    return {"M_select_ok": ok_sel, "M_values": [float(x) for x in sel.tolist()],
            "layout_ok": ok_lay, "layout": lay, "pass": bool(ok_sel and ok_lay)}


# ============================================================================
# PF6 — statistics unit checks (exact enumeration)
# ============================================================================
def pf6_stats_unit() -> dict:
    out = {"pass": False}
    # (a) sign matrix
    S = ST._sign_matrix(3)
    ok_shape = bool(S.shape == (8, 3))
    ok_pm1 = bool(set(np.unique(S).tolist()) <= {-1.0, 1.0})
    # (b) all-positive scalar difference -> p_exact == 1/2^n (min attainable)
    d = np.array([0.4, 0.3, 0.5], dtype=np.float64)
    r = ST.signflip_scalar_exact(d, one_sided_upper=True)
    ok_min = bool(abs(r["p_exact"] - 1.0 / 8.0) < 1e-12 and r["k_exact_tail_count"] == 1)
    # (c) symmetric (mean~0) difference -> large p (non-significant)
    d0 = np.array([0.2, -0.2, 0.15, -0.15, 0.1, -0.1], dtype=np.float64)
    r0 = ST.signflip_scalar_exact(d0, one_sided_upper=True)
    ok_ns = bool(r0["p_exact"] > 0.5)
    # (d) T_shift estimator + exact tail on delta vectors
    dd = np.array([[0.3, -0.1, 0.2, 0.0, -0.05, 0.1],
                   [0.25, -0.05, 0.15, 0.0, -0.02, 0.08],
                   [0.35, -0.12, 0.22, 0.0, -0.06, 0.12],
                   [0.28, -0.08, 0.18, 0.0, -0.04, 0.09]], dtype=np.float64)
    rt = ST.signflip_tshift_exact(dd)
    ok_ts = bool(rt["T_shift"] > 0.0 and rt["p_exact"] <= 1.0 and rt["B"] == 16)
    # (e) analyze_endpoints / Holm family (synthetic)
    rng = np.random.default_rng(0)
    p_a = rng.dirichlet(np.ones(6), size=6)
    p_b = np.clip(p_a + 0.03 * rng.standard_normal((6, 6)), 0, None)
    p_b /= p_b.sum(axis=1, keepdims=True)
    rep = ST.analyze_endpoints(p_a, p_b, rng.normal(1.1, 0.05, 6), rng.normal(0.9, 0.05, 6))
    ok_an = bool(rep["status"] == "ANALYZED" and "R1" in rep and "R2" in rep
                 and "holm" in rep and rep["family"] == list(HOLM_FAMILY))
    # (f) Rev 4 §13 — fixed-sequence gatekeeping on synthetic contrasts: sequential execution,
    #     conditional testing, alpha handling, and verdict logic.
    def _sc(p_r1, p_r2, ts, adv, ctrl=1.0, margin=0.05):
        return {"status": "ANALYZED",
                "R1": {"p_exact": p_r1, "min_attainable_p": 1 / 64, "T_shift": ts,
                       "practical_significant": bool(ts >= M_TV)},
                "R2": {"p_exact": p_r2, "min_attainable_p": 1 / 64,
                       "mean_harvest_advantage": adv, "control_mean_harvest": ctrl,
                       "practical_significant": bool(adv > 0 and adv >= margin * max(1e-12, abs(ctrl)))}}

    minp = 1.0 / 64.0
    h_all = ST.fixed_sequence_gatekeeping({"R_Awith_vs_mablation": _sc(minp, minp, 0.2, 0.5),
                                           "R_Awith_vs_Cscramble": _sc(minp, minp, 0.2, 0.5)})
    ok_hier_seq = bool(h_all["n_confirmed"] == 4 and h_all["stop_step"] is None
                       and all(s["confirmed"] and s["tested"] for s in h_all["steps"])
                       and h_all["family"] == ["C1", "C2", "C3", "C4"])
    # stop rule — C1 not rejected -> C2-C4 descriptive only (never confirmatory)
    h_stop = ST.fixed_sequence_gatekeeping({"R_Awith_vs_mablation": _sc(minp, 0.5, 0.2, 0.5),
                                            "R_Awith_vs_Cscramble": _sc(minp, minp, 0.2, 0.5)})
    ok_hier_stop = bool(h_stop["n_confirmed"] == 0 and h_stop["stop_step"] == "C1"
                        and h_stop["descriptive_only"] == ["C2", "C3", "C4"]
                        and not h_stop["m_specific_behavioural"]
                        and not h_stop["spatial_M_productive"])
    # conditional testing — C1 confirmed, C2 fails -> C3/C4 descriptive only
    h_c2 = ST.fixed_sequence_gatekeeping({"R_Awith_vs_mablation": _sc(0.5, minp, 0.2, 0.5),
                                          "R_Awith_vs_Cscramble": _sc(minp, minp, 0.2, 0.5)})
    ok_hier_cond = bool(h_c2["n_confirmed"] == 1 and h_c2["stop_step"] == "C2"
                        and h_c2["m_specific_productive"] and not h_c2["spatial_M_productive"]
                        and h_c2["descriptive_only"] == ["C3", "C4"])
    # alpha handling — single test at the FULL alpha: p == alpha passes, p > alpha fails
    ok_hier_alpha = bool(ST.fixed_sequence_gatekeeping(
        {"R_Awith_vs_mablation": _sc(minp, 0.05, 0.2, 0.5)})["m_specific_productive"]
        and not ST.fixed_sequence_gatekeeping(
            {"R_Awith_vs_mablation": _sc(minp, 0.06, 0.2, 0.5)})["m_specific_productive"])
    # verdict logic
    v_coord = ST.hierarchical_verdict({"Gate6_spatial_attribution": True,
                                       "Gate4_behavioural_exploitation": True}, h_all)
    v_prod = ST.hierarchical_verdict({"Gate6_spatial_attribution": False,
                                      "Gate4_behavioural_exploitation": True},
                                     ST.fixed_sequence_gatekeeping(
                                         {"R_Awith_vs_mablation": _sc(0.5, minp, 0.2, 0.5)}))
    v_beh = ST.hierarchical_verdict({"Gate4_behavioural_exploitation": True}, h_stop)
    v_none = ST.hierarchical_verdict({}, h_stop)
    v_inc = ST.hierarchical_verdict({}, {"assessable": False})
    ok_hier_verdict = bool(v_coord == "COORDINATION SUPPORTED"
                           and v_prod.startswith("PRODUCTIVE EFFECT")
                           and v_beh == "BEHAVIOURAL RESPONSE ONLY"
                           and v_none == "NO EVIDENCE" and v_inc == "INCONCLUSIVE")
    ok_hier = bool(ok_hier_seq and ok_hier_stop and ok_hier_cond and ok_hier_alpha and ok_hier_verdict)

    out.update({"sign_matrix_shape_ok": ok_shape, "sign_matrix_pm1_ok": ok_pm1,
                "all_positive_p_min_ok": ok_min, "symmetric_p_large_ok": ok_ns,
                "tshift_exact_ok": ok_ts, "analyze_endpoints_ok": ok_an,
                "hierarchy_ok": ok_hier,
                "hierarchy_checks": {
                    "sequential_all_pass": ok_hier_seq, "stop_rule": ok_hier_stop,
                    "conditional_testing": ok_hier_cond, "alpha_handling": ok_hier_alpha,
                    "verdict_logic": ok_hier_verdict,
                    "verdicts": {"coordinated": v_coord, "productive_only": v_prod,
                                 "behavioural_only": v_beh, "none": v_none,
                                 "inconclusive": v_inc}},
                "samples": {"all_positive": r, "symmetric": r0, "tshift": {
                    "T_shift": rt["T_shift"], "p_exact": rt["p_exact"], "B": rt["B"],
                    "k": rt["k_exact_tail_count"]}}})
    out["pass"] = bool(ok_shape and ok_pm1 and ok_min and ok_ns and ok_ts and ok_an and ok_hier)
    return out


# ============================================================================
# PF7 — train/eval wiring (no training performed)
# ============================================================================
def pf7_train_eval_wiring() -> dict:
    import b51_train as TR  # noqa: E402
    import b51_eval as EV  # noqa: E402

    ok_arms = bool(TR.ARMS == {"A": "full", "B": "resource_only"})
    # Rev 2 §6 — the COMPLETE registered condition set (incl. A_m_ablation, the M-specific
    # evaluation condition required by §2.1/§7.1).
    expected_conds = {"A_with", "A_without", "A_no_sender", "A_m_ablation", "C_scramble",
                      "C_coupling_shuffle", "B_private", "B_with", "B_without"}
    ok_conds = bool(set(EV.EVAL_RUNS) == expected_conds)
    # Rev 2 §6/§7.1 — the multiplicity plan: every registered contrast condition must be a real
    # eval condition, the correction scope must be the explicit per-contrast family, and the
    # M-specific (A-vs-m_ablation) and spatial-M (A-vs-C) contrasts must be registered.
    roster_conds = {c for v in CONFIRMATORY_CONTRASTS.values() for c in v[:2]}
    roster_conds |= {c for v in SECONDARY_CONTRASTS.values() for c in v[:2]}
    ok_roster = bool(roster_conds <= set(EV.EVAL_RUNS)
                     and HOLM_SCOPE == "per_contrast"
                     and CONFIRMATORY_CONTRASTS.get("R_Awith_vs_mablation", (None,))[0] == "A_with"
                     and CONFIRMATORY_CONTRASTS.get("R_Awith_vs_Cscramble", (None,))[0] == "A_with")
    # Rev 4 §13 — the registered confirmatory hierarchy must be EXACTLY the C1–C4 mapping in the
    # spec, at the registered alpha, and actually wired into b51_stats / b51_eval.
    ok_hierarchy = bool(
        tuple(CONFIRMATORY_SEQUENCE) == (
            ("C1", "M_specific_productive",  "R_Awith_vs_mablation", "R2"),
            ("C2", "M_specific_behavioural", "R_Awith_vs_mablation", "R1"),
            ("C3", "spatial_M_productive",   "R_Awith_vs_Cscramble", "R2"),
            ("C4", "spatial_M_behavioural",  "R_Awith_vs_Cscramble", "R1"))
        and HIERARCHY_ALPHA == SYNTH_ALPHA
        and hasattr(ST, "fixed_sequence_gatekeeping")
        and hasattr(ST, "hierarchical_verdict")
        and hasattr(EV, "analyze"))
    ok_seeds = bool(set(TRAIN_SEEDS).isdisjoint(B5_TRAIN_SEEDS)
                    and set(EVAL_SEEDS).isdisjoint(B5_EVAL_SEEDS)
                    and set(TRAIN_SEEDS).isdisjoint(B5_TRAIN_SEEDS | B5_EVAL_SEEDS)
                    and set(EVAL_SEEDS).isdisjoint(B5_TRAIN_SEEDS | B5_EVAL_SEEDS))
    train_dir = TR.OUTDIR_DEFAULT
    n_ckpts = 0
    if os.path.isdir(train_dir):
        n_ckpts = len([f for f in os.listdir(train_dir) if f.endswith(".pt")])
    ok_no_train = bool(n_ckpts == 0)
    # sender config consistency
    ok_sender = bool(SND.SENDER_ROLE == 0 and SND.RECEIVER_ROLE == 1
                     and len(OPPORTUNITY) == 9 and W2["kappa_cap"] == 0.5)
    out = {"arms_ok": ok_arms, "conditions_ok": ok_conds, "eval_conditions": sorted(EV.EVAL_RUNS),
           "contrast_roster_ok": ok_roster,
           "confirmatory_contrasts": list(CONFIRMATORY_CONTRASTS),
           "holm_family": list(HOLM_FAMILY), "holm_scope": HOLM_SCOPE,
           "hierarchy_ok": ok_hierarchy,
           "hierarchy_alpha": HIERARCHY_ALPHA,
           "confirmatory_sequence": [list(s) for s in CONFIRMATORY_SEQUENCE],
           "seeds_disjoint_from_b5": ok_seeds,
           "train_seeds": list(TRAIN_SEEDS), "eval_seeds": list(EVAL_SEEDS),
           "no_training_artifacts": ok_no_train, "n_train_checkpoints_found": n_ckpts,
           "sender_config_ok": ok_sender, "train_outdir": train_dir,
           "m_TV": M_TV, "alpha": SYNTH_ALPHA}
    out["pass"] = bool(ok_arms and ok_conds and ok_roster and ok_hierarchy and ok_seeds
                       and ok_no_train and ok_sender)
    return out


# ============================================================================
# PF11 — stage boundary: nothing trained / evaluated by this run
# ============================================================================
def pf11_stage_boundary(n_ckpts_before: int) -> dict:
    import b51_train as TR  # noqa: E402
    d = TR.OUTDIR_DEFAULT
    n = len([f for f in os.listdir(d) if f.endswith(".pt")]) if os.path.isdir(d) else 0
    ok = bool(n == n_ckpts_before and n == 0)
    return {"train_checkpoints_before": n_ckpts_before, "train_checkpoints_after": n,
            "no_training_performed": ok, "pass": ok}


# ============================================================================
# MAIN
# ============================================================================
def _section_pass(v) -> bool:
    """A section passes if it exposes `pass` (PF1…PF11) or `all_pass` (probe/fidelity)."""
    if not isinstance(v, dict):
        return False
    if "pass" in v:
        return bool(v["pass"])
    if "all_pass" in v:
        return bool(v["all_pass"])
    return False


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description="B5.1 Stage I preflight (bounded; no campaign)")
    ap.add_argument("--skip-heavy", action="store_true",
                    help="skip the §5 probe and Gate-0 fidelity sections (fast integrity only)")
    ap.add_argument("--probe-seed", type=int, default=0)
    args = ap.parse_args(argv)

    t0 = time.time()
    rec = R.configure_runtime()
    report = {
        "deliverable": "B5.1 Stage I preflight / readiness (bounded probes only; no campaign)",
        "backend": rec.get("backend"), "activation_utc": rec.get("activated_utc"),
        "snapshot_hash": None,
        "registered_params": {
            "w2": dict(W2), "obs_dim": OBS_DIM, "n_actions": N_ACTIONS, "steps": STEPS,
            "train_seeds": list(TRAIN_SEEDS), "eval_seeds": list(EVAL_SEEDS),
            "m_TV": M_TV, "alpha": SYNTH_ALPHA, "holm_family": list(HOLM_FAMILY),
            "center": list(CENTER), "receiver_start": list(RECEIVER_START),
        },
        "sections": {}, "errors": {},
    }

    # fast checks
    fast = (("PF1_frozen_source_integrity", pf1_frozen_source_integrity),
            ("PF2_receiver_checkpoint_integrity", pf2_receiver_checkpoint_integrity),
            ("PF3_gate2_checkpoint_integrity", pf3_gate2_checkpoint_integrity),
            ("PF4_protected_b5", pf4_protected_b5),
            ("PF5_obs_adapter_unit", pf5_obs_adapter_unit),
            ("PF6_stats_unit", pf6_stats_unit),
            ("PF7_train_eval_wiring", pf7_train_eval_wiring))
    for name, fn in fast:
        try:
            report["sections"][name] = fn()
        except Exception:
            report["sections"][name] = None
            report["errors"][name] = traceback.format_exc()

    n_ckpts_before = (report["sections"].get("PF7_train_eval_wiring") or {}).get(
        "n_train_checkpoints_found", 0)

    # heavy checks (bounded probes)
    if not args.skip_heavy:
        try:
            _, snap_h = F.build_snapshot()
            report["snapshot_hash"] = snap_h
            report["sections"]["PF8_positive_control"] = PROBE.run_positive_control(seed=args.probe_seed)
        except Exception:
            report["sections"]["PF8_positive_control"] = None
            report["errors"]["PF8_positive_control"] = traceback.format_exc()
        try:
            report["sections"]["PF9_fidelity_gate0"] = FID.run_all()
        except Exception:
            report["sections"]["PF9_fidelity_gate0"] = None
            report["errors"]["PF9_fidelity_gate0"] = traceback.format_exc()

    # manifest (before/after anchor) + stage boundary
    try:
        man = protected_hash_manifest()
        write_json_atomic(MANIFEST_JSON, {
            "deliverable": "B5.1 protected-hash manifest (Stage I anchor)",
            "protected_sources": man["frozen_sources"],
            "b5_modules": man["b5_modules"],
            "b5_artifacts": man["b5_artifacts"],
            "gate2_checkpoint": {"path": GATE2_CKPT, "sha256": sha256_file(GATE2_CKPT),
                                 "expected": EXPECTED_GATE2_SHA},
        })
        report["sections"]["PF10_manifest_written"] = {
            "path": MANIFEST_JSON, "exists": os.path.exists(MANIFEST_JSON), "pass": True}
    except Exception:
        report["sections"]["PF10_manifest_written"] = None
        report["errors"]["PF10_manifest_written"] = traceback.format_exc()

    report["sections"]["PF11_stage_boundary"] = pf11_stage_boundary(n_ckpts_before)

    section_names = [n for n, _ in fast] + [
        "PF8_positive_control", "PF9_fidelity_gate0", "PF10_manifest_written",
        "PF11_stage_boundary"]
    if args.skip_heavy:
        section_names = [n for n in section_names
                         if n not in ("PF8_positive_control", "PF9_fidelity_gate0")]
    report["all_pass"] = bool(
        not report["errors"] and
        all(_section_pass(report["sections"].get(n)) for n in section_names))
    report["wall_seconds"] = round(time.time() - t0, 2)
    report["checked_sections"] = section_names

    write_json_atomic(REPORT_JSON, report)

    print("=" * 78)
    print("B5.1 Stage I preflight / readiness (no campaign)")
    print("=" * 78)
    for n in section_names:
        v = report["sections"].get(n)
        print(f"[{n}] pass={None if v is None else _section_pass(v)}")
    if report["errors"]:
        print("ERRORS:")
        for k, v in report["errors"].items():
            print(f"  {k}: {v.splitlines()[-1]}")
    print("-" * 78)
    print(f"[all_pass] {report['all_pass']}")
    print(f"wall={report['wall_seconds']}s -> {REPORT_JSON}")
    return report


if __name__ == "__main__":
    main()

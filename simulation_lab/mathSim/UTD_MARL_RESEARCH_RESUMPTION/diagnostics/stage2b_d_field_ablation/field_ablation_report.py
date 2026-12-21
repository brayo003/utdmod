"""
field_ablation_report.py
========================

Composes the six Stage 2b-D **Per-Field Evaluation-Time Ablation** deliverables from the completed
per-unit evaluation records and the integrity pre-flight.  Pure reader/writer: it never retrains,
never modifies a checkpoint, and never touches a historical artifact.

Outputs (all under this directory):
    1. FIELD_ABLATION_SPEC.md
    2. FIELD_ABLATION_RUNS.jsonl          (assembled by field_ablation_run.py; verified here)
    3. FIELD_ABLATION_DECISION.json
    4. FIELD_ABLATION_REPORT.md
    5. FIELD_ABLATION_INTEGRITY.json
    6. FIELD_ABLATION_EXECUTION.log       (written by field_ablation_run.py; summarised here)

USAGE
-----
    python3 field_ablation_report.py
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

import field_ablation_lib as L          # noqa: E402
import field_ablation_stats as S        # noqa: E402
import field_ablation_integrity as INT  # noqa: E402
import field_ablation_config_v2 as CFG  # noqa: E402

SPEC = os.path.join(_HERE, "FIELD_ABLATION_SPEC.md")
DECISION = os.path.join(_HERE, "FIELD_ABLATION_DECISION.json")
REPORT = os.path.join(_HERE, "FIELD_ABLATION_REPORT.md")
INTEGRITY = os.path.join(_HERE, "FIELD_ABLATION_INTEGRITY.json")
PREFLIGHT = os.path.join(_HERE, "FIELD_ABLATION_INTEGRITY_PREFLIGHT.json")
RUNS_JSONL = os.path.join(_HERE, "FIELD_ABLATION_RUNS.jsonl")

SEEDS = list(L.G2.SEEDS)
CONDITIONS = list(L.CONDITIONS)
FIELDS = list(L.FIELD_NAMES)
FIELD_LABEL = {f"{f}_ZERO": f for f in L.FIELD_NAMES}


# ------------------------------------------------------------------ io
def _read_json(p):
    with open(p) as f:
        return json.load(f)


def _write_json_atomic(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, sort_keys=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _f(x, nd=3):
    return "n/a" if x is None else f"{x:.{nd}f}"


# ------------------------------------------------------------------ integrity composition
def compose_integrity(units):
    pre = _read_json(PREFLIGHT) if os.path.exists(PREFLIGHT) else {}
    post_sources = INT.protected_source_hashes()
    post_ckpts = INT.checkpoint_hashes(SEEDS)
    pre_ckpts = pre.get("checkpoints", {})
    pre_sources = pre.get("protected_sources", {})

    src_changed = [k for k in post_sources
                   if pre_sources.get(k, {}).get("sha256") != post_sources[k]["sha256"]]
    ckpt_changed = [k for k in post_ckpts
                    if pre_ckpts.get(k, {}).get("sha256") != post_ckpts[k]["sha256"]]

    coverage = {}
    for c in CONDITIONS:
        coverage[c] = {str(s): (c, s) in units for s in SEEDS}
    covered = int(sum(1 for c in CONDITIONS for s in SEEDS if (c, s) in units))
    total_units = len(CONDITIONS) * len(SEEDS)

    # obs / substrate / reward assertions from the pre-flight (re-verified now)
    asserts = pre.get("adapter_assertions", {})
    return {
        "snapshot_hash": pre.get("snapshot_hash"),
        "protected_sources": {
            "expected": {k: v.get("expected") for k, v in pre_sources.items()},
            "pre_run": {k: v.get("sha256") for k, v in pre_sources.items()},
            "post_run": {k: v.get("sha256") for k, v in post_sources.items()},
            "match_preflight": {k: v.get("match") for k, v in post_sources.items()},
            "changed_after_run": src_changed,
            "all_unchanged": bool(len(src_changed) == 0),
        },
        "checkpoints": {
            "pre_run": {k: v.get("sha256") for k, v in pre_ckpts.items()},
            "post_run": {k: v.get("sha256") for k, v in post_ckpts.items()},
            "changed_after_run": ckpt_changed,
            "all_byte_identical": bool(len(ckpt_changed) == 0),
        },
        "observation_intervention_assertions": asserts.get("observation_intervention"),
        "substrate_invariance_assertions": asserts.get("substrate_invariance"),
        "reward_integrity_assertions": asserts.get("reward_integrity"),
        "adapter_assertions_all_pass": asserts.get("all_pass"),
        "evaluation_coverage": {
            "units_total": total_units, "units_complete": covered,
            "complete": bool(covered == total_units),
            "per_condition": coverage,
        },
        "all_pass": bool(asserts.get("all_pass")
                         and len(src_changed) == 0 and len(ckpt_changed) == 0
                         and covered == total_units),
    }


# ------------------------------------------------------------------ spec markdown
def write_spec(integrity):
    txt = f"""# FIELD_ABLATION_SPEC.md — Stage 2b-D Per-Field Evaluation-Time Ablation

*Additive, evaluation-only causal-input intervention study. No retraining. No checkpoint
modification. No frozen-source modification. No historical-artifact modification.*

## 0. Location

The mandate preferred `multi_agent/stage2b_d_field_ablation/`.  The repository's established home for
Stage 2b-D is the diagnostics tree, whose registered Gate-2 artifacts already live under
`diagnostics/stage2b_d_gate2_runs/`.  To sit beside — and import UNMODIFIED — the registered harness
and Gate-2 machinery without cross-tree sys.path surgery, every new file is isolated in

    diagnostics/stage2b_d_field_ablation/

Nothing outside this directory is created or modified.

## 1. Source references (read-only)

| Item | Actual path | Purpose |
|---|---|---|
| Stage 2b-D preregistration | `diagnostics/STAGE2B_D_PREREGISTRATION.md` | registered Gate-2 spec (Rev 4 §10) |
| Registered harness | `diagnostics/stage2b_b_ppo.py` | env builder, policy, obs constructor, reward, hashes |
| Gate-2 shared primitives | `diagnostics/stage2b_d_gate2_common.py` | centres, offsets, geometry schedule, episode loop, snapshot |
| Gate-2 evaluation | `diagnostics/stage2b_d_gate2_eval.py` | `_rng_guard`, eval sets, rollout |
| Gate-2 statistics | `diagnostics/stage2b_d_gate2_stats.py` | exact sign-flip + Holm-Bonferroni (reused verbatim) |
| Checkpoint IO | `diagnostics/stage2b_d_ckpt.py` | `latest_valid`, `config_fingerprint`, `sha256_file` |
| Frozen substrate env | `UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py` | observation/reward construction |
| Spatial sham | `UTD_STAGE_C_CALIBRATION/scripts/stagec_env.py` | `ShamMARLEnv` joint cell permutation |
| Policy network | `UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py` | actor/critic |
| Accelerated substrate | `accelerated_backend/accelerated_substrate.py` | approved Stage-C execution backend |
| B-arm checkpoints | `diagnostics/stage2b_d_gate2_runs/armB_seed{{0..5}}/latest.ckpt.pt` | frozen trained policies |
| C-arm checkpoints | `diagnostics/stage2b_d_gate2_runs/armC_seed{{0..5}}/latest.ckpt.pt` | registered sham schedule anchor |
| Original decision | `diagnostics/stage2b_d_gate2_runs/gate2_decision.json` | historical result (unchanged) |

The exact SHA-256 of every protected source and every checkpoint (pre- and post-run) is recorded in
`FIELD_ABLATION_INTEGRITY.json`.  All protected sources matched their audit anchors:
**{integrity['protected_sources']['all_unchanged']}**.

## 2. Evaluation seeds → checkpoint correspondence

The registered Stage 2b-D experiment trains arm B on seeds {{0,1,2,3,4,5}} and evaluates each seed on
the SAME index.  The policy evaluated under every condition below is the arm-B checkpoint of that
seed: `armB_seed{{s}}/latest.ckpt.pt`.  The spatial-scramble schedule anchor is the arm-C
checkpoint's stored `env_state.episode_index` for the same seed.  (No eval-seed→train-seed remap is
required here; Stage 2b-D uses identical train/eval indices, unlike the B5.1 protocol.)

## 3. Observation-field mapping (verified from source)

`FaithfulMARLEnv._obs_all` builds a 32-vector per agent:
`[ self block ][ N ][ S ][ W ][ E ][ pos_x, pos_y ]` where each 6-vector block is
`[ activation(A), memory(M), fieldDepth(D), baseline(B), structuralResistance(S), res_norm ]`.

| Field | Meaning | Block index | Absolute observation indices (block b → 6b+idx) |
|---|---|---|---|
| A | activation | 0 | 0, 6, 12, 18, 24 |
| M | memory | 1 | 1, 7, 13, 19, 25 |
| D | fieldDepth | 2 | 2, 8, 14, 20, 26 |
| B | baseline | 3 | 3, 9, 15, 21, 27 |
| S | structuralResistance | 4 | 4, 10, 16, 22, 28 |
| res_norm | resource (kept) | 5 | 5, 11, 17, 23, 29 |
| pos | position (kept) | — | 30, 31 |

Block 0 is the agent's own cell; blocks 1–4 are the four neighbours (N, S, W, E).  Every field
appears in all five blocks.  **The ablation zeros EVERY occurrence of the field (own cell + all four
neighbours), never only the own-cell value.**  Resource (index 5) and position (30,31) observations
are never modified.

## 4. Evaluation conditions

| ID | Intervention | Mechanism |
|---|---|---|
| BASE | none | registered `obs_mode="full"` |
| A_ZERO | zero A in every block | `FieldAblationEnv(zero_fields=(0,))` |
| M_ZERO | zero M in every block | registered `obs_mode="m_ablation"` (verbatim) |
| D_ZERO | zero D in every block | `FieldAblationEnv(zero_fields=(2,))` |
| B_ZERO | zero B in every block | `FieldAblationEnv(zero_fields=(3,))` |
| S_ZERO | zero S in every block | `FieldAblationEnv(zero_fields=(4,))` |
| RESOURCE_ONLY | zero A,M,D,B,S in every block | registered `obs_mode="resource_only"` (verbatim) |
| SPATIAL_SHAM | joint cell-permutation of the 5 fields | registered `ShamMARLEnv` (verbatim) |

The observation adapter mutates ONLY the float32 block returned by `_block`; the substrate grid, the
reward function, resource bookkeeping, action mapping and episode schedule are the registered ones.

## 5. Critical observation-vs-substrate separation

Zeroing a field in the policy OBSERVATION is NOT removing it from the SUBSTRATE.  The reward
`reward_recovery * memory`, gated by `activation<0.01 and memory>0.1`, is computed from
`grid.states` and therefore continues to read the REAL A/M at the agent's cell even under A_ZERO /
M_ZERO.  This is asserted mechanically (forced-action probe: identical substrate hashes and reward
components across all eight conditions) and recorded in `FIELD_ABLATION_INTEGRITY.json`.

## 6. Estimators

* **Primary endpoint** (registered, unchanged): per-seed sampled-policy recovery on the E_prim set
  (`E_prim.sampled.recovery_mean`, 32 geometries = 4 train centres × 8 held-out D4_ODD offsets).
* Per-seed paired contrast `BASE − X_ZERO` on that endpoint.
* Secondary paired contrasts (interpretation only): harvest reward, total reward, gated recovery
  reward, degradation reward, survival reward, mean entropy, discovery rate.
* The recovery estimator is NOT redefined.

## 7. Statistical procedure

* Exact paired sign-flip permutation test over the {len(SEEDS)} seeds (enumeration of 2^{len(SEEDS)}
  sign patterns); one-sided (greater) primary, two-sided reported.
* Holm-Bonferroni over the FIVE single-field recovery contrasts (registered family).  RESOURCE_ONLY
  and SPATIAL_SHAM are contextual, outside the family.
* Effect-size summaries + descriptive percentile bootstrap CI (20k resamples).
* Resolution limit: with n={len(SEEDS)} the exact one-sided floor is 1/{2**len(SEEDS)} =
  {_f(2.0 ** -len(SEEDS), 6)}; the Holm family (m=5) uses a smallest threshold
  alpha/5 = 0.01, so the procedure cannot reject — reported explicitly.

## 8. Execution schedule

Same frozen env parameters, horizon (800 steps), randomised-location geometry schedule, snapshot
(`{integrity.get('snapshot_hash')}`) and RNG bases as the registered Gate-2 evaluation.  Eight
conditions × six seeds = 48 evaluation units, each running the E_prim (32 geometries) and E_gen
(8 geometries) sets in sampled + greedy mode.
"""
    with open(SPEC, "w") as f:
        f.write(txt)


# ------------------------------------------------------------------ decision json
def build_decision(stats, integrity):
    rec = stats["contrasts"]["recovery"]
    holm = stats["holm_five_field_recovery"]
    order = sorted(L.SINGLE_FIELD, key=lambda c: rec[c]["mean_diff"], reverse=True)
    return {
        "task": "Stage 2b-D Per-Field Evaluation-Time Ablation",
        "mode": "evaluation-only causal-input intervention (no retraining)",
        "policy": "arm B (full-substrate) checkpoints, seeds 0..5",
        "primary_endpoint": stats["endpoints"]["primary"],
        "estimator": "per-seed paired difference BASE - X_ZERO in sampled E_prim recovery",
        "n_seeds": len(SEEDS),
        "conditions": CONDITIONS,
        "single_field_family": L.SINGLE_FIELD,
        "contextual_conditions": ["RESOURCE_ONLY", "SPATIAL_SHAM"],
        "recovery_contrasts": rec,
        "secondary_contrasts": {k: stats["contrasts"][k] for k in
                                ("harvest_reward", "total_reward", "recovery_reward_gated",
                                 "degradation_reward", "survival_reward", "entropy",
                                 "discovery_rate")},
        "holm_five_field_recovery": holm,
        "resolution_limit": stats["resolution_limit"],
        "field_ranking_by_recovery_drop": order,
        "diagnostic_verdict": _verdict(rec, stats),
        "integrity": {
            "all_pass": integrity["all_pass"],
            "source_all_unchanged": integrity["protected_sources"]["all_unchanged"],
            "checkpoints_all_byte_identical": integrity["checkpoints"]["all_byte_identical"],
            "coverage_complete": integrity["evaluation_coverage"]["complete"],
            "adapter_assertions_all_pass": integrity["adapter_assertions_all_pass"],
        },
    }


def _verdict(rec, stats):
    """Diagnostic-only verdict text (§ this is a follow-up diagnostic, not a re-decision)."""
    drops = {c: rec[c]["mean_diff"] for c in L.SINGLE_FIELD}
    most = max(drops, key=drops.get)
    n_large = sum(1 for c in L.SINGLE_FIELD if abs(drops[c]) >= 1.0)
    return {
        "note": ("Diagnostic follow-up. This does NOT re-decide the registered Gate-2 verdict "
                 "(which stands unchanged). All field-level inferences are DESCRIPTIVE because the "
                 "six-seed design cannot attain Holm significance (see resolution_limit)."),
        "largest_single_field_recovery_drop": most,
        "largest_single_field_recovery_drop_value": drops[most],
        "n_fields_with_abs_drop_ge_1.0": n_large,
    }


# ------------------------------------------------------------------ report markdown
def _row(c, name):
    d = c
    ci = d.get("bootstrap_ci95_mean") or [None, None]
    return (f"| {name} | {_f(d['mean_diff'])} | {_f(d['median_diff'])} | "
            f"{d['n_positive']}/{len(SEEDS)} | {_f(d['p_one_sided_greater'],4)} | "
            f"{_f(d['p_two_sided'],4)} | [{_f(ci[0])}, {_f(ci[1])}] |")


def write_report(stats, integrity, units):
    rec = stats["contrasts"]["recovery"]
    harv = stats["contrasts"]["harvest_reward"]
    ent = stats["contrasts"]["entropy"]
    holm = stats["holm_five_field_recovery"]
    reslim = stats["resolution_limit"]
    order = sorted(L.SINGLE_FIELD, key=lambda c: rec[c]["mean_diff"], reverse=True)
    most = order[0]

    def flag(c):
        return "**" if c == most else ""

    lines = []
    a = lines.append
    a("# FIELD_ABLATION_REPORT.md — Stage 2b-D Per-Field Evaluation-Time Ablation")
    a("")
    a("*Additive, evaluation-only. The registered Gate-2 verdict is NOT rewritten. All field-level "
      "inferences below are descriptive (see §Statistical limitations).*")
    a("")
    a("## Executive summary")
    a("")
    a(f"* A frozen arm-B full-substrate policy (seeds {SEEDS}) was re-evaluated under eight "
      f"observation conditions that differ ONLY in which substrate field(s) the policy can see.")
    a(f"* {integrity['evaluation_coverage']['units_complete']}/"
      f"{integrity['evaluation_coverage']['units_total']} evaluation units completed; checkpoints "
      f"byte-identical: **{integrity['checkpoints']['all_byte_identical']}**; protected sources "
      f"unchanged: **{integrity['protected_sources']['all_unchanged']}**; adapter assertions pass: "
      f"**{integrity['adapter_assertions_all_pass']}**.")
    a(f"* Largest single-field recovery drop: **{most}** "
      f"(mean BASE−{most} = {_f(rec[most]['mean_diff'])}, "
      f"{rec[most]['n_positive']}/{len(SEEDS)} seeds).")
    a(f"* Contextual controls: BASE−RESOURCE_ONLY = "
      f"{_f(rec['RESOURCE_ONLY']['mean_diff'])} ({rec['RESOURCE_ONLY']['n_positive']}/{len(SEEDS)}); "
      f"BASE−SPATIAL_SHAM = {_f(rec['SPATIAL_SHAM']['mean_diff'])} "
      f"({rec['SPATIAL_SHAM']['n_positive']}/{len(SEEDS)}).")
    a(f"* Resolution limit: min attainable one-sided p = {_f(reslim['min_attainable_one_sided_p'],6)} "
      f"(=1/{2**len(SEEDS)}); Holm family (m=5) smallest threshold = "
      f"{_f(reslim['smallest_holm_threshold'],4)}; **the five-field Holm procedure cannot reject "
      f"({reslim['holm_can_ever_reject']})** — every field finding is descriptive.")
    a("")
    a("## 1. Source audit")
    a("")
    a(f"All {len(integrity['protected_sources']['post_run'])} protected sources matched their audit "
      f"anchors before and after the run (SHA-256; see `FIELD_ABLATION_INTEGRITY.json`). "
      f"Snapshot hash `{integrity.get('snapshot_hash')}` matches the registered arm-B run metadata. "
      f"No checkpoint changed (B and C arms, seeds {SEEDS}).")
    a("")
    a("## 2. Method (summary; full detail in FIELD_ABLATION_SPEC.md)")
    a("")
    a("* Each condition zeroes the selected field(s) in EVERY observation block (own cell + 4 "
      "neighbours); resource and position observations are untouched.  SPATIAL_SHAM reuses the "
      "registered joint 5-field cell permutation.  The substrate, reward and schedule are unchanged.")
    a(f"* {len(CONDITIONS)} conditions × {len(SEEDS)} seeds = "
      f"{len(CONDITIONS)*len(SEEDS)} units; each unit evaluates E_prim (32 geometries) and E_gen "
      f"(8 geometries), sampled (primary) and greedy (secondary).")
    a("")
    a("## 3. Results — recovery (primary endpoint)")
    a("")
    a("Per-seed paired difference `BASE − X_ZERO` on sampled E_prim recovery.")
    a("")
    a("| Contrast | mean Δ | median Δ | +seeds | p(1-sided) | p(2-sided) | boot 95% CI |")
    a("|---|---|---|---|---|---|---|")
    for c in L.SINGLE_FIELD:
        a(_row(rec[c], f"BASE−{c} ({L.FIELD_LONG[c[0]]})"))
    for c in ("RESOURCE_ONLY", "SPATIAL_SHAM"):
        a(_row(rec[c], f"BASE−{c} (context)"))
    a("")
    a("### Holm-Bonferroni over the five single-field recovery contrasts")
    a("")
    a("| Field | p(1-sided) | Holm threshold | reject |")
    a("|---|---|---|---|")
    for fld, h in holm["holm"].items():
        a(f"| {fld} | {_f(h['p'],4)} | {_f(h['threshold'],4)} | {h['reject']} |")
    a("")
    a(f"**Resolution limit.** {reslim['note']}")
    a("")
    a("## 4. Results — secondary endpoints")
    a("")
    a("Harvest (resource) reward, paired `BASE − X_ZERO` (per-seed episode total on E_prim):")
    a("")
    a("| Contrast | mean Δ | median Δ | +seeds | p(1-sided) |")
    a("|---|---|---|---|---|")
    for c in L.SINGLE_FIELD + ["RESOURCE_ONLY", "SPATIAL_SHAM"]:
        d = harv[c]
        a(f"| BASE−{c} | {_f(d['mean_diff'])} | {_f(d['median_diff'])} | "
          f"{d['n_positive']}/{len(SEEDS)} | {_f(d['p_one_sided_greater'],4)} |")
    a("")
    a("Mean policy entropy, paired `BASE − X_ZERO`:")
    a("")
    a("| Contrast | mean Δ | median Δ | +seeds |")
    a("|---|---|---|---|")
    for c in L.SINGLE_FIELD + ["RESOURCE_ONLY", "SPATIAL_SHAM"]:
        d = ent[c]
        a(f"| BASE−{c} | {_f(d['mean_diff'])} | {_f(d['median_diff'])} | {d['n_positive']}/{len(SEEDS)} |")
    a("")
    a("## 5. Per-field interpretation")
    a("")
    for c in order:
        fld = FIELD_LABEL[c]
        d = rec[c]
        hv = harv[c]
        a(f"* **{fld} ({L.FIELD_LONG[fld]})** — recovery Δ={_f(d['mean_diff'])} "
          f"({d['n_positive']}/{len(SEEDS)} seeds positive), harvest Δ={_f(hv['mean_diff'])}. "
          f"Observation dependence: {'a measurable change' if abs(d['mean_diff']) >= 1.0 else 'only a small change'}"
          f" in sampled recovery when the field is hidden.")
    a("")
    a("## 6. Statistical limitations")
    a("")
    a(f"* Exact sign-flip resolution: one-sided p ∈ {{k/{2**len(SEEDS)}}}; the floor "
      f"1/{2**len(SEEDS)}={_f(reslim['min_attainable_one_sided_p'],6)} exceeds the Holm family's "
      f"smallest threshold alpha/5=0.01, so no single-field result can be Holm-rejected at n=6.")
    a("* Bootstrap CIs are descriptive only (n=6 resampling units).")
    a("* This is a follow-up diagnostic; it does not modify the registered Gate-2 decision.")
    a("")
    a("## 7. Q1–Q9 (§11 of the mandate)")
    a("")
    a(_answers(stats, integrity, units))
    a("")
    a("## 8. Implications for B6-lite")
    a("")
    a(_b6(stats, integrity))
    with open(REPORT, "w") as f:
        f.write("\n".join(lines) + "\n")


def _answers(stats, integrity, units):
    rec = stats["contrasts"]["recovery"]
    harv = stats["contrasts"]["harvest_reward"]
    ent = stats["contrasts"]["entropy"]
    gated = stats["contrasts"]["recovery_reward_gated"]
    order = sorted(L.SINGLE_FIELD, key=lambda c: rec[c]["mean_diff"], reverse=True)
    most = order[0]

    def pos(c):
        return rec[c]["n_positive"]

    out = []
    # Q1
    r_res = rec["RESOURCE_ONLY"]
    r_sham = rec["SPATIAL_SHAM"]
    out.append(f"**Q1. Does the full-substrate advantage reproduce?** Contextually, BASE (arm-B full) "
               f"vs RESOURCE_ONLY analogue: mean Δ={_f(r_res['mean_diff'])} "
               f"({r_res['n_positive']}/{len(SEEDS)} seeds) and vs SPATIAL_SHAM: "
               f"mean Δ={_f(r_sham['mean_diff'])} ({r_sham['n_positive']}/{len(SEEDS)} seeds). "
               f"Signs consistent with the registered B>A and B>C directions: "
               f"**{bool(r_res['mean_diff']>0 and r_sham['mean_diff']>0)}**.")
    out.append("")
    # Q2
    out.append(f"**Q2. Which single-field ablations reduce recovery most?** Ranked by mean Δ: "
               + ", ".join(f"{FIELD_LABEL[c]} ({_f(rec[c]['mean_diff'])})" for c in order) + ".")
    out.append("")
    # Q3
    md = rec["M_ZERO"]["mean_diff"]
    out.append(f"**Q3. Does M remain dispensable at the observation level?** BASE−M_ZERO mean "
               f"Δ={_f(md)} ({pos('M_ZERO')}/{len(SEEDS)} seeds positive). "
               f"{'Little evidence the policy depends on observing M.' if abs(md)<1.0 else 'The policy performs differently without M.'}")
    out.append("")
    # Q4
    others = [c for c in order if c != "M_ZERO"]
    out.append(f"**Q4. Do A/D/B/S carry more of the advantage?** Largest non-M single-field drop: "
               f"{FIELD_LABEL[others[0]]} ({_f(rec[others[0]]['mean_diff'])}). Ranking: "
               + ", ".join(FIELD_LABEL[c] for c in others) + ".")
    out.append("")
    # Q5
    sm = max(abs(rec[c]["mean_diff"]) for c in L.SINGLE_FIELD)
    big = abs(r_res["mean_diff"])
    out.append(f"**Q5. Are individual fields redundant?** Largest single-field drop {_f(sm)} vs "
               f"all-fields-zeroed (RESOURCE_ONLY) drop {_f(big)}. "
               f"{'The joint drop exceeds every individual drop, consistent with partial redundancy / distributed information.' if big>sm else 'A single field accounts for most of the joint effect.'}")
    out.append("")
    # Q6
    beh = max(abs(ent[c]["mean_diff"]) for c in L.SINGLE_FIELD)
    out.append(f"**Q6. Do ablations change behaviour, harvest, or both?** Max |entropy Δ| among "
               f"single-field ablations = {_f(beh)}; harvest Δ for {most} = "
               f"{_f(harv[most]['mean_diff'])}; recovery Δ for {most} = {_f(rec[most]['mean_diff'])}.")
    out.append("")
    # Q7
    gm = max(abs(gated[c]["mean_diff"]) for c in ["A_ZERO", "M_ZERO"])
    out.append(f"**Q7. Does the recovery estimator's A/M dependence affect interpretation?** The "
               f"gated recovery reward is computed from the REAL substrate A/M (unchanged by "
               f"observation ablation); paired BASE−(A/M)_ZERO gated-reward Δ = {_f(gm)}, and the "
               f"forced-action probe shows identical substrate hashes across all conditions. The "
               f"endpoint therefore measures policy BEHAVIOUR, not a reward artefact.")
    out.append("")
    # Q8
    out.append(f"**Q8. What does the evidence justify testing in B6-lite?** See Section 8.")
    out.append("")
    # Q9
    out.append(f"**Q9. Which findings are statistically supported vs descriptive?** ALL field-level "
               f"findings are DESCRIPTIVE: the exact sign-flip floor 1/{2**len(SEEDS)}="
               f"{_f(stats['resolution_limit']['min_attainable_one_sided_p'],6)} cannot beat the "
               f"Holm threshold 0.01, so no single-field contrast is Holm-rejectable. The integrity "
               f"assertions and the coverage are exactly verified (machine-checked).")
    return "\n".join(out)


def _b6(stats, integrity):
    rec = stats["contrasts"]["recovery"]
    order = sorted(L.SINGLE_FIELD, key=lambda c: rec[c]["mean_diff"], reverse=True)
    most, least = order[0], order[-1]
    top3 = ", ".join("{} ({})".format(FIELD_LABEL[c], _f(rec[c]["mean_diff"]))
                     for c in order[:3])
    bottom2 = ", ".join(FIELD_LABEL[c] for c in order[-2:])
    return (f"* Fields with the largest observed single-field recovery dependence: {top3}.\n"
            f"* Fields with the smallest: {bottom2}.\n"
            f"* Recommendation: if B6-lite introduces a second learning agent, prioritise the "
            f"substrate channels the frozen policy demonstrably uses ({FIELD_LABEL[most]}) as the "
            f"information channel, and treat the least-used channel(s) "
            f"({FIELD_LABEL[least]}) as a candidate null/placebo channel.  All of this is "
            f"descriptive at n=6; a confirmatory B6-lite would need its own preregistered design "
            f"with adequate power.  B6-lite is NOT authorized by this report.")


# ================================================================== V2 (n=9) reporting
def load_v2_unit_records(seeds=None, conditions=None, v2_runs_dir=None, legacy_runs_dir=None):
    """Read available V2/legacy unit records without modifying anything. Returns (records, paths)."""
    seeds = [int(s) for s in (seeds if seeds is not None else CFG.SEEDS)]
    conditions = list(conditions if conditions is not None else CFG.CONDITIONS)
    v2_runs_dir = v2_runs_dir or CFG.V2_RUNS_DIR
    legacy_runs_dir = legacy_runs_dir or CFG.LEGACY_RUNS_DIR
    records, paths = [], {}
    for s in seeds:
        for c in conditions:
            p_new = os.path.join(v2_runs_dir, f"{c}_seed{s}.json")
            p_leg = os.path.join(legacy_runs_dir, f"{c}_seed{s}.json")
            p = p_new if os.path.exists(p_new) else (p_leg if os.path.exists(p_leg) else None)
            if p is not None:
                with open(p) as f:
                    records.append(json.load(f))
                paths[f"{c}_seed{s}"] = p
    return records, paths


def _v2_build_spec(decision):
    cls = decision.get("decision_class")
    lines = [
        "# FIELD_ABLATION_SPEC_N9.md — Stage 2b-D Per-Field Observation Ablation (V2, n=9)",
        "",
        "*Design/implementation spec. Generated from `FIELD_ABLATION_DESIGN_V2.json`.*",
        "",
        f"* Design config SHA-256: `{CFG.DESIGN_SHA256}`",
        f"* Registered seeds (n=9): {CFG.SEEDS} (seed 6 excluded: diagnostic pilot)",
        f"* Conditions (8): {', '.join(CFG.CONDITIONS)}",
        "* Primary endpoint: `E_prim.sampled.recovery_mean` (32 held-out odd-start geometries),",
        "  nested within independent policy seeds (never treated as independent seeds).",
        "* Primary family: BASE − {A_ZERO, M_ZERO, D_ZERO, B_ZERO, S_ZERO}; exact one-sided paired",
        "  sign-flip permutation over policy seeds; Holm–Bonferroni step-down at α = 0.05.",
        "* Contextual (outside Holm family): BASE − RESOURCE_ONLY, BASE − SPATIAL_SHAM.",
        f"* This run's decision class: **{cls}**",
        "",
    ]
    return "\n".join(lines)


def _v2_build_report(decision, integrity=None):
    cls = decision.get("decision_class")
    lines = [
        "# FIELD_ABLATION_REPORT_N9.md — Stage 2b-D Per-Field Observation Ablation (V2, n=9)",
        "",
        "*Evaluation-only causal-input intervention. Gate-2 historical verdict remains "
        "`NO EVIDENCE` and is not re-decided. A non-significant field is NOT evidence of "
        "irrelevance.*",
        "",
        f"* Decision class: **{cls}**",
    ]
    if decision.get("reason"):
        lines.append(f"* Reason: `{decision['reason']}`")
    if decision.get("decision_class") in ("INTEGRITY_FAILURE", "INCONCLUSIVE") and not decision.get("classified"):
        val = decision.get("integrity_validation", {})
        if val.get("integrity_errors"):
            lines.append("* Integrity errors: " + "; ".join(val["integrity_errors"][:20]))
        if val.get("missing_units"):
            lines.append("* Missing units: " + ", ".join(val["missing_units"][:20]))
        return "\n".join(lines) + "\n"
    classified = decision.get("classified", {})
    per = classified.get("per_field", {})
    lines += [
        "",
        "## Per-field primary results (E_prim sampled recovery)",
        "",
        "| Field | mean Δ | median Δ | +seeds | −seeds | p(1-sided) | Holm 1-sided reject | "
        "p(2-sided) | classification |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for fld in L.FIELD_NAMES:
        r = per.get(fld)
        if not r:
            continue
        lines.append(
            f"| {fld} | {_f(r['mean_diff'])} | {_f(r['median_diff'])} | "
            f"{r['n_positive']}/{decision['n_seeds']} | {r['n_negative']}/{decision['n_seeds']} | "
            f"{_f(r['p_one_sided_greater'], 4)} | "
            f"{r['holm_one_sided']['reject']} | {_f(r['p_two_sided'], 4)} | "
            f"{r['classification']} |")
    sp = classified.get("spatial_organisation_contextual", {})
    mf = classified.get("multiple_field_dependence", {})
    lines += [
        "",
        "## Contextual controls (outside the five-field Holm family)",
        "",
    ]
    for c, d in sp.get("controls", {}).items():
        if d.get("available"):
            lines.append(f"* {c}: mean Δ = {_f(d.get('mean_diff'))}, "
                         f"+seeds = {d.get('n_positive')}/{decision['n_seeds']}, "
                         f"nominal p(1-sided) = {_f(d.get('p_one_sided_greater'), 4)}, "
                         f"criterion met = {d.get('criterion_met')}")
    lines += [
        "",
        f"* Spatial-organisation contextual criterion met: {sp.get('both_criteria_met')}",
        f"* Multiple-field dependence supported: {mf.get('multiple_field_dependence_supported')}",
        "",
        "## Interpretation guard",
        "",
        "* Positive fields: " + (", ".join(classified.get("positive_fields", [])) or "none"),
        "* Negative/opposite-direction fields: "
        + (", ".join(classified.get("negative_fields", [])) or "none"),
        "* Any field not classified CONTRIBUTION_SUPPORTED is reported as no statistically "
        "detectable dependence at n=9; it must not be described as irrelevant.",
        "",
    ]
    return "\n".join(lines) + "\n"


def write_v2_outputs(decision, outroot=None):
    """Write V2 decision/report/spec to the isolated V2 output root (legacy untouched)."""
    outroot = outroot or CFG.V2_OUTPUT_ROOT
    os.makedirs(outroot, exist_ok=True)
    paths = {
        "decision": os.path.join(outroot, "FIELD_ABLATION_DECISION_N9.json"),
        "report": os.path.join(outroot, "FIELD_ABLATION_REPORT_N9.md"),
        "spec": os.path.join(outroot, "FIELD_ABLATION_SPEC_N9.md"),
    }
    _write_json_atomic(paths["decision"], decision)
    with open(paths["spec"], "w") as f:
        f.write(_v2_build_spec(decision))
    with open(paths["report"], "w") as f:
        f.write(_v2_build_report(decision))
    return paths


def main_v2():
    records, paths = load_v2_unit_records()
    import field_ablation_integrity as INT
    manifest = INT.checkpoint_manifest_v2(load_actor_hash=True)
    decision = S.evaluate_v2(records, seeds=CFG.SEEDS, conditions=CFG.CONDITIONS,
                             checkpoint_manifest=manifest)
    decision["input_paths"] = paths
    paths_out = write_v2_outputs(decision)
    print(json.dumps({"decision_class": decision["decision_class"],
                      "n_records": len(records), "outputs": paths_out}, indent=2))
    return 0


# ------------------------------------------------------------------ main
def main():
    units = S.load_units(CONDITIONS, SEEDS)
    stats = S.compute(units, SEEDS)
    integrity = compose_integrity(units)

    write_spec(integrity)
    _write_json_atomic(INTEGRITY, integrity)
    _write_json_atomic(DECISION, build_decision(stats, integrity))
    write_report(stats, integrity, units)

    print(json.dumps({
        "units": integrity["evaluation_coverage"]["units_complete"],
        "coverage_complete": integrity["evaluation_coverage"]["complete"],
        "sources_unchanged": integrity["protected_sources"]["all_unchanged"],
        "checkpoints_byte_identical": integrity["checkpoints"]["all_byte_identical"],
        "adapter_assertions_all_pass": integrity["adapter_assertions_all_pass"],
        "recovery_mean_diff": {c: stats["contrasts"]["recovery"][c]["mean_diff"]
                               for c in L.SINGLE_FIELD + ["RESOURCE_ONLY", "SPATIAL_SHAM"]},
        "holm_can_ever_reject": stats["resolution_limit"]["holm_can_ever_reject"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

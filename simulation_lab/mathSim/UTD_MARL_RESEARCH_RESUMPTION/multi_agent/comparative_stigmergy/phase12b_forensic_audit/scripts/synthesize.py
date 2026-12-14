"""
Synthesise Stage A/B/D evidence into the Phase 12B machine-readable audit record.
Also re-verifies the Phase 12A evidence manifest (434 files) before synthesis.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import p12b_common as B

P12A = B._P12A
P12A_MANIFEST = os.path.join(P12A, "PHASE12A_EVIDENCE_MANIFEST.json")


def verify_p12a_manifest():
    man = json.load(open(P12A_MANIFEST))
    mismatch, missing = [], []
    for f in man["files"]:
        p = os.path.join(P12A, f["path"])
        if not os.path.exists(p):
            missing.append(f["path"]); continue
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        if h != f["sha256"]:
            mismatch.append({"path": f["path"], "expected": f["sha256"], "actual": h})
    return {"file_count": man["file_count"], "verified": len(man["files"]) - len(missing) - len(mismatch),
            "missing": missing, "mismatch": mismatch,
            "all_verified": not missing and not mismatch}


def load(name):
    return json.load(open(os.path.join(B.B2_RESULTS, name)))


def main():
    a = load("stage_a_forensics.json")
    b = load("stage_b_sensitivity.json")
    d = load("stage_d_ppo_repair_tests.json")
    mani = verify_p12a_manifest()

    own = a["per_timestep_equality"]["own_actions"]
    fx = a["per_timestep_equality"]["fixed_action_stream"]
    det = a["determinism_and_aggregation"]
    obs = a["observation_delivery"]
    sa = a["substrate_ascent_bootstrap"]
    tf = a["trace_follow_fixed_phase"]

    # exact per-step / fixed-stream facts
    fixed_all_equal = all(
        all(v for v in fx[k]["all_equal_by_pair"].values()) for k in fx)
    fixed_max = max(max(v.values()) for k in fx for v in [fx[k]["max_abs_diff_by_pair"]])

    classifications = [
        {
            "id": "C1", "category": "policy_insensitivity",
            "finding": "Three fixed policies are substrate-independent by construction.",
            "detail": ("harvest_in_place returns HARVEST unconditionally; harvest_rest_cycle depends only on t; "
                       "resource_forager reads only the common resource field. In Tier 1 the resource field "
                       "evolves independently of every substrate, so their actions and rewards are identical "
                       "across A1/A2/B/C/D."),
            "evidence": ["phase12a_execution/p12a_common.py:437-442 (policy bodies)",
                         "stage_a_forensics.json:per_timestep_equality.own_actions.*.all_equal_by_pair (all true)",
                         "stage_a_forensics.json:per_timestep_equality.fixed_action_stream (all true, max diff 0.0)"],
            "affects_phase12a_conclusion": "explains identical reward for 3/5 policies",
        },
        {
            "id": "C2", "category": "policy_insensitivity",
            "finding": "substrate_ascent is trapped in an all-zero bootstrap deadlock on A1/A2/B/C.",
            "detail": ("Every substrate starts with all-zero observation signals. substrate_ascent harvests only if "
                       "sig[0] > max(neighbours) and res[0] > 0; with all zeros it instead calls "
                       "action_toward_signal, which returns REST because no neighbour exceeds the centre. REST "
                       "deposits nothing on A/C (and only T- on B), so the signals stay non-positive forever and "
                       "the agent never harvests. D is a special case (always HARVEST), so D harvests and diverges. "
                       "This is a genuine behavioural difference at every timestep, not an aggregation artifact."),
            "evidence": ["phase12a_execution/p12a_common.py:443-448",
                         "stage_a_forensics.json:substrate_ascent_bootstrap "
                         "(A1/A2/B/C init_sig all 0, t0_action REST, 0 harvests, reward [8,8]; D HARVEST, 1600 harvests, reward [88,88])",
                         "stage_a_forensics.json:per_timestep_equality.own_actions open_uniform cc substrate_ascent "
                         "(A1-D/A2-D/B-D/C-D max per-step diff 0.1 over 800 steps)"],
            "affects_phase12a_conclusion": "explains the 16.0 vs 133.32 substrate_ascent anomaly",
        },
        {
            "id": "C3", "category": "experimental_design_limitation",
            "finding": "trace_follow_rest severs the trajectory->reward path after step 200.",
            "detail": ("The policy HARVESTs for t<200 and never HARVESTs again. Post-200, trajectories do differ "
                       "(A1 rests 1020 / moves E 180; B moves S 1198 / rests 2; C and D rest 1200), but the Tier-1 "
                       "survival reward is constant and no further harvest occurs, so the reward is exactly equal "
                       "across all five backends. The identical reward is a design property of this policy, not a "
                       "reward-pipeline defect."),
            "evidence": ["phase12a_execution/p12a_common.py:449-456",
                         "stage_a_forensics.json:trace_follow_fixed_phase (200 harvests/agent, 0 post-200, reward 28 each)",
                         "stage_a_forensics.json:per_timestep_equality.own_actions trace_follow_rest (all pairs equal every step)"],
            "affects_phase12a_conclusion": "explains identical trace_follow_rest reward and why post-200 movement is reward-irrelevant",
        },
        {
            "id": "C4", "category": "experimental_design_limitation",
            "finding": "Tier 1 intentionally makes the task state substrate-independent for a fixed action stream.",
            "detail": ("Tier 1 uses neutral resource regeneration (`resource += REGEN`, independent of fields) and one "
                       "common task reward (survival + harvest yield). For any fixed action sequence the task state "
                       "evolves identically across A1/A2/B/C/D; only observations differ. Therefore substrate can "
                       "affect common reward ONLY through policy-mediated action differences. This is documented in "
                       "the environment and verified by the fixed-action-stream replay (per-step diff exactly 0.0)."),
            "evidence": ["comparative_environment.py:176-183 (neutral regen), 205-218 (common reward)",
                         "stage_a_forensics.json:per_timestep_equality.fixed_action_stream (all pairs equal, max 0.0)"],
            "affects_phase12a_conclusion": "the null result cannot establish substrate equivalence; the apparatus only sees behaviour-mediated differences",
        },
        {
            "id": "C5", "category": "observation_utilization_limitation",
            "finding": "B's collapsed net valence (T+ - T-) is structurally non-positive, hiding its attraction from existing policies.",
            "detail": ("B deposits T- on every action (including harvest) and an equal T+ on harvest. Both fields share "
                       "identical diffusion/evaporation, so T+ <= T- pointwise always; T+ - T- is non-positive "
                       "everywhere. `parse_observation` maps B to T+ - T-, and Stage 2's access metric counts only "
                       "positive signal, so B's attraction is invisible to substrate_ascent/trace_follow_rest. The "
                       "raw T+ channel IS delivered correctly (CC slot 0 = 1.865 after a harvest stream), and the "
                       "Stage-B diagnostic using the primary channel does respond to it. This is a policy/observation-"
                       "utilisation limitation, not a wiring defect."),
            "evidence": ["models/environmental_stigmergy.py:80-88 (T- on every action, T+ on harvest, equal q)",
                         "phase12a_execution/p12a_common.py:376-378 (B signal = T+ - T-)",
                         "stage_a_forensics.json:observation_delivery.raw_cc_obs_after_identical_stream "
                         "(B slot0 = slot1 = 1.865, net 0)",
                         "stage_b_sensitivity.json:observation_action_sensitivity.B "
                         "(existing policies unchanged; primary-channel diagnostic changes action)"],
            "affects_phase12a_conclusion": "B's null result is partly a signal-definition limitation; B is not shown to be behaviourally inert in principle",
        },
        {
            "id": "C6", "category": "instrumentation_limitation",
            "finding": "The `access_fraction`/`signal` diagnostics use the positive net signal, under-reporting B and early C.",
            "detail": ("`access_steps` counts sig > 1e-6 on the collapsed signal. B's net valence is <=0 and C's "
                       "memory is 0 until roughly step 60, so access is reported as 0 even though the observation "
                       "channels carry information. This is a reporting-metric limitation, not a reward error."),
            "evidence": ["phase12a_execution/stage2_fixed_policy.py:151-160",
                         "stage_a_forensics.json:observation_delivery (C activation 0.172 at t=39; memory 0 until later)"],
            "affects_phase12a_conclusion": "qualifies the access/signal summaries; does not affect reward totals",
        },
        {
            "id": "V1", "category": "verified_correct",
            "finding": "No reward-accounting defect.",
            "detail": ("All backends use `common_task_reward` in Tier 1. Replaying each recorded action log reproduces "
                       "the recorded reward totals with max_abs_reward_diff = 0.0 and harvest_diff = 0.0. The only "
                       "nonzero difference is the float summation order between numpy pairwise sum and sequential "
                       "sum, at most 8.704e-13. No backend-specific reward is substituted or overwritten."),
            "evidence": ["reward_adapter.py:41-47", "comparative_environment.py:205-218",
                         "stage_a_forensics.json:determinism_and_aggregation (max reward/harvest diff 0.0; agg diff <= 8.704e-13)"],
            "affects_phase12a_conclusion": "reward pipeline validated",
        },
        {
            "id": "V2", "category": "verified_correct",
            "finding": "No observation-wiring defect.",
            "detail": ("Observed dims match the documented ones (native A1/A2=12, B=17, C=32, D=7; CC=32 for all). "
                       "CC structural-zero masks are correct. Parsed signals match direct substrate values "
                       "(A differs only by float32 storage, 1.94e-8). Observations do differ across backends when "
                       "substrate states differ."),
            "evidence": ["observation_adapter.py:69-109",
                         "stage_a_forensics.json:observation_delivery (dims_ok true; structural_zeros_ok all true; parse_fidelity)"],
            "affects_phase12a_conclusion": "observation pipeline validated",
        },
        {
            "id": "V3", "category": "verified_correct",
            "finding": "No substrate-integration defect.",
            "detail": ("A1/A2/B/C each evolve (60 distinct state hashes over 60 steps); D has no field (1 hash). "
                       "Field masses change, deposits are routed to the benchmarked backend, and no backend shares "
                       "another's state. Two identical runs match exactly."),
            "evidence": ["stage_a_forensics.json:substrate_execution (evolved true; distinct_state_hashes 60 vs D=1; independence)"],
            "affects_phase12a_conclusion": "substrate integration validated",
        },
    ]

    answers = {
        "why_were_rewards_identical": ("Because the fixed policies either ignore the substrate (3/5), are trapped "
            "in an all-zero bootstrap deadlock (substrate_ascent on A/C, and non-positive net valence on B), or stop "
            "harvesting after step 200 (trace_follow_rest). Under Tier 1 the task state is substrate-independent for a "
            "fixed action stream, so only policy-mediated action differences could change reward; for these policies "
            "there were none that affected harvest reward."),
        "were_substrate_observations_actually_different": ("Yes. After an identical harvest stream, CC observations "
            "differ: A pheromone 1.865; B T+ = T- = 1.865 (net 0); C activation 0.172 (memory forms later); D all "
            "zero. Raw delivered vectors differ; structural masks are correct."),
        "did_policies_receive_those_differences": ("Yes. Dimensions, ordering and parse fidelity are correct; the "
            "policies were fed the real observation. Receiving is not using: see next."),
        "did_policies_respond": ("Only substrate_ascent and trace_follow_rest read substrate at all. In controlled "
            "state tests they change action for A1/A2/C, but not for B because the collapsed net valence is "
            "structurally non-positive. The three remaining policies are mathematically substrate-blind."),
        "did_trajectories_differ": ("For substrate_ascent, yes at every step (D harvests, others rest). For "
            "trace_follow_rest, yes after step 200 (A1 moves E, B moves S, C/D rest), but those differences did not "
            "change reward."),
        "could_differences_affect_task_reward": ("Only through policy-mediated harvest changes. In Tier 1 survival is "
            "constant and regeneration is neutral, so a trajectory difference that does not alter harvest timing or "
            "amount cannot change common reward."),
        "was_reward_pipeline_correct": "Yes. Max replay reward/harvest difference 0.0; only summation-order 8.7e-13.",
        "was_substrate_integration_correct": "Yes. All eligible backends evolve and are independent; D is static.",
        "was_original_null_result_scientifically_valid": ("Valid as a measurement of these fixed policies under this "
            "task design, but it does NOT establish substrate equivalence. It is explained by policy insensitivity "
            "plus a task/policy design limitation."),
        "which_conclusions_need_qualification": ("(a) 'No substrate effect' must be narrowed to 'no effect under "
            "these substrate-blind/deadlocked/fixed-harvest policies'; (b) B's outcome is additionally limited by the "
            "T+ - T- signal collapse; (c) access/signal summaries under-report B and early C; (d) the diagnostic "
            "result shows the apparatus CAN detect substrate-dependent differences, so the null result is not an "
            "apparatus failure."),
        "ppo_interfaces_operational": ("Yes, in the isolated repaired module: native 7/12/17 and CC 32 all forward; "
            "checkpoint save/load round-trips parameters, optimizer state, metadata and rollout buffer; "
            "deterministic inference is stable. Original defects preserved as evidence. No training performed."),
        "reruns_justified": ("No Stage-2 rerun is justified: no defect invalidated the measurements. The new "
            "diagnostic policy (new identifier) is reported separately as a capacity probe, not as a replacement."),
    }

    audit = {
        "phase": "12B", "stage": "synthesis",
        "purpose": "Forensic audit of the Phase 12A identical Tier-1 rewards + controlled sensitivity validation + PPO repair.",
        "phase12a_evidence_manifest": mani,
        "phase12a_evidence_unchanged": mani["all_verified"],
        "stage_a": {
            "determinism": {"max_abs_reward_diff": max(r["max_abs_reward_diff"] for r in det["rows"]),
                            "max_abs_harvest_diff": max(r["max_abs_harvest_diff"] for r in det["rows"]),
                            "max_abs_aggregation_order_diff": det["worst_abs_diff"]},
            "observation_dims_ok": obs["dims_ok"],
            "structural_zeros_ok": obs["structural_zeros_ok"],
            "substrate_ascent_bootstrap": sa,
            "trace_follow_fixed_phase": tf,
            "fixed_action_stream_all_pairs_equal_every_step": fixed_all_equal,
            "fixed_action_stream_max_abs_per_step_diff": fixed_max,
        },
        "stage_b": {
            "diagnostic_policy": b["end_to_end_detectability"]["policy"],
            "end_to_end_reward_sum": {sc: {m: b["end_to_end_detectability"][sc][m]["reward_sum"]
                                           for m in B.MODELS}
                                      for sc in ("open_uniform", "center_patch")},
            "counterfactual": b["counterfactual_ablation"],
        },
        "stage_d": {"verdict": d["verdict"], "repaired_path": d["repaired_path"],
                    "original_path": d["original_path"]},
        "classifications": classifications,
        "answers": answers,
        "new_diagnostic_policy": {
            "id": "diagnostic_substrate_forager_v1",
            "status": "diagnostic probe ONLY; not evidence of intelligence, learning or coordination",
            "fairness": "applied identically to A1/A2/B/C/D; uses each substrate's documented primary channel; not tuned to favour UTD",
        },
        "rerun_decision": {
            "rerun_justified": False,
            "reason": "No reward/observation/substrate-integration defect invalidates the Stage-2 measurements.",
            "originals_preserved": True,
            "new_id_results": "Stage B diagnostic (diagnostic_substrate_forager_v1), reported separately.",
        },
    }
    path = B.atomic_json("PHASE12B_FORENSIC_AUDIT.json", audit)
    # also copy to phase12b root as required deliverable
    root_path = os.path.join(B._B2, "PHASE12B_FORENSIC_AUDIT.json")
    with open(root_path, "w") as f:
        json.dump(audit, f, indent=2, sort_keys=True, default=B._json_default)
    print("wrote", path)
    print("wrote", root_path)
    print("phase12a manifest:", mani["verified"], "/", mani["file_count"], "all_verified=", mani["all_verified"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Aggregate episode audit records into seven JSON deliverables (read-only)."""
from __future__ import annotations
import json, gzip, math, os, sys
from pathlib import Path
from collections import defaultdict, Counter
import numpy as np

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
FIELD_NAMES = [
    "activation", "memory", "transport", "fieldDepth", "baseline", "externalInput",
    "structuralResistance", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
    "activationExposure", "flowExposure", "extentE",
]
SHORT = {"activation":"A","memory":"M","transport":"T","fieldDepth":"D","baseline":"B",
         "externalInput":"E","structuralResistance":"S","memoryTimerSeconds":"mt",
         "stabilityTimerSeconds":"st","burstEwma":"bu","activationExposure":"ae",
         "flowExposure":"fe","extentE":"ee"}

EVENTS_FOR_VAR = {
    "activation": ["external_input_positive", "transport_positive", "burst_ewma_ge_0p04",
                   "effective_external_blocked_by_S", "extent_positive"],
    "memory": ["preA_ge_memoryFormationThreshold", "post_memoryTimer_ge_10",
               "post_memoryTimer_gt_10_gate_positive", "post_memoryTimer_ge_15_gate_full",
               "memory_timer_reset", "memory_formation_drive_positive"],
    "transport": ["transport_positive", "external_input_positive"],
    "fieldDepth": ["stable_D_min", "post_stabilityTimer_ge_120"],
    "baseline": ["stable_A_range", "stable_M_min", "stable_D_min", "stable_burst_lt_0p04",
                 "stability_predicate_all", "baseline_local_drive"],
    "externalInput": ["external_input_positive", "effective_external_blocked_by_S"],
    "structuralResistance": ["stable_A_range", "stable_M_min", "stable_D_min",
                             "stable_burst_lt_0p04", "stability_predicate_all",
                             "post_stabilityTimer_ge_120", "post_stabilityTimer_gt_120_gate_positive",
                             "post_stabilityTimer_ge_300_gate_full",
                             "structural_organization_build_positive"],
    "memoryTimerSeconds": ["preA_ge_memoryFormationThreshold", "post_memoryTimer_ge_10",
                           "post_memoryTimer_gt_10_gate_positive", "post_memoryTimer_ge_15_gate_full",
                           "memory_timer_reset"],
    "stabilityTimerSeconds": ["stable_A_range", "stable_M_min", "stable_D_min",
                              "stable_burst_lt_0p04", "stability_predicate_all",
                              "post_stabilityTimer_ge_120", "post_stabilityTimer_gt_120_gate_positive",
                              "post_stabilityTimer_ge_300_gate_full"],
    "burstEwma": ["external_input_positive", "burst_ewma_ge_0p04"],
    "activationExposure": ["external_input_positive", "preA_ge_memoryFormationThreshold"],
    "flowExposure": ["transport_positive"],
    "extentE": ["extent_positive", "external_input_positive"],
}

# Final qualified per-variable classifications (decided from full-corpus replay review).
# Classification refers to the 13 substrate state variables, not to policy success/failure.
CLASSIFICATIONS = {
    "activation": "SUBSTRATE_INTEGRITY_SUPPORTED",
    "memory": "SUBSTRATE_CONDITIONALLY_FUNCTIONAL",
    "transport": "SUBSTRATE_INTEGRITY_SUPPORTED",
    "fieldDepth": "SUBSTRATE_CONDITIONALLY_FUNCTIONAL",
    "baseline": "SUBSTRATE_INTEGRITY_SUPPORTED",
    "externalInput": "SUBSTRATE_INTEGRITY_SUPPORTED",
    "structuralResistance": "SUBSTRATE_CONDITIONALLY_FUNCTIONAL",
    "memoryTimerSeconds": "SUBSTRATE_INTEGRITY_SUPPORTED",
    "stabilityTimerSeconds": "INSUFFICIENT_EVIDENCE",
    "burstEwma": "SUBSTRATE_INTEGRITY_SUPPORTED",
    "activationExposure": "SUBSTRATE_INTEGRITY_SUPPORTED",
    "flowExposure": "SUBSTRATE_INTEGRITY_SUPPORTED",
    "extentE": "SUBSTRATE_INTEGRITY_SUPPORTED",
}

CLASSIFICATION_RATIONALE = {
    "activation": "One-step equation reconstructed to <=1.11e-16 on the target and <=2.22e-16 on extra cells; nonzero in all 800 post-steps of all 1,392 episodes, no exact-zero or clamp hits, positive response to target HARVEST impulses where observed. State dynamics supported.",
    "memory": "State update reconstructs within machine epsilon and is nonzero in every post-step; however the frozen observation path (float32 cast then log transform) maps 50.7%-57.0% of nonzero full-grid memory values to exact zero per run/condition (52.98% across all grid values), so observability is conditional on arm/preprocessing even though substrate state dynamics are supported.",
    "transport": "Flux-sum transport equation reconstructs exactly; nonzero on the grid in every episode and transport-positive condition occurs in all episodes. Exact zero on the target in some episodes reflects absence/neutralization of incoming flux, not a missing value; no clamp or nonfinite values.",
    "fieldDepth": "Own ledger/decay/diffusion update reconstructs within machine epsilon and is nonzero everywhere, but grid max never exceeds 0.0138 and target max never exceeds 0.00442, so stable_D_min=0.05 is never satisfied at any cell-step. Its downstream stability-gating role is therefore unrealized in this corpus; no equation discrepancy was found.",
    "baseline": "Local-drive/regional-pull/decay update reconstructs within machine epsilon; nonzero in all post-steps, active regional coupling and impulse response, no exact zeros or clamp hits on target.",
    "externalInput": "Correctly overwritten each step by accumulated HARVEST impulse (0.12 per HARVEST) and zero otherwise; exact raw replay and exact one-step equation residual. Exact-zero fractions are expected for an event-driven input field, not missing data or a defect.",
    "structuralResistance": "Recenter and impulse/rate-loss terms are exact and active; however organization_build requires stability_gate>0, which is never reached because stable_D_min never occurs. The organization-build branch is unexercised, so structural build functionality is conditional while observed resistance dynamics are consistent.",
    "memoryTimerSeconds": "Exact update and reset behavior reconstructed; increments above preA>=0.012 and resets to zero on qualification failure; memory gate reaches positive and full ramp in every episode. Raw recovery logs confirm exact target timer values where available.",
    "stabilityTimerSeconds": "Exactly zero at every target and grid cell-step in all 1,392 episodes; stability predicate never becomes true because stable_D_min=0.05 never occurs. The observed zeros are certain, but the increment/qualification branch is never exercised, leaving its active functional behavior unestablished by this corpus rather than discrepant.",
    "burstEwma": "EMA alpha=0.05 update reconstructs exactly, responds to HARVEST impulses, decays after input stops, and is nonzero at the target in all episodes; exact zero on unharvested grid cells is expected. No clamp or nonfinite values.",
    "activationExposure": "EMA alpha=min(1,dt/30) reconstructs exactly; nonzero in every episode, responds to target impulses and decays only when A falls; no exact zeros or clamp hits.",
    "flowExposure": "EMA alpha=min(1,dt/20) of absolute throughput reconstructs exactly; nonzero in every episode and active even where target transport is zero; no exact zeros or clamp hits.",
    "extentE": "Saturating extent ledger E <- 1-(1-E)*exp(-delta/10000) reconstructs exactly; increases at HARVEST extent cells, remains within [0,1], nonzero at the target in every episode, and shows exact-zero grid cells only where no extent has accrued.",
}

def load_records():
    path = HERE / "episode_audit_records.jsonl.gz"
    recs = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            recs.append(json.loads(line))
    return recs


def ep_key(rec):
    return f"{rec['run_group']}|{rec['condition']}|seed{rec['seed']}|{rec['config_id']}|d{rec['distance']}"


def raw_usability_for(rec):
    p = WORK / rec["raw_file"]
    out = {
        "raw_keys": None,
        "target_usable_logged": False,
        "target_usable_steps": None,
        "target_usable_pre_steps": None,
        "target_usable_fraction": None,
        "target_usable_runs": None,
        "max_target_usable_run_steps": None,
        "first_target_usable_step": None,
        "final_target_usable": None,
        "harvest_at_target_logged_steps": None,
        "harvest_at_target_while_usable_post_steps": None,
        "harvest_at_target_while_unusable_post_steps": None,
        "harvest_at_target_while_usable_pre_steps": None,
        "harvest_at_target_while_unusable_pre_steps": None,
        "raw_replay_target_harvest_mismatch": None,
    }
    with np.load(p) as d:
        out["raw_keys"] = sorted(d.files)
        harvest = d["harvest_at_target"].astype(bool) if "harvest_at_target" in d.files else None
        if harvest is not None:
            out["harvest_at_target_logged_steps"] = int(harvest.sum())
            out["raw_replay_target_harvest_mismatch"] = int(harvest.sum()) - int(rec["fields"]["activation"]["perturbation"]["target_impulse_steps"])
        if "target_usable" in d.files:
            u = d["target_usable"].astype(bool)
            out["target_usable_logged"] = True
            out["target_usable_steps"] = int(u.sum())
            out["target_usable_fraction"] = float(u.mean())
            out["first_target_usable_step"] = int(np.argmax(u) + 1) if u.any() else None
            out["final_target_usable"] = bool(u[-1])
            # runs of True
            runs = []
            cur = 0
            for b in u:
                if b: cur += 1
                elif cur:
                    runs.append(cur); cur = 0
            if cur: runs.append(cur)
            out["target_usable_runs"] = runs
            out["max_target_usable_run_steps"] = max(runs) if runs else 0
            if harvest is not None:
                out["harvest_at_target_while_usable_post_steps"] = int((harvest & u).sum())
                out["harvest_at_target_while_unusable_post_steps"] = int((harvest & (~u)).sum())
        if "target_usable_pre" in d.files and harvest is not None:
            up = d["target_usable_pre"].astype(bool)
            out["target_usable_pre_steps"] = int(up.sum())
            out["harvest_at_target_while_usable_pre_steps"] = int((harvest & up).sum())
            out["harvest_at_target_while_unusable_pre_steps"] = int((harvest & (~up)).sum())
    return out


def gather_usability(recs):
    cache = {}
    out = {}
    for rec in recs:
        key = ep_key(rec)
        rp = rec["raw_file"]
        if rp not in cache:
            cache[rp] = raw_usability_for(rec)
        out[key] = cache[rp]
    return out


def per_episode_identity(rec):
    return {"episode_key": ep_key(rec), "run_group": rec["run_group"],
            "evidence_tier": rec["evidence_tier"], "condition": rec["condition"],
            "seed": int(rec["seed"]), "config_id": rec["config_id"],
            "distance": int(rec["distance"]), "raw_file": rec["raw_file"],
            "raw_sha256": rec["raw_sha256"], "snapshot_file": rec["snapshot_file"],
            "timeline": rec["timeline"]}


def build_variable_dynamics(recs, usability):
    counts = Counter((r["run_group"], r["condition"], r["seed"]) for r in recs)
    variables = {}
    for fname in FIELD_NAMES:
        rows = []
        for rec in recs:
            f = rec["fields"][fname]
            key = ep_key(rec)
            ev = {k: rec["activation_events"].get(k) for k in EVENTS_FOR_VAR[fname]}
            rows.append({
                **per_episode_identity(rec),
                "initial_grid": f["initial_grid"],
                "initial_target": f["initial_target"],
                "grid": f["grid"],
                "target": f["target"],
                "perturbation_and_recovery": f["perturbation"],
                "activation_satisfaction": ev,
            })
        variables[fname] = {
            "symbol": SHORT[fname],
            "classification": CLASSIFICATIONS.get(fname),
            "classification_rationale": CLASSIFICATION_RATIONALE.get(fname),
            "per_episode": rows,
        }
    return {
        "artifact": "UTD_SUBSTRATE_VARIABLE_DYNAMICS_SUMMARY",
        "scope": "All 13 substrate state variables reconstructed from frozen snapshots by deterministic replay of logged actions; every episode listed separately (no seed pooling).",
        "timestamp_timeline": "Snapshot = post-dwell t=0 (global step 400). 800 logged receiver actions (global steps 401..1200). Initial snapshot grid/target stats are at timeline start. Metrics over post-action post-state steps 1..800.",
        "seeds_and_conditions": {
            "episode_count": len(recs),
            "total_steps": len(recs) * 800,
            "run_condition_seed_episode_counts": [
                {"run_group": rg, "condition": c, "seed": s, "n_episodes": n}
                for (rg, c, s), n in sorted(counts.items())
            ],
        },
        "definitions": {
            "exact_zero_fraction": "Count(state == 0.0) / state entries (grid: 800*1024; target: 800 post-steps).",
            "negligible_fraction_lt_1e-12": "Count(abs(state) < 1e-12) / entries; distinct from exact zero.",
            "below_threshold_fraction": "Count(state < variable audit_threshold) / entries.",
            "zero_transitions": "Count of adjacent post-state zero/nonzero flips. Target includes snapshot-initial -> step1 transition. Grid counts per-cell flips across steps.",
            "max_zero_run_steps / max_nonzero_run_steps": "Longest consecutive post-state run of exact zero / exact nonzero on each cell/target timeline.",
            "perturbation_and_recovery": "Impulse perturbation is HARVEST impulse 0.12 + extent block at harvested cell, applied simultaneously to all agents' HARVEST. target_impulse_mean_delta/mean_abs_delta/max_abs_delta are post-pre field differences on step of impulse at target. off_target_impulse_* aggregate all harvested non-target cells. target_lag1_* are post-pre differences at target one step after a target impulse. post_last_target_impulse and post_last_harvest_global record tail/recovery after last target impulse / last receiver HARVEST action (None where no event or no subsequent steps).",
            "activation_satisfaction": "Grid cell-step counts and first occurrence for exact gate/condition predicates; see activation_condition_audit.json for formulas. Mechanisms reconstructed one-step in equation_reconstruction.json / activation_condition_audit.json.",
        },
        "variables": variables,
    }


ACTIVATION_DEFINITIONS = {
    "external_input_positive": {
        "predicate": "externalInput_after > 0 iff at least one agent executes HARVEST at that cell in that step; magnitude 0.12 per HARVEST event",
        "source": "ma_env.step harvest ext[i][(x,y)] += impulse_magnitude (default 0.12)",
    },
    "preA_ge_memoryFormationThreshold": {
        "predicate": "pre-step activation A >= 0.012 (JParams.memoryFormationThreshold)",
        "effect": "memoryTimerSeconds increments by dt=0.25; else memoryTimerSeconds reset to 0",
    },
    "post_memoryTimer_ge_10": {
        "predicate": "post-step memoryTimerSeconds >= 10.0 (memoryQualificationSeconds)",
        "effect": "memoryGate = min(1, max(0,(timer-10)/5)) begins positive (ramp 5 s)",
    },
    "post_memoryTimer_gt_10_gate_positive": {
        "predicate": "post-step memoryTimerSeconds > 10.0",
        "effect": "strictly positive memoryGate; memory formation can contribute",
    },
    "post_memoryTimer_ge_15_gate_full": {
        "predicate": "post-step memoryTimerSeconds >= 15.0 (qualification+ramp)",
        "effect": "memoryGate == 1.0",
    },
    "memory_timer_reset": {
        "predicate": "preA < 0.012 AND pre memoryTimerSeconds > 0",
        "effect": "timer forced back to 0",
    },
    "memory_formation_drive_positive": {
        "predicate": "reconstructed probe: preA > 0.012 AND post memoryTimerSeconds > 10 AND preM < 2.0",
        "effect": "positive memory saturation formation term in dM; this is a probe condition, not an exclusive causal test because dM also includes forgetting/anti-diffusion/diffusion",
    },
    "stable_A_range": {
        "predicate": "0.08 <= preA <= 1.0 (sStableActivationMin/Max)",
    },
    "stable_M_min": {
        "predicate": "preM >= 0.03 (sStableMemoryMin)",
    },
    "stable_D_min": {
        "predicate": "preD >= 0.05 (sStableDepthMin)",
    },
    "stable_burst_lt_0p04": {
        "predicate": "post-step burstEwma < 0.04 (sBurstRateThreshold)",
    },
    "stability_predicate_all": {
        "predicate": "stable_A_range AND stable_M_min AND stable_D_min AND stable_burst_lt_0p04 (evaluated with post burstEwma; stable A/M/D on pre-state)",
        "effect": "if true stabilityTimerSeconds increments by dt=0.25; else reset to 0",
    },
    "post_stabilityTimer_ge_120": {
        "predicate": "post-step stabilityTimerSeconds >= 120.0 (sStabilityQualificationSeconds)",
        "effect": "stabilityGate begins positive (ramp 180 s)",
    },
    "post_stabilityTimer_gt_120_gate_positive": {
        "predicate": "post-step stabilityTimerSeconds > 120.0",
        "effect": "strictly positive stabilityGate; structural resistance organization build can be nonzero if organization>0 and S<1 and coherence_gate>0",
    },
    "post_stabilityTimer_ge_300_gate_full": {
        "predicate": "post-step stabilityTimerSeconds >= 300.0 (qualification+ramp)",
        "effect": "stabilityGate == 1.0",
    },
    "structural_organization_build_positive": {
        "predicate": "reconstructed probe: post stabilityTimerSeconds > 120 AND preM>0 AND preD>0 AND preS<1",
        "effect": "organization_build = sBuildGain * organization * stabilityGate * coherenceGate * (1-preS) positive iff actual stabilityGate>0 and coherenceGate>0 too; expected magnitude reconstructed explicitly (see responses)",
    },
    "effective_external_blocked_by_S": {
        "predicate": "externalInput_after > 0 AND pre structlocationResistance S > 0",
        "effect": "effective_external = external * (1 - sResistanceRho*s), rho=0.60; blocking is proportional, not binary unless S=1",
    },
    "burst_ewma_ge_0p04": {
        "predicate": "post-step burstEwma >= 0.04",
        "effect": "rate_loss = 1.5*(burstEwma-0.04)^2 subtracts from dS and burstEwma>=0.04 violates stability predicate",
    },
    "transport_positive": {
        "predicate": "post-step transport (incoming flux field) > 0",
        "effect": "transport stores incoming flux computed from pre-state, not an ODE accumulator",
    },
    "extent_positive": {
        "predicate": "post-step extentE > 0",
        "effect": "extentE updated by ext blocks: E <- 1-(1-E)*exp(-extentDelta/extentK), extentK=10000; snapshot already has >0 at one cell so condition can be inherited rather than newly created",
    },
}
ACTIVATION_DEFINITIONS["effective_external_blocked_by_S"]["predicate"] = ACTIVATION_DEFINITIONS["effective_external_blocked_by_S"]["predicate"].replace("structlocationResistance", "structuralResistance")

MECHANISM_DEFINITIONS = {
    "external_impulse_to_activation": {
        "condition": "externalInput > 0 at target/reconstructed cell",
        "expected_response": "activation input drive term = effective_external * susceptibility, effective_external = external*(1-0.60*S), susceptibility = 0.15+0.35*M/(1+M)+0.20*D/(1+D)+0.20*B/(1+B)+0.05*aspect_gate (aspectExposure=0); full dA adds 0.75*transport_drive - dissipation + response_gain*input_drive; recorded 'expected_derivative' is dA, mechanism_term is input_drive",
        "actual_response_definition": "post-step A - pre-step A at the condition cell",
        "note": "Even with nonzero input, dA can be negative because dissipation/transport decay; discrepancy is actual delta minus reconstructed expected dA (should be 0 within float rounding).",
    },
    "memory_gate_qualification": {
        "condition": "preA >= 0.012 AND post memoryTimerSeconds >= 10 at reconstructed cell",
        "expected_response": "dM reconstructed from saturation/forgetting/anti_diffusion/diffusion terms",
        "actual_response_definition": "post-step M - pre-step M",
    },
    "memory_formation_drive": {
        "condition": "preA > 0.012 AND post memoryTimerSeconds > 10 AND preM < 2.0",
        "expected_response": "dM; mechanism_term is memory saturation formation term (memory_formation_term * (1-M/2))",
        "actual_response_definition": "post-step M - pre-step M",
    },
    "stability_gate_qualification": {
        "condition": "post stabilityTimerSeconds > 120",
        "expected_response": "dS; mechanism_term is organization_build",
        "actual_response_definition": "post-step S - pre-step S",
        "missing_if_no_occurrence": "No cell-step in reconstructed trajectories satisfied this condition.",
    },
    "stability_structural_build": {
        "condition": "stabilityGate > 0 AND organization_build > 0",
        "expected_response": "organization_build component of dS",
        "actual_response_definition": "post-step S - pre-step S",
    },
    "depth_ledger_drive": {
        "condition": "depth_ledger * depth_growth_factor > 0",
        "expected_response": "dD; mechanism_term is ledger*growth_factor",
        "actual_response_definition": "post-step D - pre-step D",
    },
    "baseline_local_drive": {
        "condition": "baseline_local_drive > 0",
        "expected_response": "dB; mechanism_term is local_drive",
        "actual_response_definition": "post-step B - pre-step B",
    },
}

MISSING_DATA_BY_RUN = {
    "original_stage5_eval": {
        "raw_logged": ["obs_input", "actions", "receiver_positions", "sender_positions", "reward_total", "reward_harvest", "reward_recovery", "reward_survival", "reward_degradation", "target_usable", "target_A", "target_M", "target_D", "target_B", "target_S", "target_resource", "harvest_at_target"],
        "not_logged": ["full-grid state for any of 13 variables", "memoryTimerSeconds/stabilityTimerSeconds/burstEwma/activationExposure/flowExposure/extentE trajectories", "obs_processed after running normalizer", "action probabilities/logits", "sender_actions (reconstructed schedule)", "target pre-step fields separately from post-step logged fields", "resource full grid"],
        "observation_layout": "32-dim UTD raw observations for A_H1/A_H3/A_H5/F_H5, BLIND for C_H1/C_H5, scrambled-full for E_H1, scalar-P padded for B_H1; H=1/3/5 history stored flattened; per-feature RunningNormalizer applied by policy after logging.",
    },
    "corrective_pilot_final_pilot3_validation": {
        "raw_logged": ["obs_input", "actions", "receiver_positions", "target_usable", "harvest_at_target", "target_A", "target_M", "target_resource", "reward_objective", "reward_original", "harvest_credited", "reward_recovery"],
        "not_logged": ["full-grid state", "target D/B/S trajectories", "sender_positions", "sender_actions (reconstructed schedule)", "memoryTimerSeconds/stabilityTimerSeconds/burstEwma/activationExposure/flowExposure/extentE", "obs_processed after log preprocessing", "action probabilities/logits", "resource full grid"],
        "observation_layout": "UTD_RAW/SCRAMBLED/SCRAMBLED_RANDOM use 32-dim UTD blocks; BLIND zeros blocks; PRIVILEGED uses target-relative displacement/distance/position/constant layout; SCALAR uses scalar-P channel padded to 32; log preprocessing applied in receiver_v2 after logging and casts to float32 first.",
    },
    "recovery_incentive_isolation": {
        "raw_logged": ["obs_input", "obs_processed", "action_probs", "action_logits", "actions", "sender_actions", "pre_pos_receiver", "post_pos_receiver", "pre_pos_sender", "post_pos_sender", "reward_objective", "reward_original", "harvest_credited", "harvest_original", "reward_recovery", "reward_survival", "reward_degradation", "shaping_reward", "target_usable_pre", "target_usable", "at_target_pre", "at_target_post", "harvest_at_target", "target_discovered_post", "receiver_recovery_eligible", "receiver_M_post", "receiver_A_post", "target_A_pre", "target_M_pre", "target_D_pre", "target_B_pre", "target_S_pre", "target_A_post", "target_M_post", "target_D_post", "target_B_post", "target_S_post", "target_resource", "target_distance_pre", "target_distance_post", "initial_target_usable"],
        "not_logged": ["full-grid state", "memoryTimerSeconds/stabilityTimerSeconds/burstEwma/activationExposure/flowExposure/extentE", "resource full grid", "per-step receiver/sender positions beyond pre/post fields are present"],
        "observation_layout": "PRIVILEGED target-relative displacement/distance/position/constant layout; obs_processed equals obs_input (identity), verified.",
    },
    "exploratory": {
        "raw_logged": ["obs_input", "actions", "receiver_positions", "reward_objective", "reward_original", "harvest_credited", "reward_recovery", "target_usable", "harvest_at_target", "target_A", "target_M", "target_resource"],
        "not_logged": ["full-grid state", "target D/B/S", "sender_positions", "sender_actions (reconstructed schedule)", "timers/exposures/burst/extent", "obs_processed", "action probabilities/logits", "resource full grid"],
        "observation_layout": "Condition-dependent: UTD_RAW/BLIND/SCRAMBLED_RANDOM or PRIVILEGED/SCALAR; see original/final notes for layouts.",
    },
}

def _event_for_audit(ev):
    return {
        "cell_steps": ev["cell_steps"],
        "steps_with_condition": ev["steps_with_condition"],
        "first_step": ev["first_step"],
        "first_cell": ev["first_cell"],
        "last_step": ev["last_step"],
    }


def _responses_for_audit(resp):
    out = {}
    for name, v in resp.items():
        if v.get("reconstructed_condition_cell_steps", 0) == 0:
            out[name] = {
                "status": v.get("status"),
                "reconstructed_condition_cell_steps": 0,
                "first_occurrence": None,
                "missing_data_note": "Condition did not occur in target + sampled reconstructed cells; expected/actual response cannot be quantified for this mechanism from this episode. This is an absence of condition occurrence, not zero expected response.",
            }
        else:
            out[name] = {k: v[k] for k in v if k != "status"}
    return out


def build_activation(recs, usability):
    per_ep = []
    # summaries keyed by (run, condition, seed) - never pooled across seeds
    sum_by_seed = {}
    for rec in recs:
        key = ep_key(rec)
        row = {
            **per_episode_identity(rec),
            "events": {k: _event_for_audit(v) for k, v in rec["activation_events"].items()},
            "mechanism_responses": _responses_for_audit(rec["activation_responses"]),
            "diagnostics": rec["activation_diagnostics"],
            "target_activation_below_0p012_fraction": rec["fields"]["activation"]["target"]["below_threshold_fraction"],
            "target_stability_timer_min": rec["fields"]["stabilityTimerSeconds"]["target"]["min"],
            "target_stability_timer_max": rec["fields"]["stabilityTimerSeconds"]["target"]["max"],
        }
        per_ep.append(row)
        skey = (rec["run_group"], rec["condition"], rec["seed"])
        agg = sum_by_seed.setdefault(skey, {
            "run_group": rec["run_group"], "condition": rec["condition"], "seed": int(rec["seed"]),
            "n_episodes": 0,
            "event_episode_occurrences": defaultdict(int),
            "event_total_cell_steps": defaultdict(int),
            "event_min_first_step": {},
            "mechanism_episode_occurrences": defaultdict(int),
            "mechanism_total_reconstructed_cell_steps": defaultdict(int),
            "mechanism_max_abs_discrepancy": defaultdict(float),
            "mechanism_max_abs_equation_residual": defaultdict(float),
        })
        agg["n_episodes"] += 1
        for en, ev in rec["activation_events"].items():
            if ev["cell_steps"] > 0:
                agg["event_episode_occurrences"][en] += 1
                agg["event_total_cell_steps"][en] += int(ev["cell_steps"])
                fs = ev["first_step"]
                if fs is not None and (en not in agg["event_min_first_step"] or fs < agg["event_min_first_step"][en]):
                    agg["event_min_first_step"][en] = fs
        for mn, mv in rec["activation_responses"].items():
            n = mv.get("reconstructed_condition_cell_steps", 0)
            if n > 0:
                agg["mechanism_episode_occurrences"][mn] += 1
                agg["mechanism_total_reconstructed_cell_steps"][mn] += int(n)
                agg["mechanism_max_abs_discrepancy"][mn] = max(agg["mechanism_max_abs_discrepancy"][mn],
                                                                 float(mv.get("discrepancy_max_abs", 0.0)))
                agg["mechanism_max_abs_equation_residual"][mn] = max(agg["mechanism_max_abs_equation_residual"][mn],
                                                                      float(mv.get("equation_residual_max_abs", 0.0)))
    summaries = []
    for skey in sorted(sum_by_seed):
        agg = sum_by_seed[skey]
        agg = dict(agg)
        for k in ("event_episode_occurrences", "event_total_cell_steps",
                  "mechanism_episode_occurrences", "mechanism_total_reconstructed_cell_steps"):
            agg[k] = dict(sorted(agg[k].items()))
        for k in ("mechanism_max_abs_discrepancy", "mechanism_max_abs_equation_residual"):
            agg[k] = {kk: vv for kk, vv in sorted(agg[k].items()) if vv > 0.0}
        summaries.append(agg)
    return {
        "artifact": "UTD_ACTIVATION_CONDITION_AUDIT",
        "scope": "Exact reconstructed activation/gating/timer conditions across all 1392 episodes; per-episode occurrence/first occurrence plus responses; per-seed descriptive summaries without pooling seeds.",
        "definitions": ACTIVATION_DEFINITIONS,
        "mechanism_response_definitions": MECHANISM_DEFINITIONS,
        "counting_rule": "Events are counted over all 1024 grid cells per step using post-step states except predicates explicitly labelled preA/preM/preD/preS. Mechanism responses are reconstructed at the target cell on all 800 steps and at up to 2 extra sampled cells per step where inputs were available from deterministic replay.",
        "missing_data": {
            "logged_vs_reconstructed": "Most raw files do not log full-grid substrate fields/timers/exposures. Activation occurrences and responses are reconstructed deterministically from frozen snapshots + logged actions using the frozen equations; where raw logged fields exist, replay matches every logged step exactly (see numerical_integrity_audit.json).",
            "by_run": MISSING_DATA_BY_RUN,
            "never_impute_missing_as_zero": True,
            "unquantifiable_response_conditions": "Where reconstructed_condition_cell_steps == 0, response is recorded as missing/not-applicable rather than zero; where raw lacks fields, nothing is inferred from field names or filled with zero.",
        },
        "per_seed_summaries": summaries,
        "per_episode": per_ep,
    }


def build_coupling(recs):
    per_ep = []
    for rec in recs:
        key = ep_key(rec)
        fields = rec["fields"]
        diag = rec["activation_diagnostics"]
        ev = rec["activation_events"]
        resp = rec["activation_responses"]
        pert = {fn: fields[fn]["perturbation"] for fn in FIELD_NAMES}
        row = {
            **per_episode_identity(rec),
            "actions": rec["actions"],
            "diagnostics": diag,
            "perturbation_all_fields": pert,
            "selected_events": {k: _event_for_audit(ev[k]) for k in (
                "external_input_positive", "preA_ge_memoryFormationThreshold",
                "post_memoryTimer_ge_10", "post_memoryTimer_gt_10_gate_positive",
                "memory_formation_drive_positive", "stable_A_range", "stable_M_min",
                "stable_D_min", "stable_burst_lt_0p04", "stability_predicate_all",
                "post_stabilityTimer_ge_120", "post_stabilityTimer_gt_120_gate_positive",
                "structural_organization_build_positive", "effective_external_blocked_by_S",
                "burst_ewma_ge_0p04", "transport_positive", "extent_positive",
                "memory_timer_reset") if k in ev},
            "mechanism_responses": {k: ({kk: vv for kk, vv in v.items() if kk != "status"})
                                    if v.get("reconstructed_condition_cell_steps", 0) > 0 else
                                    {"status": v.get("status"), "reconstructed_condition_cell_steps": 0,
                                     "note": "missing response because exact condition occurrence did not occur in reconstructed cells"}
                                    for k, v in resp.items()},
            "zero_input_vs_zero_response": {
                "target_impulse_steps": rec["actions"]["target_impulse_steps"],
                "off_target_impulse_cell_steps": rec["actions"]["off_target_impulse_cell_steps"],
                "external_input_positive_cell_steps": ev["external_input_positive"]["cell_steps"],
                "zero_input_at_target_episode": rec["actions"]["target_impulse_steps"] == 0,
                "zero_input_anywhere_episode": (rec["actions"]["target_impulse_steps"] == 0 and
                                                rec["actions"]["off_target_impulse_cell_steps"] == 0),
                "target_A_mean_delta_on_impulse_steps": pert["activation"]["target_impulse_mean_delta"],
                "target_A_mean_abs_delta_on_impulse_steps": pert["activation"]["target_impulse_mean_abs_delta"],
                "off_target_A_mean_delta_on_impulse_cell_steps": pert["activation"]["off_target_impulse_mean_delta"],
                "note": "Zero input is recorded separately from a response that is absent or negative when input is nonzero; nonzero input can produce negative net A delta via dissipation/decay.",
            },
        }
        per_ep.append(row)
    # per-seed summary (no seed pooling)
    seed_summary = {}
    for rec in recs:
        skey = (rec["run_group"], rec["condition"], rec["seed"])
        s = seed_summary.setdefault(skey, {
            "run_group": rec["run_group"], "condition": rec["condition"], "seed": int(rec["seed"]),
            "n_episodes": 0, "target_impulse_steps": 0, "off_target_impulse_cell_steps": 0,
            "episodes_with_any_target_impulse": 0,
            "episodes_where_receiver_harvest_some_place": 0,
            "max_abs_S_on_external_cells": 0.0,
            "min_effective_external_factor_when_external_present": None,
            "episodes_with_stability_timer_gt_0": 0,
            "episodes_with_stability_gate_positive": 0,
            "episodes_with_structural_build_positive": 0,
            "episodes_with_memory_gate_positive": 0,
            "episodes_with_burst_ge_0p04": 0,
            "episodes_target_harvest_while_unusable_post": 0,
        })
        s["n_episodes"] += 1
        s["target_impulse_steps"] += rec["actions"]["target_impulse_steps"]
        s["off_target_impulse_cell_steps"] += rec["actions"]["off_target_impulse_cell_steps"]
        if rec["actions"]["target_impulse_steps"] > 0: s["episodes_with_any_target_impulse"] += 1
        if rec["actions"]["harvest_steps_receiver"] > 0: s["episodes_where_receiver_harvest_some_place"] += 1
        s["max_abs_S_on_external_cells"] = max(s["max_abs_S_on_external_cells"],
                                               rec["activation_diagnostics"]["max_S_on_external_cells"])
        ef = rec["activation_diagnostics"]["min_effective_external_factor"]
        if rec["activation_events"]["external_input_positive"]["cell_steps"] > 0:
            s["min_effective_external_factor_when_external_present"] = (
                ef if s["min_effective_external_factor_when_external_present"] is None
                else min(s["min_effective_external_factor_when_external_present"], ef))
        if rec["activation_events"]["stability_predicate_all"]["cell_steps"] > 0:
            s["episodes_with_stability_timer_gt_0"] += 1
        if rec["activation_events"]["post_stabilityTimer_gt_120_gate_positive"]["cell_steps"] > 0:
            s["episodes_with_stability_gate_positive"] += 1
        if rec["activation_events"]["structural_organization_build_positive"]["cell_steps"] > 0:
            s["episodes_with_structural_build_positive"] += 1
        if rec["activation_events"]["post_memoryTimer_gt_10_gate_positive"]["cell_steps"] > 0:
            s["episodes_with_memory_gate_positive"] += 1
        if rec["activation_events"]["burst_ewma_ge_0p04"]["cell_steps"] > 0:
            s["episodes_with_burst_ge_0p04"] += 1
        # target harvest while unusable post from raw usability if available
        s["_temp_key"] = ep_key(rec)
    return {
            "artifact": "UTD_COUPLING_PROPAGATION_AUDIT",
            "scope": "Coupling, simultaneous/sequential activation, perturbation propagation, suppression/decay, and blocking across all episodes; distinguishes zero input from absent response despite nonzero input.",
            "coupling_map": {
                "externalInput -> activation": "dA = response_gain*effective_external*susceptibility + 0.75*transport_drive - dissipation. effective_external = external*(1 - 0.60*structuralResistance). Susceptibility depends on M, D, B (and aspect, which is zero).",
                "activation <-> memory": "dM includes formation saturation*gate, forgetting decay (A/3), anti-diffusion (-0.15*formationGain*A/(1+A)*memLap), and diffusion 0.25*memoryDiffusionGain*memLap; memory feeds back into dA susceptibility/response/dissipation and transport modifier.",
                "activation/memory -> fieldDepth": "dD = depth_ledger*growth_factor - depth_decay + depth_diffusion; ledger depends on activationExposure, memory, flowExposure, aspect(=0), extentE, organization, regional baseline.",
                "activation/memory/depth -> baseline": "dB = local_drive(A,M,D) + regional_pull(regional_b - B)*rate - decay; regional_b is mean persistent contribution of 3x3 Moore neighborhood.",
                "baseline/memory/depth/activation -> structuralResistance": "dS = organization_build*gates + recenter - impulse_loss - rate_loss; organization_build requires stabilityTimer>120 ramp, coherence_gate>0, organization=min(M/(1+M),D/(1+D)), S<1. Recenter rate=0.25/(6*3600)=1/86400. impulse_loss=12*max(0,impulse-0.06)^2 is active whenever external impulse 0.12; rate_loss uses burstEwma>0.04. Structural build is therefore gated by stabilityTimer qualification.",
                "transport": "transport = incoming flux sum over neighboring cells (with default v3FieldDepthRadius=0, radius=1 admits only the four cardinal neighbors because diagonal distance sqrt(2)>1); post transport field is overwritten by max(0,incoming) each step; feeds dA*0.75.",
                "exposures/extent": "activationExposure, flowExposure, burstEwma are scalar EMAs per cell; extentE accumulates harvest extent blocks per cell. extentE does not feed back into dA/M/D/B/S except depth ledger extent term (depthLedgerExtentGain*extentE).",
                "resource coupling": "Resource does not enter substrate equations directly; it is observed and feeds reward and regen uses post-step 1/(1+A+D). HARVEST depletes resource by yield 0.1 and applies substrate impulse 0.12 + extent block=1 at harvested cell simultaneously.",
            },
            "simultaneous_vs_sequential_note": "All cells integrate synchronously from the same pre-step state each step (double-buffered); HARVEST impulses and extent blocks are accumulated before integration and applied simultaneously to all agents' actions; resource regeneration uses post-step A/D; timer/gate updates use pre-step A/M/D and post-step burstEwma.",
            "per_seed_summaries": [],
            "per_episode": per_ep,
        }


def _finalize_coupling(payload, recs, usability):
    seeds = {}
    for rec in recs:
        skey = (rec["run_group"], rec["condition"], rec["seed"])
        s = seeds.setdefault(skey, {
            "run_group": rec["run_group"], "condition": rec["condition"], "seed": int(rec["seed"]),
            "n_episodes": 0, "target_impulse_steps": 0, "off_target_impulse_cell_steps": 0,
            "episodes_with_any_target_impulse": 0, "episodes_where_receiver_harvest_some_place": 0,
            "max_abs_S_on_external_cells": 0.0,
            "min_effective_external_factor_when_external_present": None,
            "episodes_with_stability_timer_increment": 0,
            "episodes_with_stability_gate_positive": 0,
            "episodes_with_structural_build_positive": 0,
            "episodes_with_memory_gate_positive": 0,
            "episodes_with_burst_ge_0p04": 0,
            "episodes_target_harvest_while_unusable_post": 0,
            "episodes_target_harvest_while_unusable_pre": 0,
        })
        s["n_episodes"] += 1
        s["target_impulse_steps"] += rec["actions"]["target_impulse_steps"]
        s["off_target_impulse_cell_steps"] += rec["actions"]["off_target_impulse_cell_steps"]
        if rec["actions"]["target_impulse_steps"] > 0: s["episodes_with_any_target_impulse"] += 1
        if rec["actions"]["harvest_steps_receiver"] > 0: s["episodes_where_receiver_harvest_some_place"] += 1
        s["max_abs_S_on_external_cells"] = max(s["max_abs_S_on_external_cells"],
                                               rec["activation_diagnostics"]["max_S_on_external_cells"])
        if rec["activation_events"]["external_input_positive"]["cell_steps"] > 0:
            ef = rec["activation_diagnostics"]["min_effective_external_factor"]
            s["min_effective_external_factor_when_external_present"] = (
                ef if s["min_effective_external_factor_when_external_present"] is None
                else min(s["min_effective_external_factor_when_external_present"], ef))
        if rec["activation_events"]["stable_A_range"]["cell_steps"] > 0 and rec["activation_events"]["stability_predicate_all"]["cell_steps"] > 0:
            s["episodes_with_stability_timer_increment"] += 1
        if rec["activation_events"]["post_stabilityTimer_gt_120_gate_positive"]["cell_steps"] > 0:
            s["episodes_with_stability_gate_positive"] += 1
        if rec["activation_events"]["structural_organization_build_positive"]["cell_steps"] > 0:
            s["episodes_with_structural_build_positive"] += 1
        if rec["activation_events"]["post_memoryTimer_gt_10_gate_positive"]["cell_steps"] > 0:
            s["episodes_with_memory_gate_positive"] += 1
        if rec["activation_events"]["burst_ewma_ge_0p04"]["cell_steps"] > 0:
            s["episodes_with_burst_ge_0p04"] += 1
        u = usability[ep_key(rec)]
        if (u.get("harvest_at_target_while_unusable_post_steps") or 0) > 0:
            s["episodes_target_harvest_while_unusable_post"] += 1
        if (u.get("harvest_at_target_while_unusable_pre_steps") or 0) > 0:
            s["episodes_target_harvest_while_unusable_pre"] += 1
    payload["per_seed_summaries"] = [seeds[k] for k in sorted(seeds)]
    return payload


def build_numerical(recs, run_meta):
    per_ep = []
    for rec in recs:
        nc = rec["numerical_comparison"]
        per_ep.append({
            **per_episode_identity(rec),
            "raw_target_fields": nc["raw_target_fields"],
            "raw_pre_target_fields": nc["raw_pre_target_fields"],
            "observation_replay": nc["observation_replay"],
            "sender_actions_logged": nc["sender_actions_logged"],
            "sender_action_mismatch_steps": nc["sender_action_mismatch_steps"],
            "raw_position_logged": nc["raw_position_logged"],
            "position_mismatch_steps_optional": nc["position_mismatch_steps_optional"],
            "receiver_position_mismatch_steps": nc["receiver_position_mismatch_steps"],
            "sender_position_mismatch_steps": nc["sender_position_mismatch_steps"],
            "observation_float32_and_log_concealment": nc["observation_float32_underflow"],
        })
    return {
        "artifact": "UTD_NUMERICAL_INTEGRITY_AUDIT",
        "scope": "Precision, dtype, observation preprocessing concealment, replay comparisons, clipping/nonfinite checks, and reconstruction residuals. Separate from policy/reward performance.",
        "implementation_and_precision": {
            "executed_backend": "accelerated_backend/accelerated_substrate.py AccelGrid/_cell_step Numba float64, fastmath=False, single-threaded during this audit (NUMBA_NUM_THREADS=1); accelerate parallel path validated bit-equal to serial.",
            "reference_equations": "UTD_STAGE_C_CALIBRATION/scripts/java_faithful_substrate.py JParams/Grid/State; parameter defaults read from JParams and executed via make_ma_env('A', seed=0, max_steps=1200).",
            "executed_impulse_magnitude": 0.12,
            "executed_harvest_yield": 0.1,
            "reference_default_impulse_magnitude_in_unused_faithful_marl_env": 0.037,
            "executed_observation_raw_float32": "Raw observations are cast np.float32 before logging/transform; original Stage 5 additionally applies RunningNormalizer float32 mean/std and clip(-10,10); corrective final conditions apply receiver_v2 preprocessing (log transform for UTD/SCALAR/BLIND/SCRAMBLED arms, identity for PRIVILEGED).",
            "observation_log_transform_formula": "T(x)=sign(x)*log10(1+|x|/1e-8)/8 applied AFTER casting raw observation to float32 (preflight/scalar_observation_wrapper.py log_transform/transform_utd_observation). For positive float32 x <= 1.110223e-24, 1+|x|/1e-8 rounds to 1.0 in float64, so T(x) returns exact 0.0; values are lost even though log transform is monotonic in exact arithmetic.",
            "frozen_snapshot_dtype": "float64 grid/resource snapshots (32x32; 13x32x32 state); logged raw target scalars are float32 in original/final and float64 pre/post in recovery; target_resource float32.",
            "replay_parity_tests": {
                "reference_vs_accelerated_snapshot_C1v_5_steps_including_impulse_max_abs_diff": 0.0,
                "parallel_vs_serial_integrate_step_bit_equal": True,
                "scalar_reconstruct_vs_accelerated_all_1024_cells_5_steps_max_abs_diff": 0.0,
                "note": "These tests were executed in-memory on the frozen C1v snapshot; no protected file was modified.",
            },
        },
        "event_replay_integrity": run_meta,
        "logging_gaps": MISSING_DATA_BY_RUN,
        "per_episode": per_ep,
    }


def build_reconstruction(recs):
    per_ep = []
    for rec in recs:
        rc = rec["reconstruction"]
        per_ep.append({
            **per_episode_identity(rec),
            "target_steps_reconstructed": rc["target_steps_reconstructed"],
            "target_max_abs_residual_by_field": rc["target_max_abs_residual_by_field"],
            "target_steps_residual_gt_1e-12_by_field": rc["target_steps_residual_gt_1e-12_by_field"],
            "extra_cells_reconstructed": rc["extra_cells_reconstructed"],
            "extra_cells_max_abs_residual": rc["extra_cells_max_abs_residual"],
            "nonfinite_reconstruction_values": rc["nonfinite_reconstruction_values"],
            "target_terms_summary": rc["target_terms_summary"],
            "mechanism_responses": _responses_for_audit(rec["activation_responses"]),
        })
    return {
        "artifact": "UTD_EQUATION_RECONSTRUCTION",
        "scope": "Pure-Python scalar re-expression of all 13 frozen state update equations used as in-memory one-step probe; reconstructed from restored snapshot pre-state, logged receiver actions, reconstructed sender schedule, and logged positions; no coefficients fitted or introduced.",
        "method": {
            "source_equivalence": "reconstruct_substrate.reconstruct_cell follows accelerated_substrate._cell_step operation order and frozen java_faithful_substrate equations; verified bit-exact against accelerated backend on all 1024 cells over 5 steps on C1v including impulse.",
            "inputs_used": "pre-step 13-field state from deterministic replay; impulse/extent from logged HARVEST events; fixed JParams defaults.",
            "outputs_compared": "post-step backend state all 13 fields, both target (every step, every episode) and up to 2 extra selected cells per step (first occurrence of timer/gate/ledger conditions and harvested cells).",
            "impossible_reconstruction_rule": "A reconstruction is marked impossible if it is nonfinite or max abs residual vs backend post-state > 1e-12 on any field. No source/checkpoint coefficients were changed.",
        },
        "equation_terms_inventory": {
            "activation": "dA = response_gain*input_drive + 0.75*transport_drive - dissipation; post clamp [0, v2ClampMax=4]",
            "memory": "dM = formation_saturation + forgetting + anti_diffusion + diffusion_m; post clamp [0,4]",
            "transport": "post transport = max(0, incoming flux over neighbors; default v3FieldDepthRadius=0 gives cardinal 4-neighborhood, softer radius/depth modifier still applied); clamp lower 0, no upper clamp",
            "fieldDepth": "dD = depth_ledger*growth_factor - depth_decay + depth_diffusion; post clamp [0,4]",
            "baseline": "dB = baseline_local_drive + regional_pull - decay; post clamp [0,4]",
            "externalInput": "post externalInput = external impulse (sum 0.12 per HARVEST at cell); no decay, no clamp beyond nonnegative input",
            "structuralResistance": "dS = organization_build + recenter - impulse_loss - rate_loss; post clamp [0,1]",
            "memoryTimerSeconds": "increment dt=0.25 when preA>=0.012 else reset 0; no clamp",
            "stabilityTimerSeconds": "increment dt=0.25 when stable predicate true else reset 0; no clamp",
            "burstEwma": "EMA alpha=min(1,dt/5)=0.05 of positive impulse",
            "activationExposure": "EMA alpha=min(1,dt/30) of prevA (pre-step activation)",
            "flowExposure": "EMA alpha=min(1,dt/20) of abs_throughput (positive flux proxy)",
            "extentE": "E <- 1-(1-E)*exp(-extentDelta/10000) for extent blocks at cell; clamped [0,1]",
        },
        "per_episode": per_ep,
    }


def build_anomalies(recs, usability):
    rules = {
        "equation_residual_over_1e-12": "Any target reconstruction field max abs residual > 1e-12 or nonfinite count > 0.",
        "raw_replay_quantization_or_mismatch": "Any logged target field max_abs > 1e-4 or observation replay status mismatch (where applicable), sender action mismatch, or position mismatch > 0.",
        "target_harvest_while_unusable_post": "Logged harvest_at_target true while logged post target_usable false in at least one step.",
        "target_usable_never": "Logged target_usable false on all 800 steps.",
        "memory_observation_underflow_high": "Full-grid memory nonzero values lost to exact zero after float32 cast then frozen log transform >= 0.25 (only meaningful for UTD-field observation layouts; grid-level potential retained for all episodes).",
        "stability_gate_never_opens": "No grid cell ever satisfied post_stabilityTimer_ge_120 in the episode.",
        "target_impulse_with_zero_A_delta": "Target impulse steps >0 but target activation mean_abs_delta on impulse steps == 0 (absent response despite nonzero input).",
        "zero_transitions_nonzero": "Field zero-transition count > 0 (recorded for completeness, expected for threshold/timer reset dynamics).",
        "boundary_clamp_hits": "Any target value hits lower/upper clamp or grid boundary hits fraction > 0 (expected where fields clamp at 0/1/4).",
        "memory_non_depletion_zero_but_negligible": "Grid/target has exact zeros and also nonzero-but-below-1e-12 entries; cannot treat negligible as zero.",
    }
    entries = []
    for rec in recs:
        key = ep_key(rec)
        u = usability[key]
        flags = []
        rc = rec["reconstruction"]
        if max(rc["target_max_abs_residual_by_field"].values()) > 1e-12 or rc["nonfinite_reconstruction_values"] > 0:
            flags.append("equation_residual_over_1e-12")
        nc = rec["numerical_comparison"]
        bad_raw = False
        for k, v in nc["raw_target_fields"].items():
            if v["n"] and v["max_abs"] > 1e-4:
                bad_raw = True
        for k, v in nc["raw_pre_target_fields"].items():
            if v["n"] and v["max_abs"] > 1e-4:
                bad_raw = True
        orp = nc["observation_replay"]
        if orp["status"] in ("mismatch", "random_scramble_mismatch"):
            bad_raw = True
        if nc["receiver_position_mismatch_steps"] != 0:
            bad_raw = True
        if nc["sender_position_mismatch_steps"] not in (None, 0):
            bad_raw = True
        if nc["sender_action_mismatch_steps"] not in (None, 0):
            bad_raw = True
        if any(v not in (None, 0) for v in nc["position_mismatch_steps_optional"].values()):
            bad_raw = True
        if bad_raw:
            flags.append("raw_replay_quantization_or_mismatch")
        if (u.get("harvest_at_target_while_unusable_post_steps") or 0) > 0:
            flags.append("target_harvest_while_unusable_post")
        if u["target_usable_logged"] and u["target_usable_steps"] == 0:
            flags.append("target_usable_never")
        mem = rec["numerical_comparison"]["observation_float32_underflow"]["memory"]
        if mem["fraction_true_nonzero_lost_to_zero_after_f32_then_log"] is not None and mem["fraction_true_nonzero_lost_to_zero_after_f32_then_log"] >= 0.25:
            flags.append("memory_observation_underflow_high")
        if rec["activation_events"]["post_stabilityTimer_ge_120"]["cell_steps"] == 0:
            flags.append("stability_gate_never_opens")
        ap = rec["fields"]["activation"]["perturbation"]
        if ap["target_impulse_steps"] > 0 and ap["target_impulse_mean_abs_delta"] == 0:
            flags.append("target_impulse_with_zero_A_delta")
        any_zt = any(rec["fields"][fn]["grid"]["zero_transitions"] > 0 or rec["fields"][fn]["target"]["zero_transitions"] > 0 for fn in FIELD_NAMES)
        if any_zt:
            flags.append("zero_transitions_nonzero")
        any_clamp = any((rec["fields"][fn]["grid"]["boundary_hits_fraction"] or 0) > 0 or
                        (rec["fields"][fn]["target"]["boundary_hits_fraction"] or 0) > 0 for fn in FIELD_NAMES)
        if any_clamp:
            flags.append("boundary_clamp_hits")
        if flags:
            entries.append({
                **per_episode_identity(rec),
                "flags": flags,
                "target_usable": u,
                "summary": {
                    "target_impulse_steps": rec["actions"]["target_impulse_steps"],
                    "receiver_harvest_steps": rec["actions"]["harvest_steps_receiver"],
                    "target_stability_timer_max": rec["fields"]["stabilityTimerSeconds"]["target"]["max"],
                    "grid_stability_timer_max": rec["fields"]["stabilityTimerSeconds"]["grid"]["max"],
                    "memory_observation_loss_fraction_full_pipeline": mem["fraction_true_nonzero_lost_to_zero_after_f32_then_log"],
                    "target_A_final": rec["fields"]["activation"]["target"]["final"],
                    "target_M_final": rec["fields"]["memory"]["target"]["final"],
                    "target_S_final": rec["fields"]["structuralResistance"]["target"]["final"],
                },
            })
    # category counts and episode keys
    cat = defaultdict(list)
    for e in entries:
        for fl in e["flags"]:
            cat[fl].append(e["episode_key"])
    # raw usability harvest totals per run/condition/seed
    usum = {}
    for rec in recs:
        skey = (rec["run_group"], rec["condition"], rec["seed"])
        s = usum.setdefault(skey, {
            "run_group": rec["run_group"], "condition": rec["condition"], "seed": int(rec["seed"]),
            "n_episodes": 0, "episodes_target_usable_any": 0, "episodes_target_usable_never": 0,
            "total_target_usable_steps": 0, "total_target_harvest_steps": 0,
            "harvest_at_target_while_usable_post_steps": 0,
            "harvest_at_target_while_unusable_post_steps": 0,
            "harvest_at_target_while_usable_pre_steps": 0,
            "harvest_at_target_while_unusable_pre_steps": 0,
            "max_target_usable_run_steps": 0,
        })
        u = usability[ep_key(rec)]
        s["n_episodes"] += 1
        if u["target_usable_logged"]:
            if u["target_usable_steps"] > 0:
                s["episodes_target_usable_any"] += 1
            else:
                s["episodes_target_usable_never"] += 1
            s["total_target_usable_steps"] += int(u["target_usable_steps"] or 0)
            s["max_target_usable_run_steps"] = max(s["max_target_usable_run_steps"], int(u["max_target_usable_run_steps"] or 0))
        s["total_target_harvest_steps"] += int(u["harvest_at_target_logged_steps"] or 0)
        for k in ("harvest_at_target_while_usable_post_steps", "harvest_at_target_while_unusable_post_steps",
                  "harvest_at_target_while_usable_pre_steps", "harvest_at_target_while_unusable_pre_steps"):
            if u.get(k) is not None:
                s[k] += int(u[k])
    return {
        "artifact": "UTD_ANOMALOUS_TRAJECTORY_REGISTRY",
        "scope": "Rule-based anomaly and missing-data registry across all episodes, plus target usability/harvest timing derived from logged raw usability fields and replay. Does not redefine success/failure or infer hidden causes.",
        "anomaly_rules": rules,
        "category_counts": {k: len(v) for k, v in sorted(cat.items())},
        "category_episode_keys": {k: v for k, v in sorted(cat.items())},
        "target_usability_and_harvest_timing_by_run_condition_seed": [usum[k] for k in sorted(usum)],
        "per_episode_entries": entries,
        "missing_data_notes": "Raw logs omit full-grid substrate trajectories and most timer/exposure fields in all datasets; replay reconstructs them deterministically. Conditions with reconstructed_condition_cell_steps==0 are recorded as missing, never zero. Target usability in original/final is post-step logged; recovery logs both pre and post and both are reported separately.",
    }


def main():
    recs = load_records()
    usability = gather_usability(recs)
    with open(HERE / "replay_run_metadata.json") as f:
        run_meta = json.load(f)
    # Sanity: one record per unique episode key
    keys = [ep_key(r) for r in recs]
    assert len(keys) == len(set(keys)), "duplicate episode key in replay records"
    outputs = {
        "variable_dynamics_summary.json": build_variable_dynamics(recs, usability),
        "activation_condition_audit.json": build_activation(recs, usability),
        "coupling_propagation_audit.json": _finalize_coupling(build_coupling(recs), recs, usability),
        "numerical_integrity_audit.json": build_numerical(recs, run_meta),
        "equation_reconstruction.json": build_reconstruction(recs),
        "anomalous_trajectory_registry.json": build_anomalies(recs, usability),
    }
    for name, obj in outputs.items():
        p = HERE / name
        with open(p, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1)
        print(f"wrote {name} {p.stat().st_size} bytes", flush=True)
    print(f"records={len(recs)}", flush=True)


if __name__ == "__main__":
    main()

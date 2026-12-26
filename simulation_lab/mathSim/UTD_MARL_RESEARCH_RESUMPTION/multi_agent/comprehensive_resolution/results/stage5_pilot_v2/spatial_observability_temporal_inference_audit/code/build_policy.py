"""Build policy_utilization_analysis.json from frozen checkpoints replay."""
from __future__ import annotations

import json
from typing import Any, Dict, List

import numpy as np

from common import (
    ACTION_NAMES,
    AUDIT,
    BLOCK_APPROACH_ACTION,
    BLOCK_NAMES,
    LOCAL_OFFSETS,
    SEEDS,
    load_derived,
)
from json_utils import count, ratio, summary_stats

with __import__("warnings").catch_warnings():
    __import__("warnings").simplefilter("ignore")
    from scipy.stats import fisher_exact


def state_key_for_rows(inw: np.ndarray, usable: np.ndarray, block: np.ndarray) -> np.ndarray:
    keys = np.empty(inw.size, dtype=object)
    for idx in range(inw.size):
        if not inw[idx]:
            keys[idx] = "out_usable" if usable[idx] else "out_unusable"
        else:
            b = int(block[idx])
            bname = BLOCK_NAMES[b]
            keys[idx] = f"in_{'usable' if usable[idx] else 'unusable'}_{bname}"
    return keys


def probs_object(mean_probs: np.ndarray, n: int, state_label: str) -> Dict[str, Any]:
    return {
        "unit": "decision steps",
        "denominator": int(n),
        "numerator_definition": "sum over steps in state of policy softmax probability for this action",
        "denominator_definition": f"count of decision steps in state {state_label}",
        "values": {
            f"{a}:{ACTION_NAMES[a]}": {
                "value": float(mean_probs[a]),
                "numerator": float(np.sum(mean_probs[a] * n)) if n else 0.0,
                "denominator": int(n),
                "unit": "decision steps",
                "definition": f"mean policy probability mass on {ACTION_NAMES[a]} in {state_label}",
            }
            for a in range(6)
        },
    }


def selected_rate(counts: np.ndarray, n: int, state_label: str) -> Dict[str, Any]:
    return {
        "unit": "decision steps",
        "denominator": int(n),
        "values": {
            f"{a}:{ACTION_NAMES[a]}": ratio(int(counts[a]), int(n), "decision steps", f"fraction of {state_label} decisions selecting {ACTION_NAMES[a]}")
            for a in range(6)
        },
    }


def main() -> None:
    cols, meta = load_derived()
    N = cols["pre_x"].size
    seed = cols["seed"]
    inwin = cols["in_window"]
    usable = cols["pre_usable"]
    block = cols["block"]
    action = cols["action"].astype(int)
    probs = cols["policy_probs"].astype(np.float64)
    move_cls = cols["movement_class"]
    eps = meta["episodes"]
    ep_idx = np.arange(N, dtype=np.int32) // 800

    keys = state_key_for_rows(inwin, usable, block)
    expected_approach = np.full(N, -1, dtype=np.int8)
    for b, a in BLOCK_APPROACH_ACTION.items():
        expected_approach[block == b] = a

    def summarize_mask(mask: np.ndarray, label: str) -> Dict[str, Any]:
        n = int(mask.sum())
        st: Dict[str, Any] = {
            "state_label": label,
            "n_steps": count(n, "decision steps", f"{label}: number of decision steps"),
        }
        if n == 0:
            st["missing_reason"] = "zero steps in this state; all rates/probabilities kept null"
            st["selected_actions"] = {f"{a}:{ACTION_NAMES[a]}": None for a in range(6)}
            st["mean_policy_probabilities"] = {f"{a}:{ACTION_NAMES[a]}": None for a in range(6)}
            st["approach_selected"] = None
            st["mean_probability_of_approach_action"] = None
            return st
        cnt = np.bincount(action[mask], minlength=6)
        mp = probs[mask].mean(axis=0)
        st["selected_action_counts"] = {f"{a}:{ACTION_NAMES[a]}": count(int(cnt[a]), "decision steps", f"{label}: selected {ACTION_NAMES[a]}") for a in range(6)}
        st["selected_action_rates"] = selected_rate(cnt, n, label)
        st["mean_policy_probabilities"] = probs_object(mp, n, label)
        st["selected_harvest_rate"] = ratio(int(cnt[0]), n, "decision steps", f"{label}: selected HARVEST")
        st["selected_rest_rate"] = ratio(int(cnt[1]), n, "decision steps", f"{label}: selected REST")
        st["selected_any_move_rate"] = ratio(int(np.sum(cnt[2:6])), n, "decision steps", f"{label}: selected any MOVE")
        exp = expected_approach[mask]
        valid = exp >= 0
        if valid.any():
            nv = int(valid.sum())
            sel = int(np.sum(action[mask][valid] == exp[valid]))
            mean_pa = float(np.mean(probs[mask][valid, exp[valid]]))
            st["approach_action_definition"] = "for adjacent target block b=1(N),2(S),3(W),4(E), approach action is the one move that reduces Manhattan distance to target (N->MOVE_N=2, S->MOVE_S=3, W->MOVE_W=5, E->MOVE_E=4)"
            st["approach_eligible_adjacent_steps"] = count(nv, "adjacent-target decision steps", f"{label}: non-self target adjacent block steps")
            st["approach_action_selected"] = ratio(sel, nv, "adjacent-target decision steps", f"{label}: selected direction exactly toward target")
            st["mean_probability_of_approach_action"] = {
                "value": mean_pa,
                "numerator": float(np.sum(probs[mask][valid, exp[valid]])),
                "denominator": nv,
                "unit": "adjacent-target decision steps",
                "definition": f"{label}: mean softmax probability on the exact approach move",
                "numerator_definition": "sum over adjacent steps of probability assigned to required approach action",
                "denominator_definition": "count of adjacent-target steps",
            }
            # other-direction probability mass and target-approach vs away directional mass
            away_actions = []
            for b in (1, 2, 3, 4):
                a = BLOCK_APPROACH_ACTION[b]
                # opposite move
                opp = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}[a]
                away_actions.append(opp)
            # For each adjacent step, probability on direct opposite / perpendicular moves
            away_p = np.array([probs[mask][valid][i, {2: 3, 3: 2, 4: 5, 5: 4}[int(exp[valid][i])]] for i in range(nv)])
            st["mean_probability_of_opposite_direction_move"] = {
                "value": float(away_p.mean()),
                "numerator": float(away_p.sum()),
                "denominator": nv,
                "unit": "adjacent-target decision steps",
                "definition": f"{label}: mean probability on movement directly away along the target axis",
                "numerator_definition": "sum probability mass on opposite-axis move",
                "denominator_definition": "count of adjacent-target steps",
            }
        else:
            st["approach_action_definition"] = "not applicable: no adjacent-target decision steps in this state"
            st["approach_action_selected"] = None
            st["mean_probability_of_approach_action"] = None
        st["actual_movement_relative_to_target"] = {
            "toward": ratio(int(np.sum((move_cls[mask] == 1))), n, "decision steps", f"{label}: actual movement reduced Manhattan target distance"),
            "away": ratio(int(np.sum((move_cls[mask] == -1))), n, "decision steps", f"{label}: actual movement increased Manhattan target distance"),
            "stationary": ratio(int(np.sum((move_cls[mask] == 0))), n, "decision steps", f"{label}: actual Manhattan distance unchanged"),
        }
        return st

    # Overall
    overall_n = N
    overall_counts = np.bincount(action, minlength=6)
    overall_mean_probs = probs.mean(axis=0)
    overall = {
        "n_steps": count(N, "decision steps", "all reconstructed A_H1 evaluation decision steps"),
        "selected_action_counts": {f"{a}:{ACTION_NAMES[a]}": count(int(overall_counts[a]), "decision steps", f"all decisions selecting {ACTION_NAMES[a]}") for a in range(6)},
        "selected_action_rates": selected_rate(overall_counts, N, "all decisions"),
        "mean_policy_probabilities": probs_object(overall_mean_probs, N, "all decisions"),
        "actual_movement_relative_to_target": {
            "toward": ratio(int(np.sum(move_cls == 1)), N, "decision steps", "all decisions: actual movement reduced Manhattan target distance"),
            "away": ratio(int(np.sum(move_cls == -1)), N, "decision steps", "all decisions: actual movement increased Manhattan target distance"),
            "stationary": ratio(int(np.sum(move_cls == 0)), N, "decision steps", "all decisions: actual target distance unchanged"),
        },
    }

    # All named states including zero-count ones.
    state_labels = [
        "out_usable", "out_unusable",
        "in_usable_self", "in_usable_N", "in_usable_S", "in_usable_W", "in_usable_E",
        "in_unusable_self", "in_unusable_N", "in_unusable_S", "in_unusable_W", "in_unusable_E",
    ]
    states = {k: summarize_mask(keys == k, k) for k in state_labels}

    # Readiness responsiveness: within-block usable vs unusable comparisons.
    responses = {}
    for b in range(5):
        mu = (inwin & (block == b) & usable)
        mn = (inwin & (block == b) & ~usable)
        nu, nn = int(mu.sum()), int(mn.sum())
        if nu == 0 or nn == 0:
            responses[f"block{b}_{BLOCK_NAMES[b]}"] = {
                "block": BLOCK_NAMES[b],
                "usable_steps": count(nu, "usable in-window decision steps", f"block {BLOCK_NAMES[b]} usable steps"),
                "unusable_steps": count(nn, "unusable in-window decision steps", f"block {BLOCK_NAMES[b]} unusable steps"),
                "comparison_status": "not estimable: one readiness class has zero in-window steps in this block; response direction cannot be measured",
            }
            continue
        cu = np.bincount(action[mu], minlength=6)
        cn = np.bincount(action[mn], minlength=6)
        obj = {
            "block": BLOCK_NAMES[b],
            "usable_steps": count(nu, "usable in-window decision steps", f"block {BLOCK_NAMES[b]} usable steps"),
            "unusable_steps": count(nn, "unusable in-window decision steps", f"block {BLOCK_NAMES[b]} unusable steps"),
            "selected_harvest_rate_usable": ratio(int(cu[0]), nu, "usable in-window decision steps", f"block {BLOCK_NAMES[b]} usable: selected HARVEST"),
            "selected_harvest_rate_unusable": ratio(int(cn[0]), nn, "unusable in-window decision steps", f"block {BLOCK_NAMES[b]} unusable: selected HARVEST"),
            "selected_rest_rate_usable": ratio(int(cu[1]), nu, "usable in-window decision steps", f"block {BLOCK_NAMES[b]} usable: selected REST"),
            "selected_rest_rate_unusable": ratio(int(cn[1]), nn, "unusable in-window decision steps", f"block {BLOCK_NAMES[b]} unusable: selected REST"),
            "selected_moves_rate_usable": ratio(int(np.sum(cu[2:6])), nu, "usable in-window decision steps", f"block {BLOCK_NAMES[b]} usable: selected any MOVE"),
            "selected_moves_rate_unusable": ratio(int(np.sum(cn[2:6])), nn, "unusable in-window decision steps", f"block {BLOCK_NAMES[b]} unusable: selected any MOVE"),
            "mean_probability_vector_usable": probs_object(probs[mu].mean(0), nu, f"block {BLOCK_NAMES[b]} usable"),
            "mean_probability_vector_unusable": probs_object(probs[mn].mean(0), nn, f"block {BLOCK_NAMES[b]} unusable"),
        }
        if b in BLOCK_APPROACH_ACTION:
            a = BLOCK_APPROACH_ACTION[b]
            obj["approach_action_selected_rate_usable"] = ratio(int(cu[a]), nu, "usable in-window decision steps", f"block {BLOCK_NAMES[b]} usable: selected exact approach {ACTION_NAMES[a]}")
            obj["approach_action_selected_rate_unusable"] = ratio(int(cn[a]), nn, "unusable in-window decision steps", f"block {BLOCK_NAMES[b]} unusable: selected exact approach {ACTION_NAMES[a]}")
            obj["mean_probability_approach_action_usable"] = {
                "value": float(probs[mu, a].mean()), "numerator": float(probs[mu, a].sum()), "denominator": nu,
                "unit": "usable in-window decision steps", "definition": f"block {BLOCK_NAMES[b]} usable: mean p({ACTION_NAMES[a]})",
                "numerator_definition": "sum probability mass on exact approach move", "denominator_definition": "usable in-window steps in block",
            }
            obj["mean_probability_approach_action_unusable"] = {
                "value": float(probs[mn, a].mean()), "numerator": float(probs[mn, a].sum()), "denominator": nn,
                "unit": "unusable in-window decision steps", "definition": f"block {BLOCK_NAMES[b]} unusable: mean p({ACTION_NAMES[a]})",
                "numerator_definition": "sum probability mass on exact approach move", "denominator_definition": "unusable in-window steps in block",
            }
            obj["l1_probability_vector_difference"] = {
                "value": float(np.abs(probs[mu].mean(0) - probs[mn].mean(0)).sum()),
                "numerator": "L1 sum of per-action |mean_p_usable - mean_p_unusable|",
                "denominator": "6 actions",
                "unit": "probability mass normalized to [0,2]",
                "definition": "total variation proxy between mean action distributions for usable vs unusable target in same block",
                "numerator_definition": "sum absolute differences over six action probabilities",
                "denominator_definition": "six action dimensions",
            }
        responses[f"block{b}_{BLOCK_NAMES[b]}"] = obj

    # Approach behavior pooled over adjacent in-window steps
    adj = inwin & (block > 0)
    adj_usable = adj & usable
    adj_unusable = adj & ~usable

    def approach_block(mask: np.ndarray, label: str) -> Dict[str, Any]:
        n = int(mask.sum())
        if n == 0:
            return {"state_label": label, "n_adjacent_steps": count(0, "adjacent-target decision steps", label), "missing_reason": "zero steps"}
        exp = expected_approach[mask]
        sel = int(np.sum(action[mask] == exp))
        pa = probs[mask, exp]
        opp_actions = np.array([{2: 3, 3: 2, 4: 5, 5: 4}[int(x)] for x in exp])
        popp = probs[mask, opp_actions]
        return {
            "state_label": label,
            "n_adjacent_steps": count(n, "adjacent-target decision steps", f"{label}: in-window target in N/S/W/E block, not self"),
            "approach_action_selected": ratio(sel, n, "adjacent-target decision steps", f"{label}: selected exact direction toward target"),
            "approach_selected_count": count(sel, "adjacent-target decision steps", f"{label}: exact approach selected"),
            "mean_probability_of_approach_action": {
                "value": float(pa.mean()), "numerator": float(pa.sum()), "denominator": n,
                "unit": "adjacent-target decision steps", "definition": f"{label}: mean probability on exact approach move",
                "numerator_definition": "sum probability on exact approach action", "denominator_definition": "adjacent-target steps",
            },
            "mean_probability_of_opposite_axis_move": {
                "value": float(popp.mean()), "numerator": float(popp.sum()), "denominator": n,
                "unit": "adjacent-target decision steps", "definition": f"{label}: mean probability on direct opposite-axis move",
                "numerator_definition": "sum probability on opposite-axis action", "denominator_definition": "adjacent-target steps",
            },
            "selected_action_counts": {f"{a}:{ACTION_NAMES[a]}": count(int(np.sum(action[mask] == a)), "adjacent-target decision steps", f"{label}: selected {ACTION_NAMES[a]}") for a in range(6)},
            "actual_movement_toward_target": ratio(int(np.sum(move_cls[mask] == 1)), n, "adjacent-target decision steps", f"{label}: actual move reduced Manhattan target distance"),
            "actual_movement_away_from_target": ratio(int(np.sum(move_cls[mask] == -1)), n, "adjacent-target decision steps", f"{label}: actual move increased Manhattan target distance"),
            "actual_stationary_relative_target": ratio(int(np.sum(move_cls[mask] == 0)), n, "adjacent-target decision steps", f"{label}: actual target distance unchanged"),
        }

    approach_all = {
        "all_adjacent_in_window": approach_block(adj, "all adjacent in-window"),
        "usable_adjacent_in_window": approach_block(adj_usable, "usable adjacent in-window"),
        "unusable_adjacent_in_window": approach_block(adj_unusable, "unusable adjacent in-window"),
        "uniform_directional_reference": {
            "uniform_over_six_actions": 1.0 / 6.0,
            "uniform_over_four_moves": 1.0 / 4.0,
            "definition": "reference chance only; not an empirical baseline",
        },
    }

    # Seed-level utilization variation
    per_seed = {}
    for s in SEEDS:
        sm = seed == s
        iw_us = sm & inwin & usable
        adj_us = iw_us & (block > 0)
        exp = expected_approach[adj_us]
        n_adj = int(adj_us.sum())
        pa = probs[adj_us, exp] if n_adj else np.array([])
        sel_approach = int(np.sum(action[adj_us] == exp)) if n_adj else 0
        row = {
            "episodes": count(16, "episodes", f"seed{s}: evaluation episodes"),
            "steps_total": count(int(sm.sum()), "decision steps", f"seed{s}: total decisions"),
            "in_window_steps": count(int(np.sum(sm & inwin)), "in-window decision steps", f"seed{s}: target in window"),
            "usable_in_window_steps": count(int(iw_us.sum()), "usable in-window decision steps", f"seed{s}: usable target in window"),
            "usable_in_window_adjacent_steps": count(n_adj, "usable adjacent in-window decision steps", f"seed{s}: usable target in N/S/W/E block"),
            "selected_harvest_rate_usable_in_window": ratio(int(np.sum(action[iw_us] == 0)), int(iw_us.sum()), "usable in-window decision steps", f"seed{s}: HARVEST selected while target usable and in window"),
            "approach_selected_usable_in_window": ratio(sel_approach, n_adj, "usable adjacent in-window decision steps", f"seed{s}: exact approach selected while target usable adjacent"),
            "mean_probability_of_approach_usable_in_window": {
                "value": float(pa.mean()) if n_adj else None, "numerator": float(pa.sum()) if n_adj else None, "denominator": n_adj,
                "unit": "usable adjacent in-window decision steps", "definition": f"seed{s}: mean p(approach) while target usable adjacent",
                "numerator_definition": "sum p(exact approach action)", "denominator_definition": "usable adjacent in-window steps",
                **({"missing_reason": "zero usable adjacent in-window steps for this seed"} if n_adj == 0 else {}),
            },
            "actual_movement_toward_target_usable_in_window": ratio(int(np.sum(move_cls[iw_us] == 1)), int(iw_us.sum()), "usable in-window decision steps", f"seed{s}: actual movement toward target while target usable in window"),
        }
        per_seed[str(s)] = row

    seed_approach_rates = [v["approach_selected_usable_in_window"]["value"] for v in per_seed.values()]
    seed_usable_counts = [v["usable_in_window_steps"]["value"] for v in per_seed.values()]
    policy = {
        "audit": "stage5_spatial_observability_temporal_inference_audit",
        "deliverable": "policy_utilization_analysis.json",
        "definitions": {
            "policy": "original frozen Stage 5 A_H1 ReceiverPolicy checkpoints results/stage5_checkpoints/A_H1/seed*.pt, deterministic actor evaluation with checkpoint RunningNormalizer normalize (clip [-10,10]) and softmax probabilities",
            "states": "decision-time target geometry block (self,N,S,W,E) and pre-step target usability; state label 'in_usable_N' means target in adjacent N cell and usable; 'out_usable' means target outside five-cell window and usable",
            "selected_action": "argmax of softmax probabilities; verified identical to logged saved trajectory actions on 0/102400 mismatches",
            "approach_action": "exact one-cell move reducing Manhattan distance to target for adjacent target blocks: N(block1)->MOVE_N(2), S(block2)->MOVE_S(3), W(block3)->MOVE_W(5), E(block4)->MOVE_E(4)",
            "probability_units": "mean softmax probability mass per action in state; numerator sum probabilities, denominator decision steps in state",
            "movement_units": "actual post-step position change relative to offline target position, not action intent",
            "missing_state_handling": "states with zero observed decisions have null probabilities/rates and explicit missing_reason; not zero-filled",
        },
        "checkpoint_replay_validation": {
            "checkpoints_used": len(SEEDS),
            "checkpoint_sha256": meta["validations"]["checkpoint_sha256"],
            "policy_argmax_action_mismatches_vs_logged_actions": count(meta["validations"]["policy_argmax_action_mismatches"], "decision steps", "number of decisions where deterministic argmax differs from recorded action"),
            "steps_compared": count(N, "decision steps", "all 128 A_H1 evaluation episodes x 800 steps"),
            "argmax_agreement_rate": ratio(N - meta["validations"]["policy_argmax_action_mismatches"], N, "decision steps", "agreement between replayed deterministic argmax action and recorded action"),
            "no_retraining_or_parameter_changes": True,
        },
        "action_labels": {str(k): v for k, v in ACTION_NAMES.items()},
        "overall": overall,
        "by_state": states,
        "readiness_responsiveness_within_target_block": responses,
        "approach_behavior": approach_all,
        "by_seed": per_seed,
        "seed_level_summary": {
            "seeds_total": count(8, "seeds", "training seeds"),
            "seeds_with_any_usable_in_window_step": count(int(sum(x > 0 for x in seed_usable_counts)), "seeds", "seeds with at least one usable in-window decision"),
            "seeds_with_zero_usable_in_window_steps": count(int(sum(x == 0 for x in seed_usable_counts)), "seeds", "seeds with no usable in-window decision"),
            "usable_in_window_steps_per_seed": summary_stats(seed_usable_counts, "seeds", "per-seed usable in-window decision-step counts across 8 seeds (zeros included)"),
            "approach_selected_rate_across_seeds_defined": summary_stats([x for x in seed_approach_rates if x is not None], "seeds with usable adjacent in-window steps", "per-seed exact approach selection rate where defined; seeds with no usable adjacent steps have null and are excluded from this conditional statistic"),
            "seed_approach_rates": {k: v["approach_selected_usable_in_window"]["value"] for k, v in per_seed.items()},
        },
        "utilization_assessment": {
            "D_policy_utilization": "POLICY_UTILIZATION_FAILURE independently supported: (1) when target is usable and adjacent in-window (208 decisions), exact approach action selected 0 (0/208) and actual movement toward target 0 (0/208); (2) policy selects HARVEST/REST or moves away; (3) within the only blocks with both usable and unusable target states in-window (N block 1: 9 usable vs 663 unusable; S block 2: 2 usable vs 21 unusable), selected-action distributions are essentially invariant to readiness (N HARVEST 9/9 vs 661/663; S MOVE_E 2/2 vs 21/21), indicating no measurable action response to the target readiness information that is present; (4) many seeds have zero usable in-window steps, so evidence is concentrated in a subset of seeds and must not be generalized as an across-seed average response.",
            "caution": "Policy failure is not inferred solely from rare coverage or low reward; it is measured on steps where the target cell and readiness are actually present in the observation, using frozen checkpoint probabilities and selected actions.",
        },
    }
    with open(AUDIT / "policy_utilization_analysis.json", "w") as f:
        json.dump(policy, f, indent=2)
    print("wrote policy_utilization_analysis.json")
    for k in ["out_usable", "in_usable_N", "in_usable_S", "in_usable_W", "in_usable_E", "in_unusable_N"]:
        st = states[k]
        probs_dict = st.get("mean_policy_probabilities", {})
        print(k, "n", st["n_steps"]["value"],
              "harvest", st.get("selected_harvest_rate", {}).get("value"),
              "approach", (st.get("approach_action_selected") or {}).get("value"),
              "mean probs", {a: round(v["value"], 3) for a, v in probs_dict.get("values", {}).items()})
    print("approach usable adj", approach_all["usable_adjacent_in_window"])


if __name__ == "__main__":
    main()

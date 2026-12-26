"""Build episode_level_examples.json with concrete trace snippets."""
from __future__ import annotations

import json
from collections import Counter
from typing import Any, Dict, List

import numpy as np

from common import (
    ACTION_NAMES,
    AUDIT,
    BLOCK_APPROACH_ACTION,
    BLOCK_NAMES,
    HORIZON,
    LOCAL_OFFSETS,
    load_derived,
)
from json_utils import count, ratio

EXAMPLE_SELECTION = [
    ("seed951001_d6_C1", "no_in_window_ever_with_unobserved_readiness_transition",
     "Target never enters five-cell window across all 800 decisions; readiness transition occurs while target is outside the window."),
    ("seed951002_d3_C6", "long_in_window_run_bracketed_transition_and_HARVEST",
     "Longest in-window run (670 steps); includes 9 usable steps in adjacent N block where policy selects HARVEST every time, and the only readiness transition bracketed by two in-window decisions at step 140."),
    ("seed951007_d6_C3", "oscillatory_in_window_W_block_policy_MOVE_E",
     "159 in-window usable steps in adjacent W block, all selected MOVE_E (east, away from target) with runs of length 1 due to stepping out and back; policy never selects required MOVE_W."),
    ("seed951005_d6_C2", "single_usable_in_window_S_block_policy_MOVE_E",
     "One usable in-window decision with target in adjacent S block; policy selects MOVE_E rather than required MOVE_S; other transitions occur outside the window."),
    ("seed951007_d3_C6", "usable_in_window_W_run_policy_REST_and_MOVE_E",
     "10-consecutive-step usable in-window run in adjacent W block; policy selects REST and MOVE_E, never required MOVE_W."),
    ("seed951005_d3_C2", "early_in_window_unusable_target",
     "Target enters window early at step 3 while unusable; only 23 in-window steps all unusable, mostly isolated; shows geometric coverage without usable state."),
]


def main() -> None:
    cols, meta = load_derived()
    eps = meta["episodes"]
    ep_by_key = {e["episode_key"]: (i, e) for i, e in enumerate(eps)}

    def row_record(idx_h: int, ep_i: int, ep: Dict[str, Any]) -> Dict[str, Any]:
        row_i = ep_i * HORIZON + idx_h
        iw = bool(cols["in_window"][row_i])
        b = int(cols["block"][row_i])
        off_dx = int(cols["target_x"][row_i] - cols["pre_x"][row_i])
        off_dy = int(cols["target_y"][row_i] - cols["pre_y"][row_i])
        a = int(cols["action"][row_i])
        exp = BLOCK_APPROACH_ACTION.get(b) if (iw and b > 0) else None
        move_code = int(cols["movement_class"][row_i])
        move_label = {1: "toward_target", -1: "away_from_target", 0: "stationary_relative_to_target"}[move_code]
        return {
            "step_1based": int(cols["step"][row_i]),
            "pre_position": [int(cols["pre_x"][row_i]), int(cols["pre_y"][row_i])],
            "post_position": [int(cols["post_x"][row_i]), int(cols["post_y"][row_i])],
            "offline_target_position": [int(cols["target_x"][row_i]), int(cols["target_y"][row_i])],
            "target_offset_dx_dy": [off_dx, off_dy],
            "distance_manhattan": int(cols["distance_manhattan"][row_i]),
            "target_in_five_cell_window": iw,
            "target_block_index": b if iw else None,
            "target_block_name": BLOCK_NAMES[b] if iw else None,
            "offline_true_pre_target_A": float(cols["pre_A"][row_i]),
            "offline_true_pre_target_M": float(cols["pre_M"][row_i]),
            "offline_true_pre_usable": bool(cols["pre_usable"][row_i]),
            "observed_target_block_A": float(cols["obs_target_A"][row_i]) if iw else None,
            "observed_target_block_M": float(cols["obs_target_M"][row_i]) if iw else None,
            "raw_A_M_rule_prediction": bool(cols["raw_rule_pred"][row_i]) if iw else None,
            "normalized_A_M_rule_prediction": bool(cols["norm_rule_pred"][row_i]) if iw else None,
            "selected_action_index": a,
            "selected_action_name": ACTION_NAMES[a],
            "policy_action_probabilities": [round(float(x), 6) for x in cols["policy_probs"][row_i]],
            "required_approach_action_if_adjacent": ACTION_NAMES[exp] if exp is not None else None,
            "required_approach_action_probability": float(cols["policy_probs"][row_i, exp]) if exp is not None else None,
            "selected_exact_approach_action": bool(exp is not None and a == exp),
            "actual_movement_relative_to_target": move_label,
        }

    def build_example(ep_key: str, tag: str, reason: str, snippet_steps: List[int],
                      key_events: List[Dict[str, Any]]) -> Dict[str, Any]:
        ep_i, ep = ep_by_key[ep_key]
        sl = slice(ep_i * HORIZON, (ep_i + 1) * HORIZON)
        iw = cols["in_window"][sl]
        us = cols["pre_usable"][sl]
        iw_us = iw & us
        act = cols["action"][sl].astype(int)
        iw_idx = np.where(iw)[0]
        iw_us_idx = np.where(iw_us)[0]
        trans = np.where(us[1:] != us[:-1])[0] + 1
        # run lengths
        def runs(arr):
            out = []
            i = 0
            while i < len(arr):
                if arr[i]:
                    j = i
                    while j < len(arr) and arr[j]:
                        j += 1
                    out.append([int(i + 1), int(j - i)])
                    i = j
                else:
                    i += 1
            return out
        inruns = runs(iw)
        uruns = runs(iw_us)
        snippet = []
        for st in sorted(set(snippet_steps)):
            if 1 <= st <= HORIZON:
                snippet.append(row_record(st - 1, ep_i, ep))
        summary = {
            "episode_key": ep_key,
            "seed": ep["seed"],
            "distance": ep["distance"],
            "config_id": ep["config_id"],
            "target_position_offline": ep["target"],
            "start_position": ep["start"],
            "total_decision_steps": HORIZON,
            "usable_steps_total": count(int(us.sum()), "decision steps", "episode usable pre-step decisions"),
            "in_window_steps": count(int(iw.sum()), "in-window decision steps", "episode steps with target in five-cell window"),
            "usable_in_window_steps": count(int(iw_us.sum()), "usable in-window decision steps", "episode usable decisions with target in window"),
            "usable_outside_window_steps": count(int((~iw & us).sum()), "usable outside-window decision steps", "episode usable decisions with target outside window"),
            "first_in_window_step_1based": int(iw_idx[0] + 1) if iw_idx.size else None,
            "first_usable_in_window_step_1based": int(iw_us_idx[0] + 1) if iw_us_idx.size else None,
            "in_window_runs_start_length_pairs": inruns,
            "usable_in_window_runs_start_length_pairs": uruns,
            "in_window_action_counts": {f"{a}:{ACTION_NAMES[a]}": int(np.sum(act[iw] == a)) for a in range(6)},
            "usable_in_window_action_counts": {f"{a}:{ACTION_NAMES[a]}": int(np.sum(act[iw_us] == a)) for a in range(6)},
            "readiness_transition_steps_1based": [int(x + 1) for x in trans],
            "readiness_transitions_with_both_endpoints_in_window": [
                {
                    "step_1based": int(t + 1),
                    "step_type": "unusable_to_usable" if bool(us[t]) else "usable_to_unusable",
                    "in_window_at_previous_step": bool(iw[t - 1]),
                    "in_window_at_new_step": bool(iw[t]),
                    "offline_pre_A_at_new_step": float(cols["pre_A"][ep_i * HORIZON + t]),
                    "offline_pre_M_at_new_step": float(cols["pre_M"][ep_i * HORIZON + t]),
                }
                for t in trans if bool(iw[t - 1] and iw[t])
            ],
            "recorded_summary": ep["recorded_summary"],
        }
        # Count approach opportunities and selected approach in episode
        adjacent_usable = [st for st in range(1, HORIZON + 1) if iw[st - 1] and us[st - 1] and int(cols["block"][sl][st - 1]) > 0]
        approach_sel = sum(
            int(act[st - 1] == BLOCK_APPROACH_ACTION[int(cols["block"][sl][st - 1])])
            for st in adjacent_usable
        )
        toward_usable = sum(int(cols["movement_class"][sl][st - 1] == 1) for st in adjacent_usable)
        summary["usable_adjacent_in_window_steps"] = count(len(adjacent_usable), "usable adjacent in-window decision steps", "episode usable decisions with target in N/S/W/E adjacent block")
        summary["exact_approach_selected_on_usable_adjacent"] = count(approach_sel, "decision steps", "episode usable adjacent decisions selecting exact direction toward target")
        summary["actual_toward_on_usable_adjacent"] = count(toward_usable, "decision steps", "episode usable adjacent decisions actually reducing target distance")
        return {
            "example_tag": tag,
            "selection_reason": reason,
            "episode_summary": summary,
            "key_events": key_events,
            "trace_snippet": snippet,
        }

    # Build key event details from data.
    def transition_events(ep_key: str, include_all: bool = False) -> List[Dict[str, Any]]:
        ep_i, ep = ep_by_key[ep_key]
        sl = slice(ep_i * HORIZON, (ep_i + 1) * HORIZON)
        iw = cols["in_window"][sl]
        us = cols["pre_usable"][sl]
        a = cols["pre_A"][sl]
        m = cols["pre_M"][sl]
        trans = np.where(us[1:] != us[:-1])[0] + 1
        evs = []
        for t in trans:
            evs.append({
                "event": "readiness_transition",
                "step_1based": int(t + 1),
                "direction": "unusable_to_usable" if bool(us[t]) else "usable_to_unusable",
                "target_in_window_at_previous_step": bool(iw[t - 1]),
                "target_in_window_at_new_step": bool(iw[t]),
                "bracketed_both_in_window": bool(iw[t - 1] and iw[t]),
                "offline_target_A_before_to_after": [float(a[t - 1]), float(a[t])],
                "offline_target_M_before_to_after": [float(m[t - 1]), float(m[t])],
                "observed_by_current_window": bool(iw[t]),
            })
            if not include_all and len(evs) >= 5:
                break
        return evs

    examples = []
    # Example 1
    ex1 = build_example(
        "seed951001_d6_C1", EXAMPLE_SELECTION[0][1], EXAMPLE_SELECTION[0][2],
        snippet_steps=[1, 2, 84, 85, 86, 100, 300, 799],
        key_events=transition_events("seed951001_d6_C1") + [
            {"event": "coverage_summary", "target_ever_in_window": False,
             "usable_steps_in_window": 0, "usable_steps_outside_window": None,
             "note": "All 800 decisions have target outside the five-cell window; observed target A/M fields are null throughout."}
        ],
    )
    ex1["key_events"][-1]["usable_steps_outside_window"] = ex1["episode_summary"]["usable_outside_window_steps"]["value"]
    examples.append(ex1)

    # Example 2
    ex2_events = transition_events("seed951002_d3_C6") + [
        {"event": "first_in_window_entry", "step_1based": 131,
         "note": "Entry begins a 670-step contiguous in-window run; 9 usable decisions steps 131-139 all in N block and all selected HARVEST."},
        {"event": "usable_in_window_interval", "start_step_1based": 131, "end_step_1based": 139,
         "length_steps": 9, "block": "N", "required_approach_action": "MOVE_N",
         "selected_actions": "HARVEST x9", "actual_movement": "stationary x9"},
        {"event": "long_unusable_in_window_policy_invariance", "start_step_1based": 140, "end_step_1based": 800,
         "length_steps": 661, "block": "N", "policy_selected": "HARVEST x661 in this episode's 661 unusable in-window steps",
         "note": "Across the in-window N-block dataset, policy selects HARVEST on 661/663 unusable steps vs 9/9 usable and 9/9 usable here; no readiness-dependent action change."},
    ]
    examples.append(build_example(
        "seed951002_d3_C6", EXAMPLE_SELECTION[1][1], EXAMPLE_SELECTION[1][2],
        snippet_steps=[129, 130, 131, 132, 138, 139, 140, 141, 300, 799],
        key_events=ex2_events,
    ))

    # Example 3
    ex3 = build_example(
        "seed951007_d6_C3", EXAMPLE_SELECTION[2][1], EXAMPLE_SELECTION[2][2],
        snippet_steps=[329, 330, 331, 332, 333, 334, 335, 336, 500, 790],
        key_events=[
            {"event": "in_window_oscillation", "first_step_1based": 331, "last_step_1based": 799,
             "in_window_steps": 159, "all_usable_in_window": True,
             "policy_on_in_window_steps": "MOVE_E x159 (required approach is MOVE_W); post-step distance increases from 1 to 2, alternating outside/window on adjacent steps"},
            {"event": "readiness_transition", "step_1based": 93, "direction": "unusable_to_usable",
             "target_in_window_at_previous_step": False, "target_in_window_at_new_step": False,
             "bracketed_both_in_window": False, "observed_by_current_window": False},
        ],
    )
    examples.append(ex3)

    # Example 4
    ex4_ev = transition_events("seed951005_d6_C2")
    ex4_ev.append({
        "event": "only_usable_in_window_decision", "step_1based": 203, "block": "S",
        "required_approach_action": "MOVE_S", "selected_action": "MOVE_E",
        "selected_action_probability_MOVE_E": None, "note": "Policy selects MOVE_E (away along x) and does not approach target to the south.",
    })
    ex4 = build_example(
        "seed951005_d6_C2", EXAMPLE_SELECTION[3][1], EXAMPLE_SELECTION[3][2],
        snippet_steps=[85, 86, 202, 203, 204, 248, 249, 250, 343, 344, 345],
        key_events=ex4_ev,
    )
    # attach selected probability
    row203 = next(r for r in ex4["trace_snippet"] if r["step_1based"] == 203)
    ex4_ev[-1]["selected_action_probability_MOVE_E"] = row203["policy_action_probabilities"][4]
    examples.append(ex4)

    # Example 5
    examples.append(build_example(
        "seed951007_d3_C6", EXAMPLE_SELECTION[4][1], EXAMPLE_SELECTION[4][2],
        snippet_steps=[93, 193, 194, 195, 196, 197, 202, 203, 204, 205, 206],
        key_events=[
            {"event": "readiness_transition", "step_1based": 93, "direction": "unusable_to_usable",
             "target_in_window_at_previous_step": False, "target_in_window_at_new_step": False,
             "bracketed_both_in_window": False, "observed_by_current_window": False},
            {"event": "usable_in_window_runs", "runs_start_length": [[194, 10], [205, 1]],
             "block": "W", "required_approach_action": "MOVE_W",
             "policy_selected_in_usable_in_window": "REST x9, MOVE_E x2; exact approach MOVE_W x0"},
        ],
    ))

    # Example 6
    examples.append(build_example(
        "seed951005_d3_C2", EXAMPLE_SELECTION[5][1], EXAMPLE_SELECTION[5][2],
        snippet_steps=[1, 2, 3, 4, 5, 6, 20, 21, 22, 23, 24, 156, 157],
        key_events=[
            {"event": "first_in_window_entry", "step_1based": 3,
             "note": "Target enters window at step 3 while still unusable; 23 isolated in-window steps total, none usable."},
            {"event": "readiness_transition", "step_1based": 157, "direction": "unusable_to_usable",
             "target_in_window_at_previous_step": False, "target_in_window_at_new_step": False,
             "bracketed_both_in_window": False, "observed_by_current_window": False},
        ],
    ))

    # Compact summary of all 10 episodes ever entering window.
    all_inwin_eps = []
    for i, ep in enumerate(eps):
        sl = slice(i * HORIZON, (i + 1) * HORIZON)
        iw = cols["in_window"][sl]
        if iw.any():
            us = cols["pre_usable"][sl]
            idx = np.where(iw)[0]
            all_inwin_eps.append({
                "episode_key": ep["episode_key"],
                "seed": ep["seed"],
                "distance": ep["distance"],
                "config_id": ep["config_id"],
                "in_window_steps": int(iw.sum()),
                "usable_in_window_steps": int((iw & us).sum()),
                "first_in_window_step_1based": int(idx[0] + 1),
                "usable_in_window_action_counts": {
                    f"{a}:{ACTION_NAMES[a]}": int(np.sum(cols["action"][sl][iw & us] == a)) for a in range(6)
                },
            })

    out = {
        "audit": "stage5_spatial_observability_temporal_inference_audit",
        "deliverable": "episode_level_examples.json",
        "data_use_statement": "All trace rows show offline audit reconstruction. offline_target_position, offline_true_pre_target_A/M, offline_true_pre_usable, distances, in-window/block flags, and movement classifications use offline target information for audit measurement only; they were not agent inputs. observed_target_block_A/M are the actual recorded local observation fields and are null outside window.",
        "examples": examples,
        "all_episodes_entering_window_compact": all_inwin_eps,
        "example_count": len(examples),
        "missing_data_handling": "observed_target_block_A/M and rule predictions are null when target_outside_window; not set to zero.",
        "selection_note": "Examples are selected to illustrate coverage, unobserved transitions, and policy actions in concrete traces; they are not a random sample and aggregate metrics remain in the other JSON deliverables.",
    }
    with open(AUDIT / "episode_level_examples.json", "w") as f:
        json.dump(out, f, indent=2)
    print("wrote episode_level_examples.json", len(examples), "examples; all in-window episodes:", len(all_inwin_eps))


if __name__ == "__main__":
    main()

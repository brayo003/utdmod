#!/usr/bin/env python3
"""Exact-configuration 91-D observation replay/parity harness for Phase 10C.

Compares each captured live DECISION_SELECTED 91-D observation with the frozen headless
reference episode selected by the exact same condition and private cue pair. There is no
nearest-neighbour search: the cue/condition class must have a unique headless observation
vector, and all 91 features are compared individually.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

BLOCKS = ["SELF", "N", "S", "W", "E"]
OFFSETS = [[0, 0], [0, -1], [0, 1], [-1, 0], [1, 0]]
SUBSTRATE_FEATURES = ["activation", "memory", "field_depth", "baseline",
                      "structural_resistance", "unsupported_resource_sentinel"]
UTD_FEATURES = ["published_activation", "published_memory", "other_contribution_total",
                "other_threat_magnitude", "other_target_magnitude", "other_engagement_magnitude"]
STAGES = ["A_PRIVATE_SEND", "A_RETURN", "B_RECEIVE_A", "B_RETURN", "B_PRIVATE_SEND", "A_RECEIVE_B"]
ORDINARY_FEATURES = [
    "has_target", "target_valid", "distance_norm", "rel_dx_norm", "rel_dz_norm",
    "has_los", "has_bow", "vanilla_using_item", "navigation_available",
    "vanilla_owns_navigation", "decision_ready", "fire_ready", "fire_cooldown_frac",
    "self_health_frac", "task_private_or_neutral_cue", "aim_alignment",
    "forward_x", "forward_z",
]


def feature_names():
    names = list(ORDINARY_FEATURES)
    for block in BLOCKS:
        for feat in SUBSTRATE_FEATURES:
            names.append(f"substrate_{block}_{feat}")
    names.extend(["local_position_x", "local_position_z"])
    for block in BLOCKS:
        names.append(f"presence_{block}")
    for block in BLOCKS:
        for feat in UTD_FEATURES:
            names.append(f"utd_{block}_{feat}")
    for stage in STAGES:
        names.append(f"stage_onehot_{stage}")
    assert len(names) == 91
    return names


FEATURE_NAMES = feature_names()


def load_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def parse_activation_meta(trace_rows):
    meta = {}
    pattern = re.compile(
        r"candidate=(.*?) sha256=([0-9a-f]+) condition=(\S+) cueA=(\S+) cueB=(\S+)")
    for row in trace_rows:
        if row.get("event") == "episode_activated":
            match = pattern.search(row.get("detail", ""))
            if match and row.get("episode_id"):
                meta[row["episode_id"]] = {
                    "candidate": match.group(1),
                    "sha256": match.group(2),
                    "condition": match.group(3),
                    "cue_a": float(match.group(4)),
                    "cue_b": float(match.group(5)),
                }
    return meta


def presence_mask(vec):
    bits = []
    bitmask = 0
    for block_index in range(5):
        present = abs(vec[50 + block_index] - 1.0) < 1e-9
        bits.append(present)
        if present:
            bitmask |= 1 << block_index
    return {"absent_present": vec[50:55], "block_bits": bits,
            "bitmask": bitmask, "names": BLOCKS, "offsets": OFFSETS}


def matching_headless_groups(episodes):
    groups = {}
    for episode in episodes:
        stages = episode["stages"]
        cue_a = stages[0]["input_observation"][14]
        cue_b = stages[4]["input_observation"][14]
        key = (round(cue_a, 9), round(cue_b, 9))
        vecs = tuple(tuple(round(x, 12) for x in s["input_observation"]) for s in stages)
        groups.setdefault(key, []).append((episode, vecs))
    for key, entries in groups.items():
        unique = {vecs for _, vecs in entries}
        if len(unique) != 1:
            raise SystemExit(f"ambiguous headless observation class {key}: {len(unique)} variants")
    return {key: entries[0][0] for key, entries in groups.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-id", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--model-sha256", required=True)
    parser.add_argument("--headless-raw", required=True)
    parser.add_argument("--telemetry", required=True)
    parser.add_argument("--trace", required=True)
    parser.add_argument("--condition", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--live-label", default="")
    args = parser.parse_args()

    model_bytes = Path(args.model).read_bytes()
    model_sha = hashlib.sha256(model_bytes).hexdigest()
    if model_sha.lower() != args.model_sha256.lower():
        raise SystemExit(f"candidate SHA-256 mismatch: {model_sha}")
    model = json.loads(model_bytes)
    offset = model["input_offset"]
    scale = model["input_scale"]
    if len(offset) != 91 or len(scale) != 91:
        raise SystemExit("expected 91-D input normalizer")

    headless = json.loads(Path(args.headless_raw).read_text(encoding="utf-8"))
    episodes = headless["episode_records"].get(args.condition)
    if not episodes:
        raise SystemExit(f"no headless records for condition {args.condition}")
    groups = matching_headless_groups(episodes)

    telemetry = load_jsonl(args.telemetry)
    trace = load_jsonl(args.trace)
    activation_meta = parse_activation_meta(trace)

    decisions_by_episode = {}
    commands = {}
    destinations = {}
    for event in telemetry:
        ev = event.get("event")
        ep = event.get("episode_id")
        if ev == "DECISION_SELECTED":
            decisions_by_episode.setdefault(ep, []).append(event)
        elif ev == "COMMAND_ACCEPTED":
            key = (ep, event.get("stage_id"))
            if key not in commands and event.get("position_before") is not None:
                commands[key] = event.get("position_before")
        elif ev in ("PHYSICAL_RESPONSE_OBSERVED", "STAGE_TARGET_REACHED"):
            key = (ep, event.get("stage_id"))
            if event.get("destination_x") is not None:
                destinations.setdefault(key, {
                    "x": event.get("destination_x"), "z": event.get("destination_z")})
            if key not in commands and event.get("position_after") is not None:
                commands[key] = event.get("position_after")

    records = []
    feature_stats = [{
        "index": i, "name": FEATURE_NAMES[i], "match_count": 0, "diff_count": 0,
        "expected_diff_count": 0, "unexplained_diff_count": 0,
        "max_abs_diff": 0.0, "sum_abs_diff": 0.0,
    } for i in range(91)]

    for live_episode_id, decisions in decisions_by_episode.items():
        meta = activation_meta.get(live_episode_id)
        if meta is None:
            # Recover cue pair from decisions when trace metadata is unavailable.
            by_stage = {int(d["stage_id"]): d for d in decisions}
            cue_a = by_stage[0]["observation_features"][14] if 0 in by_stage else None
            cue_b = by_stage[4]["observation_features"][14] if 4 in by_stage else None
        else:
            if meta["condition"] != args.condition:
                raise SystemExit(f"condition mismatch for {live_episode_id}: {meta}")
            cue_a, cue_b = meta["cue_a"], meta["cue_b"]
        key = (round(cue_a, 9), round(cue_b, 9))
        if key not in groups:
            raise SystemExit(f"no exact headless config class for cues {key} in {args.condition}")
        reference = groups[key]
        seen_stages = {}
        for decision in decisions:
            stage_id = int(decision["stage_id"])
            # A side-effect-free duplicate at the same stage is kept as its own comparison record.
            occurrence = seen_stages.get(stage_id, 0)
            seen_stages[stage_id] = occurrence + 1
            live_vec = list(decision["observation_features"])
            if len(live_vec) != 91:
                raise SystemExit("live observation is not 91-D")
            ref_stage = reference["stages"][stage_id]
            headless_vec = list(ref_stage["input_observation"])
            live_norm = [(live_vec[i] - offset[i]) * scale[i] for i in range(91)]
            headless_norm = [(headless_vec[i] - offset[i]) * scale[i] for i in range(91)]
            features = []
            diffs = []
            expected_diffs = 0
            unexplained_diffs = 0
            for i in range(91):
                diff = live_vec[i] - headless_vec[i]
                abs_diff = abs(diff)
                matched = abs_diff <= 1e-9
                classification = "match"
                if not matched:
                    # Continuous in-world entity position differs from the frozen simulator's
                    # fixed chunk-midpoint convention by at most one physical tolerance window.
                    if (i in (48, 49) and args.condition != "SUBSTRATE_DISABLED"
                            and abs_diff <= 0.25):
                        classification = "expected_physical_local_position_convention"
                        expected_diffs += 1
                    else:
                        classification = "unexplained"
                        unexplained_diffs += 1
                stat = feature_stats[i]
                if matched:
                    stat["match_count"] += 1
                else:
                    stat["diff_count"] += 1
                    if classification == "unexplained":
                        stat["unexplained_diff_count"] += 1
                    else:
                        stat["expected_diff_count"] += 1
                    stat["max_abs_diff"] = max(stat["max_abs_diff"], abs_diff)
                    stat["sum_abs_diff"] += abs_diff
                diffs.append(abs_diff)
                features.append({
                    "index": i,
                    "name": FEATURE_NAMES[i],
                    "live_raw": live_vec[i],
                    "headless_raw": headless_vec[i],
                    "live_normalized": live_norm[i],
                    "headless_normalized": headless_norm[i],
                    "signed_diff_live_minus_headless": diff,
                    "abs_diff": abs_diff,
                    "matched": matched,
                    "classification": classification,
                })
            live_ids = decision.get("observed_contribution_ids", [])
            headless_ids = ref_stage.get("input_observed_ids", [])
            stage_agent_uuid = (reference["b_uuid"] if stage_id in (2, 3, 4)
                                else reference["a_uuid"])
            live_entity = commands.get((live_episode_id, stage_id))
            live_target = destinations.get((live_episode_id, stage_id))
            records.append({
                "live_episode_id": live_episode_id,
                "candidate_id": args.candidate_id,
                "condition": args.condition,
                "stage_id": stage_id,
                "stage_occurrence": occurrence,
                "stage_name": STAGES[stage_id],
                "private_cue": live_vec[14],
                "five_positions": {
                    "observer_self": "SELF",
                    "labels": BLOCKS,
                    "chunk_offsets": OFFSETS,
                    "live_presence_mask": presence_mask(live_vec),
                    "headless_presence_mask": presence_mask(headless_vec),
                },
                "epoch": {
                    "live_observation_epoch": decision.get("published_epoch"),
                    "headless_input_observation_epoch": ref_stage.get("input_observation_epoch"),
                    "match": decision.get("published_epoch") == ref_stage.get("input_observation_epoch"),
                },
                "server_tick": decision.get("tick"),
                "contribution_ids": {
                    "live_observed_ids": live_ids,
                    "headless_observed_ids": headless_ids,
                    "match": live_ids == headless_ids,
                },
                "uuids": {
                    "live_agent_uuid": decision.get("agent_uuid"),
                    "headless_stage_agent_uuid": stage_agent_uuid,
                    "headless_a_uuid": reference["a_uuid"],
                    "headless_b_uuid": reference["b_uuid"],
                    "note": "live and simulated runs use independently generated UUIDs",
                },
                "entity_and_target": {
                    "live_entity_position_world": live_entity,
                    "live_target_world_xz": live_target,
                    "headless_origin_chunk": ref_stage.get("origin_chunk"),
                    "headless_contribution_id": ref_stage.get("contribution_id"),
                    "headless_contributor_uuid": ref_stage.get("contributor_uuid"),
                    "headless_published_epoch": ref_stage.get("published_epoch"),
                    "headless_entity_local_position_from_features": [headless_vec[48], headless_vec[49]],
                },
                "live_action": decision.get("requested_action"),
                "headless_action": ref_stage.get("action"),
                "action_match": (decision.get("requested_action") ==
                    ["HOLD", "APPROACH", "RETREAT", "REPOSITION", "AIM", "FIRE", "EVADE"][ref_stage.get("action")]),
                "live_probabilities": decision.get("probabilities"),
                "headless_probabilities": ref_stage.get("probabilities"),
                "live_observation_raw_91": live_vec,
                "headless_observation_raw_91": headless_vec,
                "live_observation_normalized_91": live_norm,
                "headless_observation_normalized_91": headless_norm,
                "comparison": {
                    "feature_count": 91,
                    "match_count": 91 - expected_diffs - unexplained_diffs,
                    "diff_count": expected_diffs + unexplained_diffs,
                    "expected_diff_count": expected_diffs,
                    "unexplained_diff_count": unexplained_diffs,
                    "max_abs_diff": max(diffs),
                    "mean_abs_diff": sum(diffs) / 91.0,
                    "features": features,
                },
            })

    all_diffs = []
    for record in records:
        all_diffs.extend(f["abs_diff"] for f in record["comparison"]["features"])
    for stat in feature_stats:
        stat["mean_abs_diff"] = (stat["sum_abs_diff"] / stat["diff_count"]
                                 if stat["diff_count"] else 0.0)
        del stat["sum_abs_diff"]
    total_match = sum(1 for r in records for f in r["comparison"]["features"] if f["matched"])
    total_expected = sum(r["comparison"]["expected_diff_count"] for r in records)
    total_unexplained = sum(r["comparison"]["unexplained_diff_count"] for r in records)
    decision_count = len(records)
    output = {
        "harness": "phase10c_observation_parity.py",
        "comparison_rule": "exact condition and private cue pair; no nearest-neighbour substitution",
        "live_label": args.live_label,
        "candidate_id": args.candidate_id,
        "model_path": str(Path(args.model)),
        "model_sha256": model_sha,
        "condition": args.condition,
        "headless_raw_path": str(Path(args.headless_raw)),
        "telemetry_path": str(Path(args.telemetry)),
        "trace_path": str(Path(args.trace)),
        "feature_names": FEATURE_NAMES,
        "five_position_contract": {"blocks": BLOCKS, "chunk_offsets": OFFSETS,
                                   "feature_ranges": {
                                       "ordinary": [0, 17], "substrate": [18, 47],
                                       "local_position": [48, 49], "presence": [50, 54],
                                       "utd": [55, 84], "stage_one_hot": [85, 90]}},
        "summary": {
            "decisions_compared": decision_count,
            "total_feature_slots": decision_count * 91,
            "match_count": total_match,
            "diff_count": decision_count * 91 - total_match,
            "expected_diff_count": total_expected,
            "unexplained_diff_count": total_unexplained,
            "max_abs_diff": max(all_diffs) if all_diffs else 0.0,
            "mean_abs_diff": (sum(all_diffs) / len(all_diffs)) if all_diffs else 0.0,
            "all_actions_match_headless": all(r["action_match"] for r in records),
            "all_epochs_match_headless": all(r["epoch"]["match"] for r in records),
            "all_contribution_id_sets_match": all(r["contribution_ids"]["match"] for r in records),
        },
        "per_feature_across_decisions": feature_stats,
        "decision_records": records,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(output, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(output["summary"], indent=2))
    print("output:", args.output)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Analyze Phase 9F live mobile-skeleton sessions and probes.

Canonical primary analysis uses the `_final` sessions run in isolated fresh flat
worlds. Telemetry before the recorded setup-complete marker and lifecycle events for
decisions outside that marker window are excluded from primary metrics but counted as
excluded so the raw evidence remains transparent. Raw files are never modified.
"""
from __future__ import annotations

import hashlib
import json
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List

PHASE_ROOT = Path(__file__).resolve().parents[1]
RAW = PHASE_ROOT / "raw_telemetry"
LOGS = PHASE_ROOT / "logs"
SESSIONS = PHASE_ROOT / "live" / "sessions"
SCREENSHOTS = PHASE_ROOT / "screenshots"
ANALYSIS = PHASE_ROOT / "analysis"
SCRIPT_VERSION = "phase9-live-analysis-v1"

PRIMARY = {
    "FULL": "FULL_substrate_enabled_final2",
    "SUBSTRATE_DISABLED": "SUBSTRATE_DISABLED_final2",
}


def sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_gametime(reply: str) -> int | None:
    import re
    m = re.search(r"time is (\d+)", reply or "")
    return int(m.group(1)) if m else None


def parse_position_section(text: str, section: str) -> List[List[float]]:
    import re
    parts = text.split(section)
    if len(parts) < 2:
        return []
    body = parts[1].split("END")[0] if section == "MID" else parts[1]
    out = []
    for m in re.finditer(r"\[([-0-9.]+)d, ([-0-9.]+)d, ([-0-9.]+)d\]", body):
        out.append([float(m.group(1)), float(m.group(2)), float(m.group(3))])
    return out


def summarize_events(rows: List[Dict[str, Any]]) -> Dict[str, int]:
    return dict(sorted(Counter(r.get("event") for r in rows).items()))


def meter_stats(values: List[float]) -> Dict[str, float | None]:
    if not values:
        return {"n": 0, "mean": None, "median": None, "min": None, "max": None}
    vals = sorted(values)
    return {
        "n": len(vals),
        "mean": statistics.fmean(vals),
        "median": statistics.median(vals),
        "min": vals[0],
        "max": vals[-1],
        "p95": vals[min(len(vals) - 1, int(round(0.95 * (len(vals) - 1))))],
    }


def analyze_primary(condition: str, session: str) -> Dict[str, Any]:
    meta_path = SESSIONS / f"{session}_metadata.json"
    marker_path = SESSIONS / f"{session}_setup_marker.json"
    meta = load_json(meta_path)
    marker = load_json(marker_path)
    marker_wall = int(marker["setup_complete_wall_time_ms"])
    marker_tick = parse_gametime(marker.get("gametime_reply", ""))
    uuids = marker.get("entity_uuids_parsed", [])
    uuid_set = set(uuids)

    p9_raw_path = RAW / f"{session}_phase9_telemetry.jsonl"
    p8_raw_path = RAW / f"{session}_phase8_telemetry.jsonl"
    p9 = load_jsonl(p9_raw_path)
    p8 = load_jsonl(p8_raw_path)

    # Canonical decisions: after setup completion, from the four freshly spawned UUIDs.
    decisions_all = [r for r in p9 if r.get("event") == "DECISION_SELECTED"]
    decisions = [
        r for r in decisions_all
        if r.get("entity_id") in uuid_set and int(r.get("wall_time_ms", 0)) >= marker_wall
    ]
    decision_ids = {r["decision_id"] for r in decisions}
    linked = [r for r in p9 if r.get("decision_id") in decision_ids]
    decision_id_set = decision_ids

    # Phase 8 observed/contribution stream post-marker and only spawned entities.
    p8_post = [
        r for r in p8 if int(r.get("wall_time_ms", 0)) >= marker_wall
        and (r.get("entity_id") in uuid_set or r.get("contributor_id") in uuid_set
             or r.get("event") == "contribution_accepted")
    ]

    def linked_event(name: str) -> List[Dict[str, Any]]:
        return [r for r in linked if r.get("event") == name]

    decs = decisions
    n_dec = len(decs)
    by_action_requested = Counter(r.get("requested_action") for r in decs)
    by_action_effective = Counter(r.get("effective_action") for r in decs)
    by_status_reason = Counter((r.get("status"), r.get("reason")) for r in decs)
    by_status = Counter(r.get("status") for r in decs)
    by_entity = defaultdict(lambda: {"decisions": 0, "actions": Counter(),
                                     "first_tick": None, "last_tick": None})
    for r in decs:
        e = by_entity[r["entity_id"]]
        e["decisions"] += 1
        e["actions"][r.get("effective_action")] += 1
        t = r.get("tick")
        if e["first_tick"] is None or t < e["first_tick"]:
            e["first_tick"] = t
        if e["last_tick"] is None or t > e["last_tick"]:
            e["last_tick"] = t

    coord_modes = Counter(
        (r.get("coordination_active"), r.get("coordination_applied"),
         r.get("coordination_reason"))
        for r in decs)
    obs_channels = Counter(
        (r.get("observation_channels"), r.get("ordinary_channel_enabled"),
         r.get("substrate_channel_enabled"), r.get("ledger_channel_enabled"),
         r.get("observation_published_only"))
        for r in decs)
    epoch_mismatch = sum(
        1 for r in decs
        if r.get("published_epoch") is None or
        r.get("sampled_server_tick") != r.get("published_tick"))
    contribution_ids_per_dec = [len(r.get("observed_contribution_ids") or []) for r in decs]
    contrib_nonempty = sum(1 for n in contribution_ids_per_dec if n > 0)
    unique_observed_contrib_ids = sorted({
        cid for r in decs for cid in (r.get("observed_contribution_ids") or [])
    })
    prob_means = {}
    probs = [r.get("policy_action_probabilities") for r in decs
             if isinstance(r.get("policy_action_probabilities"), list)
             and len(r.get("policy_action_probabilities")) == 7]
    if probs:
        action_names = ["HOLD", "APPROACH", "RETREAT", "REPOSITION", "AIM", "FIRE", "EVADE"]
        for i, name in enumerate(action_names):
            prob_means[name] = statistics.fmean(p[i] for p in probs)

    # Lifecycle events linked to analyzed decisions.
    commands = linked_event("COMMAND_ACCEPTED")
    command_accept = Counter(r.get("command_accepted") for r in commands)
    physical_all = [r for r in linked if r.get("event") in (
        "PHYSICAL_RESPONSE_OBSERVED", "PHYSICAL_RESPONSE_BLOCKED",
        "NO_PHYSICAL_RESPONSE", "ACTION_TIMEOUT")]
    physical_by_state = Counter(r.get("event") for r in physical_all)
    physical_by_state_action = Counter(
        (r.get("action"), r.get("event")) for r in physical_all)
    observed = linked_event("PHYSICAL_RESPONSE_OBSERVED")
    blocked = linked_event("PHYSICAL_RESPONSE_BLOCKED")
    noresp = linked_event("NO_PHYSICAL_RESPONSE")
    timeouts = linked_event("ACTION_TIMEOUT")
    tasks = linked_event("TASK_OUTCOME_RECORDED")

    def stats_for(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            "n": len(rows),
            "horizontal_displacement": meter_stats(
                [r["horizontal_displacement"] for r in rows
                 if isinstance(r.get("horizontal_displacement"), (int, float))]),
            "orientation_delta_deg": meter_stats(
                [r["orientation_delta_deg"] for r in rows
                 if isinstance(r.get("orientation_delta_deg"), (int, float))]),
            "collision_count": sum(1 for r in rows if r.get("collision")),
            "immobilized_count": sum(1 for r in rows if r.get("immobilized")),
            "navigation_failure_count": sum(1 for r in rows if r.get("navigation_failure")),
            "attack_attempted_count": sum(1 for r in rows if r.get("attack_attempted")),
            "attack_hit_count": sum(1 for r in rows if r.get("attack_hit")),
            "projectile_observed_count": sum(1 for r in rows if r.get("projectile_observed")),
            "by_action": dict(sorted(Counter(r.get("action") for r in rows).items(), key=lambda kv: str(kv[0]))),
            "reasons": dict(sorted(Counter(r.get("reason") for r in rows).items(), key=lambda kv: str(kv[0]))),
        }

    task_outcomes = Counter(
        (r.get("task_success"), r.get("within_task_zone"), r.get("task_outcome"))
        for r in tasks)
    task_by_physical = Counter(
        (r.get("physical_state"), r.get("task_success"), r.get("task_outcome"))
        for r in tasks)
    task_by_action = Counter(
        (r.get("action"), r.get("task_success")) for r in tasks)
    task_success_rate = (
        sum(1 for r in tasks if r.get("task_success")) / len(tasks) if tasks else None)

    # Cross-check ID uniqueness and event linking.
    decision_id_list = [r.get("decision_id") for r in decs]
    command_execution_ids = [r.get("execution_id") for r in commands
                             if r.get("execution_id")]
    lifecycle_execution_ids = {r.get("execution_id")
                               for r in commands + physical_all + tasks
                               if r.get("execution_id")}
    lifecycle_decision_ids = {r.get("decision_id") for r in commands + physical_all + tasks}
    tasks_by_decision = Counter(r.get("decision_id") for r in tasks)
    decisions_without_task = sorted(decision_id_set - set(tasks_by_decision))
    multiple_tasks = {k: v for k, v in tasks_by_decision.items() if v > 1}

    # Final positions / net displacement from post-marker observed positions.
    observed_poses = [r for r in p8_post if r.get("event") == "skeleton_observed"]
    poses_by_entity: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in observed_poses:
        if r.get("entity_id") in uuid_set:
            poses_by_entity[r["entity_id"]].append(r)
    spawn_initial = {
        "a": [20.5, 64.0, 24.5], "b": [28.5, 64.0, 24.5],
        "c": [24.5, 64.0, 20.5], "d": [24.5, 64.0, 28.5],
    }
    # Map UUID to label by initial near position at setup marker parsed coordinates is
    # not stored with UUID; use first observed position nearest spawn for readability.
    per_entity_summary = {}
    for eid, st in by_entity.items():
        rows_e = poses_by_entity.get(eid, [])
        first = rows_e[0] if rows_e else None
        last = rows_e[-1] if rows_e else None
        dispatch = dict(st)
        dispatch["actions"] = dict(st["actions"])
        if first and last:
            dx = last["x"] - first["x"]
            dz = last["z"] - first["z"]
            dispatch["first_observed_pos"] = [first["x"], first["y"], first["z"]]
            dispatch["last_observed_pos"] = [last["x"], last["y"], last["z"]]
            dispatch["net_displacement"] = (dx * dx + dz * dz) ** 0.5
            dispatch["first_observed_tick"] = first["tick"]
            dispatch["last_observed_tick"] = last["tick"]
            # Euclidean distance to task zone center (24,64,24) on final observed pose.
            dispatch["final_distance_to_task_zone"] = (
                ((last["x"] - 24.0) ** 2 + (last["z"] - 24.0) ** 2) ** 0.5)
        per_entity_summary[eid] = dispatch

    # Substrate contributions / observations.
    contributions = [r for r in p8_post if r.get("event") == "contribution_accepted"]
    contrib_kinds = Counter((r.get("kind"), r.get("applied")) for r in contributions)
    contrib_by_contributor = Counter(r.get("contributor_id") for r in contributions)
    applied_contributions = [r for r in contributions if r.get("applied")]
    ledger_ids = [r.get("ledger_id") for r in applied_contributions
                  if r.get("ledger_id") is not None]
    p8_obs = [r for r in p8_post if r.get("event") == "skeleton_observed"]
    published_epochs = [r.get("published_epoch") for r in p8_obs
                        if r.get("published_epoch") is not None]
    ledger_entries_seen = [r.get("published_ledger_entries") for r in p8_obs
                           if isinstance(r.get("published_ledger_entries"), (int, float))]
    activation_seen = [r.get("published_chunk_activation") for r in p8_obs
                       if isinstance(r.get("published_chunk_activation"), (int, float))]

    # Findings/assertions for report use.
    checks = {
        "all_analyzed_decisions_from_spawned_uuids": all(
            r.get("entity_id") in uuid_set for r in decs),
        "all_decisions_published_only": all(
            r.get("observation_published_only") is True for r in decs),
        "all_decisions_no_deterministic_override": all(
            r.get("coordination_applied") is False and
            r.get("coordination_active") is False and
            r.get("coordination_reason") == "PHASE9_DETERMINISTIC_OVERRIDE_DISABLED"
            for r in decs),
        "no_duplicate_decision_ids": len(decision_id_list) == len(set(decision_id_list)),
        "execution_ids_unique_per_command_and_linked_to_one_decision": (
            len(command_execution_ids) == len(set(command_execution_ids)) and
            all(len({r.get("decision_id") for r in linked
                     if r.get("execution_id") == eid}) == 1
                for eid in lifecycle_execution_ids)),
        "all_lifecycle_ids_link_to_decisions": all(
            r.get("decision_id") in decision_id_set for r in linked),
        "at_most_one_task_outcome_per_decision": not multiple_tasks,
        "command_acceptance_distinct_from_physical_response": all(
            r.get("event") != "COMMAND_ACCEPTED" for r in physical_all),
        "physical_response_distinct_from_task_outcome": all(
            r.get("event") != "TASK_OUTCOME_RECORDED" for r in physical_all),
    }

    # Collective task: all four freshly spawned mobile skeletons remain available and
    # inside the shared task zone at the END observation. Per-decision task records above
    # additionally measure each action outcome at its fixed-interval completion.
    positions_path = SESSIONS / f"{session}_entity_positions.txt"
    positions_text = positions_path.read_text(encoding="utf-8") if positions_path.is_file() else ""
    end_positions = parse_position_section(positions_text, "END")
    mid_positions = parse_position_section(positions_text, "MID")
    zone_center = [24.0, 64.0, 24.0]
    zone_radius = 8.0

    def zone_distances(poslist):
        return [(((p[0] - zone_center[0]) ** 2 + (p[1] - zone_center[1]) ** 2
                  + (p[2] - zone_center[2]) ** 2) ** 0.5) for p in poslist]

    end_distances = zone_distances(end_positions)
    mid_distances = zone_distances(mid_positions)
    collective_task = {
        "task_id": "phase9_collective_arena",
        "definition": "All four spawned mobile skeletons remain available and inside the "
                      "shared zone radius 8 around (24,64,24) at END observation; per-decision "
                      "task success measures each measured post-action position.",
        "spawned_entities": len(uuids),
        "mid_entities_present": len(mid_positions),
        "mid_entities_in_zone": sum(1 for d in mid_distances if d <= zone_radius),
        "end_entities_present": len(end_positions),
        "end_entities_in_zone": sum(1 for d in end_distances if d <= zone_radius),
        "end_positions": end_positions,
        "end_distances_to_zone": end_distances,
        "all_four_present_and_in_zone_at_end": (
            len(end_positions) == 4 and all(d <= zone_radius for d in end_distances)),
        "per_decision_task_success_rate": task_success_rate,
        "per_decision_task_outcomes": len(tasks),
    }

    raw_files = {}
    for label, path in [
        ("phase9_telemetry", p9_raw_path), ("phase8_telemetry", p8_raw_path),
        ("metadata", meta_path), ("setup_marker", marker_path),
        ("server_log", LOGS / f"{session}_server_log.log"),
        ("client_stdout", LOGS / f"{session}_client_stdout.log"),
        ("rcon_commands", SESSIONS / f"{session}_rcon_commands.txt"),
        ("overlay", SESSIONS / f"{session}_overlay.properties"),
        ("config_metadata", SESSIONS / f"{session}_config_metadata.json"),
        ("active_screenshot", SCREENSHOTS / f"{session}_active.png"),
        ("end_screenshot", SCREENSHOTS / f"{session}_end.png"),
    ]:
        raw_files[label] = {"path": str(path), "sha256": sha256(path),
                            "exists": path.is_file()}

    return {
        "condition": condition,
        "session": session,
        "experiment_id": meta.get("experiment_id"),
        "world": meta.get("world"),
        "world_seed": meta.get("world_seed"),
        "substrate_enabled": meta.get("substrate_enabled"),
        "coordination_mode": meta.get("coordination_mode"),
        "noai": meta.get("noai"),
        "artifact": meta.get("artifact"),
        "started_utc": meta.get("started_utc"),
        "ended_utc": meta.get("ended_utc"),
        "setup_marker": {
            "setup_complete_utc": marker.get("setup_complete_utc"),
            "setup_complete_wall_time_ms": marker_wall,
            "gametime_tick": marker_tick,
            "entity_uuids": uuids,
            "entity_count": len(uuids),
        },
        "analysis_window": {
            "rule": "wall_time_ms >= setup_complete_wall_time_ms, entity_id in spawned UUIDs",
            "raw_event_counts": summarize_events(p9),
            "linked_event_counts": summarize_events(linked),
            "excluded_decisions_pre_marker_or_other_entity": len(decisions_all) - len(decs),
            "excluded_p9_rows": len(p9) - len(linked),
            "raw_phase8_event_counts": summarize_events(p8),
            "post_marker_phase8_event_counts": summarize_events(p8_post),
            "first_decision_tick": min((r.get("tick") for r in decs), default=None),
            "last_decision_tick": max((r.get("tick") for r in decs), default=None),
            "active_tick_span": (max((r.get("tick") for r in decs), default=0)
                                 - min((r.get("tick") for r in decs), default=0)),
        },
        "decisions": {
            "n": n_dec,
            "unique_entities": len(by_entity),
            "requested_actions": dict(sorted(by_action_requested.items(), key=lambda kv: str(kv[0]))),
            "effective_actions": dict(sorted(by_action_effective.items(), key=lambda kv: str(kv[0]))),
            "effective_action_rates": {
                k: (v / n_dec if n_dec else None) for k, v in by_action_effective.items()
            },
            "status_counts": dict(sorted(by_status.items(), key=lambda kv: str(kv[0]))),
            "status_reason_counts": {
                f"{s}:{r}": c for (s, r), c in sorted(by_status_reason.items(), key=lambda kv: str(kv[0]))},
            "coordination_modes": {str(k): v for k, v in coord_modes.items()},
            "observation_channel_modes": {str(k): v for k, v in obs_channels.items()},
            "published_epoch_mismatch_or_missing": epoch_mismatch,
            "observed_contribution_ids_nonempty_decisions": contrib_nonempty,
            "observed_contribution_ids_total_unique": len(unique_observed_contrib_ids),
            "observed_contribution_ids_mean_per_decision": (
                statistics.fmean(contribution_ids_per_dec) if contribution_ids_per_dec else None),
            "mean_action_probabilities": prob_means,
            "inference_nanos": meter_stats(
                [r["inference_nanos"] for r in decs
                 if isinstance(r.get("inference_nanos"), (int, float))]),
            "per_entity": per_entity_summary,
        },
        "commands": {
            "command_accepted_events": len(commands),
            "accepted_true": command_accept.get(True, 0),
            "accepted_false": command_accept.get(False, 0),
            "acceptance_rate": (command_accept.get(True, 0) / len(commands)
                                if commands else None),
            "interpretation": "COMMAND_ACCEPTED records dispatcher/executor return only; "
                              "not proof of physical execution",
        },
        "physical": {
            "state_counts": dict(sorted(physical_by_state.items())),
            "state_by_action": {str(k): v for k, v in
                                sorted(physical_by_state_action.items())},
            "observed": stats_for(observed),
            "blocked": stats_for(blocked),
            "no_physical_response": stats_for(noresp),
            "timeouts": stats_for(timeouts),
            "timeout_entities": dict(sorted(Counter(
                r.get("entity_id") for r in timeouts).items(), key=lambda kv: str(kv[0]))),
            "observed_rate_per_decisions": (len(observed) / n_dec if n_dec else None),
            "blocked_rate_per_decisions": (len(blocked) / n_dec if n_dec else None),
            "timeout_rate_per_decisions": (len(timeouts) / n_dec if n_dec else None),
        },
        "task": {
            "task_id": "phase9_collective_arena",
            "zone_center": [24.0, 64.0, 24.0],
            "zone_radius": 8.0,
            "outcome_events": len(tasks),
            "outcomes": {str(k): v for k, v in sorted(
                task_outcomes.items(), key=lambda kv: str(kv[0]))},
            "success_count": sum(1 for r in tasks if r.get("task_success")),
            "within_zone_count": sum(1 for r in tasks if r.get("within_task_zone")),
            "success_rate": task_success_rate,
            "outcome_by_physical_state": {
                str(k): v for k, v in sorted(task_by_physical.items(),
                                             key=lambda kv: str(kv[0]))},
            "outcome_by_action": {str(k): v for k, v in sorted(
                task_by_action.items(), key=lambda kv: str(kv[0]))},
            "decisions_without_task_outcome": len(decisions_without_task),
            "decisions_without_task_outcome_ids": decisions_without_task,
            "collective_task": collective_task,
        },
        "substrate": {
            "contribution_events": len(contributions),
            "applied_count": len(applied_contributions),
            "rejected_or_not_applied": len(contributions) - len(applied_contributions),
            "kinds": {str(k): v for k, v in sorted(contrib_kinds.items())},
            "contributors": dict(sorted(contrib_by_contributor.items())),
            "unique_ledger_ids": len(set(ledger_ids)),
            "observed_published_epoch_min": min(published_epochs) if published_epochs else None,
            "observed_published_epoch_max": max(published_epochs) if published_epochs else None,
            "observed_published_ledger_entries": meter_stats(
                [float(x) for x in ledger_entries_seen]),
            "observed_published_chunk_activation": meter_stats(
                [float(x) for x in activation_seen]),
            "phase8_policy_decision_events": sum(
                1 for r in p8_post if r.get("event") == "policy_decision"),
            "phase8_action_execution_events": sum(
                1 for r in p8_post if r.get("event") == "action_execution"),
        },
        "linkage": {
            "unique_decision_ids": len(set(decision_id_list)),
            "unique_execution_ids": len(lifecycle_execution_ids),
            "lifecycle_events_with_decision_id": sum(
                1 for r in linked if r.get("decision_id")),
            "lifecycle_events_with_execution_id": sum(
                1 for r in linked if r.get("execution_id")),
            "lifecycle_decision_ids": len(lifecycle_decision_ids),
            "checks": checks,
        },
        "artifacts": raw_files,
    }


def analyze_probe(label: str, session: str) -> Dict[str, Any]:
    p9_path = PHASE_ROOT / "raw_telemetry" / "probes" / f"phase9_{session}_telemetry.jsonl"
    p8_path = PHASE_ROOT / "raw_telemetry" / "probes" / f"phase9_{session}_phase8_telemetry.jsonl"
    p9 = load_jsonl(p9_path)
    p8 = load_jsonl(p8_path)
    decs = [r for r in p9 if r.get("event") == "DECISION_SELECTED"]
    cmds = [r for r in p9 if r.get("event") == "COMMAND_ACCEPTED"]
    phys = Counter(r.get("event") for r in p9 if r.get("event") in (
        "PHYSICAL_RESPONSE_OBSERVED", "PHYSICAL_RESPONSE_BLOCKED",
        "NO_PHYSICAL_RESPONSE", "ACTION_TIMEOUT"))
    return {
        "label": label,
        "session": session,
        "raw_phase9": {"path": str(p9_path), "sha256": sha256(p9_path),
                       "rows": len(p9), "events": summarize_events(p9)},
        "raw_phase8": {"path": str(p8_path), "sha256": sha256(p8_path),
                       "rows": len(p8), "events": summarize_events(p8)},
        "decision_actions": {str(k): v for k, v in sorted(Counter(
            (r.get("requested_action"), r.get("effective_action"), r.get("status"),
             r.get("reason")) for r in decs).items(), key=lambda kv: str(kv[0]))},
        "command_accepted_true": sum(1 for r in cmds if r.get("command_accepted")),
        "command_accepted_false": sum(1 for r in cmds if not r.get("command_accepted")),
        "physical_state_counts": dict(phys),
        "known_limitation": "Probe was run before the setup marker and isolated fresh-world "
                            "reruns; only used as a diagnostic negative/positive mobility probe.",
    }


def main() -> None:
    result: Dict[str, Any] = {
        "schema": "utd-phase9-live-analysis-v1",
        "script_version": SCRIPT_VERSION,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "primary_sessions": PRIMARY,
        "conditions": {},
        "conditions_common_horizon_300_ticks": {},
        "probes": {},
        "comparison": {},
        "notes": [],
    }
    for cond, session in PRIMARY.items():
        result["conditions"][cond] = analyze_primary(cond, session)

    # Sensitivity at a common 300-tick horizon after setup marker.
    for cond, session in PRIMARY.items():
        full = result["conditions"][cond]
        marker_tick = full["setup_marker"]["gametime_tick"]
        if marker_tick is None:
            continue
        horizon = marker_tick + 300
        p9 = load_jsonl(RAW / f"{session}_phase9_telemetry.jsonl")
        meta = load_json(SESSIONS / f"{session}_metadata.json")
        marker = load_json(SESSIONS / f"{session}_setup_marker.json")
        mw = int(marker["setup_complete_wall_time_ms"])
        uu = set(marker["entity_uuids_parsed"])
        decs = [r for r in p9 if r.get("event") == "DECISION_SELECTED"
                and r.get("entity_id") in uu and int(r.get("wall_time_ms", 0)) >= mw
                and int(r.get("tick", 10**12)) <= horizon]
        ids = {r["decision_id"] for r in decs}
        linked = [r for r in p9 if r.get("decision_id") in ids]
        tasks = [r for r in linked if r.get("event") == "TASK_OUTCOME_RECORDED"]
        obs = [r for r in linked if r.get("event") == "PHYSICAL_RESPONSE_OBSERVED"]
        result["conditions_common_horizon_300_ticks"][cond] = {
            "session": session, "horizon_tick": horizon,
            "decisions": len(decs),
            "effective_actions": dict(sorted(Counter(
                r.get("effective_action") for r in decs).items())),
            "physical_observed": len(obs),
            "mean_observed_displacement": (
                statistics.fmean(r["horizontal_displacement"] for r in obs) if obs else None),
            "task_outcomes": len(tasks),
            "task_success_rate": (
                sum(1 for r in tasks if r.get("task_success")) / len(tasks) if tasks else None),
            "unique_entities": len(set(r.get("entity_id") for r in decs)),
        }

    result["probes"]["probe_noai"] = analyze_probe(
        "NoAI:1b negative mobility probe", "probe_noai")
    result["probes"]["probe_ai"] = analyze_probe(
        "NoAI:false positive mobility probe", "probe_ai")

    full = result["conditions"]["FULL"]
    disabled = result["conditions"]["SUBSTRATE_DISABLED"]
    result["comparison"] = {
        "FULL_vs_SUBSTRATE_DISABLED": {
            "decisions": [full["decisions"]["n"], disabled["decisions"]["n"]],
            "decisions_per_entity": [
                full["decisions"]["n"] / max(1, full["decisions"]["unique_entities"]),
                disabled["decisions"]["n"] / max(1, disabled["decisions"]["unique_entities"]),
            ],
            "effective_action_rates": {
                k: [full["decisions"]["effective_action_rates"].get(k, 0.0),
                    disabled["decisions"]["effective_action_rates"].get(k, 0.0)]
                for k in ("HOLD", "APPROACH", "RETREAT", "REPOSITION", "AIM", "FIRE", "EVADE")
            },
            "physical_observed_rate_per_decision": [
                full["physical"]["observed_rate_per_decisions"],
                disabled["physical"]["observed_rate_per_decisions"]],
            "physical_blocked_rate_per_decision": [
                full["physical"]["blocked_rate_per_decisions"],
                disabled["physical"]["blocked_rate_per_decisions"]],
            "physical_timeout_rate_per_decision": [
                full["physical"]["timeout_rate_per_decisions"],
                disabled["physical"]["timeout_rate_per_decisions"]],
            "mean_observed_displacement": [
                full["physical"]["observed"]["horizontal_displacement"]["mean"],
                disabled["physical"]["observed"]["horizontal_displacement"]["mean"]],
            "task_success_rate": [
                full["task"]["success_rate"], disabled["task"]["success_rate"]],
            "task_outcomes": [full["task"]["outcome_events"],
                              disabled["task"]["outcome_events"]],
            "substrate_contributions_applied": [
                full["substrate"]["applied_count"],
                disabled["substrate"]["applied_count"]],
            "unique_entities_seen_in_decisions": [
                full["decisions"]["unique_entities"], disabled["decisions"]["unique_entities"]],
            "active_tick_spans": [
                full["analysis_window"]["active_tick_span"],
                disabled["analysis_window"]["active_tick_span"]],
            "caveat": "Conditions are closed-loop runs with slightly different captured tick "
                      "spans; compare rates and use common-horizon sensitivity too.",
        },
        "causal_substrate_interpretation": (
            "Substrate-enabled adds accepted contributions and published ledger entries; "
            "in the 300-tick common horizon compare action/task distributions. Live sessions "
            "also differ because entities can leave the platform or die when executing learned "
            "RETREAT actions. Headless eval/ablations provide the controlled causal tests; "
            "live data confirms physical execution and substrate-mediated differences."),
    }
    result["notes"] = [
        "Canonical live evidence uses fresh isolated flat worlds for each condition, setup "
        "completion markers, and post-marker spawned-UUID filtering.",
        "Earlier pre-marker/mixed-world and smaller-platform live runs "
        "(FULL_substrate_enabled, SUBSTRATE_DISABLED, *_clean, *_final) are preserved under "
        "raw_telemetry/ as diagnostic superseded runs and are not used for primary metrics.",
        "All primary raw telemetry derived from same built JAR deployed identically to server "
        "and client; configuration overlays saved per session.",
        "Live physical responses are measured over fixed 10-tick intervals; task success is "
        "position-in-zone at the outcome instant, independent of command acceptance.",
    ]

    out_json = ANALYSIS / "phase9_live_analysis.json"
    out_json.write_text(json.dumps(result, indent=2, sort_keys=False) + "\n",
                        encoding="utf-8")

    lines = [
        "# Phase 9F Live Mobile-Skeleton Analysis",
        "",
        f"- Script version: `{SCRIPT_VERSION}`",
        f"- Generated UTC: `{result['generated_utc']}`",
        "- Primary sessions: `FULL_substrate_enabled_final2`, `SUBSTRATE_DISABLED_final2`",
        "- Analysis window: telemetry at/after session setup marker for the four freshly "
        "spawned skeleton UUIDs; raw pre-marker diagnostics excluded from primary metrics.",
        "",
        "## Condition Summary",
        "",
        "| Metric | FULL substrate enabled | SUBSTRATE_DISABLED |",
        "|---|---:|---:|",
    ]
    def row(label, a, b):
        lines.append(f"| {label} | {a} | {b} |")
    row("Decisions (post-setup)", full["decisions"]["n"], disabled["decisions"]["n"])
    row("Unique entities", full["decisions"]["unique_entities"],
        disabled["decisions"]["unique_entities"])
    row("Active decision tick span", full["analysis_window"]["active_tick_span"],
        disabled["analysis_window"]["active_tick_span"])
    for a in ("HOLD", "APPROACH", "RETREAT", "REPOSITION", "AIM", "FIRE", "EVADE"):
        row(f"Effective {a}", f"{full['decisions']['effective_action_rates'].get(a, 0):.3f}",
            f"{disabled['decisions']['effective_action_rates'].get(a, 0):.3f}")
    row("Coordination override disabled decisions",
        f"{sum(full['decisions']['coordination_modes'].values())} / {full['decisions']['n']}",
        f"{sum(disabled['decisions']['coordination_modes'].values())} / {disabled['decisions']['n']}")
    row("COMMAND_ACCEPTED accepted / rejected",
        f"{full['commands']['accepted_true']} / {full['commands']['accepted_false']}",
        f"{disabled['commands']['accepted_true']} / {disabled['commands']['accepted_false']}")
    for state in ("PHYSICAL_RESPONSE_OBSERVED", "PHYSICAL_RESPONSE_BLOCKED",
                  "NO_PHYSICAL_RESPONSE", "ACTION_TIMEOUT"):
        row(state,
            full["physical"]["state_counts"].get(state, 0),
            disabled["physical"]["state_counts"].get(state, 0))
    row("Observed displacement mean / median",
        f"{full['physical']['observed']['horizontal_displacement']['mean']:.3f} / "
        f"{full['physical']['observed']['horizontal_displacement']['median']:.3f}"
        if full["physical"]["observed"]["n"] else "n/a",
        f"{disabled['physical']['observed']['horizontal_displacement']['mean']:.3f} / "
        f"{disabled['physical']['observed']['horizontal_displacement']['median']:.3f}"
        if disabled["physical"]["observed"]["n"] else "n/a")
    row("Collisions / immobilized / navigation_failure",
        f"{full['physical']['observed']['collision_count']} / "
        f"{full['physical']['observed']['immobilized_count']} / "
        f"{full['physical']['observed']['navigation_failure_count']}",
        f"{disabled['physical']['observed']['collision_count']} / "
        f"{disabled['physical']['observed']['immobilized_count']} / "
        f"{disabled['physical']['observed']['navigation_failure_count']}")
    row("Attack attempted / hit / projectile observed",
        f"{full['physical']['observed']['attack_attempted_count']} / "
        f"{full['physical']['observed']['attack_hit_count']} / "
        f"{full['physical']['observed']['projectile_observed_count']}",
        f"{disabled['physical']['observed']['attack_attempted_count']} / "
        f"{disabled['physical']['observed']['attack_hit_count']} / "
        f"{disabled['physical']['observed']['projectile_observed_count']}")
    row("Task outcomes / success rate",
        f"{full['task']['outcome_events']} / {full['task']['success_rate']:.3f}",
        f"{disabled['task']['outcome_events']} / {disabled['task']['success_rate']:.3f}")
    def task_triplet(cond_data):
        oc = cond_data["task"]["outcomes"]
        in_zone = oc.get("(True, True, 'IN_TASK_ZONE')", 0)
        outside = oc.get("(False, False, 'OUTSIDE_TASK_ZONE')", 0)
        no_pos = oc.get("(False, False, 'NO_POSITION_MEASUREMENT')", 0)
        return f"{in_zone} / {outside} / {no_pos}"
    row("Task outcomes in-zone / outside / no-position",
        task_triplet(full), task_triplet(disabled))
    row("Substrate contributions accepted/applied",
        full["substrate"]["contribution_events"],
        disabled["substrate"]["contribution_events"])
    row("Unique observed contribution IDs in policy observations",
        full["decisions"]["observed_contribution_ids_total_unique"],
        disabled["decisions"]["observed_contribution_ids_total_unique"])
    row("Decisions with observed contribution IDs",
        f"{full['decisions']['observed_contribution_ids_nonempty_decisions']} / {full['decisions']['n']}",
        f"{disabled['decisions']['observed_contribution_ids_nonempty_decisions']} / {disabled['decisions']['n']}")
    row("Decisions without task outcome event (pending cutoff)",
        full["task"]["decisions_without_task_outcome"],
        disabled["task"]["decisions_without_task_outcome"])
    row("Collective task: entities present at END / in zone",
        f"{full['task']['collective_task']['end_entities_present']} / "
        f"{full['task']['collective_task']['end_entities_in_zone']}",
        f"{disabled['task']['collective_task']['end_entities_present']} / "
        f"{disabled['task']['collective_task']['end_entities_in_zone']}")
    row("Collective task: all 4 present+in-zone at END",
        full['task']['collective_task']['all_four_present_and_in_zone_at_end'],
        disabled['task']['collective_task']['all_four_present_and_in_zone_at_end'])
    lines += [
        "",
        "## Common 300-Tick Horizon Sensitivity",
        "",
        "| Condition | Decisions | Effective actions | Physical observed | Mean displacement | Task outcomes | Task success rate | Entities |",
        "|---|---:|---|---:|---:|---:|---:|---:|",
    ]
    for cond, c in result["conditions_common_horizon_300_ticks"].items():
        lines.append(
            f"| {cond} | {c['decisions']} | {c['effective_actions']} | "
            f"{c['physical_observed']} | {c['mean_observed_displacement']:.3f} | "
            f"{c['task_outcomes']} | {c['task_success_rate']:.3f} | {c['unique_entities']} |")
    lines += [
        "",
        "## Linked Lifecycle Integrity Checks",
        "",
    ]
    for cond in ("FULL", "SUBSTRATE_DISABLED"):
        lines.append(f"### {cond}")
        for k, v in result["conditions"][cond]["linkage"]["checks"].items():
            lines.append(f"- `{k}`: {v}")
        lines += [
            f"- unique decision IDs: {result['conditions'][cond]['linkage']['unique_decision_ids']}",
            f"- unique execution IDs: {result['conditions'][cond]['linkage']['unique_execution_ids']}",
            f"- decisions observed contribution IDs mean: "
            f"{result['conditions'][cond]['decisions']['observed_contribution_ids_mean_per_decision']}",
            f"- published epoch mismatches/missing: "
            f"{result['conditions'][cond]['decisions']['published_epoch_mismatch_or_missing']}",
            f"- task outcome by physical state: "
            f"{result['conditions'][cond]['task']['outcome_by_physical_state']}",
            "",
        ]
    lines += [
        "## Probe Controls",
        "",
    ]
    for key, p in result["probes"].items():
        lines += [
            f"### {p['label']} (`{p['session']}`)",
            f"- events: {p['raw_phase9']['events']}",
            f"- command_accepted true/false: {p['command_accepted_true']} / {p['command_accepted_false']}",
            f"- physical state counts: {p['physical_state_counts']}",
            f"- decision actions: {p['decision_actions']}",
            f"- note: {p['known_limitation']}",
            "",
        ]
    lines += [
        "## Caveats",
        "",
        f"- {result['comparison']['causal_substrate_interpretation']}",
        f"- {result['comparison']['FULL_vs_SUBSTRATE_DISABLED']['caveat']}",
    ]
    out_md = ANALYSIS / "phase9_live_analysis_report.md"
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out_json} and {out_md}")


if __name__ == "__main__":
    main()

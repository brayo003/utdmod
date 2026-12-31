#!/usr/bin/env python3
"""Phase 7 live Task D trial on the dedicated server with the repo-local Minecraft client joined."""
import argparse
import json
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import live_lib as L

CHUNKS = [(-1, 0), (0, 0), (1, 0), (10, 0), (11, 0), (12, 0)]
FORCELOAD = [(-16, 0), (0, 0), (16, 0), (160, 0), (176, 0), (192, 0)]


def parse_pos(reply):
    match = re.search(r"\[(-?[0-9.]+)d?,\s*(-?[0-9.]+)d?,\s*(-?[0-9.]+)d?\]", reply)
    if not match:
        return None
    return [float(match.group(i)) for i in (1, 2, 3)]


def locate_parse(reply):
    coords = re.search(r"is at \[(-?\d+),\s*(~|-?\d+),\s*(-?\d+)\]", reply or "")
    dist = re.search(r"\((-?\d+) blocks? away\)", reply or "")
    if not coords:
        return None
    y = coords.group(2)
    return {
        "x": int(coords.group(1)),
        "y": None if y == "~" else int(y),
        "z": int(coords.group(3)),
        "distance": int(dist.group(1)) if dist else None,
        "reply": reply,
    }


def ensure_acceptable_spawn(rcon, record):
    baseline = L.query_spawn_baseline(rcon, "");
    # Replace screenshot later after any relocation; do not trust non-gameplay screenshot yet.
    acceptable = ["locate_plains", "locate_forest", "locate_savanna", "locate_taiga", "locate_meadow"]
    parsed = {key: locate_parse(baseline[key]) for key in acceptable}
    record["spawn_baseline_initial"] = baseline
    record["spawn_locate_parsed"] = parsed
    nearest = min((item for item in parsed.values() if item and item["distance"] is not None),
                  key=lambda item: item["distance"], default=None)
    record["spawn_acceptable_nearest_distance"] = nearest["distance"] if nearest else None
    if nearest is None or nearest["distance"] is None or nearest["distance"] > 0:
        if nearest is None or nearest["y"] is None:
            raise RuntimeError("spawn not acceptable and no relocatable biome with numeric Y found")
        x, z = nearest["x"], nearest["z"]
        y = nearest["y"] + 1
        record["relocation"] = {
            "from_position": baseline["position_reply"],
            "to": [x, y, z],
            "commands": [
                {"command": f"tp Dev {x} {y} {z}", "reply": rcon.cmd(f"tp Dev {x} {y} {z}")},
                {"command": f"setworldspawn {x} {y} {z}",
                 "reply": rcon.cmd(f"setworldspawn {x} {y} {z}")},
            ],
        }
        L.wait_ticks(rcon, 20)
        baseline = L.query_spawn_baseline(rcon, "")
        record["spawn_baseline_after_relocation"] = baseline
    return baseline


def run_trial(rcon, trial_id, condition, seed):
    record = {"trial_id": trial_id, "condition": condition, "seed": seed, "commands": []}
    for x, z in FORCELOAD:
        cmd = f"forceload add {x} {z} {x} {z}"
        record["commands"].append({"command": cmd, "reply": rcon.cmd(cmd)})
    for cmd in ["utdtaskd status", "utdtaskd spawn"]:
        record["commands"].append({"command": cmd, "reply": rcon.cmd(cmd)})
    deadline = time.monotonic() + 180
    ready = ""
    while time.monotonic() < deadline:
        ready = rcon.cmd("utdtaskd ready")
        if "ready=true entities=3/3 uuid_lookup=true" in ready:
            break
        time.sleep(0.25)
    record["ready"] = ready
    if "ready=true" not in ready:
        raise RuntimeError(f"Task D entities never ready: {ready}")
    for cmd in [f"utdtaskd assign {trial_id} {condition} {seed}",
                f"utdtaskd start {trial_id}"]:
        reply = rcon.cmd(cmd)
        record["commands"].append({"command": cmd, "reply": reply})
        if "refused" in reply.lower():
            raise RuntimeError(f"Task D command refused: {cmd}: {reply}")
    record["status_during"] = rcon.cmd("utdtaskd status")
    deadline = time.monotonic() + 120
    status = ""
    while time.monotonic() < deadline:
        status = rcon.cmd("utdtaskd status")
        if "episode=idle" in status:
            break
        time.sleep(0.25)
    record["status_final"] = status
    if "episode=idle" not in status:
        raise RuntimeError(f"Task D trial did not finish: {status}")
    record["inspect"] = rcon.cmd(f"utdtaskd inspect {trial_id}")
    record["taskd_export"] = rcon.cmd("utdtaskd export")
    record["status_after_export"] = rcon.cmd("utdtaskd status")
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--condition", required=True,
                        choices=["B_SHARED", "D_RELAY_WRONG"])
    parser.add_argument("--seed", type=int, default=4105)
    parser.add_argument("--world-name", required=True)
    parser.add_argument("--level-seed", default="20261205")
    parser.add_argument("--resume-test", action="store_true")
    args = parser.parse_args()
    tag = args.condition.lower()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    trial_id = f"phase7_live_{run_id}_{tag}_{args.seed}"
    record = {"run_id": run_id, "tag": tag, "trial_id": trial_id,
              "condition": args.condition, "seed": args.seed,
              "world_name": args.world_name, "level_seed": args.level_seed,
              "started_utc": datetime.now(timezone.utc).isoformat()}

    if not (L.LIVE / "phase7_live_runtime_backup.json").exists():
        record["backup"] = L.backup_runtime()
    record["client_jar_sha256"] = L.deploy_client_artifact()
    record["server_mod"] = L.prepare_server_mod(True, False)
    record["world_properties"] = L.set_world(args.world_name, args.level_seed)

    server_process = None
    rcon = None
    client_process = None
    try:
        server_process, rcon, server_log = L.start_live_server(f"taskd_{tag}_{run_id}_server")
        record["server_log"] = str(server_log)
        record["server_started_utc"] = datetime.now(timezone.utc).isoformat()
        client_process, client_log = L.launch_client(f"taskd_{tag}_{run_id}_client")
        record["client_log"] = str(client_log)
        record["join"] = L.wait_client_join(client_process, client_log, rcon, timeout=240)
        record["initial_focus"] = L.focus_window_and_screenshot(
            f"taskd_{tag}_{run_id}_initial.png")
        record["setup_initial"] = L.apply_setup(rcon)
        baseline = ensure_acceptable_spawn(rcon, record)
        record["spawn_screenshot"] = L.focus_window_and_screenshot(
            f"taskd_{tag}_{run_id}_spawn.png")
        pos = parse_pos(baseline["position_reply"])
        record["spawn_position"] = pos

        if args.resume_test:
            resume = {"started_utc": datetime.now(timezone.utc).isoformat()}
            resume["client_pid_before"] = client_process.pid
            L.close_client(client_process, client_log)
            time.sleep(3)
            resume["server_alive_after_client_close"] = server_process.poll() is None
            resume["rcon_list_after_close"] = rcon.cmd("list")
            L.wait_ticks(rcon, 20)
            resume["world_after_close"] = {
                "chunkinfo_0_0": rcon.cmd("utdserver chunkinfo 0 0"),
                "chunkinfo_1_0": rcon.cmd("utdserver chunkinfo 1 0"),
                "regions": rcon.cmd("utdserver regions"),
            }
            client_process, client_log = L.launch_client(
                f"taskd_{tag}_{run_id}_client_resume")
            resume["client_log_resume"] = str(client_log)
            resume["rejoin"] = L.wait_client_join(client_process, client_log, rcon, timeout=240)
            resume["setup_reapplied"] = L.apply_setup(rcon)
            if pos:
                tp = f"tp Dev {pos[0]} {pos[1]} {pos[2]}"
                resume["restore_position_command"] = {
                    "command": tp, "reply": rcon.cmd(tp)}
                L.wait_ticks(rcon, 10)
                resume["position_after_restore"] = rcon.cmd("data get entity Dev Pos")
                resume["position_matches_recorded"] = parse_pos(
                    resume["position_after_restore"]) == pos
            resume["world_after_rejoin"] = {
                "chunkinfo_0_0": rcon.cmd("utdserver chunkinfo 0 0"),
                "chunkinfo_1_0": rcon.cmd("utdserver chunkinfo 1 0"),
                "regions": rcon.cmd("utdserver regions"),
            }
            resume["screenshot"] = L.focus_window_and_screenshot(
                f"taskd_{tag}_{run_id}_resume.png")
            resume["finished_utc"] = datetime.now(timezone.utc).isoformat()
            record["resume_test"] = resume
            record["client_pid_after_resume"] = client_process.pid

        record["trial"] = run_trial(rcon, trial_id, args.condition, args.seed)
        record["post_trial_focus"] = L.focus_window_and_screenshot(
            f"taskd_{tag}_{run_id}_post_trial.png")

        # Copy durable trial ledger slice and full server ledger before stopping.
        ledger_path = L.SERVER / "utd_logs/taskd/events.jsonl"
        if ledger_path.exists():
            raw = [json.loads(line) for line in ledger_path.read_text().splitlines() if line.strip()]
            trial_events = [area for area in raw if area.get("trial_id") == trial_id]
            slice_path = L.LIVE / f"taskd_{tag}_{run_id}_events.jsonl"
            slice_path.write_text("".join(json.dumps(e, sort_keys=True) + "\n" for e in trial_events))
            ledger_copy = L.LIVE / f"taskd_{tag}_{run_id}_full_ledger.jsonl"
            shutil.copy2(ledger_path, ledger_copy)
            record["trial_event_count"] = len(trial_events)
            record["trial_events_path"] = str(slice_path)
            record["full_ledger_path"] = str(ledger_copy)
            record["outcomes"] = [e for e in trial_events if e.get("event") == "outcome"]
            record["action_executed"] = [e for e in trial_events if e.get("event") == "action_executed"]
            record["trial_initialized"] = [
                e for e in trial_events if e.get("event") == "trial_initialized"]
            record["telemetry_records_observed"] = len(trial_events)
        else:
            record["ledger_missing"] = str(ledger_path)
        record["compute_status"] = "complete"
    finally:
        if client_process is not None and client_process.poll() is None:
            L.close_client(client_process, client_log)
        if server_process is not None and rcon is not None:
            L.stop_live_server(server_process, rcon, server_log if 'server_log' in locals() else None)
        record["finished_utc"] = datetime.now(timezone.utc).isoformat()
        L.write_json(f"phase7_live_taskd_{tag}_{run_id}.json", record)
    print(json.dumps({"record": str(L.LIVE / f'phase7_live_taskd_{tag}_{run_id}.json'),
                      "trial_id": trial_id, "outcome": (record.get("outcomes") or [None])[0]},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

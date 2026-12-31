#!/usr/bin/env python3
"""Phase 7 live Arm B skeleton-controller gameplay probe on dedicated server + real client."""
import json
import math
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import live_lib as L
from run_live_taskd import ensure_acceptable_spawn


def parse_pos(reply):
    match = re.search(r"\[(-?[0-9.]+)d?,\s*(-?[0-9.]+)d?,\s*(-?[0-9.]+)d?\]", reply or "")
    return [float(match.group(i)) for i in (1, 2, 3)] if match else None


def chunk_of(pos):
    return math.floor(pos[0] // 16), math.floor(pos[2] // 16)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--world-name", required=True)
    parser.add_argument("--level-seed", default="20261205")
    args = parser.parse_args()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    tag = f"phase7_live_skel_{run_id}"
    record = {"run_id": run_id, "tag": tag, "world_name": args.world_name,
              "level_seed": args.level_seed,
              "started_utc": datetime.now(timezone.utc).isoformat()}
    if not (L.LIVE / "phase7_live_runtime_backup.json").exists():
        record["backup"] = L.backup_runtime()
    record["client_jar_sha256"] = L.deploy_client_artifact()
    record["server_mod"] = L.prepare_server_mod(False, True, policy="phase2")
    record["world_properties"] = L.set_world(args.world_name, args.level_seed)

    server_process = rcon = client_process = None
    server_log = client_log = None
    try:
        server_process, rcon, server_log = L.start_live_server(f"skel_{run_id}_server")
        record["server_log"] = str(server_log)
        client_process, client_log = L.launch_client(f"skel_{run_id}_client")
        record["client_log"] = str(client_log)
        record["join"] = L.wait_client_join(client_process, client_log, rcon, timeout=240)
        record["initial_focus"] = L.focus_window_and_screenshot(f"skel_{run_id}_initial.png")
        record["setup"] = L.apply_setup(rcon)
        record["commands"] = []
        def cmd(command):
            reply = rcon.cmd(command)
            record["commands"].append({"command": command, "reply": reply,
                                       "utc": datetime.now(timezone.utc).isoformat()})
            return reply

        baseline = ensure_acceptable_spawn(rcon, record)
        record["spawn_baseline"] = baseline
        record["player_pos_before"] = cmd("data get entity Dev Pos")
        player_pos = parse_pos(record["player_pos_before"])
        record["spawn_screenshot"] = L.focus_window_and_screenshot(f"skel_{run_id}_spawn.png")
        record["status_before"] = cmd("utdmarl status")
        record["taskd_status_before"] = cmd("utdtaskd status")
        record["marl_before_telemetry"] = cmd("utdmarl status")

        # Real vanilla skeleton spawned at the player's position (same chunk), persists, naturally has bow.
        record["summon_skeleton"] = cmd(
            f'execute at Dev run summon minecraft:skeleton ~ ~ ~ '
            f'{{Tags:["{tag}"],PersistenceRequired:1b}}')
        L.wait_ticks(rcon, 20)
        record["skeleton_pos_reply"] = cmd(
            f'data get entity @e[type=minecraft:skeleton,tag={tag},limit=1] Pos')
        skeleton_pos = parse_pos(record["skeleton_pos_reply"]) or player_pos
        record["skeleton_pos"] = skeleton_pos
        record["skeleton_uuid_reply"] = cmd(
            f'data get entity @e[type=minecraft:skeleton,tag={tag},limit=1] UUID')
        record["player_pos_after_wait"] = cmd("data get entity Dev Pos")
        record["player_health"] = cmd("data get entity Dev Health")
        record["chunk"] = list(chunk_of(skeleton_pos))
        cx, cz = chunk_of(skeleton_pos)
        # Invoke the registered production skeleton actuator via its documented audit entry point.
        record["probes"] = []
        for index in range(4):
            reply = cmd(f"utdmarl probe {cx} {cz}")
            record["probes"].append({"index": index, "command": f"utdmarl probe {cx} {cz}",
                                     "reply": reply,
                                     "utc": datetime.now(timezone.utc).isoformat()})
            L.wait_ticks(rcon, 10)
        record["status_after_probes"] = cmd("utdmarl status")
        record["skeleton_pos_after"] = cmd(
            f'data get entity @e[type=minecraft:skeleton,tag={tag},limit=1] Pos')
        record["player_health_after"] = cmd("data get entity Dev Health")
        record["player_pos_after"] = cmd("data get entity Dev Pos")
        record["entities_check"] = cmd(
            f'execute if entity @e[type=minecraft:skeleton,tag={tag}]')
        record["screenshot_after"] = L.focus_window_and_screenshot(f"skel_{run_id}_after.png")
        record["compute_status"] = "complete"
    finally:
        if client_process is not None and client_process.poll() is None:
            L.close_client(client_process, client_log)
        if server_process is not None and rcon is not None:
            L.stop_live_server(server_process, rcon, server_log)
        record["finished_utc"] = datetime.now(timezone.utc).isoformat()
        L.write_json(f"phase7_live_skeleton_{run_id}.json", record)
    print(json.dumps({"record": str(L.LIVE / f"phase7_live_skeleton_{run_id}.json"),
                      "status_after": record.get("status_after_probes"),
                      "probes": [p["reply"] for p in record.get("probes", [])]},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

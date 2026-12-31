#!/usr/bin/env python3
"""Runtime 2x2 configuration-isolation matrix on the Phase 7 auxiliary disposable server."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aux_runtime_lib import (prepare, start_server, stop_server, wait_ticks,
                             save_json, telemetry_events, AUX)

CHUNKS = [(-16, 0), (0, 0), (16, 0), (160, 0), (176, 0), (192, 0)]


def load_geometry(rcon):
    # Load chunks -1..1 in both axes (needed by the skeleton probe observation box)
    # and the Task D candidate chunks 10, 11, 12 at z=0.
    rcon.cmd("forceload add -16 -16 16 16")
    rcon.cmd("forceload add 160 0 192 0")
    wait_ticks(rcon, 40)


def run_taskd_trial(rcon, trial_id, condition="B_SHARED", seed=4105):
    result = {"trial_id": trial_id, "condition": condition, "seed": seed, "commands": []}
    for cmd in [*[f"forceload add {x} 0 {x} 0" for x in (-16, 0, 16, 160, 176, 192)],
                "utdtaskd spawn"]:
        reply = rcon.cmd(cmd)
        result["commands"].append([cmd, reply])
    deadline = time.monotonic() + 180
    ready = ""
    while time.monotonic() < deadline:
        ready = rcon.cmd("utdtaskd ready")
        if "ready=true entities=3/3 uuid_lookup=true" in ready:
            break
        time.sleep(0.25)
    result["ready"] = ready
    if "ready=true" not in ready:
        raise RuntimeError(f"Task D entities never ready: {ready}")
    for cmd in [f"utdtaskd assign {trial_id} {condition} {seed}",
                f"utdtaskd start {trial_id}"]:
        reply = rcon.cmd(cmd)
        result["commands"].append([cmd, reply])
        if "refused" in reply.lower():
            raise RuntimeError(f"Task D command refused: {cmd}: {reply}")
    deadline = time.monotonic() + 120
    status = ""
    while time.monotonic() < deadline:
        status = rcon.cmd("utdtaskd status")
        if "episode=idle" in status:
            break
        time.sleep(0.5)
    result["final_status"] = status
    if "episode=idle" not in status:
        raise RuntimeError(f"Task D trial did not finish: {status}")
    events = telemetry_events()
    outcomes = [e for e in events if e.get("trial_id") == trial_id and e.get("event") == "outcome"]
    result["outcome_count"] = len(outcomes)
    if len(outcomes) != 1:
        raise RuntimeError(f"expected one outcome for {trial_id}, got {len(outcomes)}")
    result["outcome"] = outcomes[0]
    return result


def run_profile(combo, taskd, skeleton):
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    world = f"phase7_iso_{combo}_{run_id}"
    prepare(world, taskd, skeleton, "phase2")
    process, rcon = start_server(f"phase7_iso_{combo}_{run_id}")
    record = {"combination": combo, "world": world, "taskd_enabled": taskd,
              "skeleton_enabled": skeleton, "commands": []}
    try:
        load_geometry(rcon)
        record["utd_chunkinfo_before"] = rcon.cmd("utdserver chunkinfo 0 0")
        record["taskd_status_before"] = rcon.cmd("utdtaskd status")
        record["marl_status_before"] = rcon.cmd("utdmarl status")

        # Skeleton path check: summon one skeleton with bow and probe chunk (0,0).
        record["summon_skeleton"] = rcon.cmd(
            'execute positioned 8 100 8 run summon minecraft:skeleton ~ ~ ~ '
            '{Tags:["phase7_iso"],NoGravity:1b,PersistenceRequired:1b}')
        record["summon_golem"] = rcon.cmd(
            'execute positioned 12 100 8 run summon minecraft:iron_golem ~ ~ ~ '
            '{Tags:["phase7_iso_target"],NoGravity:1b,PersistenceRequired:1b}')
        wait_ticks(rcon, 5)
        record["marl_probe"] = rcon.cmd("utdmarl probe 0 0")
        record["marl_status_after_probe"] = rcon.cmd("utdmarl status")

        if taskd:
            record["taskd_trial"] = run_taskd_trial(
                rcon, f"phase7_iso_{combo}_{run_id}_trial", "B_SHARED", 4105)
        else:
            # Document the observed command-level behaviour: spawn/assign are not config-gated,
            # while coordinator start is gated by both enabled and task_activation_enabled.
            rec = {"commands": []}
            rec["commands"].append(["utdtaskd spawn", rcon.cmd("utdtaskd spawn")])
            deadline = time.monotonic() + 180
            ready = ""
            while time.monotonic() < deadline:
                ready = rcon.cmd("utdtaskd ready")
                if "ready=true entities=3/3 uuid_lookup=true" in ready:
                    break
                time.sleep(0.25)
            rec["ready"] = ready
            # assign only if entities are ready; assign itself is not config-gated.
            tid = f"phase7_iso_{combo}_{run_id}_disabled"
            if "ready=true" in ready:
                rec["assign"] = rcon.cmd(f"utdtaskd assign {tid} B_SHARED 4105")
                rec["start_attempt"] = rcon.cmd(f"utdtaskd start {tid}")
            record["taskd_disabled_attempt"] = rec

        record["marl_status_final"] = rcon.cmd("utdmarl status")
        record["taskd_status_final"] = rcon.cmd("utdtaskd status")
        record["utd_chunkinfo_after"] = rcon.cmd("utdserver chunkinfo 0 0")
        events = telemetry_events()
        record["taskd_ledger_event_count"] = len(events)
        record["taskd_ledger_event_types"] = sorted({str(e.get("event")) for e in events})
    finally:
        stop_server(process, rcon, f"phase7_iso_{combo}_{run_id}")
    return record


def main():
    out = {"run_utc": datetime.now(timezone.utc).isoformat(), "matrix": []}
    for combo, taskd, skeleton in [
        ("none", False, False),
        ("skeleton_only", False, True),
        ("taskd_only", True, False),
        ("both", True, True),
    ]:
        rec = run_profile(combo, taskd, skeleton)
        out["matrix"].append(rec)
        print(f"completed {combo}", flush=True)
    save_json("phase7_config_isolation_matrix.json", out)
    print("saved phase7_config_isolation_matrix.json")


if __name__ == "__main__":
    main()

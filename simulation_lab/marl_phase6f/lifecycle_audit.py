#!/usr/bin/env python3
"""Real disposable Fabric checks for Task D spawn, duplicate, reload, and lifecycle behavior."""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "analysis/AWE_LIVE_VALIDATION/runtime"))
sys.path.insert(0, str(REPO / "simulation_lab/marl_phase6e"))
from rcon import Rcon
from run_taskd_cohort import SERVER, RCON_PASSWORD, start_server

RESULTS = REPO / "simulation_lab/marl_phase6f/results"
CHUNKS = [(-16, 0), (0, 0), (16, 0), (160, 0), (176, 0), (192, 0)]


def wait_ticks(rcon, count):
    def query():
        tokens = rcon.cmd("time query gametime").strip().split()
        return int(tokens[-1])
    initial = query()
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if query() >= initial + count:
            return
        time.sleep(0.1)
    raise TimeoutError(f"server did not advance {count} ticks")


def load_geometry(rcon):
    for x, z in CHUNKS:
        reply = rcon.cmd(f"forceload add {x} {z} {x} {z}")
        if not any(token in reply.lower() for token in
                   ("marked chunk", "already", "no chunks were marked")):
            raise RuntimeError(f"forceload failed at {x},{z}: {reply}")
    wait_ticks(rcon, 40)


def expect_refused(rcon, command, marker):
    reply = rcon.cmd(command)
    if "refused" not in reply.lower() or marker.lower() not in reply.lower():
        raise RuntimeError(f"expected refusal containing {marker!r}: {command}: {reply}")
    return reply


def read_events():
    path = SERVER / "utd_logs/taskd/events.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def save_server_log(trial_id):
    source = SERVER / "logs" / f"{trial_id}.log"
    if source.exists():
        (RESULTS / "server_logs").mkdir(parents=True, exist_ok=True)
        (RESULTS / "server_logs" / source.name).write_bytes(source.read_bytes())


def stop_server(process, rcon, trial_id):
    try:
        rcon.cmd("stop")
    finally:
        try:
            process.wait(timeout=90)
        except Exception:
            process.terminate()
            process.wait(timeout=15)
        save_server_log(trial_id)


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    world = f"phase6f_lifecycle_{run_id}"
    trial = f"phase6f_lifecycle_trial_{run_id}"
    log_name = f"phase6f_lifecycle_{run_id}"
    props = SERVER / "server.properties"
    lines = props.read_text().splitlines()
    props.write_text("\n".join(("level-name=" + world) if line.startswith("level-name=") else line
                                for line in lines) + "\n")

    evidence = {"run_id": run_id, "world": world, "trial_id": trial, "checks": []}
    process, rcon = start_server(log_name)
    try:
        load_geometry(rcon)
        spawn = rcon.cmd("utdtaskd spawn")
        if "spawned A0, A1, and A2" not in spawn:
            raise RuntimeError(f"three-role spawn failed: {spawn}")
        evidence["checks"].append({"check": "three_role_spawn", "reply": spawn})
        duplicate_spawn = expect_refused(rcon, "utdtaskd spawn", "already pending")
        evidence["checks"].append({"check": "retry_does_not_duplicate", "reply": duplicate_spawn})

        summoned = rcon.cmd('summon utdmod:taskd_receiver 184 100 8 {Tags:["phase6f_duplicate"]}')
        if "summoned" not in summoned.lower():
            raise RuntimeError(f"duplicate receiver summon failed: {summoned}")
        wait_ticks(rcon, 40)
        duplicate_assignment = expect_refused(rcon,
            f"utdtaskd assign {trial} B_SHARED 4105", "found 2")
        evidence["checks"].append({"check": "duplicate_role_rejected", "reply": duplicate_assignment})
        rcon.cmd("kill @e[type=utdmod:taskd_receiver,tag=phase6f_duplicate]")
        wait_ticks(rcon, 40)

        assigned = rcon.cmd(f"utdtaskd assign {trial} B_SHARED 4105")
        if "assigned exactly one" not in assigned:
            raise RuntimeError(f"assignment after duplicate removal failed: {assigned}")
        evidence["checks"].append({"check": "assignment_after_duplicate_removal", "reply": assigned})
        inspected = rcon.cmd(f"utdtaskd inspect {trial}")
        if not all(role in inspected for role in ("PRODUCER", "RELAY", "DECIDER")):
            raise RuntimeError(f"inspect did not report all assigned roles: {inspected}")
        evidence["checks"].append({"check": "role_trial_condition_position_identity", "reply": inspected})

        started = rcon.cmd(f"utdtaskd start {trial}")
        if "started trial=" not in started:
            raise RuntimeError(f"trial start failed: {started}")
        deadline = time.monotonic() + 120
        status = ""
        while time.monotonic() < deadline:
            status = rcon.cmd("utdtaskd status")
            if "episode=idle" in status:
                break
            time.sleep(0.25)
        else:
            raise TimeoutError(f"trial did not complete: {status}")
        events = read_events()
        outcomes = [event for event in events if event.get("event") == "outcome"
                    and event.get("trial_id") == trial]
        if len(outcomes) != 1:
            raise RuntimeError(f"expected one durable outcome, got {len(outcomes)}")
        outcome = outcomes[0]
        evidence["checks"].append({"check": "production_episode_outcome", "outcome": outcome})
        (RESULTS / f"{trial}_telemetry.jsonl").write_text("".join(
            json.dumps(event, sort_keys=True) + "\n" for event in events
            if event.get("trial_id") == trial or event.get("entity_uuid") in
            {outcome.get("producer_uuid"), outcome.get("relay_uuid"), outcome.get("receiver_uuid")}))
    finally:
        stop_server(process, rcon, log_name)
        rcon.sock.close()

    process, rcon = start_server(log_name + "_restart")
    try:
        load_geometry(rcon)
        inspected = rcon.cmd(f"utdtaskd inspect {trial}")
        if not all(role in inspected for role in ("PRODUCER", "RELAY", "DECIDER")):
            raise RuntimeError(f"saved Task D entities/roles were not restored: {inspected}")
        evidence["checks"].append({"check": "nbt_save_reload_identity", "reply": inspected})
        events = read_events()
        if sum(event.get("event") == "outcome" and event.get("trial_id") == trial
               for event in events) != 1:
            raise RuntimeError("restart duplicated a completed outcome")
        evidence["checks"].append({"check": "no_duplicate_completed_outcome", "pass": True})
        rcon.cmd("kill @e[type=utdmod:taskd_receiver]")
        wait_ticks(rcon, 40)
        missing = expect_refused(rcon, f"utdtaskd inspect {trial}", "found 0")
        evidence["checks"].append({"check": "missing_receiver_rejected", "reply": missing})
    finally:
        stop_server(process, rcon, log_name + "_restart")
        rcon.sock.close()

    output = RESULTS / f"entity_lifecycle_audit_{run_id}.json"
    output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n")
    print(output)
    print(f"checks={len(evidence['checks'])} status=PASS")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"lifecycle audit failed: {type(error).__name__}: {error}", file=sys.stderr)
        raise

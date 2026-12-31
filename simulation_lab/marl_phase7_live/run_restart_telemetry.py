#!/usr/bin/env python3
"""Phase 7 restart / durable-telemetry / interrupted-episode runtime validation."""
import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aux_runtime_lib import (prepare, start_server, stop_server, wait_ticks,
                             save_json, telemetry_events, AUX, RESULTS)

CHUNKS = [(-16, 0), (0, 0), (16, 0), (160, 0), (176, 0), (192, 0)]


def load_geometry(rcon):
    for x, z in CHUNKS:
        rcon.cmd(f"forceload add {x} {z} {x} {z}")
    wait_ticks(rcon, 40)


def spawn_and_ready(rcon):
    spawn = rcon.cmd("utdtaskd spawn")
    if "spawned A0, A1, and A2" not in spawn:
        raise RuntimeError(f"Task D spawn failed: {spawn}")
    deadline = time.monotonic() + 180
    ready = ""
    while time.monotonic() < deadline:
        ready = rcon.cmd("utdtaskd ready")
        if "ready=true entities=3/3 uuid_lookup=true" in ready:
            return spawn, ready
        time.sleep(0.25)
    raise TimeoutError(f"Task D entities not ready: {ready}")


def start_and_wait(rcon, trial_id, condition="B_SHARED", seed=4105):
    assigned = rcon.cmd(f"utdtaskd assign {trial_id} {condition} {seed}")
    if "assigned exactly one" not in assigned:
        raise RuntimeError(f"assign failed: {assigned}")
    started = rcon.cmd(f"utdtaskd start {trial_id}")
    if "started trial=" not in started:
        raise RuntimeError(f"start failed: {started}")
    deadline = time.monotonic() + 120
    status = ""
    while time.monotonic() < deadline:
        status = rcon.cmd("utdtaskd status")
        if "episode=idle" in status:
            break
        time.sleep(0.25)
    if "episode=idle" not in status:
        raise TimeoutError(f"trial did not finish: {status}")
    events = telemetry_events()
    outcomes = [e for e in events if e.get("trial_id") == trial_id and e.get("event") == "outcome"]
    if len(outcomes) != 1:
        raise RuntimeError(f"expected one outcome for {trial_id}, got {len(outcomes)}")
    return {"assign": assigned, "start": started, "final_status": status,
            "outcome": outcomes[0]}


def kill_all_taskd_entities(rcon):
    replies = []
    for entity_type in ("producer", "relay", "receiver"):
        replies.append([entity_type, rcon.cmd(f"kill @e[type=utdmod:taskd_{entity_type}]")])
    wait_ticks(rcon, 40)
    return replies


def save_ledger_snapshot(name):
    ledger = AUX / "utd_logs/taskd/events.jsonl"
    dest = RESULTS / name
    if ledger.exists():
        shutil.copy2(ledger, dest)
    return [json.loads(line) for line in dest.read_text().splitlines() if line.strip()]


def main():
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    world = f"phase7_restart_{run_id}"
    trial_a = f"phase7_restart_a_{run_id}"
    trial_b = f"phase7_restart_b_{run_id}"
    trial_c = f"phase7_restart_c_{run_id}"
    trial_d = f"phase7_restart_d_{run_id}"
    ledger = AUX / "utd_logs/taskd/events.jsonl"
    if ledger.exists():
        ledger.unlink()
    prepare(world, True, False, "phase2")
    evidence = {"run_id": run_id, "world": world, "trials": {
        "completed_before_restart": trial_a,
        "completed_after_restart": trial_b,
        "killed_mid_episode": trial_c,
        "completed_after_recovery": trial_d}, "checks": []}

    # Boot 1: complete a trial, then graceful stop.
    process, rcon = start_server(f"phase7_restart_{run_id}_boot1")
    try:
        load_geometry(rcon)
        spawn, ready = spawn_and_ready(rcon)
        evidence["boot1_spawn"] = spawn
        evidence["boot1_ready"] = ready
        evidence["boot1_trial_a"] = start_and_wait(rcon, trial_a, "B_SHARED", 4105)
        evidence["checks"].append({"check": "completed_trial_written_before_restart",
                                   "pass": True})
    finally:
        stop_server(process, rcon, f"phase7_restart_{run_id}_boot1")
    evidence["ledger_after_boot1"] = len(telemetry_events())

    # Boot 2: verify persisted outcome/entities, run second trial, then SIGKILL mid-episode.
    process, rcon = start_server(f"phase7_restart_{run_id}_boot2")
    try:
        load_geometry(rcon)
        status = rcon.cmd("utdtaskd status")
        evidence["boot2_status"] = status
        events = telemetry_events()
        outcomes_a = [e for e in events if e.get("trial_id") == trial_a
                      and e.get("event") == "outcome"]
        evidence["boot2_outcome_a_count"] = len(outcomes_a)
        if len(outcomes_a) != 1:
            raise RuntimeError(f"restart duplicated or lost outcome A: {len(outcomes_a)}")
        inspect = rcon.cmd(f"utdtaskd inspect {trial_a}")
        evidence["boot2_inspect_a"] = inspect
        reuse_reply = rcon.cmd(f"utdtaskd start {trial_a}")
        evidence["boot2_reuse_start_a"] = reuse_reply
        if "refused" not in reuse_reply.lower():
            raise RuntimeError(f"completed trial id reuse was not refused: {reuse_reply}")
        evidence["checks"].append({"check": "restart_preserves_outcome_and_refuses_reuse",
                                   "pass": True})
        retire_reply = rcon.cmd(f"utdtaskd retire {trial_a}")
        evidence["boot2_retire_a"] = retire_reply
        if "retired completed trial" not in retire_reply:
            raise RuntimeError(f"retire after restart failed: {retire_reply}")
        spawn_b, ready_b = spawn_and_ready(rcon)
        evidence["boot2_spawn_b"] = spawn_b
        evidence["boot2_ready_b"] = ready_b
        evidence["boot2_trial_b"] = start_and_wait(rcon, trial_b, "B_SHARED", 4106)
        evidence["checks"].append({"check": "new_trial_completes_after_restart", "pass": True})
        retire_b = rcon.cmd(f"utdtaskd retire {trial_b}")
        evidence["boot2_retire_b"] = retire_b
        if "retired completed trial" not in retire_b:
            raise RuntimeError(f"retire B failed: {retire_b}")

        # Start trial C and hard-kill the JVM as soon as trial_initialized is durable.
        spawn_c, ready_c = spawn_and_ready(rcon)
        evidence["boot2_spawn_c"] = spawn_c
        evidence["boot2_ready_c"] = ready_c
        assign_c = rcon.cmd(f"utdtaskd assign {trial_c} B_SHARED 4108")
        if "assigned exactly one" not in assign_c:
            raise RuntimeError(f"assign C failed: {assign_c}")
        start_c = rcon.cmd(f"utdtaskd start {trial_c}")
        evidence["boot2_start_c"] = start_c
        if "started trial=" not in start_c:
            raise RuntimeError(f"start C failed: {start_c}")
        deadline = time.monotonic() + 10
        initialized = False
        while time.monotonic() < deadline:
            events = telemetry_events()
            if any(e.get("trial_id") == trial_c and e.get("event") == "trial_initialized"
                   for e in events):
                initialized = True
                break
            time.sleep(0.05)
        if not initialized:
            raise RuntimeError("trial_initialized for killed trial was not durable")
        pre_kill_outcomes = [e for e in telemetry_events()
                             if e.get("trial_id") == trial_c and e.get("event") == "outcome"]
        evidence["boot2_pre_kill_c_outcomes"] = len(pre_kill_outcomes)
        process.kill()
        process.wait(timeout=15)
        try:
            rcon.sock.close()
        except Exception:
            pass
        shutil.copy2(AUX / "logs" / f"phase7_restart_{run_id}_boot2.log",
                     RESULTS / "aux_server_logs" / f"phase7_restart_{run_id}_boot2.log")
        evidence["checks"].append({"check": "jvm_hard_killed_mid_episode",
                                   "pre_kill_outcome_count": len(pre_kill_outcomes),
                                   "pass": len(pre_kill_outcomes) == 0})
    finally:
        pass

    # Boot 3: startup recovery must write abort_not_resume interruption; no false outcome.
    process, rcon = start_server(f"phase7_restart_{run_id}_boot3")
    try:
        load_geometry(rcon)
        # Startup scan runs on SERVER_STARTED; wait briefly if not yet present.
        deadline = time.monotonic() + 10
        events = telemetry_events()
        c_events = [e for e in events if e.get("trial_id") == trial_c]
        interruptions = [e for e in c_events if e.get("event") == "trial_interrupted"]
        c_outcomes = [e for e in c_events if e.get("event") == "outcome"]
        while not interruptions and time.monotonic() < deadline:
            time.sleep(0.25)
            events = telemetry_events()
            c_events = [e for e in events if e.get("trial_id") == trial_c]
            interruptions = [e for e in c_events if e.get("event") == "trial_interrupted"]
            c_outcomes = [e for e in c_events if e.get("event") == "outcome"]
        evidence["boot3_status"] = rcon.cmd("utdtaskd status")
        evidence["boot3_c_interruptions"] = interruptions
        evidence["boot3_c_outcome_count"] = len(c_outcomes)
        if len(interruptions) != 1 or interruptions[0].get("recovery_policy") != "abort_not_resume":
            raise RuntimeError(f"startup interrupt record incorrect: {interruptions}")
        if c_outcomes:
            raise RuntimeError("killed trial incorrectly recorded an outcome")
        evidence["checks"].append({"check": "startup_marks_interrupted_abort_not_resume",
                                   "interruption": interruptions[0], "pass": True})

        # Clear orphan entities from the killed episode so a fresh spawn can proceed.
        evidence["boot3_orphan_cleanup"] = kill_all_taskd_entities(rcon)
        spawn_c2, ready_c2 = spawn_and_ready(rcon)
        evidence["boot3_spawn_for_c_reuse"] = spawn_c2
        evidence["boot3_ready_for_c_reuse"] = ready_c2
        assign_c2 = rcon.cmd(f"utdtaskd assign {trial_c} B_SHARED 4108")
        evidence["boot3_assign_c_reuse"] = assign_c2
        if "assigned exactly one" not in assign_c2:
            raise RuntimeError(f"assign for reuse test failed: {assign_c2}")
        start_c2 = rcon.cmd(f"utdtaskd start {trial_c}")
        evidence["boot3_reuse_start_c"] = start_c2
        if "refused" not in start_c2.lower() or "reused" not in start_c2.lower() \
                and "already appears" not in start_c2.lower():
            raise RuntimeError(f"interrupted trial id reuse was not refused: {start_c2}")
        evidence["checks"].append({"check": "interrupted_trial_id_reuse_refused",
                                   "reply": start_c2, "pass": True})

        # Kill those trial-C entities, then run a new trial ID after recovery.
        evidence["boot3_kill_c_entities"] = kill_all_taskd_entities(rcon)
        spawn_d, ready_d = spawn_and_ready(rcon)
        evidence["boot3_spawn_d"] = spawn_d
        evidence["boot3_ready_d"] = ready_d
        evidence["boot3_trial_d"] = start_and_wait(rcon, trial_d, "B_SHARED", 4109)
        evidence["checks"].append({"check": "new_trial_executes_after_interrupted_restart",
                                   "pass": True})

        final_events = save_ledger_snapshot("phase7_restart_telemetry.jsonl")
        seqs = [int(e.get("event_sequence", -1)) for e in final_events]
        evidence["final_ledger_event_count"] = len(final_events)
        evidence["final_ledger_sequence_unique"] = len(seqs) == len(set(seqs))
        evidence["final_ledger_sequence_max"] = max(seqs)
        if not evidence["final_ledger_sequence_unique"]:
            raise RuntimeError("duplicate telemetry event sequence across restart")
        for tid, expected in ((trial_a, 1), (trial_b, 1), (trial_c, 0), (trial_d, 1)):
            count = sum(e.get("trial_id") == tid and e.get("event") == "outcome"
                        for e in final_events)
            evidence[f"final_outcome_count_{tid}"] = count
            if count != expected:
                raise RuntimeError(f"unexpected final outcome count for {tid}: {count}")
    finally:
        stop_server(process, rcon, f"phase7_restart_{run_id}_boot3")
    save_json("phase7_restart_telemetry.json", evidence)
    # Save final ledger again after graceful stop in case shutdown appended anything.
    shutil.copy2(AUX / "utd_logs/taskd/events.jsonl",
                 RESULTS / "phase7_restart_telemetry.jsonl")
    print("restart validation PASS; saved phase7_restart_telemetry.json")


if __name__ == "__main__":
    main()

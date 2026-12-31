#!/usr/bin/env python3
"""Verify actual Task D interruption when Fabric unloads a trial entity."""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "analysis/AWE_LIVE_VALIDATION/runtime"))
sys.path.insert(0, str(REPO / "simulation_lab/marl_phase6e"))
from rcon import Rcon
from run_taskd_cohort import SERVER, start_server

PASSWORD = "phase6e-disposable-2026"
RESULTS = REPO / "simulation_lab/marl_phase6f/results"
CHUNKS = [(-16, 0), (0, 0), (16, 0), (160, 0), (176, 0), (192, 0)]


def wait_ticks(rcon, count):
    def now(): return int(rcon.cmd("time query gametime").split()[-1])
    initial, deadline = now(), time.monotonic() + 45
    while time.monotonic() < deadline:
        if now() >= initial + count: return
        time.sleep(0.1)
    raise TimeoutError(f"server did not tick {count} times")


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    trial = f"phase6f_unload_{run_id}"
    world = f"phase6f_unload_world_{run_id}"
    props = SERVER / "server.properties"
    props.write_text("\n".join(("level-name=" + world) if x.startswith("level-name=") else x
                                for x in props.read_text().splitlines()) + "\n")
    log_name = f"phase6f_unload_{run_id}"
    process, rcon = start_server(log_name)
    evidence = {"trial_id": trial, "world": world, "checks": []}
    try:
        for x, z in CHUNKS:
            rcon.cmd(f"forceload add {x} {z} {x} {z}")
        wait_ticks(rcon, 40)
        if "spawned A0, A1, and A2" not in rcon.cmd("utdtaskd spawn"):
            raise RuntimeError("spawn did not create all roles")
        wait_ticks(rcon, 40)
        assigned = rcon.cmd(f"utdtaskd assign {trial} B_SHARED 4105")
        if "assigned exactly one" not in assigned:
            raise RuntimeError(f"assign failed: {assigned}")
        if "started trial=" not in rcon.cmd(f"utdtaskd start {trial}"):
            raise RuntimeError("start failed")
        time.sleep(0.5)
        # The fresh server keeps a chunk resident for its unload grace period, which is
        # longer than this 65-tick experiment. Exercise Fabric's real ENTITY_UNLOAD
        # callback by removing the receiver through the server command dispatcher.
        removed = rcon.cmd("kill @e[type=utdmod:taskd_receiver]")
        evidence["checks"].append({"check": "receiver_removed_from_server_entity_manager", "reply": removed})

        ledger = SERVER / "utd_logs/taskd/events.jsonl"
        deadline = time.monotonic() + 45
        interrupted = None
        while time.monotonic() < deadline:
            records = [json.loads(line) for line in ledger.read_text().splitlines() if line.strip()]
            interrupted = next((event for event in records
                                if event.get("event") == "trial_interrupted"
                                and event.get("trial_id") == trial), None)
            if interrupted:
                break
            time.sleep(0.25)
        if not interrupted:
            raise RuntimeError("Fabric ENTITY_UNLOAD did not durably interrupt active episode within 45 seconds")
        evidence["checks"].append({"check": "entity_unload_interrupt", "event": interrupted})
        outcomes = [event for event in records if event.get("event") == "outcome"
                    and event.get("trial_id") == trial]
        if outcomes:
            raise RuntimeError("interrupted episode incorrectly recorded a completed outcome")
        evidence["checks"].append({"check": "no_outcome_after_interruption", "pass": True})
    finally:
        try:
            rcon.cmd("stop")
        finally:
            try: process.wait(timeout=90)
            except Exception:
                process.terminate(); process.wait(timeout=15)
            rcon.sock.close()
            source = SERVER / "logs" / f"{log_name}.log"
            if source.exists():
                (RESULTS / "server_logs").mkdir(exist_ok=True)
                (RESULTS / "server_logs" / source.name).write_bytes(source.read_bytes())
    out = RESULTS / f"entity_unload_interruption_{run_id}.json"
    out.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n")
    print(out)
    print("checks=3 status=PASS")


if __name__ == "__main__":
    main()

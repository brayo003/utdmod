#!/usr/bin/env python3
"""Prepared 80-trial disposable Fabric cohort runner; requires explicit --execute."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "analysis/AWE_LIVE_VALIDATION/runtime"))
from rcon import Rcon

SERVER = Path("/tmp/utd-marl-phase6e-server")
RESULTS = REPO / "simulation_lab/marl_phase6e/results"
SEEDS = list(range(4101, 4111))
CONDITIONS = ["B_SHARED", "D_SOURCE_WRONG", "D_RELAY_WRONG", "D_BOTH_WRONG",
              "C_ABLATION", "C_RELAY_CLEARED", "C_RELAY_DELAYED", "C_RELAY_IRRELEVANT"]
RCON_PASSWORD = "phase6e-disposable-2026"
SITE_0, SITE_1 = [-1, 0], [1, 0]
RELAY_0, RELAY_1 = [10, 0], [12, 0]


def set_world_name(name):
    path = SERVER / "server.properties"
    lines = path.read_text().splitlines()
    changed = False
    for i, line in enumerate(lines):
        if line.startswith("level-name="):
            lines[i] = "level-name=" + name
            changed = True
    if not changed:
        lines.append("level-name=" + name)
    path.write_text("\n".join(lines) + "\n")


def start_server(trial_id):
    log = SERVER / "logs" / f"{trial_id}.log"
    process = subprocess.Popen([str(SERVER / "start_server.sh"), str(log)],
                               cwd=SERVER, stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               start_new_session=True)
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"server exited {process.returncode}; inspect {log}")
        if log.exists() and "Done (" in log.read_text(errors="replace"):
            try:
                return process, Rcon("127.0.0.1", 25595, RCON_PASSWORD, timeout=30)
            except Exception:
                pass
        time.sleep(1)
    process.terminate()
    try:
        process.wait(timeout=15)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=15)
    raise TimeoutError(f"server startup timed out; inspect {log}")


def validate_trial(events, condition, seed):
    def kind(name):
        return [event for event in events if event.get("event") == name]

    initialized = kind("trial_initialized")
    outcomes = kind("outcome")
    observations = kind("observation")
    decisions = kind("decision")
    if len(initialized) != 1 or len(outcomes) != 1:
        raise RuntimeError(f"initialization/outcome count is {len(initialized)}/{len(outcomes)}")
    init, outcome = initialized[0], outcomes[0]
    if init.get("condition") != condition or int(init.get("seed", -1)) != seed:
        raise RuntimeError("trial identity condition or seed differs from the schedule")
    if len(observations) != 2 or len(decisions) != 2:
        raise RuntimeError(f"expected two production observations and decisions; got {len(observations)}/{len(decisions)}")
    by_obs = {event.get("role"): event for event in observations}
    by_decision = {event.get("receiver_role"): event for event in decisions}
    if set(by_obs) != {"A1", "A2"} or set(by_decision) != {"RELAY", "DECIDER"}:
        raise RuntimeError("A1/A2 observation or RELAY/DECIDER decision roles are incomplete")
    if int(init.get("published_epoch_id", -1)) != 0:
        raise RuntimeError("fresh-world substrate did not begin at publication epoch zero")

    for role, decision_role in (("A1", "RELAY"), ("A2", "DECIDER")):
        obs = by_obs[role]
        decision = by_decision[decision_role]
        payload = obs.get("observation", {})
        if len(payload.get("features", [])) != 10 or len(decision.get("observation", {}).get("features", [])) != 10:
            raise RuntimeError(f"{role} did not infer from its logged 10-D observation")
        if decision.get("observation") != payload:
            raise RuntimeError(f"{role} inference input differs from independently logged observation")
        if "hidden_bit" in payload:
            raise RuntimeError(f"hidden answer leaked into {role} observation")
        logits, probabilities = decision.get("logits", []), decision.get("probabilities", [])
        if len(logits) != 3 or len(probabilities) != 3 or abs(sum(probabilities) - 1.0) > 1e-8:
            raise RuntimeError(f"{role} lacks valid 3-action frozen-model logits/probabilities")
        if int(decision.get("effective_action", -1)) != int(outcome.get("a1_action" if role == "A1" else "a2_action", -2)):
            raise RuntimeError(f"{role} effective policy action differs from outcome")

    publications = kind("substrate_published")
    a0_publications = [event for event in publications if event.get("producer_id") == "A0"]
    a1_obs = by_obs["A1"]
    a2_obs = by_obs["A2"]
    if len(a0_publications) != 5 or int(a1_obs.get("published_epoch_id", 0)) < max(
            int(event.get("published_epoch_id", 0)) for event in a0_publications):
        raise RuntimeError("A1 did not sample after all five A0 contribution publications")
    relay_action = int(outcome.get("a1_action", -1))
    relay_contributions = [event for event in kind("contribution") if event.get("role") == "RELAY"]
    delayed_publications = [event for event in publications if event.get("producer_id") == "A1_DELAYED_AFTER_A2"]
    if condition == "C_RELAY_DELAYED":
        if relay_contributions and min(event["event_sequence"] for event in relay_contributions) <= a2_obs["event_sequence"]:
            raise RuntimeError("delayed relay contribution preceded the A2 observation")
        if delayed_publications and min(event["event_sequence"] for event in delayed_publications) <= a2_obs["event_sequence"]:
            raise RuntimeError("delayed relay publication preceded the A2 observation")
    elif relay_action > 0:
        a1_publications = [event for event in publications
                           if event.get("producer_id") in ("A1", "A1_NOOP_ADVANCE", "A1_to_A2")]
        if not a1_publications or int(a2_obs.get("published_epoch_id", 0)) < max(
                int(event.get("published_epoch_id", 0)) for event in a1_publications):
            raise RuntimeError("A2 did not sample after A1 relay contribution publication")

    hidden = int(init["hidden_bit"])
    expected_source = SITE_0 if hidden == 0 else SITE_1
    if condition in ("D_SOURCE_WRONG", "D_BOTH_WRONG"):
        expected_source = SITE_1 if hidden == 0 else SITE_0
    producer_contributions = [event for event in kind("contribution") if event.get("role") == "PRODUCER"]
    if len(producer_contributions) != 5 or any(event.get("target_chunk") != expected_source
            or int(event.get("requested_count", -1)) != 4 for event in producer_contributions):
        raise RuntimeError("A0 source/count differs from the corrected condition contract")
    should_apply = condition != "C_ABLATION"
    if any(bool(event.get("applied")) != should_apply for event in producer_contributions):
        raise RuntimeError("A0 substrate application does not match the condition")

    if relay_action > 0:
        intended = RELAY_0 if relay_action == 1 else RELAY_1
        expected_relay = (RELAY_1 if relay_action == 1 else RELAY_0) if condition in (
            "D_RELAY_WRONG", "D_BOTH_WRONG") else intended
        if condition == "C_RELAY_IRRELEVANT":
            if len(relay_contributions) != 8 or any(int(event.get("requested_count", -1)) != 2
                    or event.get("target_chunk") not in (RELAY_0, RELAY_1) for event in relay_contributions):
                raise RuntimeError("irrelevant relay condition is not symmetric 2+2 across both relay sites")
            if sum(event.get("target_chunk") == RELAY_0 for event in relay_contributions) != 4 \
                    or sum(event.get("target_chunk") == RELAY_1 for event in relay_contributions) != 4:
                raise RuntimeError("irrelevant relay counts are not balanced")
        elif len(relay_contributions) != 4 or any(event.get("target_chunk") != expected_relay
                or int(event.get("requested_count", -1)) != 4 for event in relay_contributions):
            raise RuntimeError("A1 relay site/count differs from the corrected condition contract")
        if any(bool(event.get("applied")) != should_apply for event in relay_contributions):
            raise RuntimeError("A1 substrate application does not match the condition")
    elif relay_contributions:
        raise RuntimeError("A1 NOOP unexpectedly emitted relay contributions")

    a2_payload = a2_obs.get("observation", {})
    if condition == "C_RELAY_CLEARED":
        if a2_payload.get("control_id") != "C_RELAY_CLEARED" or not a2_payload.get("controlled_override"):
            raise RuntimeError("C_RELAY_CLEARED did not use its explicitly labelled observation control")
    elif a2_payload.get("controlled_override"):
        raise RuntimeError("controlled observation override leaked into a non-cleared condition")

    executed = kind("action_executed")
    if len(executed) != 1:
        raise RuntimeError(f"expected exactly one actual Minecraft objective dispatch, got {len(executed)}")
    objective = executed[0]
    if bool(outcome.get("actual_objective_completed")) != bool(objective.get("objective_completed")) \
            or bool(outcome.get("actual_world_changed")) != bool(objective.get("world_changed")):
        raise RuntimeError("outcome does not match actual objective/world-state telemetry")
    seqs = [int(event["event_sequence"]) for event in events]
    if len(seqs) != len(set(seqs)):
        raise RuntimeError("trial has duplicate telemetry sequence numbers")
    return init, outcome, observations


def one_trial(trial_id, condition, seed):
    set_world_name(trial_id)
    process, rcon = start_server(trial_id)
    log = SERVER / "logs" / f"{trial_id}.log"
    try:
        commands_before_assignment = [
            # forceload syntax is x z [x z]; these coordinates pin the six z=0 contract chunks.
            "forceload add -16 0 -16 0", "forceload add 0 0 0 0", "forceload add 16 0 16 0",
            "forceload add 160 0 160 0", "forceload add 176 0 176 0", "forceload add 192 0 192 0",
            "utdtaskd spawn",
        ]
        for command in commands_before_assignment:
            reply = rcon.cmd(command)
            if "refused" in reply.lower():
                raise RuntimeError(f"{command}: {reply}")

        # Chunk-loaded and fixed tick-delay checks are insufficient: the server entity
        # manager can finish indexing a forced remote entity later. Poll the production
        # UUID + typed-lookup readiness gate; never assign by elapsed time alone.
        deadline = time.monotonic() + 180
        ready_reply = ""
        while time.monotonic() < deadline:
            ready_reply = rcon.cmd("utdtaskd ready")
            if "ready=true entities=3/3 uuid_lookup=true" in ready_reply:
                break
            time.sleep(0.25)
        else:
            raise TimeoutError(f"Task D entities never became production-discoverable: {ready_reply}")

        for command in [
            f"utdtaskd assign {trial_id} {condition} {seed}",
            f"utdtaskd start {trial_id}",
        ]:
            reply = rcon.cmd(command)
            if "refused" in reply.lower():
                raise RuntimeError(f"{command}: {reply}")
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            status = rcon.cmd("utdtaskd status")
            if "episode=idle" in status:
                break
            time.sleep(1)
        else:
            rcon.cmd("utdtaskd stop")
            raise TimeoutError(f"Task D episode timed out: {status}")
        all_events = [json.loads(line) for line in
                      (SERVER / "utd_logs/taskd/events.jsonl").read_text().splitlines() if line.strip()]
        events = [event for event in all_events if event.get("trial_id") == trial_id]
        identities = next((event for event in events if event.get("event") == "trial_initialized"), {})
        agent_ids = {identities.get(key) for key in ("producer_uuid", "relay_uuid", "receiver_uuid")}
        agent_ids.discard(None)
        events.extend(event for event in all_events
                      if event.get("event") in ("entity_spawned", "entity_lifecycle_diagnostic")
                      and event.get("entity_uuid") in agent_ids
                      and event not in events)
        events.sort(key=lambda event: int(event.get("event_sequence", 0)))
        validate_trial(events, condition, seed)
        raw_dir = RESULTS / "raw_trials"
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / f"{trial_id}.jsonl").write_text("".join(json.dumps(e, sort_keys=True) + "\n" for e in events))
        return events
    finally:
        try:
            rcon.cmd("stop")
        except Exception:
            pass
        try:
            process.wait(timeout=90)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=15)
        if log.exists():
            log_dir = RESULTS / "server_logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            (log_dir / log.name).write_bytes(log.read_bytes())


def frozen_model_hashes():
    paths = sorted((REPO / "src/main/resources/com/utdmod/marl/taskd/models").glob("*.json"))
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def read_baseline_hashes():
    baseline = RESULTS / "frozen_model_hashes_before.txt"
    return {Path(line.split(maxsplit=1)[1]).name: line.split(maxsplit=1)[0]
            for line in baseline.read_text().splitlines() if line.strip()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="actually launch 80 fresh-world trials")
    parser.add_argument("--limit", type=int, help="run only the first N scheduled trials as a disposable preflight")
    args = parser.parse_args()
    if SERVER.resolve() != Path("/tmp/utd-marl-phase6e-server"):
        raise SystemExit("refusing non-disposable server path")
    schedule = []
    for seed_index, seed in enumerate(SEEDS):
        ordered = CONDITIONS[seed_index % len(CONDITIONS):] + CONDITIONS[:seed_index % len(CONDITIONS)]
        for condition in ordered:
            trial_id = f"phase6e_cohort_{seed}_{condition.lower()}"
            schedule.append((trial_id, condition, seed))
    print(f"prepared {len(schedule)} fresh-world trials; seeds={SEEDS}; conditions={CONDITIONS}")
    print("Each trial starts a separate level-name at the fixed disposable level seed 6819006.")
    print("This avoids carrying authoritative ChunkTensionData from one episode into the next.")
    if not args.execute:
        print("Plan only. Pass --execute to launch disposable servers and run the cohort.")
        return
    if args.limit is not None:
        if args.limit < 1 or args.limit > len(schedule):
            raise SystemExit("--limit must be in 1..80")
        schedule = schedule[:args.limit]
    if not (SERVER / "mods/utdmod-1.4.0-road-ecology.jar").is_file():
        raise SystemExit("run prepare_disposable_server.sh and build first")
    properties = dict(line.split("=", 1) for line in (SERVER / "server.properties").read_text().splitlines()
                      if "=" in line)
    if properties.get("level-seed") != "6819006":
        raise SystemExit("disposable server level-seed must remain 6819006")
    with ZipFile(SERVER / "mods/utdmod-1.4.0-road-ecology.jar") as jar:
        config = jar.read("utd-mod-config.properties").decode()
    required = {
        "marl_taskd_enabled=true", "marl_taskd_task_activation_enabled=true",
        "marl_taskd_telemetry_enabled=true", "marl_skeleton_controller_enabled=false",
    }
    if not required.issubset(set(config.splitlines())):
        raise SystemExit("disposable artifact config must enable Task D/telemetry and disable skeleton")
    try:
        active = Rcon("127.0.0.1", 25595, RCON_PASSWORD, timeout=1)
        active.sock.close()
        raise SystemExit("stop the already running disposable server and prepare its intended config profile first")
    except (OSError, ConnectionError):
        pass
    expected_hashes = read_baseline_hashes()
    starting_hashes = frozen_model_hashes()
    if len(starting_hashes) != 20 or starting_hashes != expected_hashes:
        raise SystemExit("frozen model hashes do not match the Phase 6E baseline manifest")
    results = []
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for index, (trial_id, condition, seed) in enumerate(schedule, 1):
        trial_id = f"phase6e_{run_id}_{seed}_{condition.lower()}"
        print(f"[{index}/{len(schedule)}] {trial_id}", flush=True)
        try:
            events = one_trial(trial_id, condition, seed)
            outcome = next(event for event in reversed(events) if event.get("event") == "outcome")
            observations = [event for event in events if event.get("event") == "observation"]
            initialized = next(event for event in events if event.get("event") == "trial_initialized")
            results.append({
                "trial_id": trial_id, "condition": condition, "seed": seed,
                "status": "complete", "error": "",
                "a1_action": outcome.get("a1_action"), "a2_action": outcome.get("a2_action"),
                "a1_reward": outcome.get("a1_reward"), "a2_reward": outcome.get("a2_reward"),
                "a1_success": outcome.get("a1_success"), "a2_success": outcome.get("a2_success"),
                "joint_success": outcome.get("joint_success"),
                "collective_reward": outcome.get("collective_reward"),
                "actual_objective_completed": outcome.get("actual_objective_completed"),
                "actual_world_changed": outcome.get("actual_world_changed"),
                "a1_epoch": next((e.get("published_epoch_id") for e in observations if e.get("role") == "A1"), None),
                "a2_epoch": next((e.get("published_epoch_id") for e in observations if e.get("role") == "A2"), None),
                "episode_ticks": int(outcome.get("server_tick", 0)) - int(initialized.get("server_tick", 0)),
                "telemetry_records": len(events),
            })
        except Exception as error:
            print(f"trial failure: {type(error).__name__}: {error}", file=sys.stderr, flush=True)
            results.append({"trial_id": trial_id, "condition": condition, "seed": seed,
                            "status": "failed", "error": f"{type(error).__name__}: {error}"})
            ledger = SERVER / "utd_logs/taskd/events.jsonl"
            if ledger.exists():
                try:
                    raw = [json.loads(line) for line in ledger.read_text().splitlines() if line.strip()]
                    events = [event for event in raw if event.get("trial_id") == trial_id]
                    if events:
                        raw_dir = RESULTS / "raw_trials"
                        raw_dir.mkdir(parents=True, exist_ok=True)
                        (raw_dir / f"{trial_id}_failed.jsonl").write_text(
                            "".join(json.dumps(e, sort_keys=True) + "\n" for e in events))
                except (OSError, json.JSONDecodeError):
                    pass
            failed_log = SERVER / "logs" / f"{trial_id}.log"
            if failed_log.exists():
                log_dir = RESULTS / "server_logs"
                log_dir.mkdir(parents=True, exist_ok=True)
                (log_dir / failed_log.name).write_bytes(failed_log.read_bytes())
    if frozen_model_hashes() != starting_hashes:
        raise SystemExit("frozen model files changed during the cohort")
    output = RESULTS / f"phase6e_fabric_cohort_seed_level_{run_id}.csv"
    with output.open("w", newline="") as stream:
        fields = ["trial_id", "condition", "seed", "status", "error", "a1_action", "a2_action",
                  "a1_reward", "a2_reward",
                  "a1_success", "a2_success", "joint_success", "collective_reward",
                  "actual_objective_completed", "actual_world_changed", "a1_epoch", "a2_epoch",
                  "episode_ticks", "telemetry_records"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)
    complete = sum(row["status"] == "complete" for row in results)
    failed = len(results) - complete
    summary = RESULTS / f"phase6e_fabric_cohort_run_{run_id}.txt"
    summary.write_text(f"run_id={run_id}\nplanned={len(schedule)}\ncomplete={complete}\n"
                       f"failed={failed}\nfailure_rate={failed / len(schedule):.6f}\nresults={output}\n")
    print(f"complete={complete} failed={failed} failure_rate={failed / len(schedule):.6f}")
    print(f"seed-level results: {output}")
    print(f"execution summary: {summary}")


if __name__ == "__main__":
    main()

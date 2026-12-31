#!/usr/bin/env python3
"""Run and validate one Task D trial on the Phase 6E disposable Fabric server."""
import argparse
import json
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "analysis/AWE_LIVE_VALIDATION/runtime"))
from rcon import Rcon

SERVER = Path("/tmp/utd-marl-phase6e-server")
SEEDS = range(4101, 4111)
CONDITIONS = ["B_SHARED", "D_SOURCE_WRONG", "D_RELAY_WRONG", "D_BOTH_WRONG",
              "C_ABLATION", "C_RELAY_CLEARED", "C_RELAY_DELAYED", "C_RELAY_IRRELEVANT"]


def events_for(path, trial_id):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()
            if line.strip() and json.loads(line).get("trial_id") == trial_id]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--condition", choices=CONDITIONS, default="B_SHARED")
    parser.add_argument("--seed", type=int, choices=SEEDS, default=4105)
    parser.add_argument("--trial-id", required=True)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", args.trial_id):
        raise SystemExit("trial id must be a 1–64 character Minecraft command word")
    if not SERVER.is_dir() or SERVER.resolve() != Path("/tmp/utd-marl-phase6e-server"):
        raise SystemExit("refusing: this helper is restricted to /tmp/utd-marl-phase6e-server")

    rcon = Rcon("127.0.0.1", 25595, "phase6e-disposable-2026", timeout=30)
    for command in [
        "forceload add -16 0 -16 0", "forceload add 0 0 0 0", "forceload add 16 0 16 0",
        "forceload add 160 0 160 0", "forceload add 176 0 176 0", "forceload add 192 0 192 0",
    ]:
        rcon.cmd(command)
    for command in ["utdtaskd spawn", f"utdtaskd assign {args.trial_id} {args.condition} {args.seed}",
                    f"utdtaskd start {args.trial_id}"]:
        response = rcon.cmd(command)
        print(f"{command} => {response}")
        if "refused" in response.lower():
            raise SystemExit(f"server rejected {command}")

    deadline = time.monotonic() + args.timeout
    while time.monotonic() < deadline:
        status = rcon.cmd("utdtaskd status")
        if "episode=idle" in status:
            break
        time.sleep(1)
    else:
        rcon.cmd("utdtaskd stop")
        raise SystemExit(f"trial timed out: {status}")

    telemetry = SERVER / "utd_logs/taskd/events.jsonl"
    ledger = [json.loads(line) for line in telemetry.read_text().splitlines() if line.strip()]
    sequence_ids = [event.get("event_sequence") for event in ledger]
    if len(sequence_ids) != len(set(sequence_ids)):
        raise SystemExit("telemetry contains duplicate event sequence values")
    rows = events_for(telemetry, args.trial_id)
    outcomes = [row for row in rows if row.get("event") == "outcome"]
    observations = [row for row in rows if row.get("event") == "observation"]
    if len(outcomes) != 1 or len(observations) != 2:
        raise SystemExit(f"incomplete telemetry: outcomes={len(outcomes)} observations={len(observations)}")
    by_role = {row.get("role"): row for row in observations}
    if set(by_role) != {"A1", "A2"}:
        raise SystemExit("expected exactly A1 and A2 observations")
    if len(by_role["A1"].get("observation", {}).get("features", [])) != 10 \
            or len(by_role["A2"].get("observation", {}).get("features", [])) != 10:
        raise SystemExit("production observation width is not 10")
    if by_role["A1"].get("published_epoch_id", 0) <= 0:
        raise SystemExit("A1 did not observe a published substrate epoch")
    publications = [row for row in rows if row.get("event") == "substrate_published"]
    last_a0 = max(row["published_epoch_id"] for row in publications
                  if row.get("producer_id") == "A0")
    if by_role["A1"]["published_epoch_id"] < last_a0:
        raise SystemExit("A1 observation precedes A0 publication")
    if args.condition != "C_RELAY_DELAYED":
        last_a1 = max((row["published_epoch_id"] for row in publications
                       if row.get("producer_id") in ("A1", "A1_NOOP_ADVANCE", "A1_to_A2")), default=0)
        if by_role["A2"]["published_epoch_id"] < last_a1:
            raise SystemExit("A2 observation precedes A1 publication")
    else:
        delayed_epochs = [row["published_epoch_id"] for row in publications
                          if row.get("producer_id") == "A1_DELAYED_AFTER_A2"]
        if delayed_epochs and by_role["A2"]["published_epoch_id"] >= min(delayed_epochs):
            raise SystemExit("C_RELAY_DELAYED did not hold A1 publication until after A2")
    if "hidden_bit" in by_role["A1"].get("observation", {}) \
            or "hidden_bit" in by_role["A2"].get("observation", {}):
        raise SystemExit("hidden answer appeared in policy observation")
    executions = [row for row in rows if row.get("event") == "action_executed"]
    if not executions:
        raise SystemExit("no production Minecraft objective action was executed")

    outcome = outcomes[0]
    objective_record = executions[-1]
    if objective_record.get("world_changed") and not objective_record.get("resulting_block"):
        raise SystemExit("objective reports a world change without a resulting block identity")
    retire_reply = rcon.cmd(f"utdtaskd retire {args.trial_id}")
    if "refused" in retire_reply.lower():
        raise SystemExit(f"completed trial entity retirement refused: {retire_reply}")
    result = {
        "trial_id": args.trial_id, "condition": args.condition, "seed": args.seed,
        "a1_epoch": by_role["A1"]["published_epoch_id"],
        "a2_epoch": by_role["A2"]["published_epoch_id"],
        "a1_action": outcome.get("a1_action"), "a2_action": outcome.get("a2_action"),
        "objective_completed": outcome.get("actual_objective_completed"),
        "actual_world_changed": outcome.get("actual_world_changed"),
        "joint_success": outcome.get("joint_success"),
        "collective_reward": outcome.get("collective_reward"),
        "entities_retired": "retired completed trial" in retire_reply,
        "evidence_level": "single disposable Fabric runtime trial; not causal cohort evidence",
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    print(f"telemetry={telemetry}")


if __name__ == "__main__":
    main()

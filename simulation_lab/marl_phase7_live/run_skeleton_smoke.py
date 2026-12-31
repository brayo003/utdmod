#!/usr/bin/env python3
"""Bounded real-Fabric skeleton controller smoke tests: phase2, recovered, disabled."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aux_runtime_lib import (prepare, start_server, stop_server, wait_ticks,
                             save_json, RESULTS)

SCRIPT = "phase7_skeleton_smoke.json"


def probe_chunk(rcon, tag):
    skeleton_cmd = (
        "execute positioned 8 100 8 run summon minecraft:skeleton ~ ~ ~ "
        f'{{Tags:["{tag}"],NoGravity:1b,PersistenceRequired:1b}}'
    )
    golem_cmd = (
        "execute positioned 12 100 8 run summon minecraft:iron_golem ~ ~ ~ "
        f'{{Tags:["{tag}_target"],NoGravity:1b,PersistenceRequired:1b}}'
    )
    return {
        "summon_skeleton": rcon.cmd(skeleton_cmd),
        "summon_iron_golem_target": rcon.cmd(golem_cmd),
    }


def run_profile(name, skeleton_enabled, policy, run_id):
    world = f"phase7_skel_{name}_{run_id}"
    prepare(world, False, skeleton_enabled, policy)
    process, rcon = start_server(f"phase7_skel_{name}_{run_id}")
    tag = f"phase7_{name}_{run_id}"
    record = {"profile": name, "world": world, "skeleton_enabled": skeleton_enabled,
              "policy_mode": policy, "commands": []}
    try:
        record["commands"].append(["forceload", rcon.cmd("forceload add -16 -16 16 16")])
        wait_ticks(rcon, 40)
        record["taskd_status_before"] = rcon.cmd("utdtaskd status")
        record["marl_status_before"] = rcon.cmd("utdmarl status")
        record["utdserver_chunkinfo_before"] = rcon.cmd("utdserver chunkinfo 0 0")
        record["summons"] = probe_chunk(rcon, tag)
        wait_ticks(rcon, 25)
        record["summons_after_wait"] = rcon.cmd(
            "execute if entity @e[type=minecraft:skeleton,tag=" + tag + "]")
        record["skeleton_target_check"] = rcon.cmd(
            "execute as @e[type=minecraft:skeleton,tag=" + tag + "] run "
            "data get entity @s HandItems[0].id")
        record["probe_1"] = rcon.cmd("utdmarl probe 0 0")
        wait_ticks(rcon, 8)
        record["probe_2_after_cooldown"] = rcon.cmd("utdmarl probe 0 0")
        record["marl_status_after"] = rcon.cmd("utdmarl status")
        record["taskd_status_after"] = rcon.cmd("utdtaskd status")
        record["utdserver_chunkinfo_after"] = rcon.cmd("utdserver chunkinfo 0 0")
        # Record server-side entity state for reproducibility.
        record["skeleton_entities"] = rcon.cmd(
            "execute if entity @e[type=minecraft:skeleton,tag=" + tag + "]")
        record["golem_entities"] = rcon.cmd(
            "execute if entity @e[type=minecraft:iron_golem,tag=" + tag + "_target]")
    finally:
        stop_server(process, rcon, f"phase7_skel_{name}_{run_id}")
    return record


def main():
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = {"run_id": run_id, "checks": []}
    out["checks"].append(run_profile("phase2", True, "phase2", run_id))
    out["checks"].append(run_profile("recovered", True, "recovered", run_id))
    out["checks"].append(run_profile("disabled", False, "phase2", run_id))
    save_json(SCRIPT, out)
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

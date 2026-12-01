#!/usr/bin/env python3
"""Capture the live succession stage of the per-chunk local ecological units.

The region-level `succession=stage=` line is driven by the *per-region-step increment* of the
six history counters. A single player mining at the calibrated weights (mining 0.02 energy per
block, recovery 0.175 progress per idle step) moves that regional index far too slowly to leave
HEALTHY, so an end-of-run region snapshot always reads HEALTHY even after heavy disturbance.

The entities that actually degrade and drive the visible treatments are the per-chunk local
units (`LocalEcologyState`). They accumulate disturbance at block-break time and are persisted
in `world/data/utd_region_state.dat`. This probe takes genuine gameplay disturbance (real
Baritone block breaking in survival) and, every few seconds, flushes the save and reads the
persisted local units, so the succession stage can be observed *while* the disturbance is
happening rather than only in an end-of-run summary.

  probe_local_stage.py --label E1c --seconds 90

Writes logs/<label>_local_stage.json. Never teleports the player above ground level.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import nbtread
import stage
from control import Ctl, EVIDENCE

PLAYER = "brayo003"
STATE = "/tmp/opencode/utd_closure/server/world/data/utd_region_state.dat"


def read_units(retries=5):
    last = None
    for _ in range(retries):
        try:
            return nbtread.local_units(nbtread.load(STATE))
        except Exception as exc:  # transient read while the server rewrites the file
            last = exc
            time.sleep(1.0)
    raise RuntimeError("could not read local units: %s" % last)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="E1c")
    ap.add_argument("--seconds", type=int, default=90)
    ap.add_argument("--x", type=int, default=196)
    ap.add_argument("--z", type=int, default=180)
    ap.add_argument("--baritone", default="mine oak_log")
    ap.add_argument("--every", type=float, default=6.0)
    args = ap.parse_args()

    c = Ctl()
    ledger = []

    def save():
        path = os.path.join(EVIDENCE, "logs", args.label + "_local_stage.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(ledger, f, indent=1)
        return path

    # Stage at the true ground surface. Survival (not spectator) is required: a spectator falls
    # through terrain, so a ground-level teleport would immediately drop into a cave and fail the
    # liveness/position check. Resistance and instant health cover the short move itself.
    c.cmd("gamemode survival %s" % PLAYER)
    c.cmd("effect give %s minecraft:resistance 900 4 true" % PLAYER)
    c.cmd("effect give %s minecraft:instant_health 1 10 true" % PLAYER)
    try:
        pos = stage.safe_tp(c, args.x, args.z)
        ledger.append({"event": "staged", "pos": pos})
    except RuntimeError as exc:
        ledger.append({"event": "stage_failed", "error": str(exc)})
        save()
        raise
    c.cmd("effect give %s minecraft:resistance 900 4 true" % PLAYER)
    c.cmd("effect give %s minecraft:instant_health 1 10 true" % PLAYER)
    for item in ("minecraft:diamond_axe", "minecraft:diamond_pickaxe"):
        c.cmd("give %s %s" % (PLAYER, item))
    time.sleep(1.0)

    c.cmd("save-all flush", timeout=90)
    time.sleep(1.5)
    baseline = read_units()
    ledger.append({"event": "before", "ecology": c.cmd("utdserver ecology"),
                   "pos": c.pos(), "units": baseline})
    print("before units", [(u["x"], u["z"], u["stage"], u["degrade"]) for u in baseline])

    err = None
    try:
        c.baritone(args.baritone, settle=0.6, timeout=8.0)
    except RuntimeError as exc:
        err = str(exc)[:200]
        ledger.append({"event": "baritone_error", "error": err})
        print("baritone error", err)

    t0 = time.time()
    samples = []
    shot_taken = False
    while time.time() - t0 < args.seconds:
        time.sleep(args.every)
        c.cmd("save-all flush", timeout=90)
        time.sleep(1.2)
        units = read_units()
        sample = {"t": round(time.time() - t0, 1), "pos": c.pos(),
                  "region": c.cmd("utdserver ecology"), "units": units}
        samples.append(sample)
        touched = [(u["x"], u["z"], u["stage"], round(u["degrade"] or 0, 3), u["type"])
                   for u in units if (u["degrade"] or 0) > 0]
        print("t=%.0f %s" % (sample["t"], touched))
        if touched and not shot_taken:
            # First moment any local unit is off HEALTHY: keep a visual record of the site.
            try:
                sample["shot"] = c.shot(args.label + "_stage_" + str(int(sample["t"])))
                shot_taken = True
            except Exception as exc:  # screenshots are supporting evidence, not required
                sample["shot_error"] = str(exc)[:120]

    try:
        c.baritone("stop", settle=0.3)
    except RuntimeError:
        pass
    time.sleep(2.0)
    c.cmd("save-all flush", timeout=90)
    time.sleep(1.2)
    after = read_units()
    ledger.append({"event": "samples", "samples": samples})
    ledger.append({"event": "after", "ecology": c.cmd("utdserver ecology"),
                   "pos": c.pos(), "units": after,
                   "regioninfo": c.cmd("utdserver regioninfo")})
    print("after units", [(u["x"], u["z"], u["stage"], u["degrade"]) for u in after])

    path = save()
    print("wrote", path)
    c.cmd("gamemode spectator %s" % PLAYER)
    c.close()


if __name__ == "__main__":
    main()

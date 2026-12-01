#!/usr/bin/env python3
"""Ecology activation experiment (D1): genuine forestry + mining at the forest site.

The player character performs real block breaking through Baritone, so the production
Fabric event chain (PlayerBlockBreakEvents -> substrate -> region -> ecology) is exercised.

Telemetry is read-only. World change is measured from the saved Anvil world, not from
mod counters.

  run_ecology.py --label E1 --duration 240
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import measure
from control import Ctl, EVIDENCE

WORLD = "/tmp/opencode/utd_closure/server/world"
BOX = (168, 152, 216, 200)          # x0 z0 x1 z1 (forest site plus margin)
CHUNKS = [(11, 10), (11, 11), (12, 10), (12, 11)]
PLAYER = "brayo003"


def snapshot(c, label, ledger, shot=None):
    c.cmd("save-all flush")
    time.sleep(2.0)
    out = os.path.join(EVIDENCE, "20_ECOLOGY", label + "_world.json")
    snap = measure.snapshot(WORLD, *BOX, 40, 140, 10)
    with open(out, "w") as f:
        json.dump(snap, f)
    entry = {
        "label": label,
        "wall": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "world_snapshot": out,
        "columns": len(snap["columns"]),
        "ecology": c.cmd("utdserver ecology"),
        "regions": c.cmd("utdserver regions"),
        "regioninfo": c.cmd("utdserver regioninfo"),
        "chunkinfo": {("%d,%d" % (cx, cz)): c.cmd("utdserver chunkinfo %d %d" % (cx, cz))
                      for cx, cz in CHUNKS},
        "perf": c.cmd("utdserver perf"),
    }
    if shot:
        entry["shot"] = c.shot(shot)
    ledger.append(entry)
    return entry


def counters(entry):
    """Parse the runtime counters from the [UTD-ECOLOGY] line."""
    line = entry.get("ecology", "")
    out = {}
    for part in line.split():
        if "=" in part:
            k, v = part.split("=", 1)
            try:
                out[k] = int(v)
            except ValueError:
                out[k] = v
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="E1")
    ap.add_argument("--duration", type=int, default=240, help="max mining seconds")
    ap.add_argument("--tree-seconds", type=int, default=100)
    ap.add_argument("--settle", type=int, default=120, help="post-stop observation seconds")
    args = ap.parse_args()

    c = Ctl()
    ledger = []
    path = os.path.join(EVIDENCE, "logs", args.label + "_ledger.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def save():
        with open(path, "w") as f:
            json.dump(ledger, f, indent=1)

    # Stage the player: real survival character, protected only against fall damage.
    c.cmd("gamemode survival %s" % PLAYER)
    c.cmd("effect give %s minecraft:resistance 600 4 true" % PLAYER)
    for item in ("minecraft:diamond_axe", "minecraft:diamond_pickaxe",
                 "minecraft:golden_apple 16"):
        c.cmd("give %s %s" % (PLAYER, item))
    c.cmd("tp %s 192.5 90 176.5" % PLAYER)
    time.sleep(4)

    base = snapshot(c, args.label + "_baseline", ledger, shot=args.label + "_baseline")
    base_counts = counters(base)
    ledger.append({"event": "baseline_counters", **base_counts})
    print("baseline", json.dumps(base_counts))

    def region_count():
        out = c.cmd("utdserver regions")
        return int(out.split("total=")[1].split()[0]) if "total=" in out else -1

    def active():
        e = {"ecology": c.cmd("utdserver ecology")}
        k = counters(e)
        return (k.get("regions_processed", 0), k.get("regional_succession_updates", 0),
                k.get("local_succession_updates", 0), k.get("blocks_applied", 0),
                region_count(), e["ecology"])

    # Phase 1: genuine forestry (tree felling), concentrated in the forest.
    t0 = time.time()
    phase = "forestry"
    try:
        c.baritone("mine oak_log", settle=0.5, timeout=8.0)
    except RuntimeError as e:
        ledger.append({"event": "baritone_error", "phase": phase, "error": str(e)[:200]})
        phase = "none"
    poll = []
    while time.time() - t0 < args.tree_seconds and phase == "forestry":
        time.sleep(10)
        rp, rsu, lsu, ba, rc, line = active()
        poll.append({"t": round(time.time() - t0, 1), "phase": phase, "regions": rc,
                     "regions_processed": rp, "regional": rsu, "local": lsu,
                     "blocks": ba})
        print("poll", poll[-1])
        if rc > 0:
            break
    save()

    # Phase 2: concentrated mining if forestry alone did not form a region.
    if region_count() <= 0:
        phase = "mining"
        t1 = time.time()
        try:
            c.baritone("mine stone", settle=0.5, timeout=8.0)
        except RuntimeError as e:
            ledger.append({"event": "baritone_error", "phase": phase, "error": str(e)[:200]})
        while time.time() - t1 < args.duration:
            time.sleep(10)
            rp, rsu, lsu, ba, rc, line = active()
            poll.append({"t": round(time.time() - t1, 1), "phase": phase, "regions": rc,
                         "regions_processed": rp, "regional": rsu, "local": lsu,
                         "blocks": ba})
            print("poll", poll[-1])
            if rc > 0 and ba > 0:
                break
        try:
            c.baritone("stop", settle=0.4)
        except RuntimeError:
            pass
    ledger.append({"event": "disturbance_done", "phase": phase})

    # Phase 3: observation window — the ecology tick needs no further player input.
    t2 = time.time()
    while time.time() - t2 < args.settle:
        time.sleep(15)
        rp, rsu, lsu, ba, rc, line = active()
        poll.append({"t": round(time.time() - t2, 1), "phase": "settle", "regions": rc,
                     "regions_processed": rp, "regional": rsu, "local": lsu, "blocks": ba})
        print("poll", poll[-1])
        if ba > 0 and len(poll) >= 4 and rsu >= 2:
            # enough succession steps observed; one more sample for stability
            break
    ledger.append({"event": "polls", "samples": poll})

    final = snapshot(c, args.label + "_final", ledger, shot=args.label + "_final")
    ledger.append({"event": "done", "final_counters": counters(final),
                   "final_regions": final["regions"]})
    save()
    print("final", final["regions"][:120])
    print("ecology", final["ecology"][:300])

    # Move the player away and out of the way for the next experiment.
    c.cmd("tp %s 143.5 90 199.5" % PLAYER)
    c.cmd("gamemode spectator %s" % PLAYER)
    c.close()


if __name__ == "__main__":
    main()

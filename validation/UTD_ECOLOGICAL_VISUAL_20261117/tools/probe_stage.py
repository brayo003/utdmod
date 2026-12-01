#!/usr/bin/env python3
"""Record the live succession stage while a real disturbance is happening.

E1's end-of-run snapshot showed the recovered state (stage=HEALTHY, zero increment),
which cannot evidence "stage != HEALTHY" at disturbance time. This probe samples the
full `/utdserver ecology` region line every few seconds *during* genuine mining and
records each stage transition with its degradation/vegetation values.

  probe_stage.py --label E1b --seconds 90

Writes logs/<label>_stage_probe.json.
"""
import argparse, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import stage
from control import Ctl, EVIDENCE

PLAYER = "brayo003"
REGION_RE = re.compile(
    r"identity=(\d+).*?state=(\w+).*?chunks=(\d+).*?maturity=([\d.]+).*?age=(\d+).*?"
    r"succession=stage=(\w+) degradation=([\d.]+) ground=([\d.]+) vegetation=([\d.]+).*?"
    r"history=trees=(\d+) mined=(\d+) fire=(\d+) built=(\d+) killed=(\d+) crops=(\d+).*?"
    r"lastDisturbance=(\S+) dominant=(\S+) breakdown=(\S+)")


def parse(text):
    out = []
    for m in REGION_RE.finditer(text):
        out.append({
            "identity": int(m.group(1)), "state": m.group(2), "chunks": int(m.group(3)),
            "maturity": float(m.group(4)), "age": int(m.group(5)),
            "stage": m.group(6), "degradation": float(m.group(7)),
            "ground": float(m.group(8)), "vegetation": float(m.group(9)),
            "trees": int(m.group(10)), "mined": int(m.group(11)), "fire": int(m.group(12)),
            "built": int(m.group(13)), "killed": int(m.group(14)), "crops": int(m.group(15)),
            "lastDisturbance": m.group(16), "dominant": m.group(17),
            "breakdown": m.group(18),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="E1b")
    ap.add_argument("--seconds", type=int, default=90)
    ap.add_argument("--x", type=int, default=192)
    ap.add_argument("--z", type=int, default=176)
    args = ap.parse_args()

    c = Ctl()
    drift = []
    c.cmd("gamemode survival %s" % PLAYER)
    c.cmd("effect give %s minecraft:resistance 600 4 true" % PLAYER)
    for item in ("minecraft:diamond_pickaxe", "minecraft:torch 64"):
        c.cmd("give %s %s" % (PLAYER, item))
    try:
        pos = stage.ensure_at(c, args.x, args.z)
        drift.append({"event": "staged", "pos": pos})
    except RuntimeError as e:
        drift.append({"event": "stage_failed", "error": str(e)})
        with open(os.path.join(EVIDENCE, "logs", args.label + "_stage_probe.json"), "w") as f:
            json.dump(drift, f, indent=1)
        raise

    baseline = c.cmd("utdserver ecology")
    drift.append({"event": "before", "regions": parse(baseline)})

    try:
        c.baritone("mine stone", settle=0.5, timeout=8.0)
    except RuntimeError as e:
        drift.append({"event": "baritone_error", "error": str(e)[:200]})

    t0 = time.time()
    samples = []
    while time.time() - t0 < args.seconds:
        time.sleep(5)
        text = c.cmd("utdserver ecology")
        samples.append({"t": round(time.time() - t0, 1), "regions": parse(text)})
        if samples and samples[-1]["regions"]:
            r = samples[-1]["regions"][0]
            print("t=%.0f stage=%s deg=%.4f state=%s mined=%d" % (
                samples[-1]["t"], r["stage"], r["degradation"], r["state"], r["mined"]))
    try:
        c.baritone("stop", settle=0.3)
    except RuntimeError:
        pass
    after = c.cmd("utdserver ecology")
    drift.append({"event": "after", "regions": parse(after)})
    drift.append({"event": "samples", "samples": samples})

    path = os.path.join(EVIDENCE, "logs", args.label + "_stage_probe.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(drift, f, indent=1)
    print("wrote", path)
    # Never teleport the player to a high Y: the character stays at the ground position it
    # already occupies and is only switched to spectator, which cannot take fall damage.
    c.cmd("gamemode spectator %s" % PLAYER)
    c.close()


if __name__ == "__main__":
    main()

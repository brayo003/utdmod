#!/usr/bin/env python3
"""Ecology live runs: pristine baseline, region bootstrap, real felling, recovery window.

Every action is real Baritone gameplay (mining stone, felling spruce logs); checkpoints are
read-only captures of the saved world plus an independent block census.
"""
import argparse, json, os, sys, time
sys.path.insert(0, "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/tools")
import anvil
import checkpoint
from mcctl import Ctl

E = "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION"
OUT = os.path.join(E, "30_ECOLOGY_FORESTRY")
WD = "/tmp/opencode/utd140pc/server/world"
BOX = (32, 0, 80, 48)
NAMES = {"minecraft:spruce_log", "minecraft:oak_log", "minecraft:birch_log",
         "minecraft:spruce_leaves", "minecraft:oak_leaves", "minecraft:birch_leaves",
         "minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt",
         "minecraft:dirt_path", "minecraft:stone", "minecraft:farmland",
         "minecraft:short_grass", "minecraft:fern", "minecraft:sweet_berry_bush"}


def census():
    c = anvil.box_census(WD, *BOX, 40, 160, NAMES)
    return {k: int(v) for k, v in c.items()}


def snap(c, label, extra=None, box=BOX):
    rec, path = checkpoint.capture(c.r, c, label, OUT,
                                   [("forest", *box)], extra=extra, shot=True)
    rec["census"] = census()
    with open(path, "w") as f:
        json.dump(rec, f, indent=1)
    print("checkpoint", path, "regions", len(rec["regions"]),
          "logs", rec["census"].get("minecraft:spruce_log", 0), flush=True)
    return rec, path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["baseline", "mine", "fell", "recovery"], required=True)
    ap.add_argument("--tag", default="E1")
    ap.add_argument("--mine-pos", default="55.5 67 12.5")
    ap.add_argument("--fell-pos", default="46.5 76 20.5")
    ap.add_argument("--mine-seconds", type=int, default=90)
    ap.add_argument("--fell-seconds", type=int, default=150)
    ap.add_argument("--recovery-seconds", type=int, default=180)
    args = ap.parse_args()
    c = Ctl()
    try:
        if args.phase == "baseline":
            c.cmd("gamemode survival brayo003")
            c.cmd("tp brayo003 " + args.fell_pos)
            time.sleep(5)
            snap(c, args.tag + "_baseline", dict(event="pristine_baseline", pos=c.pos()))
        elif args.phase == "mine":
            c.cmd("gamemode survival brayo003")
            c.cmd("tp brayo003 " + args.mine_pos)
            time.sleep(5)
            snap(c, args.tag + "_mine00", dict(event="before_mining", pos=c.pos()))
            c.baritone("mine stone", settle=1.0)
            t0 = time.time()
            while time.time() - t0 < args.mine_seconds:
                time.sleep(10)
                print("  mining", int(time.time() - t0), "s", c.pos(), flush=True)
            c.baritone("stop", settle=1.0)
            time.sleep(2)
            snap(c, args.tag + "_mine01", dict(event="after_mining",
                                               elapsed=round(time.time() - t0, 1), pos=c.pos()))
        elif args.phase == "fell":
            c.cmd("gamemode survival brayo003")
            c.cmd("tp brayo003 " + args.fell_pos)
            time.sleep(5)
            snap(c, args.tag + "_fell00", dict(event="before_felling", pos=c.pos()))
            c.baritone("mine spruce_log", settle=1.0)
            t0 = time.time()
            n = 0
            while time.time() - t0 < args.fell_seconds:
                time.sleep(10)
                print("  felling", int(time.time() - t0), "s", c.pos(), flush=True)
                if int(time.time() - t0) >= 60 * (n + 1) and n < 3:
                    n += 1
                    snap(c, "%s_fell%03d" % (args.tag, n * 60),
                         dict(event="felling", t=int(time.time() - t0), pos=c.pos()))
            c.baritone("stop", settle=1.0)
            time.sleep(2)
            snap(c, args.tag + "_fell_end", dict(event="after_felling",
                                                 elapsed=round(time.time() - t0, 1), pos=c.pos()))
        elif args.phase == "recovery":
            c.baritone("stop", settle=0.5)
            t0 = time.time()
            while time.time() - t0 < args.recovery_seconds:
                time.sleep(60)
                snap(c, "%s_recovery_%03d" % (args.tag, int(time.time() - t0)),
                     dict(event="recovery", t=int(time.time() - t0)))
    finally:
        c.close()


if __name__ == "__main__":
    main()

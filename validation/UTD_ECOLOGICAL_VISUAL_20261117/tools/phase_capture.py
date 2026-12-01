#!/usr/bin/env python3
"""Capture one campaign phase: telemetry, screenshots, world snapshot, analysis.

  phase_capture.py <label> [--shots]

All outputs are new files under the campaign measurements/ and screenshots/ trees;
nothing in the running world is modified except the camera teleport used for a
screenshot (ground height re-read from the saved world after save-all flush).
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import measure  # noqa: E402
import stage  # noqa: E402

EVIDENCE = os.path.dirname(HERE)
WORLD = "/tmp/opencode/utd_visual/server/world_fixed"
BOX = (-544, -528, -465, -449)
VIEWS = {
    "south_rim_north": (-504, -474, 180, 20),
    "west_rim_east": (-521, -488, -90, 18),
    "centre_north": (-504, -488, 180, 12),
}


def rcon(*args):
    out = subprocess.run([sys.executable, os.path.join(HERE, "rcon.py"), *args],
                         capture_output=True, text=True, timeout=90)
    return out.stdout.strip()


def g(x, z):
    return stage.ground_y(x, z)


def main():
    label = sys.argv[1]
    shots = "--shots" in sys.argv
    rcon("save-all flush")
    time.sleep(3)

    telemetry = {
        "label": label,
        "wall": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "ecology": rcon("utdserver ecology"),
        "regions": rcon("utdserver regions"),
        "perf": rcon("utdserver perf"),
        "player": rcon("data get entity brayo003 Pos"),
        "health": rcon("data get entity brayo003 Health"),
    }
    path = os.path.join(EVIDENCE, "measurements", label + "_telemetry.json")
    with open(path, "w") as f:
        json.dump(telemetry, f, indent=1)
    print("telemetry:", telemetry["ecology"][:260])

    snap = measure.snapshot(WORLD, *BOX, 40, 140, 10)
    snap_path = os.path.join(EVIDENCE, "measurements", label + ".json")
    with open(snap_path, "w") as f:
        json.dump(snap, f)
    print("snapshot columns:", len(snap["columns"]))

    if shots:
        from control import Ctl
        c = Ctl()
        for name, (x, z, yaw, pitch) in VIEWS.items():
            gy = g(x, z)
            if gy is None:
                print("skip", name, "no ground")
                continue
            c.cmd("tp brayo003 %s %s %s %s %s" % (x + 0.5, gy + 1, z + 0.5, yaw, pitch))
            time.sleep(1.5)
            pos = c.pos()
            print("shot", name, "at", pos)
            p = c.shot(label + "_" + name)
            print("  ->", p)
        c.close()

    subprocess.run([sys.executable, os.path.join(HERE, "plot_analysis.py"),
                    snap_path, os.path.join(EVIDENCE, "measurements", label)],
                   check=True, timeout=300)
    print("done", label)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Whole-run observational capture for the UTD live campaign.

Periodically snapshots server-authoritative state over RCON into a single
append-only file so a later occurrence census can reconstruct the whole run
without trusting any curated subset. Read-only: issues only query commands.

Usage:
  python3 whole_run_capture.py <outfile> [interval_seconds] [player]
Stop by creating a file named <outfile>.stop or killing the process.
"""
import os
import sys
import time
import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "runtime"))
from rcon import Rcon  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "RAW/live_snapshots.txt"
INTERVAL = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
PLAYER = sys.argv[3] if len(sys.argv) > 3 else "AWEAgent"

QUERIES = [
    ("regions", "utdserver regions"),
    ("ecology", "utdserver ecology"),
    ("perf", "utdserver perf"),
    ("list", "list"),
    ("pos", "data get entity %s Pos" % PLAYER),
    ("dim", "data get entity %s Dimension" % PLAYER),
    ("health", "data get entity %s Health" % PLAYER),
    ("tick", "time query gametime"),
    ("daytime", "time query daytime"),
    ("weather_clear", "execute if predicate minecraft:clear_weather run data get entity %s Pos" % PLAYER),
]


def main():
    r = Rcon()
    stop = OUT + ".stop"
    if os.path.exists(stop):
        os.remove(stop)
    with open(OUT, "a") as f:
        f.write("\n===== CAPTURE START %s pid=%d interval=%.1fs =====\n"
                % (datetime.datetime.now().isoformat(timespec="seconds"), os.getpid(), INTERVAL))
        f.flush()
        while not os.path.exists(stop):
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            f.write("\n--- snapshot %s ---\n" % ts)
            for name, cmd in QUERIES:
                try:
                    resp = r.cmd(cmd)
                except Exception as e:  # keep looping even if one query fails
                    resp = "ERR %s: %s" % (type(e).__name__, e)
                f.write(">>> [%s] %s\n%s\n" % (name, cmd, (resp or "").strip()))
            f.flush()
            time.sleep(INTERVAL)
        f.write("\n===== CAPTURE STOP %s =====\n"
                % datetime.datetime.now().isoformat(timespec="seconds"))


if __name__ == "__main__":
    main()

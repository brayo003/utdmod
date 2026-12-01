#!/usr/bin/env python3
"""Run a real Baritone forestry/mining batch and record telemetry."""
import argparse, json, os, re, sys, time
sys.path.insert(0, "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/tools")
from mcctl import Ctl

E = "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION"
SERVER_LOG = "/tmp/opencode/utd140pc/server_console.log"


def grep_tail(pattern, n=200000):
    try:
        with open(SERVER_LOG, "rb") as f:
            data = f.read()[-n:]
    except FileNotFoundError:
        return []
    return [l for l in data.decode("utf-8", "replace").splitlines() if pattern in l]


def regions(c):
    return c.cmd("utdserver regions")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--block", default="oak_log")
    ap.add_argument("--seconds", type=int, default=300)
    ap.add_argument("--outdir", default="20_ECOLOGY")
    ap.add_argument("--tp", default="")
    args = ap.parse_args()

    c = Ctl()
    if args.tp:
        c.cmd("tp brayo003 " + args.tp)
        time.sleep(4)
    os.makedirs(os.path.join(E, args.outdir), exist_ok=True)
    logpath = os.path.join(E, "logs", args.label + "_ledger.json")
    ledger = {"label": args.label, "block": args.block,
              "start_wall": time.strftime("%Y-%m-%dT%H:%M:%S")}
    ledger["start_pos"] = c.pos()
    ledger["logs_held_before"] = c.cmd("clear brayo003 minecraft:%s 0" % args.block)
    ledger["regions_before"] = regions(c)
    ledger["anchor_before"] = c.cmd("utdexp anchor")
    ledger["forestry_lines_before"] = len(grep_tail("FORESTRY"))
    ledger["field_before"] = (grep_tail("[FIELD]", 60000) or [""])[-1]
    print("start", ledger["start_pos"], ledger["regions_before"])

    c.baritone("mine " + args.block, settle=1.0)
    t0 = time.time()
    samples = []
    last_regions = ""
    while time.time() - t0 < args.seconds:
        time.sleep(5)
        p = c.pos()
        samples.append([round(time.time() - t0, 1)] + [round(v, 2) for v in p] if p else [])
        r = None
        if int(time.time() - t0) % 20 < 5:
            r = regions(c)
            if r != last_regions:
                last_regions = r
                print("regions@%ds: %s" % (int(time.time() - t0), r[:300]))
        # stop early when the process reports idle (explicit probe, not stale log text)
        if int(time.time() - t0) % 20 < 5:
            c.baritone("proc", settle=0.5)
            tail = c.log_tail(8)
            if "] No process in control" in tail:
                print("baritone finished early at", int(time.time() - t0))
                break
    c.baritone("stop", settle=0.8)
    time.sleep(1)
    ledger["elapsed_s"] = round(time.time() - t0, 1)
    ledger["samples"] = samples
    ledger["end_pos"] = c.pos()
    ledger["logs_held_after"] = c.cmd("clear brayo003 minecraft:%s 0" % args.block)
    ledger["regions_after"] = regions(c)
    ledger["anchor_after"] = c.cmd("utdexp anchor")
    ledger["forestry_lines_after"] = len(grep_tail("FORESTRY"))
    ledger["field_after"] = (grep_tail("[FIELD]", 60000) or [""])[-1]
    ledger["chunkinfo"] = {}
    p = ledger["end_pos"]
    if p:
        cx, cz = int(p[0]) >> 4, int(p[2]) >> 4
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                key = "%d,%d" % (cx + dx, cz + dz)
                ledger["chunkinfo"][key] = c.cmd("utdserver chunkinfo %d %d" % (cx + dx, cz + dz))
    with open(logpath, "w") as f:
        json.dump(ledger, f, indent=1)
    print("done", ledger["elapsed_s"], "s ->", logpath)
    print("regions_after:", ledger["regions_after"][:500])
    c.close()


if __name__ == "__main__":
    main()

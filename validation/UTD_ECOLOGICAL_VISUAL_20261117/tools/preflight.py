#!/usr/bin/env python3
"""Capture campaign preflight evidence (read-only)."""
import hashlib, json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import rcon
from control import Ctl, EVIDENCE

OUT = os.path.join(EVIDENCE, "00_PREFLIGHT")
ROAD_CHUNKS = [(cx, cz) for cx in range(54, 58) for cz in range(-18, -16)]
ECO_CHUNKS = [(cx, cz) for cx in range(11, 14) for cz in range(9, 12)]
ECO_BOX = (176, 160, 207, 191)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write(name, text):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w") as f:
        f.write(text)
    print("wrote", name, len(text), "bytes")


def run(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT,
                                       text=True, timeout=60)
    except Exception as e:
        return "ERROR: %r\n" % e


def main():
    c = Ctl()
    lines = []
    lines.append("date_utc: " + time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    lines.append("date_local: " + time.strftime("%Y-%m-%dT%H:%M:%S"))
    lines.append("host: " + run("uname -a").strip())
    lines.append("cpu_count: " + run("nproc").strip())
    lines.append("memory:\n" + run("free -m"))
    lines.append("java_server: " + run("java -version 2>&1 | head -1").strip())
    lines.append("display: :1")
    lines.append("server_dir: /tmp/opencode/utd_visual/server")
    lines.append("client_dir: /home/lenovo/.minecraft/instances/utd")
    write("environment.txt", "\n".join(lines) + "\n")

    jars = []
    for p in ("/home/lenovo/Git/new_world/build/libs/utdmod-1.4.0-road-ecology.jar",
              "/tmp/opencode/utd_visual/server/mods/utdmod-1.4.0-road-ecology.jar",
              "/home/lenovo/.minecraft/instances/utd/mods/utdmod-1.4.0-road-ecology.jar",
              "/home/lenovo/Git/new_world/validation/UTD_ECOLOGICAL_VISUAL_20261117/raw/PRE_REPAIR_CANDIDATE.jar"):
        jars.append("%s  %s  (exists=%s)" % (sha(p) if os.path.exists(p) else "MISSING",
                                             p, os.path.exists(p)))
    write("jar_hashes.txt", "# SHA-256 of candidate and runtime JARs\n\n" + "\n".join(jars) + "\n")
    write("server_mods.txt", run("ls -la /tmp/opencode/utd_visual/server/mods"))
    write("client_mods.txt", run("ls -la /home/lenovo/.minecraft/instances/utd/mods"))
    write("server_properties.txt", run("cat /tmp/opencode/utd_visual/server/server.properties"))

    write("seed.txt", c.cmd("seed") + "\n")
    write("gamerules.txt", "".join(
        c.cmd("gamerule %s" % g) + "\n" for g in (
            "doDaylightCycle", "doWeatherCycle", "doMobSpawning", "randomTickSpeed",
            "keepInventory", "doFireTick", "naturalRegeneration")))
    write("players.txt", c.cmd("list") + "\n")
    write("world_time.txt", c.cmd("time query gametime") + "\n" + c.cmd("time query daytime") + "\n")
    write("baseline_regions.txt", c.cmd("utdserver regions") + "\n" +
          c.cmd("utdserver regioninfo") + "\n")
    write("baseline_ecology.txt", c.cmd("utdserver ecology") + "\n")

    road = ["# baseline route chunkinfo (road site x 864..927 z -268)"]
    for cx, cz in ROAD_CHUNKS:
        road.append("## %d,%d" % (cx, cz))
        road.append(c.cmd("utdserver chunkinfo %d %d" % (cx, cz)))
    write("baseline_chunkinfo_road.txt", "\n".join(road) + "\n")

    eco = ["# baseline ecology site chunkinfo (forest x 176..207 z 160..191)"]
    for cx, cz in ECO_CHUNKS:
        eco.append("## %d,%d" % (cx, cz))
        eco.append(c.cmd("utdserver chunkinfo %d %d" % (cx, cz)))
    write("baseline_chunkinfo_ecology.txt", "\n".join(eco) + "\n")

    write("baseline_perf.txt", c.cmd("utdserver perf") + "\n")
    write("client_log_head.txt", "\n".join(open(
        "/tmp/opencode/utd_visual/logs/client_console_run1.log",
        errors="replace").read().splitlines()[-40:]) + "\n")
    # record the ecology runtime heartbeat from the server console, if any
    write("server_log_markers.txt", run(
        "grep -n 'ECOLOGY-RUNTIME\\|UTDMod\\|utdmod\\|Done (' "
        "/tmp/opencode/utd_visual/logs/server_console_run1.log | tail -30"))

    c.cmd("save-all flush")
    time.sleep(1.5)
    shot = c.shot("preflight_spawn")
    print("shot", shot)
    c.close()


if __name__ == "__main__":
    main()

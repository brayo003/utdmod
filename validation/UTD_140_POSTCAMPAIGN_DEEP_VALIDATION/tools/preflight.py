#!/usr/bin/env python3
"""Capture preflight provenance evidence for the live Baritone campaign."""
import hashlib, json, os, subprocess, sys, time
sys.path.insert(0, "/tmp/opencode/utd140/tools")
from rcon import Rcon

E = "/home/lenovo/Git/new_world/validation/UTD_140_LIVE_BARITONE_20261117"
P = os.path.join(E, "00_PREFLIGHT")
os.makedirs(P, exist_ok=True)
r = Rcon("127.0.0.1", 25585, "utd140live")


def w(name, text):
    with open(os.path.join(P, name), "w") as f:
        f.write(text.rstrip() + "\n")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


JARS = [
    "/home/lenovo/Git/new_world/build/libs/utdmod-1.4.0-road-ecology.jar",
    "/tmp/opencode/utd140/server/mods/utdmod-1.4.0-road-ecology.jar",
    "/home/lenovo/.minecraft/instances/utd/mods/utdmod-1.4.0-road-ecology.jar",
    "/tmp/opencode/utd140/server/mods/fabric-api-0.97.3+1.20.4.jar",
    "/home/lenovo/.minecraft/instances/utd/mods/fabric-api-0.97.3+1.20.4.jar",
    "/home/lenovo/.minecraft/instances/utd/mods/baritone-api-fabric-1.10.7.jar",
    "/home/lenovo/.minecraft/instances/utd/mods/baritone-standalone-fabric-1.10.4.jar",
]
lines = ["# SHA-256 of candidate and runtime JARs", ""]
for p in JARS:
    lines.append("%s  %s  (%s)" % (sha(p), p, "exists" if os.path.exists(p) else "MISSING"))
w("jar_hashes.txt", "\n".join(lines))

w("environment.txt", "\n".join([
    "# Campaign environment",
    "date_utc: " + time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "host: " + subprocess.getoutput("uname -a"),
    "cpu_count: " + subprocess.getoutput("nproc"),
    "memory: " + "; ".join(subprocess.getoutput("free -m").splitlines()[0:2]),
    "server_java: " + subprocess.getoutput("/usr/lib/jvm/java-17-openjdk-amd64/bin/java -version 2>&1 | head -1"),
    "client_java: " + subprocess.getoutput("/usr/lib/jvm/java-1.25.0-openjdk-amd64/bin/java -version 2>&1 | head -1"),
    "minecraft: 1.20.4 / fabric-loader 0.15.10 server, 0.18.1 client",
    "server_dir: /tmp/opencode/utd140/server",
    "client_dir: /home/lenovo/.minecraft/instances/utd",
    "server_launch: java -Xms1G -Xmx2G -XX:+UseG1GC -jar fabric-server-launch.jar nogui",
    "client_launch: SkLauncher-replicated KnotClient command (client_cmd3.txt), -Xmx1700m",
    "display: :1",
]))

w("server_properties.txt", subprocess.getoutput(
    "grep -vE '^(#|$)' /tmp/opencode/utd140/server/server.properties"))

w("server_mods.txt", subprocess.getoutput("ls -la /tmp/opencode/utd140/server/mods"))
w("client_mods.txt", subprocess.getoutput("ls -la /home/lenovo/.minecraft/instances/utd/mods"))

# live world state
cmds = {
    "world_seed.txt": ["seed"],
    "world_time.txt": ["time query gametime", "time query daytime"],
    "gamerules.txt": ["gamerule doDaylightCycle", "gamerule doWeatherCycle", "gamerule doMobSpawning",
                      "gamerule randomTickSpeed"],
    "baseline_regions.txt": ["utdserver regions", "utdexp anchor", "utdexp diag status"],
    "baseline_perf.txt": ["utdserver perf"],
    "players.txt": ["list", "difficulty"],
    "player_state.txt": ["data get entity brayo003 Pos", "data get entity brayo003 Dimension",
                         "data get entity brayo003 Health", "data get entity brayo003 foodLevel",
                         "data get entity brayo003 SelectedItem"],
    "biome_here.txt": ["execute if biome -200 74 -352 minecraft:plains",
                       "execute if biome -200 74 -352 minecraft:forest"],
}
for fn, cs in cmds.items():
    out = []
    for c in cs:
        out.append("## /" + c)
        out.append(r.cmd(c))
        out.append("")
    w(fn, "\n".join(out))

# route chunkinfo baseline (chunks -15..-6, z chunk -22)
lines = ["# /utdserver chunkinfo baseline for main road route (z=-352 -> chunk z=-22)", ""]
for cx in range(-15, -5):
    lines.append("## chunk %d,-22" % cx)
    lines.append(r.cmd("utdserver chunkinfo %d -22" % cx))
    lines.append("")
w("baseline_chunkinfo_route.txt", "\n".join(lines))

print("preflight captured in", P)
print("\n".join(sorted(os.listdir(P))))

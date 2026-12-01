#!/usr/bin/env python3
"""Reconstruct the Fabric client launch from the recorded SkLauncher command.

Source: /tmp/opencode/sk_launch.txt (verbatim "Half command" line from
sklauncher_logs.txt line 228, ending in KnotClient). We strip the launcher
javaagent/network bits, lower memory for the constrained host, and append the
offline-mode player/game arguments used by the frozen campaign.

Prints a shell-quoted command line on stdout.
"""
import shlex

RAW = "/tmp/opencode/sk_launch.txt"
GAMEDIR = "/home/lenovo/.minecraft/instances/utd"
ASSETS = "/home/lenovo/.minecraft/assets"
HOST = "localhost:25565"
USER = "brayo003"
UUID = "00000000000000000000000000000001"

line = open(RAW).read().strip()
prefix = "Half command: "
if prefix in line:
    line = line.split(prefix, 1)[1]

parts = shlex.split(line)
idx = parts.index("net.fabricmc.loader.impl.launch.knot.KnotClient")
java = parts[0]
jvm = parts[1:idx]
main = parts[idx:idx + 1]

clean = []
for a in jvm:
    if a.startswith("-Xmx") or a.startswith("-Xms"):
        continue
    if a == "-Xdiag":
        continue
    if a.startswith("-javaagent:"):
        continue
    if a.startswith("-Dsklauncher.discordrpc"):
        continue
    if a == "net.minecraft.client.main.Main":
        continue
    clean.append(a)

clean += ["-Xms512m", "-Xmx1100m", "-XX:+UseG1GC", "-XX:G1NewSizePercent=20",
          "-XX:MaxGCPauseMillis=60", "-XX:G1HeapRegionSize=16M",
          "-Dorg.lwjgl.util.Debug=false"]

game = [
    "--username", USER,
    "--version", "fabric-loader-0.18.1-1.20.4",
    "--gameDir", GAMEDIR,
    "--assetsDir", ASSETS,
    "--assetIndex", "12",
    "--uuid", UUID,
    "--accessToken", "0",
    "--clientId", "0",
    "--xuid", "0",
    "--userType", "legacy",
    "--versionType", "release",
    "--width", "1280",
    "--height", "720",
    "--quickPlayMultiplayer", HOST,
]

print(" ".join(shlex.quote(c) for c in [java] + clean + main + game))

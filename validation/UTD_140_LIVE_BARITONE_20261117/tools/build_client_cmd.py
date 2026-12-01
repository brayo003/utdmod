#!/usr/bin/env python3
"""Replicate the SkLauncher launch of the 'utd' instance, with campaign player args.

Derived from the launcher's recorded command line (sklauncher_logs.txt) so the
client runs exactly the same classpath / natives / emulation path that already
booted this instance successfully. Only memory, player identity and quick-play
target are changed.
"""
import shlex, sys, os

raw = open('/tmp/opencode/utd140/client_cmd_raw.txt').read().strip()
parts = shlex.split(raw)

# split: java, jvm args ..., main-marker
# Fabric's real main class is KnotClient. The raw launcher recording also contains
# 'net.minecraft.client.main.Main' (via -DMcEmu and a stray argument), which is NOT the
# main class; starting there loads vanilla without mods.
idx = parts.index('net.fabricmc.loader.impl.launch.knot.KnotClient')
java = parts[0]
jvm = parts[1:idx]
rest = parts[idx:]  # main marker + KnotClient

# memory / display settings
new_jvm = []
for a in jvm:
    if a.startswith('-Xmx'):
        continue
    if a.startswith('-Xms'):
        continue
    if a == 'net.minecraft.client.main.Main':
        continue  # stray token from the recorded launcher line, not the main class
    new_jvm.append(a)
new_jvm += ['-Xms512m', '-Xmx1800m']

username = os.environ.get('MC_USER', 'brayo003')
uuid = os.environ.get('MC_UUID', '00000000000000000000000000000001')
host = os.environ.get('MC_HOST', 'localhost:25565')

game = [
    '--username', username,
    '--version', 'fabric-loader-0.18.1-1.20.4',
    '--gameDir', '/home/lenovo/.minecraft/instances/utd',
    '--assetsDir', '/home/lenovo/.minecraft/assets',
    '--assetIndex', '12',
    '--uuid', uuid,
    '--accessToken', '0',
    '--clientId', '0',
    '--xuid', '0',
    '--userType', 'legacy',
    '--versionType', 'release',
    '--width', os.environ.get('MC_W', '1280'),
    '--height', os.environ.get('MC_H', '720'),
]
if host:
    game += ['--quickPlayMultiplayer', host]

cmd = [java] + new_jvm + rest + game
print(' '.join(shlex.quote(c) for c in cmd))

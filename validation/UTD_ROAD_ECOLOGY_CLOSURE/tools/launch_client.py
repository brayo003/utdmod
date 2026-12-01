#!/usr/bin/env python3
"""Reconstruct and launch the 'utd' Fabric client against the experimental server.

Derived from the launcher's recorded command line (client_cmd_p4.txt). Only heap,
window size and quick-play target are normalised here; classpath and natives are
the ones that already booted this instance.
"""
import os, shlex, subprocess, sys

RAW = "/tmp/opencode/utd140pc/client_cmd_p4.txt"
parts = shlex.split(open(RAW).read().strip())
idx = parts.index('net.fabricmc.loader.impl.launch.knot.KnotClient')
java, jvm, rest = parts[0], parts[1:idx], parts[idx:]

clean = []
for a in jvm:
    if a.startswith('-Xmx') or a.startswith('-Xms'):
        continue
    if a == 'net.minecraft.client.main.Main':
        continue
    clean.append(a)
clean += ['-Xms512m', '-Xmx' + os.environ.get('MC_HEAP', '1500m')]

# Drop the recorded identity/quick-play tail; rebuild it.
game = []
skip_next = False
drop_flags = {'--username', '--uuid', '--accessToken', '--clientId', '--xuid',
              '--userType', '--versionType', '--width', '--height',
              '--quickPlayMultiplayer'}
for a in rest:
    if skip_next:
        skip_next = False
        continue
    if a in drop_flags:
        skip_next = True
        continue
    game.append(a)

game += [
    '--username', os.environ.get('MC_USER', 'brayo003'),
    '--uuid', os.environ.get('MC_UUID', '00000000000000000000000000000001'),
    '--accessToken', '0', '--clientId', '0', '--xuid', '0',
    '--userType', 'legacy', '--versionType', 'release',
    '--width', os.environ.get('MC_W', '1280'),
    '--height', os.environ.get('MC_H', '720'),
]
host = os.environ.get('MC_HOST', 'localhost:25565')
if host:
    game += ['--quickPlayMultiplayer', host]

cmd = [java] + clean + game
if os.environ.get('MC_PRINT'):
    print(' '.join(shlex.quote(c) for c in cmd))
    sys.exit(0)
log = open(os.environ['MC_LOG'], 'ab', buffering=0)
os.dup2(log.fileno(), 1)
os.dup2(log.fileno(), 2)
env = dict(os.environ)
env['DISPLAY'] = os.environ.get('DISPLAY', ':1')
os.execvpe(cmd[0], cmd, env)

#!/usr/bin/env python3
import datetime, sys
sys.path.insert(0, '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime')
from rcon import Rcon
OUT = '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION/scenarios/structure_install_and_verify.txt'
r = Rcon()
SURFACE = [(x, 90, z) for x in (-16,-15,-14) for z in (-32,-31,-30)]
DEPTH = [(x, -14, z) for x in (-16,-15,-14) for z in (-32,-31,-30)]
ALL = SURFACE + DEPTH
def cmd(c, drain=0.04):
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    resp = r.cmd(c, drain=drain)
    with open(OUT, 'a') as f: f.write(f'[{ts}] > {c}\n{resp}\n')
    print(f'[{ts}] > {c}\n{resp}\n')
    return resp
with open(OUT, 'w') as f: f.write('=== CORRECTED D1 REVALIDATION 18-BLOCK WOOL STRUCTURE INSTALL ===\n')
cmd('time query gametime')
nonair = []
for (x,y,z) in DEPTH:
    resp = cmd(f'execute if block {x} {y} {z} minecraft:air')
    if 'Test passed' not in resp:
        nonair.append((x,y,z))
cmd('execute if block -16 90 -32 minecraft:air')
cmd('fill -16 90 -32 -14 90 -30 minecraft:red_wool')
cmd('fill -16 -14 -32 -14 -14 -30 minecraft:red_wool')
ok=0; bad=[]
for (x,y,z) in ALL:
    resp = cmd(f'execute if block {x} {y} {z} minecraft:red_wool', drain=0.02)
    if 'Test passed' in resp: ok+=1
    else: bad.append((x,y,z))
with open(OUT, 'a') as f:
    f.write(f'pre_fill_depth_non_air={len(nonair)} {nonair}\n')
    f.write(f'structure_red_wool={ok}/18 bad={bad}\n')
print(f'PRE_FILL_DEPTH_NON_AIR={len(nonair)}')
print(f'STRUCTURE_RED_WOOL={ok}/18 BAD={bad}')
cmd('utdserver regions')

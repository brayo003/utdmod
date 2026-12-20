#!/usr/bin/env python3
import datetime, json, sys
sys.path.insert(0, '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime')
from rcon import Rcon
EV='/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION'
OUT=EV+'/census/pre_movement_column_scan.json'
r = Rcon()
def cmd(c, drain=0.03): return r.cmd(c, drain=drain)
chunks = [(-1,-2),(0,-2),(-2,-2),(-1,-1),(-1,-3),(-1,-4),(-2,-3),(0,-1),(1,-2),(-2,-1)]
out={}
for (cx,cz) in chunks:
    x=cx*16+4; z=cz*16+4
    blocks={}
    for y in range(60,100):
        resp=cmd(f'execute if block {x} {y} {z} minecraft:coarse_dirt', drain=0.015)
        if 'Test passed' in resp:
            blocks.setdefault('coarse_dirt',[]).append(y)
        else:
            resp2=cmd(f'execute if block {x} {y} {z} minecraft:air', drain=0.015)
            if 'Test passed' not in resp2:
                blocks.setdefault('non_air',[]).append(y)
    out[f'{cx},{cz}']={'column':[x,z],'y60_99':blocks}
    print(f'chunk {cx},{cz} col {x},{z}: coarse_dirt={blocks.get("coarse_dirt",[])} non_air_y={blocks.get("non_air",[])}', flush=True)
# evidence pos block check functions
ev={}
for b in ['grass_block','coarse_dirt','dirt','dirt_path']:
    resp=cmd(f'execute if block -12 66 -28 minecraft:{b}')
    ev[b]='Test passed' in resp
out['evidence_pos_-12_66_-28']=ev
with open(OUT,'w') as f: json.dump(out,f,indent=1)
print('EVIDENCE_POS',ev)

#!/usr/bin/env python3
import json, sys, time
sys.path.insert(0, '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime')
from rcon import Rcon
EV='/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION'
r=Rcon()
def cmd(c, drain=0.0015): return r.cmd(c, drain=drain)
t0=time.time()
cands=[]
scanned=0
for cz in range(-9,6):
    for cx in range(-8,7):
        if (cx,cz)==(-2,-1): continue
        x=cx*16+4; z=cz*16+4
        found=[]
        for y in range(60,91):
            a=cmd(f'execute if block {x} {y} {z} minecraft:coarse_dirt')
            if 'Test passed' in a: found.append((y,'coarse_dirt'))
            b=cmd(f'execute if block {x} {y} {z} minecraft:dirt')
            if 'Test passed' in b: found.append((y,'dirt'))
        scanned+=1
        if found:
            cands.append({'chunk':[cx,cz],'column':[x,z],'found':found})
            print('CAND', cx, cz, x, z, found, flush=True)
print('scanned_chunks', scanned, 'candidates', len(cands), 'elapsed', round(time.time()-t0,1))
with open(EV+'/census/loaded_scan_coarse_dirt.json','w') as f: json.dump({'scanned':scanned,'candidates':cands}, f, indent=1)

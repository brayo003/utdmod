#!/usr/bin/env python3
import json,sys,time
sys.path.insert(0,'/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime')
from s3_lib import World
LOGS=('minecraft:oak_log','minecraft:birch_log','minecraft:spruce_log')
GROUND=('minecraft:grass_block','minecraft:coarse_dirt','minecraft:dirt','minecraft:podzol','minecraft:gravel','minecraft:sand','minecraft:stone','minecraft:cobblestone','minecraft:water')
COVERS=('minecraft:short_grass','minecraft:fern','minecraft:dead_bush','minecraft:oak_sapling','minecraft:poppy','minecraft:dandelion','minecraft:cornflower','minecraft:oxeye_daisy','minecraft:moss_carpet')
CANOPY=('minecraft:oak_leaves','minecraft:birch_leaves','minecraft:spruce_leaves')
def first_match(w,x,y,z,groups):
    for g in groups:
        for c in g:
            if w.test_block(x,y,z,c): return c
    return None
def main(cx,cz,out,top=95,bottom=55):
    w=World(); t=time.time(); sx,sz=cx*16,cz*16
    cols={}; logs={}
    for dz in range(16):
        for dx in range(16):
            x,z=sx+dx,sz+dz
            logcount=0; surf=None; cover=None
            for y in range(top,bottom-1,-1):
                if w.is_air(x,y,z): continue
                b=first_match(w,x,y,z,(COVERS,CANOPY,LOGS,GROUND))
                if b is None: continue  # unknown decoration; keep descending
                if b in COVERS:
                    if cover is None: cover=b
                    continue
                if b in CANOPY: continue
                if b in LOGS:
                    logcount+=1; continue
                surf={'x':x,'z':z,'y':y,'block':b}
                break
            cols['%d,%d'%(x,z)]={'surface':surf,'cover':cover,'logs':logcount}
            if logcount: logs['%d,%d'%(x,z)]=logcount
    from collections import Counter
    sc=Counter(); cc=Counter(); total_logs=0
    for v in cols.values():
        sc[v['surface']['block'] if v['surface'] else 'no_surface']+=1
        if v['cover']: cc[v['cover']]+=1
        total_logs+=v['logs']
    summ={'chunk':[cx,cz],'gametime':w.gt(),'surface_blocks':dict(sc),'covers':dict(cc),'log_blocks':total_logs,'tree_columns':len(logs),'elapsed_s':round(time.time()-t,1)}
    print(json.dumps(summ,indent=1))
    json.dump({'summary':summ,'columns':cols,'log_columns':logs},open(out,'w'),indent=1)
    print('wrote',out)
if __name__=='__main__':
    main(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])

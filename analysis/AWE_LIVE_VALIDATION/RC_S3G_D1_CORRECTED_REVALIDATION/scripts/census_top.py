#!/usr/bin/env python3
import sys, json, time
sys.path.insert(0,'/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime')
from s3_surface_census import scan, counts
from s3_lib import World
cx,cz,top,bottom,out_path=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
w=World()
t0=time.time()
res=scan(w,cx,cz,top=top,bottom=bottom)
c,covers=counts(res)
summary={'chunk':[cx,cz],'top':top,'bottom':bottom,'gametime':w.gt(),'blocks':c,'covers':covers,'elapsed_s':round(time.time()-t0,1)}
print(json.dumps(summary,indent=1))
json.dump({'summary':summary,'columns':res},open(out_path,'w'),indent=1)

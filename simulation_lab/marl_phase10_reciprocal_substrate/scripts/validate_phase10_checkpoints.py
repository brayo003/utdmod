#!/usr/bin/env python3
"""Select checkpoints on a fixed held-out validation seed set; never use primary test seeds."""
from __future__ import annotations
import json,time
import argparse
from pathlib import Path
from phase10_core import *
from evaluate_phase10 import run_batch,metrics

ap=argparse.ArgumentParser()
ap.add_argument("--checkpoint-dir",type=Path,default=PHASE_ROOT/"checkpoints"/"phase10_seed101001_20270101T184835Z")
ap.add_argument("--seed-start",type=int,default=30440000)
ap.add_argument("--seeds",type=int,default=128)
args=ap.parse_args()
root=args.checkpoint_dir
files=sorted(root.glob("phase10_shared_seed*.model.json"))
seeds=list(range(args.seed_start,args.seed_start+args.seeds))
run_id="phase10_checkpoint_validation_"+time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())
bridge=Bridge(classpath());results=[]
try:
    for path in files:
        doc=json.loads(path.read_text())
        rows=run_batch(bridge,doc,"FULL",seeds,"standard")
        m=metrics(rows)
        results.append({"checkpoint":str(path),"sha256":sha256_file(path),"episodes":len(rows),**m})
        print(f"{path.name}: AtoB={m['a_to_b']:.3f} BtoA={m['b_to_a']:.3f} complete={m['complete_episode']:.3f}",flush=True)
finally:
    bridge.close()
report={"experiment_id":run_id,"evidence_class":"headless_checkpoint_validation",
        "validation_seeds":seeds,"primary_test_seeds_excluded":True,"results":results,
        "raw_episode_records":"not emitted; stage-level validation metrics retained per checkpoint"}
out=PHASE_ROOT/"eval"/"generalisation"/(run_id+".json")
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))

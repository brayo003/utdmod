#!/usr/bin/env python3
"""Phase 10 shared learned-policy math and Java bridge client.

Python performs policy optimization and metrics only. Java owns environment state,
contributions, SubstrateEventSink, ledger lifecycle, UTD integration/publication, and obs.
"""
from __future__ import annotations
import json, math, subprocess
from pathlib import Path
from typing import Any, Dict, Sequence
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
PHASE_ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "utd-minecraft-skeleton-phase10-reciprocal-obs-v1"
MODEL_SCHEMA = "utd-marl-phase10-reciprocal-model-v1"
ACTION_NAMES = ["HOLD", "APPROACH", "RETREAT", "REPOSITION", "AIM", "FIRE", "EVADE"]
STAGE_NAMES = ["A_PRIVATE_SEND", "A_RETURN", "B_RECEIVE_A", "B_RETURN", "B_PRIVATE_SEND", "A_RECEIVE_B"]
DIM = 91
D = DIM
LAYOUTS = ["standard", "rotated90", "mirrored", "translated", "offset_chokepoints", "wide_corridors", "long_targets"]
CONDITIONS = ["FULL", "ORDINARY_ONLY", "SUBSTRATE_ONLY", "LEDGER_ONLY", "SUBSTRATE_DISABLED",
              "SPATIALLY_SCRAMBLED", "SPATIAL_REVERSAL", "FROZEN_SUBSTRATE", "EXPIRY_DECAY", "PROPAGATION_ON"]

def softmax(z: np.ndarray) -> np.ndarray:
    z=np.asarray(z,dtype=np.float64); z=z-np.max(z,axis=-1,keepdims=True)
    e=np.exp(np.clip(z,-60,60)); return e/np.sum(e,axis=-1,keepdims=True)

def init_model(hidden: int, seed: int) -> Dict[str,np.ndarray]:
    r=np.random.RandomState(seed)
    return {"W1":r.normal(0,math.sqrt(1/D),(hidden,D)).astype(np.float64),"b1":np.zeros(hidden),
            "W2":r.normal(0,math.sqrt(.05/hidden),(7,hidden)).astype(np.float64),"b2":np.zeros(7),
            "Wv":r.normal(0,math.sqrt(.5/hidden),hidden).astype(np.float64),"bv":np.zeros(1)}

def forward(m:Dict[str,np.ndarray],obs:np.ndarray,offset:np.ndarray,scale:np.ndarray):
    x=(np.asarray(obs,dtype=np.float64)-offset)*scale
    h=np.tanh(x@m["W1"].T+m["b1"]); z=h@m["W2"].T+m["b2"]
    v=h@m["Wv"]+m["bv"][0]
    if not (np.all(np.isfinite(z)) and np.all(np.isfinite(v))): raise ValueError("non-finite inference")
    return z,v

def sha256_file(path:Path)->str:
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def model_doc(m,offset,scale,hidden,seed,metadata):
    doc={"schema":MODEL_SCHEMA,"schema_version":1,"model_type":"mlp_tanh_linear_softmax",
      "model_id":"phase10_shared_reciprocal_mlp","model_version":"phase10-v1",
      "observation_schema_id":SCHEMA,"action_schema_id":"utd-minecraft-skeleton-action-v1",
      "observation_dimension":DIM,"hidden_size":int(hidden),"numeric_dtype":"float64",
      "output_selection":{"method":"greedy_argmax_lowest_index_tie_break","action_ids":ACTION_NAMES},
      "input_offset":offset.tolist(),"input_scale":scale.tolist(),
      "W1":m["W1"].tolist(),"b1":m["b1"].tolist(),"W2":m["W2"].tolist(),"b2":m["b2"].tolist(),
      "Wv":m["Wv"].tolist(),"bv":m["bv"].tolist(),"selection_rationale":"Frozen shared PPO Phase 10 reciprocal policy",
      "metadata":{"training_seed":int(seed),"condition":"FULL",**metadata}}
    params={k:doc[k] for k in ("input_offset","input_scale","W1","b1","W2","b2","Wv","bv")}
    import hashlib
    doc["parameters_sha256"]=hashlib.sha256(json.dumps(params,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return doc

class Bridge:
    def __init__(self,classpath:str):
        self.proc=subprocess.Popen(["java","-Xmx2g","-cp",classpath,"com.utdmod.marl.phase10.Phase10BridgeCli"],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
        hello=self.call({"cmd":"hello"})
        if hello.get("observation_schema")!=SCHEMA or hello.get("observation_dimension")!=DIM:
            raise RuntimeError(f"bridge contract mismatch: {hello}")
        self.hello=hello
    def call(self,obj):
        assert self.proc.stdin and self.proc.stdout
        self.proc.stdin.write(json.dumps(obj,separators=(",",":"))+"\n");self.proc.stdin.flush()
        line=self.proc.stdout.readline()
        if not line: raise RuntimeError("Phase 10 Java bridge exited: "+(self.proc.stderr.read()[-2000:] if self.proc.stderr else ""))
        out=json.loads(line)
        if not out.get("ok"): raise RuntimeError(out.get("error","bridge error"))
        return out
    def reset(self,condition,seeds,layout,delay_ticks=0):
        return self.call({"cmd":"reset_batch","condition":condition,"seeds":list(map(int,seeds)),
                          "layout":layout,"delay_ticks":int(delay_ticks)})["results"]
    def step(self,actions,delay_ticks=0):
        return self.call({"cmd":"step_batch","actions":list(map(int,actions)),
                          "delay_ticks":int(delay_ticks)})["results"]
    def close(self):
        try:
            if self.proc.poll() is None:self.call({"cmd":"shutdown"})
        except Exception:pass
        try:self.proc.wait(timeout=5)
        except Exception:self.proc.kill()

def classpath()->str:
    p=ROOT/"build"/"phase10-classpath.txt"
    if not p.is_file():raise FileNotFoundError("run ./gradlew writePhase10Classpath first")
    return p.read_text().strip()

def export_doc(path:Path,doc:dict):Path(path).write_text(json.dumps(doc,indent=2)+"\n",encoding="utf-8")

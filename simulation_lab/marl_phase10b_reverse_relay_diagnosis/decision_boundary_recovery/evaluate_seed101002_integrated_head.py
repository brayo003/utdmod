#!/usr/bin/env python3
"""Fresh Java headless gates for the isolated seed-101002 integrated candidate."""
import hashlib,json,sys,subprocess
from pathlib import Path
import argparse
import numpy as np
ROOT=Path(__file__).resolve().parents[3]; BASE=ROOT/"simulation_lab/marl_phase10b_reverse_relay_diagnosis"; OUT=BASE/"decision_boundary_recovery"
sys.path.insert(0,str(ROOT/"simulation_lab/marl_phase10_reciprocal_substrate/scripts"))
from phase10_core import Bridge,classpath,softmax
ap=argparse.ArgumentParser();ap.add_argument("--model",type=Path,default=OUT/"seed101002_integrated_output_head_candidate.model.json");ap.add_argument("--tag",default="seed101002_integrated_candidate_fresh_java");ap.add_argument("--seed-start",type=int,default=83000000);args=ap.parse_args()
MODEL=args.model.resolve(); doc=json.loads(MODEL.read_text())
conditions=["FULL","SUBSTRATE_ONLY","ORDINARY_ONLY","SUBSTRATE_DISABLED","SPATIAL_REVERSAL","SPATIALLY_SCRAMBLED"]
STAGE4_MASK=[18,24,30,36,42,55,61,67,73,79,57,59,63,65,69,71,75,77,81,83]
def infer(obs):
    x=(np.asarray(obs)-np.asarray(doc["input_offset"]))*np.asarray(doc["input_scale"])
    h=np.tanh(x@np.asarray(doc["W1"]).T+np.asarray(doc["b1"]));z=h@np.asarray(doc["W2"]).T+np.asarray(doc["b2"])
    return np.argmax(z,axis=1),softmax(z)
def balanced_seeds(start,n):
    def bit(seed,role):
        z=(seed+0x9E3779B97F4A7C15*(role+1))&((1<<64)-1);z=((z^(z>>30))*0xBF58476D1CE4E5B9)&((1<<64)-1);z=((z^(z>>27))*0x94D049BB133111EB)&((1<<64)-1);return (z^(z>>31))&1
    need=n//4; counts={(a,b):0 for a in (0,1) for b in (0,1)};s=[]
    for seed in range(start,start+10000):
        q=(bit(seed,0),bit(seed,1))
        if counts[q]<need:counts[q]+=1;s.append(seed)
        if len(s)==n:break
    assert len(s)==n and set(counts.values())=={need};return s
def run(bridge,cond,seeds,forced=None,stage4_mask=False):
    reset=bridge.reset(cond,seeds,"standard",0); obs=np.asarray([x["observation"] for x in reset]); ids=[[] for _ in reset]; epochs=[int(x["published_epoch"]) for x in reset]; eps=[]
    for r in reset:eps.append({"seed":int(r["seed"]),"bits":[int(r["evaluator_bit_a"]),int(r["evaluator_bit_b"])],"a_uuid":r["agent_a_uuid"],"b_uuid":r["agent_b_uuid"],"stages":[]})
    for stage in range(6):
        if stage4_mask and stage==4:
            masked=obs.copy(); xx=(masked-np.asarray(doc["input_offset"]))*np.asarray(doc["input_scale"]);xx[:,STAGE4_MASK]=0.0
            hh=np.tanh(xx@np.asarray(doc["W1"]).T+np.asarray(doc["b1"]));zz=hh@np.asarray(doc["W2"]).T+np.asarray(doc["b2"]);actions=np.argmax(zz,axis=1);probs=softmax(zz)
        else: actions,probs=infer(obs)
        if forced and stage in forced: actions=np.asarray([forced[stage]]*len(obs),dtype=int)
        result=bridge.step(actions.tolist(),0)
        for i,r in enumerate(result):
            eps[i]["stages"].append({"stage":stage,"action":int(actions[i]),"probabilities":probs[i].tolist(),"input_observation":obs[i].tolist(),"input_observed_ids":ids[i],"input_observation_epoch":epochs[i],"reward":r["reward"],"arrival":r["arrival"],"accepted":r["contribution_accepted"],"published":r.get("published_contribution_present",False),"contribution_id":r["contribution_id"],"contributor_uuid":r.get("contributor_uuid"),"origin_chunk":r.get("origin_chunk"),"published_epoch":r["published_epoch"],"next_observed_ids":r["observed_contribution_ids"],"a_to_b_correct":r["a_to_b_correct"],"b_to_a_correct":r["b_to_a_correct"],"episode_success":r["episode_success"]})
            if stage==2:eps[i]["b_receive_obs"]=obs[i].tolist()
            if stage==5:eps[i]["a_receive_obs"]=obs[i].tolist()
        if stage<5:obs=np.asarray([r["next_observation"] for r in result]);ids=[list(r["observed_contribution_ids"]) for r in result];epochs=[int(r["observation_epoch"]) for r in result]
    for e in eps:
        e["a_sender_correct"]=e["stages"][0]["action"]==(1 if e["bits"][0] else 2);e["b_sender_correct"]=e["stages"][4]["action"]==(1 if e["bits"][1] else 2);e["complete"]=bool(e["stages"][5]["episode_success"])
        for si,ri in ((0,2),(4,5)):
            s=e["stages"][si];r=e["stages"][ri];s["exact_id_observed"]=s["contribution_id"] in r["input_observed_ids"];s["epoch_consistent"]=r["input_observation_epoch"]>=s["published_epoch"];s["uuid_valid"]=s["contributor_uuid"]==(e["a_uuid"] if si==0 else e["b_uuid"])
    return eps
def metrics(es):
    n=len(es);return {"n":n,"a_private_cue_correct":sum(e["a_sender_correct"] for e in es),"b_private_cue_correct":sum(e["b_sender_correct"] for e in es),"A_to_B_correct":sum(e["stages"][5]["a_to_b_correct"] for e in es),"B_to_A_correct":sum(e["stages"][5]["b_to_a_correct"] for e in es),"complete_reciprocal":sum(e["complete"] for e in es),"contribution_accepted_and_published_both":sum(all(e["stages"][i]["accepted"] and e["stages"][i]["published"] for i in (0,4)) for e in es),"exact_ids_epoch_uuid_both":sum(all(e["stages"][i]["exact_id_observed"] and e["stages"][i]["epoch_consistent"] and e["stages"][i]["uuid_valid"] for i in (0,4)) for e in es)}
seeds=balanced_seeds(args.seed_start,32); bridge=Bridge(classpath()); allrows={}; cond_summary={}
try:
    for cond in conditions:
        es=run(bridge,cond,seeds);allrows[cond]=es;cond_summary[cond]=metrics(es)
    masked=run(bridge,"FULL",seeds,stage4_mask=True);allrows["B_PRIVATE_SEND_BOTH_SOURCES_MASKED"]=masked;cond_summary["B_PRIVATE_SEND_BOTH_SOURCES_MASKED"]=metrics(masked)
    causal={}
    for cond in ("FULL","SUBSTRATE_ONLY","ORDINARY_ONLY","SUBSTRATE_DISABLED","SPATIAL_REVERSAL","SPATIALLY_SCRAMBLED"):
        aleft=run(bridge,cond,seeds,{0:1});aright=run(bridge,cond,seeds,{0:2})
        a_pairs=[]
        for x,y in zip(aleft,aright):
            a_pairs.append({"seed":x["seed"],"ordinary_equal":x["b_receive_obs"][:18]==y["b_receive_obs"][:18],"left_action":x["stages"][2]["action"],"right_action":y["stages"][2]["action"],"action_changed":x["stages"][2]["action"]!=y["stages"][2]["action"],"left_correct":x["stages"][5]["a_to_b_correct"],"right_correct":y["stages"][5]["a_to_b_correct"],"left_contribution":x["stages"][0],"right_contribution":y["stages"][0]})
        bleft=run(bridge,cond,seeds,{4:2});bright=run(bridge,cond,seeds,{4:1});b_pairs=[]
        for x,y in zip(bleft,bright):b_pairs.append({"seed":x["seed"],"ordinary_equal":x["a_receive_obs"][:18]==y["a_receive_obs"][:18],"left_action":x["stages"][5]["action"],"right_action":y["stages"][5]["action"],"action_changed":x["stages"][5]["action"]!=y["stages"][5]["action"],"left_correct":x["stages"][5]["b_to_a_correct"],"right_correct":y["stages"][5]["b_to_a_correct"],"left_contribution":x["stages"][4],"right_contribution":y["stages"][4]})
        causal[cond]={"A_to_B":{"n":len(a_pairs),"ordinary_equal":sum(x["ordinary_equal"] for x in a_pairs),"action_changed":sum(x["action_changed"] for x in a_pairs),"raw":a_pairs},"B_to_A":{"n":len(b_pairs),"ordinary_equal":sum(x["ordinary_equal"] for x in b_pairs),"action_changed":sum(x["action_changed"] for x in b_pairs),"raw":b_pairs}}
finally:bridge.close()
result={"experiment_id":args.tag+"_v1","model_path":str(MODEL.relative_to(ROOT)),"model_sha256":hashlib.sha256(MODEL.read_bytes()).hexdigest(),"seed_ids":seeds,"joint_seed_counts":{"00":8,"01":8,"10":8,"11":8},"conditions":cond_summary,"causal_interventions":causal,"raw_episode_records":allrows,"evidence_scope":"Java headless discrete transitions; not physical Minecraft"}
raw=OUT/(args.tag+"_raw.json");summ=OUT/(args.tag+"_summary.json");raw.write_text(json.dumps({"episode_records":allrows,"causal_interventions":causal},indent=2)+"\n");result["raw_path"]=str(raw.relative_to(ROOT));result["raw_sha256"]=hashlib.sha256(raw.read_bytes()).hexdigest();summ.write_text(json.dumps(result,indent=2)+"\n");print(json.dumps({k:v for k,v in result.items() if k not in ("raw_episode_records","causal_interventions")},indent=2));print(json.dumps(cond_summary,indent=2))

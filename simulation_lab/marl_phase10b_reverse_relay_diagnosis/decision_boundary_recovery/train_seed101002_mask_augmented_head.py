#!/usr/bin/env python3
"""Second isolated seed-101002 output-head fit: cue plus paired receiver rows."""
import hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]; BASE=ROOT/"simulation_lab/marl_phase10b_reverse_relay_diagnosis"; OUT=BASE/"decision_boundary_recovery"
CK=ROOT/"simulation_lab/marl_phase10_reciprocal_substrate/checkpoints/phase10_seed101002_20270101T190520Z/phase10_shared_seed101002_episode060000.model.json"
cue_doc=json.loads((BASE/"matched_cue_flip_audit/phase10b_matched_cue_flip_raw.json").read_text())
comm=json.loads((BASE/"feature_group_interference/phase10b_feature_group_matched_validation_raw.json").read_text())
fg=json.loads((BASE/"feature_group_interference/phase10b_feature_group_interference_raw.json").read_text())
d=json.loads(CK.read_text()); rows=cue_doc["raw_pairs"]
train_ids=set(sorted(r["seed"] for r in rows)[:32]); held_ids=set(sorted(r["seed"] for r in rows)[32:])
off=np.asarray(d["input_offset"]); scale=np.asarray(d["input_scale"]); W1=np.asarray(d["W1"]); b1=np.asarray(d["b1"]); W=np.asarray(d["W2"]).copy(); b=np.asarray(d["b2"]).copy()
def h(obs):return np.tanh(((np.asarray(obs)-off)*scale)@W1.T+b1)
def sm(z):z=z-z.max(axis=-1,keepdims=True);e=np.exp(np.clip(z,-60,60));return e/e.sum(axis=-1,keepdims=True)
X=[]; Y=[]; split_groups={"cue_train":[],"cue_heldout":[],"receiver_train":[],"receiver_heldout":[]}
for r in rows:
    split="cue_train" if r["seed"] in train_ids else "cue_heldout"
    split_groups[split].append(r["seed"])
    if split=="cue_train":
        X.extend([r["low_cue_observation"],r["high_cue_observation"]]);Y.extend([2,1])
        # Add a separately labeled diagnostic copy with both semantic groups
        # masked only at B_PRIVATE_SEND (stage bit 89). Set raw values to their
        # frozen normalizer offsets so the normalized inputs are exactly zero.
        for raw,label in ((r["low_cue_observation"],2),(r["high_cue_observation"],1)):
            m=np.asarray(raw,dtype=np.float64).copy()
            for j in (18,24,30,36,42,55,61,67,73,79,57,59,63,65,69,71,75,77,81,83):m[j]=off[j]
            X.append(m.tolist());Y.append(label)
# Disjoint first/second halves of each paired receiver direction.
a_n=fg["raw_observations"]["heldout_a_to_b_pair_north"]; a_s=fg["raw_observations"]["heldout_a_to_b_pair_south"]
for i,(nrow,srow) in enumerate(zip(a_n,a_s)):
    split="receiver_train" if i<16 else "receiver_heldout"
    split_groups[split].append(int(nrow["seed"]))
    if split=="receiver_train":X.extend([nrow["observation"],srow["observation"]]);Y.extend([1,2])
for i,pair in enumerate(comm["b_to_a_paired_contexts"]):
    split="receiver_train" if i<16 else "receiver_heldout"
    split_groups[split].append(int(pair["seed"]))
    if split=="receiver_train":X.extend([pair["b_east_observation"],pair["b_west_observation"]]);Y.extend([1,2])
Ht=h(X); y=np.asarray(Y,dtype=np.int64)
assert len(y)==192 and np.bincount(y,minlength=7)[[1,2]].tolist()==[96,96]
mw=np.zeros_like(W);vw=np.zeros_like(W);mb=np.zeros_like(b);vb=np.zeros_like(b);lr=.01;be1=.9;be2=.999;eps=1e-8;l2=1e-5; trace=[]
for step in range(1,2501):
    p=sm(Ht@W.T+b);loss=-np.log(np.clip(p[np.arange(len(y)),y],1e-12,1)).mean()+.5*l2*np.sum(W*W)
    p[np.arange(len(y)),y]-=1;p/=len(y);gw=p.T@Ht+l2*W;gb=p.sum(0)
    mw=be1*mw+(1-be1)*gw;vw=be2*vw+(1-be2)*gw*gw;mb=be1*mb+(1-be1)*gb;vb=be2*vb+(1-be2)*gb*gb
    W-=lr*(mw/(1-be1**step))/(np.sqrt(vw/(1-be2**step))+eps);b-=lr*(mb/(1-be1**step))/(np.sqrt(vb/(1-be2**step))+eps)
    if step in (1,100,500,1000,1500,2000,2500):trace.append({"step":step,"loss":float(loss)})
def infer(o):
    hh=h(o);z=hh@W.T+b;return z,sm(z)
cue=[]
for r in rows:
    zl,pl=infer([r["low_cue_observation"]]);zh,ph=infer([r["high_cue_observation"]]);cue.append({"seed":r["seed"],"split":"train" if r["seed"] in train_ids else "heldout","low_action":int(zl.argmax()),"high_action":int(zh.argmax()),"low_probabilities":pl[0].tolist(),"high_probabilities":ph[0].tolist(),"paired_action_changed":int(zl.argmax())!=int(zh.argmax())})
def receiver_pair(seed,left,right):
    zl,pl=infer([left]);zr,pr=infer([right]);al=int(zl.argmax());ar=int(zr.argmax())
    return {"seed":int(seed),"left_action":al,"right_action":ar,"left_correct":al==1,"right_correct":ar==2,"action_changed":al!=ar,"left_probabilities":pl[0].tolist(),"right_probabilities":pr[0].tolist()}
a2b=[]
for nrow,srow in zip(a_n,a_s):a2b.append(receiver_pair(nrow["seed"],nrow["observation"],srow["observation"]))
b2a=[receiver_pair(p["seed"],p["b_east_observation"],p["b_west_observation"]) for p in comm["b_to_a_paired_contexts"]]
def summary(rs):return {"n":len(rs),"low_or_left_correct":sum(x.get("low_action",x.get("left_correct"))==True or x.get("low_action")==2 for x in rs),"high_or_right_correct":sum(x.get("high_action")==1 or x.get("right_correct")==True for x in rs),"paired_action_changed":sum(x.get("paired_action_changed",x.get("action_changed",False)) for x in rs)}
candidate=dict(d);candidate.update({"W2":W.tolist(),"b2":b.tolist(),"model_id":"phase10b_seed101002_mask_augmented_output_head_diagnostic","model_version":"phase10b-seed101002-mask-augmented-output-only-v1","selection_rationale":"Balanced original and stage-masked cue plus paired receiver output-head diagnostic; no production validation"})
candidate["metadata"]={**d.get("metadata",{}),"phase10b_integrated_recovery_diagnostic":True,"source_checkpoint_sha256":hashlib.sha256(CK.read_bytes()).hexdigest(),"training_split":split_groups,"training_targets":"balanced cue labels and north/east versus south/west receiver labels"}
params={k:candidate[k] for k in ("input_offset","input_scale","W1","b1","W2","b2","Wv","bv")};candidate["parameters_sha256"]=hashlib.sha256(json.dumps(params,sort_keys=True,separators=(",",":")).encode()).hexdigest()
cp=OUT/"seed101002_mask_augmented_output_head_candidate.model.json";cp.write_text(json.dumps(candidate,indent=2)+"\n")
result={"experiment_id":"phase10b_decision_boundary_seed101002_mask_augmented_head_v1","source_checkpoint_sha256":hashlib.sha256(CK.read_bytes()).hexdigest(),"candidate_checkpoint":str(cp.relative_to(ROOT)),"candidate_checkpoint_sha256":hashlib.sha256(cp.read_bytes()).hexdigest(),"changed_parameters":["W2","b2"],"frozen_parameters":["input_offset","input_scale","W1","b1","Wv","bv"],"training_rows":len(y),"training_steps":2500,"mask_indices":[18,24,30,36,42,55,61,67,73,79,57,59,63,65,69,71,75,77,81,83],"seed_splits":split_groups,"cue_pairs":cue,"cue_summary":{"train":{"n":32,"low_correct":sum(x["low_action"]==2 for x in cue if x["split"]=="train"),"high_correct":sum(x["high_action"]==1 for x in cue if x["split"]=="train"),"flips":sum(x["paired_action_changed"] for x in cue if x["split"]=="train")},"heldout":{"n":32,"low_correct":sum(x["low_action"]==2 for x in cue if x["split"]=="heldout"),"high_correct":sum(x["high_action"]==1 for x in cue if x["split"]=="heldout"),"flips":sum(x["paired_action_changed"] for x in cue if x["split"]=="heldout")}},"A_to_B_pairs":a2b,"B_to_A_pairs":b2a,"A_to_B_summary":{"n":len(a2b),"north_correct":sum(x["left_correct"] for x in a2b),"south_correct":sum(x["right_correct"] for x in a2b),"paired_action_changes":sum(x["action_changed"] for x in a2b)},"B_to_A_summary":{"n":len(b2a),"east_correct":sum(x["left_correct"] for x in b2a),"west_correct":sum(x["right_correct"] for x in b2a),"paired_action_changes":sum(x["action_changed"] for x in b2a)},"loss_trace":trace,"complete_reciprocal_episode_evaluation":False,"training_receiver_rows_are_paired_substrate_observations":True}
rp=OUT/"seed101002_mask_augmented_head_training_and_eval.json";rp.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({k:v for k,v in result.items() if k not in ("cue_pairs","A_to_B_pairs","B_to_A_pairs")},indent=2))

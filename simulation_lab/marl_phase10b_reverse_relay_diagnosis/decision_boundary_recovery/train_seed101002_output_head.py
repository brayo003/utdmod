#!/usr/bin/env python3
"""Fit and evaluate a frozen-trunk output head for seed 101002.

This is an isolated diagnostic. It uses a deterministic context split from the
existing paired cue audit and evaluates saved receiver counterfactuals. It does
not change the Java contract, substrate, or production inference path.
"""
import hashlib, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "simulation_lab/marl_phase10b_reverse_relay_diagnosis"
OUT = BASE / "decision_boundary_recovery"
OUT.mkdir(parents=True, exist_ok=True)
CK = ROOT / "simulation_lab/marl_phase10_reciprocal_substrate/checkpoints/phase10_seed101002_20270101T190520Z/phase10_shared_seed101002_episode060000.model.json"
PAIRS = BASE / "matched_cue_flip_audit/phase10b_matched_cue_flip_raw.json"
COMM = BASE / "feature_group_interference/phase10b_feature_group_matched_validation_raw.json"
doc = json.loads(CK.read_text()); pairs_doc = json.loads(PAIRS.read_text()); comm_doc = json.loads(COMM.read_text())
assert len(pairs_doc["raw_pairs"]) == 64
rows = pairs_doc["raw_pairs"]
train_ids = set(sorted(r["seed"] for r in rows)[:32])
held_ids = set(sorted(r["seed"] for r in rows)[32:])
assert train_ids.isdisjoint(held_ids) and len(train_ids) == len(held_ids) == 32

offset = np.asarray(doc["input_offset"], dtype=np.float64); scale = np.asarray(doc["input_scale"], dtype=np.float64)
W1 = np.asarray(doc["W1"], dtype=np.float64); b1 = np.asarray(doc["b1"], dtype=np.float64)
W = np.asarray(doc["W2"], dtype=np.float64).copy(); b = np.asarray(doc["b2"], dtype=np.float64).copy()
def hidden(obs):
    x = (np.asarray(obs, dtype=np.float64) - offset) * scale
    return np.tanh(x @ W1.T + b1)
def soft(z):
    z = z - z.max(axis=-1, keepdims=True); e = np.exp(np.clip(z, -60, 60)); return e / e.sum(axis=-1, keepdims=True)
train = [(np.asarray(r[k], dtype=np.float64), label) for r in rows if r["seed"] in train_ids
         for k, label in (("low_cue_observation", 2), ("high_cue_observation", 1))]
Ht = np.asarray([hidden(o) for o, _ in train]); y = np.asarray([l for _, l in train], dtype=np.int64)
assert len(y) == 64 and np.bincount(y, minlength=7)[[1, 2]].tolist() == [32, 32]
mw = np.zeros_like(W); vw = np.zeros_like(W); mb = np.zeros_like(b); vb = np.zeros_like(b)
beta1, beta2, lr, eps, l2 = .9, .999, .01, 1e-8, 1e-5
trace = []
for step in range(1, 2501):
    p = soft(Ht @ W.T + b); loss = -np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1)).mean() + .5*l2*np.sum(W*W)
    p[np.arange(len(y)), y] -= 1; p /= len(y); gw = p.T @ Ht + l2*W; gb = p.sum(0)
    mw = beta1*mw + (1-beta1)*gw; vw = beta2*vw + (1-beta2)*gw*gw
    mb = beta1*mb + (1-beta1)*gb; vb = beta2*vb + (1-beta2)*gb*gb
    W -= lr*(mw/(1-beta1**step))/(np.sqrt(vw/(1-beta2**step))+eps)
    b -= lr*(mb/(1-beta1**step))/(np.sqrt(vb/(1-beta2**step))+eps)
    if step in (1, 100, 500, 1000, 1500, 2000, 2500): trace.append({"step":step,"loss":float(loss)})

def infer(obs):
    h = hidden(obs); z = h @ W.T + b; p = soft(z)
    return {"hidden":h,"logits":z,"probabilities":p}
cue = []
for r in rows:
    lo, hi = infer([r["low_cue_observation"]]), infer([r["high_cue_observation"]])
    cue.append({"seed":r["seed"],"split":"train" if r["seed"] in train_ids else "heldout",
       "low_action":int(lo["logits"].argmax()),"high_action":int(hi["logits"].argmax()),
       "low_probabilities":lo["probabilities"][0].tolist(),"high_probabilities":hi["probabilities"][0].tolist(),
       "low_margin_retreat_minus_approach":float(lo["logits"][0,2]-lo["logits"][0,1]),
       "high_margin_approach_minus_retreat":float(hi["logits"][0,1]-hi["logits"][0,2]),
       "paired_action_changed":int(lo["logits"].argmax()) != int(hi["logits"].argmax())})

def eval_comm(pairset, side_a, side_b, action_a, action_b):
    out=[]
    for x in pairset:
        av=x[side_a]; bv=x[side_b]
        if isinstance(av, dict): av=av["observation"]
        if isinstance(bv, dict): bv=bv["observation"]
        left=infer([av]); right=infer([bv])
        al=int(left["logits"].argmax()); ar=int(right["logits"].argmax())
        out.append({"seed":x["seed"],"left_action":al,"right_action":ar,"action_changed":al!=ar,
         "left_correct":al==action_a,"right_correct":ar==action_b,
         "left_probabilities":left["probabilities"][0].tolist(),"right_probabilities":right["probabilities"][0].tolist()})
    return out
fg_raw = json.loads((BASE / "feature_group_interference/phase10b_feature_group_interference_raw.json").read_text())
a_rows = fg_raw["raw_observations"]["heldout_a_to_b_pair_north"]
b_rows = fg_raw["raw_observations"]["heldout_a_to_b_pair_south"]
a2b=[]
for nrow,srow in zip(a_rows,b_rows):
    left=infer([nrow["observation"]]); right=infer([srow["observation"]])
    al=int(left["logits"].argmax()); ar=int(right["logits"].argmax())
    a2b.append({"seed":nrow["seed"],"left_action":al,"right_action":ar,"action_changed":al!=ar,
     "left_correct":al==1,"right_correct":ar==2,"left_probabilities":left["probabilities"][0].tolist(),
     "right_probabilities":right["probabilities"][0].tolist(),"north_provenance":nrow["provenance"],"south_provenance":srow["provenance"]})
b2a=eval_comm(comm_doc["b_to_a_paired_contexts"],"b_east_observation","b_west_observation",1,2)

candidate=dict(doc); candidate["W2"]=W.tolist(); candidate["b2"]=b.tolist()
candidate["model_id"]="phase10b_seed101002_output_head_cue_diagnostic"
candidate["model_version"]="phase10b-seed101002-cue-output-only-v1"
candidate["selection_rationale"]="Isolated output-layer cue diagnostic; no production validation"
candidate["metadata"]={**doc.get("metadata",{}),"phase10b_recovery_candidate":True,
 "source_checkpoint_sha256":hashlib.sha256(CK.read_bytes()).hexdigest(),"training_context_ids":sorted(train_ids),
 "heldout_context_ids":sorted(held_ids),"fit":"balanced paired B_PRIVATE_SEND cue examples; W2/b2 only"}
params={k:candidate[k] for k in ("input_offset","input_scale","W1","b1","W2","b2","Wv","bv")}
candidate["parameters_sha256"]=hashlib.sha256(json.dumps(params,sort_keys=True,separators=(",",":")).encode()).hexdigest()
cp=OUT/"seed101002_output_head_candidate.model.json"; cp.write_text(json.dumps(candidate,indent=2)+"\n")
def aggregate(records, split=None):
    rr=[x for x in records if split is None or x["split"]==split]
    n=len(rr); return {"n_pairs":n,"low_correct":sum(x["low_action"]==2 for x in rr),"high_correct":sum(x["high_action"]==1 for x in rr),
     "cue_flip_action_changed":sum(x["paired_action_changed"] for x in rr),"low_action_counts":{str(i):sum(x["low_action"]==i for x in rr) for i in range(7)},
     "high_action_counts":{str(i):sum(x["high_action"]==i for x in rr) for i in range(7)}}
def comm_summary(rs): return {"n_pairs":len(rs),"left_correct":sum(x["left_correct"] for x in rs),"right_correct":sum(x["right_correct"] for x in rs),"paired_action_changed":sum(x["action_changed"] for x in rs)}
result={"experiment_id":"phase10b_decision_boundary_seed101002_output_only_v1","source_checkpoint":str(CK.relative_to(ROOT)),
 "source_checkpoint_sha256":hashlib.sha256(CK.read_bytes()).hexdigest(),"candidate_checkpoint":str(cp.relative_to(ROOT)),
 "candidate_checkpoint_sha256":hashlib.sha256(cp.read_bytes()).hexdigest(),"changed_parameters":["W2","b2"],
 "frozen_parameters":["input_offset","input_scale","W1","b1","Wv","bv"],"training_steps":2500,
 "training_context_count":32,"heldout_context_count":32,"train_seed_ids":sorted(train_ids),"heldout_seed_ids":sorted(held_ids),
 "cue_train":aggregate(cue,"train"),"cue_heldout":aggregate(cue,"heldout"),"cue_pairs_raw":cue,
 "A_to_B_receiver":comm_summary(a2b),"B_to_A_receiver":comm_summary(b2a),"A_to_B_pairs_raw":a2b,"B_to_A_pairs_raw":b2a,
 "communication_provenance_source_sha256":hashlib.sha256(COMM.read_bytes()).hexdigest(),"a_to_b_source_sha256":hashlib.sha256((BASE / "feature_group_interference/phase10b_feature_group_interference_raw.json").read_bytes()).hexdigest(),"loss_trace":trace,
 "interpretation":"Output-only cue correction measured on held-out paired contexts. Communication observations are paired intervention diagnostics, not complete reciprocal episode acceptance."}
rp=OUT/"seed101002_output_head_training_and_eval.json"; rp.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({k:v for k,v in result.items() if not k.endswith("_raw") and k not in ("cue_pairs_raw","A_to_B_pairs_raw","B_to_A_pairs_raw")},indent=2))

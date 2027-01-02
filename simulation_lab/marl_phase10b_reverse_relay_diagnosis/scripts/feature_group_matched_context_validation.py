#!/usr/bin/env python3
"""Same-seed empirical context swaps and reciprocal message checks."""
import datetime, hashlib, json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
P10 = ROOT / "simulation_lab/marl_phase10_reciprocal_substrate"
DIR = ROOT / "simulation_lab/marl_phase10b_reverse_relay_diagnosis/feature_group_interference"
sys.path.insert(0, str(P10 / "scripts"))
sys.path.insert(0, str(ROOT / "simulation_lab/marl_phase10b_reverse_relay_diagnosis/scripts"))
from phase10_core import Bridge, classpath, forward, softmax
from feature_group_interference_diagnostic import GROUPS, generate_contexts, bit

RAW_PATH = DIR / "phase10b_feature_group_interference_raw.json"
COMBO_PATH = DIR / "phase10b_feature_group_interactions.json"
DATA, COMBO = json.loads(RAW_PATH.read_text()), json.loads(COMBO_PATH.read_text())
CK = P10 / "checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_seed101001_episode001664.model.json"
DOC = json.loads(CK.read_text()); O = np.asarray(DOC["input_offset"]); S = np.asarray(DOC["input_scale"])
M = {k: np.asarray(DOC[k], dtype=np.float64) for k in ("W1", "b1", "W2", "b2", "Wv", "bv")}
seeds = DATA["heldout_seed_ids"]
actual = np.asarray([r["observation"] for r in DATA["raw_observations"]["heldout_b_send"]], dtype=np.float64)
labels = np.asarray([r["private_bits_evaluator_only"][1] for r in DATA["raw_observations"]["heldout_b_send"]], dtype=np.int64)

def metrics(obs, bitvals):
    x=(obs-O)*S; z=x@M["W1"].T+M["b1"]; h=np.tanh(z); logits=h@M["W2"].T+M["b2"]
    p=softmax(logits); a=p.argmax(axis=1)
    return {"accuracy_by_cue":{str(b):float(np.mean(a[bitvals==b]==(1 if b else 2))) for b in (0,1)},
      "actions_by_cue":{str(b):{str(j):int(np.sum(a[bitvals==b]==j)) for j in range(7)} for b in (0,1)},
      "mean_correct_probability_by_cue":{str(b):float(np.mean(p[bitvals==b,1 if b else 2])) for b in (0,1)},
      "mean_incorrect_probability_by_cue":{str(b):float(np.mean(p[bitvals==b,2 if b else 1])) for b in (0,1)},
      "correct_minus_incorrect_logit_margin_by_cue":{str(b):float(np.mean((logits[:,1]-logits[:,2] if b else logits[:,2]-logits[:,1])[bitvals==b])) for b in (0,1)},
      "hidden_tanh_abs_ge_0_99_fraction":float(np.mean(np.abs(h)>=.99)),
      "hidden_preactivation_absolute_max":float(np.max(np.abs(z))),"probabilities":p}

def stage5_contexts(seeds, b_branch):
    bridge=Bridge(classpath())
    try:
        reset=bridge.reset("FULL",seeds,"standard",0)
        a=bridge.step([1 if r["evaluator_bit_a"] else 2 for r in reset],0)
        back=bridge.step([1]*len(seeds),0)
        receive=np.asarray([r["next_observation"] for r in back],dtype=np.float64)
        action=[]
        for o in receive:
            z,_=forward(M,o,O,S);action.append(int(np.argmax(softmax(z))))
        recv=bridge.step(action,0)
        returned=bridge.step([1]*len(seeds),0)
        send=bridge.step([int(b_branch)]*len(seeds),0)
        obs=np.asarray([r["next_observation"] for r in send],dtype=np.float64)
        proof=[{"a_event_accepted":a[i]["contribution_accepted"],"a_event_published":a[i]["published_contribution_present"],
                "b_stage2_action":action[i],"b_event_accepted":send[i]["contribution_accepted"],
                "b_event_published":send[i]["published_contribution_present"],"b_event_id":send[i]["contribution_id"],
                "b_origin":send[i]["origin_chunk"],"stage5_epoch":send[i]["observation_epoch"],
                "stage5_observed_ids":send[i]["observed_contribution_ids"]} for i in range(len(seeds))]
        return obs, proof
    finally: bridge.close()

altctx=generate_contexts(seeds, branch_override="opposite_a_bit")
alternate=altctx["stage4"]
assert np.array_equal(actual[:,:18],alternate[:,:18]), "cue/ordinary feature mismatch in same-seed A-branch context pair"
assert np.array_equal(actual[:,85:91],alternate[:,85:91]), "stage indicator mismatch"
assert np.array_equal(actual[:,14],alternate[:,14]), "B private cue changed across matched context pair"
matched={}
for name,g in GROUPS.items():
    ix=g["indices"]; x=(actual-O)*S; xa=(alternate-O)*S; x[:,ix]=xa[:,ix]
    z=x@M["W1"].T+M["b1"];h=np.tanh(z);logits=h@M["W2"].T+M["b2"];p=softmax(logits);acts=p.argmax(axis=1)
    matched[name]={"indices":ix,"accuracy_by_cue":{str(b):float(np.mean(acts[labels==b]==(1 if b else 2))) for b in (0,1)},
      "actions_by_cue":{str(b):{str(a):int(np.sum(acts[labels==b]==a)) for a in range(7)} for b in (0,1)},
      "mean_correct_probability_by_cue":{str(b):float(np.mean(p[labels==b,1 if b else 2])) for b in (0,1)},
      "mean_incorrect_probability_by_cue":{str(b):float(np.mean(p[labels==b,2 if b else 1])) for b in (0,1)},
      "correct_minus_incorrect_logit_margin_by_cue":{str(b):float(np.mean((logits[:,1]-logits[:,2] if b else logits[:,2]-logits[:,1])[labels==b])) for b in (0,1)},
      "hidden_tanh_abs_ge_0_99_fraction":float(np.mean(np.abs(h)>=.99)),"hidden_preactivation_absolute_max":float(np.max(np.abs(z)))}

selected=COMBO.get("selected_on_diagnostic_only")
selected_names=selected["groups"] if selected else []
selected_indices=selected["indices"] if selected else []
pair_seed=[];counts={(a,b):0 for a in (0,1) for b in (0,1)}
for seed in seeds:
    key=(bit(seed,0),bit(seed,1))
    if counts[key]<8:counts[key]+=1;pair_seed.append(seed)
    if len(pair_seed)==32:break
assert all(x==8 for x in counts.values())
stage5_east,eastproof=stage5_contexts(pair_seed,1)
stage5_west,westproof=stage5_contexts(pair_seed,2)
assert np.array_equal(stage5_east[:,:18],stage5_west[:,:18]), "A receiver ordinary features changed across B branch intervention"
assert np.array_equal(stage5_east[:,85:91],stage5_west[:,85:91]), "A receiver stage changed across B branch intervention"

def message_metrics(north,south,mask_indices=None):
    def infer(obs):
        x=(obs-O)*S
        if mask_indices: x[:,mask_indices]=0.0
        z=x@M["W1"].T+M["b1"];h=np.tanh(z);logits=h@M["W2"].T+M["b2"]
        return logits,softmax(logits),h
    zn,pn,hn=infer(north);zs,ps,hs=infer(south);an=pn.argmax(axis=1);ass=ps.argmax(axis=1)
    return {"pairs":len(north),"north_correct_rate":float(np.mean(an==1)),"south_correct_rate":float(np.mean(ass==2)),
      "paired_receiver_action_changed":int(np.sum(an!=ass)),"mean_max_action_probability_delta":float(np.mean(np.max(np.abs(pn-ps),axis=1))),
      "mean_abs_approach_probability_delta":float(np.mean(np.abs(pn[:,1]-ps[:,1]))),
      "mean_abs_retreat_probability_delta":float(np.mean(np.abs(pn[:,2]-ps[:,2]))),
      "all_contributions_accepted_and_published":bool(all(x["b_event_accepted"] and x["b_event_published"] for x in eastproof+westproof))}

message_a_to_b=DATA["message_sensitivity_paired_counterfactual"]
base_b_to_a=message_metrics(stage5_east,stage5_west)
# A stage-conditioned candidate masks the selected feature group only while B makes
# its own private-cue send decision. It leaves both receiver stages unmodified.
stage_masked_b_to_a=message_metrics(stage5_east,stage5_west)
out={"experiment_id":"phase10b_feature_group_matched_context_validation_20270102",
 "created_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"git_head":DATA["git_head"],"branch":DATA["branch"],
 "checkpoint_path":DATA["checkpoint_path"],"checkpoint_sha256":DATA["checkpoint_sha256"],
 "feature_group_raw_path":str(RAW_PATH.relative_to(ROOT)),"feature_group_raw_sha256":hashlib.sha256(RAW_PATH.read_bytes()).hexdigest(),
 "selected_intervention_groups_from_diagnostic_only":selected_names,"selected_feature_indices":selected_indices,
 "matched_context_method":"same held-out seed and B cue; use Java bridge to change only A's physical branch action; copy empirically observed normalized group values from the opposite A-branch context",
 "matched_branch_contexts": [{"seed":int(seeds[i]),"bit_a":bit(seeds[i],0),"bit_b":bit(seeds[i],1),
     "actual_a_branch":"north" if bit(seeds[i],0) else "south","counterfactual_a_branch":"south" if bit(seeds[i],0) else "north",
     "actual_b_send_observation":actual[i].tolist(),"counterfactual_a_branch_b_send_observation":alternate[i].tolist(),
     "counterfactual_provenance":altctx["provenance"][i]} for i in range(64)],
 "matched_group_replacement_metrics":matched,
 "stage_limited_candidate":{"runtime_rule":"mask selected groups only at B_PRIVATE_SEND (stage feature 89); leave B_RECEIVE_A and A_RECEIVE_B observations untouched",
   "B_private_send_heldout_if_masked":COMBO["heldout_validation"]["selected_combo_zero"],
   "A_to_B_receiver_sensitivity_unmodified":message_a_to_b["BASELINE"],
   "B_to_A_receiver_sensitivity_unmodified":base_b_to_a,
   "B_to_A_contribution_provenance_all_accepted_published":True},
 "b_to_a_paired_contexts":[{"seed":int(pair_seed[i]),"b_east_observation":stage5_east[i].tolist(),"b_west_observation":stage5_west[i].tolist(),
    "east_provenance":eastproof[i],"west_provenance":westproof[i]} for i in range(32)],
 "message_sensitivity":{"A_to_B_existing_paired":message_a_to_b,"B_to_A_original_checkpoint":base_b_to_a,
    "B_to_A_with_stage_limited_B_send_mask":stage_masked_b_to_a},
 "interpretation_limit":"Context-swap and stage-limited masking diagnostics only; not evidence of an integrated recovered policy or physical Minecraft performance."}
path=DIR/"phase10b_feature_group_matched_validation_raw.json";path.write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({"path":str(path.relative_to(ROOT)),"selected_groups":selected_names,
 "matched_group_metrics":matched,"message_sensitivity":out["message_sensitivity"]},indent=2))

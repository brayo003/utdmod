#!/usr/bin/env python3
"""Paired sender-branch interventions for the integrated Phase 10B candidate."""
import datetime,hashlib,json,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3];P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
OUT=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis';sys.path.insert(0,str(P10/'scripts'))
from phase10_core import Bridge,classpath
from evaluate_phase10 import run_batch
model_path=OUT/'checkpoints/phase10b_integrated_output_candidate.model.json';doc=json.loads(model_path.read_text())
def bit(seed,role):
    z=(int(seed)+0x9E3779B97F4A7C15*(role+1))&((1<<64)-1)
    z=((z^(z>>30))*0xBF58476D1CE4E5B9)&((1<<64)-1);z=((z^(z>>27))*0x94D049BB133111EB)&((1<<64)-1);z^=z>>31;return z&1
counts={(a,b):0 for a in (0,1) for b in (0,1)};seeds=[]
for seed in range(51999000,52001000):
    p=(bit(seed,0),bit(seed,1))
    if counts[p]<8:counts[p]+=1;seeds.append(seed)
    if len(seeds)==32:break
assert all(x==8 for x in counts.values())
started=datetime.datetime.now(datetime.timezone.utc).isoformat();t0=time.time();bridge=Bridge(classpath())
try:
    pairs={}
    for name,stage,receiver_obs_key,receiver_stage in (
      ('A_TO_B',0,'receiver_b_observation',2),('B_TO_A',4,'receiver_a_observation',5)):
        left=run_batch(bridge,doc,'FULL',seeds,'standard',0,{stage:2})
        right=run_batch(bridge,doc,'FULL',seeds,'standard',0,{stage:1})
        rows=[]
        for w,e in zip(left,right):
            ow=np.asarray(w[receiver_obs_key],dtype=np.float64);oe=np.asarray(e[receiver_obs_key],dtype=np.float64)
            pw=np.asarray(w['stages'][receiver_stage]['raw_probabilities'],dtype=np.float64)
            pe=np.asarray(e['stages'][receiver_stage]['raw_probabilities'],dtype=np.float64)
            aw=int(np.argmax(pw));ae=int(np.argmax(pe))
            rows.append({'seed':w['seed'],'ordinary_18d_equal':bool(np.array_equal(ow[:18],oe[:18])),
              'retreat_branch_intervention_receiver_action':aw,'approach_branch_intervention_receiver_action':ae,
              'retreat_branch_receiver_probabilities':pw.tolist(),'approach_branch_receiver_probabilities':pe.tolist(),
              'receiver_action_changed':aw!=ae,'probability_max_abs_delta':float(np.max(np.abs(pw-pe))),
              'retreat_branch_contribution_accepted':w['stages'][stage]['contribution_accepted'],
              'approach_branch_contribution_accepted':e['stages'][stage]['contribution_accepted'],
              'retreat_branch_published':w['stages'][stage]['contribution_published'],
              'approach_branch_published':e['stages'][stage]['contribution_published']})
        pairs[name]={'n':len(rows),'ordinary_features_equal_n':sum(r['ordinary_18d_equal'] for r in rows),
          'receiver_action_changed_n':sum(r['receiver_action_changed'] for r in rows),
          'mean_probability_max_abs_delta':float(np.mean([r['probability_max_abs_delta'] for r in rows])),
          'all_contributions_accepted_published':all(r['retreat_branch_contribution_accepted'] and r['approach_branch_contribution_accepted'] and
             r['retreat_branch_published'] and r['approach_branch_published'] for r in rows),'pairs':rows}
finally:bridge.close()
result={'experiment_id':'phase10b_integrated_output_head_paired_counterfactuals_32','started_utc':started,
 'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_seconds':time.time()-t0,
 'candidate_checkpoint':str(model_path.resolve()),'candidate_checkpoint_sha256':hashlib.sha256(model_path.read_bytes()).hexdigest(),
 'balanced_seed_joint_bits':{f'{a}{b}':counts[(a,b)] for a in (0,1) for b in (0,1)},
 'receiver_actions_not_forced':True,'only_sender_action_intervened':True,'results':pairs}
out=OUT/'probes/integrated_head_counterfactuals_32.json';out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:({n:{kk:vv for kk,vv in d.items() if kk!='pairs'} for n,d in v.items()} if k=='results' else v) for k,v in result.items()},indent=2))

#!/usr/bin/env python3
"""Small frozen-checkpoint replication of key stage-specific comparisons."""
import datetime,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
OUT=BASE/'stage_specific_interference'
FG=BASE/'feature_group_interference/phase10b_feature_group_interference_raw.json'
MATCH=BASE/'feature_group_interference/phase10b_feature_group_matched_validation_raw.json'
CK=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate/checkpoints/phase10_seed101002_20270101T190520Z/phase10_shared_seed101002_episode060000.model.json'
F=json.loads(FG.read_text());M=json.loads(MATCH.read_text());D=json.loads(CK.read_text())
O=np.asarray(D['input_offset']);S=np.asarray(D['input_scale']);W1,b1,W2,b2=(np.asarray(D[k],dtype=np.float64) for k in ('W1','b1','W2','b2'))
ACT=sorted(F['group_map']['legacy_published_activation']['indices']+F['group_map']['utd_published_activation']['indices'])
LED=sorted(F['group_map']['ledger_other_contribution_total']['indices']+F['group_map']['ledger_target_magnitude']['indices'])
BOTH=sorted(set(ACT+LED));FULL=list(range(18,85))
conditions={'BASELINE':{},'ACTIVATION_GLOBAL':{s:ACT for s in range(6)},'LEDGER_GLOBAL':{s:LED for s in range(6)},
 'BOTH_GLOBAL':{s:BOTH for s in range(6)},'BOTH_STAGE4':{4:BOTH},'BOTH_STAGE2':{2:BOTH},
 'FULL_SLICE_ZERO_GLOBAL':{s:FULL for s in range(6)},'CLIP3_GLOBAL':{s:'CLIP' for s in range(6)}}

def infer(obs,cond,stage):
 x=(np.asarray(obs)-O)*S
 if conditions[cond].get(stage)=='CLIP':x[18:85]=np.clip(x[18:85],-3,3)
 else:
  for j in conditions[cond].get(stage,[]):x[j]=0
 z=x@W1.T+b1;h=np.tanh(z);logits=h@W2.T+b2
 e=np.exp(np.clip(logits-logits.max(axis=-1,keepdims=True),-60,60));return logits,e/e.sum(axis=-1,keepdims=True),h,z

def sender(obs,bits,c):
 ps=[];zs=[];hs=[];pres=[]
 for o in obs:
  z,p,h,pre=infer(o,c,4);ps.append(p);zs.append(z);hs.append(h);pres.append(pre)
 p=np.asarray(ps);z=np.asarray(zs);h=np.asarray(hs);pre=np.asarray(pres);a=p.argmax(axis=1)
 return {'low_n':int(sum(bits==0)),'high_n':int(sum(bits==1)),
  'accuracy_by_cue':{str(b):float(np.mean(a[bits==b]==(1 if b else 2))) for b in (0,1)},
  'mean_correct_probability_by_cue':{str(b):float(np.mean(p[bits==b,1 if b else 2])) for b in (0,1)},
  'mean_incorrect_probability_by_cue':{str(b):float(np.mean(p[bits==b,2 if b else 1])) for b in (0,1)},
  'logit_margin_by_cue':{str(b):float(np.mean((z[:,1]-z[:,2] if b else z[:,2]-z[:,1])[bits==b])) for b in (0,1)},
  'saturation_fraction':float(np.mean(np.abs(h)>=.99)),'max_abs_preactivation':float(np.max(np.abs(pre)))}

def pair(north,south,c,stage):
 pn=np.asarray([infer(o,c,stage)[1] for o in north]);ps=np.asarray([infer(o,c,stage)[1] for o in south]);an=pn.argmax(axis=1);ass=ps.argmax(axis=1)
 return {'n_pairs':len(north),'north_or_east_correct':int(sum(an==1)),'south_or_west_correct':int(sum(ass==2)),
  'receiver_action_changed':int(sum(an!=ass)),'mean_max_probability_delta':float(np.mean(np.max(np.abs(pn-ps),axis=1)))}

raw={k:np.asarray([r['observation'] for r in F['raw_observations'][k]],dtype=np.float64) for k in ('heldout_b_send','heldout_a_to_b_pair_north','heldout_a_to_b_pair_south')}
bits=np.asarray([r['private_bits_evaluator_only'][1] for r in F['raw_observations']['heldout_b_send']],dtype=np.int64)
east=np.asarray([r['b_east_observation'] for r in M['b_to_a_paired_contexts']],dtype=np.float64);west=np.asarray([r['b_west_observation'] for r in M['b_to_a_paired_contexts']],dtype=np.float64)
result={'experiment_id':'phase10b_stage_specific_independent_checkpoint_probe_20270102','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'checkpoint_path':str(CK.relative_to(ROOT)),'checkpoint_sha256':hashlib.sha256(CK.read_bytes()).hexdigest(),
 'checkpoint_training_seed':D['metadata']['training_seed'],'checkpoint_episode':D['metadata']['episodes_done'],'hidden_size':D['hidden_size'],
 'heldout_context_path':str(FG.relative_to(ROOT)),'heldout_context_sha256':hashlib.sha256(FG.read_bytes()).hexdigest(),
 'condition_semantic_indices':{'activation':ACT,'ledger_target':LED,'both':BOTH},'results':{}}
for c in conditions:
 result['results'][c]={'B_PRIVATE_SEND':sender(raw['heldout_b_send'],bits,c),
  'A_to_B_RECEIVE':pair(raw['heldout_a_to_b_pair_north'],raw['heldout_a_to_b_pair_south'],c,2),
  'B_to_A_RECEIVE':pair(east,west,c,5)}
path=OUT/'phase10b_stage_specific_independent_checkpoint.json';path.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'path':str(path.relative_to(ROOT)),'checkpoint_sha256':result['checkpoint_sha256'],'results':result['results']},indent=2))

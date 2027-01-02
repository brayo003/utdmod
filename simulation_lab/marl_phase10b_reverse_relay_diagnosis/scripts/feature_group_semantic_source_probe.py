#!/usr/bin/env python3
"""Test source-semantic feature groups that have duplicated contract encodings."""
import datetime,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
DIR=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis/feature_group_interference'
RAW=DIR/'phase10b_feature_group_interference_raw.json'
MATCH=DIR/'phase10b_feature_group_matched_validation_raw.json'
DATA=json.loads(RAW.read_text());MD=json.loads(MATCH.read_text())
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
CK=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_seed101001_episode001664.model.json'
D=json.loads(CK.read_text());O=np.asarray(D['input_offset']);S=np.asarray(D['input_scale'])
W1,b1,W2,b2=(np.asarray(D[k],dtype=np.float64) for k in ('W1','b1','W2','b2'))
semantic={
 'published_activation_source_both_contract_encodings':sorted(DATA['group_map']['legacy_published_activation']['indices']+DATA['group_map']['utd_published_activation']['indices']),
 'target_information_source_both_ledger_encodings':sorted(DATA['group_map']['ledger_other_contribution_total']['indices']+DATA['group_map']['ledger_target_magnitude']['indices'])}

def metric(obs,bits,mask=None):
 x=(obs-O)*S
 if mask is not None:x[:,mask]=0
 z=x@W1.T+b1;h=np.tanh(z);logits=h@W2.T+b2
 e=np.exp(np.clip(logits-logits.max(axis=1,keepdims=True),-60,60));p=e/e.sum(axis=1,keepdims=True);a=p.argmax(axis=1)
 return {'accuracy_by_cue':{str(b):float(np.mean(a[bits==b]==(1 if b else 2))) for b in (0,1)},
  'action_counts_by_cue':{str(b):{str(i):int(np.sum(a[bits==b]==i)) for i in range(7)} for b in (0,1)},
  'mean_correct_probability_by_cue':{str(b):float(np.mean(p[bits==b,1 if b else 2])) for b in (0,1)},
  'mean_incorrect_probability_by_cue':{str(b):float(np.mean(p[bits==b,2 if b else 1])) for b in (0,1)},
  'correct_minus_incorrect_logit_margin_by_cue':{str(b):float(np.mean((logits[:,1]-logits[:,2] if b else logits[:,2]-logits[:,1])[bits==b])) for b in (0,1)},
  'hidden_tanh_abs_ge_0_99_fraction':float(np.mean(np.abs(h)>=.99)),
  'hidden_preactivation_absolute_max':float(np.max(np.abs(z)))}

def rows(name):
 r=DATA['raw_observations'][name];return np.asarray([x['observation'] for x in r],dtype=np.float64),np.asarray([x['private_bits_evaluator_only'][1] for x in r],dtype=np.int64)

result={'experiment_id':'phase10b_feature_group_semantic_source_probe_20270102',
 'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'checkpoint_path':str(CK.relative_to(ROOT)),
 'checkpoint_sha256':hashlib.sha256(CK.read_bytes()).hexdigest(),
 'raw_context_sha256':hashlib.sha256(RAW.read_bytes()).hexdigest(),
 'semantic_groups':semantic,
 'reason_for_grouping':'Phase9ObservationAdapter copies the same published SubstrateState activation into both the preserved Phase1 slice and the Phase9 channel block. With only TARGET_INFORMATION events in the relay episodes, other_contribution_total and target_magnitude encode the same ledger magnitudes. Single-copy ablations leave a duplicate copy available.',
 'splits':{},'a_to_b_message_sensitivity':{},'same_seed_empirical_context_swap':{}}
for split,key in [('diagnostic','diagnostic'),('heldout','heldout_b_send')]:
 obs,bits=rows(key);m={'baseline':metric(obs,bits),'full_slice_zero':metric(obs,bits,list(range(18,85))),'full_slice_clip_3':None}
 x=(obs-O)*S;x[:,18:85]=np.clip(x[:,18:85],-3,3);z=x@W1.T+b1;h=np.tanh(z);log=h@W2.T+b2;e=np.exp(np.clip(log-log.max(axis=1,keepdims=True),-60,60));p=e/e.sum(axis=1,keepdims=True);a=p.argmax(axis=1)
 m['full_slice_clip_3']={'accuracy_by_cue':{str(b):float(np.mean(a[bits==b]==(1 if b else 2))) for b in (0,1)},'hidden_tanh_abs_ge_0_99_fraction':float(np.mean(np.abs(h)>=.99)),'hidden_preactivation_absolute_max':float(np.max(np.abs(z)))}
 for n,ix in semantic.items():m[n]=metric(obs,bits,ix)
 m['both_semantic_groups_zero']=metric(obs,bits,sorted(sum((v for v in semantic.values()),[])))
 result['splits'][split]=m

# A->B paired receiver records, intervention applied at B_RECEIVE_A.
north=np.asarray([x['observation'] for x in DATA['raw_observations']['heldout_a_to_b_pair_north']],dtype=np.float64)
south=np.asarray([x['observation'] for x in DATA['raw_observations']['heldout_a_to_b_pair_south']],dtype=np.float64)
assert np.array_equal(north[:,:18],south[:,:18]) and np.array_equal(north[:,85:91],south[:,85:91])
for label,mask in [('baseline',None),*semantic.items(),('both_semantic_groups_zero',sorted(sum((v for v in semantic.values()),[])))]:
 def pp(obs):
  x=(obs-O)*S
  if mask is not None:x[:,mask]=0
  z=x@W1.T+b1;h=np.tanh(z);logits=h@W2.T+b2
  e=np.exp(np.clip(logits-logits.max(axis=1,keepdims=True),-60,60));return e/e.sum(axis=1,keepdims=True)
 pn,ps=pp(north),pp(south);an,ass=pn.argmax(axis=1),ps.argmax(axis=1)
 result['a_to_b_message_sensitivity'][label]={'paired_count':len(north),'receiver_ordinary_features_equal':True,'receiver_stage_features_equal':True,
  'north_correct_rate':float(np.mean(an==1)),'south_correct_rate':float(np.mean(ass==2)),
  'paired_receiver_action_changed':int(np.sum(an!=ass)),
  'mean_max_probability_delta':float(np.mean(np.max(np.abs(pn-ps),axis=1))),
  'mean_abs_approach_probability_delta':float(np.mean(np.abs(pn[:,1]-ps[:,1]))),
  'mean_abs_retreat_probability_delta':float(np.mean(np.abs(pn[:,2]-ps[:,2])))}

# Same-seed alternative-A-branch substitutions for the two semantic-source groups.
actual=np.asarray([x['actual_b_send_observation'] for x in MD['matched_branch_contexts']],dtype=np.float64)
alt=np.asarray([x['counterfactual_a_branch_b_send_observation'] for x in MD['matched_branch_contexts']],dtype=np.float64)
bits=np.asarray([x['bit_b'] for x in MD['matched_branch_contexts']],dtype=np.int64)
for name,ix in semantic.items():
 x=(actual-O)*S;xa=(alt-O)*S;x[:,ix]=xa[:,ix]
 z=x@W1.T+b1;h=np.tanh(z);logits=h@W2.T+b2;e=np.exp(np.clip(logits-logits.max(axis=1,keepdims=True),-60,60));p=e/e.sum(axis=1,keepdims=True);a=p.argmax(axis=1)
 result['same_seed_empirical_context_swap'][name]={'accuracy_by_cue':{str(b):float(np.mean(a[bits==b]==(1 if b else 2))) for b in (0,1)},
  'actions_by_cue':{str(b):{str(i):int(np.sum(a[bits==b]==i)) for i in range(7)} for b in (0,1)},
  'correct_minus_incorrect_logit_margin_by_cue':{str(b):float(np.mean((logits[:,1]-logits[:,2] if b else logits[:,2]-logits[:,1])[bits==b])) for b in (0,1)},
  'hidden_tanh_abs_ge_0_99_fraction':float(np.mean(np.abs(h)>=.99))}
path=DIR/'phase10b_feature_group_semantic_source_probe.json';path.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'path':str(path.relative_to(ROOT)),'splits':{k:{name:v['accuracy_by_cue'] for name,v in x.items() if isinstance(v,dict) and 'accuracy_by_cue' in v} for k,x in result['splits'].items()},'a_to_b':result['a_to_b_message_sensitivity']},indent=2))

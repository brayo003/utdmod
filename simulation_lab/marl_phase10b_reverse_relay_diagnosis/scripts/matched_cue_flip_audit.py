#!/usr/bin/env python3
"""Read-only matched cue-flip and communication audit for two saved policies."""
import datetime,hashlib,json,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
SRC=BASE/'feature_group_interference/phase10b_feature_group_interference_raw.json'
PREV=BASE/'stage_specific_interference/phase10b_stage_specific_interference_raw.json'
PREV_SUM=BASE/'stage_specific_interference/phase10b_stage_specific_interference_summary.json'
PREV_CUE=BASE/'stage_specific_interference/phase10b_stage_specific_cue_flip_probe.json'
PAIR_PATH=BASE/'feature_group_interference/phase10b_feature_group_matched_validation_raw.json'
OUT=BASE/'matched_cue_flip_audit';OUT.mkdir(parents=True,exist_ok=True)
SRC_DOC=json.loads(SRC.read_text());P=json.loads(PREV.read_text());PS=json.loads(PREV_SUM.read_text());PC=json.loads(PREV_CUE.read_text());PAIR=json.loads(PAIR_PATH.read_text())
CKS={
 'seed101001_episode1664':ROOT/'simulation_lab/marl_phase10_reciprocal_substrate/checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_seed101001_episode001664.model.json',
 'seed101002_episode60000':ROOT/'simulation_lab/marl_phase10_reciprocal_substrate/checkpoints/phase10_seed101002_20270101T190520Z/phase10_shared_seed101002_episode060000.model.json'}
ACT=sorted(SRC_DOC['group_map']['legacy_published_activation']['indices']+SRC_DOC['group_map']['utd_published_activation']['indices'])
LED=sorted(SRC_DOC['group_map']['ledger_other_contribution_total']['indices']+SRC_DOC['group_map']['ledger_target_magnitude']['indices'])
BOTH=sorted(set(ACT+LED))
CONDITIONS={'unmodified':None,'activation_mask_B_PRIVATE_SEND':ACT,
 'ledger_mask_B_PRIVATE_SEND':LED,'both_sources_mask_B_PRIVATE_SEND':BOTH,
 'activation_sources_global_reference':ACT,'target_ledger_global_reference':LED,
 'both_sources_global_reference':BOTH}
GLOBAL_CONDITIONS={'activation_sources_global_reference','target_ledger_global_reference','both_sources_global_reference'}
Z=1.959963984540054

def wilson(k,n):
 if n==0:return [None,None]
 p=k/n;den=1+Z*Z/n;center=(p+Z*Z/(2*n))/den;half=Z*math.sqrt(p*(1-p)/n+Z*Z/(4*n*n))/den
 return [center-half,center+half]

def boot_ci(vals,seed):
 a=np.asarray(vals,dtype=np.float64);rng=np.random.default_rng(seed)
 if len(a)==0:return [None,None]
 draws=rng.choice(a,(20000,len(a)),replace=True).mean(axis=1)
 return [float(np.quantile(draws,.025)),float(np.quantile(draws,.975))]

def load_model(path):
 doc=json.loads(path.read_text());
 return {'doc':doc,'offset':np.asarray(doc['input_offset'],dtype=np.float64),
  'scale':np.asarray(doc['input_scale'],dtype=np.float64),
  'W1':np.asarray(doc['W1'],dtype=np.float64),'b1':np.asarray(doc['b1'],dtype=np.float64),
  'W2':np.asarray(doc['W2'],dtype=np.float64),'b2':np.asarray(doc['b2'],dtype=np.float64)}

def infer(m,obs,mask=None,global_mask=False):
 x=np.asarray(obs,dtype=np.float64)
 if x.ndim==1:x=x.reshape(1,-1)
 x=(x-m['offset'])*m['scale']
 if mask is not None:x[:,mask]=0.0
 pre=x@m['W1'].T+m['b1'];h=np.tanh(pre);logits=h@m['W2'].T+m['b2']
 shifted=logits-logits.max(axis=1,keepdims=True);e=np.exp(np.clip(shifted,-60,60));p=e/e.sum(axis=1,keepdims=True)
 return {'normalized':x,'preactivation':pre,'hidden':h,'logits':logits,'probabilities':p}

def pair_summary(low,high):
 lo=np.stack([x['probabilities'][0] for x in low]);hi=np.stack([x['probabilities'][0] for x in high])
 zl=np.stack([x['logits'][0] for x in low]);zh=np.stack([x['logits'][0] for x in high])
 hl=np.stack([x['hidden'][0] for x in low]);hh=np.stack([x['hidden'][0] for x in high])
 al=lo.argmax(1);ah=hi.argmax(1);mlo=zl[:,2]-zl[:,1];mhi=zh[:,1]-zh[:,2]
 dapp=hi[:,1]-lo[:,1];dret=hi[:,2]-lo[:,2];dm=(zh[:,1]-zh[:,2])-(zl[:,1]-zl[:,2])
 dlogit=zh-zl;dh=hh-hl
 norms=np.linalg.norm(dh,axis=1);base_norm=np.linalg.norm(hl,axis=1)+1e-12
 cosine=np.sum(hl*hh,axis=1)/(np.linalg.norm(hl,axis=1)*np.linalg.norm(hh,axis=1)+1e-12)
 n=len(al);lowok=al==2;highok=ah==1;changed=al!=ah
 transition=np.zeros((7,7),dtype=np.int64)
 for before,after in zip(al,ah):transition[int(before),int(after)]+=1
 return {'n_context_pairs':n,'lowcue_retreat_correct':int(lowok.sum()),'highcue_approach_correct':int(highok.sum()),
  'selected_action_counts':{'lowcue':np.bincount(al,minlength=7).tolist(),'highcue':np.bincount(ah,minlength=7).tolist()},
  'low_to_high_selected_action_transition_counts':transition.tolist(),
  'lowcue_accuracy_95pct_wilson':wilson(int(lowok.sum()),n),'highcue_accuracy_95pct_wilson':wilson(int(highok.sum()),n),
  'selected_action_changed_on_cue_flip':int(changed.sum()),'cue_flip_action_change_95pct_wilson':wilson(int(changed.sum()),n),
  'mean_probabilities_lowcue':lo.mean(0).tolist(),'mean_probabilities_highcue':hi.mean(0).tolist(),
  'mean_correct_probability':{'low':float(np.mean(lo[:,2])),'high':float(np.mean(hi[:,1]))},
  'mean_incorrect_probability':{'low':float(np.mean(lo[:,1])),'high':float(np.mean(hi[:,2]))},
  'paired_correct_probability_delta':{'high_approach_minus_low_approach':{'mean':float(np.mean(hi[:,1]-lo[:,1])),'bootstrap95':boot_ci(hi[:,1]-lo[:,1],111)},
    'low_retreat_minus_high_retreat':{'mean':float(np.mean(lo[:,2]-hi[:,2])),'bootstrap95':boot_ci(lo[:,2]-hi[:,2],112)}},
  'mean_logit_margin_correct_minus_incorrect':{'low_retreat_minus_approach':float(mlo.mean()),'high_approach_minus_retreat':float(mhi.mean())},
  'paired_probability_delta_high_minus_low':{'approach':{'mean':float(dapp.mean()),'bootstrap95':boot_ci(dapp,107)},
     'retreat':{'mean':float(dret.mean()),'bootstrap95':boot_ci(dret,108)},
     'each_action':dlogit.mean(0).tolist()},
  'paired_logit_margin_delta_high_minus_low':{'mean':float(dm.mean()),'bootstrap95':boot_ci(dm,109),
    'positive_contexts':int(np.sum(dm>0)),'positive_context_rate_95pct_wilson':wilson(int(np.sum(dm>0)),n)},
  'paired_approach_probability_delta_positive_contexts':int(np.sum(dapp>0)),
  'paired_approach_delta_positive_rate_95pct_wilson':wilson(int(np.sum(dapp>0)),n),
  'hidden_representation':{'mean_hidden_l2_low':float(np.mean(np.linalg.norm(hl,axis=1))),
    'mean_hidden_l2_high':float(np.mean(np.linalg.norm(hh,axis=1))),
    'mean_low_high_hidden_delta_l2':float(norms.mean()),'hidden_delta_l2_bootstrap95':boot_ci(norms,110),
    'mean_low_high_hidden_cosine':float(cosine.mean()),
    'mean_abs_activation_low_high':[float(np.mean(np.abs(hl))),float(np.mean(np.abs(hh)))],
    'saturation_fraction_low_high':[float(np.mean(np.abs(hl)>=.99)),float(np.mean(np.abs(hh)>=.99))],
  'max_abs_preactivation_low_high':[float(max(np.max(np.abs(x['preactivation'])) for x in low)),float(max(np.max(np.abs(x['preactivation'])) for x in high))]}}

def evaluate_receivers(m,condition):
 mask=CONDITIONS[condition]
 if condition=='both_sources_global_reference':
  # global and B-send-only are identical on stage-4 cue pairs, but global applies
  # the same source mask to receiver observations for communication tests.
  sender_mask=BOTH
 else:sender_mask=mask
 observations=SRC_DOC['raw_observations']['heldout_b_send']
 lowobs=[];highobs=[]
 for r in observations:
  o=np.asarray(r['observation'],dtype=np.float64)
  lo=o.copy();hi=o.copy();lo[14]=.2;hi[14]=.9
  lowobs.append(infer(m,lo,sender_mask));highobs.append(infer(m,hi,sender_mask))
 return pair_summary(lowobs,highobs)

def receiver_condition(m,which,stage,north,south):
 mask=CONDITIONS[which]
 if which not in GLOBAL_CONDITIONS:
  mask=None # stage 4 only; no mask is applied to receiver stages
 pn=np.stack([infer(m,o,mask)['probabilities'][0] for o in north]);ps=np.stack([infer(m,o,mask)['probabilities'][0] for o in south])
 an,ass=pn.argmax(1),ps.argmax(1)
 return {'n_pairs':len(north),'north_or_east_correct':int(np.sum(an==1)),'south_or_west_correct':int(np.sum(ass==2)),
   'paired_action_changes':int(np.sum(an!=ass)),
   'action_change_wilson95':wilson(int(np.sum(an!=ass)),len(an)),
   'mean_action_probabilities_north_or_east':pn.mean(0).tolist(),'mean_action_probabilities_south_or_west':ps.mean(0).tolist(),
   'mean_max_probability_delta':float(np.mean(np.max(np.abs(pn-ps),axis=1))),
   'mean_max_probability_delta_bootstrap95':boot_ci(np.max(np.abs(pn-ps),axis=1),313+stage)}

def main():
 start=datetime.datetime.now(datetime.timezone.utc).isoformat()
 contexts=SRC_DOC['raw_observations']['heldout_b_send'];seeds=[int(x['seed']) for x in contexts]
 assert len(contexts)==64 and len(set(seeds))==64
 assert sum(x['private_bits_evaluator_only'][1]==0 for x in contexts)==32
 assert sum(x['private_bits_evaluator_only'][1]==1 for x in contexts)==32
 pair_specs=[]
 ep_by_seed={int(r['seed']):r for r in P['raw_episode_records']['E_BOTH_B_PRIVATE_SEND_ONLY']}
 for i,r in enumerate(contexts):
  base=np.asarray(r['observation'],dtype=np.float64);lo=base.copy();hi=base.copy();lo[14]=.2;hi[14]=.9
  assert np.array_equal(np.delete(lo,14),np.delete(hi,14))
  assert lo[89]==hi[89]==1.0 and sum(lo[85:91])==1.0
  prov=r['provenance'];ep=ep_by_seed[int(r['seed'])]
  assert prov['a_send_accepted'] and prov['a_send_published']
  assert int(prov['a_id']) in prov['stage2_observed_ids']
  pair_specs.append({'context_id':f"b-send-{r['seed']}",'seed':int(r['seed']),
   'private_bits_evaluator_only':r['private_bits_evaluator_only'],'agent_a_uuid':ep['agent_a_uuid'],'agent_b_uuid':ep['agent_b_uuid'],
   'observation_schema':'utd-minecraft-skeleton-phase10-reciprocal-obs-v1','stage_id':4,'stage_feature_index':89,
   'low_cue_value':.2,'high_cue_value':.9,'changed_feature_indices':[14],
   'all_other_features_equal':True,'source_observation':base.tolist(),'low_cue_observation':lo.tolist(),'high_cue_observation':hi.tolist(),
   'publication_provenance':{'a_contribution_id':prov['a_id'],'a_origin_chunk':prov['a_origin'],
     'a_contributor_uuid':ep['agent_a_uuid'],'accepted':prov['a_send_accepted'],'published':prov['a_send_published'],
     'published_epoch_before_b_send':prov['b_receive_published_epoch'],'b_send_observation_epoch':prov['stage4_observation_epoch'],
     'receiver_observed_contribution_ids':prov['stage2_observed_ids']}})
 a2bn=np.asarray([r['observation'] for r in SRC_DOC['raw_observations']['heldout_a_to_b_pair_north']],dtype=np.float64)
 a2bs=np.asarray([r['observation'] for r in SRC_DOC['raw_observations']['heldout_a_to_b_pair_south']],dtype=np.float64)
 b2ae=np.asarray([r['b_east_observation'] for r in PAIR['b_to_a_paired_contexts']],dtype=np.float64)
 b2aw=np.asarray([r['b_west_observation'] for r in PAIR['b_to_a_paired_contexts']],dtype=np.float64)
 result={'experiment_id':'phase10b_matched_cue_flip_audit_20270102','created_utc':start,
  'branch':P['branch'],'git_head':P['git_head'],'checkpoint_files':{},
  'input_artifact_hashes':{'stage_specific_report':hashlib.sha256((BASE/'reports/PHASE10B_STAGE_SPECIFIC_INTERFERENCE.md').read_bytes()).hexdigest(),
   'stage_specific_raw':hashlib.sha256(PREV.read_bytes()).hexdigest(),'stage_specific_summary':hashlib.sha256(PREV_SUM.read_bytes()).hexdigest(),
   'stage_specific_cue_probe':hashlib.sha256(PREV_CUE.read_bytes()).hexdigest(),'heldout_feature_contexts':hashlib.sha256(SRC.read_bytes()).hexdigest(),
   'receiver_pair_contexts':hashlib.sha256(PAIR_PATH.read_bytes()).hexdigest()},
  'heldout_contexts':{'count':64,'actual_private_bit_counts':{'0':32,'1':32},'joint_bit_counts':{f'{a}{b}':sum(r['private_bits_evaluator_only']==[a,b] for r in contexts) for a in (0,1) for b in (0,1)},
   'seed_ids':seeds,'pairing_rule':'For each exact held-out B_PRIVATE_SEND observation, copy it twice and change only feature 14: 0.20 versus 0.90. No observations are joined across episodes.'},
  'semantic_source_indices':{'published_activation':ACT,'target_information_ledger':LED,'both':BOTH},
  'conditions':{'unmodified':'no mask','activation_mask_B_PRIVATE_SEND':'mask all activation duplicate indices at stage 4 only',
   'ledger_mask_B_PRIVATE_SEND':'mask total and target ledger indices at stage 4 only',
   'both_sources_mask_B_PRIVATE_SEND':'mask both semantic sources at stage 4 only',
   'activation_sources_global_reference':'mask activation duplicate indices at all stages',
   'target_ledger_global_reference':'mask ledger duplicate indices at all stages',
   'both_sources_global_reference':'mask both sources at all stages; stage-4 input transform matches stage-4-only condition'},
  'checkpoints':{},
  'receiver_communication':{},'baseline_reproduction':{},'raw_pairs':pair_specs}
 result['raw_receiver_pairs']={'A_to_B':[], 'B_to_A':[]}
 for nr,sr in zip(SRC_DOC['raw_observations']['heldout_a_to_b_pair_north'],SRC_DOC['raw_observations']['heldout_a_to_b_pair_south']):
  assert nr['seed']==sr['seed'] and nr['private_bits_evaluator_only']==sr['private_bits_evaluator_only']
  no=np.asarray(nr['observation']);so=np.asarray(sr['observation'])
  assert np.array_equal(no[:18],so[:18]) and np.array_equal(no[85:91],so[85:91])
  ep=ep_by_seed[int(nr['seed'])]
  for rcv in (nr,sr):
   pv=rcv['provenance'];assert pv['a_send_accepted'] and pv['a_send_published'] and pv['a_id'] in pv['stage2_observed_ids']
  result['raw_receiver_pairs']['A_to_B'].append({'seed':nr['seed'],'private_bits_evaluator_only':nr['private_bits_evaluator_only'],
    'agent_a_uuid':ep['agent_a_uuid'],'agent_b_uuid':ep['agent_b_uuid'],
    'north_observation':nr['observation'],'south_observation':sr['observation'],
    'north_provenance':nr['provenance'],'south_provenance':sr['provenance']})
 for pair in PAIR['b_to_a_paired_contexts']:
  eo=np.asarray(pair['b_east_observation']);wo=np.asarray(pair['b_west_observation'])
  assert np.array_equal(eo[:18],wo[:18]) and np.array_equal(eo[85:91],wo[85:91])
  for pv in (pair['east_provenance'],pair['west_provenance']):
   assert pv['b_event_accepted'] and pv['b_event_published'] and pv['b_event_id'] in pv['stage5_observed_ids']
  ep=ep_by_seed[int(pair['seed'])]
  result['raw_receiver_pairs']['B_to_A'].append({'seed':pair['seed'],'agent_a_uuid':ep['agent_a_uuid'],'agent_b_uuid':ep['agent_b_uuid'],
    'east_observation':pair['b_east_observation'],'west_observation':pair['b_west_observation'],
    'east_provenance':pair['east_provenance'],'west_provenance':pair['west_provenance']})
 for name,path in CKS.items():
  m=load_model(path);doc=m['doc'];result['checkpoint_files'][name]={'path':str(path.relative_to(ROOT)),
   'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'training_seed':doc['metadata']['training_seed'],
   'episodes_done':doc['metadata']['episodes_done'],'hidden_size':doc['hidden_size'],
   'normalizer_sha256':hashlib.sha256(json.dumps({'offset':doc['input_offset'],'scale':doc['input_scale']},separators=(',',':')).encode()).hexdigest(),
   'parameter_sha256':doc['parameters_sha256']}
  cp={}
  for condition in CONDITIONS:
   cp[condition]=evaluate_receivers(m,condition)
   # Add per-context inference data for independent reproduction.
   mask=CONDITIONS[condition]
   rawrows=[]
   for spec in pair_specs:
    lo=infer(m,spec['low_cue_observation'],mask);hi=infer(m,spec['high_cue_observation'],mask)
    rawrows.append({'context_id':spec['context_id'],'low':{k:lo[k].reshape(-1).tolist() for k in ('normalized','preactivation','hidden','logits','probabilities')},
     'high':{k:hi[k].reshape(-1).tolist() for k in ('normalized','preactivation','hidden','logits','probabilities')}})
   cp[condition]['raw_pair_inference_index']=len(rawrows)
   result.setdefault('raw_pair_inference',{}).setdefault(name,{})[condition]=rawrows
  result['checkpoints'][name]=cp
  baseline_rows=result['raw_pair_inference'][name]['unmodified']
  for condition in CONDITIONS:
   cond_rows=result['raw_pair_inference'][name][condition]
   transitions={}
   for cue,correct in [('low',2),('high',1)]:
    baseline_ok=[int(np.argmax(r[cue]['probabilities']))==correct for r in baseline_rows]
    condition_ok=[int(np.argmax(r[cue]['probabilities']))==correct for r in cond_rows]
    transitions[cue]={'baseline_correct_to_condition_wrong':int(sum(a and not b for a,b in zip(baseline_ok,condition_ok))),
      'baseline_wrong_to_condition_correct':int(sum(not a and b for a,b in zip(baseline_ok,condition_ok))),
      'paired_accuracy_difference':float(np.mean(condition_ok)-np.mean(baseline_ok))}
   result['checkpoints'][name][condition]['paired_accuracy_transition_vs_unmodified']=transitions
  result['receiver_communication'][name]={}
  for c in CONDITIONS:
   result['receiver_communication'][name][c]={
    'A_to_B_B_RECEIVE_A':receiver_condition(m,c,2,a2bn,a2bs),
    'B_to_A_A_RECEIVE_B':receiver_condition(m,c,5,b2ae,b2aw)}

 # Assert reproduction against the preceding audited values for checkpoint 101001.
 primary=result['checkpoints']['seed101001_episode1664']
 assert primary['unmodified']['highcue_approach_correct']==32
 assert primary['both_sources_mask_B_PRIVATE_SEND']['highcue_approach_correct']==64
 assert primary['activation_mask_B_PRIVATE_SEND']['highcue_approach_correct']==32
 assert primary['ledger_mask_B_PRIVATE_SEND']['highcue_approach_correct']==32
 assert result['receiver_communication']['seed101001_episode1664']['unmodified']['A_to_B_B_RECEIVE_A']['paired_action_changes']==32
 assert result['receiver_communication']['seed101001_episode1664']['both_sources_mask_B_PRIVATE_SEND']['A_to_B_B_RECEIVE_A']['paired_action_changes']==32
 result['baseline_reproduction']={'primary_checkpoint_baseline_highcue_correct':'32/64 matched-pair contexts (50%)',
  'primary_checkpoint_both_stage4_mask_highcue_correct':'64/64 (100%)',
  'primary_checkpoint_a_to_b_baseline_actions_changed':'32/32','source_values_match_previous_report':True,
  'independent_checkpoint_baseline_highcue_correct':int(result['checkpoints']['seed101002_episode60000']['unmodified']['highcue_approach_correct']),
  'independent_checkpoint_both_stage4_mask_highcue_correct':int(result['checkpoints']['seed101002_episode60000']['both_sources_mask_B_PRIVATE_SEND']['highcue_approach_correct'])}
 result['ended_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
 out=OUT/'phase10b_matched_cue_flip_raw.json';out.write_text(json.dumps(result,indent=2)+'\n')
 summary={k:v for k,v in result.items() if k in ('experiment_id','created_utc','ended_utc','branch','git_head','input_artifact_hashes','heldout_contexts','semantic_source_indices','conditions','checkpoint_files','checkpoints','receiver_communication','baseline_reproduction')}
 summary['raw_pair_path']=str(out.relative_to(ROOT));summary['raw_pair_sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
 sp=OUT/'phase10b_matched_cue_flip_summary.json';sp.write_text(json.dumps(summary,indent=2)+'\n')
 print(json.dumps({'summary':str(sp.relative_to(ROOT)),'raw':str(out.relative_to(ROOT)),
  'checkpoint_high_cue_correct':{n:{c:v['highcue_approach_correct'] for c,v in d.items()} for n,d in result['checkpoints'].items()},
  'cue_flip_actions_changed':{n:{c:v['selected_action_changed_on_cue_flip'] for c,v in d.items()} for n,d in result['checkpoints'].items()}},indent=2))

if __name__=='__main__':main()

#!/usr/bin/env python3
"""Frozen-checkpoint stage-mask matrix using paired Java headless episodes."""
import datetime,hashlib,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
BASE=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
OUT=BASE/'stage_specific_interference'
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(P10/'scripts'))
from phase10_core import Bridge,classpath,forward,softmax

CK=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_seed101001_episode001664.model.json'
FG=BASE/'feature_group_interference/phase10b_feature_group_interference_raw.json'
MATCH=BASE/'feature_group_interference/phase10b_feature_group_matched_validation_raw.json'
SEM=BASE/'feature_group_interference/phase10b_feature_group_semantic_source_probe.json'
DOC=json.loads(CK.read_text()); OFFSET=np.asarray(DOC['input_offset']);SCALE=np.asarray(DOC['input_scale'])
MODEL={k:np.asarray(DOC[k],dtype=np.float64) for k in ('W1','b1','W2','b2','Wv','bv')}
F=json.loads(FG.read_text()); M=json.loads(MATCH.read_text()); S=json.loads(SEM.read_text())
ACT=sorted(F['group_map']['legacy_published_activation']['indices']+F['group_map']['utd_published_activation']['indices'])
LED=sorted(F['group_map']['ledger_other_contribution_total']['indices']+F['group_map']['ledger_target_magnitude']['indices'])
ALL=sorted(set(ACT+LED)); SUB=list(range(18,85))

# Conditions map a stage id to semantic input indices. Global conditions apply at
# every stage. A non-listed stage is processed exactly as the original checkpoint.
RULES={
 'A_BASELINE':{},
 'B_ACTIVATION_GLOBAL':{s:ACT for s in range(6)},
 'C_TARGET_LEDGER_GLOBAL':{s:LED for s in range(6)},
 'D_BOTH_GLOBAL':{s:ALL for s in range(6)},
 'E_BOTH_B_PRIVATE_SEND_ONLY':{4:ALL},
 'F_BOTH_B_RECEIVE_A_ONLY':{2:ALL},
 'G_BOTH_B_RECEIVE_A_AND_PRIVATE_SEND':{2:ALL,4:ALL},
 'H_ACTIVATION_RETAINED_B_PRIVATE_SEND':{4:LED},
 'H_TARGET_LEDGER_RETAINED_B_PRIVATE_SEND':{4:ACT},
 'H_ACTIVATION_RETAINED_B_RECEIVE_A':{2:LED},
 'H_TARGET_LEDGER_RETAINED_B_RECEIVE_A':{2:ACT},
 'I_FULL_SLICE_ZERO_GLOBAL':{s:SUB for s in range(6)},
}
CONDITIONS=list(RULES)+['J_FULL_SLICE_CLIP3_GLOBAL']

def transform(obs,condition,stage):
 x=(np.asarray(obs,dtype=np.float64)-OFFSET)*SCALE
 if condition=='J_FULL_SLICE_CLIP3_GLOBAL':x[18:85]=np.clip(x[18:85],-3.0,3.0)
 else:
  for ix in RULES[condition].get(stage,[]):x[ix]=0.0
 z=x@MODEL['W1'].T+MODEL['b1'];h=np.tanh(z);logits=h@MODEL['W2'].T+MODEL['b2']
 p=softmax(logits)
 return {'normalized':x,'logits':logits,'probabilities':p,'hidden':h,'preactivation':z}

def predict(obs,condition,stage):return transform(obs,condition,stage)

def metrics_for_bsend(condition,obs,bits):
 outs=[predict(o,condition,4) for o in obs];p=np.stack([o['probabilities'] for o in outs]);z=np.stack([o['logits'] for o in outs]);h=np.stack([o['hidden'] for o in outs]);pre=np.stack([o['preactivation'] for o in outs]);act=p.argmax(axis=1)
 return {'n':len(bits),'cue_counts':{'0':int(sum(bits==0)),'1':int(sum(bits==1))},
  'accuracy_by_cue':{str(b):float(np.mean(act[bits==b]==(1 if b else 2))) for b in (0,1)},
  'action_counts_by_cue':{str(b):{str(a):int(np.sum(act[bits==b]==a)) for a in range(7)} for b in (0,1)},
  'mean_action_probabilities_by_cue':{str(b):p[bits==b].mean(axis=0).tolist() for b in (0,1)},
  'mean_correct_probability_by_cue':{str(b):float(np.mean(p[bits==b,1 if b else 2])) for b in (0,1)},
  'mean_incorrect_probability_by_cue':{str(b):float(np.mean(p[bits==b,2 if b else 1])) for b in (0,1)},
  'correct_minus_incorrect_logit_margin_by_cue':{str(b):float(np.mean((z[:,1]-z[:,2] if b else z[:,2]-z[:,1])[bits==b])) for b in (0,1)},
  'hidden_mean_abs_by_cue':{str(b):float(np.mean(np.abs(h[bits==b]))) for b in (0,1)},
  'hidden_tanh_abs_ge_0_99_fraction':float(np.mean(np.abs(h)>=.99)),
  'hidden_preactivation_absolute_max':float(np.max(np.abs(pre)))}

def paired_receiver_metrics(name,condition,stage,north,south):
 pn=np.stack([predict(o,condition,stage)['probabilities'] for o in north]);ps=np.stack([predict(o,condition,stage)['probabilities'] for o in south])
 an,ass=pn.argmax(axis=1),ps.argmax(axis=1)
 return {'n_pairs':len(north),'ordinary_equal':bool(np.array_equal(north[:,:18],south[:,:18])),
  'stage_equal':bool(np.array_equal(north[:,85:91],south[:,85:91])),
  'north_or_east_correct':int(np.sum(an==1)),'south_or_west_correct':int(np.sum(ass==2)),
  'north_or_east_accuracy':float(np.mean(an==1)),'south_or_west_accuracy':float(np.mean(ass==2)),
  'paired_selected_action_changes':int(np.sum(an!=ass)),
  'mean_abs_approach_probability_delta':float(np.mean(np.abs(pn[:,1]-ps[:,1]))),
  'mean_abs_retreat_probability_delta':float(np.mean(np.abs(pn[:,2]-ps[:,2]))),
  'mean_max_action_probability_delta':float(np.mean(np.max(np.abs(pn-ps),axis=1)))}

def full_episodes(condition,seeds):
 bridge=Bridge(classpath());records=[]
 try:
  reset=bridge.reset('FULL',seeds,'standard',0)
  observations=np.asarray([r['observation'] for r in reset],dtype=np.float64)
  for stage in range(6):
   outs=[predict(o,condition,stage) for o in observations]
   probs=np.stack([o['probabilities'] for o in outs]);actions=probs.argmax(axis=1).tolist()
   step=bridge.step(actions,0)
   for i,row in enumerate(step):
    if stage==0:
     records.append({'episode_id':row['episode_id'],'seed':int(seeds[i]),'bit_a_evaluator_only':int(reset[i]['evaluator_bit_a']),
       'bit_b_evaluator_only':int(reset[i]['evaluator_bit_b']),'agent_a_uuid':reset[i]['agent_a_uuid'],'agent_b_uuid':reset[i]['agent_b_uuid'],'stages':[]})
    rec={'stage_id':stage,'published_observation':observations[i].tolist(),'policy_input_normalized':outs[i]['normalized'].tolist(),
      'logits':outs[i]['logits'].tolist(),'probabilities':outs[i]['probabilities'].tolist(),'action':int(actions[i]),
      'reward':float(row['reward']),'arrival':bool(row['arrival']),'contribution_accepted':bool(row['contribution_accepted']),
      'contribution_id':row.get('contribution_id',-1),'contributor_uuid':row.get('contributor_uuid'),'origin_chunk':row.get('origin_chunk'),
      'contribution_category':row.get('contribution_category'),'contribution_magnitude':row.get('contribution_magnitude'),
      'contribution_created_tick':row.get('contribution_created_tick'),'contribution_expiry_tick':row.get('contribution_expiry_tick'),
      'published_contribution_present':bool(row['published_contribution_present']),
      'actual_publication_delay_ticks':row.get('actual_publication_delay_ticks'),'published_epoch':int(row['published_epoch']),
      'published_tick':int(row['published_tick']),'observation_epoch':int(row['observation_epoch']),
      'observed_contribution_ids':row['observed_contribution_ids'],'a_to_b_receiver_arrived':bool(row['a_to_b_receiver_arrived']),
      'b_to_a_receiver_arrived':bool(row['b_to_a_receiver_arrived']),'a_to_b_correct':bool(row['a_to_b_correct']),
      'b_to_a_correct':bool(row['b_to_a_correct']),'episode_success':bool(row['episode_success'])}
    records[i]['stages'].append(rec)
   if stage<5:observations=np.asarray([r['next_observation'] for r in step],dtype=np.float64)
  return records
 finally:bridge.close()

def summarize(records):
 n=len(records);b0=[r for r in records if r['bit_b_evaluator_only']==0];b1=[r for r in records if r['bit_b_evaluator_only']==1]
 stages={}
 for i,name in enumerate(['A_PRIVATE_SEND','A_RETURN','B_RECEIVE_A','B_RETURN','B_PRIVATE_SEND','A_RECEIVE_B']):
  stages[name]={'action_counts':{str(a):sum(r['stages'][i]['action']==a for r in records) for a in range(7)},
   'arrival_count':sum(r['stages'][i]['arrival'] for r in records),
   'arrival_rate':float(np.mean([r['stages'][i]['arrival'] for r in records]))}
 stages['A_PRIVATE_SEND']['cue_accuracy_by_bit']={str(b):float(np.mean([r['stages'][0]['action']==(1 if b else 2) for r in records if r['bit_a_evaluator_only']==b])) for b in (0,1)}
 stages['B_PRIVATE_SEND']['cue_accuracy_by_bit']={str(b):float(np.mean([r['stages'][4]['action']==(1 if b else 2) for r in records if r['bit_b_evaluator_only']==b])) for b in (0,1)}
 return {'episodes':n,'joint_bit_counts':{f'{a}{b}':sum(r['bit_a_evaluator_only']==a and r['bit_b_evaluator_only']==b for r in records) for a in (0,1) for b in (0,1)},
  'stages':stages,'A_private_send_correct':sum(r['stages'][0]['arrival'] for r in records),
  'A_to_B_receiver_correct':sum(r['stages'][2]['arrival'] for r in records),
  'B_return_complete':sum(r['stages'][3]['arrival'] for r in records),
  'B_private_send_correct':sum(r['stages'][4]['arrival'] for r in records),
  'B_to_A_receiver_correct':sum(r['stages'][5]['arrival'] for r in records),
  'A_contribution_accepted_published':sum(r['stages'][0]['contribution_accepted'] and r['stages'][0]['published_contribution_present'] for r in records),
  'B_contribution_accepted_published':sum(r['stages'][4]['contribution_accepted'] and r['stages'][4]['published_contribution_present'] for r in records),
  'complete_reciprocal_episode_success':sum(r['stages'][5]['episode_success'] for r in records)}

def main():
 started=datetime.datetime.now(datetime.timezone.utc).isoformat()
 seeds=[int(x) for x in F['heldout_seed_ids']]
 assert len(seeds)==64 and len(set(seeds))==64
 assert all(sum(int(F['raw_observations']['heldout_b_send'][i]['private_bits_evaluator_only'][j])==b for i in range(64))==32 for j in (0,1) for b in (0,1))
 bsend=np.asarray([r['observation'] for r in F['raw_observations']['heldout_b_send']],dtype=np.float64)
 bbits=np.asarray([r['private_bits_evaluator_only'][1] for r in F['raw_observations']['heldout_b_send']],dtype=np.int64)
 anorth=np.asarray([r['observation'] for r in F['raw_observations']['heldout_a_to_b_pair_north']],dtype=np.float64)
 asouth=np.asarray([r['observation'] for r in F['raw_observations']['heldout_a_to_b_pair_south']],dtype=np.float64)
 beast=np.asarray([r['b_east_observation'] for r in M['b_to_a_paired_contexts']],dtype=np.float64)
 bwest=np.asarray([r['b_west_observation'] for r in M['b_to_a_paired_contexts']],dtype=np.float64)
 stage_sensitivity={}
 for c in CONDITIONS:
  stage_sensitivity[c]={'B_PRIVATE_SEND':metrics_for_bsend(c,bsend,bbits),
   'A_to_B_at_B_RECEIVE_A':paired_receiver_metrics('A_to_B',c,2,anorth,asouth),
   'B_to_A_at_A_RECEIVE_B':paired_receiver_metrics('B_to_A',c,5,beast,bwest)}
 runs={};raw_episodes={}
 for c in CONDITIONS:
  rows=full_episodes(c,seeds);raw_episodes[c]=rows;runs[c]=summarize(rows)
 result={'experiment_id':'phase10b_stage_specific_interference_matrix_20270102',
  'started_utc':started,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
  'branch':subprocess.check_output(['git','branch','--show-current'],text=True).strip(),
  'git_head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
  'checkpoint_path':str(CK.relative_to(ROOT)),'checkpoint_sha256':hashlib.sha256(CK.read_bytes()).hexdigest(),
  'previous_feature_group_report_sha256':hashlib.sha256((BASE/'reports/PHASE10B_FEATURE_GROUP_INTERFERENCE.md').read_bytes()).hexdigest(),
  'previous_feature_group_raw_sha256':hashlib.sha256(FG.read_bytes()).hexdigest(),
  'previous_interaction_sha256':hashlib.sha256((BASE/'feature_group_interference/phase10b_feature_group_interactions.json').read_bytes()).hexdigest(),
  'input_contexts_sha256':hashlib.sha256(FG.read_bytes()).hexdigest(),
  'semantic_indices':{'published_activation':ACT,'target_information_ledger':LED,'both':ALL,'full_slice_reference':SUB},
  'seed_allocation':{'heldout_seeds':seeds,'joint_bit_counts':{f'{a}{b}':sum(int(r['private_bits_evaluator_only'][0])==a and int(r['private_bits_evaluator_only'][1])==b for r in F['raw_observations']['heldout_b_send']) for a in (0,1) for b in (0,1)},
   'paired_receiver_seed_counts':{'A_to_B':32,'B_to_A':32}},
  'condition_rules':{c:{str(stage):indices for stage,indices in rule.items()} for c,rule in RULES.items()},
  'full_slice_clip_rule':{'J_FULL_SLICE_CLIP3_GLOBAL':'clip normalized indices 18:84 to [-3,3] at every stage'},
  'training_runs':0,'policy_checkpoint_modified':False,'production_source_modified':False,
  'heldout_stage_specific_pair_metrics':stage_sensitivity,'full_sequential_episode_summary':runs,
  'raw_episode_records':raw_episodes}
 raw=OUT/'phase10b_stage_specific_interference_raw.json';raw.write_text(json.dumps(result,indent=2)+'\n')
 summary={k:v for k,v in result.items() if k!='raw_episode_records'}
 summary['raw_records_path']=str(raw.relative_to(ROOT));summary['raw_records_sha256']=hashlib.sha256(raw.read_bytes()).hexdigest()
 sp=OUT/'phase10b_stage_specific_interference_summary.json';sp.write_text(json.dumps(summary,indent=2)+'\n')
 print(json.dumps({'summary':str(sp.relative_to(ROOT)),'raw':str(raw.relative_to(ROOT)),
  'privatecue_E':runs['E_BOTH_B_PRIVATE_SEND_ONLY']['stages']['B_PRIVATE_SEND']['cue_accuracy_by_bit'],
  'AtoB_E':runs['E_BOTH_B_PRIVATE_SEND_ONLY']['A_to_B_receiver_correct'],
  'BtoA_E':runs['E_BOTH_B_PRIVATE_SEND_ONLY']['B_to_A_receiver_correct'],
  'complete_E':runs['E_BOTH_B_PRIVATE_SEND_ONLY']['complete_reciprocal_episode_success']},indent=2))

if __name__=='__main__':main()

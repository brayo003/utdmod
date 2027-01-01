#!/usr/bin/env python3
"""Combine sender and receiver targets in a frozen-trunk seven-action head.

This is a small Phase 10B integration probe, not PPO recovery or acceptance evaluation.
Only the existing seven-action W2/b2 output layer is trained.
"""
from __future__ import annotations
import datetime,hashlib,json,time,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
sys.path.insert(0,str(P10/'scripts'))
from phase10_core import Bridge,classpath

src=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_latest.model.json'
send=json.loads((OUT/'probes/sender_head_training_heldout.json').read_text())
recv=json.loads((OUT/'probes/receiver_head_training_heldout.json').read_text())
doc=json.loads(src.read_text());started=datetime.datetime.now(datetime.timezone.utc).isoformat();t0=time.time()
offset=np.asarray(doc['input_offset'],dtype=np.float64);scale=np.asarray(doc['input_scale'],dtype=np.float64)
W1=np.asarray(doc['W1'],dtype=np.float64);b1=np.asarray(doc['b1'],dtype=np.float64)
def hidden(obs):
    x=(np.asarray(obs,dtype=np.float64)-offset)*scale
    return np.tanh(x@W1.T+b1)
def get_rows(data,split):
    allowed=set(data[f'{split}_seed_groups']);out=[]
    for s in data['sample_metadata']:
        if s['seed'] not in allowed:continue
        if 'branch' in s:
            out.append({'seed':int(s['seed']),'obs':s['observation'],'label':2 if s['branch']=='west' else 1,'kind':'A_RECEIVE_B'})
        else:
            out.append({'seed':int(s['seed']),'obs':s['observation'],'label':2 if float(s['cue'])==.2 else 1,'kind':'B_PRIVATE_SEND'})
    return out
strn=get_rows(send,'training');seval=get_rows(send,'heldout')
rtr=get_rows(recv,'training');reval=get_rows(recv,'heldout')
assert len(strn)==len(seval)==32 and len(rtr)==len(reval)==64
train=strn+rtr;held=seval+reval
assert len(train)==len(held)==96
Ht=np.asarray([hidden(s['obs']) for s in train]);He=np.asarray([hidden(s['obs']) for s in held])
yt=np.asarray([s['label'] for s in train]);ye=np.asarray([s['label'] for s in held])
assert np.bincount(yt,minlength=7)[[1,2]].tolist()==[48,48]
assert np.bincount(ye,minlength=7)[[1,2]].tolist()==[48,48]
W=np.asarray(doc['W2'],dtype=np.float64).copy();b=np.asarray(doc['b2'],dtype=np.float64).copy()
lr=.01;beta1=.9;beta2=.999;eps=1e-8;l2=1e-5;mW=np.zeros_like(W);vW=np.zeros_like(W);mb=np.zeros_like(b);vb=np.zeros_like(b);losses=[]
def sm(z):z=z-np.max(z,axis=-1,keepdims=True);q=np.exp(np.clip(z,-60,60));return q/q.sum(axis=-1,keepdims=True)
for step in range(1,2501):
    p=sm(Ht@W.T+b);loss=-np.mean(np.log(np.clip(p[np.arange(len(yt)),yt],1e-12,1)))+.5*l2*np.sum(W*W)
    p[np.arange(len(yt)),yt]-=1;p/=len(yt);gW=p.T@Ht+l2*W;gb=p.sum(axis=0)
    mW=beta1*mW+(1-beta1)*gW;vW=beta2*vW+(1-beta2)*gW*gW;mb=beta1*mb+(1-beta1)*gb;vb=beta2*vb+(1-beta2)*gb*gb
    W-=lr*(mW/(1-beta1**step))/(np.sqrt(vW/(1-beta2**step))+eps)
    b-=lr*(mb/(1-beta1**step))/(np.sqrt(vb/(1-beta2**step))+eps)
    if step in (1,100,500,1000,1500,2000,2500):losses.append({'step':step,'loss':float(loss)})
pred=sm(He@W.T+b).argmax(axis=1)
def perf(kind):
    ix=[i for i,s in enumerate(held) if s['kind']==kind]
    return {'n':len(ix),'accuracy':float(np.mean(pred[ix]==ye[ix])),
      'action_distribution':{'RETREAT':int(np.sum(pred[ix]==2)),'APPROACH':int(np.sum(pred[ix]==1))}}

candidate=dict(doc);candidate['W2']=W.tolist();candidate['b2']=b.tolist()
candidate['model_id']='phase10b_integrated_sender_receiver_output_candidate'
candidate['model_version']='phase10b-integrated-output-head-diagnostic-v1'
candidate['selection_rationale']='Phase10B integrated sender/receiver output-layer diagnostic; not production validated'
candidate['metadata']={**doc.get('metadata',{}),'phase10b_integrated_output_training':True,
 'source_checkpoint_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),
 'runtime_evaluator_inputs':False,'forced_branch_at_inference':False}
params={k:candidate[k] for k in ('input_offset','input_scale','W1','b1','W2','b2','Wv','bv')}
candidate['parameters_sha256']=hashlib.sha256(json.dumps(params,sort_keys=True,separators=(',',':')).encode()).hexdigest()
ck=OUT/'checkpoints/phase10b_integrated_output_candidate.model.json';ck.write_text(json.dumps(candidate,indent=2)+'\n')

# New evaluation seeds: 8 per joint cue pair. Every action is policy-selected.
MASK=(1<<64)-1
def bit(seed,role):
    z=(int(seed)+0x9E3779B97F4A7C15*(role+1))&MASK
    z=((z^(z>>30))*0xBF58476D1CE4E5B9)&MASK;z=((z^(z>>27))*0x94D049BB133111EB)&MASK;z^=z>>31
    return z&1
counts={(a,bb):0 for a in (0,1) for bb in (0,1)};seeds=[]
for seed in range(50999000,51001000):
    pair=(bit(seed,0),bit(seed,1))
    if counts[pair]<8:counts[pair]+=1;seeds.append(seed)
    if len(seeds)==32:break
assert all(v==8 for v in counts.values())
bridge=Bridge(classpath());episodes=[]
try:
    reset=bridge.reset('FULL',seeds,'standard',0);obs=np.asarray([r['observation'] for r in reset],dtype=np.float64)
    input_ids=[[] for r in reset]
    input_epochs=[int(r['published_epoch']) for r in reset]
    episodes=[{'seed':int(r['seed']),'episode_id':r['episode_id'],'bits':[int(r['evaluator_bit_a']),int(r['evaluator_bit_b'])],
      'agent_a_uuid':r['agent_a_uuid'],'agent_b_uuid':r['agent_b_uuid'],'stages':[]} for r in reset]
    for stage in range(6):
        p=sm(np.asarray([hidden(o) for o in obs])@W.T+b);acts=p.argmax(axis=1)
        result=bridge.step(acts.tolist(),0)
        for i,r in enumerate(result):
            episodes[i]['stages'].append({'stage_id':stage,'action':int(acts[i]),'probabilities':p[i].tolist(),
              'reward':float(r['reward']),'arrival':bool(r['arrival']),'accepted':bool(r['contribution_accepted']),
              'contribution_id':int(r['contribution_id']),'published':bool(r.get('published_contribution_present',False)),
              'origin_chunk':r.get('origin_chunk'),'contributor_uuid':r.get('contributor_uuid'),
              'published_epoch':int(r['published_epoch']),'next_observation_epoch':int(r['observation_epoch']),
              'input_observation_epoch':input_epochs[i],'input_observed_ids':input_ids[i],
              'next_observed_ids':list(r['observed_contribution_ids']),'a_to_b_correct':bool(r['a_to_b_correct']),
              'b_to_a_correct':bool(r['b_to_a_correct']),'episode_success':bool(r['episode_success'])})
        if stage<5:
            obs=np.asarray([r['next_observation'] for r in result],dtype=np.float64)
            input_ids=[list(r['observed_contribution_ids']) for r in result]
            input_epochs=[int(r['observation_epoch']) for r in result]
finally:bridge.close()
for ep in episodes:
    ep['a_sender_correct']=ep['stages'][0]['action']==(1 if ep['bits'][0] else 2)
    ep['b_sender_correct']=ep['stages'][4]['action']==(1 if ep['bits'][1] else 2)
    ep['a_to_b']=ep['stages'][2]['a_to_b_correct'];ep['b_to_a']=ep['stages'][5]['b_to_a_correct']
    ep['complete']=ep['stages'][5]['episode_success']
    for si,ri in ((0,2),(4,5)):
        s=ep['stages'][si];r=ep['stages'][ri]
        s['exact_id_observed']=s['contribution_id'] in r['input_observed_ids']
        s['epoch_consistent']=r['input_observation_epoch']>=s['published_epoch']
        expected_uuid=ep['agent_a_uuid'] if si==0 else ep['agent_b_uuid']
        expected_origin=([0,1] if s['action']==2 else [0,-1]) if si==0 else ([1,0] if s['action']==1 else [-1,0])
        s['source_uuid_matches']=s['contributor_uuid']==expected_uuid
        s['origin_matches_action']=s['origin_chunk']==expected_origin

ev={'episodes':len(episodes),'a_sender_accuracy':float(np.mean([e['a_sender_correct'] for e in episodes])),
 'b_sender_accuracy':float(np.mean([e['b_sender_correct'] for e in episodes])),
 'a_to_b_accuracy':float(np.mean([e['a_to_b'] for e in episodes])),'b_to_a_accuracy':float(np.mean([e['b_to_a'] for e in episodes])),
 'complete_episode_accuracy':float(np.mean([e['complete'] for e in episodes])),
 'stage_action_distributions':{str(i):{'RETREAT':sum(e['stages'][i]['action']==2 for e in episodes),
  'APPROACH':sum(e['stages'][i]['action']==1 for e in episodes),'other':sum(e['stages'][i]['action'] not in (1,2) for e in episodes)} for i in range(6)},
 'contribution_provenance_all_valid':all(e['stages'][i]['accepted'] and e['stages'][i]['published'] and
  e['stages'][i]['exact_id_observed'] and e['stages'][i]['epoch_consistent'] and
  e['stages'][i]['source_uuid_matches'] and e['stages'][i]['origin_matches_action'] for e in episodes for i in (0,4)),
 'forced_sender_branches':False,'forced_receiver_actions':False,'episode_records':episodes}
result={'experiment_id':'phase10b_integrated_output_head_unforced_32','started_utc':started,
 'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_seconds':time.time()-t0,
 'source_checkpoint_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'candidate_checkpoint':str(ck.resolve()),
 'candidate_checkpoint_sha256':hashlib.sha256(ck.read_bytes()).hexdigest(),'changed_parameters':['W2','b2'],
 'frozen_parameters':['input_offset','input_scale','W1','b1','Wv','bv'],'training_steps':2500,
 'training_examples':len(train),'heldout_examples':len(held),'joint_head_training_accuracy':float(np.mean(sm(Ht@W.T+b).argmax(axis=1)==yt)),
 'sender_heldout':perf('B_PRIVATE_SEND'),'receiver_heldout':perf('A_RECEIVE_B'),
 'balanced_evaluation_joint_bits':{f'{a}{bb}':counts[(a,bb)] for a in (0,1) for bb in (0,1)},
 'unforced_java_headless_evaluation':ev,'loss_trace':losses,
 'sender_data':str((OUT/'probes/sender_head_training_heldout.json').resolve()),
 'receiver_data':str((OUT/'probes/receiver_head_training_heldout.json').resolve())}
out=OUT/'probes/integrated_output_head_unforced_32.json';out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='unforced_java_headless_evaluation'},indent=2))
print(json.dumps({'unforced_java_headless_evaluation':{k:v for k,v in ev.items() if k!='episode_records'}},indent=2))

#!/usr/bin/env python3
"""Train a separate B_PRIVATE_SEND readout on contract-valid Java observations.

The Phase 10 checkpoint, normalizer and tanh feature extractor are frozen. The
diagnostic head is not installed in production and evaluator bits are not passed
to inference; labels are derived from the visible target-health feature.
"""
from __future__ import annotations
import datetime, hashlib, json, subprocess, sys, time
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
OUT=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
sys.path.insert(0,str(P10/'scripts'))
from phase10_core import Bridge, classpath, forward, softmax, ACTION_NAMES, STAGE_NAMES

MASK=(1<<64)-1
def bit(seed,role):
    z=(int(seed)+0x9E3779B97F4A7C15*(role+1))&MASK
    z=((z^(z>>30))*0xBF58476D1CE4E5B9)&MASK
    z=((z^(z>>27))*0x94D049BB133111EB)&MASK
    z^=z>>31
    return z&1

# 32 train + 32 heldout seeds, each split contains 8 of every joint bit pair.
counts={(split,a,b):0 for split in ('train','heldout') for a in (0,1) for b in (0,1)}
groups={'train':[],'heldout':[]}
for seed in range(40888000,40890000):
    pair=(bit(seed,0),bit(seed,1))
    if counts[('train',*pair)]<8:
        counts[('train',*pair)]+=1;groups['train'].append(seed)
    elif counts[('heldout',*pair)]<8:
        counts[('heldout',*pair)]+=1;groups['heldout'].append(seed)
    if len(groups['train'])==len(groups['heldout'])==32:break
assert all(v==8 for v in counts.values())
assert set(groups['train']).isdisjoint(groups['heldout'])

model_path=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_latest.model.json'
model_bytes=model_path.read_bytes();model_sha=hashlib.sha256(model_bytes).hexdigest();doc=json.loads(model_bytes)
model={k:np.asarray(doc[k],dtype=np.float64) for k in ('W1','b1','W2','b2','Wv','bv')}
offset=np.asarray(doc['input_offset'],dtype=np.float64);scale=np.asarray(doc['input_scale'],dtype=np.float64)
start=datetime.datetime.now(datetime.timezone.utc).isoformat();t0=time.time()
bridge=Bridge(classpath())
def gather(seeds):
    resets=bridge.reset('FULL',seeds,'standard',0)
    obs=np.asarray([r['observation'] for r in resets],dtype=np.float64)
    rows=[{'seed':int(r['seed']),'evaluator_bits':[int(r['evaluator_bit_a']),int(r['evaluator_bit_b'])],
           'episode_id':r['episode_id'],'stages':[]} for r in resets]
    try:
        for stage in range(6):
            logits,values=forward(model,obs,offset,scale);probs=softmax(logits)
            actions=np.argmax(probs,axis=1)
            if stage==4:
                for i in range(len(rows)):
                    cue=float(obs[i,14]);
                    if cue not in (0.2,0.9):raise RuntimeError(f'invalid B cue {cue}')
                    rows[i]['b_sender_observation']=obs[i].tolist()
                    rows[i]['b_sender_probabilities']=probs[i].tolist()
                    rows[i]['b_sender_action']=int(actions[i])
            result=bridge.step(actions.tolist(),0)
            for i,r in enumerate(result):
                rows[i]['stages'].append({'stage_id':stage,'action':int(actions[i]),'reward':float(r['reward']),
                    'accepted':bool(r['contribution_accepted']),'published':bool(r.get('published_contribution_present',False))})
            if stage<5:obs=np.asarray([r['next_observation'] for r in result],dtype=np.float64)
        return rows
    finally:pass
try:
    train=gather(groups['train']);held=gather(groups['heldout'])
finally:bridge.close()

def hidden(row):
    x=(np.asarray(row['b_sender_observation'],dtype=np.float64)-offset)*scale
    return np.tanh(x@model['W1'].T+model['b1'])
Ht=np.asarray([hidden(r) for r in train]);He=np.asarray([hidden(r) for r in held])
# Labels use only the visible cue in the contract-valid observation.
yt=np.asarray([1 if r['b_sender_observation'][14]>.6 else 0 for r in train],dtype=np.int64)
ye=np.asarray([1 if r['b_sender_observation'][14]>.6 else 0 for r in held],dtype=np.int64)
assert len(train)==len(held)==32 and np.bincount(yt,minlength=2).tolist()==[16,16]
assert np.bincount(ye,minlength=2).tolist()==[16,16]
assert all(r['b_sender_observation'][89]==1.0 and sum(r['b_sender_observation'][85:91])==1.0 for r in train+held)

rng=np.random.RandomState(10_240_502);W=rng.normal(0,.01,(2,Ht.shape[1]));b=np.zeros(2)
lr=.08;l2=.001;loss_trace=[]
for step in range(2500):
    logits=Ht@W.T+b;p=softmax(logits);onehot=np.eye(2)[yt]
    loss=-np.mean(np.log(np.clip(p[np.arange(len(yt)),yt],1e-12,1.0)))+.5*l2*float(np.sum(W*W))
    grad=(p-onehot)/len(yt)
    W-=lr*(grad.T@Ht+l2*W);b-=lr*np.sum(grad,axis=0)
    if step in (0,99,499,999,1499,1999,2499):loss_trace.append({'step':step+1,'loss':float(loss)})

def probs(H):return softmax(H@W.T+b)
pt=probs(Ht);pe=probs(He);pred=np.argmax(pe,axis=1)
def conf(y,p):return [[int(np.sum((y==a)&(p==q))) for q in (0,1)] for a in (0,1)]
def action(i):return 'RETREAT' if int(i)==0 else 'APPROACH'
paired=[]
for i,row in enumerate(held):
    obs=np.asarray(row['b_sender_observation'],dtype=np.float64).copy()
    obs[14]=.9 if obs[14]==.2 else .2
    x=(obs-offset)*scale;h=np.tanh(x@model['W1'].T+model['b1']);q=probs(h[None,:])[0]
    paired.append({'seed':row['seed'],'observed_cue':float(row['b_sender_observation'][14]),
        'counterfactual_cue':float(obs[14]),'observed_action':action(pred[i]),
        'counterfactual_action':action(np.argmax(q)),'observed_probabilities':pe[i].tolist(),
        'counterfactual_probabilities':q.tolist(),'action_changed':int(pred[i])!=int(np.argmax(q)),
        'abs_approach_probability_delta':float(abs(pe[i,1]-q[1]))})

frozen_pred=np.asarray([1 if r['b_sender_action']==1 else 0 if r['b_sender_action']==2 else -1 for r in held])
frozen_changed=[]
for row in held:
    obs=np.asarray(row['b_sender_observation'],dtype=np.float64).copy();obs[14]=.9 if obs[14]==.2 else .2
    z,_=forward(model,obs,offset,scale);frozen_changed.append(int(np.argmax(z))!=int(row['b_sender_action']))

result={'experiment_id':'phase10b_b_sender_frozen_trunk_head_balanced_16x2',
 'started_utc':start,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'elapsed_seconds':time.time()-t0,'git_head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
 'git_status':subprocess.check_output(['git','status','--short','--branch'],text=True),
 'frozen_checkpoint_path':str(model_path.resolve()),'frozen_checkpoint_sha256':model_sha,
 'normalizer_unchanged':True,'feature_extractor_unchanged':True,'runtime_mapping_changed':False,
 'diagnostic_head_type':'2-action linear softmax on frozen tanh hidden representation',
 'head_action_order':['RETREAT','APPROACH'],'training_steps':2500,
 'training_seed_groups':groups['train'],'heldout_seed_groups':groups['heldout'],
 'training_joint_bit_counts':{f'{a}{bb}':counts[('train',a,bb)] for a in (0,1) for bb in (0,1)},
 'heldout_joint_bit_counts':{f'{a}{bb}':counts[('heldout',a,bb)] for a in (0,1) for bb in (0,1)},
 'training_rows':len(train),'heldout_rows':len(held),'cue_counts_train':{'RETREAT':int(np.sum(yt==0)),'APPROACH':int(np.sum(yt==1))},
 'cue_counts_heldout':{'RETREAT':int(np.sum(ye==0)),'APPROACH':int(np.sum(ye==1))},
 'training_accuracy':float(np.mean(np.argmax(pt,axis=1)==yt)),
 'heldout_accuracy':float(np.mean(pred==ye)),
 'heldout_accuracy_cue_020':float(np.mean(pred[ye==0]==0)),
 'heldout_accuracy_cue_090':float(np.mean(pred[ye==1]==1)),
 'heldout_confusion_actual_retreat_approach_pred_retreat_approach':conf(ye,pred),
 'diagnostic_head_action_distribution':{'RETREAT':int(np.sum(pred==0)),'APPROACH':int(np.sum(pred==1))},
 'frozen_policy_action_distribution':{'RETREAT':int(np.sum(frozen_pred==0)),'APPROACH':int(np.sum(frozen_pred==1)),'OTHER':int(np.sum(frozen_pred<0))},
 'paired_cue_counterfactuals':paired,
 'paired_counterfactual_action_change_rate':float(np.mean([x['action_changed'] for x in paired])),
 'paired_counterfactual_mean_abs_probability_delta':float(np.mean([x['abs_approach_probability_delta'] for x in paired])),
 'frozen_policy_paired_cue_action_change_rate':float(np.mean(frozen_changed)),
 'loss_trace':loss_trace,
 'data_validity':{'all_observations_contract_valid_91d':True,'all_B_PRIVATE_SEND_stage_indicator_89':True,
   'cue_is_feature_14':True,'Java_authoritative_episode_path':True,'B_branch_not_forced':True,
   'evaluator_private_bits_not_in_head_inputs':True},
 'sample_metadata':[{'seed':r['seed'],'episode_id':r['episode_id'],'private_bits_evaluator_only':r['evaluator_bits'],
   'cue':r['b_sender_observation'][14],'original_action':r['b_sender_action'],
   'original_probabilities':r['b_sender_probabilities'],'observation':r['b_sender_observation'],
   'stage_rewards':r['stages']} for r in train+held]}
head={'schema':'utd-marl-phase10b-diagnostic-sender-head-v1','not_for_production':True,
 'frozen_checkpoint_sha256':model_sha,'hidden_size':int(Ht.shape[1]),'actions':['RETREAT','APPROACH'],
 'training_seed_groups':groups['train'],'heldout_seed_groups':groups['heldout'],'W':W.tolist(),'b':b.tolist(),
 'training_accuracy':result['training_accuracy'],'heldout_accuracy':result['heldout_accuracy'],
 'normalizer_unchanged':True,'feature_extractor_unchanged':True}
ck=OUT/'checkpoints'/'phase10b_sender_head_diagnostic.model.json';ck.write_text(json.dumps(head,indent=2)+'\n')
result['diagnostic_head_path']=str(ck.resolve());result['diagnostic_head_sha256']=hashlib.sha256(ck.read_bytes()).hexdigest()
out=OUT/'probes'/'sender_head_training_heldout.json';out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('sample_metadata','paired_cue_counterfactuals')},indent=2))

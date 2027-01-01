#!/usr/bin/env python3
"""Tune only the existing seven-action output layer for A_RECEIVE_B.

Uses already collected published Java observations and the original grouped split.
The normalizer and MLP feature extractor remain frozen. The resulting model is a
Phase 10B candidate only; no inference path is modified.
"""
from __future__ import annotations
import datetime,hashlib,json,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
src=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_latest.model.json'
raw=OUT/'probes/receiver_head_training_heldout.json'
doc=json.loads(src.read_text());data=json.loads(raw.read_text())
started=datetime.datetime.now(datetime.timezone.utc).isoformat();t0=time.time()
train_seeds=set(data['training_seed_groups']);held_seeds=set(data['heldout_seed_groups'])
assert train_seeds.isdisjoint(held_seeds)
samples=data['sample_metadata']
tr=[s for s in samples if s['seed'] in train_seeds];ev=[s for s in samples if s['seed'] in held_seeds]
assert len(tr)==len(ev)==64
assert all(s['observation'][90]==1.0 for s in tr+ev)
assert all(s['label'] in (0,1) for s in tr+ev)
offset=np.asarray(doc['input_offset'],dtype=np.float64);scale=np.asarray(doc['input_scale'],dtype=np.float64)
W1=np.asarray(doc['W1'],dtype=np.float64);b1=np.asarray(doc['b1'],dtype=np.float64)
def hidden(rows):
    x=(np.asarray([s['observation'] for s in rows],dtype=np.float64)-offset)*scale
    return np.tanh(x@W1.T+b1)
Ht=hidden(tr);He=hidden(ev)
# Existing seven-action output-layer shape and initialization are retained.
W=np.asarray(doc['W2'],dtype=np.float64).copy();b=np.asarray(doc['b2'],dtype=np.float64).copy()
yt=np.asarray([2 if s['label']==0 else 1 for s in tr],dtype=np.int64)
ye=np.asarray([2 if s['label']==0 else 1 for s in ev],dtype=np.int64)
assert np.bincount(yt,minlength=7)[[1,2]].tolist()==[32,32]
assert np.bincount(ye,minlength=7)[[1,2]].tolist()==[32,32]
lr=.01;beta1=.9;beta2=.999;eps=1e-8;l2=1e-5
mW=np.zeros_like(W);vW=np.zeros_like(W);mb=np.zeros_like(b);vb=np.zeros_like(b);trace=[]
for step in range(1,2501):
    logits=Ht@W.T+b;logp=logits-np.max(logits,axis=1,keepdims=True)
    p=np.exp(np.clip(logp,-60,60));p/=p.sum(axis=1,keepdims=True)
    loss=-np.mean(np.log(np.clip(p[np.arange(len(yt)),yt],1e-12,1.0)))+.5*l2*np.sum(W*W)
    p[np.arange(len(yt)),yt]-=1.0;p/=len(yt)
    gW=p.T@Ht+l2*W;gb=p.sum(axis=0)
    mW=beta1*mW+(1-beta1)*gW;vW=beta2*vW+(1-beta2)*gW*gW
    mb=beta1*mb+(1-beta1)*gb;vb=beta2*vb+(1-beta2)*gb*gb
    W-=lr*(mW/(1-beta1**step))/(np.sqrt(vW/(1-beta2**step))+eps)
    b-=lr*(mb/(1-beta1**step))/(np.sqrt(vb/(1-beta2**step))+eps)
    if step in (1,100,500,1000,1500,2000,2500):trace.append({'step':step,'loss':float(loss)})
def soft(z):
    z=z-np.max(z,axis=1,keepdims=True);q=np.exp(np.clip(z,-60,60));return q/q.sum(axis=1,keepdims=True)
pt=soft(Ht@W.T+b);pe=soft(He@W.T+b);pred=pe.argmax(axis=1);trainpred=pt.argmax(axis=1)
def conf(y,pred):return [[int(np.sum((y==a)&(pred==q))) for q in (2,1)] for a in (2,1)]
def action(i):return {1:'APPROACH',2:'RETREAT'}.get(int(i),f'ACTION_{int(i)}')
byseed={}
for i,s in enumerate(ev):byseed.setdefault(s['seed'],{})[s['branch']]={'idx':i,'label':s['label']}
paired=[]
for seed,pair in sorted(byseed.items()):
    assert set(pair)=={'west','east'}
    wi=pair['west']['idx'];ei=pair['east']['idx']
    paired.append({'seed':seed,'west_action':action(pred[wi]),'east_action':action(pred[ei]),
       'west_probabilities':pe[wi].tolist(),'east_probabilities':pe[ei].tolist(),
       'action_changed':int(pred[wi])!=int(pred[ei]),
       'max_probability_delta':float(np.max(np.abs(pe[wi]-pe[ei])))})
candidate=dict(doc);candidate['W2']=W.tolist();candidate['b2']=b.tolist()
candidate['model_id']='phase10b_receiver_output_layer_candidate';candidate['model_version']='phase10b-receiver-head-diagnostic-v1'
candidate['selection_rationale']='Phase10B output-layer-only receiver diagnostic; not production validated'
candidate['metadata']={**doc.get('metadata',{}),'phase10b_receiver_output_layer_training':True,
    'source_checkpoint_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),
    'training_data':'receiver_head_training_heldout.json; Java-published forced-branch observations; grouped seed split'}
params={k:candidate[k] for k in ('input_offset','input_scale','W1','b1','W2','b2','Wv','bv')}
candidate['parameters_sha256']=hashlib.sha256(json.dumps(params,sort_keys=True,separators=(',',':')).encode()).hexdigest()
ck=OUT/'checkpoints/phase10b_receiver_output_layer_candidate.model.json';ck.write_text(json.dumps(candidate,indent=2)+'\n')
result={'experiment_id':'phase10b_receiver_existing_7action_output_layer_balanced_32x2',
 'started_utc':started,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_seconds':time.time()-t0,
 'source_checkpoint':str(src.resolve()),'source_checkpoint_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),
 'candidate_checkpoint':str(ck.resolve()),'candidate_checkpoint_sha256':hashlib.sha256(ck.read_bytes()).hexdigest(),
 'training_seed_count':len(train_seeds),'heldout_seed_count':len(held_seeds),'training_observations':len(tr),'heldout_observations':len(ev),
 'training_branch_counts':{'west':sum(s['label']==0 for s in tr),'east':sum(s['label']==1 for s in tr)},
 'heldout_branch_counts':{'west':sum(s['label']==0 for s in ev),'east':sum(s['label']==1 for s in ev)},
 'training_steps':2500,'changed_parameters':['W2','b2'],'frozen_parameters':['input_offset','input_scale','W1','b1','Wv','bv'],
 'training_accuracy':float(np.mean(trainpred==yt)),'heldout_accuracy':float(np.mean(pred==ye)),
 'heldout_confusion_actual_west_east_pred_west_east':conf(ye,pred),
 'heldout_action_distribution':{action(i):int(np.sum(pred==i)) for i in range(7)},
 'paired_counterfactuals':paired,'paired_action_change_rate':float(np.mean([p['action_changed'] for p in paired])),
 'paired_mean_max_probability_delta':float(np.mean([p['max_probability_delta'] for p in paired])),
 'loss_trace':trace,'receiver_observations_are_actual_java_published':True,
 'B_branch_forced_only_when_generating_supervised_training_examples':True,
 'B_branch_forced_during_candidate_inference':False,'runtime_path_changed':False,
 'original_policy_heldout_action_distribution':data['original_frozen_policy_heldout_action_distribution'],
 'two_action_diagnostic_head_accuracy':data['heldout_accuracy'],
 'two_action_head_path':data['diagnostic_head_path'],'two_action_head_sha256':data['diagnostic_head_sha256'],
 'sample_seed_split':{'train':sorted(train_seeds),'heldout':sorted(held_seeds)}}
out=OUT/'probes/receiver_output_layer_candidate_heldout.json';out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))

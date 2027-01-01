#!/usr/bin/env python3
"""Targeted Phase 10B output-head update for the A→B SUBSTRATE_ONLY gap."""
from __future__ import annotations
import argparse,datetime,hashlib,json,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3];P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
OUT=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis';sys.path.insert(0,str(P10/'scripts'))
ap=argparse.ArgumentParser();ap.add_argument('--seed-base',type=int,default=61999000)
ap.add_argument('--head-seed',type=int,default=101001);ap.add_argument('--suffix',default='')
args=ap.parse_args()
from phase10_core import Bridge,classpath
from evaluate_phase10 import run_batch
def bit(seed,role):
    z=(int(seed)+0x9E3779B97F4A7C15*(role+1))&((1<<64)-1)
    z=((z^(z>>30))*0xBF58476D1CE4E5B9)&((1<<64)-1);z=((z^(z>>27))*0x94D049BB133111EB)&((1<<64)-1);z^=z>>31
    return z&1
counts={(sp,a,b):0 for sp in ('train','heldout') for a in (0,1) for b in (0,1)}
groups={'train':[],'heldout':[]}
for seed in range(args.seed_base,args.seed_base+3000):
    pair=(bit(seed,0),bit(seed,1))
    if counts[('train',*pair)]<8:counts[('train',*pair)]+=1;groups['train'].append(seed)
    elif counts[('heldout',*pair)]<8:counts[('heldout',*pair)]+=1;groups['heldout'].append(seed)
    if len(groups['train'])==len(groups['heldout'])==32:break
assert all(v==8 for v in counts.values()) and set(groups['train']).isdisjoint(groups['heldout'])
source=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_latest.model.json'
doc=json.loads(source.read_text());source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
bridge=Bridge(classpath());samples=[];started=datetime.datetime.now(datetime.timezone.utc).isoformat();t0=time.time()
try:
    for condition in ('FULL','SUBSTRATE_ONLY'):
        for direction,send_stage,recv_stage,obs_key in (('A_TO_B',0,2,'receiver_b_observation'),('B_TO_A',4,5,'receiver_a_observation')):
            for split,seeds in groups.items():
                retreat=run_batch(bridge,doc,condition,seeds,'standard',0,{send_stage:2})
                approach=run_batch(bridge,doc,condition,seeds,'standard',0,{send_stage:1})
                for arm,rows,label in (('retreat',retreat,2),('approach',approach,1)):
                    peers=approach if arm=='retreat' else retreat
                    for row,peer in zip(rows,peers):
                        s=row['stages'][send_stage];r=row['stages'][recv_stage];obs=np.asarray(row[obs_key],dtype=np.float64)
                        if not np.array_equal(obs[:18],np.asarray(peer[obs_key],dtype=np.float64)[:18]):raise RuntimeError('ordinary mismatch')
                        if not s['contribution_accepted'] or not s['contribution_published']:raise RuntimeError('send not published')
                        if r['observation_epoch']<s['published_epoch']:raise RuntimeError('stale receiver epoch')
                        if condition=='FULL' and s['contribution_id'] not in r['observed_contribution_ids']:raise RuntimeError('FULL exact ID missing')
                        samples.append({'seed':row['seed'],'split':split,'condition':condition,'direction':direction,
                          'branch':arm,'label':label,'observation':obs.tolist(),'contribution_id':s['contribution_id'],
                          'origin_chunk':s['origin_chunk'],'contributor_uuid':s['contributor_uuid'],
                          'published_epoch':s['published_epoch'],'receiver_observation_epoch':r['observation_epoch'],
                          'observed_ids':r['observed_contribution_ids'],'published_id_visible':s['contribution_id'] in r['observed_contribution_ids']})
finally:bridge.close()
assert len(samples)==512
suffix=('_'+args.suffix) if args.suffix else ''
data_path=OUT/'probes'/f'substrate_only_receiver_samples{suffix}.json'
data={'experiment_id':'phase10b_receiver_samples_full_substrate_only_both_directions','seed_groups':groups,
 'joint_bit_counts':{f'{sp}_{a}{b}':counts[(sp,a,b)] for sp in ('train','heldout') for a in (0,1) for b in (0,1)},
 'source_checkpoint_sha256':source_sha,'samples':samples}
data_path.write_text(json.dumps(data,indent=2)+'\n')
sender=json.loads((OUT/'probes/sender_head_training_heldout.json').read_text())
tr_s=[x for x in sender['sample_metadata'] if x['seed'] in set(sender['training_seed_groups'])]
ev_s=[x for x in sender['sample_metadata'] if x['seed'] in set(sender['heldout_seed_groups'])]
tr_r=[x for x in samples if x['split']=='train'];ev_r=[x for x in samples if x['split']=='heldout']
assert len(tr_s)==len(ev_s)==32 and len(tr_r)==len(ev_r)==256
offset=np.asarray(doc['input_offset']);scale=np.asarray(doc['input_scale']);W1=np.asarray(doc['W1']);b1=np.asarray(doc['b1'])
def hbatch(observations):
    x=(np.asarray(observations,dtype=np.float64)-offset)*scale;return np.tanh(x@W1.T+b1)
tr_obs=[x['observation'] for x in tr_s]+[x['observation'] for x in tr_r]
tr_y=[2 if x['cue']==.2 else 1 for x in tr_s]+[x['label'] for x in tr_r]
ev_obs=[x['observation'] for x in ev_s]+[x['observation'] for x in ev_r]
ev_y=[2 if x['cue']==.2 else 1 for x in ev_s]+[x['label'] for x in ev_r]
Ht=hbatch(tr_obs);He=hbatch(ev_obs);yt=np.asarray(tr_y);ye=np.asarray(ev_y)
assert len(yt)==len(ye)==288 and np.bincount(yt,minlength=7)[[1,2]].tolist()==[144,144]
random=np.random.RandomState(args.head_seed)
W=np.asarray(doc['W2'],dtype=np.float64).copy()+random.normal(0,.01,np.asarray(doc['W2']).shape)
b=np.asarray(doc['b2'],dtype=np.float64).copy()+random.normal(0,.01,np.asarray(doc['b2']).shape)
lr=.01;bt1=.9;bt2=.999;eps=1e-8;l2=1e-5;mW=np.zeros_like(W);vW=np.zeros_like(W);mb=np.zeros_like(b);vb=np.zeros_like(b);trace=[]
def sm(z):z=z-np.max(z,axis=1,keepdims=True);q=np.exp(np.clip(z,-60,60));return q/q.sum(axis=1,keepdims=True)
for step in range(1,2501):
    p=sm(Ht@W.T+b);loss=-np.mean(np.log(np.clip(p[np.arange(len(yt)),yt],1e-12,1)))+.5*l2*np.sum(W*W)
    p[np.arange(len(yt)),yt]-=1;p/=len(yt);gW=p.T@Ht+l2*W;gb=p.sum(axis=0)
    mW=bt1*mW+(1-bt1)*gW;vW=bt2*vW+(1-bt2)*gW*gW;mb=bt1*mb+(1-bt1)*gb;vb=bt2*vb+(1-bt2)*gb*gb
    W-=lr*(mW/(1-bt1**step))/(np.sqrt(vW/(1-bt2**step))+eps);b-=lr*(mb/(1-bt1**step))/(np.sqrt(vb/(1-bt2**step))+eps)
    if step in (1,100,500,1000,1500,2000,2500):trace.append({'step':step,'loss':float(loss)})
pred=sm(He@W.T+b).argmax(axis=1)
candidate=dict(doc);candidate['W2']=W.tolist();candidate['b2']=b.tolist()
candidate['model_id']='phase10b_integrated_substrate_only_recovered_output_candidate'
candidate['model_version']='phase10b-substrate-only-output-recovery-v1'
candidate['selection_rationale']='Phase10B seven-action output layer trained on balanced sender and FULL/SUBSTRATE_ONLY receiver examples'
candidate['metadata']={**doc.get('metadata',{}),'phase10b_substrate_only_receiver_recovery':True,
 'source_checkpoint_sha256':source_sha,'normalizer_unchanged':True,'feature_extractor_unchanged':True,
 'runtime_evaluator_inputs':False,'forced_branch_at_inference':False}
params={k:candidate[k] for k in ('input_offset','input_scale','W1','b1','W2','b2','Wv','bv')}
candidate['parameters_sha256']=hashlib.sha256(json.dumps(params,sort_keys=True,separators=(',',':')).encode()).hexdigest()
ck=OUT/'checkpoints'/f'phase10b_substrate_only_recovered_candidate{suffix}.model.json';ck.write_text(json.dumps(candidate,indent=2)+'\n')
per={}
for direction in ('A_TO_B','B_TO_A'):
    per[direction]={}
    for condition in ('FULL','SUBSTRATE_ONLY'):
        ix=[i for i,x in enumerate(ev_r) if x['direction']==direction and x['condition']==condition]
        jx=[32+i for i in ix];truth=np.asarray([ev_r[i]['label'] for i in ix])
        per[direction][condition]={'n':len(ix),'accuracy':float(np.mean(pred[jx]==truth)),
          'retreat':int(np.sum(pred[jx]==2)),'approach':int(np.sum(pred[jx]==1))}
result={'experiment_id':'phase10b_substrate_only_receiver_recovery_head'+suffix,'head_training_seed':args.head_seed,
 'started_utc':started,
 'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_seconds':time.time()-t0,
 'source_checkpoint_sha256':source_sha,'candidate_path':str(ck.resolve()),'candidate_sha256':hashlib.sha256(ck.read_bytes()).hexdigest(),
 'receiver_samples_path':str(data_path.resolve()),'receiver_samples_sha256':hashlib.sha256(data_path.read_bytes()).hexdigest(),
 'changed_parameters':['W2','b2'],'frozen_parameters':['input_offset','input_scale','W1','b1','Wv','bv'],
 'training_examples':len(yt),'heldout_examples':len(ye),'training_steps':2500,
 'training_accuracy':float(np.mean(sm(Ht@W.T+b).argmax(axis=1)==yt)),
 'heldout_sender_accuracy':float(np.mean(pred[:32]==ye[:32])),
 'heldout_receiver_by_direction_condition':per,
 'confusion_actual_retreat_approach_pred_retreat_approach':[[int(np.sum((ye==a)&(pred==q))) for q in (2,1)] for a in (2,1)],
 'normalizer_unchanged':True,'feature_extractor_unchanged':True,'receiver_actions_not_forced':True,
 'forced_sender_branch_only_for_supervised_sample_generation':True,'forced_branch_during_inference':False,
 'loss_trace':trace,'sample_records':samples}
out=OUT/'probes'/f'substrate_only_receiver_recovery{suffix}.json';out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='sample_records'},indent=2))

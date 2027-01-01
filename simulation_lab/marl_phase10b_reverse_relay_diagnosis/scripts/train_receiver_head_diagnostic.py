#!/usr/bin/env python3
"""Train only a diagnostic A_RECEIVE_B linear head on balanced forced-branch data.

Java remains authoritative for the episode, sink, contribution, epoch publication, and
receiver observations. The original Phase 10 normalizer/trunk/checkpoint are read-only.
"""
from __future__ import annotations
import datetime,hashlib,json,subprocess,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
OUT=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
sys.path.insert(0,str(P10/'scripts'))
from phase10_core import Bridge,classpath,forward,softmax
from evaluate_phase10 import run_batch

MASK=(1<<64)-1
def private_bit(seed,role):
    z=(int(seed)+0x9E3779B97F4A7C15*(role+1))&MASK
    z=((z^(z>>30))*0xBF58476D1CE4E5B9)&MASK
    z=((z^(z>>27))*0x94D049BB133111EB)&MASK
    z^=z>>31
    return z&1

# Exactly eight seeds per private-bit pair in each split; the pair is the split unit.
counts={(split,a,b):0 for split in ('train','heldout') for a in (0,1) for b in (0,1)}
seed_groups={'train':[],'heldout':[]}
for seed in range(30777000,30779000):
    a,b=private_bit(seed,0),private_bit(seed,1)
    if counts[('train',a,b)]<8:
        counts[('train',a,b)]+=1;seed_groups['train'].append(seed)
    elif counts[('heldout',a,b)]<8:
        counts[('heldout',a,b)]+=1;seed_groups['heldout'].append(seed)
    if len(seed_groups['train'])==32 and len(seed_groups['heldout'])==32:break
assert all(v==8 for v in counts.values()) and len(seed_groups['train'])==len(seed_groups['heldout'])==32

model_path=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_latest.model.json'
model_bytes=model_path.read_bytes();model_sha=hashlib.sha256(model_bytes).hexdigest();doc=json.loads(model_bytes)
started=datetime.datetime.now(datetime.timezone.utc).isoformat();t0=time.time()
bridge=Bridge(classpath())
def gather(seeds):
    # The only intervention is B's sender branch. A_RECEIVE_B remains learned in rows.
    west=run_batch(bridge,doc,'FULL',seeds,'standard',0,{4:2})
    east=run_batch(bridge,doc,'FULL',seeds,'standard',0,{4:1})
    samples=[]
    for w,e in zip(west,east):
        assert w['seed']==e['seed']
        for row,branch in ((w,'west'),(e,'east')):
            s=row['stages'][4];r=row['stages'][5];obs=np.asarray(row['receiver_a_observation'],dtype=np.float64)
            expected=[-1,0] if branch=='west' else [1,0]
            if not s['contribution_accepted'] or not s['contribution_published']:
                raise RuntimeError(f"send failed: seed={row['seed']} branch={branch}")
            if s['origin_chunk']!=expected or s['contributor_uuid']!=row['agent_b_uuid']:
                raise RuntimeError(f"source provenance mismatch: seed={row['seed']} branch={branch}")
            if s['contribution_id'] not in r['observed_contribution_ids']:
                raise RuntimeError(f"receiver missed exact contribution ID: seed={row['seed']} branch={branch}")
            if r['observation_epoch']<s['published_epoch']:
                raise RuntimeError(f"receiver epoch is stale: seed={row['seed']} branch={branch}")
            samples.append({'seed':row['seed'],'private_bits':row['evaluator_bits'],'branch':branch,
                'label':0 if branch=='west' else 1,'observation':obs,
                'original_probabilities':np.asarray(r['raw_probabilities'],dtype=np.float64),
                'original_action':int(r['selected_action']),'contributor_uuid':s['contributor_uuid'],
                'contribution_id':int(s['contribution_id']),'origin_chunk':s['origin_chunk'],
                'published_epoch':int(s['published_epoch']),'receiver_observation_epoch':int(r['observation_epoch']),
                'observed_ids':r['observed_contribution_ids']})
    return samples
try:
    train=gather(seed_groups['train']);held=gather(seed_groups['heldout'])
finally:bridge.close()

# Frozen Phase 10 normalizer and frozen tanh feature extractor.
def hidden(sample):
    z,_=forward({k:np.asarray(doc[k],dtype=np.float64) for k in ('W1','b1','W2','b2','Wv','bv')},
                sample['observation'],np.asarray(doc['input_offset']),np.asarray(doc['input_scale']))
    x=(sample['observation']-np.asarray(doc['input_offset']))*np.asarray(doc['input_scale'])
    return np.tanh(x@np.asarray(doc['W1'],dtype=np.float64).T+np.asarray(doc['b1'],dtype=np.float64))
Ht=np.asarray([hidden(s) for s in train]);yt=np.asarray([s['label'] for s in train],dtype=np.int64)
He=np.asarray([hidden(s) for s in held]);ye=np.asarray([s['label'] for s in held],dtype=np.int64)
assert len(train)==len(held)==64 and np.bincount(yt,minlength=2).tolist()==[32,32] and np.bincount(ye,minlength=2).tolist()==[32,32]

# New two-action receiver-only head. It is diagnostic, not installed in the production model.
rng=np.random.RandomState(10_240_501);W=rng.normal(0,0.01,(2,Ht.shape[1]));b=np.zeros(2);lr=.08;l2=.001;loss_trace=[]
for step in range(2500):
    logits=Ht@W.T+b;p=softmax(logits);onehot=np.eye(2)[yt]
    loss=-np.mean(np.log(np.clip(p[np.arange(len(yt)),yt],1e-12,1.0)))+.5*l2*float(np.sum(W*W))
    grad=(p-onehot)/len(yt)
    W-=lr*(grad.T@Ht+l2*W);b-=lr*np.sum(grad,axis=0)
    if step in (0,99,499,999,1499,1999,2499):loss_trace.append({'step':step+1,'loss':float(loss)})

def head_prob(H):return softmax(H@W.T+b)
pt=head_prob(Ht);pe=head_prob(He);pred=np.argmax(pe,axis=1)
orig_policy_actions=np.asarray([np.argmax(s['original_probabilities']) for s in held])
orig_pred=np.asarray([0 if a==2 else 1 if a==1 else -1 for a in orig_policy_actions])
assert np.all(orig_pred>=0),"frozen A policy selected an action outside APPROACH/RETREAT in held-out data"

def action_name(i):return {0:'RETREAT',1:'APPROACH'}[int(i)]
def dist(actions):
    c=np.bincount(np.asarray(actions,dtype=int),minlength=2)
    return {'RETREAT':int(c[0]),'APPROACH':int(c[1]),'total':int(c.sum())}

def confusion(labels,predictions):
    return [[int(np.sum((labels==a)&(predictions==p))) for p in (0,1)] for a in (0,1)]
byseed={}
for i,s in enumerate(held):
    byseed.setdefault(s['seed'],{})[s['branch']]={'pred':int(pred[i]),'prob':pe[i].tolist(),
        'original_action':int(orig_policy_actions[i]),'original_prob':s['original_probabilities'].tolist()}
paired=[]
for seed,pair in sorted(byseed.items()):
    west=pair['west'];east=pair['east']
    paired.append({'seed':seed,'trained_west_action':action_name(west['pred']),
        'trained_east_action':action_name(east['pred']),
        'trained_action_changed':west['pred']!=east['pred'],
        'trained_east_probability_delta':float(abs(east['prob'][1]-west['prob'][1])),
        'original_west_action':int(west['original_action']),'original_east_action':int(east['original_action']),
        'original_action_changed':west['original_action']!=east['original_action']})
assert len(paired)==32
train_acc=float(np.mean(np.argmax(pt,axis=1)==yt));eval_acc=float(np.mean(pred==ye))
result={'experiment_id':'phase10b_receiver_head_seed_balanced_32x2',
 'started_utc':started,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'elapsed_seconds':time.time()-t0,'git_head':subprocess.run(['git','rev-parse','HEAD'],capture_output=True,text=True,check=True).stdout.strip(),
 'git_status':subprocess.run(['git','status','--short','--branch'],capture_output=True,text=True,check=True).stdout,
 'frozen_checkpoint_path':str(model_path),'frozen_checkpoint_sha256':model_sha,
 'normalizer_unchanged':True,'feature_extractor_unchanged':True,'receiver_only_head_trained':True,
 'diagnostic_head_type':'2-action linear softmax on frozen tanh hidden representation',
 'runtime_mapping_changed':False,'training_private_bit_joint_counts':{f'{a}{bb}':counts[('train',a,bb)] for a in (0,1) for bb in (0,1)},
 'heldout_private_bit_joint_counts':{f'{a}{bb}':counts[('heldout',a,bb)] for a in (0,1) for bb in (0,1)},
 'training_seed_groups':seed_groups['train'],'heldout_seed_groups':seed_groups['heldout'],
 'train_rows':len(train),'heldout_rows':len(held),'branch_counts_train':{'west':32,'east':32},'branch_counts_heldout':{'west':32,'east':32},
 'training_accuracy':train_acc,'heldout_accuracy':eval_acc,
 'heldout_accuracy_west':float(np.mean(pred[ye==0]==0)),'heldout_accuracy_east':float(np.mean(pred[ye==1]==1)),
 'heldout_confusion_actual_west_east_pred_west_east':confusion(ye,pred),
 'original_frozen_policy_heldout_action_distribution':dist(orig_pred),
 'diagnostic_head_heldout_action_distribution':dist(pred),
 'paired_counterfactuals':paired,
 'paired_counterfactual_action_change_rate':float(np.mean([x['trained_action_changed'] for x in paired])),
 'original_policy_paired_action_change_rate':float(np.mean([x['original_action_changed'] for x in paired])),
 'paired_counterfactual_mean_abs_probability_delta':float(np.mean([x['trained_east_probability_delta'] for x in paired])),
 'loss_trace':loss_trace,
 'provenance_checks':{'all_contributions_accepted_published_exact_id_visible_epoch_consistent':True,
                      'A_action_unforced':True,'B_branch_only_intervention':True},
 'sample_metadata':[{'seed':s['seed'],'branch':s['branch'],'label':s['label'],'private_bits':s['private_bits'],
     'contributor_uuid':s['contributor_uuid'],'contribution_id':s['contribution_id'],'origin_chunk':s['origin_chunk'],
     'published_epoch':s['published_epoch'],'receiver_observation_epoch':s['receiver_observation_epoch'],
     'observed_contribution_ids':s['observed_ids'],'observation':s['observation'].tolist(),
     'original_probabilities':s['original_probabilities'].tolist(),'original_action':s['original_action']} for s in train+held]}

head={'schema':'utd-marl-phase10b-diagnostic-receiver-head-v1','not_for_production':True,
      'frozen_checkpoint_sha256':model_sha,'hidden_size':int(Ht.shape[1]),'actions':['RETREAT','APPROACH'],
      'training_seed_groups':seed_groups['train'],'heldout_seed_groups':seed_groups['heldout'],
      'W':W.tolist(),'b':b.tolist(),'training_accuracy':train_acc,'heldout_accuracy':eval_acc,
      'normalizer_unchanged':True,'feature_extractor_unchanged':True}
ckdir=OUT/'checkpoints';ckdir.mkdir(parents=True,exist_ok=True)
ckpath=ckdir/'phase10b_receiver_head_diagnostic.model.json';ckpath.write_text(json.dumps(head,indent=2)+'\n')
result['diagnostic_head_path']=str(ckpath);result['diagnostic_head_sha256']=hashlib.sha256(ckpath.read_bytes()).hexdigest()
resultpath=OUT/'probes'/'receiver_head_training_heldout.json';resultpath.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('sample_metadata','paired_counterfactuals')},indent=2))

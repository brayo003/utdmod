#!/usr/bin/env python3
"""Small forced-branch data diagnostic for A_RECEIVE_B; classifier is not a policy."""
from __future__ import annotations
import json,sys,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
sys.path.insert(0,str(P10/'scripts'))
from phase10_core import Bridge,classpath
from evaluate_phase10 import run_batch

MASK=(1<<64)-1
def bit(seed,role):
    z=(int(seed)+0x9E3779B97F4A7C15*(role+1))&MASK
    z=((z^(z>>30))*0xBF58476D1CE4E5B9)&MASK
    z=((z^(z>>27))*0x94D049BB133111EB)&MASK
    z^=z>>31
    return z&1
# Exactly 8 examples of each private-bit pair; this is a diagnostic, not final eval.
counts={(a,b):0 for a in (0,1) for b in (0,1)};seeds=[]
for seed in range(30677000,30678000):
    pair=(bit(seed,0),bit(seed,1))
    if counts[pair]<8:
        counts[pair]+=1;seeds.append(seed)
    if all(v==8 for v in counts.values()):break
assert len(seeds)==32 and all(v==8 for v in counts.values())
model=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_latest.model.json'
doc=json.loads(model.read_text());bridge=Bridge(classpath())
try:
    west=run_batch(bridge,doc,'FULL',seeds,'standard',0,{4:2})
    east=run_batch(bridge,doc,'FULL',seeds,'standard',0,{4:1})
finally:bridge.close()
X=[];Y=[];groups=[];rows=[]
for w,e in zip(west,east):
    assert w['seed']==e['seed']
    for row,label in ((w,0),(e,1)):
        s=row['stages'][4];r=row['stages'][5];obs=np.asarray(row['receiver_a_observation'],dtype=np.float64)
        assert s['contribution_accepted'] and s['contribution_published']
        assert s['contribution_id'] in r['observed_contribution_ids']
        assert r['observation_epoch']>=s['published_epoch']
        assert s['origin_chunk']==([-1,0] if label==0 else [1,0])
        X.append(obs);Y.append(label);groups.append(row['seed'])
        rows.append({'seed':row['seed'],'A_bit':row['evaluator_bits'][0],'B_bit':row['evaluator_bits'][1],
          'forced_B_branch':'west' if label==0 else 'east','contribution_id':s['contribution_id'],
          'contributor_uuid':s['contributor_uuid'],'origin_chunk':s['origin_chunk'],
          'published_epoch':s['published_epoch'],'A_observation_epoch':r['observation_epoch'],
          'observed_exact_contribution_id':True,'ordinary_features':obs[:18].tolist(),
          'receiver_probabilities':r['raw_probabilities'],'receiver_action':r['selected_action'],
          'receiver_arrival':r['arrival'],'observation':obs.tolist()})
X=np.asarray(X);Y=np.asarray(Y);groups=np.asarray(groups)

# Diagnostic regularized binary linear readout, split by seed so paired branches never cross folds.
def fit_predict(train,test,features,steps=1200,lr=.15,l2=.01):
    a=X[train][:,features];b=X[test][:,features]
    mu=a.mean(0);sd=a.std(0);sd[sd<1e-6]=1.0;a=(a-mu)/sd;b=(b-mu)/sd
    w=np.zeros(a.shape[1]);bias=0.0
    for _ in range(steps):
        z=np.clip(a@w+bias,-30,30);p=1/(1+np.exp(-z));err=p-Y[train]
        w-=lr*((a.T@err)/len(train)+l2*w);bias-=lr*float(err.mean())
    p=1/(1+np.exp(-np.clip(b@w+bias,-30,30)))
    return (p>=.5).astype(int),p

folds=[]
unique=np.asarray(sorted(set(groups)));chunks=np.array_split(unique,8)
feature_sets={'phase9_spatial_channels':np.arange(55,85),'legacy_published_substrate':np.arange(18,48),
              'ordinary_and_stage_control':np.r_[0:18,85:91]}
for fold,held in enumerate(chunks):
    test=np.where(np.isin(groups,held))[0];train=np.where(~np.isin(groups,held))[0]
    record={'fold':fold,'held_seed_count':len(held),'test_rows':len(test)}
    for name,features in feature_sets.items():
        pred,_=fit_predict(train,test,features)
        record[name+'_accuracy']=float(np.mean(pred==Y[test]))
    folds.append(record)
result={'diagnostic':'Stage 5 receiver-only feature learnability under forced B branch variation',
 'evidence_class':'headless_java_sink_publication_observation; receiver actions were not forced',
 'model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'seeds':seeds,
 'private_bit_joint_counts':{f'{a}{b}':counts[(a,b)] for a in (0,1) for b in (0,1)},
 'paired_branch_observation_count':len(rows),'branch_sample_count':{'west':32,'east':32},
 'original_policy_receiver_action_counts':{'west':sum(x['receiver_action']==2 for x in rows[::2]),
                                           'east':sum(x['receiver_action']==2 for x in rows[1::2])},
 'cross_validation':'8-fold grouped by episode seed; both paired branches held together',
 'folds':folds,'mean_cross_validation_accuracy':{name:float(np.mean([f[name+'_accuracy'] for f in folds])) for name in feature_sets},
 'raw_observations':rows,
 'interpretation':'linear classifiers are diagnostic probes only and are not deployed action mappings'}
out=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis/probes/receiver_separability_32_pairs.json'
out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='raw_observations'},indent=2))

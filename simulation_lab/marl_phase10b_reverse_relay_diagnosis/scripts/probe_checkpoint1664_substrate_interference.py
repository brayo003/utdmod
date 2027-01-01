#!/usr/bin/env python3
"""Evaluate B cue action under read-only substrate-feature interventions."""
import datetime,glob,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate';OUT=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
checkpoint=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_seed101001_episode001664.model.json'
raw=Path(sorted(glob.glob(str(OUT/'training/phase10b_ppo_stage_gradient_probe_ppo_checkpoint_1664_4x64_*_episodes.jsonl')))[-1])
doc=json.loads(checkpoint.read_text());rows=[json.loads(x) for x in raw.open()][:64]
obs=np.asarray([r['stages'][4]['observation'] for r in rows],dtype=np.float64)
bits=np.asarray([r['bits'][1] for r in rows],dtype=np.int64)
offset=np.asarray(doc['input_offset']);scale=np.asarray(doc['input_scale'])
W1=np.asarray(doc['W1']);b1=np.asarray(doc['b1']);W2=np.asarray(doc['W2']);b2=np.asarray(doc['b2'])
normalized=(obs-offset)*scale
conditions={}
for name in ('ACTUAL','SUBSTRATE_ZEROED_18_84','SUBSTRATE_CLIPPED_PLUS_MINUS_3'):
    x=normalized.copy()
    if name=='SUBSTRATE_ZEROED_18_84':x[:,18:85]=0.0
    elif name=='SUBSTRATE_CLIPPED_PLUS_MINUS_3':x[:,18:85]=np.clip(x[:,18:85],-3.0,3.0)
    z=x@W1.T+b1;h=np.tanh(z);logits=h@W2.T+b2;logits-=np.max(logits,axis=1,keepdims=True)
    prob=np.exp(np.clip(logits,-60,60));prob/=np.sum(prob,axis=1,keepdims=True);act=prob.argmax(axis=1)
    conditions[name]={'accuracy_by_private_bit':{str(b):float(np.mean(act[bits==b]==(1 if b else 2))) for b in (0,1)},
      'action_counts_by_private_bit':{str(b):{str(a):int(np.sum(act[bits==b]==a)) for a in range(7)} for b in (0,1)},
      'mean_probabilities_by_private_bit':{str(b):prob[bits==b].mean(axis=0).tolist() for b in (0,1)},
      'hidden_tanh_abs_ge_0_99_fraction':float(np.mean(np.abs(h)>=.99)),
      'hidden_preactivation_absolute_max':float(np.max(np.abs(z))),
      'normalized_input_absolute_max':float(np.max(np.abs(x))),
      'changed_normalized_indices':list(range(18,85)) if name!='ACTUAL' else []}
result={'experiment_id':'phase10b_checkpoint1664_substrate_input_interference_probe',
 'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'checkpoint_path':str(checkpoint.resolve()),'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
 'raw_rollout_path':str(raw.resolve()),'raw_rollout_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),
 'sample_count':len(rows),'private_bit_counts':{'0':int(np.sum(bits==0)),'1':int(np.sum(bits==1))},
 'observation_schema_dimension':91,'cue_feature':14,'stage_feature':89,
 'interventions_affect_only_normalized_substrate_slice_18_84':True,
 'normalizer_checkpoint_and_weights_unchanged':True,'conditions':conditions}
out=OUT/'probes'/'checkpoint1664_substrate_interference.json';out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))

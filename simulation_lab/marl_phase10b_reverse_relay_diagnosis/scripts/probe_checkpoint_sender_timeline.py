#!/usr/bin/env python3
"""Read-only timeline probe of B sender mapping across saved 30k PPO checkpoints."""
import datetime,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
OUT=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
from sys import path
path.insert(0,str(P10/'scripts'))
from phase10_core import forward,softmax

run=P10/'training/episodes/phase10_seed101001_20270101T184835Z.jsonl'
rows=[]
for line in run.open():
    r=json.loads(line);bit=int(r['private_bits_evaluator_only'][1])
    if sum(x['private_bits_evaluator_only'][1]==bit for x in rows)<16:rows.append(r)
    if len(rows)==32:break
assert len(rows)==32 and all(sum(r['private_bits_evaluator_only'][1]==b for r in rows)==16 for b in (0,1))

def infer(doc,obs):
    m={k:np.asarray(doc[k],dtype=np.float64) for k in ('W1','b1','W2','b2','Wv','bv')}
    z,_=forward(m,obs,np.asarray(doc['input_offset']),np.asarray(doc['input_scale']))
    return softmax(z)
ckdir=P10/'checkpoints/phase10_seed101001_20270101T184835Z'
checkpoints=[ckdir/'phase10_shared_seed101001_episode000064.model.json']+sorted(ckdir.glob('phase10_shared_seed101001_episode*.model.json'))[1:]
results=[]
for ck in checkpoints:
    doc=json.loads(ck.read_text());low=[];high=[];actual_ok=[];actual_actions=[];a_control=[]
    for row in rows:
        bobs=np.asarray(row['stages'][4]['observation_features'],dtype=np.float64).copy()
        lo=bobs.copy();hi=bobs.copy();lo[14]=.2;hi[14]=.9
        pl=infer(doc,lo);ph=infer(doc,hi);low.append(pl);high.append(ph)
        bit=int(row['private_bits_evaluator_only'][1]);actual=infer(doc,bobs)
        actual_actions.append(int(np.argmax(actual)))
        actual_ok.append(actual_actions[-1]==(1 if bit else 2))
        aobs=np.asarray(row['stages'][0]['observation_features'],dtype=np.float64).copy()
        abit=int(row['private_bits_evaluator_only'][0]);aobs[14]=.2 if abit==0 else .9
        a_control.append(int(np.argmax(infer(doc,aobs)))==(1 if abit else 2))
    low=np.asarray(low);high=np.asarray(high)
    results.append({'checkpoint':str(ck.relative_to(ROOT)),'episodes_done':int(json.loads(ck.read_text())['metadata']['episodes_done']),
      'checkpoint_sha256':hashlib.sha256(ck.read_bytes()).hexdigest(),
      'B_actual_cue_accuracy_on_fixed_32_observations':float(np.mean(actual_ok)),
      'B_actual_action_counts':{'RETREAT':int(np.sum(np.asarray(actual_actions)==2)),'APPROACH':int(np.sum(np.asarray(actual_actions)==1))},
      'B_p_lowcue_approach_mean':float(np.mean(low[:,1])),'B_p_highcue_approach_mean':float(np.mean(high[:,1])),
      'B_matched_action_change_rate':float(np.mean(low.argmax(axis=1)!=high.argmax(axis=1))),
      'B_matched_mean_abs_approach_probability_delta':float(np.mean(np.abs(low[:,1]-high[:,1]))),
      'A_positive_control_accuracy_same_contexts':float(np.mean(a_control))})
result={'experiment_id':'phase10b_readonly_saved_checkpoint_b_sender_timeline','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'training_run_raw_sha256':hashlib.sha256(run.read_bytes()).hexdigest(),'fixed_observation_count':len(rows),
 'private_bit_balance':{'0':16,'1':16},'intervention':'only target health feature 14 toggled on each stored B stage observation',
 'stage_bit_index':89,'checkpoints_evaluated':len(results),'results':results}
out=OUT/'probes'/'saved_checkpoint_b_sender_timeline_corrected.json';out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))

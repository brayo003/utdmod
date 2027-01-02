#!/usr/bin/env python3
"""Matched B target-health cue flips under stage-specific feature rules."""
import datetime,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
OUT=BASE/'stage_specific_interference'
FG=BASE/'feature_group_interference/phase10b_feature_group_interference_raw.json'
MATRIX=OUT/'phase10b_stage_specific_interference_summary.json'
CK=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate/checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_seed101001_episode001664.model.json'
F=json.loads(FG.read_text());D=json.loads(CK.read_text());Q=json.loads(MATRIX.read_text())
O=np.asarray(D['input_offset']);S=np.asarray(D['input_scale']);W1,b1,W2,b2=(np.asarray(D[k],dtype=np.float64) for k in ('W1','b1','W2','b2'))
ACT=sorted(F['group_map']['legacy_published_activation']['indices']+F['group_map']['utd_published_activation']['indices'])
LED=sorted(F['group_map']['ledger_other_contribution_total']['indices']+F['group_map']['ledger_target_magnitude']['indices'])
BOTH=sorted(set(ACT+LED));FULL=list(range(18,85))
RULES=Q['condition_rules']
obs=np.asarray([r['observation'] for r in F['raw_observations']['heldout_b_send']],dtype=np.float64)

def infer(x,cond):
 z=(x-O)*S;rule=RULES.get(cond,{})
 ix=rule.get('4',[])
 if cond=='J_FULL_SLICE_CLIP3_GLOBAL':z[18:85]=np.clip(z[18:85],-3,3)
 else:
  for j in ix:z[:,j]=0
 pre=z@W1.T+b1;h=np.tanh(pre);logits=h@W2.T+b2
 e=np.exp(np.clip(logits-logits.max(axis=-1,keepdims=True),-60,60));return logits,e/e.sum(axis=-1,keepdims=True),h,pre

rows={}
for cond in Q['full_sequential_episode_summary']:
 low=obs.copy();high=obs.copy();low[:,14]=.2;high[:,14]=.9
 zl,pl,hl,prel=infer(low,cond);zh,ph,hh,preh=infer(high,cond)
 al,ah=pl.argmax(axis=1),ph.argmax(axis=1)
 rows[cond]={'n_matched_contexts':len(obs),'lowcue_retreat_rate':float(np.mean(al==2)),
  'highcue_approach_rate':float(np.mean(ah==1)),'selected_action_changed':int(np.sum(al!=ah)),
  'mean_abs_approach_probability_delta':float(np.mean(np.abs(pl[:,1]-ph[:,1]))),
  'mean_abs_retreat_probability_delta':float(np.mean(np.abs(pl[:,2]-ph[:,2]))),
  'mean_high_minus_low_approach_logit':float(np.mean(zh[:,1]-zh[:,2]-(zl[:,1]-zl[:,2]))),
  'mean_high_minus_low_correct_probability':float(np.mean(ph[:,1]-pl[:,1])),
  'hidden_saturation_low_high':[float(np.mean(np.abs(hl)>=.99)),float(np.mean(np.abs(hh)>=.99))],
  'max_abs_preactivation_low_high':[float(np.max(np.abs(prel))),float(np.max(np.abs(preh)))]}
out={'experiment_id':'phase10b_stage_specific_matched_cue_flip_20270102','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'checkpoint_path':str(CK.relative_to(ROOT)),'checkpoint_sha256':hashlib.sha256(CK.read_bytes()).hexdigest(),
 'heldout_raw_path':str(FG.relative_to(ROOT)),'heldout_raw_sha256':hashlib.sha256(FG.read_bytes()).hexdigest(),
 'contexts':64,'cue_pairs_per_context':1,'intervention':'toggle only observation feature 14 from 0.20 to 0.90; stage remains B_PRIVATE_SEND; apply condition-specific mask only at stage 4',
 'results':rows}
path=OUT/'phase10b_stage_specific_cue_flip_probe.json';path.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'path':str(path.relative_to(ROOT)),'results':rows},indent=2))

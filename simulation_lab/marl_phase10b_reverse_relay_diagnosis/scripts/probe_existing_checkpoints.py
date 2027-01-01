#!/usr/bin/env python3
"""Read-only matched cue, normalisation, and hidden saturation probe for Phase 10 checkpoints."""
import json,hashlib
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'marl_phase10_reciprocal_substrate'/'scripts'))
from phase10_core import forward,softmax

ROOT=Path('simulation_lab/marl_phase10_reciprocal_substrate')
RUNS=[('seed101001','checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_latest.model.json','training/episodes/phase10_seed101001_20270101T184835Z.jsonl'),
      ('seed101002','checkpoints/phase10_seed101002_20270101T190520Z/phase10_shared_latest.model.json','training/episodes/phase10_seed101002_20270101T190520Z.jsonl')]
NAMES=['ordinary.target_health_frac','substrate/presence/UTD[18:84]']
ACTIONS=['HOLD','APPROACH','RETREAT','REPOSITION','AIM','FIRE','EVADE']

def make_labels():
    labels={i:f'ordinary[{i}]' for i in range(18)}
    labels[14]='ordinary.target_health_frac'
    blocks=['SELF','N','S','W','E'];base=['activation','memory','field_depth','baseline','resistance','unsupported']
    for b,n in enumerate(blocks):
        for f,name in enumerate(base):labels[18+6*b+f]=f'phase1.{n}.{name}'
    labels[48]='phase1.position_x';labels[49]='phase1.position_z'
    for b,n in enumerate(blocks):labels[50+b]=f'presence.{n}'
    feats=['activation','memory','contribution_total','threat','target','engagement']
    for b,n in enumerate(blocks):
        for f,name in enumerate(feats):labels[55+6*b+f]=f'phase9.{n}.{name}'
    for i,n in enumerate(['A_PRIVATE_SEND','A_RETURN','B_RECEIVE_A','B_RETURN','B_PRIVATE_SEND','A_RECEIVE_B']):labels[85+i]=f'stage.{n}'
    return labels
LABELS=make_labels()

def one(run):
    name,model_rel,episodes_rel=run;mp=ROOT/model_rel;ep=ROOT/episodes_rel
    doc=json.loads(mp.read_text())
    row=None
    with ep.open() as f:
        for line in f:
            candidate=json.loads(line)
            if candidate['stages'][0]['contribution_accepted']:
                row=candidate;break
    if row is None:raise RuntimeError(f'no accepted A contribution in {ep}')
    m={k:np.asarray(doc[k],dtype=np.float64) for k in ('W1','b1','W2','b2','Wv','bv')}
    offset=np.asarray(doc['input_offset'],dtype=np.float64);scale=np.asarray(doc['input_scale'],dtype=np.float64)
    # Recover the observed sample standard deviation only where the trainer used reciprocal std.
    std_est=np.full_like(scale,np.nan);mask=scale>1.000001;std_est[mask]=1.0/scale[mask]
    result={'checkpoint':str(mp),'checkpoint_sha256':hashlib.sha256(mp.read_bytes()).hexdigest(),
            'template_episode_id':row['episode_id'],'template_seed':row['seed'],'hidden_size':doc['hidden_size'],
            'A_send_contribution_accepted':row['stages'][0]['contribution_accepted'],
            'input_scale_summary':{'min':float(scale.min()),'median':float(np.median(scale)),'max':float(scale.max()),
                'max_substrate_scale_18_84':float(scale[18:85].max()),
                'indices_scale_gt_1e3':[{'index':int(i),'feature':LABELS[i],'scale':float(scale[i]),'std_estimate':float(1/scale[i])} for i in np.where(scale>1e3)[0]],
                'indices_scale_gt_1e5':[{'index':int(i),'feature':LABELS[i],'scale':float(scale[i]),'std_estimate':float(1/scale[i])} for i in np.where(scale>1e5)[0]]},
            'stages':{}}
    for stage in (0,4):
        template=np.asarray(row['stages'][stage]['observation_features'],dtype=np.float64)
        result['stages'][str(stage)]={'stage_name':row['stages'][stage]['stage_name'],
            'stage_indicator':int(np.argmax(template[85:91])),'cues':{}}
        for cue in (.2,.9):
            obs=template.copy();obs[14]=cue
            x=(obs-offset)*scale
            z=x@m['W1'].T+m['b1'];h=np.tanh(z);logits,_=forward(m,obs,offset,scale);p=softmax(logits)
            substrate=x[18:85]@m['W1'][:,18:85].T
            absx=np.abs(x)
            result['stages'][str(stage)]['cues'][str(cue)]={
                'cue_normalized':float(x[14]),'max_abs_normalized_input':float(absx.max()),
                'normalized_gt_10':int(np.sum(absx>10)),'normalized_gt_100':int(np.sum(absx>100)),
                'normalized_gt_1000':int(np.sum(absx>1000)),
                'largest_normalized_features':[{'index':int(i),'feature':LABELS[i],'value':float(x[i]),'scale':float(scale[i])} for i in np.argsort(absx)[-8:][::-1]],
                'hidden_preactivation_abs_max':float(np.max(np.abs(z))),
                'hidden_abs_preactivation_ge_3':float(np.mean(np.abs(z)>=3)),
                'hidden_abs_preactivation_ge_5':float(np.mean(np.abs(z)>=5)),
                'tanh_abs_ge_0_99':float(np.mean(np.abs(h)>=.99)),
                'tanh_abs_ge_0_999':float(np.mean(np.abs(h)>=.999)),
                'substrate_to_hidden_preactivation_abs_mean':float(np.mean(np.abs(substrate))),
                'substrate_to_hidden_preactivation_abs_max':float(np.max(np.abs(substrate))),
                'logits':logits.tolist(),'probabilities':p.tolist(),'action_id':int(np.argmax(p)),'action':ACTIONS[int(np.argmax(p))]}
            if stage==4:
                # Stage 3 diagnostic intervention: zero the normalized substrate/presence
                # slice only. Ordinary features (including cue 14) and stage bits stay exact.
                x_zero=x.copy();x_zero[18:85]=0.0
                z0=x_zero@m['W1'].T+m['b1'];h0=np.tanh(z0);logits0=h0@m['W2'].T+m['b2'];p0=softmax(logits0)
                result['stages'][str(stage)]['cues'][str(cue)]['substrate_zeroed_diagnostic']={
                    'changed_raw_feature_indices':list(range(18,85)),
                    'max_abs_normalized_input':float(np.max(np.abs(x_zero))),
                    'hidden_preactivation_abs_max':float(np.max(np.abs(z0))),
                    'tanh_abs_ge_0_99':float(np.mean(np.abs(h0)>=.99)),
                    'tanh_abs_ge_0_999':float(np.mean(np.abs(h0)>=.999)),
                    'logits':logits0.tolist(),'probabilities':p0.tolist(),
                    'action_id':int(np.argmax(p0)),'action':ACTIONS[int(np.argmax(p0))],
                    'baseline_to_zeroed_probability_l1':float(np.sum(np.abs(p-p0)))}
    return result

out={'diagnostic':'Phase10B stage1/2 existing-checkpoint matched cue and numeric probe','production_files_modified':False,
     'normalizer_source':'train_phase10.collect_normalizer: offset=mean; scale=1/std only when std>1e-6, else scale=1',
     'target_health_feature_index':14,'stage_indices':{'A_PRIVATE_SEND':85,'B_PRIVATE_SEND':89},
     'results':[one(r) for r in RUNS]}
p=Path('simulation_lab/marl_phase10b_reverse_relay_diagnosis/probes/existing_checkpoint_numeric_probe.json')
p.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))

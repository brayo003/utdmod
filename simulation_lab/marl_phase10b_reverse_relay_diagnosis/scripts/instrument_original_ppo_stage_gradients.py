#!/usr/bin/env python3
"""Four-batch, stage-instrumented copy of the original Phase 10 PPO update.

Starts from the immutable seed-101001 checkpoint. Java owns task transitions,
published UTD observations and rewards. The model copy uses the original normalizer,
architecture, action sampling, reward-to-go, PPO settings and Phase 9 updater.
"""
from __future__ import annotations
import argparse,datetime,hashlib,json,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
P9=ROOT/'simulation_lab/marl_phase9_emergent_substrate'
OUT=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis'
sys.path.insert(0,str(P10/'scripts'));sys.path.insert(0,str(P9/'scripts'))
from phase10_core import Bridge,classpath,forward,softmax,model_doc,export_doc,sha256_file,STAGE_NAMES
from phase9_core import sample_actions
from train_phase9 import init_adam,ppo_update

ap=argparse.ArgumentParser()
ap.add_argument('--start-model',type=Path,
 default=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_latest.model.json')
ap.add_argument('--run-label',default='original_checkpoint')
args=ap.parse_args();source=args.start_model
source_bytes=source.read_bytes();source_sha=hashlib.sha256(source_bytes).hexdigest();source_doc=json.loads(source_bytes)
if args.run_label=='original_checkpoint':
    assert source_sha=='598f062ba3012cf40306d07a7d8ea825a5610b9ba922dc47f88504a980aa174a'
cfg=json.loads((P10/'configs/phase10_training_config.json').read_text())
assert cfg['episodes_per_update']==64 and cfg['hidden_size']==64
normalizer_offset=np.asarray(source_doc['input_offset'],dtype=np.float64)
normalizer_scale=np.asarray(source_doc['input_scale'],dtype=np.float64)
model={k:np.asarray(source_doc[k],dtype=np.float64).copy() for k in ('W1','b1','W2','b2','Wv','bv')}
adam=init_adam(model);grad_step=0
rng=np.random.RandomState(10_240_601)

def private_bit(seed,role):
    z=(int(seed)+0x9E3779B97F4A7C15*(role+1))&((1<<64)-1)
    z=((z^(z>>30))*0xBF58476D1CE4E5B9)&((1<<64)-1);z=((z^(z>>27))*0x94D049BB133111EB)&((1<<64)-1);z^=z>>31
    return z&1
batch_seeds=[[] for _ in range(4)]
batch_counts=[{(a,b):0 for a in (0,1) for b in (0,1)} for _ in range(4)]
for seed in range(71000000,71010000):
    pair=(private_bit(seed,0),private_bit(seed,1))
    for bi in range(4):
        if batch_counts[bi][pair]<16:
            batch_counts[bi][pair]+=1;batch_seeds[bi].append(seed);break
    if all(len(batch)==64 for batch in batch_seeds):break
assert all(all(v==16 for v in counts.values()) for counts in batch_counts)

def l2norm(parts):return float(np.sqrt(sum(float(np.sum(x*x)) for x in parts)))
def dot(a,b):return float(sum(np.sum(x*y) for x,y in zip(a,b)))
def flatten_parts(g,keys):return [g[k] for k in keys]

def decompose_first_batch(obs,actions,old_logp,old_value,returns,stage_ids,advantages_override=None):
    """Gradient decomposition for the exact first PPO minibatch at its old policy.

    The ratios are exactly one for freshly collected on-policy actions. The same
    globally normalized advantages and PPO clipping rule as production are used.
    Stage vectors are contributions to the shared batch-mean loss gradient.
    """
    n=len(obs)
    if advantages_override is None:
        adv=returns-old_value;adv=(adv-adv.mean())/(adv.std()+1e-8)
    else:adv=np.asarray(advantages_override,dtype=np.float64)
    x=(obs-normalizer_offset)*normalizer_scale
    z=x@model['W1'].T+model['b1'];h=np.tanh(z)
    logits=h@model['W2'].T+model['b2'];probs=softmax(logits)
    log_probs=np.log(np.clip(probs,1e-12,1.0));entropy=-np.sum(probs*log_probs,axis=1)
    one=np.zeros_like(probs);one[np.arange(n),actions]=1
    ratio=np.exp(log_probs[np.arange(n),actions]-old_logp)
    clipped=np.clip(ratio,1-cfg['clip_eps'],1+cfg['clip_eps'])
    use=(ratio*adv)<=(clipped*adv)
    glog=np.where(use,-adv*ratio,0.0)
    dz=glog[:,None]*(one-probs)+float(cfg['entropy_coef'])*probs*(log_probs+entropy[:,None])
    dz/=n
    values=h@model['Wv']+model['bv'][0]
    dv=float(cfg['value_coef'])*(values-returns)/n
    per={}
    for sid in range(6):
        mask=stage_ids==sid
        d=dz[mask];hh=h[mask];xx=x[mask]
        # This stage's exact contribution under the shared batch denominator.
        actor={'W2':d.T@hh,'b2':d.sum(axis=0)}
        dh=d@model['W2'];dpre=dh*(1-hh*hh)
        actor['W1']=dpre.T@xx;actor['b1']=dpre.sum(axis=0)
        vd=dv[mask];vtrunk=(vd[:,None]*model['Wv'][None,:])*(1-hh*hh)
        critic={'Wv':vd@hh,'bv':np.asarray([vd.sum()]),'W1':vtrunk.T@xx,'b1':vtrunk.sum(axis=0)}
        per[sid]={'actor':actor,'critic':critic,'n':int(mask.sum()),
          'actor_norm':l2norm(flatten_parts(actor,('W1','b1','W2','b2'))),
          'actor_head_norm':l2norm(flatten_parts(actor,('W2','b2'))),
          'actor_trunk_norm':l2norm(flatten_parts(actor,('W1','b1'))),
          'critic_norm':l2norm(flatten_parts(critic,('W1','b1','Wv','bv'))),
          'mean_advantage':float(adv[mask].mean()),'mean_return':float(returns[mask].mean())}
    cos={}
    keys=('W1','b1','W2','b2')
    for sid in range(6):
        a=flatten_parts(per[sid]['actor'],keys)
        for other in range(6):
            b=flatten_parts(per[other]['actor'],keys);den=l2norm(a)*l2norm(b)
            cos[f'{sid}_{other}']=dot(a,b)/den if den else None
    aggregate_norm=l2norm([dz.T@h,dz.sum(axis=0), (dz@model['W2']+dv[:,None]*model['Wv'][None,:]) .T@x,
        ((dz@model['W2']+dv[:,None]*model['Wv'][None,:])*(1-h*h)).sum(axis=0),
        dv@h,np.asarray([dv.sum()])])
    return {'stage_contributions':{str(k):{key:value for key,value in v.items() if key not in ('actor','critic')}
      for k,v in per.items()},'actor_gradient_cosine_matrix':cos,'preclip_aggregate_gradient_norm':aggregate_norm,
      'stage4_vs_other_actor_gradient_cosine':{str(k):cos[f'4_{k}'] for k in range(6)},
      'stage4_vs_other_head_gradient_cosine':{str(k):dot(flatten_parts(per[4]['actor'],('W2','b2')),
        flatten_parts(per[k]['actor'],('W2','b2')))/max(1e-30,per[4]['actor_head_norm']*per[k]['actor_head_norm']) for k in range(6)}}

def policy_probs(obs):
    z,_=forward(model,obs,normalizer_offset,normalizer_scale);return softmax(z)
def matched_probe(rows):
    # Keep the first actual B stage context fixed and intervene on only cue feature 14.
    base=np.asarray(rows[0],dtype=np.float64).copy();low=base.copy();high=base.copy();low[14]=.2;high[14]=.9
    pa=policy_probs(np.stack([low,high]));
    return {'context_stage_bits':base[85:91].tolist(),'cue_feature':14,'cues':[.2,.9],
      'probabilities_low_high':pa.tolist(),'actions_low_high':pa.argmax(axis=1).tolist(),
      'approach_probability_delta':float(abs(pa[0,1]-pa[1,1])),
      'retreat_probability_delta':float(abs(pa[0,2]-pa[1,2]))}

bridge=Bridge(classpath());episode_records=[];updates=[];fixed_b_probe_obs=None;initial_fixed_probe=None
started=datetime.datetime.now(datetime.timezone.utc).isoformat();t0=time.time()
run_id=f'phase10b_ppo_stage_gradient_probe_{args.run_label}_4x64_'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
raw_path=OUT/'training'/f'{run_id}_episodes.jsonl';raw_path.parent.mkdir(parents=True,exist_ok=True)
ckdir=OUT/'checkpoints'/'ppo_gradient_probe'/run_id;ckdir.mkdir(parents=True,exist_ok=False)
try:
    for update_id,seeds in enumerate(batch_seeds):
        reset=bridge.reset('FULL',seeds,'standard',0)
        obs=np.asarray([r['observation'] for r in reset],dtype=np.float64)
        n=len(seeds);obs_parts=[];acts_parts=[];logp_parts=[];value_parts=[];reward_by_episode=[[] for _ in range(n)]
        stage_ids=[];records=[{'episode_id':r['episode_id'],'seed':r['seed'],'bits':[r['evaluator_bit_a'],r['evaluator_bit_b']],
          'agent_a_uuid':r['agent_a_uuid'],'agent_b_uuid':r['agent_b_uuid'],'stages':[]} for r in reset]
        b_obs=[]
        for stage in range(6):
            logits,values=forward(model,obs,normalizer_offset,normalizer_scale);p=softmax(logits)
            acts=sample_actions(p,rng);chosen=np.log(np.clip(p[np.arange(n),acts],1e-12,1.0))
            if stage==4:b_obs=obs.copy()
            env=bridge.step(acts.tolist(),0)
            obs_parts.append(obs.copy());acts_parts.append(acts.copy());logp_parts.append(chosen.copy());value_parts.append(values.copy())
            stage_ids.extend([stage]*n)
            for i,r in enumerate(env):
                reward_by_episode[i].append(float(r['reward']))
                records[i]['stages'].append({'stage_id':stage,'observation':obs[i].tolist(),'action':int(acts[i]),
                  'probabilities':p[i].tolist(),'value':float(values[i]),'reward':float(r['reward']),
                  'accepted':bool(r['contribution_accepted']),'published':bool(r.get('published_contribution_present',False)),
                  'contribution_id':int(r['contribution_id']),'published_epoch':int(r['published_epoch']),
                  'observation_epoch':int(r['observation_epoch']),'observed_ids':r['observed_contribution_ids'],
                  'arrival':bool(r['arrival']),'a_to_b_correct':bool(r['a_to_b_correct']),
                  'b_to_a_correct':bool(r['b_to_a_correct']),'episode_success':bool(r['episode_success'])})
            if stage<5:obs=np.asarray([r['next_observation'] for r in env],dtype=np.float64)
        returns=np.zeros((n,6),dtype=np.float64)
        for i in range(n):
            acc=0.0
            for j in range(5,-1,-1):acc=reward_by_episode[i][j]+float(cfg['gamma'])*acc;returns[i,j]=acc
        all_obs=np.concatenate(obs_parts);all_acts=np.concatenate(acts_parts);all_logp=np.concatenate(logp_parts)
        all_values=np.concatenate(value_parts);flat_returns=returns.T.reshape(-1)
        all_stage=np.asarray(stage_ids,dtype=np.int64)
        if fixed_b_probe_obs is None:
            fixed_b_probe_obs=b_obs[0].copy();initial_fixed_probe=matched_probe([fixed_b_probe_obs])
        before_action_probe=matched_probe([fixed_b_probe_obs])
        # Mirror ppo_update's first epoch shuffle without consuming the live RNG state.
        probe_rng=np.random.RandomState();probe_rng.set_state(rng.get_state())
        first_order=np.arange(len(all_obs));probe_rng.shuffle(first_order)
        first_mb=first_order[:int(cfg['minibatch_size'])]
        global_adv=flat_returns-all_values
        global_adv=(global_adv-global_adv.mean())/(global_adv.std()+1e-8)
        gradient=decompose_first_batch(all_obs[first_mb],all_acts[first_mb],all_logp[first_mb],
            all_values[first_mb],flat_returns[first_mb],all_stage[first_mb],global_adv[first_mb])
        gradient['actual_first_minibatch_size']=len(first_mb)
        gradient['actual_first_minibatch_stage_counts']={str(sid):int(np.sum(all_stage[first_mb]==sid)) for sid in range(6)}
        bcorrect=[rec['stages'][4]['action']==(1 if rec['bits'][1] else 2) for rec in records]
        bit_counts={str(v):sum(r['bits'][1]==v for r in records) for v in (0,1)}
        b_adv=flat_returns.reshape(6,n)[4]-all_values.reshape(6,n)[4]
        b_bits=np.asarray([r['bits'][1] for r in records])
        b_by_bit={}
        for bitv in (0,1):
            subset=[r for r in records if r['bits'][1]==bitv]
            mask=(b_bits==bitv)
            b_by_bit[str(bitv)]={'n':len(subset),'action_counts':{str(a):sum(r['stages'][4]['action']==a for r in subset) for a in range(7)},
             'cue_accuracy':float(np.mean([r['stages'][4]['action']==(1 if bitv else 2) for r in subset])),
             'mean_sender_reward':float(np.mean([r['stages'][4]['reward'] for r in subset])),
             'mean_sender_advantage':float(np.mean(b_adv[mask]))}
        stage_acc={}
        for stage in range(6):
            rr=[r for r in records]
            stage_acc[str(stage)]={'actions':{str(a):sum(x['stages'][stage]['action']==a for x in rr) for a in range(7)},
              'mean_reward':float(np.mean([x['stages'][stage]['reward'] for x in rr]))}
        ppo_stats=ppo_update(model,adam,grad_step,normalizer_offset,normalizer_scale,all_obs,all_acts,all_logp,
            all_values,flat_returns,cfg,rng)
        grad_step+=int(ppo_stats['grad_steps'])
        after_probe=matched_probe([fixed_b_probe_obs])
        post_train_acc={}
        for bitv in (0,1):
            subset=[r for r in records if r['bits'][1]==bitv]
            post_train_acc[str(bitv)]=float(np.mean([int(np.argmax(policy_probs(np.asarray(r['stages'][4]['observation']))))==(1 if bitv else 2) for r in subset]))
        record={'update':update_id,'episode_seed_count':64,'joint_private_bit_counts':{f'{a}{b}':sum(r['bits']==[a,b] for r in records) for a in (0,1) for b in (0,1)},
          'b_private_bit_counts':bit_counts,'b_sender_by_bit':b_by_bit,'stage_action_reward_summary':stage_acc,
          'preupdate_fixed_context_b_cue_probe':before_action_probe,'postupdate_fixed_context_b_cue_probe':after_probe,
          'postupdate_accuracy_on_collected_b_sender_observations':post_train_acc,
          'gradient_decomposition_at_old_policy':gradient,'ppo_update_metrics':ppo_stats,
          'parameters_changed':True,'normalizer_changed':False}
        updates.append(record)
        episode_records.extend(records)
        cdoc=model_doc(model,normalizer_offset,normalizer_scale,source_doc['hidden_size'],source_doc['metadata']['training_seed'],
          {'phase10b_gradient_probe':True,'source_checkpoint_sha256':source_sha,'probe_update':update_id+1,'episodes_used':64})
        export_doc(ckdir/f'ppo_probe_after_update_{update_id+1}.model.json',cdoc)
        print(json.dumps({'update':update_id+1,'b_sender_by_bit':b_by_bit,'postupdate_accuracy':post_train_acc,
          'fixed_probe_actions_before_after':[before_action_probe['actions_low_high'],after_probe['actions_low_high']],
          'stage4_actor_norm':gradient['stage_contributions']['4']['actor_norm'],
          'stage4_head_norm':gradient['stage_contributions']['4']['actor_head_norm'],
          'stage4_cosines':gradient['stage4_vs_other_actor_gradient_cosine'],
          'ppo':ppo_stats},indent=2),flush=True)
        with raw_path.open('a') as f:
            for row in records:f.write(json.dumps(row,separators=(',',':'))+'\n')
finally:bridge.close()

result={'experiment_id':run_id,'started_utc':started,'run_label':args.run_label,
 'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_seconds':time.time()-t0,
 'git_head':__import__('subprocess').check_output(['git','rev-parse','HEAD'],text=True).strip(),
 'source_checkpoint':str(source.resolve()),'source_checkpoint_sha256':source_sha,
 'copy_checkpoint_outputs':[str(p.resolve()) for p in sorted(ckdir.glob('*.model.json'))],
 'normalizer_source':'copied unchanged from Phase 10 checkpoint','network_and_reward_configuration':cfg,
 'episodes_total':len(episode_records),'episodes_per_update':64,'number_of_updates':4,
 'balanced_joint_bit_counts_per_update':{f'{a}{b}':16 for a in (0,1) for b in (0,1)},
 'initial_fixed_context_b_cue_probe':initial_fixed_probe,
 'seed_groups':batch_seeds,'updates':updates,'raw_episode_path':str(raw_path.resolve()),
 'raw_episode_sha256':sha256_file(raw_path),'production_files_modified':False,
 'interpretation_limit':'Small gradient-mechanism probe from one collapsed checkpoint; not a full PPO recovery run.'}
out=OUT/'probes'/f'{run_id}_summary.json';out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'summary_path':str(out.resolve()),'raw_episode_path':str(raw_path.resolve()),
 'elapsed_seconds':result['elapsed_seconds'],'updates':[{'update':u['update'],'postupdate_b_accuracy':u['postupdate_accuracy_on_collected_b_sender_observations'],
 'stage4_actor_norm':u['gradient_decomposition_at_old_policy']['stage_contributions']['4']['actor_norm'],
 'stage4_cosines':u['gradient_decomposition_at_old_policy']['stage4_vs_other_actor_gradient_cosine']} for u in updates]},indent=2))

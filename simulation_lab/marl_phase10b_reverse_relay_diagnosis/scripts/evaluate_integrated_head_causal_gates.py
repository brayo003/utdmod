#!/usr/bin/env python3
"""Balanced Phase 10B headless causal gate evaluation for the integrated candidate."""
from __future__ import annotations
import argparse,datetime,hashlib,json,subprocess,time,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3];P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
OUT=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis';sys.path.insert(0,str(P10/'scripts'))
from phase10_core import Bridge,classpath
from evaluate_phase10 import run_batch,metrics
ap=argparse.ArgumentParser();ap.add_argument('--model',type=Path,
 default=OUT/'checkpoints/phase10b_substrate_only_recovered_candidate.model.json');args=ap.parse_args()
model=args.model;doc=json.loads(model.read_text())
MASK=(1<<64)-1
def bit(seed,role):
    z=(int(seed)+0x9E3779B97F4A7C15*(role+1))&MASK
    z=((z^(z>>30))*0xBF58476D1CE4E5B9)&MASK;z=((z^(z>>27))*0x94D049BB133111EB)&MASK;z^=z>>31
    return z&1
counts={(a,b):0 for a in (0,1) for b in (0,1)};seeds=[]
for seed in range(52999000,53002000):
    p=(bit(seed,0),bit(seed,1))
    if counts[p]<32:counts[p]+=1;seeds.append(seed)
    if len(seeds)==128:break
assert all(v==32 for v in counts.values())
conditions=['FULL','ORDINARY_ONLY','SUBSTRATE_ONLY','LEDGER_ONLY','SUBSTRATE_DISABLED','SPATIALLY_SCRAMBLED',
            'SPATIAL_REVERSAL','FROZEN_SUBSTRATE','EXPIRY_DECAY','PROPAGATION_ON']
counter_conditions=['FULL','SUBSTRATE_ONLY','SUBSTRATE_DISABLED','SPATIALLY_SCRAMBLED']
run_id='phase10b_integrated_causal_gates_20270101T'+datetime.datetime.now(datetime.timezone.utc).strftime('%H%M%SZ')
root=OUT/'eval'/'causal_gates';root.mkdir(parents=True,exist_ok=True)
raw=root/(run_id+'_episodes.jsonl');summary=root/(run_id+'_summary.json');started=datetime.datetime.now(datetime.timezone.utc).isoformat();t0=time.time()
bridge=Bridge(classpath());results={};counter={}
try:
    for c in conditions:
        rows=run_batch(bridge,doc,c,seeds,'standard');results[c]=metrics(rows)
        with raw.open('a') as f:
            for row in rows:row['phase10b_condition']=c;f.write(json.dumps(row,separators=(',',':'))+'\n')
    cfseeds=seeds[:64]
    for c in counter_conditions:
        a_lo=run_batch(bridge,doc,c,cfseeds,'standard',0,{0:2});a_hi=run_batch(bridge,doc,c,cfseeds,'standard',0,{0:1})
        aoeq=[np.array_equal(np.asarray(x['receiver_b_observation'][:18]),np.asarray(y['receiver_b_observation'][:18])) for x,y in zip(a_lo,a_hi)]
        adelta=[float(np.max(np.abs(np.asarray(x['stages'][2]['raw_probabilities'])-np.asarray(y['stages'][2]['raw_probabilities'])))) for x,y in zip(a_lo,a_hi)]
        achg=[x['stages'][2]['selected_action']!=y['stages'][2]['selected_action'] for x,y in zip(a_lo,a_hi)]
        counter[c]={'A_to_B':{'n':len(achg),'ordinary_18d_equal_n':sum(aoeq),'ordinary_18d_equal_all':all(aoeq),
          'action_change_n':sum(achg),'action_change_rate':float(np.mean(achg)),
          'meaningful_probability_change_rate':float(np.mean(np.asarray(adelta)>.01)),
          'mean_max_probability_delta':float(np.mean(adelta))}}
        b_lo=run_batch(bridge,doc,c,cfseeds,'standard',0,{4:2});b_hi=run_batch(bridge,doc,c,cfseeds,'standard',0,{4:1})
        boeq=[np.array_equal(np.asarray(x['receiver_a_observation'][:18]),np.asarray(y['receiver_a_observation'][:18])) for x,y in zip(b_lo,b_hi)]
        bdelta=[float(np.max(np.abs(np.asarray(x['stages'][5]['raw_probabilities'])-np.asarray(y['stages'][5]['raw_probabilities'])))) for x,y in zip(b_lo,b_hi)]
        bchg=[x['stages'][5]['selected_action']!=y['stages'][5]['selected_action'] for x,y in zip(b_lo,b_hi)]
        counter[c]['B_to_A']={'n':len(bchg),'ordinary_18d_equal_n':sum(boeq),'ordinary_18d_equal_all':all(boeq),
          'action_change_n':sum(bchg),'action_change_rate':float(np.mean(bchg)),
          'meaningful_probability_change_rate':float(np.mean(np.asarray(bdelta)>.01)),
          'mean_max_probability_delta':float(np.mean(bdelta))}
        with raw.open('a') as f:
            for direction,left,right in (('A_to_B',a_lo,a_hi),('B_to_A',b_lo,b_hi)):
                for arm,rows in (('retreat',left),('approach',right)):
                    for row in rows:
                        row['phase10b_condition']=c;row['counterfactual_direction']=direction;row['sender_arm']=arm
                        f.write(json.dumps(row,separators=(',',':'))+'\n')
finally:bridge.close()
gates={'FULL_A_to_B_ge_85':results['FULL']['a_to_b']>=.85,
 'FULL_B_to_A_ge_85':results['FULL']['b_to_a']>=.85,'FULL_complete_ge_85':results['FULL']['complete_episode']>=.85,
 'SUBSTRATE_ONLY_A_to_B_ge_85':results['SUBSTRATE_ONLY']['a_to_b']>=.85,
 'SUBSTRATE_ONLY_B_to_A_ge_85':results['SUBSTRATE_ONLY']['b_to_a']>=.85,
 'ORDINARY_ONLY_both_le_60':results['ORDINARY_ONLY']['a_to_b']<=.60 and results['ORDINARY_ONLY']['b_to_a']<=.60,
 'SUBSTRATE_DISABLED_both_le_60':results['SUBSTRATE_DISABLED']['a_to_b']<=.60 and results['SUBSTRATE_DISABLED']['b_to_a']<=.60,
 'SPATIALLY_SCRAMBLED_both_le_60':results['SPATIALLY_SCRAMBLED']['a_to_b']<=.60 and results['SPATIALLY_SCRAMBLED']['b_to_a']<=.60,
 'A_to_B_counterfactual_sensitivity':counter['FULL']['A_to_B']['action_change_rate']>.01 and counter['FULL']['A_to_B']['ordinary_18d_equal_all'],
 'B_to_A_counterfactual_sensitivity':counter['FULL']['B_to_A']['action_change_rate']>.01 and counter['FULL']['B_to_A']['ordinary_18d_equal_all']}
summary_doc={'experiment_id':run_id,'evidence_class':'headless_java_substrate_simulation',
 'candidate_model_path':str(model.resolve()),'candidate_model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),
 'source_phase10_model_sha256':'598f062ba3012cf40306d07a8d7ea825a5610b9ba922dc47f88504a980aa174a',
 'git_head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
 'working_tree_status':subprocess.check_output(['git','status','--short','--branch'],text=True),
 'evaluation_seed_count':128,'evaluation_seed_joint_bit_counts':{f'{a}{b}':counts[(a,b)] for a in (0,1) for b in (0,1)},
 'conditions':conditions,'condition_results':results,'counterfactual_results':counter,'acceptance_gates':gates,
 'all_single_candidate_gates_pass':all(gates.values()),'three_independent_training_seeds_passed':False,
 'headless_only':True,'live_minecraft_run':False,'started_utc':started,
 'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_seconds':time.time()-t0,
 'raw_episode_path':str(raw.resolve()),'raw_episode_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),
 'analysis_script_path':str(Path(__file__).resolve()),'analysis_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
summary.write_text(json.dumps(summary_doc,indent=2)+'\n')
manifest={'experiment_id':run_id,'summary_path':str(summary.resolve()),'summary_sha256':hashlib.sha256(summary.read_bytes()).hexdigest(),
 'raw_episode_path':str(raw.resolve()),'raw_episode_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),
 'candidate_model_path':str(model.resolve()),'candidate_model_sha256':summary_doc['candidate_model_sha256'],
 'analysis_script_sha256':summary_doc['analysis_script_sha256']}
(root/(run_id+'_manifest.json')).write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'experiment_id':run_id,'condition_results':results,'counterfactual_results':counter,
 'acceptance_gates':gates,'all_single_candidate_gates_pass':all(gates.values()),
 'raw_episode_path':str(raw),'summary_path':str(summary)},indent=2))

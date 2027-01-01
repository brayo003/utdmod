#!/usr/bin/env python3
"""Sixteen paired B-branch interventions through the Java headless sink/publication path."""
from __future__ import annotations
import json,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
P10=ROOT/'simulation_lab/marl_phase10_reciprocal_substrate'
sys.path.insert(0,str(P10/'scripts'))
from phase10_core import Bridge,classpath
from evaluate_phase10 import run_batch
model=P10/'checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_latest.model.json'
doc=json.loads(model.read_text());seeds=list(range(30666000,30666016));bridge=Bridge(classpath())
try:
    west=run_batch(bridge,doc,'FULL',seeds,'standard',0,{4:2})
    east=run_batch(bridge,doc,'FULL',seeds,'standard',0,{4:1})
finally:bridge.close()
idx=[36,37,42,43,75,77,81,83];out=[]
for w,e in zip(west,east):
    assert w['seed']==e['seed']
    sw=w['stages'][4];se=e['stages'][4];rw=w['stages'][5];re=e['stages'][5]
    wo=w['receiver_a_observation'];eo=e['receiver_a_observation']
    out.append({'seed':w['seed'],'same_first18_ordinary':wo[:18]==eo[:18],
      'B_uuid_west':sw['contributor_uuid'],'B_uuid_east':se['contributor_uuid'],
      'expected_B_uuid':w['agent_b_uuid'],'west_origin':sw['origin_chunk'],'east_origin':se['origin_chunk'],
      'west_contribution_id':sw['contribution_id'],'east_contribution_id':se['contribution_id'],
      'west_accepted_published':[sw['contribution_accepted'],sw['contribution_published']],
      'east_accepted_published':[se['contribution_accepted'],se['contribution_published']],
      'west_pub_epoch':sw['published_epoch'],'east_pub_epoch':se['published_epoch'],
      'west_obs_epoch':rw['observation_epoch'],'east_obs_epoch':re['observation_epoch'],
      'west_id_visible':sw['contribution_id'] in rw['observed_contribution_ids'],
      'east_id_visible':se['contribution_id'] in re['observed_contribution_ids'],
      'receiver_feature_values_west':{str(i):wo[i] for i in idx},
      'receiver_feature_values_east':{str(i):eo[i] for i in idx},
      'west_receiver_probs':rw['raw_probabilities'],'east_receiver_probs':re['raw_probabilities'],
      'west_receiver_action':rw['selected_action'],'east_receiver_action':re['selected_action']})
result={'diagnostic':'B east/west paired intervention through actual Java headless contribution/publication pathway',
 'evidence_class':'headless_java_substrate_probe_not_live_Minecraft','model_path':str(model),
 'model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'seeds':seeds,
 'policy_actions_not_forced_for_receiver':True,'pairs':out,
 'checks':{'ordinary_equal_all':all(x['same_first18_ordinary'] for x in out),
   'B_uuid_consistent_all':all(x['B_uuid_west']==x['expected_B_uuid']==x['B_uuid_east'] for x in out),
   'expected_origins_all':all(x['west_origin']==[-1,0] and x['east_origin']==[1,0] for x in out),
   'accepted_all':all(x['west_accepted_published'][0] and x['east_accepted_published'][0] for x in out),
   'published_status_flag_all':all(x['west_accepted_published'][1] and x['east_accepted_published'][1] for x in out),
   'exact_ids_visible_all':all(x['west_id_visible'] and x['east_id_visible'] for x in out),
   'published_proven_by_exact_id_and_epoch_all':all(x['west_id_visible'] and x['east_id_visible'] and x['west_obs_epoch']>=x['west_pub_epoch'] and x['east_obs_epoch']>=x['east_pub_epoch'] for x in out),
   'epoch_barriers_all':all(x['west_obs_epoch']>=x['west_pub_epoch'] and x['east_obs_epoch']>=x['east_pub_epoch'] for x in out),
   'receiver_action_changed_count':sum(x['west_receiver_action']!=x['east_receiver_action'] for x in out)}}
path=ROOT/'simulation_lab/marl_phase10b_reverse_relay_diagnosis/probes/reverse_publication_16_pairs.json'
path.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['checks'],indent=2))

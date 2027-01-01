#!/usr/bin/env python3
"""Independent integrity and acceptance-gate analysis for a frozen final headless run."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path

ap=argparse.ArgumentParser();ap.add_argument('--summary',type=Path,required=True);args=ap.parse_args()
summary=json.loads(args.summary.read_text());base=args.summary.parent
raw=Path(summary['raw_episodes']);manifest=base/(summary['experiment_id']+'_manifest.json')
manifest_doc=json.loads(manifest.read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert manifest_doc['raw_episode_sha256']==sha(raw),'raw hash mismatch'
assert manifest_doc['summary_sha256']==sha(args.summary),'summary hash mismatch'
conditions=['FULL','ORDINARY_ONLY','SUBSTRATE_ONLY','LEDGER_ONLY','SUBSTRATE_DISABLED',
            'SPATIALLY_SCRAMBLED','SPATIAL_REVERSAL','FROZEN_SUBSTRATE','EXPIRY_DECAY','PROPAGATION_ON']
n=len(summary['evaluation_seeds']); rows=[json.loads(x) for x in raw.read_text().splitlines() if x.strip()]
primary={c:rows[i*n:(i+1)*n] for i,c in enumerate(conditions)}
assert all(len(v)==n for v in primary.values())
recomputed={}
for c,rs in primary.items():
    assert all(r['condition']==c for r in rs)
    a=sum(r['a_to_b_correct'] for r in rs)/n;b=sum(r['b_to_a_correct'] for r in rs)/n
    complete=sum(r['episode_success'] for r in rs)/n
    aown=sum(r['stages'][0]['selected_action']==(1 if r['evaluator_bits'][0] else 2) for r in rs)/n
    bown=sum(r['stages'][4]['selected_action']==(1 if r['evaluator_bits'][1] else 2) for r in rs)/n
    recomputed[c]={'n':n,'a_private_cue':aown,'b_private_cue':bown,'a_to_b':a,'b_to_a':b,'complete_episode':complete}
    for r in rs:
        for i in (0,4):
            s=r['stages'][i]
            if s['contribution_accepted']:
                assert s['contributor_uuid'] in (r['agent_a_uuid'],r['agent_b_uuid'])
                assert s['contribution_category']=='TARGET_INFORMATION' and s['contribution_magnitude']==0.9
                assert s['contribution_id']>=0 and s['origin_chunk'] is not None
    assert abs(a-summary['results'][c]['a_to_b'])<1e-12
    assert abs(b-summary['results'][c]['b_to_a'])<1e-12
    assert abs(complete-summary['results'][c]['complete_episode'])<1e-12
cf=summary['counterfactuals']
gates={
 'full_a_to_b_ge_0_85':recomputed['FULL']['a_to_b']>=.85,
 'full_b_to_a_ge_0_85':recomputed['FULL']['b_to_a']>=.85,
 'substrate_only_a_to_b_ge_0_85':recomputed['SUBSTRATE_ONLY']['a_to_b']>=.85,
 'substrate_only_b_to_a_ge_0_85':recomputed['SUBSTRATE_ONLY']['b_to_a']>=.85,
 'ordinary_only_le_0_60':recomputed['ORDINARY_ONLY']['a_to_b']<=.60 and recomputed['ORDINARY_ONLY']['b_to_a']<=.60,
 'substrate_disabled_le_0_60':recomputed['SUBSTRATE_DISABLED']['a_to_b']<=.60 and recomputed['SUBSTRATE_DISABLED']['b_to_a']<=.60,
 'scrambled_le_0_60':recomputed['SPATIALLY_SCRAMBLED']['a_to_b']<=.60 and recomputed['SPATIALLY_SCRAMBLED']['b_to_a']<=.60,
 'a_to_b_counterfactual_changes_selected_action':cf['FULL']['selected_action_change_rate']>0,
 'b_to_a_counterfactual_changes_selected_action':cf['FULL_B_to_A']['selected_action_change_rate']>0,
 'spatial_reversal_reverses_a_to_b':recomputed['SPATIAL_REVERSAL']['a_to_b']<.15,
 'complete_episode_gate':recomputed['FULL']['complete_episode']>=.85,
}
out={'experiment_id':summary['experiment_id'],'summary_path':str(args.summary),'raw_episode_path':str(raw),
     'manifest_path':str(manifest),'hashes_verified':True,'primary_rows_verified':n*len(conditions),
     'recomputed_primary_metrics':recomputed,'acceptance_gates':gates,
     'all_gates_passed':all(gates.values()),'interpretation':'headless evidence only; no live Minecraft claim'}
output=Path(__file__).resolve().parents[1]/'analysis'/(summary['experiment_id']+'_independent_analysis.json')
output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))

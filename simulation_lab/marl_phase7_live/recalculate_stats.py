#!/usr/bin/env python3
"""Recalculate Task D paired contrasts from raw trial JSONL and seed-level CSV."""
import csv, json, math, sys
from collections import defaultdict
from pathlib import Path

def betacf(a,b,x):
    max_iter,eps,tiny=300,3e-14,1e-300
    qab,qap,qam=a+b,a+1.0,a-1.0
    c,d=1.0,1.0-qab*x/qap
    if abs(d)<tiny: d=tiny
    d=1.0/d; h=d
    for m in range(1,max_iter+1):
        m2=2*m
        aa=m*(b-m)*x/((qam+m2)*(a+m2))
        d=1.0+aa*d
        if abs(d)<tiny: d=tiny
        c=1.0+aa/c
        if abs(c)<tiny: c=tiny
        d=1.0/d; h*=d*c
        aa=-(a+m)*(qab+m)*x/((a+m2)*(qap+m2))
        d=1.0+aa*d
        if abs(d)<tiny: d=tiny
        c=1.0+aa/c
        if abs(c)<tiny: c=tiny
        d=1.0/d; delta=d*c; h*=delta
        if abs(delta-1.0)<eps: return h
    raise ArithmeticError('ibeta did not converge')
def ibeta(x,a,b):
    if x<=0: return 0.0
    if x>=1: return 1.0
    f=math.exp(math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b)+a*math.log(x)+b*math.log1p(-x))
    if x<(a+1)/(a+b+2): return f*betacf(a,b,x)/a
    return 1.0-f*betacf(b,a,1.0-x)/b
def pval(t,df):
    if not math.isfinite(t): return 0.0
    return ibeta(df/(df+t*t),df/2.0,0.5)
def summarize(vals):
    n=len(vals); mean=sum(vals)/n
    sd=math.sqrt(sum((x-mean)**2 for x in vals)/(n-1)) if n>1 else float('nan')
    se=sd/math.sqrt(n)
    t=mean/se if se else (math.copysign(float('inf'),mean) if mean else 0.0)
    tcrit=2.2621571628540993 if n==10 else 0
    return {'n':n,'mean':mean,'sd':sd,'se':se,'ci95_low':mean-tcrit*se,'ci95_high':mean+tcrit*se,
            'paired_t':t,'df':n-1,'two_sided_p':pval(t,n-1),'cohens_dz':mean/sd if sd else float('nan')}

def holm(pvals):
    items=sorted(enumerate(pvals),key=lambda kv:kv[1]); m=len(items); out=[None]*m; prev=0.0
    for rank,(idx,p) in enumerate(items):
        adj=min(1.0,max(prev,(m-rank)*p)); out[idx]=adj; prev=adj
    return out

def main():
    csv_path=Path(sys.argv[1]); out_path=Path(sys.argv[2])
    raw_dir=Path(sys.argv[3]) if len(sys.argv)>3 else None
    rows=list(csv.DictReader(csv_path.open()))
    assert len(rows)==80, f'expected 80 rows, got {len(rows)}'
    assert all(r['status']=='complete' for r in rows), 'failed trials present'
    assert len({(r['seed'],r['condition']) for r in rows})==80
    by=defaultdict(dict)
    for r in rows: by[int(r['seed'])][r['condition']]=r
    seeds=sorted(by)
    conds=['B_SHARED','D_SOURCE_WRONG','D_RELAY_WRONG','D_BOTH_WRONG',
           'C_ABLATION','C_RELAY_CLEARED','C_RELAY_DELAYED','C_RELAY_IRRELEVANT']
    out={'seeds':seeds,'conditions':conds,'n_trials':len(rows),'contrasts':{}}
    pvals=[]; names=[]
    for cond in conds:
        if cond=='B_SHARED': continue
        rew=[]; joint=[]; obj=[]; world=[]
        for s in seeds:
            b,d=by[s]['B_SHARED'],by[s][cond]
            rew.append(float(b['collective_reward'])-float(d['collective_reward']))
            joint.append(int(b['joint_success'].lower()=='true')-int(d['joint_success'].lower()=='true'))
            obj.append(int(b['actual_objective_completed'].lower()=='true')-int(d['actual_objective_completed'].lower()=='true'))
            world.append(int(b['actual_world_changed'].lower()=='true')-int(d['actual_world_changed'].lower()=='true'))
        out['contrasts'][f'B_SHARED-{cond}']={
            'collective_reward':summarize(rew),'joint_success':summarize(joint),
            'actual_objective_completed':summarize(obj),'actual_world_changed':summarize(world),
            'seed_level_reward_diff':dict(zip(seeds,rew)),
            'seed_level_joint_diff':dict(zip(seeds,joint))}
        if cond in ('D_SOURCE_WRONG','D_RELAY_WRONG','D_BOTH_WRONG','C_ABLATION','C_RELAY_CLEARED','C_RELAY_DELAYED','C_RELAY_IRRELEVANT'):
            pvals.append(out['contrasts'][f'B_SHARED-{cond}']['collective_reward']['two_sided_p'])
            names.append(f'B_SHARED-{cond}')
    adj=holm(pvals)
    for n,p,a in zip(names,pvals,adj):
        out['contrasts'][n]['holm_adjusted_p']=a
    out['multiple_comparison']={'method':'Holm-Bonferroni across 7 secondary contrasts',
                                 'raw_p':dict(zip(names,pvals)),'adjusted_p':dict(zip(names,adj))}
    # seed-level table
    out['seed_table']=[]
    for s in seeds:
        row={'seed':s}
        for c in conds:
            r=by[s][c]
            row[c]={'reward':float(r['collective_reward']),'joint':r['joint_success'].lower()=='true',
                    'objective_completed':r['actual_objective_completed'].lower()=='true',
                    'world_changed':r['actual_world_changed'].lower()=='true',
                    'a1_action':int(r['a1_action']),'a2_action':int(r['a2_action'])}
        out['seed_table'].append(row)
    # Compare raw if provided
    if raw_dir and raw_dir.exists():
        raw={}
        for f in sorted(raw_dir.glob('*.jsonl')):
            evs=[json.loads(l) for l in f.open() if l.strip()]
            init=[e for e in evs if e.get('event')=='trial_initialized']
            if not init: continue
            tid=init[0]['trial_id']
            if not any(r['trial_id']==tid for r in rows): continue
            raw[tid]=evs
        out['raw_files_matched']=len(raw)
        out['raw_checks']={'all_have_2_observations':all(len([e for e in evs if e.get('event')=='observation'])==2 for evs in raw.values()),
            'all_have_2_decisions':all(len([e for e in evs if e.get('event')=='decision'])==2 for evs in raw.values()),
            'all_have_action_executed':all(len([e for e in evs if e.get('event')=='action_executed'])==1 for evs in raw.values()),
            'all_objective_completed':all(next(e for e in evs if e.get('event')=='outcome').get('actual_objective_completed') for evs in raw.values()),
            'all_world_changed':all(next(e for e in evs if e.get('event')=='outcome').get('actual_world_changed') for evs in raw.values()),
            'any_semantic_success':sum(1 for evs in raw.values() if next(e for e in evs if e.get('event')=='outcome').get('joint_success') is not None)}
    out_path.write_text(json.dumps(out,indent=2,sort_keys=True))
    print(json.dumps({k:out['contrasts'][k]['collective_reward'] for k in out['contrasts']},indent=2))
    print('Holm',out['multiple_comparison'])
if __name__=='__main__': main()

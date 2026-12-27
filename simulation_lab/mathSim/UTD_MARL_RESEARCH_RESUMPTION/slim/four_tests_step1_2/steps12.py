import sys, json, numpy as np
exec(open('probe.py').read().split('t0=time.time()')[0])
def make(site,dwell,sender=True):
    e=M.make_ma_env("A",seed=0,max_steps=4000); e.reset()
    e.pos[0]=site if sender else (2,2); e.pos[1]=(28,28)
    for _ in range(dwell): e.step([H if sender else REST,REST])
    return e
FA,FM=0,1
r1={}
for site in [(16,16),(9,21),(23,10)]:
    for dwell in (50,200,400):
        e=make(site,dwell); e.pos[0]=(2,2); m0=float(e.grid.state_matrix()[FM][site]); steps=0; elig=None
        for t in range(1,801):
            e.step([REST,REST]); S=e.grid.state_matrix()
            if S[FM][site]>0.1: steps=t
            if elig is None and S[FA][site]<0.01 and S[FM][site]>0.1: elig=t
        r1[f'site{site}_dwell{dwell}']=dict(M_at_leave=round(m0,3),M_after_800=round(float(S[FM][site]),3),steps_above_0_1=steps,first_usable=elig)
for k,v in r1.items(): print(k,v)
json.dump(r1,open('step1_trace_production.json','w'),indent=1)
# step 2
a=make((16,16),400); a.pos[0]=(2,2); b=make((16,16),400,False); r2={}
for wait in (0,200):
    for _ in range(wait): a.step([REST,REST]); b.step([REST,REST])
    for d in range(0,8):
        a.pos[1]=b.pos[1]=(16,16+d)
        oa=a._obs_single(1)[:30].reshape(5,6); ob=b._obs_single(1)[:30].reshape(5,6)
        gap=float(np.abs(np.log10(oa[:,1]+1e-4)-np.log10(ob[:,1]+1e-4)).max())
        r2[f'after{wait}_dist{d}']=round(gap,3)
print(r2); json.dump(r2,open('step2_observability.json','w'),indent=1)
# extra: payoff with sender still on its site
def payoff(sender_stays,pos,act,n=800):
    e=make((16,16),400); e.pos[0]=(16,16) if sender_stays else (2,2); e.pos[1]=pos; tot=0
    for t in range(n): e.step([REST,act]); tot+=e.last_records[1]['total']
    return round(float(tot),1),tuple(e.pos[1])
x={'sender_left__rest_on_site':payoff(False,(16,16),REST),'sender_stays__rest_next_to_it':payoff(True,(16,17),REST),
   'harvest_elsewhere':payoff(False,(24,24),H)}
print(x); json.dump(x,open('extra_sender_present.json','w'),indent=1)

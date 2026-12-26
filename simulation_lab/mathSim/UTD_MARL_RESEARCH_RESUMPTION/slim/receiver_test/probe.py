import sys, time, numpy as np
R='/home/claude/utd_review/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION'
sys.path[:0]=[R+'/multi_agent/comprehensive_resolution', R+'/multi_agent', R+'/scripts', R+'/accelerated_backend']
sys.dont_write_bytecode=True
from preflight.common import init_production_backend
M=init_production_backend()
H,REST=0,1
T=(16,16); HOME=(16,22); PARK=(2,2)
def build(sender, dwell=400):
    e=M.make_ma_env("A",seed=0,max_steps=1200); e.reset()
    e.pos[0]=T if sender else PARK; e.pos[1]=HOME
    for _ in range(dwell): e.step([H if sender else REST, REST])
    return e
def run(sender, where, act, n=800):
    e=build(sender); e.pos[0]=PARK; e.pos[1]=T if where=='sender_site' else HOME
    rec=har=0.0; first=None; el=0; snap=[]
    for t in range(n):
        a=act(t,e)
        e.step([REST,a]); r=e.last_records[1]
        rec+=r['recovery']; har+=r['harvest']; el+=r['recovery_eligible']
        if r['recovery_eligible'] and first is None: first=t
    return dict(recovery=round(rec,2),harvest=round(har,2),total=round(rec+har+0.01*n,2),eligible_steps=el,first_eligible=first)
t0=time.time()
pol={'rest':lambda t,e:REST,'harvest':lambda t,e:H,'harvest25_then_rest':lambda t,e:H if t<25 else REST,'harvest250_then_rest':lambda t,e:H if t<250 else REST}
for s in (True,False):
  for w in ('sender_site','own_cell'):
    for n,p in pol.items(): print('sender' if s else 'NO_sender',w,n,run(s,w,p))
print(time.time()-t0)

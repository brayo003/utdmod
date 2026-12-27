import numpy as np, pickle, json
exec(open('crop.py').read())
src=open('train.py').read(); exec(src[src.index('def fwd'):src.index('def back')])
ORIG=SND.copy(); C=N//2
def run(pi,start,cond,target=(C,C)):
    e=Env(cond!='removed',start)
    if cond=='moved':
        d=(target[0]-C,target[1]-C); e.S=np.roll(ORIG,d,axis=(1,2)).copy(); e.D=e.S.copy()
    if cond=='scrambled':
        p=np.random.RandomState(5).permutation(N*N); e.S=ORIG.reshape(len(ORIG),-1)[:,p].reshape(ORIG.shape).copy(); e.D=e.S.copy()
    near=0; rec=0.0; tot=0.0
    while e.t<800:
        a=int(fwd(pi,e.obs(cond=='memory_hidden')[None])[0][0].argmax())
        for _ in range({0:25,1:100}.get(a,1)):
            if e.t>=800: break
            tot+=e.step(a); x,y=e.pos
            if abs(x-target[0])+abs(y-target[1])<=1:
                near+=1; m=e.S[FM,x,y]
                if e.S[FA,x,y]<0.01 and m>0.1: rec+=0.3*m
    return near/800, rec, tot
MOVED=(C+4,C)
out={}
for cond in ['present','removed','moved','scrambled','memory_hidden']:
    rows=[]
    for s in range(1,6):
        pi=pickle.load(open(f'pi_A{s}.pkl','rb'))
        tg=MOVED if cond=='moved' else (C,C)
        starts=[(x+(4 if cond=='moved' else 0),y) for x,y in TEST]
        v=np.array([run(pi,st,cond,tg) for st in starts])
        rows.append(dict(seed=s,time_at_site=round(float(v[:,0].mean()),3),site_recovery=round(float(v[:,1].mean()),1),total=round(float(v[:,2].mean()),1)))
    out[cond]=rows; print(cond,[(r['time_at_site'],r['site_recovery'],r['total']) for r in rows],flush=True)
# range: starts further away
far={}
pi=pickle.load(open('pi_A1.pkl','rb'))
for d in (3,4,5,6):
    st=[(C+d,C),(C-d,C),(C,C+d),(C,C-d)]
    far[d]=[round(float(np.mean([run(pickle.load(open(f'pi_A{s}.pkl','rb')),p,'present')[0]>0.5 for p in st])),2) for s in range(1,6)]
print('share of starts that reach and stay, by distance',far)
json.dump(dict(conditions=out,by_distance=far),open('steps3_4.json','w'),indent=1)

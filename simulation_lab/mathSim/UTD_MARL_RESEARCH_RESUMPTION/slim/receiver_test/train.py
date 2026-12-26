import numpy as np, sys, time, pickle, os
exec(open('crop.py').read())
arm,seed=sys.argv[1],int(sys.argv[2]); sender=arm in('A','C'); hold=1 if arm=='C' else 25
def init(r,out,sc):
    sz=[31,64,64,out]; p=[]
    for i in range(3):
        p+=[r.randn(sz[i],sz[i+1])/np.sqrt(sz[i])*(sc if i==2 else 1.4),np.zeros(sz[i+1])]
    return p
def fwd(p,x):
    h1=np.tanh(x@p[0]+p[1]); h2=np.tanh(h1@p[2]+p[3]); return h2@p[4]+p[5],h1,h2
def back(p,x,h1,h2,g):
    g4=h2.T@g; g5=g.sum(0); d=(g@p[4].T)*(1-h2**2); g2=h1.T@d; g3=d.sum(0)
    d=(d@p[2].T)*(1-h1**2); return [x.T@d,d.sum(0),g2,g3,g4,g5]
def adam(p,g,st,lr):
    st['t']+=1
    for i in range(len(p)):
        st['m'][i]=.9*st['m'][i]+.1*g[i]; st['v'][i]=.999*st['v'][i]+.001*g[i]**2
        p[i]-=lr*(st['m'][i]/(1-.9**st['t']))/(np.sqrt(st['v'][i]/(1-.999**st['t']))+1e-8)
def soft(l): e=np.exp(l-l.max(-1,keepdims=True)); return e/e.sum(-1,keepdims=True)
ck=f'ck_{arm}{seed}.pkl'
if os.path.exists(ck): pi,vf,sp,sv,r,ep,hist=pickle.load(open(ck,'rb'))
else:
    r=np.random.RandomState(1000+seed); pi=init(r,6,.01); vf=init(r,1,1.0)
    new=lambda p:{'t':0,'m':[0*a for a in p],'v':[0*a for a in p]}
    sp,sv,ep,hist=new(pi),new(vf),0,[]
EPS=1600; t0=time.time(); lam=.95; gam=.99 if hold>1 else .999
while ep<EPS and time.time()-t0<270:
    O=[];Ac=[];LP=[];ADV=[];RET=[];rets=[]
    for _ in range(16):
        e=Env(sender,(8,8) if (ep<800 and r.rand()<0.5) else TRAIN[r.randint(12)]); o=e.obs(); traj=[]; tot=0
        while e.t<800:
            pr=soft(3*np.tanh(fwd(pi,o[None])[0]/3))[0]; a=min(5,int(np.searchsorted(pr.cumsum(),r.rand())))
            rw=e.macro(a,hold); tot+=rw
            traj.append((o,a,np.log(pr[a]+1e-12),rw/10)); o=e.obs()
        X=np.array([q[0] for q in traj]); V=fwd(vf,X)[0][:,0]; adv=np.zeros(len(traj)); g=0
        for i in range(len(traj)-1,-1,-1):
            nv=V[i+1] if i+1<len(traj) else 0
            g=traj[i][3]+gam*nv-V[i]+gam*lam*g; adv[i]=g
        O+=list(X);Ac+=[q[1] for q in traj];LP+=[q[2] for q in traj];ADV+=list(adv);RET+=list(adv+V);rets.append(tot);ep+=1
    O=np.array(O);Ac=np.array(Ac);LP=np.array(LP);ADV=np.array(ADV);RET=np.array(RET)
    ADV=(ADV-ADV.mean())/(ADV.std()+1e-8); n=len(O)
    for _ in range(4):
        idx=r.permutation(n)
        for s in range(0,n,128):
            j=idx[s:s+128]; x=O[j]; m=len(j)
            z,h1,h2=fwd(pi,x); l=3*np.tanh(z/3); p=soft(l); lp=np.log(p+1e-12); ratio=np.exp(lp[np.arange(m),Ac[j]]-LP[j])
            act=(ratio*ADV[j]<=np.clip(ratio,.8,1.2)*ADV[j]+1e-12)
            oh=np.eye(6)[Ac[j]]
            gl=-(act*ratio*ADV[j])[:,None]*(oh-p)
            H=-(p*lp).sum(1,keepdims=True); gl+=max(0.02,0.15*(1-ep/1200))*p*(lp+H)
            adam(pi,back(pi,x,h1,h2,gl*(1-np.tanh(z/3)**2)/m),sp,7e-4)
            v,h1,h2=fwd(vf,x); adam(vf,back(vf,x,h1,h2,(v-RET[j][:,None])/m),sv,3e-3)
    hist.append((ep,float(np.mean(rets))))
pickle.dump((pi,vf,sp,sv,r,ep,hist),open(ck,'wb'))
print(arm,seed,'episodes',ep,'mean train return: first',round(hist[0][1],1),'curve',[round(h[1]) for h in hist[::12]],'last',round(np.mean([h[1] for h in hist[-5:]]),1))

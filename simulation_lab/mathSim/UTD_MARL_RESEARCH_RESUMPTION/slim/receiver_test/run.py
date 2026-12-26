import numpy as np, sys, json, pickle, time
exec(open('crop.py').read())
src=open('train.py').read()
exec(src[src.index('def init'):src.index('ck=')])
bound=lambda z:3*np.tanh(z/3)
new=lambda p:{'t':0,'m':[0*a for a in p],'v':[0*a for a in p]}
def teacher(o):
    lm=[(o[6*k+1]-1)*4 for k in range(5)]                  # log10(M+1e-4)
    M=[10**v-1e-4 for v in lm]
    best=int(np.argmax(M))
    if best==0 and M[0]>0.3: return 1
    if best>0 and M[best]>0.002: return [None,2,3,5,4][best]
    return 0
def evaluate(pi,sender,zero_m=False,use_teacher=False):
    R=[];S=[]
    for st in TEST:
        e=Env(sender,st); tot=0
        while e.t<800:
            o=e.obs(zero_m)
            a=teacher(o) if use_teacher else int(fwd(pi,o[None])[0][0].argmax())
            tot+=e.macro(a)
        R.append(tot); S.append(e.rec_site)
    return round(float(np.mean(R)),1), round(float(np.mean(S)),1)
def clone(seed):
    r=np.random.RandomState(2000+seed); pi=init(r,6,.01); vf=init(r,1,1.0); sp,sv=new(pi),new(vf)
    X=[];Y=[];G=[]
    for i,st in enumerate(TRAIN):
        for sender in (True,False):
            e=Env(sender,st); o_,a_,w=[],[],[]
            while e.t<800:
                o=e.obs(); a=teacher(o)
                o_.append(o); a_.append(a)
                act=a if r.rand()>0.1 else int(r.randint(2,6))   # small detours so recovery is demonstrated
                w.append(e.macro(act)/10)
            g=0; ret=[]
            for x in w[::-1]: g=x+.99*g; ret.append(g)
            X+=o_;Y+=a_;G+=ret[::-1]
    X=np.array(X);Y=np.array(Y);G=np.array(G)
    for _ in range(400):
        j=r.randint(len(X),size=128); x=X[j]
        z,h1,h2=fwd(pi,x); p=soft(bound(z)); g=(p-np.eye(6)[Y[j]])*(1-np.tanh(z/3)**2)
        adam(pi,back(pi,x,h1,h2,g/128),sp,3e-3)
        v,h1,h2=fwd(vf,x); adam(vf,back(vf,x,h1,h2,(v-G[j][:,None])/128),sv,3e-3)
    acc=float((fwd(pi,X)[0].argmax(1)==Y).mean())
    return r,pi,vf,round(acc,3)
def ppo(r,pi,vf,sender,EPS=640):
    sp,sv=new(pi),new(vf); ep=0
    while ep<EPS:
        O=[];Ac=[];LP=[];ADV=[];RET=[]
        for _ in range(16):
            e=Env(sender,TRAIN[r.randint(12)]); o=e.obs(); tr=[]
            while e.t<800:
                pr=soft(bound(fwd(pi,o[None])[0]))[0]; a=min(5,int(np.searchsorted(pr.cumsum(),r.rand())))
                tr.append((o,a,np.log(pr[a]+1e-12),e.macro(a)/10)); o=e.obs()
            X=np.array([q[0] for q in tr]); V=fwd(vf,X)[0][:,0]; adv=np.zeros(len(tr)); g=0
            for i in range(len(tr)-1,-1,-1):
                g=tr[i][3]+.99*(V[i+1] if i+1<len(tr) else 0)-V[i]+.99*.95*g; adv[i]=g
            O+=list(X);Ac+=[q[1] for q in tr];LP+=[q[2] for q in tr];ADV+=list(adv);RET+=list(adv+V);ep+=1
        O=np.array(O);Ac=np.array(Ac);LP=np.array(LP);ADV=np.array(ADV);RET=np.array(RET)
        ADV=(ADV-ADV.mean())/(ADV.std()+1e-8)
        for _ in range(4):
            idx=r.permutation(len(O))
            for s in range(0,len(O),128):
                j=idx[s:s+128]; x=O[j]; m=len(j)
                z,h1,h2=fwd(pi,x); p=soft(bound(z)); lp=np.log(p+1e-12); ratio=np.exp(lp[np.arange(m),Ac[j]]-LP[j])
                act=(ratio*ADV[j]<=np.clip(ratio,.8,1.2)*ADV[j]+1e-12)
                gl=-(act*ratio*ADV[j])[:,None]*(np.eye(6)[Ac[j]]-p)
                H=-(p*lp).sum(1,keepdims=True); gl+=0.01*p*(lp+H)
                adam(pi,back(pi,x,h1,h2,gl*(1-np.tanh(z/3)**2)/m),sp,3e-4)
                v,h1,h2=fwd(vf,x); adam(vf,back(vf,x,h1,h2,(v-RET[j][:,None])/m),sv,3e-3)
    return pi
def seed_run(seed,arm):
    r,pi,vf,acc=clone(seed)
    out={'seed':seed,'arm':arm,'clone_accuracy':acc,'clone_with':evaluate(pi,True),'clone_without':evaluate(pi,False)}
    pi=ppo(r,pi,vf,arm=='A')
    out.update(ppo_with=evaluate(pi,True),ppo_without=evaluate(pi,False),ppo_with_zeroM=evaluate(pi,True,True))
    pickle.dump(pi,open(f'pi_{arm}{seed}.pkl','wb')); json.dump(out,open(f'res_{arm}{seed}.json','w')); print(out,flush=True)

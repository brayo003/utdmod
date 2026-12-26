import sys, numpy as np
exec(open('probe.py').read().split('t0=time.time()')[0].replace('import sys, time, numpy as np','import sys, time'))
import accelerated_substrate as A
K=A.integrate_step
FA,FM,FD,FB,FS=A.F_ACT,A.F_MEM,A.F_DEP,A.F_BAS,A.F_SRES
MOVES={2:(0,-1),3:(0,1),4:(1,0),5:(-1,0)}   # checked against env below
class Fast:
    def __init__(s,S,res,pos,pv):
        s.S=S.copy(); s.D=S.copy(); s.res=res.copy(); s.pos=list(pos); s.pv=pv
        s.imp=np.zeros((32,32)); s.ext=np.zeros((32,32))
    def step(s,a):
        x,y=s.pos
        if a in MOVES:
            dx,dy=MOVES[a]; x=min(31,max(0,x+dx)); y=min(31,max(0,y+dy)); s.pos=[x,y]
        har=0.0; s.imp[x,y]=0; s.ext[x,y]=0
        if a==0:
            har=min(0.1,s.res[y,x]); s.res[y,x]-=har; s.imp[x,y]=0.12; s.ext[x,y]=1.0
        preD=s.S[FD,x,y]
        K(s.S,s.D,s.imp,s.ext,32,32,s.pv); s.S,s.D=s.D,s.S
        s.imp[x,y]=0; s.ext[x,y]=0
        np.minimum(100.0, s.res+0.02*(1.0/(1.0+s.S[FA].T+s.S[FD].T)), out=s.res)
        am=s.S[FA,x,y]; m=s.S[FM,x,y]
        rec=0.3*m if (am<0.01 and m>0.1) else 0.0
        return 0.01+har-0.5*max(0.0,s.S[FD,x,y]-preD)+rec, rec, har
    def obs(s):
        x,y=s.pos; o=np.zeros(30)
        for k,(dx,dy) in enumerate(((0,0),(0,-1),(0,1),(-1,0),(1,0))):
            i,j=x+dx,y+dy
            if 0<=i<32 and 0<=j<32:
                o[6*k:6*k+5]=s.S[[FA,FM,FD,FB,FS],i,j]; o[6*k+5]=s.res[j,i]/100.0
        return o

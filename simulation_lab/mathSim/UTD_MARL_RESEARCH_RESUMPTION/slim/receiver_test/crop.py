import numpy as np, sys
from numba import njit
sys.path.insert(0,'.'); R='/home/claude/utd_review/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION'
sys.path[:0]=[R+'/accelerated_backend',R+'/scripts']; sys.dont_write_bytecode=True
import accelerated_substrate as A
N=16
z=np.load('crop.npz'); SND,RES,PV=z['S'],z['res'],z['pv']; BLANK=np.load('blank.npz')['S']
FA,FM,FD,FB,FS=A.F_ACT,A.F_MEM,A.F_DEP,A.F_BAS,A.F_SRES
MOVES={2:(0,-1),3:(0,1),4:(1,0),5:(-1,0)}
class Env:
    def __init__(s,sender,start):
        s.S=(SND if sender else BLANK).copy(); s.D=s.S.copy()
        s.res=RES.copy() if sender else np.full((N,N),100.0)
        s.pos=list(start); s.imp=np.zeros((N,N)); s.ext=np.zeros((N,N)); s.t=0; s.rec_site=0.0
    def step(s,a):
        x,y=s.pos
        if a in MOVES:
            dx,dy=MOVES[a]; x=min(N-1,max(0,x+dx)); y=min(N-1,max(0,y+dy)); s.pos=[x,y]
        har=0.0
        if a==0:
            har=min(0.1,s.res[y,x]); s.res[y,x]-=har; s.imp[x,y]=0.12; s.ext[x,y]=1.0
        pre=s.S[FD,x,y]
        A.integrate_step(s.S,s.D,s.imp,s.ext,N,N,PV); s.S,s.D=s.D,s.S
        s.imp[x,y]=0; s.ext[x,y]=0
        s.res=np.minimum(100.0,s.res+0.02/(1.0+s.S[FA].T+s.S[FD].T))
        m=s.S[FM,x,y]; rec=0.3*m if (s.S[FA,x,y]<0.01 and m>0.1) else 0.0
        if abs(x-N//2)+abs(y-N//2)<=1: s.rec_site+=rec
        s.t+=1
        return 0.01+har-0.5*max(0.0,s.S[FD,x,y]-pre)+rec
    def obs(s,zero_m=False):
        x,y=s.pos; o=np.zeros(31)
        for k,(dx,dy) in enumerate(((0,0),(0,-1),(0,1),(-1,0),(1,0))):
            i,j=x+dx,y+dy
            if 0<=i<N and 0<=j<N:
                o[6*k:6*k+4]=np.log10(s.S[[FA,FM,FD,FB],i,j]+1e-4)/4+1
                o[6*k+4]=s.S[FS,i,j]; o[6*k+5]=s.res[j,i]/100
                if zero_m: o[6*k+1]=0.0
        o[30]=s.t/800
        return o
    def macro(s,a,hold=25):
        r=0.0
        for _ in range((hold if a==0 else 4*hold if hold>1 else 1) if a<2 else 1):
            if s.t>=800: break
            r+=s.step(a)
        return r
OFF=[(dx,dy) for dx in range(-3,4) for dy in range(-3,4) if 1<=abs(dx)+abs(dy)<=3]
perm=np.random.RandomState(7).permutation(len(OFF))
TRAIN=[(N//2+OFF[i][0],N//2+OFF[i][1]) for i in perm[:12]]
TEST=[(N//2+OFF[i][0],N//2+OFF[i][1]) for i in perm[12:]]

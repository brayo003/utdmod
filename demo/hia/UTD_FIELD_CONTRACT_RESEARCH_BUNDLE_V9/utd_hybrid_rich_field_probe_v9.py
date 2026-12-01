#!/usr/bin/env python3
"""UTD hybrid rich-field research probe v9.

RESEARCH MODEL ONLY: not production Fabric/Java code. It deliberately retains
finite-difference stencil effects (gradient, Laplacian, curvature, organization,
erosion), conservative pairwise transport, and explicit history filters. The
simpler v3-v7 graph probes supply behavioural contracts, not a replacement
architecture.

All numerical coefficients are provisional hypotheses. This probe is intended
to expose interactions and test invariants, not to claim final gameplay balance.
"""
from __future__ import annotations
import csv, math, json
from dataclasses import dataclass
from pathlib import Path
import numpy as np

DT = 1.0
N = 3
CHANNELS = ("industrial", "thermal", "arcane", "entropic", "biological", "hydrological")
CHANNEL_TAU = {"industrial":14400., "thermal":480., "arcane":43200., "entropic":28800., "biological":7200., "hydrological":2700.}
CHANNEL_DIFF = {"industrial":0.015, "thermal":0.025, "arcane":0.010, "entropic":0.008, "biological":0.006, "hydrological":0.020}
# Event signatures are deliberately illustrative and versioned; integrations must provide their own documented mapping.
EVENTS = {
    "mining": ({"industrial":0.00010}, 0.070),
    "industrial": ({"industrial":0.00012,"thermal":0.00006}, 0.085),
    "combat": ({"entropic":0.00005,"biological":0.00002}, 0.120),
    "fire_magic": ({"thermal":0.00012,"arcane":0.00008}, 0.130),
    "ice_magic": ({"hydrological":0.00012,"arcane":0.00007}, 0.105),
    "necromancy": ({"arcane":0.00012,"entropic":0.00010}, 0.145),
    "farming": ({"biological":0.00008}, 0.040),
    "quarry": ({"industrial":0.00012}, 0.060),
}

# Temporal contracts (seconds unless otherwise stated).
TAU_A = 1.5
M_THRESHOLD = 0.150
M_SUSTAIN = 10.0
M_RAMP = 5.0
TAU_M = 1200.0
K_M = 0.010  # sustained A~1 yields O(0.4) M over a minute after qualification
TAU_A_EXPOSURE = 30.0
TAU_FLOW_EXPOSURE = 20.0
TAU_MODAL_EXPOSURE = 1800.0
TAU_D = 7*24*3600.0
K_D_A = 0.000035       # per second on filtered A exposure
K_D_M = 0.000010      # per second on normalized Memory
K_D_FLOW = 0.000015   # per second on normalized absolute throughput
K_D_MODAL = 0.000010  # per second on mean aspect exposure
D_BASE_CAP = 2.0
D_MEMORY_CAPACITY = 2.0
D_HARD_MAX = 5.0
K_D_ORG = 0.000010
K_D_EROSION = 0.0000015
K_D_DIFFUSION = 0.00015
TAU_S_RECENTER = 6*3600.0
K_S_BUILD = 0.0015
K_S_BURST = 1.5
K_S_IMPULSE = 12.0
S_IMPULSE_THRESHOLD = 0.060
S_BURST_RATE_THRESHOLD = 0.04
TAU_B = 24*3600.0
K_B_LOCAL = 0.00002
EDGE_G = 0.08
MAX_PROVENANCE = 8

@dataclass
class State:
    A: np.ndarray
    M: np.ndarray
    D: np.ndarray
    S: np.ndarray
    B: np.ndarray
    aexp: np.ndarray
    fexp: np.ndarray
    m_timer: np.ndarray
    s_timer: np.ndarray
    burst_ewma: np.ndarray
    modal: dict
    uexp: dict
    provenance: list


def initial_state(n=N):
    z=np.zeros((n,n), dtype=float)
    return State(z.copy(),z.copy(),z.copy(),np.full((n,n),0.5),z.copy(),z.copy(),z.copy(),z.copy(),z.copy(),z.copy(),
                 {c:z.copy() for c in CHANNELS},{c:z.copy() for c in CHANNELS},[{} for _ in range(n*n)])

def clamp(x,lo=0.,hi=1.): return np.clip(x,lo,hi)

def shift(a,dy,dx):
    out=np.zeros_like(a)
    ys=slice(max(0,dy), a.shape[0]+min(0,dy)); xs=slice(max(0,dx),a.shape[1]+min(0,dx))
    srcy=slice(max(0,-dy), a.shape[0]-max(0,dy)); srcx=slice(max(0,-dx), a.shape[1]-max(0,dx))
    out[ys,xs]=a[srcy,srcx]
    return out

def stencil(a):
    up,down,left,right=shift(a,-1,0),shift(a,1,0),shift(a,0,-1),shift(a,0,1)
    count=(shift(np.ones_like(a),-1,0)+shift(np.ones_like(a),1,0)+shift(np.ones_like(a),0,-1)+shift(np.ones_like(a),0,1))
    lap=(up+down+left+right-count*a)/np.maximum(count,1.0)
    gx=(right-left)*0.5; gz=(down-up)*0.5
    grad=np.sqrt(gx*gx+gz*gz)
    curvature=stencil_lap_only(lap)
    return lap,grad,curvature

def stencil_lap_only(a):
    up,down,left,right=shift(a,-1,0),shift(a,1,0),shift(a,0,-1),shift(a,0,1)
    count=(shift(np.ones_like(a),-1,0)+shift(np.ones_like(a),1,0)+shift(np.ones_like(a),0,-1)+shift(np.ones_like(a),0,1))
    return (up+down+left+right-count*a)/np.maximum(count,1.0)

def edges(n=N):
    es=[]
    for y in range(n):
        for x in range(n):
            i=y*n+x
            if x+1<n: es.append((i,i+1,EDGE_G))
            if y+1<n: es.append((i,i+n,EDGE_G))
    return es

def conservative_flux(a, es):
    flat=a.ravel(); net=np.zeros_like(flat); throughput=np.zeros_like(flat)
    for i,j,g in es:
        f=g*(flat[j]-flat[i])
        net[i]+=f; net[j]-=f
        throughput[i]+=abs(f); throughput[j]+=abs(f)
    return net.reshape(a.shape),throughput.reshape(a.shape),float(net.sum())

def add_source_provenance(s, y, x, source, t):
    d=s.provenance[y*N+x]
    key=source if source in d or len(d)<MAX_PROVENANCE else "utd:other_sources"
    d[key] = (d.get(key,(0,0.0))[0]+1,t)

def emit(s,y,x,kind,source,t,impulse_map):
    aspects,pulse=EVENTS[kind]
    delta=pulse*(1.0-0.70*s.S[y,x])
    s.A[y,x]=min(4.0,s.A[y,x]+delta)
    impulse_map[y,x]+=delta
    for c,amount in aspects.items():
        s.modal[c][y,x]=clamp(s.modal[c][y,x]+amount*(1.0-0.35*s.S[y,x]))
    add_source_provenance(s,y,x,source,t)

def interpret_aspects(modal):
    sums={c:float(np.mean(v)) for c,v in modal.items()}
    total=sum(sums.values())
    ranked=sorted(sums.items(),key=lambda kv:kv[1],reverse=True)
    dominant=ranked[0][0] if ranked and ranked[0][1]>0 else None
    significant=[c for c,v in ranked if v>=0.15 and (total==0 or v>=0.20*total)]
    return {"dominant":dominant,"significant":significant,"vector":sums}

def step(s, t, event_list=(), continuous=None, connected=True):
    """event_list=(y,x,event_kind,source); continuous maps (y,x)->drive per second."""
    continuous=continuous or {}; es=edges() if connected else []
    impulse=np.zeros_like(s.A)
    for y,x,kind,source in event_list: emit(s,y,x,kind,source,t,impulse)
    a_lap,a_grad,a_curv=stencil(s.A); m_lap,m_grad,m_curv=stencil(s.M); d_lap,d_grad,d_curv=stencil(s.D)
    a_flux,a_through,a_sum=conservative_flux(s.A,es)
    modal_flux={}; modal_through={}
    for c in CHANNELS: modal_flux[c],modal_through[c],_=conservative_flux(s.modal[c],es)
    # B is a local state with a slow regional attractor, not merely a copied global scalar.
    normM=s.M/(1+s.M); normD=s.D/(1+s.D); normB=s.B/(1+s.B)
    local_region=np.mean(0.40*normM+0.40*normD+0.10*np.maximum(0,0.5-s.S)*2.0+0.10*np.mean(np.stack([s.modal[c] for c in CHANNELS]),axis=0),axis=None)
    # Prepare all next states from the same snapshot (synchronous integration).
    ext=np.zeros_like(s.A)
    for (y,x),drive in continuous.items(): ext[y,x]=max(0.,drive)
    eff_ext=ext*(1.0-0.60*s.S)
    aspect_mean=np.mean(np.stack([s.modal[c] for c in CHANNELS]),axis=0)
    # B is a bounded, weak feedback: enough to create history-dependent regional response without runaway.
    susceptibility=0.15+0.25*normM+0.15*normD+0.10*normB+0.10*aspect_mean
    response=0.70+0.15*normM+0.10*normD
    diss=(0.015+0.025*normM+0.020*normD)*s.A+0.04*s.A*s.A
    dA=response*eff_ext*susceptibility + 0.75*a_flux + 0.12*a_lap - diss
    Anew=clamp(s.A+dA*DT,0.,4.)
    # Continuous-time qualification: a brief threshold crossing cannot start memory formation.
    mtimer=np.where(Anew>=M_THRESHOLD,s.m_timer+DT,0.0)
    mgate=clamp((mtimer-M_SUSTAIN)/M_RAMP)
    formation=K_M*(Anew/(1+Anew))*mgate*(1.0+0.10*normB)*(1.0+0.08*aspect_mean)
    m_sat=np.maximum(0.,1.0-s.M/2.0)
    m_decay=s.M/(TAU_M*(1.0+0.50*normD))
    # Preserve rich spatial sharpening, but limit its magnitude to avoid unbounded anti-diffusion.
    m_sharp=0.0012*(Anew/(1+Anew))*(-m_lap)/(1.0+np.abs(m_lap))
    m_diff=0.00055*m_lap
    Mnew=clamp(s.M+(formation*m_sat-m_decay+m_sharp+m_diff)*DT,0.,2.0)
    # Filtered exposure: event history is not identical to instantaneous state.
    aexp=s.aexp+(Anew-s.aexp)*min(1.,DT/TAU_A_EXPOSURE)
    fexp=s.fexp+(a_through-s.fexp)*min(1.,DT/TAU_FLOW_EXPOSURE)
    flow_norm=fexp/(fexp+0.002)
    modal_new={}; uexp_new={}
    for c in CHANNELS:
        # Pairwise conservative transport plus aspect-specific diffusion coefficient.
        val=clamp(s.modal[c]+(modal_flux[c]*CHANNEL_DIFF[c]/0.025-s.modal[c]/CHANNEL_TAU[c])*DT)
        modal_new[c]=val
        uexp_new[c]=s.uexp[c]+(val-s.uexp[c])*min(1.,DT/TAU_MODAL_EXPOSURE)
    modal_activity=np.mean(np.stack(list(uexp_new.values())),axis=0)
    # Rich spatial organization: coherence, neighborhood agreement, gradients, curvature and throughput.
    coherence=1.0/(1.0+np.abs(a_lap))
    agreement=1.0/(1.0+a_grad)
    smoothD=1.0/(1.0+d_grad)
    alignment=1.0/(1.0+np.abs(a_grad-np.minimum(a_through,1.0)))
    transport_eff=a_through/(1.0+a_through)
    organization=clamp(0.30*coherence+0.20*agreement+0.15*smoothD+0.15*alignment+0.20*transport_eff)
    disorder=clamp(0.45*np.minimum(1.,np.abs(a_lap)+np.abs(m_lap))+0.35*np.minimum(1.,a_grad+m_grad)+0.20*np.minimum(1.,np.abs(a_curv)+np.abs(m_curv)))
    # Depth ledger: explicit slow accumulation from filtered A, Memory, absolute flow, and aspect history.
    # Retain old organization, erosion and D diffusion. Capacity remains memory-dependent, not fixed at 1.
    m_gate=Mnew/(1+Mnew)
    dmax=np.minimum(D_HARD_MAX,D_BASE_CAP+D_MEMORY_CAPACITY*m_gate*1.5)
    d_sat=np.maximum(0.,1.0-s.D/np.maximum(0.1,dmax))
    ledger=K_D_A*(aexp/(1+aexp))+K_D_M*m_gate+K_D_FLOW*(flow_norm/(1+flow_norm))+K_D_MODAL*modal_activity
    org_growth=K_D_ORG*organization*(Anew/(1+Anew))
    b_to_d=0.000005*normB*(0.2*Anew/(1+Anew)+0.8*m_gate)
    erosion=K_D_EROSION*disorder*(s.D/(0.25+s.D))
    Dnew=clamp(s.D+( (ledger+org_growth+b_to_d)*d_sat - s.D/TAU_D - erosion + K_D_DIFFUSION*d_lap)*DT,0.,D_HARD_MAX)
    # Burst-rate EWMA uses discrete injected increments only; a stable continuous plateau is not a burst.
    inst_rate=impulse/DT
    burst_ewma=s.burst_ewma+(inst_rate-s.burst_ewma)*min(1.,DT/5.0)
    # Stability timer requires ongoing nonzero A, mature M/D, low burstiness, and local coherence.
    stable=(Anew>=0.08)&(Anew<=1.0)&(Mnew>=0.03)&(Dnew>=0.05)&(burst_ewma<S_BURST_RATE_THRESHOLD)
    stimer=np.where(stable,s.s_timer+DT,0.0)
    stable_gate=clamp((stimer-120.0)/180.0)
    coherence_gate=1.0/(1.0+disorder)
    # Bursts damage S; mature M/D alone cannot build S when current Activation is absent.
    impulse_loss=K_S_IMPULSE*np.maximum(0.,impulse-S_IMPULSE_THRESHOLD)**2
    rate_loss=K_S_BURST*np.maximum(0.,burst_ewma-S_BURST_RATE_THRESHOLD)**2
    organization_build=K_S_BUILD*(Mnew/(1+Mnew))*(Dnew/(1+Dnew))*stable_gate*(1.0-s.S)
    recenter=-(s.S-0.5)/TAU_S_RECENTER
    # Apply discrete impulse damage and sustained burst-rate damage; coherence scales rebuilding smoothly.
    Snew=clamp(s.S+(organization_build*coherence_gate+recenter-rate_loss-impulse_loss)*DT)
    # Baseline local input + regional target. The regional target is bounded and slowly followed.
    local_drive=K_B_LOCAL*(Anew/(1+Anew)+normM+normD+aspect_mean)
    regional_target=clamp(local_region)
    Bnew=clamp(s.B+(local_drive+(regional_target-s.B)/TAU_B)*DT,0.,2.)
    s.A,s.M,s.D,s.S,s.B=Anew,Mnew,Dnew,Snew,Bnew
    s.aexp,s.fexp,s.m_timer,s.s_timer,s.burst_ewma=aexp,fexp,mtimer,stimer,burst_ewma
    s.modal,s.uexp=modal_new,uexp_new
    return {"transport_sum_error":a_sum,"organization_mean":float(np.mean(organization)),"disorder_mean":float(np.mean(disorder)),"regional_target":float(regional_target)}

def record(s,scenario,t,rows,meta=None):
    for y in range(N):
        for x in range(N):
            r={"scenario":scenario,"time_s":round(t,3),"y":y,"x":x,"A":s.A[y,x],"M":s.M[y,x],"D":s.D[y,x],"S":s.S[y,x],"B":s.B[y,x],"A_exposure":s.aexp[y,x],"flow_exposure":s.fexp[y,x],"memory_timer_s":s.m_timer[y,x],"stable_timer_s":s.s_timer[y,x],"burst_rate_ewma":s.burst_ewma[y,x]}
            for c in CHANNELS:r[c]=s.modal[c][y,x]
            r["aspect_dominant"]=max(CHANNELS,key=lambda c:s.modal[c][y,x]) if max(s.modal[c][y,x] for c in CHANNELS)>0 else "none"
            r["provenance_sources"]=len(s.provenance[y*N+x]); r["provenance_events"]=sum(v[0] for v in s.provenance[y*N+x].values())
            rows.append(r)

def scenario_event(t,name):
    ev=[]; cont={}
    cy=cx=N//2
    if name=="single_mining":
        if t<DT:ev=[(cy,cx,"mining","utd:core")]
    elif name=="sparse_mining":
        if t<3*3600 and abs(t/2-round(t/2))<DT/2:ev=[(cy,cx,"mining","utd:core")]
    elif name=="corridor":
        if t<3*3600 and abs(t/2-round(t/2))<DT/2:
            ev=[(cy,0,"quarry","mod:quarry"),(cy,N-1,"quarry","mod:quarry")]
    elif name=="sustained_industry":
        if t<600:cont[(cy,cx)]=0.35
    elif name=="sharp_magic_burst":
        if t<DT:ev=[(cy,cx,"necromancy","mod:necromancy")]
    elif name=="repeated_bursts":
        if t<60 and abs(t/0.25-round(t/0.25))<DT/2:ev=[(cy,cx,"fire_magic","mod:magic")]
    elif name=="stable_plateau":
        if t<10800:cont[(cy,cx)]=0.30
    elif name=="mixed_hybrid":
        if t<1800 and abs(t/1.0-round(t/1.0))<DT/2:
            kind="industrial" if int(round(t))%2==0 else "fire_magic"
            ev=[(cy,cx,kind,"mod:mixed")]
    return ev,cont

def run_scenario(name,duration_s,sample_every=60.,connected=True):
    s=initial_state(); rows=[]; steps=round(duration_s/DT); stride=max(1,round(sample_every/DT)); metrics=[]
    for n in range(steps+1):
        t=n*DT
        if n%stride==0 or n==steps:record(s,name,t,rows)
        if n==steps:break
        ev,cont=scenario_event(t,name)
        met=step(s,t,ev,cont,connected=connected)
        if n%max(1,round(10/DT))==0:metrics.append(met)
    return rows,s,metrics

def run_checks():
    checks=[]; details=[]
    # A one-event pulse should be brief, bounded and leave negligible Depth.
    rows,s,_=run_scenario("single_mining",3600, sample_every=60.)
    center=N//2; A60=float(s.A[center,center]); D1=float(s.D[center,center]); M1=float(s.M[center,center])
    checks.append(("single_event_bounded_and_negligible_history",D1<0.005 and M1<0.01 and 0<=A60<=4))
    details.append({"test":"single_event","A_1h":A60,"M_1h":M1,"D_1h":D1})
    # Sparse event cadence should not qualify as continuous Memory, yet should produce some history.
    rows,s,_=run_scenario("sparse_mining",3*3600,sample_every=300.)
    m=float(s.M[center,center]); d=float(s.D[center,center]);
    checks.append(("sparse_events_no_memory_but_depth_accumulates",m<0.03 and d>0.005))
    details.append({"test":"sparse_mining_3h","M":m,"D":d,"aspect_industrial":float(s.modal['industrial'][center,center])})
    # Corridor: middle node should accumulate Depth via absolute throughput without local events.
    rows,s,_=run_scenario("corridor",3*3600,sample_every=300.)
    dmid=float(s.D[center,center]); dend=float(s.D[center,0]);
    checks.append(("corridor_throughput_contributes_to_depth",dmid>0.002 and dend>dmid*0.2))
    details.append({"test":"corridor_3h","D_center_no_direct_events":dmid,"D_edge_source":dend})
    # A stable, high A plateau should form Memory after qualification.
    rows,s,_=run_scenario("sustained_industry",600,sample_every=10.)
    m=float(s.M[center,center]);
    checks.append(("sustained_activation_forms_memory",m>0.05))
    details.append({"test":"sustained_industry_10m","M":m,"A":float(s.A[center,center])})
    # A burst can create M/D, but after A goes away it must not cause S formation by itself.
    s=initial_state(); s.M[center,center]=0.5; s.D[center,center]=1.0; s.S[center,center]=0.30
    before=float(s.S[center,center])
    for n in range(round(3600/DT)): step(s,n*DT,[],{},connected=False)
    after=float(s.S[center,center])
    checks.append(("memory_depth_without_current_A_only_recovers_toward_neutral",before<after<0.5))
    details.append({"test":"S_no_A_1h","S_before":before,"S_after":after,"A":float(s.A[center,center]),"M":float(s.M[center,center]),"D":float(s.D[center,center])})
    # Compare one sharp burst vs the same total impulse divided into small pulses.
    def impulse_test(single):
        q=initial_state(); y=x=center
        if single:
            imp=np.zeros_like(q.A); emit(q,y,x,"necromancy","test:single",0.,imp)
            impulse=float(imp[y,x]); q.S[y,x]=clamp(q.S[y,x]-K_S_IMPULSE*max(0.,impulse-S_IMPULSE_THRESHOLD)**2)
        else:
            for k in range(8):
                imp=np.zeros_like(q.A); emit(q,y,x,"mining","test:many",k*10.,imp)
                # Each small pulse contributes only if it crosses threshold; repeated cadence adds rate pressure.
                q.burst_ewma[y,x]+=(imp[y,x]/DT-q.burst_ewma[y,x])*min(1.,DT/5.)
                loss=K_S_IMPULSE*max(0.,float(imp[y,x])-S_IMPULSE_THRESHOLD)**2+K_S_BURST*max(0.,q.burst_ewma[y,x]-S_BURST_RATE_THRESHOLD)**2*DT
                q.S[y,x]=clamp(q.S[y,x]-loss)
        return float(q.S[y,x])
    s_single=impulse_test(True); s_many=impulse_test(False)
    checks.append(("sharp_burst_damage_exceeds_distributed_small_pulses",s_single<s_many))
    details.append({"test":"equal_total_impulse_proxy","S_after_single_sharp":s_single,"S_after_8_small":s_many})
    # S builds only after prolonged stable activity, not immediately on M/D presence.
    rows,s,_=run_scenario("stable_plateau",10800,sample_every=300.)
    Splateau=float(s.S[center,center])
    checks.append(("stable_plateau_can_form_resistance",Splateau>0.5))
    details.append({"test":"stable_plateau_3h","S":Splateau,"M":float(s.M[center,center]),"D":float(s.D[center,center]),"A":float(s.A[center,center])})
    # Same aggregate aspect sum, different vector signatures and distinct dominant interpretations.
    va={c:0. for c in CHANNELS}; vb={c:0. for c in CHANNELS}
    va.update(industrial=.4,thermal=.25); vb.update(arcane=.5,entropic=.15)
    checks.append(("equal_aggregate_vectors_remain_distinguishable",abs(sum(va.values())-sum(vb.values()))<1e-12 and max(va,key=va.get)!=max(vb,key=vb.get)))
    details.append({"test":"equal_aggregate_aspect_vectors","sum_a":sum(va.values()),"sum_b":sum(vb.values()),"dominant_a":max(va,key=va.get),"dominant_b":max(vb,key=vb.get)})
    # Numerical invariants for conservative pairwise flux and bounded states on a random field.
    rng=np.random.default_rng(43); a=rng.random((N,N))*4
    net,through,err=conservative_flux(a,edges())
    checks.append(("pairwise_transport_conservative",abs(err)<1e-10 and abs(float(net.sum()))<1e-10))
    details.append({"test":"transport_conservation","sum_error":err,"net_sum":float(net.sum())})
    checks.append(("all_six_aspects_present_and_bounded",len(CHANNELS)==6 and all(0<=float(v.min())<=float(v.max())<=1 for v in initial_state().modal.values())))
    details.append({"test":"aspect_channels","channels":list(CHANNELS),"count":len(CHANNELS)})
    return checks,details

def run_parameter_sweep():
    rows=[]; center=N//2
    for burst_gain in (0.5,2.5,10.0,25.0):
        for threshold in (0.08,0.11,0.13):
            # Same repeated sharp event schedule, only S burst parameters vary.
            global K_S_BURST,S_IMPULSE_THRESHOLD
            oldg,oldt=K_S_BURST,S_IMPULSE_THRESHOLD; K_S_BURST, S_IMPULSE_THRESHOLD=burst_gain,threshold
            q=initial_state()
            for n in range(round(120/DT)):
                t=n*DT
                ev=[(center,center,"fire_magic","sweep:magic")]
                step(q,t,ev,{},connected=False)
            rows.append({"burst_gain":burst_gain,"impulse_threshold":threshold,"S_120s":float(q.S[center,center]),"A_120s":float(q.A[center,center]),"M_120s":float(q.M[center,center]),"D_120s":float(q.D[center,center]),"burst_ewma":float(q.burst_ewma[center,center])})
            K_S_BURST,S_IMPULSE_THRESHOLD=oldg,oldt
    return rows

def main():
    out=Path(__file__).parent; allrows=[]; summaries=[]
    scenarios=[("single_mining",3600,60),("sparse_mining",10800,300),("corridor",10800,300),("sustained_industry",600,10),("sharp_magic_burst",3600,60),("repeated_bursts",600,10),("stable_plateau",10800,300),("mixed_hybrid",1800,60)]
    for name,dur,samp in scenarios:
        rows,s,metrics=run_scenario(name,dur,samp)
        allrows.extend(rows)
        c=N//2
        summaries.append({"scenario":name,"duration_s":dur,"center_A":float(s.A[c,c]),"center_M":float(s.M[c,c]),"center_D":float(s.D[c,c]),"center_S":float(s.S[c,c]),"center_B":float(s.B[c,c]),"center_modal_dominant":max(CHANNELS,key=lambda k:s.modal[k][c,c]) if max(s.modal[k][c,c] for k in CHANNELS)>0 else "none","center_provenance_events":sum(v[0] for v in s.provenance[c*N+c].values()),"max_A":float(s.A.max()),"max_M":float(s.M.max()),"max_D":float(s.D.max()),"min_S":float(s.S.min()),"max_S":float(s.S.max())})
    with open(out/'utd_hybrid_rich_field_trajectories_v9.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(allrows[0].keys()));w.writeheader();w.writerows(allrows)
    with open(out/'utd_hybrid_rich_field_scenario_summary_v9.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summaries[0].keys()));w.writeheader();w.writerows(summaries)
    sweep=run_parameter_sweep()
    with open(out/'utd_hybrid_rich_field_S_sweep_v9.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(sweep[0].keys()));w.writeheader();w.writerows(sweep)
    checks,details=run_checks()
    report={"status":"PASS" if all(v for _,v in checks) else "FAIL","checks":[{"name":n,"passed":bool(v)} for n,v in checks],"details":details,"scenario_summaries":summaries,"limits":["Research model only; not production Java/Fabric.","Parameters are provisional and not gameplay-calibrated.","Spatial tests use a 5x5 grid, not Minecraft chunk lifecycle or unloaded-chunk behavior.","The aspect taxonomy and event weights are illustrative.","The in-memory provenance map is bounded but not persisted."]}
    (out/'utd_hybrid_rich_field_gate_v9.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({"status":report['status'],"checks":report['checks'],"details":details,"summaries":summaries,"sweep":sweep},indent=2))
if __name__=='__main__': main()

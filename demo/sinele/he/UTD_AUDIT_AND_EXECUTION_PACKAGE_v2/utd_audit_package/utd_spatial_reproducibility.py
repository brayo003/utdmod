#!/usr/bin/env python3
"""Reproducible spatial activation stability check for the uploaded UTD Java source.

This is an independent Python transcription of the relevant source equations in:
- ParameterSet.java (constructor defaults)
- SpatialStencil.fromChunkNeighbors
- SubstrateTransport.computeIncoming / computeTransportModifier
- FieldDerivative.computeUnified / computeFieldOrganization / computeFieldErosion
- SubstrateState.applyUnifiedFieldStep

Requires Python 3 and NumPy (only for eigenvalue calculation). It does not execute Java/Fabric.
Run: python3 utd_spatial_reproducibility.py
"""
from __future__ import annotations
import json, math
from pathlib import Path
import numpy as np

N = 3
STEP_COUNT = 1000
SEED_IMPULSE = 0.042
P = {
    "transport_gain": 0.08, "memory_influence": 2.0, "memory_effect_k": 0.1,
    "distance_decay": 1.0, "field_depth_radius": 0.0, "depth_effect_k": 0.1,
    "depth_gradient_gain": 0.12, "depth_transport_gain": 0.20,
    "memory_gain": 0.02, "memory_max": 2.0, "memory_threshold": 0.02,
    "memory_diffusion_gain": 0.002, "memory_depth_retention": 0.8,
    "memory_decay": 0.0002, "clamp": 4.0,
    "depth_max": 2.0, "depth_capacity_from_memory": 1.0,
    "depth_gain": 0.005, "depth_growth_gain": 0.04, "depth_erosion_gain": 0.03,
    "depth_decay": 0.00002, "depth_self_damping": 0.0001,
    "depth_diffusion_gain": 0.0002,
    "baseline_relaxation": 0.0005, "baseline_resting": 0.02,
    "s_rho": 0.60, "s_growth_timescale": 2000.0,
    "s_damage_timescale": 50.0, "s_damage_threshold": 0.05, "s_decay": 0.00005,
}
DIRS = ((0,-1),(0,1),(-1,0),(1,0))
COORDS = [(x,z) for z in range(N) for x in range(N)]
INDEX = {p:i for i,p in enumerate(COORDS)}

def clamp(x, lo, hi): return max(lo, min(hi, x))
def sat(x): return x/(1.0+x)
def sigmoid(x): return 1.0/(1.0+math.exp(-x))
def nbrs(p):
    return [(p[0]+dx,p[1]+dz) for dx,dz in DIRS if (p[0]+dx,p[1]+dz) in INDEX]

def stencil(states, p):
    i=INDEX[p]; A,M,D,B,S=states[i]; ns=nbrs(p)
    if not ns: return {"lapA":0.,"lapM":0.,"lapD":0.,"gradA":0.,"gradM":0.,"gradD":0.,"curvA":0.,"curvM":0.}
    vals=[states[INDEX[q]] for q in ns]
    lapA=sum(v[0] for v in vals)/len(vals)-A
    lapM=sum(v[1] for v in vals)/len(vals)-M
    lapD=sum(v[2] for v in vals)/len(vals)-D
    return {"lapA":lapA,"lapM":lapM,"lapD":lapD,
            "gradA":max(abs(v[0]-A) for v in vals),"gradM":max(abs(v[1]-M) for v in vals),
            "gradD":max(abs(v[2]-D) for v in vals),"curvA":-lapA,"curvM":-lapM}

def transport(states,p):
    A,M,D,B,S=states[INDEX[p]]; total=0.0
    max_radius=1+math.floor(P["field_depth_radius"])
    for q in COORDS:
        dx=q[0]-p[0]; dz=q[1]-p[1]
        if dx==0 and dz==0: continue
        dist=math.hypot(dx,dz)
        if dist>max_radius: continue
        nA,nM,nD,nB,nS=states[INDEX[q]]
        source_radius=1+math.floor(P["field_depth_radius"]*nD/(nD+P["depth_effect_k"]))
        if dist>source_radius: continue
        neighbor_stim=sat(nA)*(1+P["memory_influence"]*(nM/(nM+P["memory_effect_k"])))
        weight=math.exp(-dist/P["distance_decay"]) if P["distance_decay"]>0 else 1/(1+dist)
        grad_boost=1+P["depth_gradient_gain"]*max(0.,nD-D)
        local_state=A+0.35*M+0.20*D+0.15*B
        neighbor_state=nA+0.35*nM+0.20*nD+0.15*nB
        compat=1+0.20*math.tanh(neighbor_state-local_state)
        local_energy=sigmoid(local_state); neighbor_energy=sigmoid(neighbor_state)
        depth_feedback=min(1.,D/(D+max(1e-6,P["depth_effect_k"])))
        modifier=clamp(0.20+0.20*local_energy+0.20*neighbor_energy+0.10*compat-0.08*depth_feedback,0.10,1.20)
        total += neighbor_stim*weight*grad_boost*modifier
    total *= P["transport_gain"]
    total *= (1-A/(1+A))
    depth_mod=min(1.,max(0.,D)/(max(0.,D)+max(1e-6,P["depth_effect_k"])))
    total *= (1+P["depth_transport_gain"]*depth_mod)
    return total

def organization(s, st, ext, trans):
    spatial_coherence=1/(1+abs(st["lapA"]))
    transport_eff=trans/(1+trans)
    flow_alignment=1/(1+abs(st["gradA"]-max(0.,trans)))
    neighborhood=1/(1+abs(st["gradA"]))
    structural=1/(1+abs(st["gradD"]))
    return clamp(.30*spatial_coherence+.25*transport_eff+.20*flow_alignment+.15*neighborhood+.10*structural,0,1)

def erosion(st):
    disorder=min(1.,abs(st["lapA"])+abs(st["lapM"]))
    fragmentation=min(1.,abs(st["gradA"])+abs(st["gradM"]))
    rapid=min(1.,abs(st["curvA"])+abs(st["curvM"]))
    return clamp(.45*disorder+.35*fragmentation+.20*rapid,0,1)

def derivative(s, st, ext, trans):
    A,M,D,B,S=s
    eff=ext*(1-P["s_rho"]*S)
    ms,ds,bs=sat(M),sat(D),sat(B)
    susc=.15+.35*ms+.20*ds+.20*bs
    response=.70+.20*ms+.15*ds
    diffusionA=P["depth_transport_gain"]*st["lapA"]
    diss=(.015+.025*ms+.020*ds)*A+.04*A*A
    dA=response*eff*susc+.75*(trans+.35*diffusionA)-diss
    peak=max(0.,-st["lapA"])/(.1+abs(st["lapA"]))
    drive=max(0.,A-P["memory_threshold"])
    formation=P["memory_gain"]*(drive/(1+drive))*(1+P["memory_depth_retention"]*min(1.,D/(1+D)))
    formation *= .30+.70*peak
    saturation=(1-M/max(1e-6,P["memory_max"]))*formation
    activity_forget=2+3*(1-min(1.,max(0.,A)))
    decay_shape=.3+.7*(1-(M/max(1e-6,P["memory_max"]))**2)
    decay_rate=P["memory_decay"]/(1+P["memory_depth_retention"]*max(0.,D))
    forgetting=-.4*decay_rate*M*activity_forget*decay_shape
    gate=A/(1+A)
    anti=-.15*P["memory_gain"]*gate*st["lapM"]
    diffM=.25*P["memory_diffusion_gain"]*st["lapM"]
    dM=saturation+forgetting+anti+diffM
    ag=sat(A); mg=sat(M)
    dmax=P["depth_max"]+P["depth_capacity_from_memory"]*mg
    cap=max(0.,1-D/max(1e-6,dmax))
    org=organization(s,st,ext,trans); er=erosion(st)
    growth=org*ag*(P["depth_gain"]+P["depth_growth_gain"])*cap
    persistence=.2*ag+.8*mg
    coupling=.04*ag*cap+.02*mg*ag*cap-P["depth_self_damping"]*D+.01*bs*persistence*cap
    dD=coupling+growth-(P["depth_decay"]*D+P["depth_erosion_gain"]*er)+P["depth_diffusion_gain"]*st["lapD"]
    bin_= .05*ag+.02*mg+.01*ds
    rest=min(1.,(mg+ds)*.5)
    dB=bin_-.03*B-P["baseline_relaxation"]*B+P["baseline_resting"]*(1-B)*rest
    orgS=min(ms,ds)
    dS=orgS*(1-S)/P["s_growth_timescale"]-max(0.,ext-P["s_damage_threshold"])*S/P["s_damage_timescale"]-P["s_decay"]*S
    return [dA,dM,dD,dB,dS]

def step(states, external_by_coord):
    # Match synchronous gather/apply: all stencils/transport/derivatives read same snapshot.
    snap=[list(s) for s in states]
    sts={p:stencil(snap,p) for p in COORDS}
    trs={p:transport(snap,p) for p in COORDS}
    nxt=[]
    for p in COORDS:
        s=snap[INDEX[p]]; d=derivative(s,sts[p],external_by_coord.get(p,0.),trs[p])
        nxt.append([clamp(s[0]+d[0],0,P["clamp"]),clamp(s[1]+d[1],0,P["clamp"]),
                    clamp(s[2]+d[2],0,P["clamp"]),clamp(s[3]+d[3],0,P["clamp"]),
                    clamp(s[4]+d[4],0,1)])
    return nxt

def linearized_jacobian():
    # Exact first-order activation subsystem at zero: memory/depth/baseline/S are zero.
    # transport derivative per neighbor = 0.75 * gain * exp(-1) * stateModifier(0)=0.5
    c=.75*P["transport_gain"]*math.exp(-1)*.5
    # activation diffusion coefficient in dA = .75*.35*depthTransportGain * (neighbor mean - A)
    diff=.75*.35*P["depth_transport_gain"]
    J=np.zeros((len(COORDS),len(COORDS)))
    for p,i in INDEX.items():
        ns=nbrs(p)
        J[i,i]=-.015
        for q in ns: J[i,INDEX[q]]+=c
        if ns:
            J[i,i]-=diff
            for q in ns: J[i,INDEX[q]]+=diff/len(ns)
    vals=np.linalg.eigvals(J)
    return {"per_neighbor_transport_coefficient":c,"activation_diffusion_coefficient":diff,
            "largest_real_eigenvalue_per_integration_step":float(max(vals.real)),
            "eigenvalues_real_sorted_desc":[float(v) for v in sorted(vals.real,reverse=True)],
            "zero_state_linearly_unstable":bool(max(vals.real)>0)}

def run_seeded():
    states=[[0.0]*5 for _ in COORDS]
    # One stone event queued into the center, consumed on first integration.
    center=(1,1)
    states=step(states,{center:SEED_IMPULSE})
    # The report defines STEP_COUNT as no-input steps after the seed step.
    for _ in range(STEP_COUNT): states=step(states,{})
    return {"grid":"3x3 initialized chunks, cardinal adjacency", "seed_impulse":SEED_IMPULSE,
            "no_input_steps_after_seed":STEP_COUNT,"total_integration_steps_including_seed":STEP_COUNT+1,"center_final":dict(zip("AMDBS",states[INDEX[center]])),
            "grid_mean_final":dict(zip("AMDBS",[float(np.mean([s[i] for s in states])) for i in range(5)])),
            "grid_max_final":dict(zip("AMDBS",[float(max(s[i] for s in states)) for i in range(5)])),
            "external_events_after_seed":0}

def main():
    result={"source":"uploaded utd_java_src.zip; constructor defaults; no runtime config overrides",
            "method":"independent Python transcription of current local source; NumPy used for 9x9 eigenvalues",
            "linearization":linearized_jacobian(),"seeded_nonlinear_run":run_seeded(),
            "limitations":["not Java/Fabric execution","no Minecraft chunk-load/prune/persistence simulation",
                           "no tuning-mode local-tension bias","grid boundary is finite 3x3 and only initialized cells interact"]}
    out=Path(__file__).with_name("results")/"utd_spatial_reproducibility_results.json"
    out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2)); print(f"\nWrote {out}")
if __name__=="__main__": main()

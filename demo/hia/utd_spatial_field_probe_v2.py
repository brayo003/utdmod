#!/usr/bin/env python3
"""UTD spatial candidate probe v2: multi-source depth ledger + conservative transport.

This is a transparent hypothesis simulator, NOT production Java or Fabric validation.
Time unit: seconds. A is normalized activation in [0,1].
The graph is a 3-node chain W--C--E. C is connected to two high-conductance corridor edges.
Pairwise transport flux is equal-and-opposite; corridor exposure records absolute throughput,
not net flow, so two opposing corridor streams do not cancel as an exposure measure.
"""
from dataclasses import dataclass
from pathlib import Path
import csv, math

DT = 0.1
TAU_A = 1.5                 # seconds
A_THRESHOLD_M = 0.08
M_SUSTAIN_S = 10.0           # continuous seconds above threshold
M_GATE_RAMP_S = 5.0
TAU_M = 1200.0               # 20-min e-folding decay
K_M = 0.010                  # /s while activated
TAU_A_EXPOSURE = 30.0        # low-pass activation history feeding D
TAU_FLOW_EXPOSURE = 20.0     # low-pass absolute corridor throughput feeding D
TAU_D = 7 * 24 * 3600.0      # one-week e-folding decay
K_DA = 1.0e-4                # depth from low-pass activation exposure /s
K_DM = 2.5e-6                # depth from memory /s
K_DFLOW = 1.0e-5             # depth from normalized corridor throughput /s
FLOW_HALF = 0.002            # throughput normalization scale (A-units/s)
TAU_S = 6 * 3600.0
K_S_BUILD = 1.5e-4
K_S_BURST = 0.025
A_BURST = 0.20
TAU_B = 24 * 3600.0
CORRIDOR_G = 0.08            # /s; same conductance for W-C and C-E
PULSE = 0.025                # ΔA per ordinary small activity event

@dataclass
class Chunk:
    A: float = 0.0
    M: float = 0.0
    D: float = 0.0
    S: float = 0.5
    a_exposure: float = 0.0
    flow_exposure: float = 0.0
    above_timer: float = 0.0
    B: float = 0.0
    previous_A: float = 0.0


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def event_schedule(name, t):
    """Return per-node event pulse increments for W,C,E at time t."""
    pulses = [0.0, 0.0, 0.0]
    if name == 'single_event':
        if t < DT: pulses[1] = PULSE
    elif name in ('many_small_local', 'many_small_isolated'):
        # 0.5 events/s for 3 h at C; expected A remains below memory threshold.
        if t < 3*3600 and abs(t - round(t / 2.0) * 2.0) < DT/2: pulses[1] = PULSE
    elif name == 'two_corridors':
        # Small events at both ends; C has two corridor links but no local event.
        if t < 3*3600 and abs(t - round(t / 2.0) * 2.0) < DT/2:
            pulses[0] = PULSE
            pulses[2] = PULSE
    elif name == 'busy_site':
        # 5 small events/s at center for 20 min, then 40 min quiet.
        if t < 1200 and abs(t - round(t / 0.2) * 0.2) < DT/2: pulses[1] = PULSE
    elif name == 'local_plus_two_corridors':
        # Same local small activity as many_small_local, plus activity feeding both corridor edges.
        if t < 3*3600:
            if abs(t - (round((t-0.5)/2.0)*2.0+0.5)) < DT/2: pulses[0] = PULSE
            if abs(t - round(t / 2.0) * 2.0) < DT/2: pulses[1] = PULSE
            if abs(t - (round((t-1.0)/2.0)*2.0+1.0)) < DT/2: pulses[2] = PULSE
    return pulses


def run(name, duration, sample_every=10.0):
    nodes = [Chunk(), Chunk(), Chunk()]
    rows=[]
    sample_stride=max(1, round(sample_every/DT))
    steps=round(duration/DT)
    for n in range(steps+1):
        t=n*DT
        if n % sample_stride == 0 or n == steps:
            for idx,node in enumerate(nodes):
                rows.append(dict(scenario=name,time_s=round(t,3),node=['W','C','E'][idx],
                    A=node.A,M=node.M,D=node.D,S=node.S,A_exposure=node.a_exposure,
                    flow_exposure=node.flow_exposure,B=node.B))
        if n == steps: break
        pulses=event_schedule(name,t)
        A=[x.A for x in nodes]
        # Symmetric pairwise fluxes. For edge i-j, flux = g*(A_j-A_i), added + to i, - to j.
        g = 0.0 if name == 'many_small_isolated' else CORRIDOR_G
        flux01=g*(A[1]-A[0])
        flux12=g*(A[2]-A[1])
        transport=[flux01, -flux01+flux12, -flux12]
        # Exact conservative transport invariant for this graph snapshot.
        assert abs(sum(transport)) < 1e-12, 'transport flux failed graph-sum conservation'
        abs_flow=[abs(flux01), abs(flux01)+abs(flux12), abs(flux12)]
        # Snapshot-based simultaneous update.
        next_states=[]
        for i,x in enumerate(nodes):
            prevA=x.A
            effective_pulse=pulses[i]*(1.0-0.70*x.S)
            dA=(-x.A/TAU_A + transport[i])
            a_new=clamp(x.A + effective_pulse + dA*DT)
            # Memory requires continuous A above threshold; pulses that decay between events reset timer.
            timer=(x.above_timer+DT) if a_new >= A_THRESHOLD_M else 0.0
            gate=clamp((timer-M_SUSTAIN_S)/M_GATE_RAMP_S)
            dM=K_M*a_new*(1.0-x.M)*gate - x.M/TAU_M
            m_new=clamp(x.M+dM*DT)
            aexp_new=x.a_exposure+(a_new-x.a_exposure)*min(1.0,DT/TAU_A_EXPOSURE)
            fexp_new=x.flow_exposure+(abs_flow[i]-x.flow_exposure)*min(1.0,DT/TAU_FLOW_EXPOSURE)
            flow_norm=fexp_new/(fexp_new+FLOW_HALF) if fexp_new>0 else 0.0
            # Depth is a slow ledger with three explicit source channels:
            # (1) persistent filtered activation, (2) established memory, (3) corridor throughput.
            # A single pulse contributes only through its tiny time-integrated filtered exposure.
            depth_drive=(K_DA*aexp_new + K_DM*m_new + K_DFLOW*flow_norm) * (1.0-0.35*x.S)
            dD=depth_drive*(1.0-x.D)-x.D/TAU_D
            d_new=clamp(x.D+dD*DT)
            rise=max(0.0,(a_new-prevA)/DT)
            burst_loss=K_S_BURST*max(0.0,(a_new-prevA)-0.04)**2/DT
            steady_build=K_S_BUILD*m_new*(1.0-a_new)*(0.5+0.5*d_new)
            ds=steady_build-burst_loss-(x.S-0.5)/TAU_S
            s_new=clamp(x.S+ds*DT)
            # Regional baseline is updated after all chunks from the spatial mean persistent signal.
            next_states.append((a_new,m_new,d_new,s_new,aexp_new,fexp_new,timer))
        for x,vals in zip(nodes,next_states):
            x.previous_A=x.A
            x.A,x.M,x.D,x.S,x.a_exposure,x.flow_exposure,x.above_timer=vals
        region_signal=sum(0.45*x.M+0.45*x.D+0.10*max(0.0, 0.5-x.S)*2.0 for x in nodes)/len(nodes)
        for x in nodes:
            x.B=clamp(x.B+(region_signal-x.B)*min(1.0,DT/TAU_B))
    return rows


def main():
    scenarios=[('single_event',3600),('many_small_isolated',3*3600),('many_small_local',3*3600),('two_corridors',3*3600),('local_plus_two_corridors',3*3600),('busy_site',3600)]
    allrows=[]
    for name,duration in scenarios:
        allrows.extend(run(name,duration,sample_every=(DT if name == 'single_event' else 10.0)))
    out=Path(__file__).with_name('utd_spatial_field_probe_v2.csv')
    fields=list(allrows[0].keys())
    with out.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for r in allrows: w.writerow({k:(round(v,7) if isinstance(v,float) else v) for k,v in r.items()})
    print('scenario,node,A,M,D,S,A_exposure,flow_exposure,B')
    for name,duration in scenarios:
        final=[r for r in allrows if r['scenario']==name and abs(r['time_s']-duration)<DT/2]
        for r in final:
            print(f"{name},{r['node']},{r['A']:.6f},{r['M']:.6f},{r['D']:.6f},{r['S']:.6f},{r['A_exposure']:.6f},{r['flow_exposure']:.6f},{r['B']:.6f}")
    # Acceptance checks use sampled trajectories; single_event is sampled at DT to capture its pulse.
    def series(scenario, node, key):
        return [float(r[key]) for r in allrows if r['scenario']==scenario and r['node']==node]
    single_peak=max(series('single_event','C','A'))
    single_depth=max(series('single_event','C','D'))
    isolated_d=series('many_small_isolated','C','D')[-1]
    corridor_d=series('many_small_local','C','D')[-1]
    low_activity_memory=max(series('many_small_isolated','C','M'))
    busy_memory=max(series('busy_site','C','M'))
    assert single_peak > 0.01, f'single pulse was not observable: {single_peak}'
    assert single_depth < 1e-4, f'single pulse made too much depth: {single_depth}'
    assert low_activity_memory == 0.0, f'below-threshold repeated activity unexpectedly formed memory: {low_activity_memory}'
    assert corridor_d > isolated_d * 2, f'corridor throughput did not materially affect depth: {corridor_d} vs {isolated_d}'
    assert busy_memory > 0.3, f'sustained activation failed to form memory: {busy_memory}'
    print('acceptance checks: PASS')
    print(f'  single event peak A={single_peak:.6f}; peak D={single_depth:.8f}')
    print(f'  low-activity isolated D={isolated_d:.6f}, connected-corridor D={corridor_d:.6f}, ratio={corridor_d/isolated_d:.2f}x')
    print(f'  below-threshold low-activity peak M={low_activity_memory:.6f}; sustained-site peak M={busy_memory:.6f}')
    print(f'CSV written: {out}')

if __name__=='__main__': main()

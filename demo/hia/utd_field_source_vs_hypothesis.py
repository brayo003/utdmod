#!/usr/bin/env python3
"""UTD source-vs-hypothesis field probe.

This is a transparent, deterministic single-chunk/representative-chunk model.
It is NOT a Fabric integration test. The "current" branch transcribes the
local terms of FieldDerivative.computeUnified using runtime defaults, but
omits spatial stencil/transport and therefore cannot validate grid stability.
The candidate branch tests explicit design contracts, not final balance.
All time values are seconds; dt=0.1s.
"""
from dataclasses import dataclass
import csv, math
from pathlib import Path

DT = 0.1
SIM_SECONDS = 3600.0

def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))

@dataclass
class State:
    A: float = 0.0
    M: float = 0.0
    D: float = 0.0
    B: float = 0.0
    S: float = 0.0
    # Input-history variables, not additional persistent substrate field channels.
    rate_extract: float = 0.0
    rate_combat: float = 0.0
    memory_qualifying_s: float = 0.0

def current_local_step(s, external, dt=DT):
    # Transcribed from FieldDerivative.java / ParameterSet.java runtime defaults.
    # One Java integration step occurs every 5 game ticks = 0.25 s.
    # This probe uses smaller dt to approximate continuous-time event timing;
    # source equation coefficients are per integration step, so rescale local
    # derivative coefficients by 0.25 / dt.
    scale = dt / 0.25
    A,M,D,B,S = s.A,s.M,s.D,s.B,s.S
    ms = M/(1+M); ds = D/(1+D); bs = B/(1+B)
    effective = external*(1-0.60*S)
    susceptibility = 0.15 + 0.35*ms + 0.20*ds + 0.20*bs
    response = 0.70 + 0.20*ms + 0.15*ds
    dissipation = (0.015 + 0.025*ms + 0.020*ds)*A + 0.04*A*A
    dA = response*effective*susceptibility - dissipation
    # Isolated-cell stencil means activationPeakStrength=0, hence formation factor 0.30.
    activation_drive = max(0.0, A - 0.02)
    depth_mod = 1.0 + 0.8*min(1.0, D/(1+D))
    norm = activation_drive/(1+activation_drive)
    formation = 0.02*norm*depth_mod
    saturation = (1.0 - M/2.0)*formation*(0.30)
    activity_ff = 2.0 + 3.0*(1.0-min(1.0,max(0.0,A)))
    decay_shape = 0.3 + 0.7*(1.0-(M/2.0)**2)
    mem_decay = 0.0002/(1+0.8*max(0.0,D))
    forgetting = -0.4*mem_decay*M*activity_ff*decay_shape
    activity_gate = A/(1+A)
    memory_gate = M/(1+M)
    dynamic_dmax = 2.0 + 1.0*memory_gate
    growth_factor = max(0.0,1.0-D/max(1e-6,dynamic_dmax))
    # Simplified isolated-cell organization from simulation_lab reference.
    organization = 0.75
    depth_growth = organization*activity_gate*(0.005+0.04)*growth_factor
    base_persistence = 0.2*activity_gate + 0.8*memory_gate
    coupling_d = (0.04*activity_gate*growth_factor
                  +0.02*memory_gate*activity_gate*growth_factor
                  -0.0001*D
                  +0.01*bs*base_persistence*growth_factor)
    erosion = 0.0 # no spatial stencil gradients in this isolated-cell probe
    depth_decay = 0.00002*D + 0.03*erosion
    dD = coupling_d + depth_growth - depth_decay
    coupling_in = 0.05*activity_gate + 0.02*ms + 0.01*ds
    dB = coupling_in - 0.03*B - 0.0005*B
    organisation = min(ms,ds)
    growth_s = organisation*(1-S)/2000.0
    damage_s = max(0.0,external-0.05)*S/50.0
    dS = growth_s-damage_s-0.00005*S
    # Per-step source equations are scaled to dt.
    s.A = clamp(A + scale*dA, 0, 4)
    s.M = clamp(M + scale*(saturation+forgetting), 0, 4)
    s.D = clamp(D + scale*dD, 0, 4)
    s.B = clamp(B + scale*dB, 0, 4)
    s.S = clamp(S + scale*dS, 0, 1)

# Candidate hypothesis:
# - A small direct pulse per event, plus an activity-rate drive that lets
#   sustained high-frequency events elevate A without making one event huge.
# - memory only forms after >=10 continuous seconds above A threshold.
# - D is a slow ledger with independent slow decay; M cannot reduce D capacity.
# - S is independently evolved by burst damage and slow consolidation.
# - B is only a region statistic, so per-chunk simulation records no B state.
A_TAU = 1.5
RATE_TAU = 3.0
RATE_SCALE = 1.0      # events/s that yields half of the maximum sustained A drive
A_RATE_DRIVE = 1.0
EVENT_PULSE = {"movement":0.0005, "stone":0.025, "common_ore":0.035,
               "diamond":0.050, "ancient_debris":0.060,
               "combat":0.030, "portal":0.040}
M_THRESHOLD = 0.20    # activation envelope needed for memory eligibility
M_SUSTAIN_S = 10.0
M_TAU = 1200.0        # 20-minute e-folding decay
M_GAIN = 0.009        # gives ~0.4 memory after 60 s near A=1, before resistance
D_TAU = 7*24*3600.0   # one-week e-folding decay
D_GAIN = 5.0e-6       # depth formation per second from memory, normalized
S_TAU_RECOVERY = 6*3600.0
S_GAIN = 1.0e-4
S_BURST_LOSS = 0.020
S_BURST_THRESHOLD = 0.35
S0 = 0.0

def candidate_step(s, event_rates, dt=DT):
    # Event rates are aspect-specific rates (events/s), supplied by scenario.
    rex, rco = event_rates
    # Rate estimator is input metadata, not a new persistent substrate variable.
    s.rate_extract += (rex - s.rate_extract) * dt / RATE_TAU
    s.rate_combat += (rco - s.rate_combat) * dt / RATE_TAU
    # Effective activity drives each aspect separately. Main scalar A here is
    # extractive for comparison; multi-aspect extension is described in report.
    r = max(0.0, s.rate_extract)
    target_A = A_RATE_DRIVE * (r/(RATE_SCALE+r))
    pulse = EVENT_PULSE["stone"] * rex * dt
    dA = (target_A - s.A)/A_TAU
    s.A = clamp(s.A + dA*dt + pulse, 0, 1)
    if s.A >= M_THRESHOLD:
        s.memory_qualifying_s += dt
    else:
        s.memory_qualifying_s = 0.0
    formation = 0.0
    if s.memory_qualifying_s >= M_SUSTAIN_S:
        formation = M_GAIN*s.A*(1.0-s.M/1.0)
    dM = formation - s.M/M_TAU
    s.M = clamp(s.M + dM*dt, 0, 1)
    # D is a monotone ledger during positive input, with explicit week-scale decay.
    dD = D_GAIN*s.M*(1.0-s.D) - s.D/D_TAU
    s.D = clamp(s.D + dD*dt, 0, 1)
    # Resistance: strong activation damages it; persistent memory/depth build it.
    burst = max(0.0,s.A-S_BURST_THRESHOLD)**2
    build = S_GAIN*s.M*(1.0-s.A)*(0.25+0.75*s.D)
    dS = build - S_BURST_LOSS*burst - max(0.0,s.S-S0)/S_TAU_RECOVERY
    s.S = clamp(s.S+dS*dt,0,1)

def run_scenario(name, model, seconds, events_per_second, sample_every=60):
    # Current model uses the production integration cadence (0.25s).
    # Candidate model uses 0.1s for the short activation timescale.
    dt = 0.25 if model == "current_local" else DT
    s = State()
    rows=[]
    steps=int(seconds/dt)
    interval = (1.0/events_per_second) if events_per_second > 0 else None
    next_event = 0.0 if interval else float("inf")
    recent_mining_rate = 0.0
    last_A = 0.0
    for j in range(steps+1):
        t=j*dt
        if j % max(1,int(sample_every/dt)) == 0 or j==steps:
            rows.append([name,model,round(t,3),s.A,s.M,s.D,s.B,s.S,s.rate_extract])
        if j==steps: break
        event = 1.0 if interval is not None and t + 1e-9 >= next_event else 0.0
        if event:
            next_event += interval
        if model=="current_local":
            # Match ChunkTensionData cadence and recentMiningRate behavior.
            recent_mining_rate *= 0.980
            external = 0.0
            if event:
                external = 0.042 * (1.0 + 0.12 * recent_mining_rate)
                recent_mining_rate += 1.0
            current_local_step(s, external, dt)
            s.rate_extract = recent_mining_rate
        else:
            # A direct event pulse is small; sustained event rate produces a
            # separate smooth drive to A, so a single event cannot mimic a site.
            s.rate_extract *= math.exp(-dt/RATE_TAU)
            if event:
                s.rate_extract += 1.0/RATE_TAU
            r=max(0.0,s.rate_extract)
            target_A = A_RATE_DRIVE*(r/(RATE_SCALE+r))
            previous_A=s.A
            s.A=clamp(s.A+(target_A-s.A)*(dt/A_TAU) + EVENT_PULSE["stone"]*event,0,1)
            if s.A >= M_THRESHOLD:
                s.memory_qualifying_s += dt
            else:
                s.memory_qualifying_s=0.0
            formation=0.0
            if s.memory_qualifying_s >= M_SUSTAIN_S:
                formation=M_GAIN*s.A*(1.0-s.M)
            s.M=clamp(s.M+(formation-s.M/M_TAU)*dt,0,1)
            s.D=clamp(s.D+(D_GAIN*s.M*(1-s.D)-s.D/D_TAU)*dt,0,1)
            # Resistance is damaged by rapid rises, not merely by sustained A.
            rise_rate=max(0.0,(s.A-previous_A)/dt)
            burst=max(0.0,rise_rate-0.08)**2
            build=S_GAIN*s.M*s.D*(1-s.S)
            s.S=clamp(s.S+(build-S_BURST_LOSS*burst-s.S/S_TAU_RECOVERY)*dt,0,1)
    return rows

def main():
    scenarios=[
      ("one_stone",60,0.0,True),
      ("one_player_mining_0.5_per_s_3h",10800,0.5,False),
      ("10_players_one_chunk_5_per_s_3h",10800,5.0,False),
      ("10000_players_10000_chunks_0.5_per_s_each_3h",10800,0.5,False),
      ("10000_players_1000_chunks_5_per_s_each_3h",10800,5.0,False),
    ]
    rows=[]
    for name,seconds,rate,single in scenarios:
        for model in ("current_local","candidate"):
            if single:
                dt=0.25 if model=="current_local" else DT
                s=State(); local=[]
                steps=int(seconds/dt)
                for j in range(steps+1):
                    t=j*dt
                    if j%max(1,int(1/dt))==0 or j==steps:
                        local.append([name,model,round(t,3),s.A,s.M,s.D,s.B,s.S,s.rate_extract])
                    if j==steps: break
                    if model=="current_local":
                        current_local_step(s,0.042 if j==0 else 0.0,dt)
                    else:
                        if j==0: s.A=clamp(s.A+EVENT_PULSE["stone"])
                        candidate_step(s,(0.0,0.0),dt)
                rows.extend(local)
            else:
                rows.extend(run_scenario(name,model,seconds,rate,60))
    out=Path(__file__).with_name("utd_field_source_vs_hypothesis.csv")
    with out.open("w",newline="") as f:
        w=csv.writer(f); w.writerow(["scenario","model","time_s","A","M","D","B","S","extractive_rate_proxy"])
        for row in rows:
            w.writerow([*row[:3],*[f"{x:.8f}" for x in row[3:]]])
    print("scenario,model,time_s,A,M,D,S")
    for name,seconds,rate,single in scenarios:
        for model in ("current_local","candidate"):
            match=[r for r in rows if r[0]==name and r[1]==model]
            if match:
                r=match[-1]
                print(f"{name},{model},{r[2]},{r[3]:.6f},{r[4]:.6f},{r[5]:.6f},{r[7]:.6f}")
    print(f"CSV written: {out}")

if __name__=="__main__":
    main()

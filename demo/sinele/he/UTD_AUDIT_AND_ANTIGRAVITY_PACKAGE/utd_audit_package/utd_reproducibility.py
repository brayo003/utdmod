#!/usr/bin/env python3
"""Independent, standard-library-only checks against the supplied UTD Java source.

Scope:
- Re-express the zero-neighbour/single-chunk FieldDerivative equations from
  FieldDerivative.java and ParameterSet.java.
- Reproduce a clean single-stone impulse and test the proposed calibration
  threshold 0.003 against the source's pre-update memory gate.
- Simulate 10 days of 6h/day gameplay at the production integration cadence
  (one state update per 5 Minecraft server ticks), with discrete event impulses
  and the production mining-rate recurrence.

This is a transparent Python reimplementation, not execution of Java or Fabric.
Spatial transport is deliberately excluded from the one-chunk scenarios and
must be tested separately (the audit identifies a transport stability defect).
"""
from __future__ import annotations
import json
import math
from pathlib import Path

# Read from supplied production ParameterSet.java / FieldDerivative.java.
BASE = {
    "memory_gain": 0.02,
    "memory_threshold": 0.02,
    "memory_max": 2.0,
    "memory_decay": 0.0002,
    "memory_depth_retention": 0.8,
    "depth_max": 2.0,
    "depth_capacity_from_memory": 1.0,
    "depth_gain": 0.005,
    "depth_growth_gain": 0.04,
    "depth_decay": 0.00002,
    "depth_self_damping": 0.0001,
    "depth_erosion_gain": 0.03,
    "baseline_relaxation": 0.0005,
    "baseline_resting": 0.02,
    "s_rho": 0.60,
    "s_growth_timescale": 2000.0,
    "s_damage_timescale": 50.0,
    "s_damage_threshold": 0.05,
    "s_decay": 0.00005,
    "clamp": 4.0,
}
STEP_TICKS = 5
TICKS_PER_SECOND = 20
STEPS_PER_SECOND = 4
TICKS_PER_HOUR = 72000


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def step(s, external, p=BASE):
    """Exact local equations for a one-cell/zero-neighbour stencil."""
    A, M, D, B, S = s
    eff = external * (1.0 - p["s_rho"] * S)
    ms, ds, bs = M/(1+M), D/(1+D), B/(1+B)
    susceptibility = 0.15 + 0.35*ms + 0.20*ds + 0.20*bs
    response = 0.70 + 0.20*ms + 0.15*ds
    dissipation = (0.015 + 0.025*ms + 0.020*ds)*A + 0.04*A*A
    dA = response*eff*susceptibility - dissipation

    activation_drive = max(0.0, A-p["memory_threshold"])
    if activation_drive > 0:
        depth_mod = 1.0 + p["memory_depth_retention"]*min(1.0, D/(1.0+D))
        norm_drive = activation_drive/(1.0+activation_drive)
        formation = p["memory_gain"]*norm_drive*depth_mod
    else:
        formation = 0.0
    # For a zero-neighbour stencil, activationPeakStrength=0, so the source
    # multiplies memory formation by (0.30 + 0.70*0) = 0.30.
    formation *= 0.30
    saturation = (1.0 - M/max(1e-6, p["memory_max"])) * formation
    activity_forgetting = 2.0 + 3.0*(1.0-min(1.0, max(0.0, A)))
    decay_shape = 0.3 + 0.7*(1.0-(M/max(1e-6, p["memory_max"]))**2)
    mdr = p["memory_decay"]/(1.0+p["memory_depth_retention"]*max(0.0,D))
    forgetting = -0.4*mdr*M*activity_forgetting*decay_shape
    dM = saturation + forgetting

    activity_gate = A/(1.0+A)
    memory_gate = M/(1.0+M)
    dynamic_dmax = p["depth_max"] + p["depth_capacity_from_memory"]*memory_gate
    growth_factor = max(0.0, 1.0-D/max(1e-6,dynamic_dmax))
    # With no neighbours and no transport, computeFieldOrganization() = 0.75.
    organization = 0.75
    depth_growth = organization*activity_gate*(p["depth_gain"]+p["depth_growth_gain"])*growth_factor
    baseline_persistence = 0.2*activity_gate + 0.8*memory_gate
    coupling_d = (0.04*activity_gate*growth_factor
                  + 0.02*memory_gate*activity_gate*growth_factor
                  - p["depth_self_damping"]*D
                  + 0.01*bs*baseline_persistence*growth_factor)
    # With a zero-neighbour stencil, computeFieldErosion() = 0.
    dD = coupling_d + depth_growth - p["depth_decay"]*D

    baseline_in = 0.05*activity_gate + 0.02*ms + 0.01*ds
    resting_gate = min(1.0, (memory_gate+ds)*0.5)
    dB = baseline_in - 0.03*B - p["baseline_relaxation"]*B + p["baseline_resting"]*(1.0-B)*resting_gate

    organisation_s = min(ms, ds)
    s_growth = organisation_s*(1.0-S)/p["s_growth_timescale"]
    disruption = max(0.0, external-p["s_damage_threshold"])
    s_damage = disruption*S/p["s_damage_timescale"]
    dS = s_growth - s_damage - p["s_decay"]*S
    return [clamp(A+dA,0,p["clamp"]), clamp(M+dM,0,p["clamp"]),
            clamp(D+dD,0,p["clamp"]), clamp(B+dB,0,p["clamp"]), clamp(S+dS,0,1)]


def single_stone(threshold):
    p = dict(BASE, memory_threshold=threshold)
    s0 = [0.0]*5
    s1 = step(s0, 0.042, p)
    s2 = step(s1, 0.0, p)
    return {"threshold": threshold, "after_impulse_step": dict(zip("AMDBS", s1)),
            "after_one_zero_input_step": dict(zip("AMDBS", s2)),
            "memory_positive_after_second_step": s2[1] > 0.0}


def simulate_mining(days=10, chunks=1, loaded_outside_mining=True, threshold=None):
    """One representative chunk receives 20/N stone/ore breaks per minute.

    The player has six gameplay hours/day. Within each simulated game hour, the
    first 20 minutes are mining (the legacy scenario's activity partition).
    Global mining events occur every 60 server ticks; round-robin distribution
    across N chunks means this chunk gets one event every 60*N ticks. Mining
    material mix repeats stone, stone, stone, coal, iron (60/20/20).

    The field state either continues to integrate during the remaining 40 min
    of each hour (chunk remains loaded), or freezes while unloaded. Mining-rate
    decay still runs every server integration step, matching ChunkTensionData's
    global map decay before it processes loaded chunk states.
    """
    p = dict(BASE)
    if threshold is not None: p["memory_threshold"] = threshold
    state = [0.0]*5
    rate = 0.0
    peak = [0.0]*5
    first_memory_step = None
    first_crossing = None
    mining_events = 0
    sum_impulse = 0.0
    materials = [0.042,0.042,0.042,0.056,0.052]
    total_ticks = days*6*TICKS_PER_HOUR
    total_steps = total_ticks//STEP_TICKS
    for k in range(total_steps):
        # The event is scheduled at server tick 5*k+1; it is consumed on the
        # integration call at tick 5*k+4. This avoids ambiguous same-tick order.
        tick = STEP_TICKS*k + 1
        phase = tick % TICKS_PER_HOUR
        external = 0.0
        if phase < 24000 and k % (12*chunks) == 0:
            global_event_index = k//12
            base = materials[global_event_index % len(materials)]
            applied = base*(1.0 + rate*0.12)
            rate += 1.0
            external += applied
            mining_events += 1
            sum_impulse += applied
        # Production decays recentMiningRate once per integration call even if
        # the corresponding chunk is not loaded.
        rate *= 0.980
        if rate < 0.01:
            rate = 0.0
        should_integrate = loaded_outside_mining or phase < 24000
        if should_integrate:
            state = step(state, external, p)
            peak = [max(a,b) for a,b in zip(peak,state)]
            if first_memory_step is None and state[1] > 0:
                first_memory_step = k+1
            if first_crossing is None and state[0] >= p["memory_threshold"]:
                first_crossing = {"server_tick": STEP_TICKS*k+4, "integration_step": k+1, "A": state[0]}
    return {
        "days": days, "gameplay_hours": days*6, "chunks_spread_evenly": chunks,
        "loaded_outside_mining": loaded_outside_mining,
        "integration_steps": total_steps, "mining_events_delivered_to_this_chunk": mining_events,
        "sum_applied_mining_impulse": sum_impulse,
        "final": dict(zip("AMDBS",state)), "peak": dict(zip("AMDBS",peak)),
        "first_memory_positive_step": first_memory_step, "first_A_threshold_crossing": first_crossing,
        "source_constructor_parameters": {k:p[k] for k in ("memory_threshold","memory_decay","depth_self_damping","depth_decay","s_rho")},
        "limitations": ["one representative chunk", "zero-neighbour stencil; spatial transport excluded",
                        "synthetic regular event schedule", "not Java/Fabric runtime"]
    }


def simulate_full_activity_one_chunk(days=10, movement_enabled=True, mining_multiplier=True):
    """Upper-bound concentration scenario: all activity is forced into one chunk."""
    p = dict(BASE)
    state=[0.0]*5; rate=0.0; peak=[0.0]*5
    counts={"mining":0,"combat":0,"build":0,"movement":0}
    sum_impulse=0.0
    materials=[0.042,0.042,0.042,0.056,0.052]
    combat=[0.015]*89+[0.080]*10+[0.060]
    total_steps=days*6*TICKS_PER_HOUR//5
    for k in range(total_steps):
        tick=5*k+1; phase=tick%TICKS_PER_HOUR; ext=0.0
        if phase<24000 and k%12==0:
            base=materials[counts["mining"]%len(materials)]
            applied=base*(1+rate*0.12) if mining_multiplier else base
            rate+=1.0; ext+=applied; counts["mining"]+=1; sum_impulse+=applied
        if 24000<=phase<36000 and k%24==6:
            amount=combat[counts["combat"]%len(combat)]
            ext+=amount; counts["combat"]+=1; sum_impulse+=amount
        if movement_enabled and 36000<=phase<60000:
            # Four moving ticks in each five-tick integration window.
            ext += 4*0.0015; counts["movement"]+=4; sum_impulse+=4*0.0015
        if 60000<=phase<72000 and k%120==6:
            ext+=0.010; counts["build"]+=1; sum_impulse+=0.010
        rate*=0.980
        if rate<0.01: rate=0.0
        state=step(state,ext,p); peak=[max(a,b) for a,b in zip(peak,state)]
    return {"days":days,"assumption":"all mining, combat, building and 80%-rate movement co-located in one chunk; intentionally an upper-bound concentration, not a typical spatial path",
            "final":dict(zip("AMDBS",state)),"peak":dict(zip("AMDBS",peak)),"counts":counts,
            "sum_applied_impulse":sum_impulse,"integration_steps":total_steps,
            "effective_parameters":{k:p[k] for k in ("memory_threshold","memory_decay","depth_self_damping","depth_decay","s_rho")},
            "limitations":["zero-neighbour stencil; spatial transport excluded","synthetic schedule","not Java/Fabric runtime"]}


def main():
    results={
        "source_snapshot":"uploaded utd_java_src.zip; no Git SHA available in archive",
        "parameter_note":"uses ParameterSet constructor defaults; effective live runtime values must be verified in the actual checkout/config",
        "clock":"production integration every 5 Minecraft server ticks; 4 integration steps/second at 20 TPS",
        "single_stone_current_threshold_0.02":single_stone(0.02),
        "single_stone_calibration_threshold_0.003":single_stone(0.003),
        "mining_only_1_chunk_loaded_all_6h_day":simulate_mining(chunks=1,loaded_outside_mining=True),
        "mining_only_1_chunk_freezes_outside_mining":simulate_mining(chunks=1,loaded_outside_mining=False),
        "mining_spread_2_chunks_loaded":simulate_mining(chunks=2,loaded_outside_mining=True),
        "mining_spread_4_chunks_loaded":simulate_mining(chunks=4,loaded_outside_mining=True),
        "mining_spread_8_chunks_loaded":simulate_mining(chunks=8,loaded_outside_mining=True),
        "full_activity_one_chunk_upper_bound":simulate_full_activity_one_chunk(),
        "full_activity_one_chunk_without_movement":simulate_full_activity_one_chunk(movement_enabled=False),
        "full_activity_one_chunk_without_mining_multiplier":simulate_full_activity_one_chunk(mining_multiplier=False),
    }
    out=Path(__file__).with_name("results")/"utd_reproducibility_results.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps(results,indent=2))
    print(f"\nWrote {out}")

if __name__=="__main__": main()

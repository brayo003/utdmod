#!/usr/bin/env python3
"""
UTD multi-aspect + spatial field probe v6 (explicit impulse correction).

RESEARCH PROTOTYPE ONLY. This is not production Java, Fabric runtime, or proof of
Minecraft balance. It tests explicit design contracts:
- general A/M/D/S/B dynamics remain distinct from modal signature;
- Depth has activation-history, Memory, and absolute transport-throughput inputs;
- each modal channel has its own bounded state, decay, and conservative transport;
- source events can contribute to multiple channels and carry bounded provenance summaries;
- equal aggregate modal magnitude need not imply equal signature;
- hybrid interpretation can retain multiple significant channels.

All values are dimensionless except time (seconds). Parameters are hypotheses.
"""
from dataclasses import dataclass, field
from pathlib import Path
import csv, math, json

DT = 0.25
CHANNELS = ("industrial", "thermal", "arcane", "entropic", "biological", "hydrological")
CHANNEL_DECAY_S = {
    "industrial": 4 * 3600.0,
    "thermal": 8 * 60.0,
    "arcane": 12 * 3600.0,
    "entropic": 8 * 3600.0,
    "biological": 2 * 3600.0,
    "hydrological": 45 * 60.0,
}
CHANNEL_DIFFUSION = {
    "industrial": 0.015, "thermal": 0.025, "arcane": 0.010,
    "entropic": 0.008, "biological": 0.006, "hydrological": 0.020,
}
# Event adapter contract: source/event type -> a vector of bounded dimensionless contributions.
# These are illustrative mappings to test multi-aspect mechanics, not mandatory semantic truth.
EVENT_MAP = {
    "utd:mining": {"industrial": 0.00010},
    "example:industrial_machine": {"industrial": 0.00012, "thermal": 0.00006},
    "example:fire_spell": {"thermal": 0.00012, "arcane": 0.00008},
    "example:ice_spell": {"hydrological": 0.00012, "arcane": 0.00007},
    "example:necromantic_ritual": {"arcane": 0.00012, "entropic": 0.00010},
    "example:crop_system": {"biological": 0.00008},
    "example:volcanic_event": {"thermal": 0.00015, "entropic": 0.00006},
    "example:quarry": {"industrial": 0.00012},
}
SOURCE_TO_EVENTS = {
    "mod:industrial": "example:industrial_machine",
    "mod:magic": "example:fire_spell",
    "mod:ice_magic": "example:ice_spell",
    "mod:necromancy": "example:necromantic_ritual",
    "mod:farming": "example:crop_system",
    "mod:worldgen": "example:volcanic_event",
    "mod:quarry": "example:quarry",
}
# General state parameters. Deliberately exposed for sensitivity analysis.
TAU_A = 1.5
M_THRESHOLD = 0.06
M_SUSTAIN_S = 10.0
M_RAMP_S = 5.0
TAU_M = 1200.0
K_M = 0.010
TAU_A_EXPOSURE = 30.0
TAU_FLOW_EXPOSURE = 20.0
TAU_D = 7 * 24 * 3600.0
K_DA = 1.0e-4
K_DM = 2.5e-6
K_DFLOW = 1.0e-5
K_DMODAL = 1.5e-5
FLOW_HALF = 0.002
TAU_S = 6 * 3600.0
K_S_BUILD = 1.5e-4
K_S_BURST = 0.025
S_BURST_THRESHOLD = 0.010  # provisional; calibrated against explicit injected increment
TAU_B = 24 * 3600.0
EDGE_G = 0.08
EVENT_PULSE_A = 0.025
MAX_PROVENANCE_SOURCES = 8

@dataclass
class Chunk:
    A: float = 0.0
    M: float = 0.0
    D: float = 0.0
    S: float = 0.5
    B: float = 0.0
    a_exposure: float = 0.0
    flow_exposure: float = 0.0
    above_timer: float = 0.0
    modal: dict = field(default_factory=lambda: {c: 0.0 for c in CHANNELS})
    modal_exposure: dict = field(default_factory=lambda: {c: 0.0 for c in CHANNELS})
    provenance_counts: dict = field(default_factory=dict)
    provenance_last_time: dict = field(default_factory=dict)

def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))

def add_provenance(node, source_id, t):
    # Bounded summary, not an unbounded event log. Unknown/overflow sources collapse into a bucket.
    key = source_id if source_id in node.provenance_counts or len(node.provenance_counts) < MAX_PROVENANCE_SOURCES else "utd:other_sources"
    node.provenance_counts[key] = node.provenance_counts.get(key, 0) + 1
    node.provenance_last_time[key] = t

def emit(node, source_id, event_type, t):
    if event_type not in EVENT_MAP:
        raise ValueError(f"Unmapped event type: {event_type}")
    add_provenance(node, source_id, t)
    node.A = clamp(node.A + EVENT_PULSE_A * (1.0 - 0.70 * node.S))
    for c, amount in EVENT_MAP[event_type].items():
        node.modal[c] = clamp(node.modal[c] + amount * (1.0 - 0.35 * node.S))

def edge_fluxes(values, edges):
    """Pairwise flux list and node sums. Each edge is conservative by construction."""
    net = [0.0] * len(values)
    abs_throughput = [0.0] * len(values)
    fluxes = []
    for i, j, conductance in edges:
        f = conductance * (values[j] - values[i])
        net[i] += f
        net[j] -= f
        abs_throughput[i] += abs(f)
        abs_throughput[j] += abs(f)
        fluxes.append((i, j, f))
    assert abs(sum(net)) < 1e-10, "transport graph-sum conservation failed"
    return net, abs_throughput, fluxes

def interpret_modal(modal):
    significant = sorted([c for c, v in modal.items() if v >= 0.15], key=lambda c: modal[c], reverse=True)
    dominant = max(modal, key=modal.get) if modal and max(modal.values()) > 0 else None
    hybrids = []
    if modal.get("industrial", 0) >= 0.15 and modal.get("thermal", 0) >= 0.15:
        hybrids.append("industrial_thermal")
    if modal.get("industrial", 0) >= 0.15 and modal.get("arcane", 0) >= 0.15:
        hybrids.append("industrial_arcane")
    if modal.get("thermal", 0) >= 0.15 and modal.get("hydrological", 0) >= 0.15:
        hybrids.append("thermal_hydrological")
    if modal.get("arcane", 0) >= 0.15 and modal.get("entropic", 0) >= 0.15:
        hybrids.append("arcane_entropic")
    return dominant, significant, hybrids

def update(nodes, edges, t, events_by_node=None, connected=True):
    events_by_node = events_by_node or {}
    # Snapshot the explicit injected activation increment before the field update.
    # This preserves the event impulse separately from ordinary decay/transport.
    injected_A_delta = [0.0] * len(nodes)
    for i, event in events_by_node.items():
        source_id, event_type = event
        before_event_A = nodes[i].A
        emit(nodes[i], source_id, event_type, t)
        injected_A_delta[i] = max(0.0, nodes[i].A - before_event_A)

    A_vals = [x.A for x in nodes]
    a_net, a_abs, _ = edge_fluxes(A_vals, edges if connected else [])
    modal_transport = {}
    modal_abs = {}
    for c in CHANNELS:
        vals = [x.modal[c] for x in nodes]
        net, absflow, _ = edge_fluxes(vals, edges if connected else [])
        modal_transport[c], modal_abs[c] = net, absflow

    nexts = []
    for i, x in enumerate(nodes):
        oldA = x.A
        a_new = clamp(x.A + (-x.A / TAU_A + a_net[i]) * DT)
        timer = x.above_timer + DT if a_new >= M_THRESHOLD else 0.0
        gate = clamp((timer - M_SUSTAIN_S) / M_RAMP_S)
        m_new = clamp(x.M + (K_M * a_new * (1.0 - x.M) * gate - x.M / TAU_M) * DT)
        aexp = x.a_exposure + (a_new - x.a_exposure) * min(1.0, DT / TAU_A_EXPOSURE)
        flow = sum(a_abs[i:i+1])  # absolute throughput; directional cancellation is not used
        fexp = x.flow_exposure + (flow - x.flow_exposure) * min(1.0, DT / TAU_FLOW_EXPOSURE)
        flow_norm = fexp / (fexp + FLOW_HALF) if fexp > 0 else 0.0
        modal_new, modal_exp_new = {}, {}
        modal_activity = 0.0
        for c in CHANNELS:
            val = clamp(x.modal[c] + (modal_transport[c][i] * CHANNEL_DIFFUSION[c] / max(0.015, 0.025)
                                      - x.modal[c] / CHANNEL_DECAY_S[c]) * DT)
            # A simple normalized accumulated modal exposure supports slow Depth accumulation
            # without making modal intensity equivalent to the general Memory variable.
            exp = x.modal_exposure[c] + (val - x.modal_exposure[c]) * min(1.0, DT / 1800.0)
            modal_new[c], modal_exp_new[c] = val, exp
            modal_activity += exp / len(CHANNELS)
        depth_drive = (K_DA * aexp + K_DM * m_new + K_DFLOW * (flow_norm / (1.0 + flow_norm))
                       + K_DMODAL * modal_activity) * (1.0 - 0.35 * x.S)
        d_new = clamp(x.D + (depth_drive * (1.0 - x.D) - x.D / TAU_D) * DT)
        # Burst damage keys off the event impulse captured before integration,
        # not a post-injection A difference that has already forgotten the jump.
        rise = injected_A_delta[i] / DT
        burst_loss = K_S_BURST * max(0.0, injected_A_delta[i] - S_BURST_THRESHOLD) ** 2 / DT
        s_new = clamp(x.S + (K_S_BUILD * m_new * (1.0 - a_new) * (0.5 + 0.5 * d_new)
                             - burst_loss - (x.S - 0.5) / TAU_S) * DT)
        nexts.append((a_new, m_new, d_new, s_new, aexp, fexp, timer, modal_new, modal_exp_new))
    for x, v in zip(nodes, nexts):
        x.A, x.M, x.D, x.S, x.a_exposure, x.flow_exposure, x.above_timer, x.modal, x.modal_exposure = v
    regional = sum(0.45*x.M + 0.45*x.D + 0.10*max(0.0, 0.5-x.S)*2.0
                   + 0.10*sum(x.modal.values())/len(CHANNELS) for x in nodes) / len(nodes)
    for x in nodes:
        x.B = clamp(x.B + (regional - x.B) * min(1.0, DT / TAU_B))

def run_scenario(name, duration_s, event_fn, connected=True, sample_s=10.0):
    nodes = [Chunk(), Chunk(), Chunk()]
    edges = [(0,1,EDGE_G),(1,2,EDGE_G)]
    rows=[]
    stride=max(1, round(sample_s/DT))
    steps=round(duration_s/DT)
    for n in range(steps+1):
        t=n*DT
        if n % stride == 0 or n == steps:
            for i,x in enumerate(nodes):
                dom,sig,hyb=interpret_modal(x.modal)
                row={"scenario":name,"time_s":round(t,3),"node":("W","C","E")[i],
                     "A":x.A,"M":x.M,"D":x.D,"S":x.S,"B":x.B,
                     "A_exposure":x.a_exposure,"flow_exposure":x.flow_exposure,
                     "modal_dominant":dom or "none","modal_significant":";".join(sig),
                     "modal_hybrids":";".join(hyb),
                     "provenance_source_count":len(x.provenance_counts),
                     "provenance_total_events":sum(x.provenance_counts.values())}
                for c in CHANNELS: row[c]=x.modal[c]
                rows.append(row)
        if n == steps: break
        events=event_fn(t)
        update(nodes, edges, t, events, connected=connected)
    return rows, nodes

def every(period, t, phase=0.0):
    return abs((t-phase) - round((t-phase)/period)*period) < DT/2

def schedule(name):
    def f(t):
        e={}
        active3h = t < 3*3600
        if name == "single_mining":
            if t < DT: e[1]=("utd:core","utd:mining")
        elif name in ("small_mining_isolated","small_mining_connected"):
            if active3h and every(2.0,t): e[1]=("utd:core","utd:mining")
        elif name == "two_corridors":
            if active3h and every(2.0,t): 
                e[0]=("mod:quarry","example:quarry"); e[2]=("mod:quarry","example:quarry")
        elif name == "industrial_arcane_hybrid":
            # Alternate two source families at 2 events/s total, preserving both channels.
            if active3h and every(0.5,t):
                slot = int(round(t / 0.5))
                if slot % 2 == 0:
                    e[1]=("mod:industrial","example:industrial_machine")
                else:
                    e[1]=("mod:magic","example:fire_spell")
        elif name == "busy_mixed_site":
            if t < 1200 and every(0.2,t):
                e[1]=("mod:industrial","example:industrial_machine")
        return e
    return f

def static_equal_aggregate_test():
    a={"industrial":0.40,"thermal":0.25,"arcane":0.0,"entropic":0.0,"biological":0.0,"hydrological":0.0}
    b={"industrial":0.0,"thermal":0.0,"arcane":0.50,"entropic":0.15,"biological":0.0,"hydrological":0.0}
    ta,tb=sum(a.values()),sum(b.values())
    assert abs(ta-tb)<1e-12 and abs(ta-0.65)<1e-12
    assert a != b
    assert interpret_modal(a)[0] != interpret_modal(b)[0]
    return ta,tb,interpret_modal(a),interpret_modal(b)

def adapter_tests():
    required = {"industrial","thermal","arcane","entropic","biological","hydrological"}
    for event_type, sig in EVENT_MAP.items():
        assert sig and set(sig).issubset(required)
        assert all(0 < v <= 1 for v in sig.values())
    assert len(SOURCE_TO_EVENTS) >= 7
    assert len(set(SOURCE_TO_EVENTS.values())) >= 6
    # Multi-aspect events must retain more than one aspect.
    assert len(EVENT_MAP["example:fire_spell"]) == 2
    assert len(EVENT_MAP["example:necromantic_ritual"]) == 2

def main():
    adapter_tests()
    eq=static_equal_aggregate_test()
    cases=[
        ("single_mining",3600,True),
        ("small_mining_isolated",3*3600,False),
        ("small_mining_connected",3*3600,True),
        ("two_corridors",3*3600,True),
        ("industrial_arcane_hybrid",3*3600,True),
        ("busy_mixed_site",3600,True),
    ]
    allrows=[]
    final_nodes={}
    for name,duration,connected in cases:
        rows,nodes=run_scenario(name,duration,schedule(name),connected=connected,
                                sample_s=DT if name=="single_mining" else 10.0)
        allrows.extend(rows); final_nodes[name]=nodes
    out=Path(__file__).with_name("utd_multi_aspect_spatial_probe_v6.csv")
    fields=list(allrows[0])
    with out.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for r in allrows:
            w.writerow({k:(round(v,8) if isinstance(v,float) else v) for k,v in r.items()})
    # Acceptance checks.
    def vals(scenario,node,key):
        return [r[key] for r in allrows if r["scenario"]==scenario and r["node"]==node]
    oneD=max(vals("single_mining","C","D"))
    lowM=max(vals("small_mining_isolated","C","M"))
    isolatedD=vals("small_mining_isolated","C","D")[-1]
    connectedD=vals("small_mining_connected","C","D")[-1]
    corridor_centerD=vals("two_corridors","C","D")[-1]
    busyM=max(vals("busy_mixed_site","C","M"))
    assert oneD < 1e-4, f"single event Depth too large: {oneD}"
    assert lowM == 0.0, f"sub-threshold repeated events unexpectedly formed Memory: {lowM}"
    assert connectedD > isolatedD, f"connected spatial transport did not affect Depth: {connectedD} <= {isolatedD}"
    assert corridor_centerD > 0, "corridor-only center should acquire Depth through transport"
    assert busyM > 0.15, f"sustained mixed site failed to form Memory: {busyM}"
    # Provenance stays bounded and source summaries are present.
    for nodes in final_nodes.values():
        for node in nodes:
            assert len(node.provenance_counts) <= MAX_PROVENANCE_SOURCES
            assert all(v >= 0 for v in node.provenance_counts.values())
    print("UTD multi-aspect spatial probe v6")
    print("STATUS: standalone candidate model; not production/runtime validation")
    print(f"equal aggregate test: T_A={eq[0]:.3f}, T_B={eq[1]:.3f}; signatures differ")
    print("A signature:", eq[2], "B signature:", eq[3])
    print(f"single-event peak D={oneD:.8f}")
    print(f"sub-threshold repeated mining peak M={lowM:.6f}")
    print(f"isolated repeated mining D={isolatedD:.6f}; connected D={connectedD:.6f}")
    print(f"corridor-only center D={corridor_centerD:.6f}")
    print(f"sustained mixed-site peak M={busyM:.6f}")
    print(f"provenance source cap={MAX_PROVENANCE_SOURCES}; adapters tested={len(SOURCE_TO_EVENTS)}")
    print(f"trajectory rows={len(allrows)}; CSV={out}")
    print("acceptance checks: PASS")
    print("IMPORTANT: these tests verify model contracts, not correct balance or production integration.")

if __name__=="__main__":
    main()

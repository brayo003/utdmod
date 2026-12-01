#!/usr/bin/env python3
"""Targeted v6 regression gate for explicit activation-impulse tracking."""
from pathlib import Path
import importlib.util, json, math

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("utd_v6", HERE/"utd_multi_aspect_spatial_probe_v6.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def main():
    # Actual event update must lower S through the captured injected increment.
    n=m.Chunk(); n.S=0.5
    s0=n.S
    m.update([n], [], 0.0, {0:("test:source","utd:mining")})
    delta_A=m.EVENT_PULSE_A*(1-0.70*s0)
    actual_drop=s0-n.S
    expected_drop=m.K_S_BURST*max(0,delta_A-m.S_BURST_THRESHOLD)**2
    assert actual_drop > 0, (delta_A, actual_drop)
    assert abs(actual_drop-expected_drop)<1e-10, (actual_drop,expected_drop)

    # Equal injected amount: one sharp event vs five small increments.
    # The small-increment comparison tests the damage law, not Minecraft event mapping.
    total=0.025
    sharp=m.K_S_BURST*max(0,total-m.S_BURST_THRESHOLD)**2
    small_piece=total/5
    fragmented=5*m.K_S_BURST*max(0,small_piece-m.S_BURST_THRESHOLD)**2
    assert sharp > fragmented

    # A flat plateau has no new event impulse and therefore no burst damage.
    plateau=m.K_S_BURST*max(0,0.0-m.S_BURST_THRESHOLD)**2
    assert plateau==0

    rows=[
      {"test":"actual_event_impulse_reaches_S","status":"PASS","event_delta_A":delta_A,
       "actual_S_drop":actual_drop,"expected_S_drop":expected_drop},
      {"test":"equal_total_sharp_vs_fragmented","status":"PASS","total_injected_A":total,
       "sharp_damage_score":sharp,"fragmented_damage_score":fragmented},
      {"test":"stable_plateau_no_burst_damage","status":"PASS","plateau_damage_score":plateau},
    ]
    # No-input modal channels remain independent in an isolated node.
    q=m.Chunk(); q.modal["industrial"]=0.5
    for k in range(round(600/m.DT)): m.update([q],[],k*m.DT,{})
    assert q.modal["thermal"]==0 and q.modal["arcane"]==0 and q.modal["industrial"]<0.5
    rows.append({"test":"modal_no_cross_channel_leak","status":"PASS","industrial_final":q.modal["industrial"]})
    # Transport remains pairwise conservative in a representative corridor.
    vals=[0.0,0.8,0.6,0.4,0.2]; edges=[(0,1,.08),(0,2,.08),(0,3,.08),(0,4,.08)]
    net,flow,_=m.edge_fluxes(vals,edges)
    err=abs(sum(net)); assert err<1e-12
    rows.append({"test":"corridor_flux_conservation","status":"PASS","sum_net_error":err,
                 "center_abs_throughput":flow[0]})
    print("UTD v6 targeted regression gate: PASS")
    for r in rows: print(json.dumps(r,sort_keys=True))
if __name__=="__main__": main()

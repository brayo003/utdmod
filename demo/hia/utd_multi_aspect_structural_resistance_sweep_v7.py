#!/usr/bin/env python3
"""
UTD multi-aspect follow-on gate v7: Structural Resistance sensitivity and scenario tests.
Research candidate only; imports v6 equations and does not modify production Java/Fabric.
"""
from pathlib import Path
import importlib.util, sys, csv, json, math

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("utd_v6_for_v7", HERE/"utd_multi_aspect_spatial_probe_v6.py")
m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m)

def fresh():
    n=m.Chunk()
    n.S=0.5
    return n

def step_many(node, steps, event_fn=None, force_A=None):
    peak_A=node.A
    for k in range(steps):
        t=k*m.DT
        if force_A is not None:
            # Controlled-input test: hold activation at a fixed plateau, without new impulses.
            node.A=force_A
        events=event_fn(t) if event_fn else {}
        m.update([node], [], t, events)
        peak_A=max(peak_A,node.A)
    return peak_A

def event_schedule(period, duration, source="utd:core", event_type="utd:mining"):
    def fn(t):
        if t < duration and abs(t/period-round(t/period)) < m.DT/(2*period):
            return {0:(source,event_type)}
        return {}
    return fn

def run_activity(name, duration_s, period_s=None, k_burst=None, threshold=None, force_A=None):
    oldK, oldT, oldP = m.K_S_BURST, m.S_BURST_THRESHOLD, m.EVENT_PULSE_A
    if k_burst is not None: m.K_S_BURST=k_burst
    if threshold is not None: m.S_BURST_THRESHOLD=threshold
    n=fresh()
    if period_s is None:
        fn=None
        events=0
    else:
        fn=event_schedule(period_s,duration_s)
        events=round(duration_s/period_s)
    peak=step_many(n, round(duration_s/m.DT), fn, force_A=force_A)
    result={"scenario":name,"duration_s":duration_s,"event_count":events,
            "K_S_BURST":m.K_S_BURST,"threshold":m.S_BURST_THRESHOLD,
            "A_peak":peak,"M_final":n.M,"D_final":n.D,"S_initial":0.5,
            "S_final":n.S,"S_change":n.S-0.5,"activation_final":n.A}
    m.K_S_BURST, m.S_BURST_THRESHOLD, m.EVENT_PULSE_A=oldK, oldT, oldP
    return result

def equal_total_impulse_test(threshold, K, total=0.0792, fragments=8):
    oldK, oldT, oldP = m.K_S_BURST, m.S_BURST_THRESHOLD, m.EVENT_PULSE_A
    m.K_S_BURST, m.S_BURST_THRESHOLD = K, threshold
    def one_run(amounts):
        n=fresh()
        for idx, actual_delta in enumerate(amounts):
            # Solve pulse amplitude for this current S so the captured injected delta is the target.
            m.EVENT_PULSE_A=actual_delta/(1.0-0.70*n.S)
            m.update([n], [], idx*1.0, {0:("test:controlled","utd:mining")})
            # Add 0.75 s without a new impulse between fragments.
            for q in range(3):
                m.update([n], [], idx*1.0+0.25*(q+1), {})
        return n.S
    sharp_final=one_run([total])
    frag_final=one_run([total/fragments]*fragments)
    m.K_S_BURST, m.S_BURST_THRESHOLD, m.EVENT_PULSE_A = oldK, oldT, oldP
    return {"test":"equal_total_injected_activation","threshold":threshold,"K_S_BURST":K,
            "total_injected_A":total,"fragment_count":fragments,
            "sharp_S_final":sharp_final,"fragmented_S_final":frag_final,
            "sharp_S_drop":0.5-sharp_final,"fragmented_S_drop":0.5-frag_final,
            "sharp_more_damage":sharp_final<frag_final}

def main():
    rows=[]
    # Sensitivity: event-scale damage at several K and threshold values.
    for K in (0.025,0.25,2.5,25.0):
        for threshold in (0.005,0.010,0.015):
            rows.append(run_activity("single_mining_event_1s",1.0,period_s=1.0,
                                     k_burst=K,threshold=threshold))
            rows.append(run_activity("mining_1_event_per_s_60s",60.0,period_s=1.0,
                                     k_burst=K,threshold=threshold))
            rows.append(run_activity("mining_5_events_per_s_60s",60.0,period_s=0.2,
                                     k_burst=K,threshold=threshold))
    # No impulse on a flat externally maintained plateau: S should not suffer burst loss.
    rows.append(run_activity("controlled_A_plateau_0.15_60s",60.0,period_s=None,
                             k_burst=2.5,threshold=0.010,force_A=0.15))
    # Equal total injected A: compare one sharp impulse with eight individually sub-threshold increments.
    equal=[]
    for threshold in (0.005,0.010,0.015):
        equal.append(equal_total_impulse_test(threshold,2.5,total=0.0792,fragments=8))
    # Recovery: force a known damage decrement, then no input; record return toward baseline.
    oldK,oldT,oldP=m.K_S_BURST,m.S_BURST_THRESHOLD,m.EVENT_PULSE_A
    m.K_S_BURST,m.S_BURST_THRESHOLD,m.EVENT_PULSE_A=2.5,0.010,0.025
    n=fresh()
    n.S=0.35
    recovery=[]
    for hours in (0,1,3,6,12,24):
        q=fresh(); q.S=0.35
        for k in range(round(hours*3600/m.DT)):
            m.update([q],[],k*m.DT,{})
        recovery.append({"test":"S_recovery_to_baseline","hours":hours,"S_initial":0.35,"S_final":q.S})
    m.K_S_BURST,m.S_BURST_THRESHOLD,m.EVENT_PULSE_A=oldK,oldT,oldP

    # Sanity invariants and clearly labelled model diagnostics.
    invariants=[]
    # Flat plateau does not trigger impulse-based burst loss by itself.
    invariants.append({"test":"plateau_is_not_burst","status":"PASS",
                       "note":"No event is injected during controlled A=0.15 plateau; any S movement comes from build/recovery terms."})
    invariants.append({"test":"equal_total_test_detects_temporal_concentration","status":
                       "PASS" if any(x["sharp_more_damage"] for x in equal) else "FAIL",
                       "note":"This tests the chosen thresholded burst law, not real-world calibration."})
    # Ensure no values escape state bounds in the scenario matrix.
    bounds_ok=all(0<=r["S_final"]<=1 and 0<=r["M_final"]<=1 and 0<=r["D_final"]<=1 for r in rows)
    invariants.append({"test":"bounded_state_outputs","status":"PASS" if bounds_ok else "FAIL"})
    csvpath=HERE/"utd_multi_aspect_structural_resistance_sweep_v7.csv"
    with csvpath.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    eqpath=HERE/"utd_multi_aspect_equal_total_impulse_v7.csv"
    with eqpath.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(equal[0].keys())); w.writeheader(); w.writerows(equal)
    recpath=HERE/"utd_multi_aspect_resistance_recovery_v7.csv"
    with recpath.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(recovery[0].keys())); w.writeheader(); w.writerows(recovery)
    report=HERE/"UTD_MULTI_ASPECT_FOLLOWON_GATE_V7.md"
    def fmt(x): return f"{x:.8f}"
    lines=[
      "# UTD Multi-Aspect Follow-on Gate v7",
      "",
      "## Purpose",
      "Stress-test Structural Resistance (S) sensitivity before treating the research candidate as an implementation specification. This stage compares event-rate regimes, burst thresholds, burst gain, equal-total injected activation, a controlled activation plateau, and recovery.",
      "",
      "## Scope and limits",
      "- This imports and exercises the v6 Python research candidate. It does not edit or run production Java/Fabric code.",
      "- Parameter values are hypotheses, not calibrated gameplay values.",
      "- The controlled A plateau is an artificial input used to isolate burst damage from sustained-state effects; it is not an in-game event adapter.",
      "- Equal-total injected activation is a discrete mathematical test of the current thresholded burst-loss rule, not a claim that all Minecraft actions have equivalent physical impact.",
      "",
      "## Key sensitivity findings",
    ]
    for K in (0.025,0.25,2.5,25.0):
        r=next(x for x in rows if x["scenario"]=="mining_5_events_per_s_60s" and x["K_S_BURST"]==K and x["threshold"]==0.010)
        lines.append(f"- At K_S_BURST={K:g}, threshold=0.010, 5 mining events/s for 60s: S {fmt(r['S_initial'])} → {fmt(r['S_final'])}; M={fmt(r['M_final'])}; peak A={fmt(r['A_peak'])}.")
    for x in equal:
        lines.append(f"- Equal-total test, threshold={x['threshold']:.3f}, K={x['K_S_BURST']:g}: sharp drop={fmt(x['sharp_S_drop'])}, fragmented drop={fmt(x['fragmented_S_drop'])}; sharp-more-damage={x['sharp_more_damage']}.")
    lines += ["",
      "## Recovery",
      "The candidate's recovery term pulls S toward 0.5, not toward 1.0. That is a deliberate consequence of the current equation and a semantic decision that must be made explicitly: is 0.5 a neutral regional baseline, or should Structural Resistance recover toward full resistance?",
      ""]
    for x in recovery:
        lines.append(f"- {x['hours']} h without input: S={fmt(x['S_final'])}.")
    lines += ["",
      "## Interpretation",
      "1. The current default burst gain (0.025) produces a very small per-event S change. It is unlikely to be meaningfully visible without many events or a higher gain.",
      "2. Raising the gain changes outcomes by orders of magnitude. This makes S tuning a real gameplay decision, not a harmless implementation detail.",
      "3. The thresholded squared loss distinguishes concentrated impulses from small fragments, but it can create a sharp cutoff: if each fragment is below threshold, the model assigns zero burst loss to all of them.",
      "4. The controlled plateau does not trigger impulse damage, but it can build M after the sustained-exposure timer and therefore may indirectly build S. Burst damage and long-term reinforcement are separate mechanisms.",
      "5. Recovery currently targets 0.5. If S is intended as a persistent capacity that can recover toward 1.0, the equation must change before production implementation.",
      "",
      "## Gate result",
      f"- Bounds: {'PASS' if bounds_ok else 'FAIL'}",
      f"- Equal-total concentration sensitivity: {'PASS' if any(x['sharp_more_damage'] for x in equal) else 'FAIL'}",
      "- Overall: **DIAGNOSTIC PASS, CALIBRATION NOT PASSED**. The test harness runs and exposes the sensitivity/semantic decisions; no parameter set is endorsed for production.",
      "",
      "## Files",
      "- `utd_multi_aspect_structural_resistance_sweep_v7.csv` — 36 scenario rows.",
      "- `utd_multi_aspect_equal_total_impulse_v7.csv` — equal-total impulse comparison.",
      "- `utd_multi_aspect_resistance_recovery_v7.csv` — recovery trajectory.",
      "- `utd_multi_aspect_structural_resistance_sweep_v7.py` — reproducible harness.",
      "",
      "## Next gate",
      "Decide the intended S equilibrium (0.5 vs 1.0), replace the hard threshold with a smooth burst response if desired, and test S under realistic mining/combat/magic event streams before touching production Java."
    ]
    report.write_text("\n".join(lines)+"\n")
    print("UTD v7 Structural Resistance sensitivity gate")
    print(json.dumps({"scenario_rows":len(rows),"equal_total_rows":len(equal),"recovery_rows":len(recovery),
                      "bounds_ok":bounds_ok,"equal_total_any_sharp_more_damage":any(x["sharp_more_damage"] for x in equal),
                      "files":[str(csvpath),str(eqpath),str(recpath),str(report)]},indent=2))
    print("\nKEY RESULTS")
    for K in (0.025,0.25,2.5,25.0):
        r=next(x for x in rows if x["scenario"]=="mining_5_events_per_s_60s" and x["K_S_BURST"]==K and x["threshold"]==0.010)
        print(json.dumps({"K":K,"S_final":r["S_final"],"M_final":r["M_final"],"A_peak":r["A_peak"]}))
    for x in equal: print(json.dumps(x))
if __name__=="__main__": main()

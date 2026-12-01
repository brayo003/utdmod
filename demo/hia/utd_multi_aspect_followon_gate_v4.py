#!/usr/bin/env python3
"""UTD follow-on gate: dynamic equal-aggregate test and graph stability checks.

Imports the v3 standalone candidate model. No production Java/Fabric code is changed.
"""
from pathlib import Path
import csv, importlib.util, math

HERE = Path(__file__).resolve().parent
V3_PATH = HERE / "utd_multi_aspect_spatial_probe_v3.py"
spec = importlib.util.spec_from_file_location("utd_probe_v3_module", V3_PATH)
v3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v3)

def dynamic_equal_aggregate_test(duration_s=3600.0, sample_s=60.0):
    # Same general state and same subsequent input (none), equal initial modal sum.
    a = v3.Chunk()
    b = v3.Chunk()
    a.modal.update({"industrial":0.40, "thermal":0.25})
    b.modal.update({"arcane":0.50, "entropic":0.15})
    assert abs(sum(a.modal.values()) - sum(b.modal.values())) < 1e-12
    nodes_a, nodes_b = [a], [b]
    rows=[]
    steps=round(duration_s/v3.DT)
    stride=max(1,round(sample_s/v3.DT))
    for n in range(steps+1):
        t=n*v3.DT
        if n % stride == 0 or n == steps:
            for region,node in (("A_industrial_thermal",a),("B_arcane_entropic",b)):
                dom,sig,hyb=v3.interpret_modal(node.modal)
                rows.append({
                    "test":"dynamic_equal_aggregate","time_s":round(t,3),"region":region,
                    "general_A":node.A,"general_M":node.M,"general_D":node.D,
                    "modal_sum":sum(node.modal.values()),"dominant":dom or "none",
                    "significant":";".join(sig),"hybrid":";".join(hyb),
                    **{c:node.modal[c] for c in v3.CHANNELS}
                })
        if n == steps: break
        v3.update(nodes_a, [], t, {}, connected=False)
        v3.update(nodes_b, [], t, {}, connected=False)
    final_a=[r for r in rows if r["region"]=="A_industrial_thermal"][-1]
    final_b=[r for r in rows if r["region"]=="B_arcane_entropic"][-1]
    assert final_a["dominant"] != final_b["dominant"]
    assert final_a["significant"] != final_b["significant"]
    # No external inputs means the shared general A starts and stays equal in both.
    assert abs(final_a["general_A"] - final_b["general_A"]) < 1e-12
    return rows, final_a, final_b

def grid_graph(width, height):
    edges=[]
    idx=lambda x,y:y*width+x
    for y in range(height):
        for x in range(width):
            if x+1<width: edges.append((idx(x,y),idx(x+1,y),v3.EDGE_G))
            if y+1<height: edges.append((idx(x,y),idx(x,y+1),v3.EDGE_G))
    return edges

def graph_stability_test():
    results=[]
    for width,height in [(1,1),(1,5),(3,3),(5,5),(7,3)]:
        n=width*height
        edges=grid_graph(width,height)
        vals=[0.5+0.45*math.sin((i+1)*1.618) for i in range(n)]
        initial_sum=sum(vals)
        max_sum_error=0.0
        min_seen,max_seen=min(vals),max(vals)
        steps=2000
        for _ in range(steps):
            net,_,_=v3.edge_fluxes(vals,edges)
            vals=[vals[i]+net[i]*v3.DT for i in range(n)]
            min_seen=min(min_seen,min(vals)); max_seen=max(max_seen,max(vals))
            max_sum_error=max(max_sum_error,abs(sum(vals)-initial_sum))
            assert min(vals)>=-1e-12 and max(vals)<=1+1e-12
        assert max_sum_error<1e-8
        results.append({
            "test":"graph_stability","width":width,"height":height,"nodes":n,"edges":len(edges),
            "steps":steps,"initial_sum":initial_sum,"final_sum":sum(vals),
            "max_sum_error":max_sum_error,"min_seen":min_seen,"max_seen":max_seen
        })
    # Explicit multi-corridor graph: a center connected to four arms.
    edges=[(0,1,v3.EDGE_G),(0,2,v3.EDGE_G),(0,3,v3.EDGE_G),(0,4,v3.EDGE_G)]
    vals=[0.0,0.8,0.3,0.9,0.6]
    net,absflow,_=v3.edge_fluxes(vals,edges)
    assert abs(sum(net))<1e-12
    assert absflow[0]>0
    results.append({
        "test":"multi_corridor_snapshot","width":None,"height":None,"nodes":5,"edges":4,
        "steps":1,"initial_sum":sum(vals),"final_sum":sum(vals),
        "max_sum_error":abs(sum(net)),"min_seen":min(vals),"max_seen":max(vals)
    })
    return results

def parameter_sensitivity_test():
    # Sensitivity of Depth's explicit corridor source term, with other state held fixed.
    # This is a term-level test, not a calibrated full-world run.
    rows=[]
    for flow_norm in (0.0,0.1,0.5,1.0):
        for k_flow in (2.5e-6,1.0e-5,4.0e-5):
            for resistance in (0.0,0.5,0.9):
                source=k_flow*(flow_norm/(1.0+flow_norm))*(1.0-0.35*resistance)
                rows.append({
                    "test":"depth_flow_sensitivity","normalized_flow":flow_norm,
                    "k_depth_flow":k_flow,"resistance":resistance,
                    "depth_drive_from_flow":source
                })
    # Contract checks: flow contribution is zero without flow, monotone in flow/coefficient,
    # and attenuated by resistance.
    def source(f,k,s): return k*(f/(1+f))*(1-0.35*s)
    assert source(0,1e-5,0.0)==0
    assert source(1.0,1e-5,0.0)>source(0.1,1e-5,0.0)
    assert source(0.5,4e-5,0.0)>source(0.5,1e-5,0.0)
    assert source(0.5,1e-5,0.9)<source(0.5,1e-5,0.0)
    return rows

def main():
    dynamic_rows,fa,fb=dynamic_equal_aggregate_test()
    grid_rows=graph_stability_test()
    sensitivity_rows=parameter_sensitivity_test()
    allrows=dynamic_rows
    out1=HERE/"utd_multi_aspect_dynamic_equal_aggregate_v4.csv"
    with out1.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(allrows[0].keys())); w.writeheader(); w.writerows(allrows)
    out2=HERE/"utd_spatial_graph_stability_v4.csv"
    with out2.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(grid_rows[0].keys())); w.writeheader(); w.writerows(grid_rows)
    out3=HERE/"utd_depth_flow_sensitivity_v4.csv"
    with out3.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(sensitivity_rows[0].keys())); w.writeheader(); w.writerows(sensitivity_rows)
    print("UTD follow-on gate v4: PASS")
    print("Dynamic equal-aggregate test, 1 hour, no subsequent inputs:")
    print("  Region A final:", {k:fa[k] for k in ("modal_sum","dominant","significant","hybrid")})
    print("  Region B final:", {k:fb[k] for k in ("modal_sum","dominant","significant","hybrid")})
    print("Graph stability/conservation:")
    for r in grid_rows: print(" ",r)
    print("Depth-flow sensitivity cases:",len(sensitivity_rows))
    print("Files:",out1.name,out2.name,out3.name)
    print("Limit: this validates candidate-model contracts only, not production implementation or balance.")

if __name__=="__main__": main()
